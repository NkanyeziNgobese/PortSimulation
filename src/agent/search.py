# ====================================================================================================
# How this file fits into the 6-stage loop (Option B demo)
#
# Stage: 3) DECIDE (bounded candidate evaluation).
# - This module takes Diagnose outputs + a baseline config and tests a SMALL, safe set of action bundles.
# - It selects the best bundle by KPI objective (primary: p95_total_time) before the Apply stage.
# - The orchestrator calls this right after recommend(...) and before any HITL approval.
#
# Why this exists:
# - It replaces "single recommended action list" with a bounded, auditable search over candidates.
# - It stays safe: small candidate cap, +1 deltas only, and guardrail budgets.
#
# Seeds + determinism (teaching note):
# - Same seed + same config is reproducible, but changing resources can shift event ordering,
#   which can change the order/number of RNG draws per entity.
# - Replications (multiple seeds) reduce the risk of picking a brittle candidate due to seed noise.
# ====================================================================================================

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import pandas as pd

from .actions import ACTION_MAP, ALLOWED_PARAMETERS, MAX_ACTIONS_DEFAULT, MAX_TOTAL_DELTA_DEFAULT
from .apply import apply_actions
from .recommend import recommend
from src.sim import apply_overrides, run_simulation, scenario_from_dict


MAX_CANDIDATES_DEFAULT = 12
DEFAULT_OBJECTIVE = "p95_total_time"
P95_SPREAD_RATIO_MAX = 0.35

Runner = Callable[[Dict[str, object], int], pd.DataFrame]


# ----------------------------------------------------------------------------------------------------
# _default_runner
# Purpose (simple): Run one simulation in-memory for a candidate config (no file artifacts).
# Loop stage(s): Decide (candidate evaluation)
# Inputs: `config_dict` (baseline + overrides), `seed` (int)
# Outputs: pandas DataFrame with `total_time` column
# Why it exists: Keeps evaluation fast and avoids per-seed output files.
# Example input/output: config_dict={"num_scanners": 2, ...}, seed=123 -> DataFrame rows with total_time.
# ----------------------------------------------------------------------------------------------------
def _default_runner(config_dict: Dict[str, object], seed: int) -> pd.DataFrame:
    config = scenario_from_dict(config_dict)
    return run_simulation(config, seed=seed)


# ----------------------------------------------------------------------------------------------------
# _summarize_total_time
# Purpose (simple): Compute mean and p95 of total_time for one simulation run.
# Loop stage(s): Decide (candidate scoring)
# Inputs: `df` (simulation output DataFrame)
# Outputs: dict with mean_total_time, p95_total_time, row_count
# Why it exists: Normalizes the objective math across candidates.
# Example input/output: df(total_time=[10, 20, 30]) -> {"mean_total_time": 20.0, "p95_total_time": 29.0, ...}
# ----------------------------------------------------------------------------------------------------
def _summarize_total_time(df: pd.DataFrame) -> Dict[str, float | int | None]:
    row_count = int(len(df))
    if df.empty or "total_time" not in df.columns:
        return {"mean_total_time": None, "p95_total_time": None, "row_count": row_count}
    series = df["total_time"].dropna()
    if series.empty:
        return {"mean_total_time": None, "p95_total_time": None, "row_count": row_count}
    return {
        "mean_total_time": float(series.mean()),
        "p95_total_time": float(series.quantile(0.95)),
        "row_count": row_count,
    }


# ----------------------------------------------------------------------------------------------------
# _action_pool_from_decision
# Purpose (simple): Build a unique, allowlisted action pool from top bottlenecks.
# Loop stage(s): Decide (candidate generation)
# Inputs: `decision` (recommend output), `baseline_config` (dict)
# Outputs: (action_pool, notes) where action_pool is a list of action dicts
# Why it exists: Keeps candidate search bounded to safe, explainable actions.
# Example input/output: top_bottlenecks=["scan_wait"] -> action_pool=[{"param": "num_scanners", ...}]
# ----------------------------------------------------------------------------------------------------
def _action_pool_from_decision(
    decision: Dict[str, object],
    baseline_config: Dict[str, object],
) -> Tuple[List[dict], List[str]]:
    notes: List[str] = []
    top_bottlenecks = decision.get("top_bottlenecks") or []
    action_pool: List[dict] = []
    seen_params = set()

    for bottleneck in top_bottlenecks:
        stage = bottleneck.get("stage")
        if not stage:
            continue
        actions = ACTION_MAP.get(stage, [])
        if not actions:
            notes.append(f"No allowlisted actions for stage: {stage}.")
            continue
        for action in actions:
            param = action.get("param")
            delta = action.get("delta")
            if delta != 1:
                notes.append(f"Skipped non-+1 delta action for param: {param}.")
                continue
            if param not in ALLOWED_PARAMETERS:
                notes.append(f"Skipped non-allowlisted param: {param}.")
                continue
            if param not in baseline_config:
                notes.append(f"Skipped action with missing baseline key: {param}.")
                continue
            if param in seen_params:
                continue
            action_pool.append(
                {
                    "stage": stage,
                    "action": action.get("action"),
                    "param": param,
                    "delta": delta,
                    "min": action.get("min"),
                    "max": action.get("max"),
                    "rationale": action.get("rationale", ""),
                }
            )
            seen_params.add(param)

    return action_pool, notes


# ----------------------------------------------------------------------------------------------------
# _build_candidate_bundles
# Purpose (simple): Generate bounded action bundles (including empty) under guardrails.
# Loop stage(s): Decide (candidate generation)
# Inputs: action_pool, max_actions, max_total_delta, max_candidates
# Outputs: list of action bundles (each bundle is a list of action dicts)
# Why it exists: Turns a small action pool into a tiny, auditable search space.
# Example input/output: action_pool=[A, B], max_actions=2 -> [[], [A], [B], [A,B]]
# ----------------------------------------------------------------------------------------------------
def _build_candidate_bundles(
    action_pool: List[dict],
    max_actions: int,
    max_total_delta: int,
    max_candidates: int,
) -> List[List[dict]]:
    bundles: List[List[dict]] = []
    seen_param_sets = set()

    for size in range(0, max_actions + 1):
        for combo in combinations(action_pool, size):
            total_delta = sum(int(action.get("delta", 0)) for action in combo)
            if total_delta > max_total_delta:
                continue
            param_set = tuple(sorted(action.get("param") for action in combo))
            if param_set in seen_param_sets:
                continue
            seen_param_sets.add(param_set)
            bundles.append(list(combo))
            if len(bundles) >= max_candidates:
                return bundles

    if not bundles:
        bundles.append([])
    return bundles


# ----------------------------------------------------------------------------------------------------
# _aggregate_replications
# Purpose (simple): Aggregate per-seed stats into mean and p95 objectives.
# Loop stage(s): Decide (candidate scoring)
# Inputs: list of per-seed stats dicts
# Outputs: aggregate dict with mean_total_time, p95_total_time, replications, p95_spread_ratio
# Why it exists: Produces a single comparable score per candidate.
# Aggregation note: p95_total_time is computed per seed, then averaged (mean of per-seed p95s).
# Example input/output: per_seed=[{"p95_total_time": 50}, {"p95_total_time": 60}] -> p95_total_time=55.0
# ----------------------------------------------------------------------------------------------------
def _aggregate_replications(per_seed: List[dict]) -> Dict[str, float | int | None]:
    means = [row.get("mean_total_time") for row in per_seed if row.get("mean_total_time") is not None]
    p95s = [row.get("p95_total_time") for row in per_seed if row.get("p95_total_time") is not None]
    if not means or not p95s:
        return {
            "mean_total_time": None,
            "p95_total_time": None,
            "replications": len(per_seed),
            "p95_spread_ratio": None,
        }
    mean_total = float(sum(means) / len(means))
    mean_p95 = float(sum(p95s) / len(p95s))
    p95_spread_ratio = None
    if len(p95s) >= 2 and mean_p95 > 0:
        p95_spread_ratio = float((max(p95s) - min(p95s)) / mean_p95)
    return {
        "mean_total_time": mean_total,
        "p95_total_time": mean_p95,
        "replications": len(per_seed),
        "p95_spread_ratio": p95_spread_ratio,
    }


# ----------------------------------------------------------------------------------------------------
# _evaluate_candidate_bundle
# Purpose (simple): Apply a bundle, run replications, and compute objective stats.
# Loop stage(s): Decide (candidate evaluation)
# Inputs: bundle_actions, baseline_config, seeds, runner, max_actions, max_total_delta
# Outputs: candidate dict with overrides, per-seed stats, aggregate stats, and notes
# Why it exists: Encapsulates the per-candidate scoring logic.
# Example input/output: bundle=[{"param": "num_scanners", "delta": 1}], seeds=[123,124] -> metrics dict.
# ----------------------------------------------------------------------------------------------------
def _evaluate_candidate_bundle(
    bundle_actions: List[dict],
    baseline_config: Dict[str, object],
    seeds: List[int],
    runner: Runner,
    max_actions: int,
    max_total_delta: int,
) -> Dict[str, object]:
    notes: List[str] = []

    try:
        overrides, applied_actions = apply_actions(
            baseline_config,
            bundle_actions,
            max_actions=max_actions,
            max_total_delta=max_total_delta,
        )
    except ValueError as exc:
        notes.append(f"apply_actions_failed: {exc}")
        return {
            "bundle_actions": bundle_actions,
            "applied_actions": [],
            "overrides": {},
            "per_seed": [],
            "aggregate": {"mean_total_time": None, "p95_total_time": None, "replications": 0},
            "notes": notes,
        }

    try:
        merged_config = apply_overrides(baseline_config, overrides)
    except ValueError as exc:
        notes.append(f"override_validation_failed: {exc}")
        return {
            "bundle_actions": bundle_actions,
            "applied_actions": applied_actions,
            "overrides": overrides,
            "per_seed": [],
            "aggregate": {"mean_total_time": None, "p95_total_time": None, "replications": 0},
            "notes": notes,
        }

    per_seed: List[dict] = []
    for seed in seeds:
        try:
            df = runner(merged_config, seed)
        except Exception as exc:
            notes.append(f"runner_failed_seed_{seed}: {exc}")
            return {
                "bundle_actions": bundle_actions,
                "applied_actions": applied_actions,
                "overrides": overrides,
                "per_seed": [],
                "aggregate": {"mean_total_time": None, "p95_total_time": None, "replications": 0},
                "notes": notes,
            }
        stats = _summarize_total_time(df)
        if stats["mean_total_time"] is None or stats["p95_total_time"] is None:
            notes.append("missing_total_time_metrics")
            return {
                "bundle_actions": bundle_actions,
                "applied_actions": applied_actions,
                "overrides": overrides,
                "per_seed": [],
                "aggregate": {"mean_total_time": None, "p95_total_time": None, "replications": 0},
                "notes": notes,
            }
        per_seed.append({"seed": seed, **stats})

    aggregate = _aggregate_replications(per_seed)
    return {
        "bundle_actions": bundle_actions,
        "applied_actions": applied_actions,
        "overrides": overrides,
        "per_seed": per_seed,
        "aggregate": aggregate,
        "notes": notes,
    }


# ----------------------------------------------------------------------------------------------------
# _choose_best_candidate
# Purpose (simple): Pick the best candidate by p95, then mean, then fewer actions.
# Loop stage(s): Decide (selection)
# Inputs: list of candidate dicts
# Outputs: selected candidate dict
# Why it exists: Makes tie-breaks explicit and auditable.
# Example input/output: candidates=[A(p95=50), B(p95=55)] -> A
# ----------------------------------------------------------------------------------------------------
def _choose_best_candidate(candidates: List[dict]) -> dict:
    valid = [
        candidate
        for candidate in candidates
        if candidate.get("aggregate", {}).get("p95_total_time") is not None
    ]
    if not valid:
        raise RuntimeError("No valid candidates with objective metrics.")
    return sorted(
        valid,
        key=lambda item: (
            item["aggregate"]["p95_total_time"],
            item["aggregate"]["mean_total_time"],
            len(item.get("bundle_actions") or []),
        ),
    )[0]


# ----------------------------------------------------------------------------------------------------
# _write_candidate_artifacts
# Purpose (simple): Write candidate evaluation artifacts for human audit.
# Loop stage(s): Decide (artifacting for HITL review)
# Inputs: out_dir, candidates, selected, objective, notes
# Outputs: None (writes JSON + Markdown)
# Why it exists: Provides a lightweight audit trail for the HITL approval step.
# Example input/output: out_dir=outputs/demo -> candidates.json + selected_candidate.json + copilot_brief.md
# ----------------------------------------------------------------------------------------------------
def _write_candidate_artifacts(
    out_dir: Path,
    candidates: List[dict],
    selected: dict,
    objective: str,
    notes: List[str],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    candidates_payload = {
        "objective": objective,
        "candidates": candidates,
        "notes": notes,
    }
    (out_dir / "candidates.json").write_text(json.dumps(candidates_payload, indent=2), encoding="utf-8")

    selected_payload = {
        "objective": objective,
        "selected": selected,
    }
    (out_dir / "selected_candidate.json").write_text(json.dumps(selected_payload, indent=2), encoding="utf-8")

    baseline_candidate = next(
        (candidate for candidate in candidates if not candidate.get("bundle_actions")),
        None,
    )
    baseline_agg = (baseline_candidate or {}).get("aggregate", {})
    selected_agg = selected.get("aggregate", {})
    baseline_p95 = baseline_agg.get("p95_total_time")
    selected_p95 = selected_agg.get("p95_total_time")
    delta_p95 = None
    if baseline_p95 is not None and selected_p95 is not None:
        delta_p95 = selected_p95 - baseline_p95

    lines = [
        "# Analyst Copilot Brief",
        "",
        "This brief summarizes the bounded candidate evaluation from the Decide stage.",
        "",
        f"- Objective: {objective}",
        f"- Selected actions: {len(selected.get('bundle_actions') or [])}",
    ]
    if selected.get("bundle_actions"):
        lines.append("- Selected bundle:")
        for action in selected.get("bundle_actions") or []:
            lines.append(
                f"  - {action.get('stage')}: {action.get('param')} (+{action.get('delta')})"
            )
    else:
        lines.append("- Selected bundle: none (baseline)")

    if selected_p95 is not None:
        lines.append(f"- Selected p95_total_time (avg of replications): {selected_p95:.2f}")
    if delta_p95 is not None:
        lines.append(f"- Delta vs baseline p95_total_time: {delta_p95:.2f}")

    spread_ratio = selected_agg.get("p95_spread_ratio")
    if spread_ratio is not None:
        lines.append(f"- Replication p95 spread ratio: {spread_ratio:.2f}")
        lines.append(
            "- Uncertainty note: higher spread ratios suggest instability; consider more replications."
        )

    if notes:
        lines.append("")
        lines.append("Notes:")
        for note in notes:
            lines.append(f"- {note}")

    (out_dir / "copilot_brief.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------------------------------
# select_best_candidate
# Purpose (simple): Generate and score bounded action bundles, then select the best one.
# Loop stage(s): Decide (candidate evaluation)
# Inputs: diagnostics, baseline_config, guardrails (max_actions/max_total_delta), seeds, objective, runner, out_dir
# Outputs: dict with selected_overrides, selected_actions, candidates, objective, notes
# Why it exists: Replaces single-shot recommendations with a small, auditable search.
# Example input/output: seeds=[123,124], max_actions=2 -> {"selected_overrides": {...}, "candidates": [...]}
# ----------------------------------------------------------------------------------------------------
def select_best_candidate(
    diagnostics: Dict[str, object],
    baseline_config: Dict[str, object],
    *,
    max_actions: int = MAX_ACTIONS_DEFAULT,
    max_total_delta: int = MAX_TOTAL_DELTA_DEFAULT,
    seeds: List[int],
    objective: str = DEFAULT_OBJECTIVE,
    runner: Optional[Runner] = None,
    out_dir: Optional[Path] = None,
) -> Dict[str, object]:
    notes: List[str] = []
    if not seeds:
        raise ValueError("Seeds list must be non-empty.")
    if objective != DEFAULT_OBJECTIVE:
        notes.append(f"Unsupported objective '{objective}'; using {DEFAULT_OBJECTIVE}.")
        objective = DEFAULT_OBJECTIVE

    decision = recommend(
        diagnostics,
        max_actions=max_actions,
        max_total_delta=max_total_delta,
    )
    action_pool, pool_notes = _action_pool_from_decision(decision, baseline_config)
    notes.extend(pool_notes)

    bundles = _build_candidate_bundles(
        action_pool,
        max_actions=max_actions,
        max_total_delta=max_total_delta,
        max_candidates=MAX_CANDIDATES_DEFAULT,
    )

    confidence = float(diagnostics.get("confidence", 0.0))
    if confidence < 0.5:
        notes.append("Confidence below threshold; candidate evaluation skipped.")
        candidates = []
        for idx, bundle in enumerate(bundles):
            overrides, applied_actions = apply_actions(
                baseline_config,
                bundle,
                max_actions=max_actions,
                max_total_delta=max_total_delta,
            )
            candidates.append(
                {
                    "candidate_id": idx,
                    "bundle_actions": bundle,
                    "applied_actions": applied_actions,
                    "overrides": overrides,
                    "per_seed": [],
                    "aggregate": {"mean_total_time": None, "p95_total_time": None, "replications": 0},
                    "notes": ["evaluation_skipped_low_confidence"],
                }
            )
        selected = candidates[0] if candidates else {"bundle_actions": [], "overrides": {}, "applied_actions": []}
        if out_dir is not None:
            _write_candidate_artifacts(out_dir, candidates, selected, objective, notes)
        return {
            "selected_overrides": selected.get("overrides") or {},
            "selected_actions": selected.get("applied_actions") or [],
            "candidates": candidates,
            "objective": objective,
            "notes": notes,
        }

    if runner is None:
        runner = _default_runner

    candidates: List[dict] = []
    for idx, bundle in enumerate(bundles):
        candidate = _evaluate_candidate_bundle(
            bundle,
            baseline_config,
            seeds=seeds,
            runner=runner,
            max_actions=max_actions,
            max_total_delta=max_total_delta,
        )
        candidate["candidate_id"] = idx
        candidates.append(candidate)

    selected = _choose_best_candidate(candidates)
    spread_ratio = selected.get("aggregate", {}).get("p95_spread_ratio")
    if spread_ratio is not None and spread_ratio > P95_SPREAD_RATIO_MAX:
        instability_note = (
            f"Replication p95 spread ratio {spread_ratio:.2f} exceeds {P95_SPREAD_RATIO_MAX:.2f}; "
            "results may be unstable."
        )
        selected.setdefault("notes", []).append(instability_note)
        notes.append(instability_note)
        if out_dir is not None:
            _write_candidate_artifacts(out_dir, candidates, selected, objective, notes)
        raise RuntimeError(instability_note)

    if out_dir is not None:
        _write_candidate_artifacts(out_dir, candidates, selected, objective, notes)

    return {
        "selected_overrides": selected.get("overrides") or {},
        "selected_actions": selected.get("applied_actions") or [],
        "candidates": candidates,
        "objective": objective,
        "notes": notes,
    }


# ----------------------------------------------------------------------------------------------------
# Closing summary
#
# This module keeps the Decide stage bounded and auditable by:
# - turning bottlenecks into a small action pool,
# - evaluating a capped set of candidate bundles,
# - selecting the best bundle by p95 then mean, with tie-breaks,
# - and emitting lightweight artifacts for the HITL approval step.
# ----------------------------------------------------------------------------------------------------

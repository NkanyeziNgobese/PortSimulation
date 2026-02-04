# ====================================================================================================
# Walkthrough - Bounded Agentic Bottleneck Loop (Option B Demo)
#
# This script is the Option B "orchestrator": it wires together the simulation runner + a small agent
# pipeline to do one bounded "recommend -> apply -> re-run -> compare" pass.
#
# Loop stages (one pass):
#   1) Observe  -> run a baseline simulation and collect KPIs
#   2) Diagnose -> analyze KPIs to find the biggest time contributors (bottlenecks)
#   3) Decide   -> recommend a small, guardrailed set of actions
#   4) Apply    -> convert actions into concrete config overrides (still guardrailed)
#   5) Re-run   -> run the simulation again with the same seed + overrides
#   6) Compare  -> compute KPI deltas and write a human-readable summary
#
# HITL gate (not a new stage):
# - After Decide and before Apply, we optionally require Analyst Copilot approval.
#
# Where this sits in the system:
# - Orchestrates `scripts/run_simulation.py` (runs the sim and writes outputs)
# - Uses `src/agent/*` for `diagnose_kpis_path`, `recommend`, `select_best_candidate`, `compare_kpis`
#   (apply_actions runs indirectly inside the candidate evaluator)
# - The simulation core lives under `src/sim/*` and is called indirectly by the runner.
#
# Key artifacts under the output directory (`--out`):
# - `decision.json` (diagnostics + agent decision + guardrails)
# - `candidates.json` (bounded candidate bundles + per-seed metrics)
# - `selected_candidate.json` (winner summary + objective stats)
# - `copilot_brief.md` (Analyst Copilot summary for HITL review)
# - `overrides.json` (applied config changes; only if we actually apply)
# - `comparison.json`, `comparison.csv` (baseline vs after KPIs; only if re-run happens)
# - `agentic_summary.md` (scroll-friendly demo summary)
# - `baseline/` and `after/` runs with `metadata.json`, `kpis.csv`, plots, `run.log`, etc.
#
# Guardrails (intentional bounds for a demo):
# - Bounded actions only (apply at most `--max-actions`, and keep deltas within guardrails)
# - Bounded candidate evaluation (cap candidates and replications for speed)
# - Deterministic comparison (baseline and after use the same seed)
# - Single iteration (no repeated search / optimization loop)
# - Low confidence (< 0.5) -> no-apply (still writes decision + summary)
# - Human-in-the-loop approval gate before Apply (unless --auto-apply)
#
# Notes:
# - Seed + determinism:
#   - A "seed" is a number that initializes the pseudo-random number generator (PRNG).
#   - Determinism here means: same code + same config + same seed => reproducible outputs.
#   - We reuse the SAME seed for baseline and after so this is a fair A/B comparison where only the
#     overrides change (not the random noise).
#   - Nuance: same seed does NOT guarantee identical per-entity samples if overrides change event ordering
#     and therefore change the order/number of RNG draws.
#       - Concrete example (Option B demo stack):
#             baseline num_loaders=2 -> after num_loaders=3 (delta +1). With more loaders, some containers
#             wait less, start service earlier, and trigger service-time draws sooner. That shifts which RNG
#             draw gets assigned to which container, even with the same seed.
#       - Interview takeaway:
#             Same seed makes the run reproducible for a given config, but changing capacities can shift RNG draw order.
#             That's why we compare aggregate KPIs rather than expecting identical per-container traces.
# - Confidence:
#   - In this demo, "confidence" means data completeness (schema/column coverage), NOT model accuracy.
#   - Low confidence means we do not have enough evidence to recommend/apply changes.
# - Tail metrics (p95):
#   - Congestion creates long tails (a few cases get very delayed).
#   - We report mean and p95 together to show both the typical case and the painful tail.
#
# Failure modes and recovery :
# +---------------------------------+-----------+------------------------------+-------------------------------+---------------------------+
# | Failure mode                    | Stage     | Detection                    | Recovery                      | Artifact produced         |
# +---------------------------------+-----------+------------------------------+-------------------------------+---------------------------+
# | Missing baseline outputs        | Observe   | kpis.csv missing/unreadable  | Stop; re-run baseline         | none (baseline failed)    |
# | Missing required KPIs           | Diagnose  | missing_columns -> low conf  | Avoid auto-apply              | decision.json, summary.md |
# | Low confidence (< 0.5)          | Decide    | confidence threshold check   | Stop after decision           | decision.json, summary.md |
# | Candidate evaluation failed     | Decide    | search error / invalid runs  | Stop and report               | decision.json, summary.md |
# | Action bounds exceeded          | Apply     | max_actions/total_delta/min  | Skip/abort apply safely       | decision.json, summary.md |
# | Non-determinism / instability   | Decide    | p95 spread ratio too wide    | Warn and stop                 | decision.json, summary.md |
# | Output dir not writable         | Observe   | mkdir/write error            | Abort and report path         | none (write failed)       |
# +---------------------------------+-----------+------------------------------+-------------------------------+---------------------------+
#
# 
# These failure modes are deliberate guardrails: if evidence is missing, metrics are incomplete, or
# reproducibility is questionable, we stop early and return a safe recommendation-only artifact.
#
# CLI entrypoint: how to run this loop
# - Example command:
#   python scripts/run_agentic_apply_demo.py --seed-start 123 --replications 3 --max-actions 2 --out outputs/agentic_demo
# - --seed-start: determinism across baseline and after (also seeds candidate evaluation)
# - --seed: legacy alias for --seed-start
# - --replications: number of seeds for bounded candidate evaluation
# - --max-actions: governance cap on how many changes we will apply
# - --out: artifact folder for auditability (decision.json, overrides.json, comparison.json, summary)
# - --auto-apply: skip the approval prompt (useful for demos/CI)
# - --no-input: never call input(); stops safely after writing artifacts
#
# CLI -> Loop mapping
# - Running this script triggers the full 6-stage loop.
# - Internally it calls run_simulation.run_demo(...) twice:
#   - Observe: baseline run
#   - Re-run: after run with overrides
# - It writes decision/overrides/comparison artifacts for auditability.
#
# Why one iteration + what deltas mean
# - We cap Option B at ONE iteration for safety, auditability, and clear attribution.
# - delta = change from baseline (usually +1 for resource counts).
# - Deltas are guardrails: small, interpretable patches instead of rewriting full configs.
#
# 
# We cap the loop at one iteration to keep it safe, auditable, and comparable. 
# Option B is a controlled demo: apply a small, bounded change once, then prove the impact with a deterministic rerun and a clear comparison artifact.
#
# Concrete examples:
# - Example 1 (resource): baseline num_gate_in=1, delta=+1 -> override num_gate_in=2
# - Example 2 (budget): max_total_delta=2 means we can apply at most two +1 resource increases total
#
# ASCII summary box (governance mapping):
# +------------------+-------------------------------+
# | Guardrail        | Meaning                       |
# +------------------+-------------------------------+
# | max_actions      | cap on number of changes      |
# | max_total_delta  | cap on total delta budget     |
# | delta            | change from baseline (+1)     |
# +------------------+-------------------------------+
#
# If we looped repeatedly, here is what would break down:
# - runtime (longer runs, slower reviewer feedback)
# - artifact explosion (many folders, harder audit trail)
# - explanation clarity / attribution (hard to say which change caused what)
# ====================================================================================================

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import run_simulation
from src.agent.actions import MAX_TOTAL_DELTA_DEFAULT
from src.agent.compare import compare_kpis
from src.agent.diagnose import STAGE_CANDIDATES, diagnose_kpis_path
from src.agent.recommend import recommend
from src.agent.search import select_best_candidate
from src.sim import get_scenario, scenario_to_dict

# ----------------------------------------------------------------------------------------------------
# _default_out_dir
# Purpose (simple): Pick a timestamped output folder for this run.
# Loop stage(s): Observe/Compare (logging + artifact organization)
# Inputs: `root` (repo root Path)
# Outputs: Path to `outputs/agentic_demo_YYYYMMDD_HHMMSS`
# Why it matters: Keeps runs isolated, reproducible, and easy to inspect in a demo.
# Example input/output: root=Path("repo") -> Path("repo/outputs/agentic_demo_20250101_120000")
# ----------------------------------------------------------------------------------------------------
def _default_out_dir(root: Path) -> Path:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return root / "outputs" / f"agentic_demo_{timestamp}"

# ----------------------------------------------------------------------------------------------------
# _load_kpis
# Purpose (simple): Load the KPI table produced by a simulation run.
# Loop stage(s): Observe/Compare
# Inputs: `path` to a `kpis.csv`
# Outputs: `pandas.DataFrame` of KPIs
# Why it matters: Standardizes how we read KPIs for diagnosis and comparisons.
# Example input/output: path="outputs/demo/baseline/kpis.csv" -> DataFrame with total_time column
# ----------------------------------------------------------------------------------------------------
def _load_kpis(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)

# ----------------------------------------------------------------------------------------------------
# _write_json
# Purpose (simple): Persist a small dictionary payload as pretty-printed JSON.
# Loop stage(s): Decide/Apply/Compare (artifact writing)
# Inputs: `path` (where to write), `payload` (what to write)
# Outputs: None (writes a JSON file)
# Why it matters: Makes the demo auditable - you can open the files and see what the agent decided.
# Example input/output: path="outputs/demo/decision.json", payload={"guardrails": {...}} -> JSON on disk
# ----------------------------------------------------------------------------------------------------
def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

# ----------------------------------------------------------------------------------------------------
# _format_value
# Purpose (simple): Format numeric values for the markdown summary.
# Loop stage(s): Compare (reporting)
# Inputs: `value` (float or None)
# Outputs: 2-decimal string (or "n/a")
# Why it matters: Keeps the summary readable and handles missing metrics gracefully.
# Example input/output: value=12.345 -> "12.35"
# ----------------------------------------------------------------------------------------------------
def _format_value(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.2f}"

# ----------------------------------------------------------------------------------------------------
# _build_seeds
# Purpose (simple): Build the replication seed list for candidate evaluation.
# Loop stage(s): Decide (candidate evaluation setup)
# Inputs: `seed_start` (first seed), `replications` (count)
# Outputs: List[int] seeds
# Why it matters: Replications reduce the chance of picking a brittle candidate due to seed noise.
# Example input/output: seed_start=123, replications=3 -> [123, 124, 125]
# ----------------------------------------------------------------------------------------------------
def _build_seeds(seed_start: int, replications: int) -> list[int]:
    if replications < 1:
        raise ValueError("Replications must be >= 1.")
    return list(range(seed_start, seed_start + replications))


# ----------------------------------------------------------------------------------------------------
# _missing_required_kpis
# Purpose (simple): Identify missing KPI columns that are required for confidence.
# Loop stage(s): Diagnose (quality gate for Decide/Apply)
# Inputs: `diagnostics` dict from diagnose_kpis_path
# Outputs: List[str] of missing required column names
# Why it matters: Missing required KPIs means we should avoid auto-apply.
# Example input/output: diagnostics.missing_columns=["scan_wait"] -> ["scan_wait"]
# ----------------------------------------------------------------------------------------------------
def _missing_required_kpis(diagnostics: dict) -> list[str]:
    missing = set(diagnostics.get("missing_columns", []))
    required = {"total_time", *STAGE_CANDIDATES}
    return sorted(missing.intersection(required))


# ----------------------------------------------------------------------------------------------------
# _format_action_list
# Purpose (simple): Render applied actions as a short, human-readable string.
# Loop stage(s): Decide/Apply (approval prompt + summary)
# Inputs: `actions` list from apply_actions or candidate selection
# Outputs: String summary (or "none")
# Why it matters: Keeps HITL prompts short and clear.
# Example input/output: [{"param":"num_gate_in","baseline":1,"applied":2}] -> "num_gate_in 1->2"
# ----------------------------------------------------------------------------------------------------
def _format_action_list(actions: list[dict]) -> str:
    if not actions:
        return "none"
    return "; ".join(
        f"{item.get('param')} {item.get('baseline')}->{item.get('applied')}"
        for item in actions
    )


# ----------------------------------------------------------------------------------------------------
# _prompt_for_approval
# Purpose (simple): Ask the human analyst to approve or reject the selected overrides.
# Loop stage(s): HITL gate before Apply
# Inputs: `summary_lines` (short summary strings to print)
# Outputs: True if approved, False if rejected
# Why it matters: Human-in-the-loop keeps the demo safe by default.
# Example input/output: summary_lines=["Selected actions: num_gate_in 1->2"] -> user types "y" -> True
# ----------------------------------------------------------------------------------------------------
def _prompt_for_approval(summary_lines: list[str]) -> bool:
    for line in summary_lines:
        print(line)
    try:
        response = input("Apply these overrides? (y/n) ").strip().lower()
    except EOFError:
        # Non-interactive stdin: treat as "no" to avoid hanging CI or crashing.
        return False
    return response == "y"

# ----------------------------------------------------------------------------------------------------
# _build_summary
# Purpose (simple): Write a single markdown page summarizing diagnostics, decisions, and outcomes.
# Loop stage(s): Compare (reporting)
# Inputs: `out_dir`, `diagnostics`, `decision`, `applied_actions`, `comparison` (optional)
# Outputs: None (writes `agentic_summary.md`)
# Why it matters: In an interview/demo, this is the fastest artifact to skim end-to-end.
# Example input/output: applied_actions=[{"param":"num_gate_in","baseline":1,"applied":2}] -> summary markdown file
# ----------------------------------------------------------------------------------------------------
def _build_summary(
    out_dir: Path,
    diagnostics: dict,
    decision: dict,
    applied_actions: list,
    comparison: dict | None,
) -> None:
    confidence = diagnostics.get("confidence")
    top_bottleneck = (decision.get("top_bottlenecks") or [None])[0] or {}
    bottleneck_stage = top_bottleneck.get("stage", "n/a")
    bottleneck_contrib = top_bottleneck.get("contribution")
    bottleneck_contrib_str = (
        f"{bottleneck_contrib * 100:.1f}%" if isinstance(bottleneck_contrib, (int, float)) else "n/a"
    )

    lines = [
        "# Agentic Summary (Option B Demo)",
        "",
        f"- Confidence: {confidence:.2f}" if isinstance(confidence, float) else "- Confidence: n/a",
        f"- Top bottleneck: `{bottleneck_stage}` ({bottleneck_contrib_str} of total_time)",
    ]

    guardrails = decision.get("guardrails", {})
    if guardrails:
        lines.append(
            "- Guardrails: "
            f"max_actions={guardrails.get('max_actions')}, "
            f"max_total_delta={guardrails.get('max_total_delta')}, "
            "forbidden=arrival rates/flow mix/dwell/vessel toggles/data rewrites"
        )

    if applied_actions:
        lines.append("- Applied actions:")
        for action in applied_actions:
            lines.append(
                f"  - {action.get('action')} -> {action.get('param')} "
                f"{action.get('baseline')} -> {action.get('applied')}"
            )
    else:
        lines.append("- Applied actions: none")

    if comparison:
        # Teaching note: tail metrics (p95) in plain English.
        # - p95 ("95th percentile") is the value X where 95% of cases are <= X.
        # - In congestion systems, averages can look OK while a small % suffer huge delays.
        # - We show mean (typical) AND p95 (tail) together.
        # Example: if 95% finish under 60 min but 5% take 180+ min, the mean can hide that pain,
        # while p95 makes it visible.
        metrics = comparison.get("metrics", [])
        total_row = next((row for row in metrics if row.get("metric") == "total_time"), {})
        lines.append(
            "- Baseline total_time mean/p95: "
            f"{_format_value(total_row.get('baseline_mean'))} / {_format_value(total_row.get('baseline_p95'))}"
        )
        lines.append(
            "- After total_time mean/p95: "
            f"{_format_value(total_row.get('after_mean'))} / {_format_value(total_row.get('after_p95'))}"
        )
        lines.append(
            "- Delta total_time mean/p95: "
            f"{_format_value(total_row.get('delta_mean'))} / {_format_value(total_row.get('delta_p95'))}"
        )

    summary_path = out_dir / "agentic_summary.md"
    summary_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

# ----------------------------------------------------------------------------------------------------
# run_agentic_demo
# Purpose (simple): Orchestrate a single, bounded "baseline -> diagnose -> decide -> apply -> re-run -> compare" loop.
# Loop stage(s): Observe/Diagnose/Decide/Apply/Re-run/Compare
# Inputs:
# - `out_dir`: root folder for all artifacts (baseline/, after/, and JSON/CSV/MD summaries)
# - `seed_start`: RNG seed used for baseline/after, and the first seed for candidate evaluation
# - `max_actions`: cap on how many parameter changes we are allowed to apply
# - `base_config`: optional explicit baseline config; otherwise load the repo's demo baseline scenario
# - `replications`: number of seeds to evaluate each candidate
# - `auto_apply`: if True, skip the HITL approval prompt (unless required KPIs are missing)
# - `no_input`: if True, never call input(); stop safely after writing artifacts
# Outputs: A result dict for the CLI (decision, whether we applied, applied_actions, summary path, message)
# Why it matters: This is the "Option B" demo loop in one place - a small, auditable, guardrailed agent workflow.
# Example input/output: seed_start=123, replications=3 -> {"applied": True, "summary_path": "outputs/.../agentic_summary.md"}
# ----------------------------------------------------------------------------------------------------
def run_agentic_demo(
    out_dir: Path,
    seed_start: int,
    max_actions: int,
    base_config: dict | None = None,
    *,
    replications: int = 3,
    auto_apply: bool = False,
    no_input: bool = False,
) -> dict:
    # If output path is not writable, mkdir will raise; we return a safe stop result.
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return {
            "applied": False,
            "applied_actions": [],
            "summary_path": None,
            "message": f"Output dir not writable: {exc}",
        }
    baseline_dir = out_dir / "baseline"
    after_dir = out_dir / "after"

    # Observe: pick a baseline configuration (either provided explicitly, or the demo baseline scenario).
    if base_config is None:
        base_config = scenario_to_dict(get_scenario("baseline", demo=True))

    # Decide (setup): build replication seeds for candidate evaluation.
    seeds = _build_seeds(seed_start, replications)

    # Observe: run the baseline simulation and write `baseline/kpis.csv`, `baseline/metadata.json`, logs, plots.
    #
    # Notes:
    # - The simulation uses pseudo-random sampling (arrivals, dwell times, service times).
    # - `seed_start` initializes the pseudo-random number generator (PRNG).
    # - Determinism here means: same code + same config + same seed => reproducible outputs.
    # - We reuse the same seed for baseline and after to reduce random variation in the A/B comparison.
    # - Nuance: same seed does NOT guarantee identical per-container samples if overrides change event ordering
    #   and therefore change the order/number of RNG draws.

    run_simulation.run_demo(base_config, seed=seed_start, out_dir=baseline_dir)

    # Diagnose: read the baseline KPIs and produce a diagnostics payload (incl. confidence + bottlenecks).
    kpis_path = baseline_dir / "kpis.csv"
    if not kpis_path.exists():
        return {
            "applied": False,
            "applied_actions": [],
            "summary_path": None,
            "message": f"Missing baseline outputs: {kpis_path} not found.",
        }
    diagnostics = diagnose_kpis_path(kpis_path)

    # Decide: turn diagnostics into a bounded recommendation set (and persist it for auditability).
    # Deltas are proposed here (recommendation stage): small, bounded changes from the baseline.
    decision = recommend(diagnostics, max_actions=max_actions)
    _write_json(out_dir / "decision.json", decision)

    # Confidence gate (teaching note):
    # - "confidence" here is NOT model accuracy. It is a data completeness score computed in Diagnose.
    # - Roughly: confidence = coverage_ratio([total_time] + stage_wait_columns), rounded (see src/agent/diagnose.py).
    # - Confidence is forced to 0.0 when the input is unusable (no rows, or missing total_time).
    # - If KPI columns are missing (or there are zero rows), confidence is degraded.
    # - We stop early to avoid recommending/applying changes from incomplete evidence.
    # Example: if we have total_time + 6/8 stage wait columns, confidence ~ 0.78.
    summary_path = out_dir / "agentic_summary.md"
    confidence = float(diagnostics.get("confidence", 0.0))
    missing_required = _missing_required_kpis(diagnostics)

    baseline_metadata = json.loads((baseline_dir / "metadata.json").read_text(encoding="utf-8"))
    baseline_config = baseline_metadata.get("config_used") or base_config

    max_total_delta = int(
        (decision.get("guardrails") or {}).get("max_total_delta", MAX_TOTAL_DELTA_DEFAULT)
    )

    # Decide: bounded candidate evaluation (writes candidates.json, selected_candidate.json, copilot_brief.md).
    try:
        candidate_result = select_best_candidate(
            diagnostics,
            baseline_config,
            max_actions=max_actions,
            max_total_delta=max_total_delta,
            seeds=seeds,
            objective="p95_total_time",
            out_dir=out_dir,
        )
    except Exception as exc:
        # Failure mode (Decide): candidate evaluation failed -> safe stop.
        _build_summary(out_dir, diagnostics, decision, [], None)
        return {
            "decision": decision,
            "applied": False,
            "applied_actions": [],
            "summary_path": summary_path,
            "message": f"Candidate evaluation failed: {exc}",
        }

    if confidence < 0.5:
        # Failure mode (Decide): low confidence -> recommendation-only artifacts, no apply.
        # One-iteration guardrail: we stop here to avoid compounding uncertainty.
        _build_summary(out_dir, diagnostics, decision, [], None)
        return {
            "decision": decision,
            "applied": False,
            "applied_actions": [],
            "summary_path": summary_path,
            "message": "Low confidence; rerun baseline outputs before applying overrides.",
        }

    selected_overrides = candidate_result.get("selected_overrides") or {}
    selected_actions = candidate_result.get("selected_actions") or []

    # Nothing to apply (baseline candidate selected) -> write summary and stop.
    if not selected_overrides:
        _build_summary(out_dir, diagnostics, decision, [], None)
        return {
            "decision": decision,
            "applied": False,
            "applied_actions": [],
            "summary_path": summary_path,
            "message": "No safe overrides selected; review candidate artifacts.",
        }

    # HITL approval gate (default): require approval unless --auto-apply and KPIs are complete.
    requires_approval = (not auto_apply) or bool(missing_required)
    if requires_approval:
        input_allowed = (not no_input) and sys.stdin.isatty()
        if not input_allowed:
            _build_summary(out_dir, diagnostics, decision, [], None)
            return {
                "decision": decision,
                "applied": False,
                "applied_actions": [],
                "summary_path": summary_path,
                "message": "Approval required but input is disabled; review artifacts to proceed.",
            }

        summary_lines = [
            "Analyst Copilot summary:",
            f"- Selected actions: {_format_action_list(selected_actions)}",
        ]
        selected_candidate = next(
            (
                candidate
                for candidate in candidate_result.get("candidates", [])
                if candidate.get("overrides") == selected_overrides
            ),
            None,
        )
        if selected_candidate:
            aggregate = selected_candidate.get("aggregate", {})
            mean_total = aggregate.get("mean_total_time")
            p95_total = aggregate.get("p95_total_time")
            if p95_total is not None:
                summary_lines.append(f"- Selected p95_total_time (avg): {p95_total:.2f}")
            if mean_total is not None:
                summary_lines.append(f"- Selected mean_total_time (avg): {mean_total:.2f}")
        if missing_required:
            summary_lines.append(f"- Warning: missing required KPIs: {', '.join(missing_required)}")

        approved = _prompt_for_approval(summary_lines)
        if not approved:
            _build_summary(out_dir, diagnostics, decision, [], None)
            return {
                "decision": decision,
                "applied": False,
                "applied_actions": [],
                "summary_path": summary_path,
                "message": "Approval declined; no overrides applied.",
            }

    # Apply: persist the overrides so we can inspect exactly what changed.
    _write_json(out_dir / "overrides.json", selected_overrides)

    # Re-run: run the "after" simulation with the same seed and the updated configuration.
    #
    # Teaching note (A/B comparability, nuance):
    # - We reuse the same `seed_start` so baseline and after share a comparable randomness setup.
    # - Nuance: capacity changes can change event ordering, which can change the order/number of RNG draws,
    #   so per-container samples may not match exactly even with the same seed.
    config_after = dict(baseline_config)
    config_after.update(selected_overrides)
    run_simulation.run_demo(config_after, seed=seed_start, out_dir=after_dir)

    # Compare: load KPI tables, compute deltas, and write comparison artifacts (JSON + CSV).
    baseline_df = _load_kpis(baseline_dir / "kpis.csv")
    after_df = _load_kpis(after_dir / "kpis.csv")
    comparison, comparison_df = compare_kpis(baseline_df, after_df)
    _write_json(out_dir / "comparison.json", comparison)
    comparison_df.to_csv(out_dir / "comparison.csv", index=False)
    # Failure mode (Compare, manual check): if same-seed reruns drift materially, treat results as
    # non-reproducible and stop. Manual detection: re-run with same seed/config and compare key stats.

    # Compare/Report: generate a markdown summary that ties diagnostics -> actions -> outcomes together.
    _build_summary(out_dir, diagnostics, decision, selected_actions, comparison)
    return {
        "decision": decision,
        "applied": True,
        "comparison": comparison,
        "applied_actions": selected_actions,
        "summary_path": summary_path,
        "message": "Overrides applied and comparison completed.",
    }

# ----------------------------------------------------------------------------------------------------
# parse_args
# Purpose (simple): Define the CLI for the Option B demo.
# Loop stage(s): Orchestration (not part of the simulation loop itself)
# Inputs: Command-line args (`--seed-start`, `--replications`, `--max-actions`, `--auto-apply`, `--no-input`, `--out`)
# Outputs: `argparse.Namespace`
# Why it matters: Makes the demo repeatable with the same seed and bounded action budget.
# Example input/output: ["--seed-start", "123", "--replications", "3"] -> Namespace(seed_start=123, replications=3)
# ----------------------------------------------------------------------------------------------------
def parse_args() -> argparse.Namespace:
    # Teaching note: "parse" means read CLI flags and turn them into a structured args object.
    # Teaching note: "flags" are the --named switches in the command prompt.
    parser = argparse.ArgumentParser(
        description="Run Option B agentic demo with bounded search + HITL approval."
    )
    # --seed example: --seed 123 (legacy alias for --seed-start)
    parser.add_argument("--seed", type=int, default=None)
    # --seed-start example: --seed-start 123 (first seed for replications)
    parser.add_argument("--seed-start", type=int, default=123)
    # --replications example: --replications 3 (small candidate evaluation set)
    parser.add_argument("--replications", type=int, default=3)
    # --max-actions example: --max-actions 2 (bounded changes for governance)
    parser.add_argument("--max-actions", type=int, default=2)
    # --auto-apply example: --auto-apply (skip HITL prompt)
    parser.add_argument("--auto-apply", action="store_true")
    # --no-input example: --no-input (never call input(); safe stop after artifacts)
    parser.add_argument("--no-input", action="store_true")
    # --out example: --out outputs/agentic_demo (where artifacts are written)
    parser.add_argument("--out", help="Output directory path.")
    return parser.parse_args()


# ----------------------------------------------------------------------------------------------------
# main
# Purpose (simple): CLI entrypoint that runs the demo and prints a short console summary.
# Loop stage(s): Orchestration
# Inputs: CLI args (via `parse_args`)
# Outputs: Process exit code (0 on success)
# Why it matters: One command produces a complete, interview-friendly artifact bundle under `--out`.
# Example input/output: --auto-apply -> prints applied actions and summary path, returns 0
# ----------------------------------------------------------------------------------------------------
def main() -> int:
    args = parse_args()
    # CLI args -> runtime inputs:
    # - out_dir: where artifacts are written
    # - seed_start: reproducibility across baseline/after (and candidate replications)
    # - max_actions: governance cap on changes
    out_dir = Path(args.out) if args.out else _default_out_dir(ROOT)
    seed_start = args.seed if args.seed is not None else args.seed_start
    result = run_agentic_demo(
        out_dir=out_dir,
        seed_start=seed_start,
        max_actions=args.max_actions,
        replications=args.replications,
        auto_apply=args.auto_apply,
        no_input=args.no_input,
    )
    applied_actions = result.get("applied_actions") or []
    summary_path = result.get("summary_path")
    message = result.get("message")
    # We print artifact locations so a reviewer can open and audit the outputs immediately.
    print(f"Wrote agentic demo outputs to {out_dir}")
    if applied_actions:
        print(f"Applied actions: {_format_action_list(applied_actions)}")
    else:
        print("Applied actions: none")
    if summary_path:
        print(f"Agentic summary: {summary_path}")
    if message:
        print(message)
    if summary_path is None and message:
        return 2
    return 0


# ----------------------------------------------------------------------------------------------------
# Closing notes
#
# What this script proves:
# - A bounded, auditable agent loop can identify bottlenecks from KPIs, evaluate a few safe candidates,
#   request HITL approval, apply limited changes, and show before/after impact with inspectable artifacts.
#
# What it intentionally does NOT do:
# - It does not change demand/arrivals/flow mix, toggle vessel behavior, rewrite input data, or run an
#   open-ended optimization search. It's one guardrailed iteration for a demo stack.
#
# One-line takeaway:
# - "We run baseline -> score a few safe candidates -> approve -> re-run deterministically -> quantify KPI deltas."
# ----------------------------------------------------------------------------------------------------
if __name__ == "__main__":
    raise SystemExit(main())

# ====================================================================================================
# How this file fits into the 6-stage loop (Option B demo)
#
# This test targets the DECIDE stage upgrade (bounded candidate evaluation).
# It uses an injected runner stub so we avoid heavy simulations and keep CI fast.
# ====================================================================================================

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.agent.search import select_best_candidate


# ----------------------------------------------------------------------------------------------------
# test_select_best_candidate_respects_guardrails_and_returns_candidates
# Purpose (simple): Validate candidate generation + selection respects guardrails under a stub runner.
# Loop stage(s): Decide (candidate evaluation)
# Inputs: diagnostics dict, baseline_config, injected runner, seeds
# Outputs: asserts on candidate list + selected overrides
# Why it matters: Ensures bounded search stays safe and deterministic without heavy sim runs.
# Example input/output: max_actions=2 -> selected_overrides has <=2 keys and +1 deltas.
# ----------------------------------------------------------------------------------------------------
def test_select_best_candidate_respects_guardrails_and_returns_candidates():
    diagnostics = {
        "stage_rankings": [
            {"stage": "scan_wait", "contribution": 0.4},
            {"stage": "loading_wait", "contribution": 0.3},
        ],
        "confidence": 0.9,
        "missing_columns": [],
    }
    baseline_config = {
        "num_scanners": 1,
        "num_loaders": 1,
        "yard_equipment_capacity": 1,
        "num_gate_in": 1,
        "num_gate_out": 1,
        "num_cranes": 1,
    }

    def runner_stub(config_dict: dict, seed: int) -> pd.DataFrame:
        base = 100.0
        delta_scanners = int(config_dict["num_scanners"]) - baseline_config["num_scanners"]
        delta_loaders = int(config_dict["num_loaders"]) - baseline_config["num_loaders"]
        improvement = 5.0 * (delta_scanners + delta_loaders)
        total = base - improvement + (seed % 2)
        return pd.DataFrame({"total_time": [total, total + 1.0, total + 2.0]})

    result = select_best_candidate(
        diagnostics,
        baseline_config,
        max_actions=2,
        max_total_delta=2,
        seeds=[100, 101],
        runner=runner_stub,
    )

    candidates = result.get("candidates") or []
    assert candidates
    assert any(not candidate.get("bundle_actions") for candidate in candidates)

    selected_overrides = result.get("selected_overrides") or {}
    assert len(selected_overrides) <= 2
    total_delta = sum(
        selected_overrides[key] - baseline_config[key] for key in selected_overrides
    )
    assert total_delta <= 2
    assert result.get("objective") == "p95_total_time"


# ----------------------------------------------------------------------------------------------------
# Closing summary
#
# This test exercises the Decide-stage bounded search with a stub runner, proving that the new
# candidate evaluator returns candidates and stays within guardrails without interactive input.
# ----------------------------------------------------------------------------------------------------

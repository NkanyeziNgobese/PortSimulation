# ====================================================================================================
# How this file fits into the 6-stage loop (Option B demo)
#
# This test runs the full Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare loop
# using a tiny config and auto-apply to keep CI non-interactive and fast.
# ====================================================================================================

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.sim import get_scenario, scenario_to_dict


# ----------------------------------------------------------------------------------------------------
# _load_run_agentic_demo
# Purpose (simple): Import the orchestrator function from the scripts module.
# Loop stage(s): Orchestration (test utility)
# Inputs: None
# Outputs: run_agentic_demo callable
# Why it matters: Keeps the test focused on behavior, not import paths.
# Example input/output: None -> function run_agentic_demo
# ----------------------------------------------------------------------------------------------------
def _load_run_agentic_demo():
    scripts_dir = ROOT / "scripts"
    sys.path.insert(0, str(scripts_dir))
    import run_agentic_apply_demo

    return run_agentic_apply_demo.run_agentic_demo


# ----------------------------------------------------------------------------------------------------
# test_agentic_apply_pipeline
# Purpose (simple): Verify the end-to-end pipeline writes expected artifacts without interactive input.
# Loop stage(s): Observe/Diagnose/Decide/Apply/Re-run/Compare
# Inputs: tmp_path fixture (pytest)
# Outputs: asserts on expected files and applied behavior
# Why it matters: Protects the full Option B demo path as new features are added.
# Example input/output: replications=2 -> decision.json + candidates.json + comparison.json exist.
# ----------------------------------------------------------------------------------------------------
def test_agentic_apply_pipeline(tmp_path):
    run_agentic_demo = _load_run_agentic_demo()
    base = scenario_to_dict(get_scenario("baseline", demo=True))
    base.update(
        {
            "sim_time_mins": 30,
            "max_dwell_mins": 30,
            "post_process_buffer_mins": 15,
            "ship_interarrival_mean_mins": 20.0,
            "export_interarrival_mean_mins": 25.0,
            "hourly_truck_teu_rate": [1] * 24,
        }
    )

    result = run_agentic_demo(
        out_dir=tmp_path,
        seed_start=123,
        max_actions=2,
        base_config=base,
        replications=2,
        auto_apply=True,
    )

    assert (tmp_path / "baseline" / "metadata.json").exists()
    assert (tmp_path / "baseline" / "kpis.csv").exists()
    assert (tmp_path / "decision.json").exists()
    assert (tmp_path / "candidates.json").exists()
    assert (tmp_path / "selected_candidate.json").exists()
    assert (tmp_path / "copilot_brief.md").exists()

    if result.get("applied"):
        assert (tmp_path / "after" / "metadata.json").exists()
        assert (tmp_path / "after" / "kpis.csv").exists()
        assert (tmp_path / "comparison.json").exists()


# ----------------------------------------------------------------------------------------------------
# Closing summary
#
# This test ensures the full loop can run in CI with auto-apply and still emits new decision artifacts.
# ----------------------------------------------------------------------------------------------------

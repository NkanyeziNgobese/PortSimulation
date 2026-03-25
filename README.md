# Durban Port Congestion and Efficiency Optimization (SimPy + Agentic Option B)

![Durban Port Congestion and Efficiency Optimization](docs/images/durban_port_congestion_and_efficiency_optimization.png)

This project models container congestion at the Port of Durban using a SimPy discrete-event simulation and a bounded agentic loop (Option B demo). It diagnoses bottlenecks from KPIs, evaluates a small set of candidate actions, and (with approval) applies small, safe capacity tweaks before re-running and comparing results. This is a student/analytical model only and is not an official Transnet model.

Agentic loop (bounded, one iteration): Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare. Decide now includes bounded candidate evaluation with a default HITL approval gate, and guardrails keep changes small and auditable under a fixed seed for reproducibility.

Docs: see `docs/agentic_loop_optionB.md` for the loop walkthrough.

## Quickstart (5 minutes)

Create and activate a virtual environment, install dependencies, and run the Option B demo.

```bash
python -m venv .venv
# Windows PowerShell
. .\.venv\Scripts\Activate.ps1
# macOS/Linux (bash/zsh)
source .venv/bin/activate

python -m pip install -r requirements.txt
python scripts/run_agentic_apply_demo.py --seed 123 --replications 3 --max-actions 2 --auto-apply --out outputs/agentic_demo
```

Optional (conda): create and activate an env, then run `python -m pip install -r requirements.txt`.
Default behavior requires approval; use `--auto-apply` for CI/demo automation or `--no-input` to stop safely after artifacts.

Expected outputs (trimmed):

```text
outputs/agentic_demo/
  baseline/
    kpis.csv
    metadata.json
    plots/
    run.log
  after/
    kpis.csv
    metadata.json
    plots/
    run.log
  decision.json
  candidates.json
  selected_candidate.json
  copilot_brief.md
  overrides.json
  comparison.json
  comparison.csv
  agentic_summary.md
```

Key Outputs/Artifacts (Option B demo):

| Path | Purpose |
| --- | --- |
| `outputs/agentic_demo/baseline/` | Baseline run artifacts (kpis, metadata, plots, log). |
| `outputs/agentic_demo/after/` | After-run artifacts with overrides applied. |
| `outputs/agentic_demo/decision.json` | Decide stage output (top bottlenecks + recommended actions). |
| `outputs/agentic_demo/candidates.json` | Candidate bundles with per-seed objective metrics. |
| `outputs/agentic_demo/selected_candidate.json` | Selected bundle summary (objective + overrides). |
| `outputs/agentic_demo/copilot_brief.md` | Analyst Copilot summary for HITL approval. |
| `outputs/agentic_demo/overrides.json` | Apply stage output (bounded config patch). |
| `outputs/agentic_demo/comparison.json` | Compare stage output (JSON KPI deltas). |
| `outputs/agentic_demo/comparison.csv` | Compare stage output (tabular KPI deltas). |
| `outputs/agentic_demo/agentic_summary.md` | Human-readable summary for reviewers. |

## How to review

5-minute path:
- Read `docs/agentic_loop_optionB.md`.
- Run the demo command above.
- Open `outputs/agentic_demo/agentic_summary.md` and `outputs/agentic_demo/comparison.csv`.

30-minute path:
- Inspect `scripts/run_agentic_apply_demo.py`, `scripts/run_simulation.py`, and `src/agent/`.
- Inspect `src/sim/` for the SimPy model and scenario config.
- Run `pytest -q` and re-run the demo with a different seed.

## Notebooks

- Index: `notebooks/README.md`
- Main model: `notebooks/main/durban_port_simulation.ipynb`
- Math & Physics workbook: `notebooks/math_physics/port_sim_math_physics_workbook.ipynb`
- Validation & sanity checks: `notebooks/math_physics/model_validation_sanity_checks.ipynb`

## System flow

Named flow: Bounded Agentic Bottleneck Loop (Option B Demo) with 6 stages:
Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare. The diagram below shows the loop;
see `docs/agentic_loop_optionB.md` for the full walkthrough.

```mermaid
flowchart TD
  A[Observe: baseline run] --> B[Diagnose: KPI bottlenecks]
  B --> C[Decide: recommend bounded actions]
  C --> D[Apply: validate and build overrides]
  D --> E[Re-run: apply overrides + simulate]
  E --> F[Compare: KPI deltas]
  F --> G[Artifacts: decision, overrides, comparison, summary]
```

Stage ownership (code map):
- Orchestrator: `scripts/run_agentic_apply_demo.py`
- Observe/Re-run: `scripts/run_simulation.py` and `src/sim/model.py`
- Diagnose: `src/agent/diagnose.py`
- Decide: `src/agent/recommend.py`, `src/agent/actions.py`, and `src/agent/search.py`
- Apply: `src/agent/apply.py`, `src/agent/policy.py`, and `src/sim/overrides.py`
- Compare: `src/agent/compare.py`

## Architecture (docs/)

Named flow: Bounded Agentic Bottleneck Loop (Option B Demo) with 6 stages:
Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare.

Key Docs (architecture + agentic loop):

| Doc | What it covers |
| --- | --- |
| `docs/agentic_loop_optionB.md` | Bounded Agentic Bottleneck Loop (Option B Demo) walkthrough and 6-stage flow. |
| `docs/architecture.md` | System architecture and component responsibilities. |
| `docs/agentic_loop.md` | Short summary of agentic loop variants. |
| `docs/assumptions.md` | Modeling assumptions and data scope. |
| `docs/limitations.md` | Known limitations and demo boundaries. |
| `docs/failure_modes.md` | Failure modes and recovery steps. |
| `docs/data_usage.md` | Data usage and provenance notes. |
| `docs/explainers/AGENTIC_LOOP_WALKTHROUGH.md` | Interview-style loop explanation and talk track. |

## Screenshots (evidence)

Where to find screenshots: `docs/screenshots/`.

Terminal success run:
![Terminal success run](docs/screenshots/terminal_success_run_screenshot.png)

Output artifacts proof:
![Output artifacts proof](docs/screenshots/output_artifacts_proof_screenshot.png)

Before vs after:
![Before vs after (before_and_after_screenshot.png)](docs/screenshots/before_and_after_plot_screenshot.png)

Agentic summary:
![Agentic summary](docs/screenshots/agentic_summary_screenshot.png)

## Design decisions (Option 5 focus)

- SimPy DES is a good fit for port congestion because it models queues, shared resources, and wait-time breakdowns.
- Option B is bounded to one iteration with a fixed seed to keep A/B comparisons auditable and reproducible.
- Decision stage evaluates a small candidate set and requires HITL approval by default.
- Guardrails are strict: +1 deltas, max_actions, max_total_delta, and no demand/flow/dwell/data edits.
- Interpretability is prioritized over optimality so a reviewer can trace each change to an observed bottleneck.

## Assumptions (demo stack)

- Synthetic arrivals and timings are used; this is not real Transnet/TNPA operational data.
- Demo scenarios are scaled/illustrative and intended for reproducible A/B tests.
- Option B runs one iteration for reviewer-friendliness and bounded change.
- Deterministic replay intent: the same seed is used for baseline vs after for fairness.
- Nuance: the same seed may not produce identical per-entity samples if overrides change event ordering and RNG draw order.

## Limitations (honest and interview-ready)

- The Option B loop is demo-stack only; the notebook/full-data path is not integrated into the loop.
- Bottleneck diagnosis relies on stage waits and point-in-time context (no utilization or time-series queues).
- The action map is small and deltas are bounded; some bottlenecks have no safe mapping (e.g., pre_pickup_wait).
- Financial/space constraints are not modeled; guardrails are operationally motivated, not cost-optimized.
- Event-driven sims can change RNG draw ordering across configs, so per-entity traces can differ with the same seed.
- Results are "simulation suggests", not operational advice.

## Failure modes and recovery

- Missing baseline outputs: stop and report missing `kpis.csv`; rerun the demo command and check the output path.
- Missing required KPIs: confidence is reduced; no auto-apply; add metrics or rerun the demo.
- Low confidence (<0.5): stop after decision; rerun with complete KPIs or improve instrumentation.
- Candidate evaluation failed: stop and inspect diagnostics; rerun with smaller replications or check config.
- Action bounds exceeded: apply aborts or stops; inspect decision notes and reduce total deltas.
- Non-determinism detection: if same seed/config yields inconsistent KPIs, stop and rerun; lock versions and reduce randomness.
- Output dir not writable: abort with a path error; choose a writable `--out` directory.

## Future work (guardrail-aware)

- Add financial/capex constraints as explicit optimization budgets.
- Add yard layout and space constraints (expansion vs fixed footprint).
- Add labor and shift constraints as hard limits and costs.
- Add emissions and regulatory constraints for sustainability trade-offs.
- Add utilization metrics and queue time-series for deeper diagnosis.
- Calibrate against real KPI distributions and validate against historical data.
- Add multi-iteration loops only after stronger governance, cost models, and convergence checks.

## Key files

- `scripts/run_agentic_apply_demo.py` - Option B orchestrator (full loop).
- `scripts/run_simulation.py` - deterministic demo runner (Observe/Re-run).
- `src/agent/diagnose.py` - KPI diagnostics and confidence.
- `src/agent/recommend.py` - bounded decisions and guardrails.
- `src/agent/search.py` - bounded candidate evaluation and selection.
- `src/agent/apply.py` and `src/agent/policy.py` - Apply-stage safety gate.
- `src/agent/compare.py` - before/after KPI comparisons.
- `src/sim/model.py` - SimPy core model.
- `src/sim/scenarios.py` and `src/sim/overrides.py` - config + safe overrides.
- `tests/` - automated tests.
- `docs/agentic_loop_optionB.md` - loop walkthrough.

## Additional components (optional)

- Notebook: `notebooks/main/durban_port_simulation.ipynb` for the fuller model.
- Interactive UI: `simulation/interactive_port_congestion_simulator/`.
- Data pipelines: `platform/port-ops-intelligence-platform/src/ingestion/batch/` for unit volume and KPI extraction.

## Troubleshooting

- If the CLI demo fails to write outputs, verify `--out` is writable.
- If imports fail, install dependencies from `requirements.txt`.
- If you need PDF extraction, install `requirements-optional.txt`.

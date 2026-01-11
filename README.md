# Durban Port Congestion and Efficiency Optimization (SimPy + Agentic Option B)

![Durban Port Congestion and Efficiency Optimization](docs/images/durban_port_congestion_and_efficiency_optimization.png)

This project models container congestion at the Port of Durban using a SimPy discrete-event simulation and a bounded agentic loop (Option B demo). It diagnoses bottlenecks from KPIs and applies small, safe capacity tweaks, then re-runs and compares results. This is a student/analytical model only and is not an official Transnet model.

Agentic loop (bounded, one iteration): Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare. Guardrails keep changes small and auditable under a fixed seed for reproducibility.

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
python scripts/run_agentic_apply_demo.py --seed 123 --max-actions 2 --out outputs/agentic_demo
```

Optional (conda): create and activate an env, then run `python -m pip install -r requirements.txt`.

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
  overrides.json
  comparison.json
  comparison.csv
  agentic_summary.md
```

## How to review

5-minute path:
- Read `docs/agentic_loop_optionB.md`.
- Run the demo command above.
- Open `outputs/agentic_demo/agentic_summary.md` and `outputs/agentic_demo/comparison.csv`.

30-minute path:
- Inspect `scripts/run_agentic_apply_demo.py`, `scripts/run_simulation.py`, and `src/agent/`.
- Inspect `src/sim/` for the SimPy model and scenario config.
- Run `pytest -q` and re-run the demo with a different seed.

## System flow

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
- Decide: `src/agent/recommend.py` and `src/agent/actions.py`
- Apply: `src/agent/apply.py`, `src/agent/policy.py`, and `src/sim/overrides.py`
- Compare: `src/agent/compare.py`

## Screenshots (evidence)

Where to find screenshots: `docs/screenshots/`.

Terminal success run:
![Terminal success run](docs/screenshots/terminal_success_run_screenshot.png)

Output artifacts proof:
![Output artifacts proof](docs/screenshots/output_artifacts_proof_screenshot.png)

Before vs after:
![Before vs after](docs/screenshots/before_and_after_screenshot.png)

Agentic summary:
![Agentic summary](docs/screenshots/agentic_summary_screenshot.png)

## Design decisions (Option 5 focus)

- SimPy DES is a good fit for port congestion because it models queues, shared resources, and wait-time breakdowns.
- Option B is bounded to one iteration with a fixed seed to keep A/B comparisons auditable and reproducible.
- Guardrails are strict: +1 deltas, max_actions, max_total_delta, and no demand/flow/dwell/data edits.
- Interpretability is prioritized over optimality so a reviewer can trace each change to an observed bottleneck.

## Failure modes and recovery

- Missing baseline outputs: stop and report missing `kpis.csv`; rerun the demo command and check the output path.
- Missing required KPIs: confidence is reduced; no auto-apply; add metrics or rerun the demo.
- Low confidence (<0.5): stop after decision; rerun with complete KPIs or improve instrumentation.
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
- `src/agent/apply.py` and `src/agent/policy.py` - Apply-stage safety gate.
- `src/agent/compare.py` - before/after KPI comparisons.
- `src/sim/model.py` - SimPy core model.
- `src/sim/scenarios.py` and `src/sim/overrides.py` - config + safe overrides.
- `tests/` - automated tests.
- `docs/agentic_loop_optionB.md` - loop walkthrough.

## Additional components (optional)

- Notebook: `durban_port_simulation.ipynb` for the fuller model.
- Interactive UI: `simulation/interactive_port_congestion_simulator/`.
- Data pipelines: `scripts/ingest/` for unit volume and KPI extraction.

## Troubleshooting

- If the CLI demo fails to write outputs, verify `--out` is writable.
- If imports fail, install dependencies from `requirements.txt`.
- If you need PDF extraction, install `requirements-optional.txt`.

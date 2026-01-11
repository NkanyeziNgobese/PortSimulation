# Durban Port Congestion & Efficiency Optimization (SimPy)

![Durban Port Congestion & Efficiency Optimization](docs/images/durban_port_congestion_and_efficiency_optimization.png)


This repo models container congestion at the Port of Durban using a SimPy
discrete-event simulation and includes a bounded agentic demo loop that
diagnoses bottlenecks and applies safe capacity tweaks for comparison. The
demo stack is deterministic, lightweight, and produces KPI deltas suitable for
reviewers. This is a student/analytical model only and is not an official
Transnet model.

## What this project contains

- End-to-end SimPy model of container flow: discharge, yard, scan, load, gate.
- Flow types: IMPORT, EXPORT, TRANSSHIP (split by entry source).
- Shift-calendar gating for crane and yard-equipment downtime.
- Optional vessel/berth layer with berth queues, crane pools, and discharge
  rate based on GCH productivity.
- Truck Appointment System (TAS) module for truck arrivals and slotting.
- Data ingestion scripts for unit volume Excel reports and KPI tables from PDFs.

## Reviewer paths

### 5-minute path
1. Install deps: `python -m pip install -r requirements.txt`
2. Run the bounded agentic demo:
   `python scripts/run_agentic_apply_demo.py --seed 123 --max-actions 2 --out outputs/agentic_demo`
3. Open:
   - `outputs/agentic_demo/agentic_summary.md`
   - `outputs/agentic_demo/comparison.json`
   - `outputs/agentic_demo/baseline/plots/total_time_hist.png`
   - `outputs/agentic_demo/after/plots/total_time_hist.png`
4. If you want a no-run snapshot, open `docs/agentic_examples/`.

#### Screenshots (evidence)
These screenshots are from a successful demo run and show the command,
artifacts, and before/after comparison.

- Terminal success run  
  ![Terminal success run](docs/screenshots/terminal_success_run_screenshot.png)
- Output artifacts proof  
  ![Output artifacts proof](docs/screenshots/output_artifacts_proof_screenshot.png)
- Before vs after plots  
  ![Before vs after](docs/screenshots/before_and_after_plot_screenshot.png)
- Agentic summary  
  ![Agentic summary](docs/screenshots/agentic_summary_screenshot.png)

### 30-minute path
1. Read `src/sim/model.py` and `src/sim/scenarios.py` for the demo simulation flow.
2. Read `src/agent/` (diagnose/recommend/apply/compare) and `scripts/run_agentic_apply_demo.py`.
3. Review docs: `docs/agentic_loop_optionB.md`, `docs/architecture.md`,
   `docs/assumptions.md`, `docs/failure_modes.md`.
4. Optional: explore the notebook and web dashboard for deeper context.

## Agentic Option B (bounded)

Loop: baseline -> diagnose -> bounded apply -> re-run -> compare.

Guardrails:
- Allowed params: `num_scanners`, `num_loaders`, `yard_equipment_capacity`,
  `num_gate_in`, `num_gate_out`, `num_cranes`.
- Bounds: +1 per action, max +2 total, one iteration only.
- Forbidden changes: arrivals, flow mix, dwell distributions, vessel-layer toggles,
  or any edits to `outputs/web` exports.

The demo intentionally runs a single iteration for auditability and fast review.
Multiple iterations are future work and would require stronger governance.

Claims boundary: "simulation suggests... not operational advice."
Screenshots in `docs/screenshots/` correspond to running
`python scripts/run_agentic_apply_demo.py --seed 123 --max-actions 2 --out outputs/agentic_demo`.
See `docs/agentic_loop_optionB.md` for full details and `docs/agentic_examples/`
for curated artifacts.

## Failure scenario + recovery

- If required KPI columns are missing, data is empty, or confidence < 0.5, the
  pipeline writes `decision.json` and stops without applying changes.
- Recovery: re-run the demo, verify `kpis.csv` exists, and inspect
  `outputs/agentic_demo/agentic_summary.md` for diagnostics.

## Quick demo (no Jupyter)

```bash
python scripts/run_simulation.py --scenario baseline --seed 123 --demo --out outputs/demo_baseline
```

Expected outputs:
- `outputs/demo_baseline/metadata.json` (run metadata + seed)
- `outputs/demo_baseline/kpis.csv` (container-level KPIs)
- `outputs/demo_baseline/plots/` (at least 2 plots)
- `outputs/demo_baseline/run.log` (run summary)

## Project structure

- durban_port_simulation.ipynb - primary notebook (baseline + improved runs,
  metrics, plots, validation).
- vessel_layer.py - vessel/berth + crane assignment layer (toggle-driven).
- vessel_params.py - vessel-layer parameters with assumption tags.
- VESSEL_LAYER_NOTES.md - short notes on the vessel layer, toggles, and
  assumptions.
- truck_tas.py - Truck Appointment System (TAS) arrivals + truck process.
- scripts/run_simulation.py - deterministic CLI demo runner.
- src/sim/ - lightweight simulation package used by the demo runner.
- scripts/ingest/ingest_unit_volume_reports.py - Excel unit volume ingestion.
- scripts/ingest/ingest_port_terminals_kpis.py - PDF KPI extraction pipeline.
- data/processed/unit_volume/ - cleaned unit-volume outputs + dictionary/log.
- data/processed/port_terminals_kpis/ - KPI extraction outputs + log.
- simulation/interactive_port_congestion_simulator/ - optional UI prototype.
- figures/ - saved plots per run under run_YYYYMMDD_HHMMSS/.
- docs/ - reviewer-facing architecture, assumptions, and data usage notes.
- requirements.txt - pinned environment for reproducibility.

## Interactive simulator (visuals)

The interactive dashboard lives in `simulation/interactive_port_congestion_simulator/`.
Use it to explore baseline vs improved performance after exporting web outputs.
Detailed run instructions are in `simulation/interactive_port_congestion_simulator/README.md`.

![Interactive header and data status](simulation/interactive_port_congestion_simulator/images/interactive_head.png)
![Scenario KPI summary](simulation/interactive_port_congestion_simulator/images/interactive_scenario_kpi.png)
![Distribution charts](simulation/interactive_port_congestion_simulator/images/interactive_distribution.png)
![Long-tail diagnostics](simulation/interactive_port_congestion_simulator/images/interactive_long_tail_diagnostics.png)
![Bottleneck ranking](simulation/interactive_port_congestion_simulator/images/interactive_bottleneck_ranking.png)
![Sources and assumptions](simulation/interactive_port_congestion_simulator/images/interactive_sources.png)

## Reproducibility and installation

Install pinned dependencies:
```bash
python -m pip install -r requirements.txt
```

Optional PDF fallback (if you want Camelot extraction):
```bash
python -m pip install -r requirements-optional.txt
```

Notes:
- `PyYAML` is unpinned because it was not installed in the environment used to capture versions.
- `camelot-py` is optional and kept in `requirements-optional.txt`.

## Data pipelines

### Unit volume ingestion (Excel)
Converts monthly unit-volume Excel reports into a unified dataset used by the
truck arrival profile in the simulation.
```bash
python scripts/ingest/ingest_unit_volume_reports.py
```
Outputs are written to data/processed/unit_volume/ (CSV, parquet, dictionary,
and ingestion_log.json).

### Port terminals KPI ingestion (PDF)
Extracts KPI tables from annual PDF reports into a tidy dataset:
```bash
python scripts/ingest/ingest_port_terminals_kpis.py
```
Outputs are written to data/processed/port_terminals_kpis/.

## How to run the simulation

### CLI demo (fast, no Jupyter)
```bash
python scripts/run_simulation.py --scenario baseline --seed 123 --demo --out outputs/demo_baseline
```

### Notebook (full model)
Minimal path to get a baseline run and plots:
1. Open `durban_port_simulation.ipynb`.
2. Keep `USE_VESSEL_LAYER = False` for the default direct-arrivals mode.
3. Run all cells top-to-bottom.
4. Check `figures/` for the latest `run_YYYYMMDD_HHMMSS/` output folder.

Key toggles live in the Global Parameters cell:
- `USE_VESSEL_LAYER`: switch between direct container arrivals and vessel-driven batch arrivals.
- `ENABLE_ANCHORAGE_QUEUE`, `INCLUDE_MARINE_DELAYS`: vessel-layer options.
- `P_IMPORT`, `P_EXPORT`, `P_TRANSSHIP`: flow mix probabilities.
- Shift calendar parameters (e.g., `SHIFT_LENGTH_MINS`) affect crane/yard downtime.

### Baseline vs improved runs
The notebook runs:
- Baseline (current dwell + resources).
- Improved dwell (alternative dwell assumptions + aligned shifts).

Important: customs hold and rebooking logic are defined in helpers/notes but are
not yet wired into the main container flow, so "improved" is currently a
parameter-level comparison rather than a full behavioral change.
Both runs produce DataFrames and comparison plots.

### TAS (Truck Appointment System)
Run the Truck + TAS Simulation (Phase 2) section in the notebook to
simulate truck slotting, staging waits, and terminal TTT (turnaround time).

## Outputs and KPIs

Key DataFrames created in the notebook:
- df / df_improved: container metrics (arrival, yard entry/exit, scan/load
  queues, gate events, etc.).
- df_trucks: truck metrics (turnaround, gate waits, loading waits).
- df_vessels_base / df_vessels_improved: vessel metrics (berth waits,
  cranes assigned, discharge times).

Common KPI columns:
- total_time, yard_dwell, dwell_terminal
- scan_wait, loading_wait, gate_wait
- yard_equipment_wait
- pre_pickup_wait, ready_to_pickup_wait

## Demo outputs (CLI)

Running the CLI demo writes:
- `outputs/demo_baseline/metadata.json`: run metadata including seed and config summary
- `outputs/demo_baseline/kpis.csv`: container-level KPIs from the demo run
- `outputs/demo_baseline/plots/`: at least two plots (total time + queue proxy)
- `outputs/demo_baseline/run.log`: run summary and file paths

## Agentic (Option A): Bottleneck diagnostics & recommendations

Run:
```bash
python scripts/run_agentic_recommend.py --input outputs/web/baseline.json --out outputs/agentic_runs/demo_baseline
```

Outputs:
- `outputs/agentic_runs/demo_baseline/diagnostics.json`
- `outputs/agentic_runs/demo_baseline/decision.json`
- `outputs/agentic_runs/demo_baseline/agentic_summary.md`

If `outputs/web/baseline.json` is missing, point `--input` to a demo KPI file
(e.g., `outputs/demo_baseline/kpis.csv`).

## Agentic Option B (Demo): Auto-apply bounded interventions

Run:
```bash
python scripts/run_agentic_apply_demo.py --seed 123 --max-actions 2 --out outputs/agentic_demo
```

Outputs:
- `outputs/agentic_demo/baseline/metadata.json`
- `outputs/agentic_demo/baseline/kpis.csv`
- `outputs/agentic_demo/baseline/plots/`
- `outputs/agentic_demo/decision.json`
- `outputs/agentic_demo/after/metadata.json`
- `outputs/agentic_demo/after/kpis.csv`
- `outputs/agentic_demo/after/plots/`
- `outputs/agentic_demo/comparison.json`
- `outputs/agentic_demo/comparison.csv`
- `outputs/agentic_demo/agentic_summary.md`

## Docs

Reviewer-facing docs live under `docs/`:
- `docs/agentic_loop_optionB.md`
- `docs/agentic_examples/`
- `docs/submission_checklist.md`
- `docs/architecture.md`
- `docs/assumptions.md`
- `docs/limitations.md`
- `docs/sources.md`
- `docs/failure_modes.md`
- `docs/results_summary.md`
- `docs/data_usage.md`

## Trade-offs

- The CLI demo uses scaled timings and synthetic arrivals for speed, so it is not a calibration run.
- The notebook retains richer logic and plots but requires Jupyter and larger datasets.

## Limitations and planned work

- Customs hold and rebooking logic are defined in helper functions but are not wired into the main flow.
- Some vessel-layer parameters were previously tied to a missing source file; they remain assumptions.
- The CLI demo does not cover vessel/berth logic or TAS; those remain notebook-only for now.
See `docs/limitations.md` for the full list.

## Data availability (expected outputs)

File | Producer | Notes
--- | --- | ---
data/processed/unit_volume/unit_volume_long.csv | scripts/ingest/ingest_unit_volume_reports.py | Used for truck arrival profile
data/processed/unit_volume/unit_volume_wide.csv | scripts/ingest/ingest_unit_volume_reports.py | Optional monthly totals
data/processed/unit_volume/unit_volume.parquet | scripts/ingest/ingest_unit_volume_reports.py | Optional parquet output
data/processed/unit_volume/data_dictionary.md | scripts/ingest/ingest_unit_volume_reports.py | Column dictionary
data/processed/unit_volume/ingestion_log.json | scripts/ingest/ingest_unit_volume_reports.py | File-by-file ingest log
data/processed/port_terminals_kpis/port_terminals_kpis_long.csv | scripts/ingest/ingest_port_terminals_kpis.py | KPI long format
data/processed/port_terminals_kpis/cleaned_port_terminals_kpis_long.csv | manual/cleaning | Optional cleaned KPI output
data/processed/port_terminals_kpis/ingestion_log.json | scripts/ingest/ingest_port_terminals_kpis.py | KPI ingest log

See `docs/data_usage.md` for the mapping between ingestion configs and raw data paths under `$backup/`.

## Modeling notes and assumptions

- Assumption tags are called out in `durban_port_simulation.ipynb` and
  `vessel_params.py`. Parameters that previously referenced a missing source
  file are now marked as assumptions.
- If unit-volume data is missing, the truck arrival profile falls back to a
  synthetic hourly shape (TRUCK_TEU_BASE_RATE).
- Vessel layer uses a TEU-per-move conversion factor until the unit-volume data
  is fully cleaned.

## Troubleshooting

- If Excel ingestion fails, install openpyxl or xlrd.
- If parquet writes fail, install pyarrow.
- If KPI PDF extraction fails, install pdfplumber (or camelot-py as fallback).
- If truck arrivals look flat, verify
  data/processed/unit_volume/unit_volume_long.csv exists and update
  TRUCK_ARRIVAL_DATA_PATH in the notebook.
- If the CLI demo fails to write outputs, check the `--out` path is writable.
- If module imports fail, install dependencies from `requirements.txt`.

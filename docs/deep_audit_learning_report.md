# Deep Audit and Learning Extraction Report

Audit date: 2026-03-25

Scope:
- Entire repository at the current workspace state, including the simulation stack, notebook stack, interactive UI, nested data platform, tests, docs, outputs, and representative generated artifacts.
- Verification performed during this audit:
  - `pytest -q` -> 6 passed.
  - Live end-to-end demo run:
    - `python scripts/run_agentic_apply_demo.py --seed 123 --replications 2 --max-actions 2 --auto-apply --out outputs/_audit_live_demo`

Evidence policy:
- Statements without an `Inference:` label are grounded in directly inspected files, generated artifacts, or commands run during the audit.
- `Inference:` labels mark interpretation, generalization, or extrapolation beyond what is explicitly encoded.

---

## 1. Project Identity

### What this specific project is trying to do

This repository is a multi-layer port-operations project centered on congestion analysis at Durban Container Terminal. In its current executable core, it uses a SimPy discrete-event simulation to model container flow through cranes, yard capacity, yard equipment, scanners, loaders, gate-in, and gate-out, then applies a bounded agentic loop that:
- runs a baseline simulation,
- diagnoses bottlenecks from KPI outputs,
- evaluates a small set of safe capacity actions,
- optionally applies small overrides,
- re-runs with the same seed,
- and compares before/after KPI distributions.

Primary evidence:
- `README.md`
- `scripts/run_simulation.py`
- `scripts/run_agentic_apply_demo.py`
- `src/sim/model.py`
- `src/agent/*`

### What real-world problem it models

The project models congestion in a container-terminal system where delays can emerge from:
- berth or crane discharge constraints,
- yard storage pressure,
- yard equipment contention,
- scanning queues,
- truck pickup synchronization,
- loading bottlenecks,
- gate processing capacity,
- and long dwell times.

The Durban domain is explicit in:
- the notebook narrative,
- the benchmark notes,
- the platform data sources,
- and the UI/docs language.

### What kind of system it is

It is best described as a layered system with three related but not fully unified products:

| Layer | What it is |
| --- | --- |
| CLI demo simulation | Lightweight, synthetic, deterministic SimPy model in `src/sim` |
| Notebook exploration model | Richer exploratory model with vessel and truck appointment layers in `notebooks/main/durban_port_simulation.ipynb`, `vessel_layer.py`, and `truck_tas.py` |
| Data platform | Nested ingestion/contract layer in `platform/port-ops-intelligence-platform/` for producing processed operational data |

### Intended outputs, decisions, and insights

The repository is designed to produce:
- row-level KPI tables (`kpis.csv`),
- run metadata (`metadata.json`),
- plots,
- bottleneck diagnostics,
- bounded action recommendations,
- candidate evaluation artifacts,
- before/after comparisons,
- notebook figures,
- processed port KPI and unit-volume datasets,
- and a browser dashboard for previously exported notebook results.

The decision type is not "global optimization" in the strict OR sense. It is "bounded intervention selection under auditable guardrails."

### Concise summary of the project itself

This is a Durban port congestion case study implemented as:
- a simulation model,
- a decision-support wrapper,
- an exploratory notebook environment,
- a supporting ingestion platform,
- and a learning/demo artifact bundle.

### Why this is a strong case study for simulation and congestion optimization generally

It is useful beyond ports because it exposes several transferable truths:
- congestion is usually an interaction problem, not a single-machine problem;
- dwell and queueing can dominate service-time improvements;
- local improvements can worsen a local metric while still improving the system objective;
- reproducible simulation requires seed control, configuration control, and artifact control;
- operational decision support is safer when guardrailed and auditable;
- data quality and schema completeness materially affect how much confidence you should place in recommendations.

Inference:
- The project is especially good as a teaching case because it contains both a compact executable core and a messier exploratory frontier. That contrast teaches not only simulation, but also how simulation systems evolve.

---

## 2. Repository / Folder Map

### Top-level structure

| Path | Role | Classification | Notes |
| --- | --- | --- | --- |
| `src/sim/` | CLI demo simulation core | Source-of-truth logic | Current deterministic DES implementation |
| `src/agent/` | Diagnose / decide / search / compare logic | Source-of-truth logic | Bounded agentic loop implementation |
| `scripts/` | Executable entrypoints | Source-of-truth orchestration | Primary way to run the current demo |
| `tests/` | Automated verification | Source-of-truth verification | 6 tests passed during audit |
| `notebooks/main/` | Main exploratory notebooks | Experiment / analysis | Richer but less controlled model path |
| `notebooks/math_physics/` | Teaching notebooks | Learning / analysis | Explains formulas, sanity checks, determinism |
| `truck_tas.py` | Truck appointment subsystem | Notebook support logic | Used by notebook path, not CLI demo |
| `vessel_layer.py` | Vessel/berth subsystem | Notebook support logic | Used by notebook path, not CLI demo |
| `vessel_params.py` | Vessel parameter assumptions | Notebook support logic | Contains many explicit assumptions |
| `simulation/interactive_port_congestion_simulator/` | Static dashboard | Visualization | Reads JSON exports; does not run sim |
| `src/web_export/` | Notebook-to-web export bridge | Helper / brittle integration | Currently broken due stale notebook path |
| `platform/port-ops-intelligence-platform/` | Data platform | Separate subsystem | Ingestion, contracts, processed data |
| `figures/` | Archived plot runs | Generated outputs | Notebook-generated visuals |
| `outputs/` | Demo and agentic artifacts | Generated outputs | Gitignored generated run folders |
| `docs/` | Architecture, assumptions, limitations, explainers | Documentation | Mix of current docs and stale readiness reports |
| `.github/workflows/ci.yml` | CI | Repo automation | Runs `pytest -q` |
| `presentation_practice/` | Narrative drafts | Supporting material | Presentation-specific notes |

### What each major area is for

#### Core executable simulation stack

| Path | Purpose |
| --- | --- |
| `src/sim/scenarios.py` | Defines the `ScenarioConfig` dataclass and curated demo scenarios |
| `src/sim/model.py` | Implements the SimPy event logic, resources, queues, arrivals, and KPI production |
| `src/sim/metrics.py` | Derives KPI columns from timestamps |
| `src/sim/overrides.py` | Validates and merges safe config overrides |
| `scripts/run_simulation.py` | Runs one deterministic simulation and writes artifacts |

#### Bounded decision layer

| Path | Purpose |
| --- | --- |
| `src/agent/diagnose.py` | Bottleneck diagnosis from KPI outputs |
| `src/agent/actions.py` | Allowed parameters, guardrails, and stage-to-action mapping |
| `src/agent/recommend.py` | Converts diagnosis into recommended actions |
| `src/agent/search.py` | Builds and scores bounded candidate bundles |
| `src/agent/apply.py` | Converts selected actions into overrides |
| `src/agent/compare.py` | Produces before/after distribution summaries |
| `scripts/run_agentic_apply_demo.py` | Full Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare loop |
| `scripts/run_agentic_recommend.py` | Simpler recommend-only Option A style run |

#### Exploratory and richer-model layer

| Path | Purpose |
| --- | --- |
| `notebooks/main/durban_port_simulation.ipynb` | Main notebook with fuller simulation, improved runs, sensitivity sweeps, figures, and exploratory logic |
| `notebooks/main/agentic_layer_focused_presentation.ipynb` | Short presentation notebook |
| `truck_tas.py` | Truck appointment system schedule and truck process logic |
| `vessel_layer.py` | Vessel arrival, berth selection, crane pooling, discharge logic |
| `vessel_params.py` | Vessel/berth assumptions and productivity parameters |

#### Teaching layer

| Path | Purpose |
| --- | --- |
| `notebooks/math_physics/model_validation_sanity_checks.ipynb` | Determinism, monotonicity, tail, and Little's Law style checks |
| `notebooks/math_physics/port_sim_math_physics_workbook.ipynb` | Explanatory workbook for formulas and concepts |
| `docs/rng_draw_order_example.md` | Explains why same-seed different-config runs can still change per-entity traces |

#### Visualization layer

| Path | Purpose |
| --- | --- |
| `simulation/interactive_port_congestion_simulator/index.html` | UI shell |
| `simulation/interactive_port_congestion_simulator/app.js` | Computes browser-side summary stats and charts |
| `src/web_export/export_results_for_web.py` | Intended exporter from notebook to `outputs/web/` |

#### Data platform layer

| Path | Purpose |
| --- | --- |
| `platform/port-ops-intelligence-platform/src/contracts/` | Event contract docs |
| `platform/port-ops-intelligence-platform/src/ingestion/batch/` | Batch ingestion of unit-volume Excel and KPI PDFs |
| `platform/port-ops-intelligence-platform/data/processed/` | Produced unit-volume and KPI tables |
| `platform/port-ops-intelligence-platform/data/reports/` | Raw/source reports currently present in workspace |
| `platform/port-ops-intelligence-platform/data/_backup/` | Backup copies of raw reports |
| `platform/port-ops-intelligence-platform/data/benchmarks/` | Benchmark notes used for calibration thinking |

### Source-of-truth logic vs experiments vs helpers vs outputs

#### Source-of-truth logic

- Current runnable demo: `src/sim/`, `src/agent/`, `scripts/`, `tests/`
- Current batch ingestion logic: `platform/.../src/ingestion/batch/`

#### Experiments / exploratory analysis

- `notebooks/main/durban_port_simulation.ipynb`
- `notebooks/main/agentic_layer_focused_presentation.ipynb`
- `presentation_practice/`

#### Helper or bridge scripts

- `src/web_export/export_results_for_web.py`
- `truck_tas.py`
- `vessel_layer.py`
- `vessel_params.py`

#### Generated outputs

- `outputs/`
- `figures/`
- processed ingestion outputs under `platform/.../data/processed/`

#### Raw data

- `platform/.../data/reports/`
- `platform/.../data/_backup/`

#### Processed data

- `platform/.../data/processed/unit_volume/*`
- `platform/.../data/processed/port_terminals_kpis/*`

#### Visualizations

- `simulation/interactive_port_congestion_simulator/*`
- `figures/run_*/`
- plot files inside `outputs/*/plots/`

#### Reports

- `docs/*`
- existing readiness reports under `docs/audit/` and `docs/agentic_audit/`

### Obsolete, stale, or redundant areas

| Artifact | Why it is stale or redundant |
| --- | --- |
| `docs/limitations.md` | Says CLI `improved` scenario is identical to baseline, but `src/sim/scenarios.py` now adds resources in the improved scenario |
| `src/web_export/export_results_for_web.py` | Points to `durban_port_simulation.ipynb` at repo root, but notebook now lives under `notebooks/main/`; running it currently raises `FileNotFoundError` |
| `docs/audit/DELOITTE_OPTION5_READINESS_REPORT.md` | Predates the current CLI/agentic implementation; contains now-outdated statements such as missing `requirements.txt` |
| `docs/agentic_audit/AGENTIC_OPTION_A_B_READINESS_REPORT.md` | Predates current `src/agent/*` and `scripts/run_agentic_apply_demo.py` implementation |
| `outputs/web/*` | Existing export artifacts are real files, but they currently come from a broken export path and should be treated as stale snapshots unless regenerated after fixing export |

Important documentation contradiction:
- `docs/data_usage.md` and `platform/.../data/README.md` say raw reports are "not committed" and live only under `_backup`.
- In the current workspace, raw reports also exist under `platform/.../data/reports/`.

Inference:
- The repo has evolved quickly, and the code has outpaced several of the explanatory docs. That is the main organizational risk.

---

## 3. Execution Flow

### Flow A: Current primary workflow, full Option B demo

Entry point:
- `python scripts/run_agentic_apply_demo.py --seed 123 --replications 2 --max-actions 2 --auto-apply --out outputs/_audit_live_demo`

Stages:
1. Observe
   - `scripts/run_agentic_apply_demo.py` calls `run_simulation.run_demo(...)`
   - `scripts/run_simulation.py` builds config, runs `src/sim/model.py`, writes `baseline/kpis.csv`, `baseline/metadata.json`, plots, and `run.log`
2. Diagnose
   - `src/agent/diagnose.py` loads `baseline/kpis.csv`
   - computes `mean_total_time`, `p95_total_time`, `stage_rankings`, `missing_columns`, and `confidence`
3. Decide
   - `src/agent/recommend.py` converts top bottlenecks into bounded recommendations
   - `src/agent/search.py` builds candidate bundles and scores them across multiple seeds using `p95_total_time`
4. Apply
   - selected actions are turned into `overrides.json`
5. Re-run
   - same seed, updated config
6. Compare
   - `src/agent/compare.py` writes `comparison.json` and `comparison.csv`
7. Report
   - `agentic_summary.md`, `copilot_brief.md`, candidate artifacts

### Flow B: Single deterministic simulation run

Entry point:
- `python scripts/run_simulation.py --scenario baseline --seed 123 --demo --out outputs/demo_baseline`

Flow:
1. choose curated scenario or load config JSON
2. apply optional overrides JSON
3. run `src/sim/model.py`
4. write `kpis.csv`, `metadata.json`, `plots/*.png`, `run.log`

### Flow C: Recommend-only diagnostic run

Entry point:
- `python scripts/run_agentic_recommend.py`

Flow:
1. locate latest `outputs/web/baseline.json` or newest `outputs/**/kpis.csv`
2. run `diagnose(...)`
3. run `recommend(...)`
4. write `diagnostics.json`, `decision.json`, `agentic_summary.md`

### Flow D: Notebook-first exploratory workflow

Entry point:
- `notebooks/main/durban_port_simulation.ipynb`

Flow:
1. load processed unit volume data
2. define parameters, helper samplers, and process logic
3. optionally enable vessel layer and truck appointment layer
4. run baseline
5. derive metrics and truck/vessel metrics
6. run improved scenario
7. compare distributions and save figures
8. run sensitivity and stress studies

### Flow E: Data ingestion workflow

Unit-volume ingestion entry point:
- `python platform/port-ops-intelligence-platform/src/ingestion/batch/ingest_unit_volume_reports.py`

KPI PDF ingestion entry point:
- `python platform/port-ops-intelligence-platform/src/ingestion/batch/ingest_port_terminals_kpis.py`

Flow:
1. read raw reports
2. detect sheets or KPI table pages
3. normalize fields
4. write processed CSV/Parquet/data dictionary/logs

### Flow F: Browser dashboard workflow

Intended flow:
1. run `python src/web_export/export_results_for_web.py`
2. serve repository with `python -m http.server`
3. open `simulation/interactive_port_congestion_simulator/index.html`

Current reality:
- Step 1 is currently broken because the export script points to the wrong notebook path.

### One clear start-to-finish run-through from this audit

Command run during audit:
- `python scripts/run_agentic_apply_demo.py --seed 123 --replications 2 --max-actions 2 --auto-apply --out outputs/_audit_live_demo`

Observed output path:
- `outputs/_audit_live_demo/`

Observed run-through:
- Baseline run produced 77 completed container rows.
- Diagnosis ranked:
  - `pre_pickup_wait` as top bottleneck by contribution,
  - then `ready_to_pickup_wait`,
  - then `loading_wait`.
- Recommendation stage proposed:
  - `num_gate_in +1`
  - `num_loaders +1`
- Candidate evaluation selected the two-action bundle because it minimized aggregate `p95_total_time` across seeds 123 and 124.
- After-run used `num_gate_in=2` and `num_loaders=3` and produced 66 completed rows.
- Comparison results:
  - `total_time` mean improved by about 4.10 minutes,
  - `total_time` p95 improved by about 35.43 minutes,
  - `ready_to_pickup_wait` mean improved by about 31.09 minutes,
  - `loading_wait` mean improved by about 3.58 minutes,
  - `scan_wait` mean worsened by about 2.56 minutes.

Interpretation:
- This is a strong example of congestion coupling. The chosen intervention improved the system objective while worsening one local queue metric.

Inference:
- This is exactly the kind of trade-off a learner should internalize: optimization targets matter, and bottleneck relief often redistributes pressure instead of removing it.

---

## 4. Domain Model

### Core domain concepts represented in the project

| Concept | Meaning in this project |
| --- | --- |
| Container | The main flow entity; may be IMPORT, EXPORT, or TRANSSHIP |
| TEU size | 20ft vs 40ft proxy affecting yard occupancy and truck loading |
| Vessel discharge | Ship-side release of containers into yard flow; explicit in notebook/vessel layer, simplified in CLI demo |
| Yard | Shared storage stock with finite TEU capacity |
| Yard equipment | Internal transport resources for yard-to-scan and yard-to-truck movement |
| Scanner | Import-specific service station before ready-for-pickup state |
| Ready store | Staging area for scanned import containers awaiting truck claim |
| Truck | Pickup entity consuming gate, yard, loading, and gate-out capacity |
| Loader | Shared loading service station |
| Gate-in / gate-out | Landside access/service points |
| Dwell | Time containers remain in system before next step; major congestion driver |
| Berths / crane pools | Notebook-only vessel-side resources |
| Truck appointment slots | Notebook-only TAS layer for scheduled arrivals and no-show/rebooking behavior |

### Stages, queues, service points, delays, and constraints

#### Import flow in the CLI demo

Ship arrival/discharge -> crane service -> yard entry -> import dwell -> yard-to-scan queue/service -> scan queue/service -> ready store -> truck gate-in -> yard-to-truck queue/service -> loading queue/service -> gate-out -> exit

#### Export flow in the CLI demo

Truck gate-in -> yard entry -> export dwell -> yard-to-truck queue/service -> loading queue/service -> exit

#### Transshipment flow in the CLI demo

Ship arrival/discharge -> yard entry -> transshipment dwell -> yard-to-truck queue/service -> loading queue/service -> exit

#### Notebook-only additions

- vessel arrivals,
- berth selection,
- anchorage wait,
- crane gang assignment,
- crane pool scarcity,
- pilotage and shift-loss approximations,
- truck appointment slots,
- no-shows and rebooking logic helpers,
- customs inspection resource and customs/rebook metric scaffolding.

### A. Domain-specific to this project

- Port-specific entity naming: berths, quayside cranes, TEU slots, transshipment, gate processing, import/export/transship split.
- Durban framing and source material from Transnet-style reports.
- Port unit-volume ingestion and annual KPI PDF extraction.
- Berth and crane-pool productivity assumptions.

### B. Generalizable to many congestion/simulation systems

- staged entity flow through shared resources,
- waiting due to capacity contention,
- stock accumulation causing downstream penalties,
- appointments and arrival shaping,
- dwell as latent congestion,
- multi-class routing logic,
- long-tail delay analysis,
- safe scenario testing under bounded interventions.

---

## 5. Simulation / Congestion Model

### Modeling approach

The project uses a hybrid of:
- discrete-event simulation,
- queue-based flow modeling,
- KPI analysis,
- scenario comparison,
- and bounded candidate testing.

The core executable worldview is:
- entities move through a staged network,
- stages may require resources,
- if resources are busy, entities wait in queues,
- time is stochastic,
- congestion emerges from the interaction of arrivals, dwell, and capacity,
- outputs are evaluated through per-entity timestamps and summary distributions.

### Model elements in the CLI demo

| Element | In this project |
| --- | --- |
| Entities | Containers and trucks |
| Events | arrivals, resource requests, service starts/ends, dwell completions, exits |
| Resources | cranes, yard equipment, scanners, loaders, gate-in, gate-out |
| Stocks / buffers | yard capacity (`simpy.Container`), ready store (`simpy.FilterStore`) |
| Queues | implicit SimPy queues for each resource; ready-store backlog for imports |
| Service times | crane time, scan time, loading time, gate times, yard move time |
| Routing logic | flow-type-specific paths for import/export/transship |
| Parameters | scenario config fields in `ScenarioConfig` |
| Outputs | per-container timestamps, derived waits, distribution summaries, plots, comparison artifacts |

### How congestion and system pressure are represented

Congestion is encoded in several distinct ways:

1. Resource contention
   - SimPy `Resource` queues form when demand reaches cranes, yard equipment, scanners, loaders, or gates faster than capacity can serve it.

2. Yard occupancy penalty
   - `sample_yard_move_time(...)` increases move time when yard occupancy crosses `yard_occ_threshold`.
   - This is a stock-flow coupling: more accumulation increases future service time.

3. Dwell accumulation
   - Containers can remain in yard for long dwell periods before pickup or onward movement.
   - This can dominate service waits and create hidden pressure on yard occupancy.

4. Ready-store synchronization
   - Import containers only become truck-pickable after scanning and readiness.
   - Truck-side flow depends on the timing of ready inventory.

5. Tail metrics
   - Compare stage tracks mean, median, p90, and p95 rather than only average delay.

### Where the model simplifies reality

#### CLI demo simplifications

- synthetic arrivals and scaled timings,
- no vessel/berth layer,
- no truck appointment scheduling,
- no explicit labor or shift constraints,
- no cost, revenue, or capex model,
- no space-layout logic beyond yard capacity,
- no time-series queue histories or utilization histories,
- no direct calibration loop to processed Gold KPI tables,
- no economics-based objective,
- no full optimization beyond capped candidate evaluation.

#### Notebook path simplifications

- many parameters remain explicit assumptions,
- customs and rebooking helpers are present but the notebook itself notes they are not wired into the main flow,
- shift losses are approximated,
- vessel layer relies on assumption-heavy parameters in `vessel_params.py`.

### Important worldview lesson

The project treats congestion as an emergent property of:
- how much arrives,
- how long it stays,
- what it must pass through,
- and what shared capacities are available at each stage.

That worldview transfers directly to hospitals, airports, warehouses, and digital systems.

---

## 6. System Architecture

### Major subsystems

| Subsystem | Main files | Responsibility |
| --- | --- | --- |
| Scenario/config subsystem | `src/sim/scenarios.py`, `src/sim/overrides.py` | Define the system's controllable knobs and validate changes |
| Simulation engine | `src/sim/model.py`, `src/sim/metrics.py` | Execute DES logic and derive row-level KPIs |
| Simulation runner | `scripts/run_simulation.py` | Turn config + seed into persisted artifacts |
| Diagnostics engine | `src/agent/diagnose.py` | Convert KPI output into bottleneck evidence |
| Action policy layer | `src/agent/actions.py`, `src/agent/policy.py` | Bound what the decision loop is allowed to change |
| Candidate search engine | `src/agent/search.py` | Evaluate small action bundles under multiple seeds |
| Comparison engine | `src/agent/compare.py` | Produce before/after KPI summaries |
| Agentic orchestrator | `scripts/run_agentic_apply_demo.py` | Wire Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare |
| Notebook exploration layer | `notebooks/main/*`, `truck_tas.py`, `vessel_layer.py` | Richer experimentation and teaching |
| Data platform | `platform/.../src/ingestion/batch/*` | Convert raw reports into processed tables |
| Web visualization layer | `src/web_export/*`, `simulation/interactive_port_congestion_simulator/*` | Export notebook results and display browser-side summaries |

### Interaction structure

#### Current clean architecture path

`ScenarioConfig` -> `run_simulation.py` -> `src/sim/model.py` -> `kpis.csv`

then

`kpis.csv` -> `diagnose.py` -> `recommend.py` / `search.py` -> `overrides.json`

then

re-run -> `compare.py` -> `comparison.json` / `comparison.csv` / `agentic_summary.md`

#### Parallel exploratory path

processed data -> notebook -> optional vessel/TAS layers -> figures and notebook dataframes

#### Parallel data pipeline path

raw reports -> ingestion scripts -> processed unit-volume / KPI tables -> notebook consumers

### Architectural lesson for learners

This repository is a useful architecture lesson because it shows three maturity levels at once:
- monolithic exploratory notebook,
- modular deterministic simulation package,
- and a bounded decision-support wrapper.

Inference:
- A mature production system would likely converge these into one clear package boundary with a stable data contract. Right now, the repo still preserves historical layers.

---

## 7. Data Flow and Data Contracts

### Inputs

#### CLI demo inputs

- `ScenarioConfig` fields in `src/sim/scenarios.py`
- optional config JSON
- optional override JSON
- integer seed

Key parameter groups:
- horizon: `sim_time_mins`, `max_dwell_mins`, `post_process_buffer_mins`
- flow mix: `p_import`, `p_export`, `p_transship`
- resources: `num_cranes`, `yard_capacity`, `yard_equipment_capacity`, `num_scanners`, `num_loaders`, `num_gate_in`, `num_gate_out`
- service times: crane rate, scan time, yard move distribution, loading distribution, gate distributions
- dwell distributions: import bands, transship bands, export dwell range
- demand drivers: ship interarrival, export interarrival, hourly truck TEU profile, truck capacity

#### Notebook inputs

- processed unit-volume CSVs from `platform/.../data/processed/unit_volume/`
- optional vessel parameters
- notebook globals for scenario toggles and sensitivity sweeps

#### Platform inputs

- monthly unit-volume Excel reports
- annual Port Terminals PDF reports
- sample AIS/TOS events

### Intermediate artifacts

| Artifact | Produced by | Role |
| --- | --- | --- |
| in-memory timestamp dictionaries | `src/sim/model.py` | Raw event traces per container |
| KPI dataframe | `src/sim/metrics.py` | Derived metric table |
| `kpis.csv` | `scripts/run_simulation.py` | Persisted evidence for diagnosis |
| `metadata.json` | `scripts/run_simulation.py` | Provenance and replay information |
| `diagnostics.json` / in-memory diagnostics | `src/agent/diagnose.py` | Bottleneck report |
| `decision.json` | `recommend(...)` or orchestrator | Recommended actions + guardrails |
| `candidates.json` | `src/agent/search.py` | Candidate bundles and objective values |
| `selected_candidate.json` | `src/agent/search.py` | Winner summary |
| `overrides.json` | orchestrator | Applied config patch |
| `comparison.json` / `comparison.csv` | `src/agent/compare.py` | Before/after KPI deltas |
| processed long tables | platform ingestion scripts | Curated inputs for analysis |

### Output schemas inferred from actual artifacts

#### Simulation KPI table schema

Observed on `outputs/demo_baseline/kpis.csv`:
- 77 rows
- 47 columns

Core columns:
- identifiers and classes:
  - `container_id`, `flow_type`, `teu_size`
- raw timestamps:
  - `arrival_time`, `crane_start`, `crane_end`, `yard_entry_time`, `pickup_request_time`, `yard_exit_time`, `yard_to_scan_queue_enter`, `yard_to_scan_start`, `yard_to_scan_end`, `scan_queue_enter`, `scan_start`, `scan_end`, `ready_time`, `gate_in_queue_enter`, `gate_in_start`, `gate_in_end`, `pickup_time`, `yard_to_truck_queue_enter`, `yard_to_truck_start`, `yard_to_truck_end`, `loading_queue_enter`, `loading_start`, `loading_end`, `gate_queue_enter`, `gate_start`, `gate_out_exit_time`, `exit_time`
- context:
  - `scanner_queue_len_at_pickup`, `loader_queue_len_at_pickup`, `occupancy_at_yard_to_scan`, `occupancy_at_yard_to_truck`
- derived KPIs:
  - `total_time`, `yard_dwell`, `dwell_terminal`, `scan_wait`, `yard_to_scan_wait`, `yard_to_truck_wait`, `ready_to_pickup_wait`, `loading_wait`, `gate_wait`, `pre_pickup_wait`, `yard_equipment_wait`, `dwell_terminal_days`, `pre_pickup_wait_hours`

#### Unit-volume long schema

Observed columns:
- `report_month`, `source_file`, `report_period_start`, `report_period_end`, `date_raw`, `facility_code`, `category`, `pol_country_code`, `pol`, `pod_country_code`, `pod`, `pod1`, `pol1`, `pod2`, `dest`, `iso_code`, `type_length`, `freight_kind`, `reefer_type`, `reqs_power`, `unit`, `volume`

Observed shape:
- 3,927,455 rows
- 22 columns

#### Port terminals KPI long schema

Observed columns:
- `report_year`, `kpi_section`, `kpi_name`, `terminal_or_scope`, `submetric`, `unit`, period labels/values, `source_pdf`, page range, `extraction_confidence`

Observed shape:
- 236 rows in raw extracted long table
- 32 rows in cleaned long table

### Fragile assumptions and tight couplings

| Issue | Why it matters |
| --- | --- |
| Unit-volume ingestion often defaults `volume=1` because source files lack a numeric volume column | This makes processed "volume" partly a row-count proxy, not true volumetric truth |
| Notebook truck-arrival profile depends on processed data availability and expected schema | Notebook path is data-heavy and less portable |
| Web export script is coupled to a stale notebook location | Browser pipeline is currently broken upstream |
| Export metadata unit inference marks queue-length fields as minutes because `"queue"` is matched before `"queue_len"` | Data contract for UI metadata is semantically wrong for those fields |
| Decision `confidence` is a column-coverage score, not model confidence | Easy to misread if not documented carefully |
| Candidate selection objective is fixed to `p95_total_time` | Good for tail focus, but can hide other objectives |
| CLI demo and notebook model are only partially aligned | Learners can confuse what is "the model" unless boundaries are made explicit |

---

## 8. Bottleneck / KPI Logic

### KPI inventory in the current executable demo

| KPI / measure | Operational meaning | Used for |
| --- | --- | --- |
| `total_time` | Full time in system from arrival to exit | Primary system objective |
| `yard_dwell` | Time between yard entry and yard exit trigger | Stock accumulation indicator |
| `dwell_terminal` | Time from yard entry to system exit | Broader terminal residence time |
| `scan_wait` | Waiting for scanner service | Import inspection congestion |
| `yard_to_scan_wait` | Waiting for yard equipment before scan movement | Internal transport contention |
| `yard_to_truck_wait` | Waiting for yard equipment before truck/loading movement | Internal transport contention |
| `ready_to_pickup_wait` | Time between becoming ready and truck pickup | Coordination / truck-access delay |
| `loading_wait` | Waiting for loading service | Loader bottleneck signal |
| `gate_wait` | Waiting for gate-out | Exit bottleneck signal |
| `pre_pickup_wait` | Time from yard entry to pickup request | Latent dwell and release timing delay |
| `yard_equipment_wait` | Sum of relevant yard-equipment waits | Consolidated internal transport pressure |
| `scanner_queue_len_at_pickup` | Snapshot queue length at pickup trigger | Context, not primary KPI |
| `loader_queue_len_at_pickup` | Snapshot loader queue at pickup trigger | Context |
| `occupancy_at_yard_to_scan` / `occupancy_at_yard_to_truck` | Yard occupancy when movement starts | Context for stock-pressure effects |
| `dwell_terminal_days` | `dwell_terminal` in days | Human-readable reporting |
| `pre_pickup_wait_hours` | `pre_pickup_wait` in hours | Human-readable reporting |

### Additional notebook-only metrics

The notebook includes infrastructure for:
- `customs_queue_wait`
- `customs_inspection_time`
- `customs_hold_delay`
- `rebook_delay`
- truck turnaround metrics
- vessel metrics such as `anchorage_wait`, `berth_duration`, `effective_swh`, `crane_wait`

Important caveat:
- the notebook itself states customs hold and rebooking helpers are not wired into the main flow, so those metrics are conceptually present but not dependable as current source-of-truth outputs.

### How bottlenecks are detected

#### Explicit diagnosis logic

`src/agent/diagnose.py` defines candidate stages:
- `scan_wait`
- `yard_to_scan_wait`
- `yard_to_truck_wait`
- `loading_wait`
- `gate_wait`
- `pre_pickup_wait`
- `ready_to_pickup_wait`
- `yard_equipment_wait`

For each present stage:
- compute `mean_wait`
- compute `contribution = mean(stage_wait) / mean(total_time)` on rows where both exist
- sort descending by contribution

This means bottlenecks are explicit in the agentic layer, but only as heuristic attribution rather than causal proof.

#### Candidate reasoning logic

The system does not directly optimize the highest diagnosed stage. It:
1. maps stages to allowlisted actions,
2. builds candidate bundles,
3. scores bundles on average `p95_total_time`,
4. breaks ties on mean total time and fewer actions.

So bottlenecks are both:
- explicit in diagnosis,
- and reinterpreted through scenario testing in candidate selection.

### How metrics support decision-making

The repository uses metrics for three different decision styles:

1. Structural diagnosis
   - which stage seems to consume the most time?

2. Intervention selection
   - which small capacity change best improves system tail performance under guardrails?

3. Auditability
   - can a reviewer see exactly what changed and what moved?

### Example from the live audit run

In `outputs/_audit_live_demo`:
- top diagnosis bottleneck was `pre_pickup_wait`
- but no safe action is mapped for `pre_pickup_wait`
- search instead evaluated actions tied to `ready_to_pickup_wait` and `loading_wait`
- selected bundle:
  - `num_gate_in +1`
  - `num_loaders +1`

Outcome:
- `ready_to_pickup_wait` improved strongly
- `loading_wait` improved strongly
- `scan_wait` worsened
- `total_time p95` still improved materially

This is a textbook congestion lesson:
- system-level improvement can coexist with local regression.

---

## 9. General Simulation and Congestion Optimization Lessons

### What this project teaches about simulation as a way of thinking

- Simulation is a way to reason about interaction, not just to estimate one number.
- The right unit of thought is usually event order plus shared capacity, not static averages.
- A model becomes useful when it exposes mechanisms:
  - who waits,
  - where they wait,
  - why they wait,
  - and what changes when capacity shifts.
- Reproducibility in stochastic systems means reproducibility per `(config, seed)`, not identical traces across changed configs.
- Simulation is strongest when paired with explicit artifacting:
  - configs,
  - seeds,
  - outputs,
  - comparisons,
  - and assumptions.

### What it teaches about congestion as a systems phenomenon

- Congestion is often created upstream but felt downstream.
- Long dwell can be as important as slow service.
- Accumulated stock can degrade future service rates, creating self-reinforcing pressure.
- The biggest mean-time contributor is not always the best direct intervention target.
- Tail behavior matters because congestion pain is usually unevenly distributed.

### What it teaches about bottlenecks, flow, capacity, delay, and trade-offs

- Bottlenecks are conditional and shifting, not permanent labels.
- Adding capacity at one stage can expose or worsen another stage.
- Queue metrics, dwell metrics, and occupancy metrics must be read together.
- A good intervention budget is bounded; unconstrained "optimization" often produces unrealistic recommendations.
- Operational decision support should separate:
  - diagnosis,
  - recommendation,
  - application,
  - and comparison.

### What transfers directly to other domains

Directly transferable concepts:
- queueing under shared resources,
- multi-class flow routing,
- appointment systems and arrival shaping,
- buffer occupancy effects,
- service-time distributions,
- tail-latency metrics,
- scenario A/B testing under fixed seeds,
- bottleneck-to-action mapping,
- bounded safe automation.

Examples:
- ports -> cranes, yard, gates
- hospitals -> beds, nurses, scanners, discharge delays
- airports -> stands, baggage systems, crews, security checkpoints
- warehouses -> storage slots, forklifts, docks, order release delays
- roads -> links, ramps, intersections, storage spillback
- service centers -> agents, escalations, backlog dwell, staffing rules
- digital systems -> queues, workers, buffers, rate limits, latency percentiles

---

## 10. Knowledge / Concept Map

### A. Domain-specific knowledge

| Concept | Why it matters | Level | Depends on | Domain-specific or transferable |
| --- | --- | --- | --- | --- |
| Container terminal flow types | Import/export/transship use different paths and constraints | Foundational | staged flow | Domain-specific |
| TEU and container mix | Affects yard occupancy and truck capacity matching | Foundational | entity modeling | Mostly domain-specific |
| Yard operations and rehandles | Explains why occupancy can slow internal movement | Supporting | stock-flow coupling | Transferable pattern with domain flavor |
| Gate-in/gate-out operations | Landside access can dominate pickup performance | Supporting | queueing | Transferable |
| Berth and crane productivity | Critical if vessel layer is enabled | Advanced | resource modeling, rate modeling | Domain-specific |
| Truck appointment systems | Arrival shaping changes queue intensity | Advanced | arrival processes, scheduling | Transferable |

### B. General simulation knowledge

| Concept | Why it matters | Level | Depends on | Domain-specific or transferable |
| --- | --- | --- | --- | --- |
| Discrete-event simulation | Core worldview of the executable model | Foundational | none | Transferable |
| Entities, resources, events, queues | Minimal grammar of DES | Foundational | none | Transferable |
| Stochastic sampling | Service and dwell are not deterministic | Foundational | probability basics | Transferable |
| Seeding and reproducibility | Necessary for fair A/B comparisons | Supporting | stochastic sampling | Transferable |
| Scenario configuration | Keeps experiments comparable and inspectable | Supporting | DES basics | Transferable |
| Hybrid model layering | Lets richer subsystems be added without rewriting everything | Advanced | modular modeling | Transferable |

### C. Congestion / bottleneck optimization knowledge

| Concept | Why it matters | Level | Depends on | Domain-specific or transferable |
| --- | --- | --- | --- | --- |
| Bottleneck contribution analysis | Converts waits into prioritization | Foundational | KPI derivation | Transferable |
| Tail metrics (p90/p95) | Congestion usually shows up in the tail first | Foundational | descriptive stats | Transferable |
| Stock-flow coupling | Accumulation can slow future service | Supporting | queueing, buffers | Transferable |
| Local vs system objective | A stage can worsen while total performance improves | Supporting | comparison logic | Transferable |
| Guardrailed action spaces | Safe optimization needs bounded interventions | Advanced | policy, constraints | Transferable |
| Capacity-demand-dwell trade-offs | Many "capacity problems" are actually synchronization problems | Advanced | bottleneck analysis | Transferable |

### D. Data / analytics knowledge

| Concept | Why it matters | Level | Depends on | Domain-specific or transferable |
| --- | --- | --- | --- | --- |
| Event-to-KPI derivation | KPIs are computed from timestamps, not magic | Foundational | schema thinking | Transferable |
| Data contracts | Upstream/downstream stability depends on schemas | Foundational | basic software/data modeling | Transferable |
| Coverage vs confidence | Data completeness is not predictive certainty | Supporting | KPI derivation | Transferable |
| Calibration data pipelines | Processed data enables more realistic arrival and benchmark inputs | Supporting | data contracts | Transferable |
| Percentiles and long-tail analysis | Means alone hide congestion pain | Foundational | descriptive statistics | Transferable |
| Data provenance | Critical for trust in operational models | Advanced | documentation discipline | Transferable |

### E. Software engineering knowledge

| Concept | Why it matters | Level | Depends on | Domain-specific or transferable |
| --- | --- | --- | --- | --- |
| Separating model, runner, and reporting | Makes the system testable and auditable | Foundational | modular design | Transferable |
| Immutable config objects | Prevents accidental baseline drift | Supporting | config design | Transferable |
| Artifact-first workflows | Reproducibility improves when runs leave inspectable traces | Supporting | file I/O basics | Transferable |
| Test layering | Unit tests plus end-to-end smoke tests protect behavior | Supporting | modular architecture | Transferable |
| Stale-doc detection | Real repos drift; engineers must reconcile code and docs | Advanced | auditing habits | Transferable |
| Notebook-to-package migration | Common maturation path for analytics systems | Advanced | refactoring | Transferable |

### F. System design knowledge

| Concept | Why it matters | Level | Depends on | Domain-specific or transferable |
| --- | --- | --- | --- | --- |
| Layered architecture | Separates ingestion, modeling, decisioning, and UI | Foundational | modular thinking | Transferable |
| Bounded agent loops | Safe automation requires narrow scope and explicit guardrails | Supporting | action policies, reproducibility | Transferable |
| Human-in-the-loop approval | Useful when actions affect system config | Supporting | artifacting, governance | Transferable |
| Interface boundaries | Platform data should flow through contracts, not hidden imports | Supporting | data contracts | Transferable |
| Multi-path repositories | Legacy notebook paths and modular paths can coexist, but need explicit boundaries | Advanced | architecture stewardship | Transferable |
| Governance by design | Constraints belong in code, not only in documents | Advanced | policy + software design | Transferable |

### Concept dependency map

Minimal dependency chain:

1. Entities, resources, events, queues
2. Stochastic sampling and seeding
3. KPI derivation from timestamps
4. Bottleneck contribution and tail metrics
5. Scenario design and A/B comparison
6. Guardrailed action spaces
7. Candidate evaluation and trade-off reasoning
8. Data contracts and calibration integration
9. Layered system architecture and governance

---

## 11. AlgoRecall Learning Decomposition

| Unit title | What it teaches | Prerequisites | Difficulty | Primary mode | Suggested activities |
| --- | --- | --- | --- | --- | --- |
| 1. Reading a Congestion System as a Flow Network | How to identify entities, stages, queues, and shared resources | none | Easy | Recognition | annotate flow diagrams, label repo entities |
| 2. Discrete-Event Thinking in SimPy | How events, requests, waits, and timeouts create system behavior | Unit 1 | Medium | Flow understanding | trace one import container by hand |
| 3. KPI Derivation from Raw Timestamps | How row-level metrics are computed from event logs | Unit 2 | Medium | Metric interpretation | derive KPIs from a sample row |
| 4. Dwell, Queueing, and Hidden Delay | Why long dwell can dominate visible queue waits | Units 1-3 | Medium | Diagnosis | compare `pre_pickup_wait` vs service waits |
| 5. Tail Metrics and Long-Tail Congestion | Why p90/p95 matter more than averages in congested systems | Unit 3 | Medium | Metric interpretation | compute mean vs p95 on sample data |
| 6. Bottleneck Ranking as Heuristic Attribution | How contribution scores rank likely pain points without claiming causality | Units 3-5 | Medium | Diagnosis | rank waits from a `kpis.csv` sample |
| 7. Capacity Knobs, Guardrails, and Safe Interventions | How small bounded actions can be encoded and governed | Units 2, 6 | Medium | Trade-off reasoning | map stages to safe knobs |
| 8. Candidate Search vs Single-Shot Recommendation | Why evaluating a few scenarios beats blindly applying the top recommendation | Units 6-7 | Medium | Simulation modeling | score candidate bundles with a stub objective |
| 9. Seeds, Fair A/B Tests, and RNG Draw Order | How to compare stochastic systems honestly | Units 2, 5 | Medium | Simulation modeling | inspect same-seed different-config behavior |
| 10. Data Pipelines as Model Inputs | How raw operational data becomes simulation-ready inputs | Units 1-3 | Medium | Flow understanding | trace raw report -> processed table -> arrival profile |
| 11. Architecture of a Simulation Product | How model, runner, decision layer, UI, and data platform fit together | Units 1-10 | Hard | Synthesis/design | draw architecture from memory |
| 12. Transferring the Archetype to New Domains | How to re-map this system to hospitals, airports, factories, and digital queues | Units 1-11 | Hard | Synthesis/design | redesign the model for a different domain |

Recommended activity types:
- repo annotation,
- metric reconstruction,
- hand-simulated timelines,
- parameter-to-effect mapping,
- contradiction spotting between docs and code,
- mini scenario design,
- transfer exercises.

---

## 12. Transfer to Other Systems

### Reusable system archetype

This project belongs to the family of:
- stochastic multi-stage service networks with shared resources, buffers, and release/pickup coupling.

Equivalent OR framings:
- queueing network,
- terminal flow system,
- resource-constrained discrete-event system,
- congestion propagation system,
- bounded scenario optimization loop.

### Reusable patterns

Reusable patterns in this repo:
- immutable scenario config,
- per-entity timestamp instrumentation,
- derived wait KPI layer,
- bottleneck contribution heuristic,
- safe action allowlist,
- fixed-seed before/after comparison,
- multi-seed candidate evaluation,
- human-readable summary artifacts,
- clear separation between diagnosis and application.

### Domain-specific parts

Domain-specific parts include:
- TEU logic,
- berth and crane terminology,
- import/export/transship semantics,
- Transnet-style source reports,
- port productivity benchmarks,
- truck appointment assumptions.

### Transfer map by target domain

| Target domain | Port analogue in this repo | Transfer idea |
| --- | --- | --- |
| Warehouse systems | yard, loaders, gates, truck arrivals | storage buffers, forklift contention, dock scheduling |
| Hospital patient flow | dwell, scanners, loaders, gate-out | waiting rooms, imaging, beds, discharge delays |
| Airport baggage / turnaround | berth/crane/gate resources | stands, baggage belts, crews, security checkpoints |
| Manufacturing lines | staged container flow | WIP buffers, machine stations, transporters, release rules |
| Call centers | queueing at service stations | IVR, agents, escalations, backlog dwell, staffing knobs |
| Urban traffic | yard occupancy penalty and gates | spillback, intersection capacity, ramp metering, travel-time tails |
| Distribution networks | transship/import/export routing | cross-dock flows, hub capacity, appointment windows |
| Public-sector queue systems | gate/scan/loading queues | document checks, counters, appointment adherence, bottleneck migration |

### Transferable learner takeaway

The key transferable move is:
- stop asking "what is the bottleneck?"
- start asking:
  - what are the stages,
  - what accumulates,
  - what capacities are shared,
  - what waits are observable,
  - what objective matters,
  - and what intervention budget is realistic?

---

## 13. Strengths, Weaknesses, and Gaps

### What is strong

- The current CLI demo path is clean, modular, and auditable.
- `ScenarioConfig` is a strong foundation for reproducible simulation runs.
- The agentic layer is intentionally bounded and governance-aware.
- The repo has a real test suite and CI, not just notebooks.
- The project teaches determinism nuance well through explicit seed notes and RNG-order documentation.
- The data platform is separated architecturally instead of mixed directly into the simulation package.
- The live demo artifacts are reviewer-friendly and easy to inspect.

### What is conceptually rich

- coexistence of queue delays and dwell delays,
- stock-flow coupling via yard occupancy penalty,
- multi-class routing,
- long-tail analysis,
- same-seed but different draw-order reasoning,
- action guardrails versus unconstrained optimization,
- layered architecture between data, model, decision loop, and UI.

### What would teach well

- `src/sim/model.py` as a compact DES example,
- `src/sim/metrics.py` as a KPI derivation pattern,
- `src/agent/diagnose.py` plus `src/agent/search.py` as a bridge from simulation to decision support,
- the math/physics notebooks as conceptual reinforcement,
- the live comparison artifacts as proof that local metrics can worsen while system objective improves.

### What is unclear or fragile

- There are two partially overlapping model worlds:
  - CLI demo model,
  - notebook full model.
- The UI/export path is currently broken because of a stale notebook path.
- Some docs are materially outdated and contradict current code.
- The notebook is large enough to obscure where the authoritative logic lives.
- Existing `outputs/web/` artifacts are not easily regenerable in the current state.
- The notebook documents customs/rebooking concepts more strongly than the runnable flow actually supports.
- Decision confidence is easy to misunderstand because it is a completeness score, not model trustworthiness.

### What is under-documented

- Which layer is authoritative for which use case.
- The relationship between processed platform data and the current CLI demo, which is synthetic.
- The intended migration path from notebook logic into `src/sim`.
- The exact boundary between "teaching artifact" and "operationally meaningful model."

### What would confuse a learner

- seeing Durban-specific notebook complexity and assuming the CLI demo includes all of it;
- seeing data-platform raw reports in the workspace while docs say they are not present;
- seeing old readiness reports that no longer match the repository state;
- assuming the browser dashboard reflects the current executable pipeline;
- assuming `confidence=1.0` means the model is validated rather than just schema-complete.

### What should be improved to make this a stronger portfolio and learning case study

1. Declare a single authoritative architecture diagram that explicitly separates:
   - current runnable demo,
   - notebook exploratory model,
   - data platform,
   - stale or legacy artifacts.
2. Fix `src/web_export/export_results_for_web.py` or mark it deprecated.
3. Update docs that currently contradict code and outputs.
4. Add utilization and queue-time-series instrumentation to the CLI demo.
5. Add a calibration notebook or script that connects processed platform data to scenario parameters explicitly.
6. Make notebook-only features either:
   - clearly experimental,
   - or promoted into `src/sim`.
7. Add a "learning map" README that tells the learner where to start and what to ignore at first.

---

## 14. Documentation Outputs

### 14.1 Executive summary

This repository is best understood as a layered congestion-analysis program rather than a single model. Its strongest current implementation is the modular CLI demo stack in `src/sim`, `src/agent`, and `scripts/`, which runs a deterministic SimPy discrete-event model, diagnoses bottlenecks from KPI outputs, evaluates a small bounded action set, and compares before/after performance under the same seed. Around that core sit a richer but less controlled notebook model, a nested data platform for ingesting port reports, and a browser dashboard whose export bridge is currently stale.

For learning, the most valuable lesson is that congestion is not just a queue problem. In this repo it emerges from the interaction of arrivals, dwell, shared capacity, and accumulated stock. The project also teaches an important engineering lesson: a useful simulation system needs not only model logic, but also configuration discipline, KPI derivation, guardrails, artifacting, and honest documentation.

### 14.2 Architecture summary

Current architecture in one line:

processed or synthetic inputs -> scenario config -> DES engine -> KPI table -> diagnose -> bounded search -> override -> rerun -> compare -> report

Supporting side paths:
- notebook exploration path for richer modeling,
- platform ingestion path for data preparation,
- UI path for visualizing exported notebook results.

### 14.3 Simulation-model summary

The CLI simulation is a discrete-event, multi-class container-flow model with:
- import, export, and transship containers,
- cranes, yard capacity, yard equipment, scanners, loaders, and gates,
- stochastic arrivals, dwell times, and service times,
- queue-based delays and an occupancy-dependent yard-move penalty,
- row-level timestamp capture and derived KPI output.

The notebook extends this with:
- vessel arrivals and berth competition,
- crane pooling,
- truck appointment scheduling,
- sensitivity and stress studies.

### 14.4 Bottleneck / KPI summary

The executable decision loop reasons about congestion using:
- `total_time` as the main objective,
- stage waits as explanatory decomposition,
- p95 as the primary selection objective for candidate bundles,
- optional context metrics such as queue snapshots and occupancy.

Live audit run lesson:
- top diagnosed stage was `pre_pickup_wait`,
- but the chosen interventions were `num_gate_in +1` and `num_loaders +1`,
- which improved total-time tail performance substantially while worsening scan wait.

### 14.5 Generalizable lessons summary

- Model systems as interacting queues plus shared resources plus buffers.
- Track timestamps first; derive KPIs second.
- Use tail metrics, not just averages.
- Treat dwell as a first-class congestion variable.
- Compare interventions under fixed seeds and explicit guardrails.
- Distinguish data completeness from model validity.
- Build decision support as diagnosis -> bounded action space -> scenario test -> comparison, not as blind auto-optimization.

### 14.6 Concept dependency map

Suggested mastery order:

1. staged flow and resource concepts
2. discrete-event mechanics
3. stochastic timing and seeds
4. KPI derivation
5. bottleneck contribution logic
6. tail metrics and trade-offs
7. scenario design
8. bounded intervention design
9. candidate evaluation under uncertainty
10. architecture, data contracts, and governance

### 14.7 Suggested learner reading order of files

Recommended order:

1. `README.md`
2. `docs/architecture.md`
3. `docs/agentic_loop_optionB.md`
4. `src/sim/scenarios.py`
5. `src/sim/model.py`
6. `src/sim/metrics.py`
7. `scripts/run_simulation.py`
8. `src/agent/diagnose.py`
9. `src/agent/actions.py`
10. `src/agent/search.py`
11. `scripts/run_agentic_apply_demo.py`
12. `tests/test_agentic_apply_pipeline.py`
13. `notebooks/math_physics/model_validation_sanity_checks.ipynb`
14. `notebooks/math_physics/port_sim_math_physics_workbook.ipynb`
15. `notebooks/main/durban_port_simulation.ipynb`
16. `truck_tas.py`
17. `vessel_layer.py`
18. `platform/port-ops-intelligence-platform/README.md`
19. `platform/port-ops-intelligence-platform/src/ingestion/batch/README.md`

### 14.8 Suggested rebuild order from scratch

If rebuilding as a clean learning project:

1. Define the system boundary and flow classes.
2. Create an immutable scenario config object.
3. Implement a minimal DES with one entity class and a few resources.
4. Add timestamp capture and KPI derivation.
5. Add deterministic runner and artifact writing.
6. Add multiple flow classes and stock-dependent penalties.
7. Add diagnosis logic from KPI outputs.
8. Add bounded action mapping and override validation.
9. Add candidate evaluation with replicated seeds.
10. Add processed-data ingestion only after the synthetic model is stable.
11. Add richer subsystems such as berth logic or appointment systems.
12. Add UI only after the export contract is stable.

### 14.9 Suggested roadmap for turning this into an AlgoRecall mastery pack

Phase 1: Foundations
- flow map,
- queue/resource vocabulary,
- SimPy process tracing,
- timestamp-to-KPI derivation.

Phase 2: Congestion thinking
- bottlenecks,
- dwell versus service wait,
- tail metrics,
- capacity-demand-stock coupling.

Phase 3: Decision support
- action mapping,
- guardrails,
- replicated scenario testing,
- local versus global trade-offs.

Phase 4: Real-world grounding
- unit-volume data interpretation,
- KPI ingestion from reports,
- calibration and provenance,
- model limitations and documentation honesty.

Phase 5: Transfer and design
- redesign the archetype for hospitals, warehouses, airports, and digital systems,
- compare which concepts transfer unchanged and which require domain adaptation.

---

## Final Audit Verdict

As a current software artifact, the repository is strongest in its modular CLI demo and bounded decision loop.

As a learning asset, it is strongest when treated as:
- one part executable simulation,
- one part evolving research notebook,
- one part systems-engineering case study,
- and one part cautionary example of why architecture boundaries, provenance, and documentation freshness matter.

That combination makes it unusually useful for mastering both:
- this Durban port case,
- and the broader craft of simulation-based congestion reasoning.

# Bounded Agentic Bottleneck Loop (Option B Demo): Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare

Option B runs a single, bounded intervention loop on the demo stack
(`src/sim` + `scripts/run_simulation.py`) and produces a before/after comparison.

## Steps

1) Observe: run the demo baseline and collect `kpis.csv`.
2) Diagnose: compute stage contribution shares from the KPI columns.
3) Decide: select up to two safe actions based on the top bottlenecks.
4) Apply: create overrides (no more than +1 per action, +2 total).
5) Re-run: run the demo again with the same seed.
6) Compare: compute mean/median/p90/p95 deltas for key KPIs.

## CLI walkthrough (short)

1) Run a baseline demo (Observe only):
   - python scripts/run_simulation.py --demo --scenario baseline --seed 123 --out outputs/baseline_demo
2) Run the full Option B loop (Observe -> Diagnose -> Decide -> Apply -> Re-run -> Compare):
   - python scripts/run_agentic_apply_demo.py --seed 123 --max-actions 2 --out outputs/agentic_demo
3) Inspect artifacts in the output folder (kpis.csv, metadata.json, decision.json, overrides.json, comparison.json, agentic_summary.md).

## Why one iteration (reviewer-friendly bound)

- Long runtimes (reviewers need fast verification)
- Messy artifacts (multiple runs create many folders and harder audit trails)
- Confusing narrative (harder attribution: which action caused which improvement?)

For the demo, one iteration keeps the loop safe, auditable, and comparable.

## Determinism and fairness

- The simulation uses pseudo-random sampling (arrivals, dwell times, service times).
- `seed` initializes the pseudo-random number generator (PRNG).
- Determinism here means: same code + same config + same seed -> reproducible outputs.
- We reuse the same seed for baseline and after to make the A/B comparison fair (reduce random variation).
- Nuance: same seed does NOT guarantee identical per-entity samples if overrides change event ordering and
  therefore change the order/number of RNG draws.
- Talk track: "We fix the seed to control randomness and make before/after runs comparable; differences are
  primarily attributable to the applied overrides rather than random noise."

## Nuance: same seed, different event ordering

Mini timeline example (loader queue, Container A and Container B):

Baseline (num_loaders=2):
  t0: Container A and Container B arrive at loader queue
  t1: Container A starts loading first -> RNG draw #1 for loading time
  t2: Container B starts loading later -> RNG draw #2 for loading time

After (num_loaders=3, delta +1):
  t0: Container A and Container B arrive at loader queue
  t1: Container A and Container B can start loading sooner (more capacity) -> RNG draws happen earlier and may swap order
  t2: Downstream events (gate out, yard moves) now consume later draws in a different sequence

Key idea:
- The seed still controls the RNG stream, but changing resource capacity changes when draws are consumed.
- That is why we compare aggregate KPIs rather than expecting identical per-container traces.

## Guardrails

- Allowed params only: `num_scanners`, `num_loaders`, `yard_equipment_capacity`,
  `num_gate_in`, `num_gate_out`, `num_cranes`.
- Bounds: +1 per action, max +2 total, never below baseline.
- Forbidden changes: arrivals, flow mix, dwell distributions, vessel layer toggles,
  or any edits to `outputs/web` exports.
- One iteration only: baseline -> apply -> re-run -> stop.

## Claims boundary

Use language like: "simulation suggests..." and avoid operational advice.

## Output artifacts

- `baseline/metadata.json`: baseline run metadata + config used.
- `baseline/kpis.csv`: baseline KPI table (container-level metrics).
- `decision.json`: bottleneck ranking and bounded recommendations.
- `overrides.json`: applied overrides (if confidence is high enough).
- `after/metadata.json`: after-run metadata + config used.
- `after/kpis.csv`: after-run KPI table.
- `comparison.json`: structured KPI deltas (mean/median/p90/p95).
- `comparison.csv`: tabular version of KPI deltas.
- `agentic_summary.md`: short narrative of bottleneck, actions, and deltas.

## Failure modes + recovery

- Missing baseline outputs: stop and report missing `kpis.csv`.
- Missing required KPIs: lower confidence; avoid auto-apply.
- Low confidence (< 0.5): stop after decision and recommend re-running demo outputs.
- Action bounds exceeded: abort apply and report the constraint.
- Non-determinism: if the same seed produces inconsistent KPI outputs, flag as
  non-reproducible and stop.
- Output directory not writable: abort and report the path error.

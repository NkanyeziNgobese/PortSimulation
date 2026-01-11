# Code Commenting Standard (Interview-Ready, Stable, ASCII)

This repo favors comment blocks that are easy to explain while scrolling, WITHOUT changing runtime behavior.
Comments should be structural and stable. Narrative framing belongs in docs.

## Required comment sections (for key scripts/modules)

1) Top-of-file: "INTERVIEW WALKTHROUGH (Where this fits)"

- Purpose (1-2 lines)
- Where it fits in the system/flow (callers, dependencies, artifacts)
- Inputs / Outputs (bullets)
- Determinism note (ONLY if relevant): seed + determinism + why same seed matters + RNG draw-order nuance

1) Per-function teaching blocks

- What the function does (simple)
- Why it exists in the flow
- Inputs / Outputs
- Key edge cases / failure modes (only if real)

1) Bottom-of-file: "CLOSING NOTE"

- Summary (what the file achieves)
- How to verify (short, numbered)
- Next steps / extension points

## Good example (short snippet)

Example shape (do not copy/paste blindly; adapt to the file):
```
# ====================================================================================================
# INTERVIEW WALKTHROUGH (Where this fits)
# Purpose: Deterministic demo runner that turns (config + seed) into file artifacts.
# Inputs: config dict, seed, output dir
# Outputs: kpis.csv, metadata.json, plots/, run.log
# Determinism note (seed):
# - `seed` initializes the PRNG so the run is reproducible.
# - Same seed helps A/B fairness (baseline vs after), but per-entity samples can diverge if RNG draw order changes.
# ====================================================================================================

# ----------------------------------------------------------------------------------------------------
# run_demo
# What it does: Runs the simulation and writes kpis.csv and metadata.json.
# Failure modes: Missing columns, empty outputs, invalid overrides -> raises.
# ----------------------------------------------------------------------------------------------------
def run_demo(...):
    ...
```

## Seed + determinism guidance (include the nuance)

Use this wording (keep it short and ASCII-only):

- The simulation uses pseudo-random sampling (arrivals, dwell times, service times).
- `seed` initializes the pseudo-random number generator (PRNG).
- Determinism: same code + same config + same seed -> reproducible outputs.
- Why we reuse the same seed (baseline vs after): reduce random variation for a fair A/B comparison.
- Nuance (important): same seed does NOT guarantee identical per-entity samples if overrides change event ordering
  and therefore change the order/number of RNG draws.


## Tail metrics / percentiles guidance (p90/p95)

Use this wording (short, teachable):

- p90 is the value X where 90% of cases are <= X.
- p95 is the value X where 95% of cases are <= X (only the slowest 5% are above it).
- Congestion creates long tails, so mean alone can hide the worst-case user experience.
- Show mean + p95 together: typical vs tail pain.

Tiny example you can use in comments:

- "If 95% finish under 60 min but 5% take 180+ min, the mean can look fine while p95 reveals the tail."

## Agent Skills checklist (VS Code)

- Skills live in this repo at `.github/skills/<skill-name>/SKILL.md`.
- Enable Agent mode (setting name): `chat.agent.enabled`
- Quick local verification:
  1) Run: `rg -n \"name: interview-ready-comments|name: explanation-layer\" .github/skills -S`
  2) Confirm both SKILL.md files are present with YAML frontmatter.
- Example prompt to trigger a skill (one line):
  - "Apply interview-ready-comments to scripts/run_simulation.py (comments only; do not change behavior)."

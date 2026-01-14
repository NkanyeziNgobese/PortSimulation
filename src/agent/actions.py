# ====================================================================================================
# Fork Point: Policy Contract (Decide + Apply)
#
# This module is the "policy layer" that constrains the agent. It defines:
# - the ONLY scenario knobs the agent is allowed to touch (ALLOWED_PARAMETERS)
# - global guardrails (max actions and total delta caps)
# - the stage-to-action table used to map bottlenecks to safe interventions (ACTION_MAP)
#
# How it is referenced in the main loop (indirectly):
# - scripts/run_agentic_apply_demo.py calls recommend(...) in src/agent/recommend.py
# - recommend.py imports this module and reads ACTION_MAP + guardrail constants
# - This module is not called directly by the orchestrator; it is used indirectly via recommend().
#
# How it relates to Apply/validation:
# - scripts/run_agentic_apply_demo.py calls apply_actions(...) in src/agent/apply.py
# - apply_actions(...) enforces max_actions / max_total_delta and parameter existence/types
# - src/sim/overrides.py validates final overrides against the scenario schema and resource bounds
#
# Interview framing:
# - Treat this file as the shared "policy contract" for both DECIDE and APPLY.
# - It is intentionally small and conservative for safety and reviewer clarity.
# ====================================================================================================

from __future__ import annotations

# ALLOWED_PARAMETERS:
# - Supply-side "capacity knobs" that increase service capacity (resources), not demand.
# - These are deliberately discrete ints so overrides are easy to validate and reason about.
ALLOWED_PARAMETERS = [
    "num_scanners",
    "num_loaders",
    "yard_equipment_capacity",
    "num_gate_in",
    "num_gate_out",
    "num_cranes",
]

# FORBIDDEN_ACTIONS:
# - Things we intentionally do NOT let the agent change in the demo loop.
# - These are excluded to avoid "gaming" outcomes and to preserve fair baseline vs after comparability.
FORBIDDEN_ACTIONS = [
    "arrival rates",
    "flow mix",
    "dwell distributions",
    "vessel layer toggles",
    "data/profile rewrites",
]

# MAX_ACTIONS_DEFAULT:
# - Bound the decision to a small number of changes per iteration (readable + safer).
MAX_ACTIONS_DEFAULT = 2

# MAX_TOTAL_DELTA_DEFAULT:
# - Bound the total magnitude of changes across actions (prevents runaway capacity increases).
MAX_TOTAL_DELTA_DEFAULT = 2

# DEFAULT_ACTION_BOUNDS:
# - Min/max bounds exist for type safety and future extension (even if demo bounds are wide).
# - Apply/validation can reject actions that would push a parameter outside allowed ranges.
DEFAULT_ACTION_BOUNDS = {
    "min": 1,
    "max": 10,
}

# ----------------------------------------------------------------------------------------------------
# _increase_param_action
# Purpose (simple): Build a +1 delta action dict for a specific parameter.
# Loop stage(s): Decide (action mapping)
# Inputs: `param`, `action_name`, `rationale`
# Outputs: dict with action, param, delta=1, rationale, min, max
# Why it exists: Keeps ACTION_MAP entries consistent and avoids duplication.
# Example input/output: ("num_gate_in","INCREASE_GATE_IN","Reduce gate waits") -> {"param":"num_gate_in","delta":1,...}
# ----------------------------------------------------------------------------------------------------
def _increase_param_action(param: str, action_name: str, rationale: str) -> dict[str, int | str]:
    return {
        "action": action_name,
        "param": param,
        "delta": 1,
        "rationale": rationale,
        **DEFAULT_ACTION_BOUNDS,
    }

# ----------------------------------------------------------------------------------------------------
# _increase_yard_equipment_action
# Purpose (simple): Convenience wrapper for yard equipment capacity increases.
# Loop stage(s): Decide (action mapping)
# Inputs: `rationale` string
# Outputs: dict action for yard_equipment_capacity with delta=+1
# Why it exists: Makes ACTION_MAP entries more readable.
# Example input/output: "Reduce yard waits" -> {"param":"yard_equipment_capacity","delta":1,...}
# ----------------------------------------------------------------------------------------------------
def _increase_yard_equipment_action(rationale: str) -> dict[str, int | str]:
    return _increase_param_action(
        "yard_equipment_capacity",
        "INCREASE_YARD_EQUIPMENT",
        rationale,
    )

# ----------------------------------------------------------------------------------------------------
# _increase_gate_out_action
# Purpose (simple): Convenience wrapper for gate-out capacity increases.
# Loop stage(s): Decide (action mapping)
# Inputs: `rationale` string
# Outputs: dict action for num_gate_out with delta=+1
# Why it exists: Keeps ACTION_MAP focused on stage intent instead of boilerplate.
# Example input/output: "Reduce exit queues" -> {"param":"num_gate_out","delta":1,...}
# ----------------------------------------------------------------------------------------------------
def _increase_gate_out_action(rationale: str) -> dict[str, int | str]:
    return _increase_param_action(
        "num_gate_out",
        "INCREASE_GATE_OUT",
        rationale,
    )

# ----------------------------------------------------------------------------------------------------
# _increase_gate_in_action
# Purpose (simple): Convenience wrapper for gate-in capacity increases.
# Loop stage(s): Decide (action mapping)
# Inputs: `rationale` string
# Outputs: dict action for num_gate_in with delta=+1
# Why it exists: Keeps ACTION_MAP concise and consistent.
# Example input/output: "Reduce pickup delays" -> {"param":"num_gate_in","delta":1,...}
# ----------------------------------------------------------------------------------------------------
def _increase_gate_in_action(rationale: str) -> dict[str, int | str]:
    return _increase_param_action(
        "num_gate_in",
        "INCREASE_GATE_IN",
        rationale,
    )

# ----------------------------------------------------------------------------------------------------
# _increase_scanners_action
# Purpose (simple): Convenience wrapper for scanner capacity increases.
# Loop stage(s): Decide (action mapping)
# Inputs: `rationale` string
# Outputs: dict action for num_scanners with delta=+1
# Why it exists: Keeps ACTION_MAP entries readable.
# Example input/output: "Reduce scan queues" -> {"param":"num_scanners","delta":1,...}
# ----------------------------------------------------------------------------------------------------
def _increase_scanners_action(rationale: str) -> dict[str, int | str]:
    return _increase_param_action(
        "num_scanners",
        "INCREASE_SCANNERS",
        rationale,
    )

# ----------------------------------------------------------------------------------------------------
# _increase_loaders_action
# Purpose (simple): Convenience wrapper for loader capacity increases.
# Loop stage(s): Decide (action mapping)
# Inputs: `rationale` string
# Outputs: dict action for num_loaders with delta=+1
# Why it exists: Keeps ACTION_MAP concise and consistent.
# Example input/output: "Reduce loading waits" -> {"param":"num_loaders","delta":1,...}
# ----------------------------------------------------------------------------------------------------
def _increase_loaders_action(rationale: str) -> dict[str, int | str]:
    return _increase_param_action(
        "num_loaders",
        "INCREASE_LOADERS",
        rationale,
    )

# ACTION_MAP:
# - Keys are stage wait column names produced by Diagnose (see src/agent/diagnose.py).
# - Values are lists of safe actions we know how to justify and validate.
# - Actions are expressed as deltas so the agent proposes minimal increments, not absolute values.
# - Min/max bounds apply after baseline + delta (e.g., baseline 1 + delta 1 must stay within [min, max]).
#
# How it is used:
# - recommend.py reads this map to propose actions for the top bottleneck stages.
# - apply.py selects from those recommended actions (bounded by max_actions/max_total_delta).
# - overrides.py validates the final overrides (schema keys, types, and resource >= 1 checks).
#
# Some stages intentionally map to an empty list (e.g., pre_pickup_wait):
# - This means "no safe intervention encoded yet" rather than guessing.
ACTION_MAP = {
    "scan_wait": [
        _increase_scanners_action(
            "Increase scanner capacity to reduce scan queue waits.",
        )
    ],
    "yard_to_scan_wait": [
        _increase_yard_equipment_action(
            "Increase yard equipment capacity to reduce yard-to-scan waits.",
        )
    ],
    "yard_to_truck_wait": [
        _increase_yard_equipment_action(
            "Increase yard equipment capacity to reduce yard-to-truck waits.",
        )
    ],
    "loading_wait": [
        _increase_loaders_action(
            "Increase loader capacity to reduce loading queue waits.",
        )
    ],
    "gate_wait": [
        _increase_gate_out_action(
            "Increase gate-out capacity to reduce exit queue waits.",
        )
    ],
    "pre_pickup_wait": [],
    "ready_to_pickup_wait": [
        _increase_gate_in_action(
            "Increase gate-in capacity to reduce pickup delays (proxy).",
        )
    ],
    "yard_equipment_wait": [
        _increase_yard_equipment_action(
            "Increase yard equipment capacity to reduce yard equipment waits.",
        )
    ],
}


# Return to orchestrator note:
# - Once recommend() produces decision.json using this policy, the orchestrator proceeds to APPLY,
#   where overrides are validated and then the simulation is re-run for comparison.

# ----------------------------------------------------------------------------------------------------
# Closing summary
#
# This module defines the small, allowlisted action vocabulary for the Decide stage and enforces
# that the orchestrator only sees safe, +1 delta actions indirectly via recommend().
# ----------------------------------------------------------------------------------------------------

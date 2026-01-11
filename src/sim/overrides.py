from __future__ import annotations

from typing import Any, Dict

from .scenarios import SCENARIO_KEYS


# ====================================================================================================
# Where this fits in the 6-stage loop (Option B Demo)
#
# Stage: 4) APPLY (Safety Gate)
#
# Purpose:
# - Validate and merge agent-proposed overrides onto a scenario config dict.
# - Prevent typos/unknown keys, type mismatches, and invalid resource counts.
#
# Why it matters:
# - Governance: the agent can only change known, allowed knobs.
# - Reproducibility: merged configs are safe to serialize and re-run deterministically.
# - Safety: prevents nonsensical states (e.g., negative capacity resources).
#
# Output:
# - A merged config dict that can be safely converted into `ScenarioConfig` for the "after" run.
#
# Talk track:
# - "This module is the safety gate: it ensures the agent can only apply allowed, type-correct,
#   bounded config changes."
# ====================================================================================================


# ALLOWED_OVERRIDE_KEYS:
# - Derived from `SCENARIO_KEYS` (the ScenarioConfig dataclass fields).
# - Prevents unknown parameters, typos, and hidden knobs from being injected via overrides.
ALLOWED_OVERRIDE_KEYS = set(SCENARIO_KEYS)

# RESOURCE_KEYS:
# - A curated subset of "capacity knobs" (resource counts).
# - We enforce int >= 1 because zero/negative resources are nonsensical and can break the model.
RESOURCE_KEYS = {
    "num_scanners",
    "num_loaders",
    "yard_equipment_capacity",
    "num_gate_in",
    "num_gate_out",
    "num_cranes",
}


# ----------------------------------------------------------------------------------------------------
# _validate_type
# Purpose (simple): Validate an override value against the base config's value type.
# Where used in the loop: APPLY stage (called by apply_overrides during merge)
# Inputs: key name, proposed override value, and the expected base value
# Output/side effects: None (raises ValueError on mismatch)
# Failure behavior: Raises ValueError with a clear, key-specific error message
# Interview explanation (1-2 lines): "This is defensive programming for safe automation: before we
# apply an override, we make sure its type matches what the simulation expects."
# ----------------------------------------------------------------------------------------------------
def _validate_type(key: str, value: Any, expected: Any) -> None:
    # Teaching note:
    # - We validate against the existing base config's value type (the "schema" comes from the baseline).
    # - Python nuance: bool is a subclass of int, so we must treat bool separately from int checks.
    if isinstance(expected, bool):
        if not isinstance(value, bool):
            raise ValueError(f"Override '{key}' must be bool.")
        return
    if isinstance(expected, int) and not isinstance(expected, bool):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"Override '{key}' must be int.")
        return
    if isinstance(expected, float):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"Override '{key}' must be float.")
        return
    if isinstance(expected, str):
        if not isinstance(value, str):
            raise ValueError(f"Override '{key}' must be str.")
        return
    if isinstance(expected, list):
        if not isinstance(value, list):
            raise ValueError(f"Override '{key}' must be list.")
        return


# ----------------------------------------------------------------------------------------------------
# apply_overrides
# Purpose (simple): Safely merge override values into a base config dict.
# Where used in the loop: APPLY stage (scripts/run_simulation.py merges base config + overrides before re-run)
# Inputs: `config` (base config dict), `overrides` (proposed key->value changes)
# Output/side effects: Returns a NEW merged dict (does not mutate the input dict)
# Failure behavior: Raises ValueError for unknown keys, missing base keys, type mismatches, or invalid resources
# Interview explanation (1-2 lines): "This is the safety gate that turns a proposed overrides.json into
# a validated config we can safely re-run."
# ----------------------------------------------------------------------------------------------------
def apply_overrides(config: Dict[str, Any], overrides: Dict[str, Any]) -> Dict[str, Any]:
    # Base config must be a non-empty dict; this is our "schema" and reference for type checking.
    if not isinstance(config, dict) or not config:
        raise ValueError("Config must be a non-empty dict.")
    # No overrides means "no change" - return a copy to avoid accidental mutation of the caller's dict.
    if not overrides:
        return dict(config)

    # CLI note: overrides.json is treated as a small "patch" applied to a full base config.
    # We validate keys and types to prevent unsafe parameter injection from the command line.
    # Failure mode (Apply / safety gate):
    # - Unknown keys, wrong types, or invalid resources trigger a hard stop.
    # - This prevents unsafe parameter injection and preserves model sanity.
    # Reject unknown keys early (prevents typos and hidden knobs).
    unknown = [key for key in overrides if key not in ALLOWED_OVERRIDE_KEYS]
    if unknown:
        raise ValueError(f"Unknown override keys: {', '.join(sorted(unknown))}")

    merged = dict(config)
    for key, value in overrides.items():
        # Validate key is in the base config, validate type vs the base value, then overwrite.
        if key not in merged:
            raise ValueError(f"Override key not in base config: {key}")
        _validate_type(key, value, merged[key])
        merged[key] = value

    # Post-merge sanity checks for resource knobs (capacity counts must be positive integers).
    for key in RESOURCE_KEYS:
        if key in merged:
            value = merged[key]
            if not isinstance(value, int) or value < 1:
                raise ValueError(f"{key} must be an int >= 1.")

    return merged


# ----------------------------------------------------------------------------------------------------
# Closing notes (for interviews / demos)
#
# - This module enforces the "bounded apply" contract for Option B: known keys + correct types + sane resources.
# - Limitation: it validates schema/types and basic resource sanity, not operational/economic feasibility.
# - Future guardrails (budget, space, workforce constraints) would be layered on top of this safety gate.
# ----------------------------------------------------------------------------------------------------

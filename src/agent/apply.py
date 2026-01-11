from __future__ import annotations

# ====================================================================================================
# How this file fits into the Bounded Agentic Bottleneck Loop (Option B Demo)
#
# Stage 4: APPLY (safety gate).
# - Inputs: baseline_config + recommended_actions (from Stage 3: DECIDE / recommend.py).
# - Outputs: (overrides dict, applied action audit list) -> written as overrides.json by the orchestrator.
# - Call chain: run_agentic_apply_demo.py -> apply_actions(...) -> check_action_policy(...) -> overrides
# ====================================================================================================
#
# 
# "This module is where recommendations become safe, auditable config changes. If anything violates
# guardrails, we prefer to apply nothing rather than apply risky changes."
# ====================================================================================================

from typing import Dict, List, Tuple

from .actions import MAX_ACTIONS_DEFAULT, MAX_TOTAL_DELTA_DEFAULT
from .policy import check_action_policy


# ----------------------------------------------------------------------------------------------------
# apply_actions
# Purpose (simple): Turn recommended actions into bounded overrides plus an audit trail.
# Loop stage: Apply
# Inputs: baseline_config, recommended_actions, max_actions, max_total_delta
# Outputs:
# - overrides: only the keys we change (patch-style dict)
# - applied: audit list used later in agentic_summary.md
# Failure behavior: raises ValueError for invalid params/types/bounds; otherwise returns safe partials.
# ----------------------------------------------------------------------------------------------------
def apply_actions(
    baseline_config: Dict[str, object],
    recommended_actions: List[dict],
    max_actions: int = MAX_ACTIONS_DEFAULT,
    max_total_delta: int = MAX_TOTAL_DELTA_DEFAULT,
) -> Tuple[Dict[str, object], List[dict]]:
    # Failure mode (Apply / governance):
    # - If action bounds are exceeded (max_actions, max_total_delta, per-param min/max), we skip or abort.
    # - The goal is safety: prefer "no apply" over forcing unsafe changes.
    # Teaching note (delta + one-iteration guardrails):
    # - delta = size of a single knob turn (here constrained to +1).
    # - total_delta = cumulative budget spent across actions.
    # - max_actions = how many knobs we can touch in this single Option B iteration.
    # - Why: keeps A/B comparisons interpretable and prevents runaway optimization.
    if not recommended_actions:
        # Empty recommendations => no apply; return empty overrides and audit list.
        return {}, []

    overrides: Dict[str, object] = {}
    applied: List[dict] = []
    total_delta = 0

    # Core idea: apply a small delta to the baseline value to produce overrides.json.
    # - baseline + delta -> new_value (e.g., num_gate_in 1 + 1 -> 2)
    # - max_actions caps the number of changes; max_total_delta caps the total change budget
    #
    # Concrete mini-example:
    # - baseline_config: num_gate_in=1, num_loaders=2
    # - recommended_actions: [{param: num_gate_in, delta: +1}, {param: num_loaders, delta: +1}]
    # - overrides => {"num_gate_in": 2, "num_loaders": 3}
    # - applied list records baseline->applied for audit
    for action in recommended_actions:
        policy_status = check_action_policy(
            action,
            applied_count=len(applied),
            max_actions=max_actions,
            total_delta=total_delta,
            max_total_delta=max_total_delta,
        )
        if policy_status.reached_max_actions:
            # Bound on number of actions: stop adding more.
            # Recovery: return current safe overrides (partial or empty).
            break
        if policy_status.exceeded_total_delta:
            # Bound on total change magnitude: stop before exceeding.
            # Recovery: return current safe overrides (partial or empty).
            break

        delta = policy_status.delta

        param = action.get("param")
        if not param or param not in baseline_config:
            # Failure mode: action refers to a missing config key (policy/config mismatch).
            raise ValueError(f"Action parameter not found in baseline config: {param}")

        base_value = baseline_config[param]
        if not isinstance(base_value, int):
            # Failure mode: apply only supports integer resource knobs.
            raise ValueError(f"Baseline value for {param} must be int.")

        new_value = base_value + delta
        min_allowed = action.get("min")
        max_allowed = action.get("max")
        if min_allowed is not None and new_value < min_allowed:
            # Failure mode: proposed change violates per-action min bound.
            raise ValueError(f"Action for {param} below min bound.")
        if max_allowed is not None and new_value > max_allowed:
            # Failure mode: proposed change violates per-action max bound.
            raise ValueError(f"Action for {param} above max bound.")

        # Safe apply path: record override and audit trail entry.
        overrides[param] = new_value
        applied.append(
            {
                "action": action.get("action"),
                "param": param,
                "delta": delta,
                "baseline": base_value,
                "applied": new_value,
            }
        )
        total_delta += delta

    return overrides, applied


# ----------------------------------------------------------------------------------------------------
# Closing statement:
# - This module guarantees bounded, explainable changes and produces an audit trail for reviewers.
# ----------------------------------------------------------------------------------------------------

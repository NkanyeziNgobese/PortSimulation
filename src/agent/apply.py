from __future__ import annotations

from typing import Dict, List, Tuple

from .actions import MAX_ACTIONS_DEFAULT, MAX_TOTAL_DELTA_DEFAULT
from .policy import check_action_policy


def apply_actions(
    baseline_config: Dict[str, object],
    recommended_actions: List[dict],
    max_actions: int = MAX_ACTIONS_DEFAULT,
    max_total_delta: int = MAX_TOTAL_DELTA_DEFAULT,
) -> Tuple[Dict[str, object], List[dict]]:
    # Failure mode (Apply / governance):
    # - If action bounds are exceeded (max_actions, max_total_delta, per-param min/max), we skip or abort.
    # - The goal is safety: prefer "no apply" over forcing unsafe changes.
    if not recommended_actions:
        return {}, []

    overrides: Dict[str, object] = {}
    applied: List[dict] = []
    total_delta = 0

    # Core idea: apply a small delta to the baseline value to produce overrides.json.
    # - baseline + delta -> new_value (e.g., num_gate_in 1 + 1 -> 2)
    # - max_actions caps the number of changes; max_total_delta caps the total change budget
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
            break
        if policy_status.exceeded_total_delta:
            # Bound on total change magnitude: stop before exceeding.
            break

        delta = policy_status.delta

        param = action.get("param")
        if not param or param not in baseline_config:
            raise ValueError(f"Action parameter not found in baseline config: {param}")

        base_value = baseline_config[param]
        if not isinstance(base_value, int):
            raise ValueError(f"Baseline value for {param} must be int.")

        new_value = base_value + delta
        min_allowed = action.get("min")
        max_allowed = action.get("max")
        if min_allowed is not None and new_value < min_allowed:
            raise ValueError(f"Action for {param} below min bound.")
        if max_allowed is not None and new_value > max_allowed:
            raise ValueError(f"Action for {param} above max bound.")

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

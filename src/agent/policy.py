from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class ActionPolicyStatus:
    delta: int
    reached_max_actions: bool
    exceeded_total_delta: bool

    @property
    def can_apply(self) -> bool:
        return not self.reached_max_actions and not self.exceeded_total_delta


def check_action_policy(
    action: Dict[str, object],
    *,
    applied_count: int,
    max_actions: int,
    total_delta: int,
    max_total_delta: int,
) -> ActionPolicyStatus:
    reached_max_actions = applied_count >= max_actions
    if reached_max_actions:
        return ActionPolicyStatus(
            delta=0,
            reached_max_actions=True,
            exceeded_total_delta=False,
        )

    delta = int(action.get("delta", 0))
    if delta < 0:
        raise ValueError("Action delta must be non-negative.")
    if delta > 1:
        raise ValueError("Action delta must be +1 per guardrails.")

    exceeded_total_delta = total_delta + delta > max_total_delta
    return ActionPolicyStatus(
        delta=delta,
        reached_max_actions=False,
        exceeded_total_delta=exceeded_total_delta,
    )

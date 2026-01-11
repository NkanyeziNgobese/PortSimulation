from __future__ import annotations

# ====================================================================================================
# How this file fits into the 6-stage Option B loop
#
# Stage 4 (APPLY) safety gate / guardrails enforcement:
# - run_agentic_apply_demo.py -> src/agent/apply.py -> check_action_policy(...)
# - apply.py uses this policy to decide whether to accept, skip, or stop applying actions.
# ====================================================================================================
#
# Interview soundbite:
# "This file is the tiny rules engine that prevents the agent from over-correcting:
#  it limits how many knobs we turn and how far we turn them."
# ====================================================================================================

from dataclasses import dataclass
from typing import Dict


# ----------------------------------------------------------------------------------------------------
# ActionPolicyStatus
# Purpose (simple): Report whether a proposed action can be applied under the guardrails.
# Where used in the loop: Apply stage (apply.py checks this before making overrides).
# Fields:
# - delta: the proposed change size for this action (usually +1)
# - reached_max_actions: True if we already applied the action count limit
# - exceeded_total_delta: True if this action would exceed the total delta budget
# can_apply: convenience flag (True only if both guardrails are still satisfied).
# ----------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class ActionPolicyStatus:
    delta: int
    reached_max_actions: bool
    exceeded_total_delta: bool

    @property
    def can_apply(self) -> bool:
        return not self.reached_max_actions and not self.exceeded_total_delta


# ----------------------------------------------------------------------------------------------------
# check_action_policy
# Purpose (simple): Enforce per-action and total guardrails before applying an action.
# Where used in the loop: Apply stage (apply.py calls this for each recommended action).
# Inputs: action dict, applied_count, max_actions, total_delta, max_total_delta
# Outputs: ActionPolicyStatus (caller checks status.can_apply before applying).
# Failure behavior:
# - reached_max_actions: returns status with reached_max_actions=True
# - negative delta: raises ValueError
# - delta > 1: raises ValueError (Option B guardrail: only +1 per action)
# - exceeded_total_delta: returns status with exceeded_total_delta=True
# Interview explanation: "We allow small, bounded increments; anything outside the guardrails is skipped
# or stopped to keep the demo safe and auditable."
# ----------------------------------------------------------------------------------------------------
def check_action_policy(
    action: Dict[str, object],
    *,
    applied_count: int,
    max_actions: int,
    total_delta: int,
    max_total_delta: int,
) -> ActionPolicyStatus:
    # Teaching note (delta meaning):
    # - delta = change from baseline for one parameter (e.g., num_loaders +1).
    # - total_delta = sum of deltas applied so far.
    # - max_total_delta = total budget across all deltas (Option B uses 2).
    # Why cap deltas: auditability, avoids overfitting, and keeps runtime/interpretation clean.
    #
    # Micro-example (Option B):
    # - max_actions=2, max_total_delta=2
    # - action1 delta=1 -> accepted (total_delta 0->1)
    # - action2 delta=1 -> accepted (total_delta 1->2)
    # - action3 delta=1 -> rejected due to reached_max_actions=True (or exceeded_total_delta=True)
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

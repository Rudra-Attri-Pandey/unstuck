"""Detect repeated outcomes without stopping productive tool use."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Literal

Outcome = Literal["success", "error", "pending", "unknown_write"]


@dataclass(frozen=True)
class LoopDecision:
    """Describe the next action and the evidence behind it."""

    action: Literal["continue", "halt", "pause"]
    reason: str
    observations: int
    next_step: str


class ProgressLoopAlarm:
    """Track stable action or error keys within one run."""

    def __init__(self) -> None:
        self._recent: deque[tuple[str, str, str]] = deque(maxlen=4)

    def observe(
        self,
        tool: str,
        action_key: str,
        *,
        outcome: Outcome = "success",
        error_key: str | None = None,
        progressed: bool = False,
    ) -> LoopDecision:
        """Evaluate a completed tool observation before the next call."""
        if outcome not in ("success", "error", "pending", "unknown_write"):
            raise ValueError("Unknown tool outcome")
        if outcome == "unknown_write":
            return LoopDecision("pause", "unknown_write", 1, "Verify the external state before retrying.")
        if progressed:
            self.reset()
            return LoopDecision("continue", "progress", 0, "Continue from the new state.")
        if outcome == "pending":
            return LoopDecision("continue", "pending", 0, "Poll within the caller's deadline.")

        key = error_key if outcome == "error" and error_key is not None else action_key
        self._recent.append((tool, outcome, key))
        recent = tuple(self._recent)
        if len(recent) >= 2 and recent[-1] == recent[-2]:
            return LoopDecision("halt", "repeated_outcome", 2, "Inspect the outcome and change approach.")
        if len(recent) == 4 and recent[:2] == recent[2:]:
            return LoopDecision("halt", "alternating_cycle", 4, "Break the cycle before continuing.")
        return LoopDecision("continue", "observing", 0, "Observe the next tool outcome.")

    def reset(self) -> None:
        """Clear the observations after verified progress or a new run."""
        self._recent.clear()

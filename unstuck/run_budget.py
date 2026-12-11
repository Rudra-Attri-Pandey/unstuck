"""Bound tool-call admission across a run."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from threading import Lock
from typing import Callable, Literal

BudgetReason = Literal["time_budget", "call_budget"]


@dataclass(frozen=True)
class BudgetSnapshot:
    """Describe the budget at a single point in the run."""

    calls_used: int
    calls_remaining: int | None
    seconds_remaining: float | None


class RunBudgetExceeded(RuntimeError):
    """Report why another tool call could not be admitted."""

    def __init__(self, reason: BudgetReason) -> None:
        super().__init__(reason)
        self.reason = reason


class RunBudget:
    """Share elapsed-time and call limits across one run."""

    def __init__(
        self,
        *,
        max_seconds: float | None = None,
        max_calls: int | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if max_seconds is not None and (not math.isfinite(max_seconds) or max_seconds < 0):
            raise ValueError("max_seconds must be finite and nonnegative")
        if max_calls is not None and (type(max_calls) is not int or max_calls < 0):
            raise ValueError("max_calls must be a nonnegative integer")
        self._clock = clock
        self._start = clock()
        self._max_seconds = max_seconds
        self._max_calls = max_calls
        self._calls = 0
        self._lock = Lock()

    @property
    def calls_used(self) -> int:
        """Return the number of admitted attempts."""
        with self._lock:
            return self._calls

    def snapshot(self) -> BudgetSnapshot:
        """Capture remaining time and calls without reserving either."""
        with self._lock:
            calls = None
            if self._max_calls is not None:
                calls = self._max_calls - self._calls
            seconds = None
            if self._max_seconds is not None:
                seconds = max(0.0, self._max_seconds - (self._clock() - self._start))
            return BudgetSnapshot(self._calls, calls, seconds)

    def stop_reason(self, delay: float = 0.0) -> BudgetReason | None:
        """Check whether another call could start after the delay."""
        if not math.isfinite(delay) or delay < 0:
            raise ValueError("delay must be finite and nonnegative")
        with self._lock:
            return self._stop_reason(delay)

    def claim_call(self) -> None:
        """Reserve one attempt or raise before the tool runs."""
        with self._lock:
            reason = self._stop_reason(0.0)
            if reason is not None:
                raise RunBudgetExceeded(reason)
            self._calls += 1

    def _stop_reason(self, delay: float) -> BudgetReason | None:
        if self._max_calls is not None and self._calls >= self._max_calls:
            return "call_budget"
        if self._max_seconds is not None and self._clock() - self._start + delay >= self._max_seconds:
            return "time_budget"
        return None

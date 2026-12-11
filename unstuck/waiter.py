"""Fix 1: polite waiting when rate-limited. No hammering, no crash."""

from __future__ import annotations

import asyncio
import math
import random
import time
from dataclasses import dataclass
from datetime import timezone
from email.utils import parsedate_to_datetime
from typing import Any, Awaitable, Callable, Literal, TypeVar

from .run_budget import RunBudget, RunBudgetExceeded

T = TypeVar("T")


class RetryPaused(RuntimeError):
    """Signal that a failed operation needs reconciliation before replay."""


class RetryableError(Exception):
    """Transient error worth retrying (429, 5xx, timeout)."""


class RateLimitedError(RetryableError):
    """Blocked by provider. Carries optional server wait hint."""

    retry_after: float | str | None

    def __init__(
        self,
        message: str = "rate limited",
        retry_after: float | str | None = None,
    ) -> None:
        super().__init__(message)
        self.retry_after = retry_after


# Errors we NEVER retry: bad request, bad key, bad output.
_DO_NOT_RETRY = (ValueError, TypeError, KeyError, AttributeError)


@dataclass(frozen=True)
class RetryDecision:
    """Describe the retry action, reason, and optional wait."""

    action: Literal["retry", "stop", "pause"]
    reason: str
    delay: float | None = None


def _retry_after_seconds(value: float | str | None) -> float | None:
    if value is None:
        return None
    try:
        delay = float(value)
    except OverflowError:
        return None
    except (TypeError, ValueError):
        if not isinstance(value, str):
            return None
        try:
            date = parsedate_to_datetime(value)
            if date.tzinfo is None:
                date = date.replace(tzinfo=timezone.utc)
            delay = date.timestamp() - time.time()
        except (TypeError, ValueError, OverflowError, OSError):
            return None
    return max(0.0, delay) if math.isfinite(delay) else None


class PoliteWaiter:
    """Retry transient failures with backoff.

    Example:
        waiter = PoliteWaiter(max_retries=4)
        result = waiter.run(my_api_call)
    """

    max_retries: int
    base_delay: float
    max_delay: float
    max_total_sleep: float | None
    sleeps: list[float]

    def __init__(
        self,
        max_retries: int = 4,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        max_total_sleep: float | None = None,
        *,
        budget: RunBudget | None = None,
        replay_safe: bool | None = None,
    ) -> None:
        if max_total_sleep is not None and (
            not math.isfinite(max_total_sleep) or max_total_sleep < 0
        ):
            raise ValueError("max_total_sleep must be finite and nonnegative")
        if type(max_retries) is not int or max_retries < 0:
            raise ValueError("max_retries must be a nonnegative integer")
        if any(not math.isfinite(delay) or delay < 0 for delay in (base_delay, max_delay)):
            raise ValueError("retry delays must be finite and nonnegative")
        self._budget = budget
        self._replay_safe = replay_safe
        self.max_total_sleep = max_total_sleep
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.sleeps = []  # recorded for tests / logs

    def _wait_time(
        self,
        attempt: int,
        retry_after: float | str | None = None,
    ) -> float:
        delay = _retry_after_seconds(retry_after)
        if delay is not None:
            return delay
        try:
            cap = min(self.max_delay, math.ldexp(self.base_delay, attempt))
        except OverflowError:
            cap = self.max_delay
        return random.uniform(0, cap)

    def retry_decision(
        self, error: Exception, attempt: int, total_sleep: float = 0.0,
    ) -> RetryDecision:
        """Explain whether to retry after a zero-based attempt."""
        if type(attempt) is not int or attempt < 0:
            raise ValueError("attempt must be a nonnegative integer")
        if not math.isfinite(total_sleep) or total_sleep < 0:
            raise ValueError("total_sleep must be finite and nonnegative")
        if isinstance(error, _DO_NOT_RETRY):
            return RetryDecision("stop", "permanent_error")
        if self._replay_safe is False:
            return RetryDecision("pause", "replay_unconfirmed")
        transient = isinstance(error, RetryableError)
        limit = self.max_retries if transient else min(1, self.max_retries)
        if attempt >= limit:
            return RetryDecision("stop", "retry_limit")
        delay = self._wait_time(attempt, getattr(error, "retry_after", None) if transient else None)
        if self.max_total_sleep is not None and total_sleep + delay > self.max_total_sleep:
            return RetryDecision("stop", "sleep_budget")
        if self._budget is not None:
            reason = self._budget.stop_reason(delay)
            if reason is not None:
                return RetryDecision("stop", reason)
        return RetryDecision("retry", "transient_error" if transient else "unclassified_error", delay)

    def _retry_delay(self, error: Exception, attempt: int, total_sleep: float) -> float | None:
        decision = self.retry_decision(error, attempt, total_sleep)
        if decision.action == "pause":
            raise RetryPaused(decision.reason) from error
        if decision.reason in ("time_budget", "call_budget"):
            raise RunBudgetExceeded(decision.reason) from error
        return decision.delay

    def run(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Run a callable with the configured retry policy."""
        last_error: Exception | None = None
        total_sleep = 0.0
        for attempt in range(self.max_retries + 1):
            if self._budget is not None:
                self._budget.claim_call()
            try:
                return func(*args, **kwargs)
            except Exception as error:
                last_error = error
                delay = self._retry_delay(error, attempt, total_sleep)
                if delay is None:
                    raise
            total_sleep += delay
            self.sleeps.append(delay)
            time.sleep(delay)
        raise last_error  # type: ignore[misc]

    async def run_async(self, func: Callable[..., Awaitable[T]], *args: Any, **kwargs: Any) -> T:
        """Await an async callable and yield to the event loop between retries."""
        last_error: Exception | None = None
        total_sleep = 0.0
        for attempt in range(self.max_retries + 1):
            if self._budget is not None:
                self._budget.claim_call()
            try:
                return await func(*args, **kwargs)
            except Exception as error:
                last_error = error
                delay = self._retry_delay(error, attempt, total_sleep)
                if delay is None:
                    raise
            total_sleep += delay
            self.sleeps.append(delay)
            await asyncio.sleep(delay)
        raise last_error  # type: ignore[misc]

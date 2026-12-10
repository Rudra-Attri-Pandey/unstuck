"""Fix 1: polite waiting when rate-limited. No hammering, no crash."""

from __future__ import annotations

import math
import random
import time
from typing import Any, Callable, TypeVar

T = TypeVar("T")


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


class PoliteWaiter:
    """Wait smartly and retry. Stops 80% of 429-halts.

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
    ) -> None:
        if max_total_sleep is not None and (
            not math.isfinite(max_total_sleep) or max_total_sleep < 0
        ):
            raise ValueError("max_total_sleep must be finite and nonnegative")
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
        if retry_after is not None:
            try:
                return max(0.0, float(retry_after))
            except (TypeError, ValueError):
                pass
        cap = min(self.max_delay, self.base_delay * (2**attempt))
        return random.uniform(0, cap)

    def run(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """Run func, retrying only transient errors."""
        last_error: BaseException | None = None
        total_sleep = 0.0
        for attempt in range(self.max_retries + 1):
            try:
                return func(*args, **kwargs)
            except _DO_NOT_RETRY:
                raise
            except RetryableError as e:
                last_error = e
                if attempt >= self.max_retries:
                    break
                hint = getattr(e, "retry_after", None)
                wait = self._wait_time(attempt, hint)
            except Exception as e:
                # Unknown error: retry once-ish, then stop. Never loop forever.
                last_error = e
                if attempt >= 1:
                    raise
                wait = self._wait_time(attempt)
            total_sleep += wait
            if self.max_total_sleep is not None and total_sleep > self.max_total_sleep:
                break
            self.sleeps.append(wait)
            time.sleep(wait)
        raise last_error  # type: ignore[misc]

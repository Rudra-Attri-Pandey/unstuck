"""Run a local token bucket with PoliteWaiter."""

from __future__ import annotations

import math
from time import monotonic
from typing import Callable

from unstuck import PoliteWaiter, RateLimitedError


class TokenBucket:
    """Allow a burst, then replenish tokens at a fixed rate."""

    def __init__(self, capacity: int, rate: float, clock: Callable[[], float] = monotonic) -> None:
        if capacity < 1 or not math.isfinite(rate) or rate <= 0:
            raise ValueError("capacity must be at least one and rate must be positive and finite")
        self.capacity = capacity
        self.rate = rate
        self.clock = clock
        self.tokens = float(capacity)
        self.updated = clock()

    def acquire(self) -> None:
        """Consume one token or report the wait for the next token."""
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens < 1:
            raise RateLimitedError(retry_after=(1 - self.tokens) / self.rate)
        self.tokens -= 1


if __name__ == "__main__":
    bucket = TokenBucket(capacity=2, rate=10)
    waiter = PoliteWaiter(max_total_sleep=1)
    for job in range(1, 5):
        waiter.run(bucket.acquire)
        print(f"Started job {job}")

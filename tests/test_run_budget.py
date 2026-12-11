"""Verify shared run budgets and explicit retry decisions offline."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import AsyncMock, Mock

import pytest

from unstuck import (
    PoliteWaiter,
    RateLimitedError,
    RetryPaused,
    RunBudget,
    RunBudgetExceeded,
)


def test_sync_and_async_share_attempts(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("unstuck.waiter.time.sleep", sleep)
    budget = RunBudget(max_calls=3)
    sync_call = Mock(side_effect=[RateLimitedError(retry_after=0), "sync"])
    async_call = AsyncMock(return_value="async")
    assert PoliteWaiter(budget=budget).run(sync_call) == "sync"
    assert asyncio.run(PoliteWaiter(budget=budget).run_async(async_call)) == "async"
    with pytest.raises(RunBudgetExceeded, match="call_budget"):
        PoliteWaiter(budget=budget).run(sync_call)
    assert sync_call.call_count == 2
    async_call.assert_awaited_once()
    assert budget.calls_used == 3


def test_claim_call_is_atomic_across_threads():
    budget = RunBudget(max_calls=4)

    def claim(_):
        try:
            budget.claim_call()
        except RunBudgetExceeded:
            return False
        return True

    with ThreadPoolExecutor(max_workers=8) as workers:
        assert sum(workers.map(claim, range(32))) == 4


def test_retry_wait_must_fit_remaining_run_time(monkeypatch):
    clock = Mock(return_value=0.0)
    sleep = Mock()
    monkeypatch.setattr("unstuck.waiter.time.sleep", sleep)
    waiter = PoliteWaiter(budget=RunBudget(max_seconds=5, clock=clock))

    def call():
        clock.return_value = 3.0
        raise RateLimitedError(retry_after=2)

    with pytest.raises(RunBudgetExceeded, match="time_budget") as caught:
        waiter.run(call)
    assert isinstance(caught.value.__cause__, RateLimitedError)
    sleep.assert_not_called()


def test_deadline_is_rechecked_after_async_sleep(monkeypatch):
    clock = Mock(return_value=0.0)
    call = AsyncMock(side_effect=RateLimitedError(retry_after=1))

    async def sleep(_):
        clock.return_value = 2.0

    monkeypatch.setattr("unstuck.waiter.asyncio.sleep", sleep)
    waiter = PoliteWaiter(budget=RunBudget(max_seconds=2, clock=clock))
    with pytest.raises(RunBudgetExceeded, match="time_budget"):
        asyncio.run(waiter.run_async(call))
    call.assert_awaited_once()


def test_ambiguous_write_pauses_instead_of_replaying():
    error = TimeoutError("write may have committed")
    call = Mock(side_effect=error)
    waiter = PoliteWaiter(replay_safe=False)
    assert waiter.retry_decision(error, 0).action == "pause"
    with pytest.raises(RetryPaused, match="replay_unconfirmed") as caught:
        waiter.run(call)
    assert caught.value.__cause__ is error
    call.assert_called_once()


@pytest.mark.parametrize(
    ("hint", "delay"),
    [
        ("5", 5),
        ("Thu, 01 Jan 1970 00:00:10 GMT", 6),
        ("Thu, 01 Jan 1970 00:00:02 GMT", 0),
        ("nan", 0.5),
        (float("inf"), 0.5),
        ("invalid", 0.5),
    ],
)
def test_retry_after_formats_and_invalid_hints(hint, delay, monkeypatch):
    monkeypatch.setattr("unstuck.waiter.time.time", lambda: 4)
    monkeypatch.setattr("unstuck.waiter.random.uniform", lambda low, high: 0.5)
    decision = PoliteWaiter(replay_safe=True).retry_decision(RateLimitedError(retry_after=hint), 0)
    assert decision.action == "retry"
    assert decision.delay == delay

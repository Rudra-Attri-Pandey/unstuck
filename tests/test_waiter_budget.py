"""Check retry sleep budgets without waiting in real time."""

from unittest.mock import Mock

import pytest

from unstuck import PoliteWaiter, RateLimitedError


def test_budget_is_cumulative_and_preserves_last_error(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("unstuck.waiter.time.sleep", sleep)
    error = RateLimitedError(retry_after=2)
    call = Mock(side_effect=[RateLimitedError(retry_after=1), error, "unexpected"])
    waiter = PoliteWaiter(max_total_sleep=2)

    with pytest.raises(RateLimitedError) as caught:
        waiter.run(call)

    assert caught.value is error
    assert call.call_count == 2
    assert waiter.sleeps == [1]
    sleep.assert_called_once_with(1)


def test_exact_budget_is_allowed_and_resets_per_run(monkeypatch):
    monkeypatch.setattr("unstuck.waiter.time.sleep", Mock())
    waiter = PoliteWaiter(max_total_sleep=1)
    for _ in range(2):
        call = Mock(side_effect=[RateLimitedError(retry_after=1), "ok"])
        assert waiter.run(call) == "ok"
    assert waiter.sleeps == [1, 1]


def test_zero_budget_blocks_unknown_error_backoff(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("unstuck.waiter.time.sleep", sleep)
    monkeypatch.setattr("unstuck.waiter.random.uniform", lambda low, high: 0.01)
    call = Mock(side_effect=RuntimeError("transient"))
    with pytest.raises(RuntimeError, match="transient"):
        PoliteWaiter(max_total_sleep=0).run(call)
    call.assert_called_once_with()
    sleep.assert_not_called()


@pytest.mark.parametrize("budget", [-1, float("nan"), float("inf")])
def test_invalid_budget_is_rejected(budget):
    with pytest.raises(ValueError, match="max_total_sleep"):
        PoliteWaiter(max_total_sleep=budget)

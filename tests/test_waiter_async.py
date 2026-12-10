import asyncio
from unittest.mock import AsyncMock

import pytest

from unstuck import PoliteWaiter, RateLimitedError


def test_async_retry_yields_and_forwards_arguments(monkeypatch):
    sleep = AsyncMock()
    monkeypatch.setattr("unstuck.waiter.asyncio.sleep", sleep)
    call = AsyncMock(side_effect=[RateLimitedError(retry_after=2), "ok"])
    waiter = PoliteWaiter(max_total_sleep=2)
    assert asyncio.run(waiter.run_async(call, 1, mode="fast")) == "ok"
    call.assert_awaited_with(1, mode="fast")
    sleep.assert_awaited_once_with(2)
    assert waiter.sleeps == [2]


@pytest.mark.parametrize("error", [RateLimitedError(retry_after=1), ValueError("invalid"), asyncio.CancelledError()])
def test_async_stop_preserves_error(error):
    call = AsyncMock(side_effect=error)
    async def check():
        with pytest.raises(type(error)) as caught:
            await PoliteWaiter(max_total_sleep=0).run_async(call)
        assert caught.value is error

    asyncio.run(check())
    call.assert_awaited_once()

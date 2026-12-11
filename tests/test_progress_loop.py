"""Compare existing guards and progress-aware decisions with offline traces."""

from unittest.mock import Mock

import pytest

from unstuck import LoopAlarm, PoliteWaiter, ProgressLoopAlarm


@pytest.mark.parametrize(
    ("trace", "expected", "baseline_calls", "new_calls"),
    [
        ([("check", "same", "same_error")] * 5, "repeated_outcome", 2, 2),
        (
            [("parse", char * 40, "invalid_title") for char in "abcd"],
            "repeated_outcome", None, 2,
        ),
        (
            [("check", chr(97 + i) * 40, key) for i, key in enumerate(("a", "b", "a", "b", "a"))],
            "alternating_cycle", None, 4,
        ),
    ],
)
def test_stalled_traces(trace, expected, baseline_calls, new_calls):
    baseline = LoopAlarm()
    old_calls = 0
    for tool, args, _ in trace:
        if baseline.record_action(tool, {"input": args}).startswith("halt_"):
            break
        old_calls += 1
    else:
        old_calls = None
    assert old_calls == baseline_calls

    candidate = ProgressLoopAlarm()
    for calls, (tool, args, error) in enumerate(trace, 1):
        decision = candidate.observe(tool, args, outcome="error", error_key=error)
        if decision.action == "halt":
            break
    assert decision.action == "halt"
    assert decision.reason == expected
    assert decision.observations == new_calls
    assert calls == new_calls


@pytest.mark.parametrize("outcome", ["pending", "error"])
def test_productive_traces_finish(outcome):
    baseline = LoopAlarm()
    assert [baseline.record_action("check", {"target": "job"}) for _ in range(3)][-1].startswith("halt_")

    candidate = ProgressLoopAlarm()
    previous_failures = 5
    for remaining_failures in (4, 3, 2, 1):
        progressed = outcome == "error" and remaining_failures < previous_failures
        decision = candidate.observe("check", "job", outcome=outcome, progressed=progressed)
        assert decision.action == "continue"
        previous_failures = remaining_failures
    completed = candidate.observe("check", "job", progressed=True)
    assert completed.reason == "progress"


def test_ambiguous_write_pauses_without_replay(monkeypatch):
    legacy_write = Mock(side_effect=[TimeoutError("unknown"), "duplicate"])
    monkeypatch.setattr("unstuck.waiter.time.sleep", lambda _: None)
    PoliteWaiter().run(legacy_write)
    assert legacy_write.call_count == 2

    write = Mock(side_effect=TimeoutError("unknown"))
    candidate = ProgressLoopAlarm()
    with pytest.raises(TimeoutError):
        write()
    decision = candidate.observe("write", "item", outcome="unknown_write", progressed=True)
    if decision.action == "continue":
        write()
    write.assert_called_once()
    assert decision.action == "pause"
    assert decision.reason == "unknown_write"


def test_progress_clears_stall_history():
    candidate = ProgressLoopAlarm()
    assert candidate.observe("check", "job").action == "continue"
    assert candidate.observe("check", "job", progressed=True).reason == "progress"
    assert candidate.observe("check", "job").action == "continue"
    assert candidate.observe("check", "job").action == "halt"

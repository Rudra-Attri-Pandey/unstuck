"""Exercise verified completion and local run reporting offline."""

import json

import pytest

from unstuck import RunBudget, RunTracker


def test_finish_requires_checks():
    with pytest.raises(ValueError, match="completion check"):
        RunTracker().finish({})


def test_verified_completion():
    tracker = RunTracker()
    assert tracker.verify_step("draft_saved", lambda: True).status == "passed"
    report = tracker.finish({"tests_pass": lambda: True, "artifact_exists": lambda: True})
    assert report.status == "completed"
    assert report.reason == "checks_passed"
    assert report.last_verified_step == "draft_saved"
    assert {check.name: check.status for check in report.checks} == {
        "tests_pass": "passed", "artifact_exists": "passed",
    }


def test_failed_or_errored_checks_do_not_complete():
    def broken():
        raise RuntimeError("sensitive tool output")

    tracker = RunTracker()
    tracker.verify_step("draft_saved", lambda: True)
    tracker.verify_step("patch_applied", broken)
    report = tracker.finish({
        "tests_pass": lambda: False,
        "artifact_exists": broken,
        "tool_succeeded": lambda: "sensitive output",
        "lint_passes": lambda: True,
    })
    assert report.status == "unverified"
    assert report.last_verified_step == "draft_saved"
    assert [check.status for check in report.checks] == ["failed", "error", "error", "passed"]
    assert "sensitive" not in report.to_json()


def test_stop_report_freezes_remaining_budget():
    now = [0.0]
    budget = RunBudget(max_seconds=10, max_calls=3, clock=lambda: now[0])
    tracker = RunTracker(budget)
    tracker.verify_step("draft_saved", lambda: True)
    budget.claim_call()
    now[0] = 9.0
    report = tracker.stop("halt_loop")
    budget.claim_call()
    now[0] = 12.0
    assert json.loads(report.to_json()) == {
        "status": "stopped",
        "reason": "halt_loop",
        "last_verified_step": "draft_saved",
        "checks": [],
        "budget": {"calls_used": 1, "calls_remaining": 2, "seconds_remaining": 1.0},
    }
    assert budget.snapshot().seconds_remaining == 0.0


def test_unlimited_budget_reports_null_remaining_limits():
    report = json.loads(RunTracker(RunBudget()).stop("manual_stop").to_json())
    assert report["budget"] == {"calls_used": 0, "calls_remaining": None, "seconds_remaining": None}

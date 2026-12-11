"""Verify completion and describe how an agent run ended."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass
from typing import Literal

from .run_budget import BudgetSnapshot, RunBudget


@dataclass(frozen=True)
class CheckResult:
    """Record a check identifier and its verdict."""

    name: str
    status: Literal["passed", "failed", "error"]


@dataclass(frozen=True)
class RunReport:
    """Capture an immutable outcome for local inspection."""

    status: Literal["completed", "unverified", "stopped"]
    reason: str
    last_verified_step: str | None
    checks: tuple[CheckResult, ...]
    budget: BudgetSnapshot | None

    def to_json(self) -> str:
        """Serialize the report for local display or storage."""
        return json.dumps(asdict(self), indent=2, allow_nan=False)


def _evaluate(name: str, check: Callable[[], bool]) -> CheckResult:
    try:
        verdict = check()
    except Exception:
        return CheckResult(name, "error")
    if verdict is True:
        return CheckResult(name, "passed")
    if verdict is False:
        return CheckResult(name, "failed")
    return CheckResult(name, "error")


class RunTracker:
    """Record verified steps and evaluate completion for one agent run."""

    def __init__(self, budget: RunBudget | None = None) -> None:
        self._budget = budget
        self._last_verified_step: str | None = None

    def verify_step(self, name: str, check: Callable[[], bool]) -> CheckResult:
        """Advance the resume point only after the step check passes."""
        result = _evaluate(name, check)
        if result.status == "passed":
            self._last_verified_step = name
        return result

    def finish(self, checks: Mapping[str, Callable[[], bool]]) -> RunReport:
        """Report completion only when every required check passes."""
        if not checks:
            raise ValueError("At least one completion check is required")
        results = tuple(_evaluate(name, check) for name, check in list(checks.items()))
        budget = self._budget.snapshot() if self._budget is not None else None
        if all(result.status == "passed" for result in results):
            return RunReport("completed", "checks_passed", self._last_verified_step, results, budget)
        return RunReport("unverified", "checks_unmet", self._last_verified_step, results, budget)

    def stop(self, reason: str) -> RunReport:
        """Report an interruption using a caller-supplied reason code."""
        budget = self._budget.snapshot() if self._budget is not None else None
        return RunReport("stopped", reason, self._last_verified_step, (), budget)

# Journal

Append-only. One entry per visit, newest at the bottom. Date, worker, what
changed, and anything the next worker needs to know.

## 2026-12-10 - packaging and agent entry points

Worker: OpenCode agent

- Moved `src/` to `unstuck/`; added `pyproject.toml`, `py.typed` and type hints.
- Added `AGENTS.md`, `SKILL.md`, `CLAUDE.md`, `GEMINI.md`, `llms.txt`.
- CI green on Linux + Windows, Python 3.9 and 3.12.
- Added this room: `ROOM.md`, the board, and this journal.

Next worker: U-001 (ruff) is the cheapest win. U-010 blocks the release until a
maintainer provides PyPI credentials.

## 2026-12-10 - U-001 Ruff linting

Worker: Codex

- Configured Ruff for Python 3.9 and added it to the development dependencies.
- Added `ruff check .` to the CI matrix alongside tests and examples.
- Renamed ambiguous loop variables in the demo generator.

## 2026-12-10 - U-002 changelog

Worker: Codex

Documented the four guards under version 0.1.0 in `CHANGELOG.md` and linked the changelog from the README. The entry records the development version ahead of publication.

## 2026-12-10 - U-003 Python 3.14 CI

Worker: Codex

Added Python 3.14 on `ubuntu-latest` to the existing matrix for Ruff, pytest and both examples.

## 2026-12-10 - U-004 README badges

Worker: Codex

Linked the main-branch CI badge to the test workflow. Added Python compatibility and MIT license badges linking to `pyproject.toml` and `LICENSE`.

## 2026-12-10 - U-005 retry budget

Worker: Codex

Added an optional per-call sleep budget to `PoliteWaiter` and regression tests for cumulative waits, exact limits, reuse and invalid budgets.

## 2026-12-10 - U-006

Worker: Codex

Share delay and budget decisions between sync and async calls. Verify async retries, argument forwarding, budget exhaustion, and cancellation.

## 2026-12-10 - U-007

Worker: Codex

Document the four guards and their errors. Run the API examples with doctest in the CI matrix.

## 2026-12-10 - U-008

Worker: Codex

Demonstrate local rate limiting with a monotonic token bucket and PoliteWaiter. Execute the example on each CI platform.

## 2026-12-10 - U-009

Worker: Codex

Implement a standard-library MCP stdio adapter with session-scoped guard state. Exercise all four tools over subprocess pipes and with the official Python client SDK in CI.

## 2026-12-11 - U-013

Worker: Codex

Added opt-in progress-aware loop decisions and deterministic traces for stalled work, productive repetition, and ambiguous writes. Existing guard calls keep their current behavior.

## 2026-12-11 - U-014

Worker: Codex

Added shared run budgets, explainable retry decisions, and an opt-in pause for operations that require reconciliation before replay. Covered sync and async admission, concurrent calls, and HTTP retry hints with offline tests.

## 2026-12-11 - U-015

Worker: Codex

Added caller-defined completion checks and local JSON run reports. Tests cover failed checks, interruption, the last verified step, and budget snapshots.

## 2026-12-11 - U-016

Worker: Codex

Added keyed pins for goals, constraints, and verified facts. Required context is preserved during history compaction, and overflow reports estimated usage without changing the previous pins or system prompt.

## 2026-12-11 - U-017

Worker: Codex

Added checked previews and rollback for local checkpoints. Covered intervening edits, process restart for durable snapshots, and cleanup after interrupted replacement.

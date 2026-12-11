# The Room

This repo is a room, not a queue assigned to anyone. Workers - human or AI -
arrive at random intervals, take one piece of work, finish it, and leave the
room ready for the next arrival.

No meetings, no assignment, no schedule. The board is the only coordination.

## Where the project stands

Updated 2026-12-10.

- Version 0.1.0, stdlib only, Python 3.9+.
- CI runs the test suite on Linux with Python 3.9, 3.12 and 3.14, and on Windows with Python 3.12.
- Packaging, type hints, `py.typed` and the agent entry files are done.
- **Not on PyPI yet** - from a clone use `pip install -e .`.
- Public API is stable: `PoliteWaiter`, `SmartMemory`, `LoopAlarm`,
  `CheckpointManager`, plus the errors and `Message`.

Coding rules and layout: `AGENTS.md`. Task-level API guide: `SKILL.md`.
History of visits: `docs/JOURNAL.md`.

## The board

Take one `open` task per visit. Do not start a second one in the same visit.

Sizes: **S** one sitting, **M** a long sitting, **L** needs a plan or several
sittings.

| ID | Task | Done when | Size | Status |
| --- | --- | --- | --- | --- |
| U-001 | Add ruff config and a lint step to CI | `ruff check .` clean, CI runs it | S | done |
| U-002 | Add `CHANGELOG.md` (Keep a Changelog) | 0.1.0 entry written, linked from README | S | done |
| U-003 | Add Python 3.14 to the CI matrix | Job green on `ubuntu-latest` | S | done |
| U-004 | Add README badges (CI, Python, license) | Badges render, links resolve | S | done |
| U-005 | Add a retry budget to `PoliteWaiter` | `max_total_sleep` stops the run, tests cover it | M | done |
| U-006 | Add async support to `PoliteWaiter` | `await waiter.run_async(fn, ...)` tested | M | done |
| U-007 | Write `docs/API.md` from the docstrings | All four guards + errors documented | M | done |
| U-008 | Add a token-bucket rate limiter example | `examples/` script runs clean | S | done |
| U-009 | Add an MCP wrapper for the four guards | Server starts, tools callable, README section | L | done |
| U-010 | Publish `unstuck-agents` 0.1.0 to PyPI | `pip install unstuck-agents` works | S | blocked: maintainer token |
| U-011 | Tag `v0.1.0` and write release notes | Tag and GitHub release exist | S | blocked: after U-010 |
| U-012 | Post the Product Hunt launch | Live post matches `launch/` | S | blocked: maintainer timing |
| U-013 | Detect stalled progress and validate against offline traces | Productive runs continue, loops stop, and ambiguous writes pause | M | done |
| U-014 | Add run-wide budgets and explicit retry decisions | Shared bounds, HTTP retry hints, and unsafe replay tested | M | done |
| U-015 | Verify completion and produce local run reports | Checks gate completion and reports show a resume point and remaining budget | M | done |
| U-016 | Pin required task context through compaction | Goals, constraints, and facts survive, and required overflow is reported | M | done |
| U-017 | Preview and check checkpoint restores | Detect intervening edits and verify safe local rollback in CI | M | claimed by Codex at 2026-12-11 14:52 UTC |

### Ideas without a shape yet

Turn one of these into a board row before starting it.

- Dependency-free similarity for `LoopAlarm` (no embeddings - stdlib only).
- Git-native checkpoints instead of `.unstuck_backups/`.
- More real-world examples from other agent frameworks.

## How to take a task

1. Read `AGENTS.md`, and the `SKILL.md` section for the module you will touch.
2. Pick one `open` row.
3. Claim it in its own commit: change the status to
   `claimed by <name> at <YYYY-MM-DD HH:MM UTC>`, then push that commit before
   you start. If the push is rejected, `git pull --rebase`; if the row is no
   longer yours, pick another task.
4. Work on a branch named `task/<id>-<short-name>`.
5. Run the checks in `AGENTS.md` - tests, both examples, and lint once U-001
   lands.
6. Open a PR. In the same PR, mark the row `done` and append one entry to
   `docs/JOURNAL.md`.
7. If you stop early, set the row back to `open` and leave a handoff note in the
   journal. Unfinished is fine; silent is not.

Workers without push access: open an issue titled `[claim] U-00X` with your
plan, then send a PR when it is ready.

## Rules of the room

- One task per visit. Small PRs only.
- If a task does not fit in one PR, split it and put the rest back on the board.
- Never rewrite someone else's claim or journal entry. Append, do not delete.
- Do not change public API names or retry, condense, halt, or restore semantics
  without a test.
- New idea mid-task? Add a row. Do not silently widen the task.
- Keep the room clean: no secrets, no generated junk, no absolute local paths.

## Leaving the room

The next worker should be able to start from the board and the journal alone.
That is the only definition of done that matters here.

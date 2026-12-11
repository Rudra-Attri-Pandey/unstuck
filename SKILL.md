---
name: unstuck
description: "Keep AI coding agents alive mid-run. Four stdlib-only Python modules: PoliteWaiter (429/5xx retry that respects Retry-After), SmartMemory (summarizes old turns instead of blowing the context window), LoopAlarm (halts exact, similar, or zero-progress repeats), and CheckpointManager (snapshots files before edits and restores them). Use when building or debugging an agent loop that needs retries, context budgeting, loop detection, or file undo."
license: MIT
metadata:
  author: Rudra Attri Pandey
  version: "0.1.0"
---

# Unstuck

Zero-dependency Python library (MIT) that prevents the four common ways an AI
coding agent dies mid-run. No API keys, no network, no infrastructure.

## When to use this skill

- An agent crashes or stops on HTTP 429 / 5xx / transient errors.
- Conversation memory grows without bound or the context window overflows.
- The agent repeats the same tool call or makes no file changes for several steps.
- An edit corrupts a file and there is no way to roll back.

## Install

```bash
pip install unstuck-agents        # when published
pip install -e .                  # from a clone
```

Or copy the `unstuck/` folder into the agent's project - stdlib only, so no
dependency resolution is needed.

## API quick reference

```python
from unstuck import (
    PoliteWaiter,
    RateLimitedError,
    SmartMemory,
    LoopAlarm,
    CheckpointManager,
)
```

### PoliteWaiter

```python
waiter = PoliteWaiter(max_retries=4, base_delay=1.0, max_delay=30.0)
result = waiter.run(api_call, arg1, arg2)
```

Retries `RetryableError` and unknown errors (once). Honors
`RateLimitedError.retry_after`, otherwise exponential backoff with jitter.
Never retries `ValueError`, `TypeError`, `KeyError`, `AttributeError`.
Pass `max_total_sleep` in seconds to cap the sum of requested sleeps for each
`run` call. The default `None` leaves sleep time unlimited. A wait that fits
exactly is allowed. If the next wait exceeds the remaining budget, the waiter
raises the last error before sleeping or retrying. `waiter.sleeps` records the
waits across calls.

For an async callable use `await waiter.run_async(fetch, arg)`. It shares the sync retry policy and per-call budget. Cancellation propagates to the caller.

Share one `RunBudget` across waiters for elapsed-time and call limits. Set
`replay_safe=False` for a write of uncertain replay safety and reconcile
the external state if the waiter raises `RetryPaused`. See the
[API reference](docs/API.md#runbudget-and-retrydecision) for examples.

### SmartMemory

```python
mem = SmartMemory(max_tokens=8000, keep_last=5, output_reserve=500)
mem.set_system("You are a coding helper.")
mem.add("user", "Fix the typo in hello().")
prompt = mem.window()   # list[{"role", "content"}], system first
```

Condenses old turns into a summary when over budget. `mem.summaries_made`
counts folds. The system prompt is never dropped.

Use `mem.pin("constraint", "format", "Answer in JSON.")` to preserve
required context across compaction. A `RequiredContextOverflow` means
the system prompt and pins alone exceed the estimated budget.

### LoopAlarm

```python
alarm = LoopAlarm(max_exact_repeats=3, similarity_threshold=0.9, max_zero_progress=3)
decision = alarm.record_action("bash", {"cmd": "cat file"}, text="")
decision = alarm.record_progress(changed=True)
```

Returns `"ok"`, `"halt_exact: ..."`, `"halt_similar: ..."`, or
`"halt_noprogress: ..."`. On any `halt`, stop and ask a human. Call
`alarm.reset()` after human intervention.

### CheckpointManager

```python
undo = CheckpointManager()                 # backups in <file dir>/.unstuck_backups/
undo.checkpoint("app/main.py")             # call BEFORE editing
undo.restore("app/main.py")                # True if restored
undo.file_hash("app/main.py")              # 16-char sha256 prefix, or "missing"
```

`checkpoint()` on a nonexistent path records "absent", so `restore()` deletes a
newly created file.

For a conflict-aware rollback, retain the file hash after the agent's
own write. Use `preview_restore` and `restore_checked` with that
`expected_hash` to detect intervening edits.

### RunTracker

Use `RunTracker(budget)` to record a verified resume point via
`verify_step(name, check)`. Call `finish(checks)` with required boolean
checks before reporting success, or `stop(reason)` after an interruption.
See the [API reference](docs/API.md#verified-completion-and-run-reports).

## Recommended loop order

1. `alarm.record_action(tool, args)` before every tool call; halt on `halt_*`.
2. `undo.checkpoint(path)` before every file write.
3. Wrap the model/API call in `waiter.run(...)`.
4. `mem.add(...)` every turn; send `mem.window()` to the model.
5. `alarm.record_progress(changed)` after each step.

## Rules

- Stdlib only; do not add runtime dependencies.
- Do not retry programmer errors.
- Sleep only with backoff; never busy-loop.
- Preserve the system prompt when condensing memory.

## Contributing

The repo is a room with a pull-based board: read `ROOM.md`, claim one task, run
the checks, and leave an entry in `docs/JOURNAL.md`.

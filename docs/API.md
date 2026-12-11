# Unstuck Python API

Import the four guards and their supporting types from `unstuck`. Each instance keeps its own state.

## PoliteWaiter

`PoliteWaiter(max_retries=4, base_delay=1.0, max_delay=30.0, max_total_sleep=None)` accepts durations in seconds. Call `run(fn, *args, **kwargs)` for a synchronous callable or `await run_async(fn, *args, **kwargs)` on the waiter for an async callable. Both return the callable's result. Async waits yield to the event loop and support cancellation.

`RetryableError` marks a transient failure. Its subclass `RateLimitedError(message="rate limited", retry_after=None)` accepts a numeric delay, numeric string or HTTP-date. A valid hint takes precedence over exponential backoff with jitter. A finite, nonnegative `max_total_sleep` limits cumulative requested sleep for each call. If the next wait exceeds it, the current error propagates. `sleeps` records requested delays across calls.

`ValueError`, `TypeError`, `KeyError` and `AttributeError` propagate immediately. Other ordinary exceptions can receive one retry within the attempt limit.

```pycon
>>> from unstuck import PoliteWaiter
>>> waiter = PoliteWaiter(max_total_sleep=2)
>>> waiter.run(str.upper, "ready")
'READY'

```

## RunBudget and RetryDecision

Create one `RunBudget(max_seconds=..., max_calls=...)` per run and share it
across tools. The monotonic timer starts when the budget is created, and
each admitted attempt, including a retry, counts once. Pass the same
`budget` to each `PoliteWaiter`, or call `budget.claim_call()` before
dispatching tools directly. `RunBudgetExceeded.reason` is `"time_budget"`
or `"call_budget"`. A call must start before the deadline. Apply your own
timeout or cancellation policy to calls already in flight.

Use `PoliteWaiter(replay_safe=False)` for operations whose effects could
be duplicated. Before replaying such a failure, reconcile the resulting
state. The waiter raises `RetryPaused` with the original error as its
cause. Use `replay_safe=True` when the operation is read-only or the
provider guarantees idempotency. Omitting this option keeps the existing
retry policy. When switching between tools with different replay
properties, use separate waiter instances with a shared budget.

`retry_decision(error, attempt, total_sleep=0.0)` previews a `RetryDecision`
with an `action` of `"retry"`, `"stop"`, or `"pause"`, a `reason`, and an
optional `delay`. Attempts are zero-based and the preview reserves no
call slots. Use `run` or `run_async` to execute with this policy.

```pycon
>>> from unstuck import PoliteWaiter, RunBudget
>>> budget = RunBudget(max_calls=2)
>>> waiter = PoliteWaiter(budget=budget, replay_safe=True)
>>> waiter.run(str.upper, "ready")
'READY'
>>> budget.calls_used
1
>>> PoliteWaiter(replay_safe=False).retry_decision(TimeoutError(), 0).action
'pause'

```


## SmartMemory and Message

`SmartMemory(max_tokens=8000, keep_last=5, output_reserve=500)` estimates token use from text length. `budget()` returns the input allowance and `total_tokens()` estimates the current window size. `set_system(text)` sets the system prompt; pass `None` to clear it. `add(role, content)` appends a turn and triggers condensation when needed. `summaries_made` counts folds. Treat the allowance as an estimate, especially for a long system prompt or single message.

`window()` returns a list of `Message` dictionaries with string fields `role` and `content`, starting with the system prompt when set.

```pycon
>>> from unstuck import SmartMemory
>>> memory = SmartMemory()
>>> memory.set_system("Answer briefly.")
>>> memory.add("user", "Ready?")
>>> [message["role"] for message in memory.window()]
['system', 'user']

```


### Pinned task context

Use `pin(kind, key, content)` to keep a goal, constraint, or verified fact
intact while history is condensed. The supported kinds are `"goal"`,
`"constraint"`, and `"fact"`. Reusing a kind and key replaces that pin.
`unpin(kind, key)` returns whether an entry was removed.

The system prompt and pins consume the estimated input budget before
ordinary history. Pins appear as labeled user messages after the system
prompt. When a pin is active, older history may be dropped and a single
oversized turn may be shortened or omitted to fit. If required context
alone exceeds the budget, `RequiredContextOverflow` exposes
`required_tokens` and `budget`. Failed pin or system updates preserve the
previous context. The estimates still use the library's character-based
heuristic, so allow for your model's actual message overhead.

```pycon
>>> from unstuck import SmartMemory
>>> memory = SmartMemory(max_tokens=60, output_reserve=0)
>>> memory.pin("constraint", "format", "Answer in JSON.")
>>> memory.add("assistant", "Draft notes. " * 1000)
>>> memory.window()[0]["content"]
'Pinned constraint (format): Answer in JSON.'
>>> memory.total_tokens() <= memory.budget()
True

```

## LoopAlarm

`LoopAlarm(max_exact_repeats=3, similarity_threshold=0.9, max_zero_progress=3)` tracks actions and progress. Call `record_action(tool, args=None, text="")` before the action and `record_progress(changed)` after measuring its effect. Each returns `"ok"` or a string starting with `halt_exact:`, `halt_similar:`, or `halt_noprogress:`. The caller decides how to stop. `reset()` clears all three histories.

```pycon
>>> from unstuck import LoopAlarm
>>> alarm = LoopAlarm(max_zero_progress=2)
>>> alarm.record_progress(False)
'ok'
>>> alarm.record_progress(False).startswith("halt_noprogress:")
True

```

### ProgressLoopAlarm

Use `ProgressLoopAlarm` for one run when your tool adapter can report outcomes.
Call `observe(tool, action_key, *, outcome="success", error_key=None, progressed=False)`
after each tool call and act on the returned `LoopDecision` before making another.
The decision exposes `action`, `reason`, `observations`, and `next_step`.
Use stable action keys and error codes from your adapter. Avoid passing raw
request or response text as identifiers.

- Set `progressed=True` when a domain measure improves, such as the number of
  failing tests dropping. Verified progress clears prior observations.
- Use `outcome="pending"` for normal polling. Pending observations do not count
  toward a loop. Apply your own polling deadline.
- On an error, a stable `error_key` lets the detector recognize recurrence even
  when arguments change. Two matching outcomes or a repeated two-action cycle
  produce a halt recommendation.
- If a write times out and may have succeeded, pass `outcome="unknown_write"`.
  Pause and check the resulting state before deciding whether to retry.

The detector evaluates observations. Your application owns tool execution,
recovery, and deadlines. Existing `LoopAlarm` behavior remains available.

```pycon
>>> from unstuck import ProgressLoopAlarm
>>> alarm = ProgressLoopAlarm()
>>> alarm.observe("poll", "build", outcome="pending").action
'continue'
>>> alarm.observe("apply", "patch", outcome="error", error_key="conflict").action
'continue'
>>> alarm.observe("apply", "revised_patch", outcome="error", error_key="conflict").reason
'repeated_outcome'

```

## CheckpointManager

`CheckpointManager(backup_dir=None)` defaults to a `.unstuck_backups` directory beside each target file. Call `checkpoint(path)` **before** editing. It returns the backup path for an existing file or `None` for an absent file. A new checkpoint replaces the previous snapshot for that path.

`restore(path)` returns `True` when the checkpoint is restored or `False` when none is available. Restoring an absent-file checkpoint removes a subsequently created file. Absence is tracked in memory for that manager instance. `file_hash(path)` returns the first 16 hexadecimal digits of its SHA-256 digest or `"missing"`.

```pycon
>>> from pathlib import Path
>>> from tempfile import TemporaryDirectory
>>> from unstuck import CheckpointManager
>>> with TemporaryDirectory() as directory:
...     path = Path(directory) / "draft.txt"
...     guard = CheckpointManager()
...     guard.checkpoint(path)
...     _ = path.write_text("temporary", encoding="utf-8")
...     restored = guard.restore(path)
>>> restored, path.exists()
(True, False)

```

### Checked restore

Capture the hash returned by `file_hash(path)` immediately after the
agent's own write, or use `"missing"` if its write removed the file. Pass
that same expected state to `preview_restore(path, expected_hash=...)`
and `restore_checked(path, expected_hash=...)`. Preview never writes and
returns `ready`, `conflict`, `no_checkpoint`, or `unsupported_target`.
Checked restore returns `restored` on success and the refusal status
otherwise. Results include current and checkpoint hashes when available.

Checked restore supports regular files and absent paths. For file content
it stages the bytes in the destination directory, rechecks the target and
replaces it. Coordinate writers if they can edit between that final check
and the replacement. Existing-file snapshots can be restored after a
process restart. Absent-file snapshots are scoped to the manager that
recorded them. Recording absence removes any older disk backup.

```pycon
>>> from pathlib import Path
>>> from tempfile import TemporaryDirectory
>>> from unstuck import CheckpointManager
>>> with TemporaryDirectory() as directory:
...     path = Path(directory) / "draft.txt"
...     _ = path.write_bytes(b"original")
...     guard = CheckpointManager()
...     _ = guard.checkpoint(path)
...     _ = path.write_bytes(b"agent edit")
...     expected = guard.file_hash(path)
...     _ = path.write_bytes(b"reviewer edit")
...     result = guard.restore_checked(path, expected_hash=expected)
...     current = path.read_bytes()
>>> result.status, current
('conflict', b'reviewer edit')

```

## Verified completion and run reports

Create a `RunTracker(budget=None)` per run. Use `verify_step(name, check)`
to advance the resume point only after a step passes its check. Use
`finish(checks)` with a nonempty mapping of names to synchronous
zero-argument checks. Every check runs, and the report is `completed`
only if every check returns `True`. A `False` result is `failed`. An
exception or other return value is `error`.

Call `stop(reason)` when a loop alarm, budget, or external interruption
ends the run before verification. Reports contain the reason, the last
verified step, check verdicts when available, and a snapshot of the
provided budget. Unlimited limits appear as `null` in JSON.
`RunBudget.snapshot()` can also be used directly.

Use short, non-sensitive identifiers for check names, step names, and
stop reasons. The tracker records verdicts without collecting tool
inputs, outputs, or exception details. `report.to_json()` returns text
for the caller to display or save locally. A verified step identifies
where to resume. Any state needed for recovery remains the caller's
responsibility. Run checks through the budgeted tool interface if they
should consume tool-call slots.

```pycon
>>> from unstuck import RunBudget, RunTracker
>>> tracker = RunTracker(RunBudget(max_calls=3))
>>> tracker.verify_step("draft_saved", lambda: True).status
'passed'
>>> report = tracker.finish({"tests_pass": lambda: False})
>>> report.status, report.last_verified_step, report.budget.calls_remaining
('unverified', 'draft_saved', 3)

```

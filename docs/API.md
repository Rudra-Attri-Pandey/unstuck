# Unstuck Python API

Import the four guards and their supporting types from `unstuck`. Each instance keeps its own state.

## PoliteWaiter

`PoliteWaiter(max_retries=4, base_delay=1.0, max_delay=30.0, max_total_sleep=None)` accepts durations in seconds. Call `run(fn, *args, **kwargs)` for a synchronous callable or `await run_async(fn, *args, **kwargs)` on the waiter for an async callable. Both return the callable's result. Async waits yield to the event loop and support cancellation.

`RetryableError` marks a transient failure. Its subclass `RateLimitedError(message="rate limited", retry_after=None)` accepts a numeric delay or numeric string. A valid hint takes precedence over exponential backoff with jitter. A finite, nonnegative `max_total_sleep` limits cumulative requested sleep for each call. If the next wait exceeds it, the current error propagates. `sleeps` records requested delays across calls.

`ValueError`, `TypeError`, `KeyError` and `AttributeError` propagate immediately. Other ordinary exceptions can receive one retry within the attempt limit.

```pycon
>>> from unstuck import PoliteWaiter
>>> waiter = PoliteWaiter(max_total_sleep=2)
>>> waiter.run(str.upper, "ready")
'READY'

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

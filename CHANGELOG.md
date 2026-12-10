# Changelog

## Unreleased

### Added

- Retry async callables with `await waiter.run_async(fn, ...)`.

- Set `PoliteWaiter(max_total_sleep=...)` to limit cumulative retry sleep per call.

## 0.1.0 (in development)

### Added

- `PoliteWaiter` retries transient failures with backoff and honors a rate-limit retry hint.
- `SmartMemory` condenses older turns while preserving the system prompt.
- `LoopAlarm` detects repeated actions and consecutive steps without progress.
- `CheckpointManager` snapshots files before edits and restores their previous contents. It can also undo the creation of a file that was absent at checkpoint time.
- The `unstuck` package supports Python 3.9 and later using only the standard library at runtime. Quick-start and recovery examples run offline.

# AGENTS.md

Guidance for AI coding agents working on Unstuck.

## What this is

Unstuck is a zero-dependency Python library (MIT) with four drop-in guards for
AI agent loops: PoliteWaiter, SmartMemory, LoopAlarm, CheckpointManager.

## Start here

Contributing at random? `ROOM.md` holds the live board, the claim protocol and
the current state. This file holds the rules you must follow while you work.

## Hard constraints

- Runtime is **stdlib only**. No third-party runtime dependencies.
- No network calls, no API keys, no config files.
- Keep each module small and individually readable (~100 lines).
- The public API is exported from `unstuck/__init__.py`; keep those names stable.
- Python 3.9+ (annotations use `from __future__ import annotations`).

## Layout

- `unstuck/` - the package (`waiter.py`, `memory.py`, `loop_alarm.py`, `undo.py`)
- `tests/` - pytest suite
- `examples/` - runnable demos; `make_demo.py` regenerates `assets/demo.svg`
- `launch/` - Product Hunt copy (content only, not code)
- `SKILL.md` - task-level API guide for agents; `CLAUDE.md`, `GEMINI.md` and
  `llms.txt` are thin entry points - change this file or `SKILL.md`, not them

## Commands

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -e ".[dev]"
ruff check .
python -m pytest tests/ -v
python examples/quickstart.py
python examples/after_unstuck.py
```

## Style rules

- Type hints required on public functions and methods.
- Docstrings are one line and imperative.
- One behavior per test; keep retry delays at 0.01s so the suite stays fast.
- Do not change retry, condense, halt, or restore semantics without tests.

## Before committing

- `ruff check .` passes
- `python -m pytest tests/ -v` passes
- Both examples run clean
- README import snippets still match the package API
- No secrets or keys anywhere (see `.env.example`)

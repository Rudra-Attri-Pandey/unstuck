# CLAUDE.md

Unstuck is a zero-dependency Python library (MIT) that keeps AI agent loops
alive: `PoliteWaiter` (retry 429/5xx), `SmartMemory` (context budgeting),
`LoopAlarm` (repeat detection), `CheckpointManager` (file undo). Stdlib only,
Python 3.9+, no API keys, no network. PyPI package `unstuck-agents`, import name
`unstuck`.

Repo rules, layout and commands live in `AGENTS.md` and are imported below.
Task-level usage (when to use each module, API snippets) lives in `SKILL.md`.

@AGENTS.md

@SKILL.md

## Quick check before you finish

```bash
pip install -e ".[dev]"
python -m pytest tests/ -q
python examples/quickstart.py
```

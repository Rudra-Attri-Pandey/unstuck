# GEMINI.md

Unstuck is a zero-dependency Python library (MIT) that keeps AI agent loops
alive: `PoliteWaiter` (retry 429/5xx), `SmartMemory` (context budgeting),
`LoopAlarm` (repeat detection), `CheckpointManager` (file undo). Stdlib only,
Python 3.9+, no API keys, no network. PyPI package `unstuck-agents`, import name
`unstuck`.

Project instructions, layout and commands:

@./AGENTS.md

When you need to use the library rather than change it, load the API quick
reference:

@./SKILL.md

Verify any change with `python -m pytest tests/ -q` and
`python examples/quickstart.py`.

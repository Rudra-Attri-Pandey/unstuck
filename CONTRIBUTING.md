# Contributing to Unstuck

Thanks for building with us. Unstuck is for builders, by builders.

The room is `ROOM.md`: a pull-based board. Claim one task, run the checks, leave
a journal entry. No need to ask first.

## Good first issues

- Add an example of your agent getting unstuck
- Improve the summary line in `unstuck/memory.py`
- Add a new test in `tests/`

## Rules

1. No keys in code. Only `.env.example`.
2. Stdlib first. New deps need a reason.
3. Every fix needs a test.
4. Keep it simple — if a beginner can't read it, simplify it.

## How to run

```bash
pip install -e ".[dev]"
python examples/quickstart.py
python -m pytest tests/ -v
```

## Working with an AI agent

Point the agent at `AGENTS.md` for repo rules, or `SKILL.md` for the API guide.
`CLAUDE.md`, `GEMINI.md` and `llms.txt` are thin entry points for specific tools;
update the two source files and every agent stays in sync.

# Unstuck
![tests](https://github.com/Rudra-Attri-Pandey/unstuck/actions/workflows/tests.yml/badge.svg)

Agents that don't quit on you. No sudden stops, no endless loops, no forgetting, no broken files.

Built for builders. Free and open-source.

## The 4 pains we fix

1. **Polite waiting** — blocked by rate limits? Wait smartly and retry instead of crashing.
2. **Smart memory** — summarize old work instead of piling everything up.
3. **Loop alarm** — same action 3x = stop and ask a human.
4. **Undo button** — auto-save before every edit, restore in 1 click.

## 2-min quick-start

```bash
git clone https://github.com/Rudra-Attri-Pandey/unstuck.git
cd unstuck
pip install -e .
python examples/quickstart.py
```

No keys needed. No internet needed. Stdlib only.

## Demo

![Unstuck demo: before gets stuck, after stays unstuck](assets/demo.svg)

*Animated transcript of real runs — regenerate anytime with `python examples/make_demo.py`.*

`examples/before_stuck.py` shows the classic fail: naive retry hammers the API,
memory grows forever, same command repeats, bad edit stays broken.

`examples/after_unstuck.py` runs the same task with Unstuck: waits politely,
condenses memory, halts the loop, restores the file.

## Run tests

```bash
python -m pytest tests/ -v
```

5 tests: burst, memory, undo. CI runs them on Linux, Windows and macOS.

## Use in your project

```python
from unstuck import PoliteWaiter, SmartMemory, LoopAlarm, CheckpointManager

waiter = PoliteWaiter()            # retry 429/5xx politely
memory = SmartMemory()             # condense old turns
alarm = LoopAlarm()                # halt repeated actions
undo = CheckpointManager()         # snapshot before edits
```

Copy the `unstuck/` folder into your agent, or install the package:

```bash
pip install -e .
```

That's it.

## Built for AI agents too

- `SKILL.md` — capability doc for agent skill loaders
- `AGENTS.md` — commands, layout and constraints for coding agents
- `py.typed` — inline type hints for agent codegen and type checkers
- `pyproject.toml` — standard install, no build surprises

## Roadmap

- [ ] Async waiter + token-bucket queue
- [ ] Embedding similarity for loop alarm
- [ ] Git-native checkpoints
- [ ] More examples from the community

# Unstuck

[![CI](https://github.com/Rudra-Attri-Pandey/unstuck/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/Rudra-Attri-Pandey/unstuck/actions/workflows/tests.yml)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-blue)](pyproject.toml)
[![MIT license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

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

CI runs the retry, memory, loop detection, and undo tests on Linux and Windows.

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

The repo speaks each agent's native convention, all pointing at one source of truth:

| File | Read by |
| --- | --- |
| `AGENTS.md` | Codex/ChatGPT, OpenCode, Antigravity, Cursor, Jules and other agent runners |
| `CLAUDE.md` | Claude Code (imports `AGENTS.md`) |
| `GEMINI.md` | Gemini CLI and Antigravity (imports `AGENTS.md`) |
| `SKILL.md` | Claude / Agent Skills loaders and any agent that needs the API quick reference |
| `llms.txt` | Chat assistants and browsing agents that look for an `llms.txt` index |
| `py.typed` | Type checkers and agent codegen |

Each pointer file is a few lines; edit `AGENTS.md` or `SKILL.md` and every agent sees the change.

Want to contribute? The room is `ROOM.md` - a pull-based board. Claim one row,
run the checks, leave an entry in `docs/JOURNAL.md`, open a PR. No need to ask
first.

See the [changelog](CHANGELOG.md) for version history.

## Roadmap

- [x] Async waiter and token-bucket example
- [x] [Progress-aware loop detection](docs/API.md#progressloopalarm)
- [x] [Run budgets and explicit retry decisions](docs/API.md#runbudget-and-retrydecision)
- [x] [Verified completion and local run reports](docs/API.md#verified-completion-and-run-reports)
- [x] [Pinned task context](docs/API.md#pinned-task-context)
- [x] [Conflict-aware checkpoints](docs/API.md#checked-restore)
- [ ] Git-native checkpoints
- [ ] More examples from the community

See the [Python API reference](docs/API.md) for guard settings, exceptions and examples.

Run `python examples/token_bucket.py` to see a two-token burst followed by paced jobs using `PoliteWaiter`.

## Use Unstuck with an MCP client

Install the project with `python -m pip install -e .`. Configure a local stdio server in your MCP client. Set the command to the Python executable from that installation, with arguments `["-m", "unstuck.mcp_server"]`. The server speaks MCP version `2025-06-18` and exits when the client closes stdin.

| Tool | Example arguments | Result |
| --- | --- | --- |
| `retry_delay` | `{"attempt":0,"retry_after":2}` | Seconds the client should wait before retrying, or null when retries run out. Attempts start at zero. |
| `memory_add` | `{"role":"user","content":"Draft a plan"}` | Current condensed message window. |
| `loop_action` | `{"tool":"lookup","args":{"topic":"docs"}}` | Decision for the recorded action. Stop when it starts with `halt_`. |
| `checkpoint` | `{"operation":"save","text":"first draft"}`, then `{"operation":"restore"}` | Save one text snapshot and retrieve its original content. |

Each process serves one session. The checkpoint lives in a private temporary directory and accepts text directly. Starting a new process resets the conversation, action history and checkpoint. Successful tool calls return a JSON value encoded in a text content block.

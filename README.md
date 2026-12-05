# shared-memory-agents

One memory, every coding agent. Claude Code learns a project convention or the fix for a past failure, stores it
in [Meko](https://mekodata.ai) (context layer by YugabyteDB), and a different coding agent (Aider) finds and follows
it on its next task. Every use is logged as a decision trace, so you can see which agent taught what.

Status: work in progress for the ContextCon hackathon (theme: One Memory, Every Coding Agent).

## What works today
- `sharedmem/`: small Meko MCP client over streamable HTTP (standard library only) plus a `SharedMemory`
  wrapper: `add_memory`, `search`, `promote`, `put_artifact`, `record_decision`.
- `scripts/roundtrip.py`: live round trip. Claude Code's agent id writes a convention, Aider's agent id finds it
  with a natural-language query, stores an artifact and a decision trace. Output: `results/roundtrip_<date>.json`.

## Setup
```bash
python3 -m venv venv && venv/bin/pip install -e '.[test]'
export MEKO_API_KEY=...   # from cloud.mekodata.ai, never commit it
venv/bin/python -m pytest -q          # live test runs only when MEKO_API_KEY is set
```

## Plan
See [EVAL.md](EVAL.md) and [tasks/TASKS.md](tasks/TASKS.md). No benchmark numbers yet; they will come only from
real runs.

## AI disclosure
Built with Claude Code (AI coding agent) directed by Ferbin Richard. Every result in this repo comes from a real run.

## Credits
Meko MCP server by YugabyteDB (used as a hosted service). pytest (MIT). License: MIT.

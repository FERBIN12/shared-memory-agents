# shared-memory-agents

One memory, every coding agent. Two different coding agents, **Claude Code** and **Google Antigravity CLI**, use
one shared context layer in [Meko](https://mekodata.ai) (by YugabyteDB). Team conventions and past-incident fixes
are stored once in a Meko datapack; each agent searches it through its own MCP client before editing code, and
every run is checked by hidden tests and logged with the memory ids it used.

Built for the ContextCon hackathon (theme: One Memory, Every Coding Agent).

## Results (all numbers from the files in `results/`)

The benchmark: a tiny shop backend (`fixtures/shop/`) and 10 tasks (`fixtures/tasks.json`). Each task needs one
team fact that is not in the task text (example: "money is integer cents, never float dollars"). A hidden pytest
check, never copied into the agent's workspace, decides pass or fail. Each run starts from a fresh copy of the
shop. 3 repeats per task and condition.

### Claude Code (claude-haiku-5-5)
Source: `results/20261205_092515_claude_code_meko.jsonl`, table `results/claude_code_eval_1205.md`.

| condition | pass | tokens_in | cost $ | LLM turns | Meko tool calls |
|---|---|---|---|---|---|
| WITHOUT Meko | 21/30 | 2,374,533 | 0.104 | 177 | 0 |
| WITH Meko | 29/30 | 2,880,324 | 0.146 | 219 | 30 |

7 of the 10 facts can be inferred from the code, and those pass both ways. The 3 facts that live only in team
memory (tasks 03, 05, 10) went from 0/9 without Meko to 8/9 with it. In all 30 WITH runs the agent's own
memory_search returned the task's fact.

### Google Antigravity CLI (gemini-4-hydrogen-low, free tier)
Source: `results/20261205_123403_antigravity_meko.jsonl`, table `results/antigravity_eval_1205.md`.
Antigravity reads the facts that were written under Claude Code's agent id, through its own MCP client.

| condition (tasks 01-08) | pass | tokens_in | LLM calls |
|---|---|---|---|
| WITHOUT Meko | 17/24 | 1,655,544 | 144 |
| WITH Meko | 24/24 | 1,561,454 | 114 |

The free tier hit its quota during task 09. 8 runs that ended in the provider's quota error before the agent
could work are excluded and listed in the table file. Tasks 09-10 are pending a rerun after the quota resets; no
claim covers them for this agent yet.

### Baseline: paste the whole notes document instead (DOC)
Is a shared memory better than just pasting every fact into the prompt? Same Claude Code setup, no Meko, all 10
facts (`eval.harness.team_doc()`, the same text taught to Meko, 1,424 characters) appended to the instructions.
Source: `results/20261205_152156_claude_code_doc.jsonl`, table `results/claude_code_doc_1205.md`.

| condition | pass | tokens_in | cost $ | LLM turns |
|---|---|---|---|---|
| WITHOUT | 21/30 | 2,374,533 | 0.104 | 177 |
| WITH Meko | 29/30 | 2,880,324 | 0.146 | 219 |
| DOC (all facts in prompt) | 30/30 | 2,363,376 | 0.109 | 160 |

Honest reading: **at this size DOC wins**, on both pass rate and cost. Ten short facts cost almost nothing to
paste, while Meko adds a search round trip each run. Meko's case is the part this benchmark does not measure: a
notes document grows with every fact and is paid on every run, while Meko returns only the top matches; and with
Meko both agents read and write one store instead of each keeping its own copy of a notes file. Where the
crossover is was not measured.

### Known limitation: retrieval depends on the query
In a zero-LLM smoke test (`results/harness_smoke/20261205_062827_scripted_meko.jsonl`, a scripted fake agent that
searches Meko with the raw task prompt) Meko returned the right fact for 9 of 10 tasks. It missed the integer
cents fact for task 01, "Add a `total` property to `Order`": the prompt never mentions money. Real agents wrote
their own queries and found the fact in every WITH run (30/30 Claude Code, 24/24 Antigravity), but a shared memory
is only as good as the question the agent asks it.

### What did not work
Aider with a local 3B model (qwen2.5:3b and qwen2.5-coder:3b through Ollama) was tried first as the second agent.
It failed the smoke tasks both with and without memory (edits to wrong file paths, broken whole-file edits) and its
diff mode got stuck in retry loops, so it was replaced by Antigravity. The adapter is kept in `eval/adapters.py`.

## Trace page
`docs/trace.html` is a static page (no external scripts): for each task it shows the shared fact stored in Meko and
how each agent did with and without it, built only from the result files. Live:
https://ferbin12.github.io/shared-memory-agents/trace.html . Locally: open `docs/trace.html` in a browser. Rebuild it:
```bash
venv/bin/python scripts/trace_view.py results/20261205_092515_claude_code_meko.jsonl results/20261205_123403_antigravity_meko.jsonl > docs/trace.html
```

## Setup
```bash
git clone https://github.com/FERBIN12/shared-memory-agents && cd shared-memory-agents
python3 -m venv venv && venv/bin/pip install -e '.[test]'
venv/bin/python -m pytest -q    # offline; the live Meko test runs only when MEKO_API_KEY is set
```

Reproduce the agent runs (needs a Meko key from cloud.mekodata.ai, never commit it, and a signed-in agent):
```bash
export MEKO_API_KEY=...
venv/bin/python -m eval.run --agent scripted --memory meko --teach   # once: writes the 10 facts to the datapack
scripts/run_claude_eval.sh                                           # Claude Code, without + with Meko
venv/bin/python -m eval.run --agent claude_code --conditions doc --repeats 3 --max-cost 1.0   # DOC baseline
AGY_HOME=<home with a signed-in agy profile> scripts/run_agy_eval.sh  # Antigravity, without + with Meko
venv/bin/python scripts/table.py results/<run>.jsonl                  # per-task table
```

## Architecture
```
            fixtures/tasks.json (10 tasks + hidden facts)
                         |
             teach once  v
   +----------------------------------------+
   |  Meko datapack "contextcon-demo"       |  memories, decision traces
   |  (YugabyteDB context layer, MCP/HTTP)  |
   +----------------------------------------+
        ^ memory_search (MCP)        ^ memory_search (MCP)
        |                            |
   Claude Code (claude -p)      Antigravity CLI (agy -p)
   --mcp-config per run         agy mcp add / enable per run
        |                            |
        +------ eval/harness.py -----+   fresh workspace per run, hidden check outside it
                     |
               results/*.jsonl  ->  scripts/table.py, scripts/compare3.py, scripts/trace_view.py
```
- `sharedmem/`: small Meko MCP client over streamable HTTP (Python standard library only) and a `SharedMemory`
  wrapper (`add_memory`, `search`, `promote`, `put_artifact`, `record_decision`). Used to teach facts and to
  record one decision trace per WITH run (which memory ids the agent's search returned, pass or fail).
- `eval/adapters.py`: one adapter per agent. Each agent gets the same instructions; in the WITH condition Meko is
  attached for that run only and the agent decides what to search. Usage numbers come from each agent's own
  JSON output.
- `eval/run.py`: tasks x conditions (`without`, `with`, `doc`) x repeats, one JSONL row per run, optional spend cap.
- `fixtures/hidden/`: the hidden checks; `fixtures/solutions/`: reference solutions. `python -m eval.verify_fixture`
  proves every check fails on the untouched shop and passes with its reference.

## AI disclosure
Built with Claude Code (AI coding agent) directed by Ferbin Richard. Every number in this README comes from a
real run recorded in `results/`.

## Credits
- [Meko](https://mekodata.ai) by YugabyteDB: shared context layer, used as a hosted MCP service.
- [Claude Code](https://claude.com/claude-code) by Anthropic, model claude-haiku-5-5: agent under test (and the
  tool used to build this repo).
- [Google Antigravity](https://antigravity.google) CLI, model gemini-4-hydrogen-low: second agent under test.
- [Aider](https://aider.chat), [Ollama](https://ollama.com) and Qwen2.5 / Qwen2.5-Coder 3B: tried as the second
  agent, see "What did not work".
- [pytest](https://pytest.org) (MIT): hidden checks and tests. Python standard library for everything else.

License: MIT.

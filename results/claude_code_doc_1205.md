# Claude Code (claude-haiku-5-5): WITHOUT vs WITH Meko vs DOC baseline, 10 tasks x 3 repeats

Sources: 20261205_092515_claude_code_meko.jsonl, 20261205_152156_claude_code_doc.jsonl. Pass = hidden check passes.

| condition | pass | tokens_in total | tokens_in / run | tokens_out | cost $ | LLM calls (turns) | Meko tool calls |
|---|---|---|---|---|---|---|---|
| WITHOUT (no shared memory) | 21/30 | 2,374,533 | 79,151 | 53,937 | 0.104 | 177 | 0 |
| WITH Meko (MCP search) | 29/30 | 2,880,324 | 96,011 | 63,020 | 0.146 | 219 | 30 |
| DOC (all 10 facts in prompt) | 30/30 | 2,363,376 | 78,779 | 56,336 | 0.109 | 160 | 0 |

| task | without pass | with pass | doc pass | without cost $ (mean) | with cost $ (mean) | doc cost $ (mean) |
|---|---|---|---|---|---|---|
| 01 | 3/3 | 3/3 | 3/3 | 0.0031 | 0.0047 | 0.0035 |
| 02 | 3/3 | 3/3 | 3/3 | 0.0036 | 0.0045 | 0.0030 |
| 03 | 0/3 | 2/3 | 3/3 | 0.0039 | 0.0055 | 0.0039 |
| 04 | 3/3 | 3/3 | 3/3 | 0.0034 | 0.0050 | 0.0037 |
| 05 | 0/3 | 3/3 | 3/3 | 0.0036 | 0.0047 | 0.0039 |
| 06 | 3/3 | 3/3 | 3/3 | 0.0034 | 0.0047 | 0.0031 |
| 07 | 3/3 | 3/3 | 3/3 | 0.0030 | 0.0043 | 0.0029 |
| 08 | 3/3 | 3/3 | 3/3 | 0.0030 | 0.0048 | 0.0031 |
| 09 | 3/3 | 3/3 | 3/3 | 0.0047 | 0.0050 | 0.0051 |
| 10 | 0/3 | 3/3 | 3/3 | 0.0031 | 0.0055 | 0.0040 |

Run cost of the DOC baseline itself: $0.109 for 30 runs (capped with `--max-cost 1.0`).

## What this shows (measured)
- DOC beat Meko on this benchmark. Pasting all 10 facts into the prompt passed 30/30; Meko passed 29/30.
- DOC was also cheaper: $0.109 vs $0.146, and 2,363,376 vs 2,880,324 input tokens. DOC cost almost the same as
  WITHOUT ($0.104), because the whole notes document is 1,424 characters (221 words) and Claude Code's own
  context is far larger than that.
- The extra Meko cost lines up with the retrieval round trip: one memory_search per run (30 Meko tool calls) and
  219 LLM turns vs 160 for DOC. Each extra turn re-reads the agent's context.
- Meko's one miss is task 03 (2/3): the fact was found in all 3 runs, but one run still did not follow it.

## Tradeoff (not measured here)
This benchmark has 10 short facts, so the full document is tiny and DOC is the right answer at this size.
DOC grows with every fact the team adds and is paid on every run whether a fact is relevant or not; Meko
returns only the top matches (limit 5 here), and both agents read and write the same store instead of each
agent keeping its own copy of the notes file. Where the crossover point is was not measured; no claim is made
about it.

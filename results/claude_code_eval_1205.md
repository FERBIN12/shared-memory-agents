# Claude Code (claude-haiku-5-5) on 10 tasks, WITHOUT vs WITH Meko shared memory, 3 repeats (12-05)

Source: results/20261205_092515_claude_code_meko.jsonl. Pass = hidden check passes (agent never sees it).

| task | without pass | with pass | with: fact found in a Meko search | without cost $ | with cost $ |
|---|---|---|---|---|---|
| 01 | 3/3 | 3/3 | 3/3 | 0.0092 | 0.0141 |
| 02 | 3/3 | 3/3 | 3/3 | 0.0108 | 0.0135 |
| 03 | 0/3 | 2/3 | 3/3 | 0.0117 | 0.0166 |
| 04 | 3/3 | 3/3 | 3/3 | 0.0103 | 0.0151 |
| 05 | 0/3 | 3/3 | 3/3 | 0.0108 | 0.0140 |
| 06 | 3/3 | 3/3 | 3/3 | 0.0101 | 0.0141 |
| 07 | 3/3 | 3/3 | 3/3 | 0.0091 | 0.0129 |
| 08 | 3/3 | 3/3 | 3/3 | 0.0089 | 0.0143 |
| 09 | 3/3 | 3/3 | 3/3 | 0.0141 | 0.0151 |
| 10 | 0/3 | 3/3 | 3/3 | 0.0093 | 0.0166 |

**without: pass 21/30, tokens_in 2,374,533, tokens_out 53,937, turns 177, cost $0.104, meko tool calls 0**

**with: pass 29/30, tokens_in 2,880,324, tokens_out 63,020, turns 219, cost $0.146, meko tool calls 30**

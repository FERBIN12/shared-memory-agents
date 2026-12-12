# Antigravity (gemini-4-hydrogen-low) on 10 tasks, WITHOUT vs WITH Meko shared memory, 3 repeats

Source: antigravity_merged_1212.jsonl. Pass = hidden check passes (the agent never sees it).

| task | without pass | with pass | with: fact found in a Meko search | without tokens_in (mean) | with tokens_in (mean) |
|---|---|---|---|---|---|
| 01 | 2/3 | 3/3 | 3/3 | 76,809 | 69,234 |
| 02 | 3/3 | 3/3 | 3/3 | 60,957 | 58,039 |
| 03 | 0/3 | 3/3 | 3/3 | 75,968 | 94,313 |
| 04 | 3/3 | 3/3 | 3/3 | 51,323 | 58,655 |
| 05 | 1/3 | 3/3 | 3/3 | 77,284 | 64,186 |
| 06 | 3/3 | 3/3 | 3/3 | 78,339 | 68,327 |
| 07 | 3/3 | 3/3 | 3/3 | 55,139 | 52,736 |
| 08 | 2/3 | 3/3 | 3/3 | 76,029 | 54,994 |
| 09 | 3/3 | 3/3 | 3/3 | 63,185 | 70,008 |
| 10 | 0/3 | 3/3 | 3/3 | 66,128 | 82,572 |

**without: pass 20/30, tokens_in 2,043,484, tokens_out 43,847, LLM calls 179, meko tool calls 0, wall 703 s**

**with: pass 30/30, tokens_in 2,019,195, tokens_out 57,371, LLM calls 148, meko tool calls 30, wall 618 s**


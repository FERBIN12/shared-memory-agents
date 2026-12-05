# antigravity (gemini-4-hydrogen-low) on 9 tasks, WITHOUT vs WITH Meko shared memory, 3 repeats

Source: 20261205_123403_antigravity_meko.jsonl. Pass = hidden check passes (the agent never sees it).

Excluded 8 runs that ended in a provider/infrastructure error before the agent could work: task 09 with, task 09 with, task 10 without, task 10 without, task 10 without, task 10 with, task 10 with, task 10 with.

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
| 09 | 3/3 | 1/1 | 1/1 | 64,006 | 64,025 |

**without: pass 20/27, tokens_in 1,847,561, tokens_out 41,418, LLM calls 161, meko tool calls 0, wall 650 s**

**with: pass 25/25, tokens_in 1,625,479, tokens_out 43,256, LLM calls 119, meko tool calls 25, wall 497 s**

**Complete tasks only (01-08, all 3+3 runs real): without 17/24, with 24/24; tokens_in 1,655,544 -> 1,561,454 (-5.7%); LLM calls 144 -> 114 (-21%).**

The free Antigravity tier hit its individual quota during task 09 ("Individual quota reached ... Resets in 167h"), so task 09 WITH has 1 real run and task 10 has none. They will be rerun after the quota resets; until then no claim covers tasks 09-10 for this agent.

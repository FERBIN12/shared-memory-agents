| condition | pass | tokens_in | tokens_in / run | tokens_out | cost $ | cost / run $ | turns | Meko calls | Meko calls / run | runs where fact was returned |
|---|---|---|---|---|---|---|---|---|---|---|
| doc | 30/30 | 5,478,156 | 182,605 | 67,618 | 0.253 | 0.0084 | 185 | 0 | 0.0 | n/a |
| with | 24/30 | 3,144,706 | 104,824 | 64,969 | 0.151 | 0.0050 | 226 | 30 | 1.0 | 21/30 |
| with_hint | 27/30 | 3,795,867 | 126,529 | 76,676 | 0.180 | 0.0060 | 258 | 57 | 1.9 | 27/30 |
| with_hint_neutral | 26/30 | 3,320,916 | 110,697 | 70,678 | 0.169 | 0.0056 | 229 | 55 | 1.8 | 26/30 |

Per task (pass / runs, and runs where the task's fact came back from Meko):

| task | doc pass | with pass | with fact returned | with_hint pass | with_hint fact returned | with_hint_neutral pass | with_hint_neutral fact returned |
|---|---|---|---|---|---|---|---|
| 01 | 3/3 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 02 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 03 | 3/3 | 0/3 | 0/3 | 3/3 | 3/3 | 2/3 | 2/3 |
| 04 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 05 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 06 | 3/3 | 3/3 | 1/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 07 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 08 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 09 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 | 3/3 |
| 10 | 3/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 | 0/3 |

Sources: 20261205_183112_claude_code_meko_n500.jsonl, 20261205_212137_claude_code_meko_n500.jsonl, 20261206_002315_claude_code_meko-hint_n500.jsonl, 20261206_062222_claude_code_meko-hintneutral_n500.jsonl

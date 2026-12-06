# Distractor scaling test: DOC (all notes pasted) vs Meko search, Claude Code claude-haiku-5-5

N = number of SYNTHETIC distractor team facts added to the 10 real ones (fixtures/distractors.json). DOC pastes 10+N shuffled facts into the prompt; WITH uses a separate Meko datapack (contextcon-scale-N) taught the same 10+N facts. 10 tasks x 1 repeat per cell, except N=500: 10 tasks x 3 repeats (two files pooled) (N=0 is repeat 0 of the earlier 10x3 runs). Numbers are sums over the 10 runs, from the jsonl files only.

| N | condition | pass | tokens_in | tokens_in / run | tokens_out | cost $ | turns | Meko calls | source |
|---|---|---|---|---|---|---|---|---|---|
| 0 | doc | 10/10 | 836,242 | 83,624 | 20,344 | 0.039 | 54 | 0 | 20261205_152156_claude_code_doc.jsonl |
| 0 | with | 9/10 | 977,226 | 97,723 | 19,853 | 0.048 | 73 | 10 | 20261205_092515_claude_code_meko.jsonl |
| 100 | doc | 10/10 | 995,840 | 99,584 | 21,940 | 0.049 | 58 | 0 | 20261205_182735_claude_code_meko_n100.jsonl |
| 100 | with | 9/10 | 901,885 | 90,188 | 21,764 | 0.049 | 72 | 10 | 20261205_182735_claude_code_meko_n100.jsonl |
| 500 | doc | 30/30 | 5,478,156 | 182,605 | 67,618 | 0.253 | 185 | 0 | 20261205_183112_claude_code_meko_n500.jsonl + 20261205_212137_claude_code_meko_n500.jsonl |
| 500 | with | 24/30 | 3,144,706 | 104,824 | 64,969 | 0.151 | 226 | 30 | 20261205_183112_claude_code_meko_n500.jsonl + 20261205_212137_claude_code_meko_n500.jsonl |

Failed runs (task, N, condition):
- N=0 with task 03: 1 failed in 0.02s
- N=100 with task 03: 1 failed in 0.01s
- N=500 with task 03: 1 failed in 0.01s
- N=500 with task 10: 2 failed in 0.01s
- N=500 with task 03: 1 failed in 0.02s
- N=500 with task 03: 1 failed in 0.01s
- N=500 with task 10: 2 failed in 0.02s
- N=500 with task 10: 2 failed in 0.02s

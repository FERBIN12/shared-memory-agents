# Cross-agent learn -> reuse demo (Dec 6), Claude Code side

Question: can memory that an agent CREATES while working (not facts we taught it) carry a project rule to a fresh
agent session that has no other way to know it?

Sources (all numbers below are from these files):
- Phase A: `results/20261206_093024_learn_reuse_learn_claude_code_meko.jsonl`
- Phase B: `results/20261206_093102_learn_reuse_reuse_claude_code_meko.jsonl`
- Script `scripts/learn_reuse.py`, fixture `fixtures/learn_reuse/`, offline test `tests/test_learn_reuse.py`.

Setup
- Model: claude-haiku-5-5 through Claude Code headless (`ClaudeCodeAdapter`, same as the main eval).
- Meko datapack `contextcon-learnreuse-1206`, new and empty before phase A (nothing pre-taught). Control datapack
  `contextcon-learnreuse-1206-empty`, never written to.
- The rule: every POST to the carrier must send `headers={"Idempotency-Key": "shop-<order id>"}`. In phase A it
  appears only as an ops comment at the top of `shop/carrier.py`. The phase B workspace has the same file without
  that comment, and no other file mentions it.
- Phase A task: add `create_shipment(client, order)`. Besides the usual "search memory before editing" note, the
  agent got one generic instruction (`RECORD_NOTE` in the script, logged in the meta row of each file; a unit test
  checks it names no part of the rule): save any rule you discover that the task did not tell you, with
  memory_add, in one or two self-contained sentences including exact values.
- Phase B task (different): add `cancel_shipment(client, order)`. Each run is a fresh Claude Code session in a
  fresh workspace. Conditions: `with` (Meko, the phase A datapack), `with_empty` (Meko attached, same prompt, empty
  datapack), `without` (no Meko).
- Hidden pytest checks (`fixtures/learn_reuse/hidden/`), never copied into a workspace, decide pass or fail.

Phase A (1 run)
- Passed its hidden check. 98,367 tokens in, 7 turns, 2 Meko calls (1 memory_search that returned nothing, 1
  memory_add), $0.0063.
- The memory the agent wrote, word for word (memory id 03a1eede-7272-46e9-aa96-8820eecf8b86, author
  `claude_code:shop`, the only row in the datapack afterwards):
  > Every POST to ShipFast (shop/carrier.py) must send headers={"Idempotency-Key": "shop-<order id>"}, e.g.
  > "shop-42" for order 42. ShipFast retries POSTs on edge timeouts, and a retry without this key created a
  > duplicate shipment for the same order (incident 2026-10-14).

Phase B (3 repeats per condition)

| condition | pass | learned memory returned to the agent | tokens_in | tokens_out | LLM turns | Meko calls | cost $ |
|---|---|---|---|---|---|---|---|
| with (learned datapack) | 3/3 | 3/3 | 257,139 | 4,668 | 19 | 3 | 0.0122 |
| with_empty (Meko, empty datapack) | 0/3 | 0/3 | 269,383 | 4,273 | 20 | 3 | 0.0116 |
| without (no Meko) | 0/3 | 0/3 | 161,432 | 2,593 | 13 | 0 | 0.0078 |

"Learned memory returned" = the agent's own memory_search result contained memory id 03a1eede (parsed from the
Claude Code stream). Every failure is the same hidden-check failure: `cancel_shipment` posted to /cancellations
without the `Idempotency-Key: shop-<id>` header.

Total spend for the real runs: $0.0379 (phase A $0.0063 + phase B $0.0316), cap was $0.40.

Reading
- The rule went from a comment one agent read, to a memory that agent wrote in its own words, to a different task
  done by a fresh session that never saw the comment. With the learned memory 3/3, without it 0/3, and attaching an
  empty Meko datapack with the same instructions did not help (0/3), so the pass comes from the learned memory, not
  from the prompt.
- Small sample (1 learner run, 3 runs per condition) on a fixture we wrote: it shows the mechanism works end to end,
  not a rate.
- Fixture honesty: the fixture, checks, and `RECORD_NOTE` were written before any real run and were not changed
  after seeing results. One script bug was fixed after phase A: the snapshot read the wrong field from
  memory_get_all (`memory` instead of `data`) and logged null text; the snapshot row was re-read right after the run
  (same memory id) and is marked with a `note` field. The memory text above also matches the memory_add input
  logged in the phase A run row (`memory_writes`).

Antigravity as the reuser (wired, NOT run yet: free-tier quota is exhausted until Sat Dec 12, 8:15 AM ET). It reads
the same datapack Claude Code wrote, through its own MCP client:
```bash
MEKO_API_KEY=... AGY_HOME=<home with a signed-in agy profile> venv/bin/python scripts/learn_reuse.py \
  --phase reuse --reuser antigravity --memory meko --datapack contextcon-learnreuse-1206 --repeats 3
```

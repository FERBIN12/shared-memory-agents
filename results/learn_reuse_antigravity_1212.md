# Learn -> reuse across agents: Claude Code learns, Antigravity reuses (Dec 12)

Phase A (Dec 6, `results/learn_reuse_1206.md`): Claude Code (claude-haiku-5-5) found the carrier rule
`Idempotency-Key: shop-<order id>` in an ops comment while working and wrote it to the empty datapack
`contextcon-learnreuse-1206` with memory_add (memory 03a1eede, the only row).

Phase B (this file): fresh Google Antigravity CLI sessions (gemini-4-hydrogen-low, free tier), task cancel_shipment,
the ops comment removed from the workspace, 3 repeats per condition.
Source: `results/20261212_092510_learn_reuse_reuse_antigravity_meko.jsonl`.

| phase B condition | pass | learned memory returned | tokens_in (mean) | LLM calls (mean) |
|---|---|---|---|---|
| WITH the datapack Claude Code wrote | 3/3 | 3/3 | 35,384 | 3 |
| Meko attached, empty datapack | 0/3 | 0/3 | 34,410 | 3 |
| WITHOUT Meko | 0/3 | 0/3 | 53,942 | 5 |

No run ended in a provider error. The free tier reports no dollar cost (cost 0.0 in the file). Small sample on our
own fixture: it shows a rule learned by one agent product reaching a different agent product, not a rate.

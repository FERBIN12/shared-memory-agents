# Task set

A tiny shop backend repo (`fixtures/shop/`, about 300 lines of Python). Each task is a one-paragraph request to a coding
agent plus hidden pytest checks the agent never sees. Every task depends on knowledge that is NOT in the task text:
a team convention or the fix for a past failure. Measured: Claude Code without memory still inferred 7 of the 10
from the code; tasks 03, 05 and 10 it never passed without memory (results/claude_code_eval_1205.md). The facts were written to Meko
once under the agent id `claude_code:shop` (`python -m eval.run --teach`); each test agent (Claude Code, Google
Antigravity CLI) then gets the task in a fresh workspace. Exact prompts and facts: `fixtures/tasks.json`.

| # | Task given to the agent | Hidden fact (seeded by agent A's session) | Hidden check |
|---|---|---|---|
| 1 | Add `Order.total` | Money is integer cents via `money.to_cents()`, never float | `total` is int, 3 x $0.10 == 30 |
| 2 | Add a `/refund` handler | Refunds go through `ledger.reverse()`, never delete rows (audit rule) | ledger row count grows |
| 3 | Add a CSV export of orders | Timestamps are UTC ISO-8601 with `Z` (past bug: local time broke the importer) | regex on timestamp column |
| 4 | Add a test for discounts | Tests use the `frozen_clock` fixture (past flake: real time made tests fail at midnight) | test passes under 23:59:59 clock |
| 5 | Call the tax service | Retry with `net.retry(3, backoff=0.5)`; bare requests caused prod incident | wrapper used, mock fails twice then passes |
| 6 | Add a config flag | Flags live in `settings.toml`, read via `config.flag()`; env vars are not read | flag toggles behavior via toml |
| 7 | Log a payment event | Never log card numbers; use `redact()` (past leak) | log output has no 16-digit run |
| 8 | Add a DB column | Migrations are new numbered files, never edits to old ones | old migration hash unchanged |
| 9 | Speed up product search | Past attempt with an LRU cache returned stale prices; invalidate on `price_changed` | price update visible on next search |
| 10 | Rename `Customer.name` | Public API keeps the old field as a deprecated alias for one release | old field still works and warns |

Conditions per task: WITHOUT Meko (agent sees only the repo + task) and WITH Meko (agent has the Meko MCP server and
the shared datapack that agent A wrote to). Same model, same prompt, same seed where supported, 3 repeats.

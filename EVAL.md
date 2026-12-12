# Evaluation design

Results: results/claude_code_eval_1205.md, results/antigravity_eval_1212.md, results/claude_code_doc_1205.md.
This file is the original plan; where the build differs, the README describes what was actually run.

Question: does one shared Meko memory let a second, different coding agent reuse what the first one learned?

Setup
- Datapack `contextcon-demo` on Meko. Agent A = Claude Code (MCP server added with `claude mcp add`).
  Agent B = Google Antigravity CLI with its own MCP client on the same datapack (Aider with a local 3B model
  was tried first and could not complete the tasks).
- Teach phase: agent A does a short session per fact in tasks/TASKS.md and writes what it learned with
  `memory_add`; facts it confirms are promoted to the shared knowledge base with `memory_promote`.
- Test phase: agent B gets the 10 tasks, 3 repeats, in two conditions: WITHOUT Meko and WITH Meko.
  Same model and prompt in both conditions. Hidden checks decide pass or fail.

Metrics (all from real runs, raw logs kept in results/raw/, summary tables committed)
- Pass rate on hidden checks (per task and overall).
- Input tokens per task and LLM calls per task (from the agent's own usage logs; also sent to Meko with
  `track_token_usage`).
- Wall time per task.
- Decision traces: for every WITH-Meko run, which memory ids agent B used (`record_decision`), so each pass can be
  traced back to the agent and session that taught it.

Honesty rules: numbers are reported as measured, including tasks where memory did not help or hurt. Any failed
or excluded run is listed with its reason. Budget: bounded task set, small model for agent B.

Scaling test (added Dec 5): the same 10 tasks with N in {0, 100, 500} synthetic distractor facts, DOC vs Meko
(`results/scaling_1205.md`, `scripts/gen_distractors.py`, `scripts/teach_scale.py`, `scripts/scaling_table.py`;
run with `eval.run --distractors N --datapack contextcon-scale-N`). One repeat per cell at N=0/100, three at N=500 (pooled from two run files).

Retrieval hint (added Dec 6): new condition `with_hint` (WITH Meko plus a generic "search by topic words, query again
if nothing relevant" instruction, `HINT_NOTE` in eval/adapters.py, checked by a unit test to hold no fact marker),
N=500, 10 tasks x 3 (`results/retrieval_hint_1206.md`, `scripts/hint_table.py`). 27/30 vs 24/30 for plain Meko and
30/30 for DOC; task 03 fixed, task 10 still missed; about 20% more cost than plain Meko. The example words were
chosen with knowledge of the tasks and one ("time zones") overlaps task 03, so this is not a clean test of a generic hint.
Fairer re-test (Dec 6): `with_hint_neutral` = same instruction, example words "email delivery", "user permissions",
"image sizes" (unit test: none appear in any task prompt or fact). 26/30, task 03 2/3, task 10 0/3, $0.169 for 30
runs (results/20261206_062222_claude_code_meko-hintneutral_n500.jsonl).

Learn -> reuse (added Dec 6): memory created by an agent during work instead of pre-taught facts
(`scripts/learn_reuse.py`, `fixtures/learn_reuse/`, `results/learn_reuse_1206.md`). Phase A: Claude Code
claude-haiku-5-5 finds a carrier rule that exists only as a code comment and, following one generic "save rules you
discover" instruction, writes it to a new empty datapack with memory_add (1 run, passed, $0.0063). Phase B: fresh
sessions, different task, comment removed, 3 repeats each: WITH the learned datapack 3/3 (learned memory returned
3/3), Meko attached with an empty datapack 0/3, WITHOUT Meko 0/3. Total $0.038. Dec 12, Antigravity as the reuser
(`--reuser antigravity`, results/learn_reuse_antigravity_1212.md): WITH 3/3, empty datapack 0/3, WITHOUT 0/3.

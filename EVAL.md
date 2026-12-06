# Evaluation design

Results: results/claude_code_eval_1205.md, results/antigravity_eval_1205.md, results/claude_code_doc_1205.md.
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

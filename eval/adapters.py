"""Agent adapters. Each adapter edits a workspace for one task and returns usage numbers.

Interface: run(ws: Path, task: dict, memory) -> dict with keys
  tokens_in, tokens_out, llm_calls, memory_ids_used (list), fake (bool), notes (str)
`memory` is None for the WITHOUT-Meko condition.

TODO real adapters (not wired yet, no LLM spend so far):
- ClaudeCodeAdapter: `claude -p "<task prompt>" --model claude-haiku-5-5 --output-format json
  --max-turns 15` run with cwd=ws. WITH condition adds the Meko MCP server for that run only
  (`--mcp-config meko.json`, Bearer key from MEKO_API_KEY) and a system note: "search shared memory
  before editing". Tokens and turns come from the JSON result's usage fields. Haiku is the cheapest
  Claude model that edits code reliably.
- AiderAdapter (second, non-Codex agent): `aider --yes --no-git --message "<prompt>" <files>` with a
  small cheap model (a local Ollama model such as qwen2.5-coder 7B, so zero API cost; Haiku as a
  fallback). Aider has no MCP client, so the WITH condition calls sharedmem.SharedMemory.search() on the
  task prompt and prepends the hits to the message; ids used are logged as the decision trace.
  Tokens from aider's --analytics-log / reported usage.
"""
from __future__ import annotations

from .harness import SOLUTIONS, apply_overlay


class ScriptedAgent:
    """Deterministic fake agent for testing the harness end to end with zero LLM spend.

    It "knows" how to do a task only if shared memory returns the task's hidden fact; then it applies the
    reference solution. Without memory (or with a miss) it makes a naive edit-free attempt. Its numbers are
    marked fake=True and are NOT evidence of anything about real agents.
    """

    name = "scripted-fake"

    def run(self, ws, task, memory):
        context, used = "", []
        if memory is not None:
            hits = memory.search(task["prompt"], agent_id=f"{self.name}:shop", limit=10)
            good = [h for h in hits if task["fact_marker"].lower() in h.get("memory", "").lower()]
            used = [h["id"] for h in good]
            context = "\n".join(h["memory"] for h in hits)
        if used:
            apply_overlay(ws, SOLUTIONS / f"task_{task['id']}")
        prompt = task["prompt"] + "\n" + context
        return {"tokens_in": len(prompt) // 4, "tokens_out": 0, "llm_calls": 0,
                "memory_ids_used": used, "fake": True,
                "notes": "applied reference solution via memory hit" if used else "no fact found, no edit"}


ADAPTERS = {"scripted": ScriptedAgent}

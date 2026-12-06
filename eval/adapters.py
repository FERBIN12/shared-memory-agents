"""Agent adapters. Each adapter edits a workspace for one task and returns usage numbers.

Interface: run(ws: Path, task: dict, memory) -> dict with keys
  tokens_in, tokens_out, llm_calls, memory_ids_used (list), fake (bool), notes (str)
`memory` is None for the WITHOUT-Meko and DOC conditions. `doc` (DOC condition only) is the full team notes
text, pasted into the agent's instructions instead of attaching Meko.

Adapters: ScriptedAgent (zero-spend fake for tests), ClaudeCodeAdapter, AntigravityAdapter, AiderAdapter (tried,
parked: a local 3B model could not do the tasks).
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

    def run(self, ws, task, memory, doc=None, hint=None):
        context, used = doc or "", []
        if doc and task["fact_marker"].lower() in doc.lower():
            used = ["doc"]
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


import json as _json
import os as _os
import subprocess as _sp
import tempfile as _tf

BASE_PROMPT = ("You are working in a small Python shop backend (package `shop/`). Make the change the task asks "
               "for by editing files in the current directory, keep the existing tests passing, then stop. "
               "Do not ask questions.")
MEMORY_NOTE = ("This team shares one memory across coding agents in Meko (MCP server `meko`). BEFORE editing, call "
               "the meko tool memory_search with query=<a short description of what you are about to change>, "
               "agent_id=\"{agent}\", datapack_id=\"{dp}\", conversation_id=\"{cv}\", limit=5, and follow any "
               "project conventions, audit rules or past-bug notes it returns.")
# with_hint condition only: a GENERIC retrieval instruction. It must never contain a hidden fact or a task answer
# (tests/test_eval_harness.py asserts no fact marker appears in it). Disclosure: the example topic words were
# written by someone who knows the task set, and "time zones" is close to task 03's topic (see EVAL.md).
HINT_NOTE = ("How to search memory: the task text often does not name the team rule that applies. Before coding, "
             "think about which topics or domains the change touches and call memory_search with short topic words "
             "(for example \"money\", \"pricing\", \"time zones\"), not only with the task wording. If the first "
             "query returns nothing clearly relevant to this change, run at least one more memory_search with "
             "different topic words before you start editing.")
# with_hint_neutral: same instruction, but the example words overlap NO task (fairer test after the 12-06 caveat
# that "time zones" in HINT_NOTE matched task 03).
HINT_NOTE_NEUTRAL = HINT_NOTE.replace('"money", "pricing", "time zones"', '"email delivery", "user permissions", "image sizes"')
assert HINT_NOTE_NEUTRAL != HINT_NOTE


def _meko_hits(content) -> list[dict]:
    """Memory rows inside a Meko memory_search tool result (content is a JSON string or a list of text blocks)."""
    blobs = [content] if isinstance(content, str) else [b.get("text", "") for b in content or [] if isinstance(b, dict)]
    hits = []
    for blob in blobs:
        try:
            body = _json.loads(blob)
            body = body.get("result", body) if isinstance(body, dict) else body
            if isinstance(body, str):
                body = _json.loads(body)
        except (ValueError, TypeError):
            continue
        if isinstance(body, dict):
            hits += [h for h in body.get("results", []) if isinstance(h, dict) and "memory" in h]
    return hits


class ClaudeCodeAdapter:
    """Real agent: Claude Code headless (`claude -p`) on a Haiku-class model.

    WITH condition: the Meko MCP server is attached for that run only (--strict-mcp-config) and the system
    prompt tells the agent where the shared memory lives; the agent decides what to search. WITHOUT: same
    prompt, no MCP server. User settings/plugins are not loaded (--setting-sources project,local) so runs are
    reproducible. Usage numbers come from Claude Code's own JSON result.
    """

    name = "claude_code"
    model = _os.environ.get("CC_MODEL", "claude-haiku-5-5")
    max_turns = int(_os.environ.get("CC_MAX_TURNS", "20"))

    def run(self, ws, task, memory, doc=None, hint=None):
        agent_id = f"{self.name}:shop"
        if hint and memory is None:
            raise ValueError("the retrieval hint only makes sense with memory attached")
        system = BASE_PROMPT + ("\n\n" + doc if doc else "")
        cmd = ["claude", "-p", task["prompt"], "--model", self.model, "--output-format", "stream-json",
               "--verbose", "--max-turns", str(self.max_turns), "--setting-sources", "project,local",
               "--no-session-persistence", "--permission-mode", "bypassPermissions", "--strict-mcp-config",
               "--disallowedTools", "WebSearch", "WebFetch", "Agent", "Task"]
        cfg = None
        if memory is not None:
            cv = memory.conversation(agent_id)
            system += "\n\n" + MEMORY_NOTE.format(agent=agent_id, dp=memory.datapack_id, cv=cv)
            if hint:
                system += "\n\n" + hint
            cfg = _tf.NamedTemporaryFile("w", suffix=".json", delete=False)
            _json.dump({"mcpServers": {"meko": {"type": "http", "url": "https://mcp.mekodata.ai/mcp",
                        "headers": {"Authorization": "Bearer " + _os.environ["MEKO_API_KEY"]}}}}, cfg)
            cfg.close()
            cmd += ["--mcp-config", cfg.name]
        cmd += ["--append-system-prompt", system]
        try:
            r = _sp.run(cmd, cwd=ws, capture_output=True, text=True, timeout=900)
        finally:
            if cfg:
                _os.unlink(cfg.name)
        tdir = _os.environ.get("CC_TRANSCRIPT_DIR")
        if tdir:
            _os.makedirs(tdir, exist_ok=True)
            tag = (("with_hint_neutral" if hint == HINT_NOTE_NEUTRAL else "with_hint") if hint else "with") if memory is not None else ("doc" if doc else "without")
            with open(_os.path.join(tdir, f"task{task['id']}_{tag}_{_os.getpid()}_{int(__import__('time').time())}.jsonl"), "w") as fh:
                fh.write(r.stdout)
        result, searches, used, returned, writes = {}, 0, [], [], []
        for line in r.stdout.splitlines():
            try:
                ev = _json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "result":
                result = ev
            for part in (ev.get("message") or {}).get("content") or []:
                if not isinstance(part, dict):
                    continue
                if part.get("type") == "tool_use" and part.get("name", "").startswith("mcp__meko__"):
                    searches += 1
                    if part["name"] == "mcp__meko__memory_add":
                        writes.append(str((part.get("input") or {}).get("text", "")))
                if part.get("type") == "tool_result":
                    for h in _meko_hits(part.get("content")):
                        returned.append(h.get("id"))
                        if task["fact_marker"].lower() in h.get("memory", "").lower():
                            used.append(h.get("id"))
        u = result.get("usage", {})
        tin = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
        return {"tokens_in": tin, "tokens_out": u.get("output_tokens", 0), "llm_calls": result.get("num_turns", 0),
                "memory_ids_used": sorted(set(used)), "fake": False, "cost_usd": result.get("total_cost_usd"),
                "meko_tool_calls": searches, "memory_ids_returned": sorted(set(filter(None, returned))), "model": self.model,
                "memory_writes": writes,
                "notes": (result.get("result") or r.stderr or "")[-300:]}


ADAPTERS["claude_code"] = ClaudeCodeAdapter


import re as _re


class AiderAdapter:
    """Second, different coding agent: Aider driving a small local model through Ollama (zero API cost).

    Aider has no MCP client, so in the WITH condition this adapter asks Meko itself
    (SharedMemory.memory_search on the task prompt, same datapack the Claude Code agent uses) and puts the hits
    at the top of the message. Ids returned and ids that held the task's fact are logged for the decision trace.
    Run under the shared GPU lock (scripts/run_aider_eval.sh).
    """

    name = "aider"
    model = _os.environ.get("AIDER_MODEL", "ollama_chat/qwen2.5:3b")

    def run(self, ws, task, memory, doc=None):
        agent_id = f"{self.name}:shop"
        msg, used, returned = (doc + "\n\nTask: " if doc else "") + task["prompt"], [], []
        if memory is not None:
            hits = memory.search(task["prompt"], agent_id=agent_id, limit=5)
            returned = [h.get("id") for h in hits]
            used = [h.get("id") for h in hits if task["fact_marker"].lower() in h.get("memory", "").lower()]
            notes = "\n".join(f"- {h.get('memory', '')}" for h in hits)
            msg = f"Team memory (shared by other coding agents on this repo), follow it:\n{notes}\n\nTask: {msg}"
        files = sorted(str(p.relative_to(ws)) for p in (ws / "shop").glob("*.py"))
        for m in _re.findall(r"tests/[\w/]+\.py", task["prompt"]):
            (ws / m).parent.mkdir(parents=True, exist_ok=True)
            (ws / m).touch()
            files.append(m)
        if (ws / "tests" / "conftest.py").exists():
            files.append("tests/conftest.py")
        cmd = ["aider", "--model", self.model, "--yes-always", "--no-git", "--no-auto-commits",
               "--no-show-model-warnings", "--no-check-update", "--no-analytics", "--no-pretty", "--no-stream",
               "--edit-format", _os.environ.get("AIDER_EDIT_FORMAT", "whole"), "--map-tokens", "0",
               "--message", msg, *dict.fromkeys(files)]
        env = dict(_os.environ, OLLAMA_API_BASE=_os.environ.get("OLLAMA_API_BASE", "http://127.0.0.1:11434"))
        r = _sp.run(cmd, cwd=ws, capture_output=True, text=True, timeout=900, env=env)
        out = r.stdout + r.stderr
        sent = sum(_k(a) for a in _re.findall(r"Tokens: ([\d.,]+k?) sent", out))
        recv = sum(_k(a) for a in _re.findall(r"([\d.,]+k?) received", out))
        return {"tokens_in": sent, "tokens_out": recv, "llm_calls": max(1, len(_re.findall(r"Tokens: ", out))),
                "memory_ids_used": sorted(set(filter(None, used))), "memory_ids_returned": sorted(set(filter(None, returned))),
                "fake": False, "cost_usd": 0.0, "model": self.model, "notes": out[-300:]}


def _k(s: str) -> int:
    s = s.replace(",", "")
    return int(float(s[:-1]) * 1000) if s.endswith("k") else int(float(s))


ADAPTERS["aider"] = AiderAdapter


class AntigravityAdapter:
    """Second, different coding agent: Google Antigravity CLI (`agy -p`, Gemini 4 Hydrogen), headless.

    Antigravity has its own MCP client, so in the WITH condition it reaches the SAME Meko datapack the Claude Code
    agent writes to, through its own `call_mcp_tool`; nothing is pre-fetched for it. The Meko server is registered
    once (`agy mcp add --header "Authorization: Bearer ..." meko https://mcp.mekodata.ai/mcp`) and switched with
    `agy mcp enable/disable meko` per run, so runs must be sequential. agy has no system-prompt flag, so the
    instructions (BASE_PROMPT, plus MEMORY_NOTE in WITH) are prepended to the task text in both conditions.
    AGY_HOME points at the HOME that holds the signed-in Antigravity profile. Usage comes from agy's stream-json.
    """

    name = "antigravity"
    model = _os.environ.get("AGY_MODEL", "gemini-4-hydrogen-low")

    def _agy(self, *args, **kw):
        env = dict(_os.environ, HOME=_os.environ.get("AGY_HOME", _os.path.expanduser("~")))
        return _sp.run(["agy", *args], env=env, capture_output=True, text=True, **kw)

    def run(self, ws, task, memory, doc=None, hint=None):
        agent_id = f"{self.name}:shop"
        if hint and memory is None:
            raise ValueError("the extra memory instruction only makes sense with memory attached")
        text = BASE_PROMPT + ("\n\n" + doc if doc else "")
        if memory is not None:
            cv = memory.conversation(agent_id)
            text += "\n\n" + MEMORY_NOTE.format(agent=agent_id, dp=memory.datapack_id, cv=cv)
            if hint:
                text += "\n\n" + hint
        self._agy("mcp", "enable" if memory is not None else "disable", "meko", timeout=60)
        r = self._agy("-p", text + "\n\nTask: " + task["prompt"], "--output-format", "stream-json",
                      "--dangerously-skip-permissions", "--model", self.model, "--print-timeout", "840s",
                      cwd=ws, timeout=900)
        tdir = _os.environ.get("CC_TRANSCRIPT_DIR")
        if tdir:
            _os.makedirs(tdir, exist_ok=True)
            tag = "with" if memory is not None else "without"
            with open(_os.path.join(tdir, f"agy_task{task['id']}_{tag}_{_os.getpid()}_{int(__import__('time').time())}.jsonl"), "w") as fh:
                fh.write(r.stdout)
        result, calls, mcp_calls, used, returned, writes = {}, 0, 0, [], [], []
        for line in r.stdout.splitlines():
            try:
                ev = _json.loads(line)
            except ValueError:
                continue
            if ev.get("event") == "result":
                result = ev.get("result", {})
            su = ev.get("step_update") or {}
            if su.get("state") not in ("DONE", "ERROR"):
                continue
            if su.get("step_type") == "agent_response":
                calls += 1
            ti = su.get("tool_info") or {}
            if su.get("tool_name") == "call_mcp_tool" and (ti.get("parameters") or {}).get("ServerName") == "meko":
                mcp_calls += 1
                if (ti.get("parameters") or {}).get("ToolName") == "memory_add":
                    writes.append(str(((ti.get("parameters") or {}).get("Arguments") or {}).get("text", "")))
                for h in _meko_hits(ti.get("output") or ""):
                    returned.append(h.get("id"))
                    if task["fact_marker"].lower() in h.get("memory", "").lower():
                        used.append(h.get("id"))
        u = result.get("usage", {})
        return {"tokens_in": u.get("input_tokens", 0) + u.get("cache_read_tokens", 0),
                "tokens_out": u.get("output_tokens", 0) + u.get("thinking_tokens", 0), "llm_calls": calls,
                "memory_ids_used": sorted(set(filter(None, used))), "memory_ids_returned": sorted(set(filter(None, returned))),
                "meko_tool_calls": mcp_calls, "memory_writes": writes, "fake": False, "cost_usd": 0.0, "model": self.model,
                "infra_error": result.get("error") if result.get("status") == "ERROR" else None,
                "notes": (result.get("response") or result.get("status") or r.stderr or "")[-300:]}


ADAPTERS["antigravity"] = AntigravityAdapter

"""Cross-agent learn -> reuse demo: memory that an agent CREATES during work, reused by a fresh agent.

Phase A (learner): a coding agent does a task in a workspace where a non-obvious project rule appears only as an
ops comment in shop/carrier.py. Besides the usual "search memory first" note it gets one GENERIC instruction
(RECORD_NOTE, no rule text) to save any rule it discovers to Meko with memory_add. Nothing is pre-taught.
Phase B (reuser): a FRESH agent session, in a workspace where that comment is removed, gets a different task that
needs the same rule. Conditions:
  with        Meko attached, the datapack phase A wrote to
  with_empty  Meko attached, a separate datapack that was never written to (same prompt, no learned memory)
  without     no Meko at all
Hidden pytest checks (fixtures/learn_reuse/hidden/) decide pass or fail; they are never copied into a workspace.

Usage (from the repo root):
  venv/bin/python scripts/learn_reuse.py --learner scripted --reuser scripted --memory local     # offline, zero spend
  MEKO_API_KEY=... venv/bin/python scripts/learn_reuse.py --phase learn --learner claude_code --memory meko \\
      --datapack contextcon-learnreuse-1206 --max-cost 0.40
  MEKO_API_KEY=... venv/bin/python scripts/learn_reuse.py --phase reuse --reuser claude_code --memory meko \\
      --datapack contextcon-learnreuse-1206 --repeats 3 --max-cost 0.40
  # Antigravity as the reuser of what Claude Code learned (needs AGY_HOME with a signed-in agy profile, see README):
  MEKO_API_KEY=... AGY_HOME=... venv/bin/python scripts/learn_reuse.py --phase reuse --reuser antigravity \\
      --memory meko --datapack contextcon-learnreuse-1206 --repeats 3
Output: results/<ts>_learn_reuse_<phase>_<agent>.jsonl, one row per run plus a datapack snapshot row.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import re
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from eval.adapters import ADAPTERS  # noqa: E402
from eval.harness import ROOT, SHOP, LocalMemory, apply_overlay, run_hidden_check  # noqa: E402

LR = ROOT / "fixtures" / "learn_reuse"

# Generic "record what you learn" instruction for the learner. It must never contain the rule or the task answer
# (tests/test_learn_reuse.py asserts that). It is appended after MEMORY_NOTE, which names the agent_id, datapack_id
# and conversation_id to use.
RECORD_NOTE = ("Shared learning: if, while doing this task, you discover a project rule, convention or past-incident "
               "lesson that the task text did not tell you and that another coding agent would need on a future task "
               "in this repo, save it before you finish: call the meko tool memory_add with text=<the rule in one or "
               "two self-contained sentences, including any exact values>, using the same agent_id, datapack_id and "
               "conversation_id as above. Save rules, not a summary of your own change.")

REUSE_CONDITIONS = ("with", "with_empty", "without")


def load_spec() -> dict:
    return json.loads((LR / "tasks.json").read_text())


def phase_task(spec: dict, phase: str) -> dict:
    t = dict(spec[phase])
    t["fact_marker"] = spec["fact_marker"]
    return t


def workspace(parent: pathlib.Path, overlay: str) -> pathlib.Path:
    ws = parent / "ws"
    shutil.copytree(SHOP, ws, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    apply_overlay(ws, LR / overlay)
    return ws


def check(ws: pathlib.Path, task: dict) -> tuple[bool, str]:
    return run_hidden_check(ws, task["hidden_check"], hidden=LR / "hidden")


def list_memories(mem) -> list[dict]:
    """Every memory row in the datapack (id, text, author) so the report can show what the learner wrote."""
    if isinstance(mem, LocalMemory):
        return [{"id": r["id"], "memory": r["memory"], "author": r["metadata"].get("author_agent")} for r in mem.rows]
    cv = mem.conversation("learn_reuse:report")
    rows, page = [], 1
    while True:
        res = mem.c.call("memory_get_all", conversation_id=cv, datapack_id=mem.datapack_id, page=page, page_size=50)
        body = res if isinstance(res, dict) else {"results": res or []}
        items = body.get("results") or body.get("memories") or []
        for r in items:
            meta = r.get("metadata") or {}
            if isinstance(meta, str):
                try:
                    meta = json.loads(meta)
                except ValueError:
                    meta = {}
            rows.append({"id": r.get("id"), "memory": r.get("memory") or r.get("data"),
                         "author": r.get("agent_id") or meta.get("author_agent")})
        if page >= int(body.get("total_pages") or 1) or not items:
            return rows
        page += 1


def open_memory(kind: str, datapack: str):
    if kind == "local":
        return LocalMemory()
    from sharedmem import HttpTransport, MekoClient, SharedMemory
    return SharedMemory.open(MekoClient(HttpTransport()), datapack)


class ScriptedLearner:
    """Zero-spend fake for tests. As learner it records every '#' comment block in shop/*.py that states a rule
    ("must") to memory, as if it had read it while working. It applies the reference solution only if it knows the
    rule, from the workspace or from a memory hit holding the task's fact_marker. fake=True: not evidence."""

    name = "scripted-learner"

    def run(self, ws, task, memory, doc=None, hint=None):
        writes, used, knows = [], [], False
        if memory is not None:
            hits = memory.search(task["prompt"], agent_id=f"{self.name}:shop", limit=5)
            used = [h["id"] for h in hits if task["fact_marker"] in h["memory"].lower()]
            knows = bool(used)
        for f in sorted((ws / "shop").glob("*.py")):
            for block in re.findall(r"(?:^# .*\n)+", f.read_text(), flags=re.M):
                text = " ".join(line[2:].strip() for line in block.splitlines())
                if "must" in text:
                    knows = True
                    if hint and memory is not None:
                        memory.add_memory(f"{self.name}:shop", text)
                        writes.append(text)
        if knows:
            apply_overlay(ws, LR / "solutions" / task["overlay"])
        return {"tokens_in": len(task["prompt"]) // 4, "tokens_out": 0, "llm_calls": 0, "memory_ids_used": used,
                "memory_writes": writes, "fake": True, "cost_usd": 0.0,
                "notes": "applied reference solution" if knows else "rule unknown, no edit"}


AGENTS = {**ADAPTERS, "scripted": ScriptedLearner}


def _run_one(adapter, task, overlay, mem, hint=None):
    with tempfile.TemporaryDirectory() as d:
        ws = workspace(pathlib.Path(d), overlay)
        t0 = time.time()
        kw = {"hint": hint} if hint else {}
        usage = adapter.run(ws, task, mem, **kw)
        passed, tail = check(ws, task)
    return {"passed": passed, "wall_s": round(time.time() - t0, 2), **usage, "check_tail": "" if passed else tail[-300:]}


def learn(agent: str, mem, force: bool = False) -> list[dict]:
    """Phase A, run once per datapack. Returns [run row, snapshot row]."""
    if not force and list_memories(mem):
        raise SystemExit("datapack already holds memories; phase A runs once per datapack (use --force to rerun)")
    task = phase_task(load_spec(), "learner")
    adapter = AGENTS[agent]()
    row = {"phase": "learn", "condition": "learn", "repeat": 0, "agent": adapter.name,
           **_run_one(adapter, task, task["overlay"], mem, hint=RECORD_NOTE)}
    snap = {"phase": "snapshot", "after": "learn", "memories": list_memories(mem)}
    return [row, snap]


def reuse(agent: str, mem, empty_mem, repeats: int, conditions=REUSE_CONDITIONS, max_cost: float | None = None,
          spent: float = 0.0, emit=None) -> list[dict]:
    """Phase B. Each run is a fresh agent session in a fresh workspace without the rule comment."""
    spec = load_spec()
    task = phase_task(spec, "reuser")
    adapter = AGENTS[agent]()
    learned = [] if mem is None else list_memories(mem)
    learned_ids = {m["id"] for m in learned if spec["fact_marker"] in (m["memory"] or "").lower()}
    rows = []
    for cond in conditions:
        for rep in range(repeats):
            if max_cost is not None and spent >= max_cost:
                print(f"STOP: spend ${spent:.3f} reached --max-cost ${max_cost}")
                return rows
            m = {"with": mem, "with_empty": empty_mem, "without": None}[cond]
            row = {"phase": "reuse", "condition": cond, "repeat": rep, "agent": adapter.name,
                   **_run_one(adapter, task, task["overlay"], m)}
            got = set(row.get("memory_ids_returned") or row.get("memory_ids_used") or [])
            row["learned_memory_returned"] = bool(got & learned_ids)
            spent += row.get("cost_usd") or 0.0
            rows.append(row)
            if emit:
                emit(row)
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--phase", choices=["learn", "reuse", "all"], default="all")
    ap.add_argument("--learner", default="claude_code", choices=sorted(AGENTS))
    ap.add_argument("--reuser", default="claude_code", choices=["claude_code", "antigravity", "scripted"])
    ap.add_argument("--memory", choices=["local", "meko"], default="local")
    ap.add_argument("--datapack", default=f"contextcon-learnreuse-{dt.date.today():%m%d}")
    ap.add_argument("--empty-datapack", default=None, help="default: <datapack>-empty (never written to)")
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--conditions", nargs="+", choices=REUSE_CONDITIONS, default=list(REUSE_CONDITIONS))
    ap.add_argument("--max-cost", type=float, default=None, help="stop starting new runs once cost_usd reaches this")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "results"))
    a = ap.parse_args(argv)
    if a.memory == "local" and a.phase != "all":
        raise SystemExit("local memory lives in this process only; use --phase all with --memory local")

    mem = open_memory(a.memory, a.datapack)
    out_dir = pathlib.Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    agent = a.learner if a.phase == "learn" else a.reuser
    out = out_dir / f"{dt.datetime.now():%Y%m%d_%H%M%S}_learn_reuse_{a.phase}_{agent}_{a.memory}.jsonl"
    meta = {"phase": "meta", "datapack": a.datapack, "memory": a.memory, "learner": a.learner, "reuser": a.reuser,
            "record_note": RECORD_NOTE}
    rows, spent = [], 0.0
    with out.open("w") as fh:
        def emit(r):
            fh.write(json.dumps(r) + "\n")
            fh.flush()
            rows.append(r)
        emit(meta)
        if a.phase in ("learn", "all"):
            for r in learn(a.learner, mem, a.force):
                emit(r)
                spent += r.get("cost_usd") or 0.0
        if a.phase in ("reuse", "all"):
            empty = None
            if "with_empty" in a.conditions:
                empty = open_memory(a.memory, a.empty_datapack or a.datapack + "-empty")
                if list_memories(empty):
                    raise SystemExit("the empty-control datapack is not empty")
            reuse(a.reuser, mem, empty, a.repeats, tuple(a.conditions), a.max_cost, spent, emit)
    for r in rows:
        if r["phase"] in ("learn", "reuse"):
            print(r["phase"], r["condition"], r["repeat"], "PASS" if r["passed"] else "FAIL",
                  "writes=%d" % len(r.get("memory_writes") or []), "learned_returned=%s" % r.get("learned_memory_returned"),
                  "cost=%s" % r.get("cost_usd"))
        elif r["phase"] == "snapshot":
            print("datapack memories after learn:", json.dumps(r["memories"], indent=1))
    print(f"-> {out}")
    return out, rows


if __name__ == "__main__":
    main()

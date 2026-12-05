"""Run the shared-memory eval: each task x condition (without / with shared memory) x repeats.

Usage:
  python -m eval.run --agent scripted --memory local            # offline, zero spend
  python -m eval.run --agent scripted --memory meko --teach     # real Meko search, still zero LLM spend
Output: results/<run_id>.jsonl, one row per (task, condition, repeat), plus a summary on stdout.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import tempfile
import time

from .adapters import ADAPTERS
from .harness import ROOT, LocalMemory, fresh_workspace, load_tasks, run_hidden_check

TEACHER = "claude_code:shop"


def make_memory(kind: str, teach: bool, tasks: list[dict]):
    if kind == "local":
        mem = LocalMemory()
        teach = True  # local memory starts empty every run
    else:
        from sharedmem import HttpTransport, MekoClient, SharedMemory
        mem = SharedMemory.open(MekoClient(HttpTransport()), "contextcon-demo")
    if teach:
        # Stand-in for the teach phase: the teacher agent records each fact once.
        # With Meko this writes real rows, so pass --teach only once per datapack.
        for t in tasks:
            mem.add_memory(TEACHER, t["fact"], ["task-" + t["id"]])
    return mem


def run(agent: str, memory_kind: str, teach: bool, repeats: int, only: list[str] | None, out_dir: pathlib.Path):
    tasks = [t for t in load_tasks() if not only or t["id"] in only]
    mem = make_memory(memory_kind, teach, tasks)
    adapter = ADAPTERS[agent]()
    run_id = f"{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}_{agent}_{memory_kind}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{run_id}.jsonl"
    rows = []
    with out.open("w") as fh:
        for t in tasks:
            for cond in ("without", "with"):
                for rep in range(repeats):
                    with tempfile.TemporaryDirectory() as d:
                        ws = fresh_workspace(pathlib.Path(d))
                        t0 = time.time()
                        usage = adapter.run(ws, t, mem if cond == "with" else None)
                        passed, check_out = run_hidden_check(ws, t["id"])
                    if cond == "with" and hasattr(mem, "record_decision"):
                        mem.record_decision(f"{adapter.name}:shop", usage["memory_ids_used"],
                                            "pass" if passed else "fail", task=f"task {t['id']}")
                    row = {"run_id": run_id, "task": t["id"], "condition": cond, "repeat": rep, "agent": adapter.name,
                           "memory": memory_kind if cond == "with" else None, "passed": passed,
                           "wall_s": round(time.time() - t0, 2), **usage,
                           "check_tail": "" if passed else check_out[-300:]}
                    fh.write(json.dumps(row) + "\n")
                    rows.append(row)
    return out, rows


def summarize(rows: list[dict]) -> dict:
    s = {}
    for cond in ("without", "with"):
        r = [x for x in rows if x["condition"] == cond]
        if r:
            s[cond] = {"n": len(r), "pass_rate": round(sum(x["passed"] for x in r) / len(r), 3),
                       "tokens_in": sum(x["tokens_in"] for x in r), "tokens_out": sum(x["tokens_out"] for x in r),
                       "llm_calls": sum(x["llm_calls"] for x in r), "fake": any(x["fake"] for x in r)}
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", default="scripted", choices=sorted(ADAPTERS))
    ap.add_argument("--memory", default="local", choices=["local", "meko"])
    ap.add_argument("--teach", action="store_true", help="write the task facts to memory first (meko: once only)")
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--tasks", nargs="*")
    ap.add_argument("--out", default=str(ROOT / "results"))
    a = ap.parse_args()
    path, rows = run(a.agent, a.memory, a.teach, a.repeats, a.tasks, pathlib.Path(a.out))
    print(json.dumps(summarize(rows), indent=2))
    print(f"-> {path}")

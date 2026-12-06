"""Run the shared-memory eval: each task x condition (without / with shared memory) x repeats.

Usage:
  python -m eval.run --agent scripted --memory local            # offline, zero spend
  python -m eval.run --agent scripted --memory meko --teach     # real Meko search, still zero LLM spend
  python -m eval.run --agent claude_code --conditions doc --max-cost 1.0   # DOC baseline only, spend-capped
Conditions: without (no shared memory), with (Meko attached), doc (no Meko, all team facts pasted in the prompt),
with_hint (Meko attached + one generic "search by topic words, retry if nothing relevant" instruction, HINT_NOTE),
with_hint_neutral (same, but its example topic words match no task, HINT_NOTE_NEUTRAL).
Output: results/<run_id>.jsonl, one row per (task, condition, repeat), plus a summary on stdout.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import tempfile
import time

from .adapters import ADAPTERS, HINT_NOTE, HINT_NOTE_NEUTRAL
from .harness import ROOT, LocalMemory, all_facts, fresh_workspace, load_tasks, run_hidden_check, team_doc

CONDITIONS = ("without", "with", "doc", "with_hint", "with_hint_neutral")
MEMORY_CONDITIONS = ("with", "with_hint", "with_hint_neutral")
HINTS = {"with_hint": HINT_NOTE, "with_hint_neutral": HINT_NOTE_NEUTRAL}

TEACHER = "claude_code:shop"


def make_memory(kind: str, teach: bool, tasks: list[dict], datapack: str = "contextcon-demo", n_distractors: int = 0):
    if kind == "local":
        mem = LocalMemory()
        teach = True  # local memory starts empty every run
    else:
        from sharedmem import HttpTransport, MekoClient, SharedMemory
        mem = SharedMemory.open(MekoClient(HttpTransport()), datapack)
    if teach:
        # Stand-in for the teach phase: the teacher agent records each fact once.
        # With Meko this writes real rows, so pass --teach only once per datapack.
        if n_distractors:
            # scaling test: the 10 real facts + N synthetic distractors, same shuffled order as the DOC condition
            for i, f in enumerate(all_facts(n_distractors)):
                mem.add_memory(TEACHER, f, ["scale-%d" % i])
        else:
            for t in tasks:
                mem.add_memory(TEACHER, t["fact"], ["task-" + t["id"]])
    return mem


def run(agent: str, memory_kind: str, teach: bool, repeats: int, only: list[str] | None, out_dir: pathlib.Path,
        conditions=("without", "with"), max_cost: float | None = None, n_distractors: int = 0,
        datapack: str = "contextcon-demo"):
    tasks = [t for t in load_tasks() if not only or t["id"] in only]
    uses_mem = any(c in MEMORY_CONDITIONS for c in conditions)
    mem = make_memory(memory_kind, teach, tasks, datapack, n_distractors) if uses_mem else None
    doc = team_doc(n_distractors=n_distractors)  # all 10 facts (+N distractors), whatever subset of tasks runs
    spent = 0.0
    adapter = ADAPTERS[agent]()
    run_id = f"{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}_{agent}_{(memory_kind + ('-hintneutral' if 'with_hint_neutral' in conditions else '-hint' if 'with_hint' in conditions else '')) if uses_mem else '-'.join(conditions)}{f'_n{n_distractors}' if n_distractors else ''}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{run_id}.jsonl"
    rows = []
    with out.open("w") as fh:
        for t in tasks:
            for cond in conditions:
                for rep in range(repeats):
                    if max_cost is not None and spent >= max_cost:
                        print(f"STOP: spend ${spent:.3f} reached --max-cost ${max_cost}")
                        return out, rows
                    with tempfile.TemporaryDirectory() as d:
                        ws = fresh_workspace(pathlib.Path(d))
                        t0 = time.time()
                        kw = {"hint": HINTS[cond]} if cond in HINTS else {}
                        usage = adapter.run(ws, t, mem if cond in MEMORY_CONDITIONS else None,
                                            doc=doc if cond == "doc" else None, **kw)
                        passed, check_out = run_hidden_check(ws, t["id"])
                    if cond in MEMORY_CONDITIONS and hasattr(mem, "record_decision"):
                        mem.record_decision(f"{adapter.name}:shop", usage["memory_ids_used"],
                                            "pass" if passed else "fail", task=f"task {t['id']}")
                    row = {"run_id": run_id, "task": t["id"], "condition": cond, "repeat": rep, "agent": adapter.name,
                           "memory": memory_kind if cond in MEMORY_CONDITIONS else ("doc" if cond == "doc" else None), "passed": passed, "n_distractors": n_distractors,
                           "wall_s": round(time.time() - t0, 2), **usage,
                           "check_tail": "" if passed else check_out[-300:]}
                    spent += row.get("cost_usd") or 0.0
                    fh.write(json.dumps(row) + "\n")
                    fh.flush()
                    rows.append(row)
    return out, rows


def summarize(rows: list[dict]) -> dict:
    s = {}
    for cond in CONDITIONS:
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
    ap.add_argument("--conditions", nargs="+", default=["without", "with"], choices=CONDITIONS)
    ap.add_argument("--max-cost", type=float, default=None, help="stop starting new runs once total cost_usd reaches this")
    ap.add_argument("--distractors", type=int, default=0, help="scaling test: add N synthetic distractor facts")
    ap.add_argument("--datapack", default="contextcon-demo", help="Meko datapack name (use a separate one per N)")
    ap.add_argument("--out", default=str(ROOT / "results"))
    a = ap.parse_args()
    path, rows = run(a.agent, a.memory, a.teach, a.repeats, a.tasks, pathlib.Path(a.out),
                     tuple(a.conditions), a.max_cost, a.distractors, a.datapack)
    print(json.dumps(summarize(rows), indent=2))
    print(f"-> {path}")

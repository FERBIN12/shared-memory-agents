"""Workspace setup, hidden-check runner and memory backends for the shared-memory eval."""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIX = ROOT / "fixtures"
SHOP = FIX / "shop"          # the only thing an agent ever sees
HIDDEN = FIX / "hidden"      # hidden checks, copied outside the workspace at check time
SOLUTIONS = FIX / "solutions"  # hand-written reference solutions (never copied into a workspace)


def load_tasks() -> list[dict]:
    return json.loads((FIX / "tasks.json").read_text())


DOC_HEADER = "Team conventions and incident notes (the same facts the teacher agent stored in Meko), follow them:"


def load_distractors(n: int) -> list[str]:
    """First n SYNTHETIC distractor facts from fixtures/distractors.json (see scripts/gen_distractors.py)."""
    if n <= 0:
        return []
    rows = json.loads((FIX / "distractors.json").read_text())["facts"]
    return [r["fact"] for r in rows[:n]]


def all_facts(n_distractors: int = 0, seed: int = 7) -> list[str]:
    """The 10 real facts plus the first n distractors, shuffled with a fixed seed (same order for DOC and teach)."""
    import random
    facts = [t["fact"] for t in load_tasks()] + load_distractors(n_distractors)
    if n_distractors:
        random.Random(seed).shuffle(facts)
    return facts


def team_doc(tasks: list[dict] | None = None, n_distractors: int = 0) -> str:
    """The DOC baseline: every hidden fact (+ n distractors, shuffled) pasted as one notes document."""
    if n_distractors:
        facts = all_facts(n_distractors)
    else:
        facts = [t["fact"] for t in (tasks or load_tasks())]
    return DOC_HEADER + "\n" + "\n".join(f"- {f}" for f in facts)


def fresh_workspace(parent: pathlib.Path) -> pathlib.Path:
    ws = parent / "ws"
    shutil.copytree(SHOP, ws, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    return ws


def apply_overlay(ws: pathlib.Path, overlay: pathlib.Path) -> list[str]:
    changed = []
    for f in sorted(overlay.rglob("*")):
        if f.is_file():
            dst = ws / f.relative_to(overlay)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, dst)
            changed.append(str(f.relative_to(overlay)))
    return changed


def run_hidden_check(ws: pathlib.Path, task_id: str, timeout: int = 120,
                     hidden: pathlib.Path | None = None) -> tuple[bool, str]:
    """Copy the hidden test to a dir outside the workspace and run it against the workspace code.
    With `hidden` set, task_id is a test file name inside that directory (learn -> reuse demo)."""
    with tempfile.TemporaryDirectory() as hd:
        shutil.copy2(hidden / task_id if hidden else HIDDEN / f"test_task_{task_id}.py", hd)
        env = dict(os.environ, PYTHONPATH=str(ws), WORKSPACE=str(ws), PYTHONDONTWRITEBYTECODE="1")
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                            "--rootdir", hd, hd], cwd=ws, env=env, capture_output=True, text=True, timeout=timeout)
        return r.returncode == 0, (r.stdout + r.stderr)[-1500:]


class LocalMemory:
    """Offline stand-in for Meko: keyword-overlap search. Used for harness tests only."""

    def __init__(self):
        self.rows = []

    def add_memory(self, agent_id, text, tags=None):
        self.rows.append({"id": f"local-{len(self.rows)}", "memory": text, "metadata": {"author_agent": agent_id}})

    def search(self, query, agent_id="sharedmem", limit=5):
        q = set(w.strip("`().,").lower() for w in query.split())
        scored = [(len(q & set(w.strip("`().,").lower() for w in r["memory"].split())), r) for r in self.rows]
        return [r for s, r in sorted(scored, key=lambda x: -x[0]) if s >= 1][:limit]

    def record_decision(self, agent_id, memory_ids_used, outcome, task=""):
        return {"status": "local"}

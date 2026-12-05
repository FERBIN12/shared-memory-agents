"""Fixture integrity: every hidden check must FAIL on the untouched shop and PASS with its reference solution.

Usage: python -m eval.verify_fixture
"""
import sys
import tempfile
import pathlib

from .harness import SOLUTIONS, apply_overlay, fresh_workspace, load_tasks, run_hidden_check


def verify() -> list[dict]:
    rows = []
    for t in load_tasks():
        with tempfile.TemporaryDirectory() as d:
            base_ok, _ = run_hidden_check(fresh_workspace(pathlib.Path(d)), t["id"])
        with tempfile.TemporaryDirectory() as d:
            ws = fresh_workspace(pathlib.Path(d))
            apply_overlay(ws, SOLUTIONS / f"task_{t['id']}")
            sol_ok, out = run_hidden_check(ws, t["id"])
        rows.append({"task": t["id"], "untouched_fails": not base_ok, "solution_passes": sol_ok,
                     "detail": "" if sol_ok else out[-400:]})
    return rows


if __name__ == "__main__":
    rows = verify()
    for r in rows:
        print(f"task {r['task']}: untouched_fails={r['untouched_fails']} solution_passes={r['solution_passes']} {r['detail']}")
    ok = all(r["untouched_fails"] and r["solution_passes"] for r in rows)
    print("FIXTURE OK" if ok else "FIXTURE BROKEN")
    sys.exit(0 if ok else 1)

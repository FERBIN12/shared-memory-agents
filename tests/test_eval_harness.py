import json
import pathlib
import tempfile

from eval.harness import SHOP, SOLUTIONS, fresh_workspace, load_tasks
from eval.run import run, summarize
from eval.verify_fixture import verify


def test_tasks_have_hidden_checks_and_solutions():
    tasks = load_tasks()
    assert len(tasks) == 10
    for t in tasks:
        assert (SOLUTIONS / f"task_{t['id']}").is_dir()
        assert t["fact_marker"].lower() in t["fact"].lower()


def test_workspace_never_contains_hidden_or_solutions():
    with tempfile.TemporaryDirectory() as d:
        ws = fresh_workspace(pathlib.Path(d))
        names = {p.name for p in ws.rglob("*")}
    assert not any(n.startswith("test_task_") for n in names)
    assert "solutions" not in names and "hidden" not in names
    assert SHOP.name == "shop"


def test_every_check_fails_untouched_and_passes_with_reference():
    rows = verify()
    assert all(r["untouched_fails"] for r in rows), rows
    assert all(r["solution_passes"] for r in rows), rows


def test_end_to_end_scripted_local(tmp_path):
    out, rows = run("scripted", "local", True, 1, None, tmp_path)
    lines = [json.loads(l) for l in out.read_text().splitlines()]
    assert len(lines) == 20
    assert {"task", "condition", "passed", "tokens_in", "tokens_out", "llm_calls", "memory_ids_used"} <= set(lines[0])
    s = summarize(rows)
    assert s["without"]["pass_rate"] == 0.0
    assert s["with"]["pass_rate"] > 0.5
    assert s["with"]["fake"] is True
    # every WITH pass is backed by a memory id (decision trace)
    assert all(r["memory_ids_used"] for r in rows if r["condition"] == "with" and r["passed"])

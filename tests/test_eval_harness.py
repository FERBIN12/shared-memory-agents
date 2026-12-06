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


def test_team_doc_holds_every_fact():
    from eval.harness import team_doc
    doc = team_doc()
    for t in load_tasks():
        assert t["fact"] in doc


def test_doc_condition_needs_no_memory_and_is_logged(tmp_path):
    out, rows = run("scripted", "meko", False, 1, ["01", "03"], tmp_path, conditions=("doc",))
    assert "meko" not in out.name  # no Meko client was opened for a DOC-only run
    assert [r["condition"] for r in rows] == ["doc", "doc"]
    assert all(r["memory"] == "doc" and r["passed"] for r in rows)
    assert summarize(rows)["doc"]["pass_rate"] == 1.0


def test_max_cost_stops_new_runs(tmp_path, monkeypatch):
    from eval import adapters
    orig = adapters.ScriptedAgent.run
    monkeypatch.setattr(adapters.ScriptedAgent, "run", lambda self, *a, **k: {**orig(self, *a, **k), "cost_usd": 0.6})
    out, rows = run("scripted", "local", True, 1, None, tmp_path, conditions=("doc",), max_cost=1.0)
    assert len(rows) == 2  # 0.6 + 0.6 >= 1.0, third run never starts


def test_distractors_scaling_doc_and_teach_order():
    from eval.harness import all_facts, load_distractors, team_doc
    import json as _j
    from eval.harness import FIX
    assert "SYNTHETIC" in _j.loads((FIX / "distractors.json").read_text())["_note"]
    assert len(load_distractors(500)) == 500 and len(set(load_distractors(500))) == 500
    facts = all_facts(100)
    assert len(facts) == 110 and facts == all_facts(100)  # deterministic
    doc = team_doc(n_distractors=100)
    for t in load_tasks():
        assert t["fact"] in doc
    assert team_doc() == team_doc(n_distractors=0)
    assert set(facts) >= set(load_distractors(100))


def test_retrieval_hint_is_generic_and_only_in_with_hint(tmp_path, monkeypatch):
    from eval.adapters import HINT_NOTE
    low = HINT_NOTE.lower()
    for t in load_tasks():
        assert t["fact_marker"].lower() not in low, t["id"]  # no hidden-fact marker leaks into the hint
        assert t["fact"].lower() not in low
    for word in ("cents", "ledger", "utc", "iso-8601", "frozen", "retry(", "config.flag", "redact", "append-only",
                 "price_changed", "alias", "deprecat"):
        assert word not in low, word
    # the scripted agent sees the hint kwarg only in with_hint, and with_hint opens memory like `with`
    seen = []
    from eval import adapters
    orig = adapters.ScriptedAgent.run
    monkeypatch.setattr(adapters.ScriptedAgent, "run",
                        lambda self, ws, task, memory, doc=None, hint=None: (seen.append((memory is not None, hint)),
                                                                             orig(self, ws, task, memory, doc))[1])
    out, rows = run("scripted", "local", True, 1, ["01"], tmp_path, conditions=("with", "with_hint"))
    assert "local-hint" in out.name
    assert seen == [(True, None), (True, HINT_NOTE)]
    assert [r["condition"] for r in rows] == ["with", "with_hint"]
    assert all(r["memory"] == "local" for r in rows)
    assert summarize(rows)["with_hint"]["n"] == 1


def test_neutral_hint_words_match_no_task(tmp_path):
    from eval.adapters import HINT_NOTE_NEUTRAL
    low = HINT_NOTE_NEUTRAL.lower()
    for w in ("money", "pricing", "time zone"):
        assert w not in low, w
    for t in load_tasks():
        assert t["fact_marker"].lower() not in low, t["id"]
        for w in ("email", "permission", "image"):
            assert w not in t["prompt"].lower() and w not in t["fact"].lower(), (t["id"], w)
    out, rows = run("scripted", "local", True, 1, ["01"], tmp_path, conditions=("with_hint_neutral",))
    assert "local-hintneutral" in out.name and rows[0]["memory"] == "local"

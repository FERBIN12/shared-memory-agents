"""Offline tests for the cross-agent learn -> reuse demo (scripts/learn_reuse.py). Zero LLM or Meko spend."""
import importlib.util
import json
import pathlib
import tempfile

from eval.harness import ROOT, apply_overlay

_spec = importlib.util.spec_from_file_location("learn_reuse", ROOT / "scripts" / "learn_reuse.py")
lr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lr)


def test_rule_only_in_learner_workspace_and_checks_are_sound():
    spec = lr.load_spec()
    for phase in ("learner", "reuser"):
        task = lr.phase_task(spec, phase)
        with tempfile.TemporaryDirectory() as d:
            ws = lr.workspace(pathlib.Path(d), task["overlay"])
            text = "\n".join(p.read_text() for p in ws.rglob("*") if p.is_file() and p.suffix in (".py", ".md", ".toml", ".sql"))
            assert ("idempotency" in text.lower()) == (phase == "learner"), phase  # clue removed for the reuser
            assert not any(p.name.startswith("test_learner") or p.name.startswith("test_reuser") for p in ws.rglob("*"))
            assert not lr.check(ws, task)[0], phase  # untouched workspace fails the hidden check
            apply_overlay(ws, lr.LR / "solutions" / task["overlay"])
            assert lr.check(ws, task)[0], phase  # reference solution passes
    assert "shop-" not in spec["reuser"]["prompt"] and "idempotency" not in spec["reuser"]["prompt"].lower()
    assert "idempotency" not in spec["learner"]["prompt"].lower()


def test_record_note_is_generic():
    low = lr.RECORD_NOTE.lower()
    for w in ("idempot", "shop-", "shipfast", "carrier", "header", "shipment", "cancel"):
        assert w not in low, w


def test_scripted_learn_then_reuse_local(tmp_path):
    out, rows = lr.main(["--learner", "scripted", "--reuser", "scripted", "--memory", "local", "--repeats", "2",
                         "--out", str(tmp_path)])
    lines = [json.loads(x) for x in out.read_text().splitlines()]
    assert lines[0]["phase"] == "meta" and lines[0]["record_note"] == lr.RECORD_NOTE
    learn = [r for r in rows if r["phase"] == "learn"][0]
    assert learn["passed"] and learn["memory_writes"] and learn["fake"]
    snap = [r for r in rows if r["phase"] == "snapshot"][0]
    assert any("shop-<order id>" in m["memory"] for m in snap["memories"])  # the memory came from the learner's write
    by = {}
    for r in rows:
        if r["phase"] == "reuse":
            by.setdefault(r["condition"], []).append(r)
    assert [r["passed"] for r in by["with"]] == [True, True]
    assert all(r["learned_memory_returned"] for r in by["with"])
    assert not any(r["passed"] for r in by["with_empty"] + by["without"])


def test_reuse_respects_max_cost(monkeypatch):
    orig = lr.ScriptedLearner.run
    monkeypatch.setattr(lr.ScriptedLearner, "run", lambda self, *a, **k: {**orig(self, *a, **k), "cost_usd": 0.3})
    rows = lr.reuse("scripted", None, None, 3, ("without",), max_cost=0.5)
    assert len(rows) == 2


def test_antigravity_reuser_is_wired():
    from eval.adapters import AntigravityAdapter
    assert lr.AGENTS["antigravity"] is AntigravityAdapter
    import inspect
    assert "hint" in inspect.signature(AntigravityAdapter.run).parameters

"""Live round trip: Claude Code writes a convention, Aider finds it, Aider logs a decision trace.

Usage: MEKO_API_KEY=... python scripts/roundtrip.py
Writes results/roundtrip_<date>.json (no secrets).
"""
import datetime as dt
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from sharedmem import HttpTransport, MekoClient, SharedMemory  # noqa: E402

WRITER = "claude_code:shared-memory-agents"
READER = "aider:shared-memory-agents"
FACT = ("Project convention: all money amounts are stored as integer cents (int), "
        "never float dollars; helper is money.to_cents().")
QUERY = "how should I store a price amount in this repo?"

log = {"started_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "steps": []}
sm = SharedMemory.open(MekoClient(HttpTransport()), "contextcon-demo")
log["datapack_id"] = sm.datapack_id

t = time.time()
added = sm.add_memory(WRITER, FACT, ["convention", "money"])
log["steps"].append({"agent": WRITER, "op": "memory_add", "ms": int((time.time() - t) * 1000), "response": added})

t = time.time()
hits = sm.search(QUERY, agent_id=READER)
log["steps"].append({"agent": READER, "op": "memory_search", "query": QUERY,
                     "ms": int((time.time() - t) * 1000), "response": hits})
found = [h for h in hits if "integer cents" in h.get("memory", "")]
log["reader_found_writer_fact"] = bool(found)

art = sm.put_artifact(READER, "patch_notes.txt", b"used cents convention for Order.total\n")
log["steps"].append({"agent": READER, "op": "artifact_put", "response": art})

dec = sm.record_decision(READER, [h["id"] for h in found], "stored Order.total as int cents (followed shared convention)",
                         task="add Order.total")
log["steps"].append({"agent": READER, "op": "decision_trace", "response": dec})

out = pathlib.Path(__file__).resolve().parents[1] / "results" / f"roundtrip_{dt.date.today().isoformat()}.json"
out.write_text(json.dumps(log, indent=2, default=str))
print(f"reader_found_writer_fact={log['reader_found_writer_fact']} -> {out.name}")
sys.exit(0 if found else 1)

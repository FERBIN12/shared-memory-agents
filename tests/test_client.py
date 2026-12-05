import json
import os

import pytest

from sharedmem import MekoClient, MekoError, SharedMemory
from sharedmem.client import _parse_body


class FakeTransport:
    """Records JSON-RPC messages and answers tools/call from a dict of handlers."""

    def __init__(self, handlers):
        self.handlers = handlers
        self.sent = []

    def post(self, msg):
        self.sent.append(msg)
        if msg["method"] == "initialize":
            return {"jsonrpc": "2.0", "id": msg["id"], "result": {"serverInfo": {"name": "fake"}}}
        if "id" not in msg:
            return {}
        name, args = msg["params"]["name"], msg["params"]["arguments"]
        out = self.handlers[name](args)
        return {"jsonrpc": "2.0", "id": msg["id"],
                "result": {"content": [{"type": "text", "text": json.dumps(out)}]}}


def make_store():
    mems, convs = [], []

    def conv(args):
        convs.append(args.get("agent_id"))
        return {"id": f"conv{len(convs)}"}

    def add(args):
        mems.append({"id": f"m{len(mems)}", "memory": args["text"], "metadata": json.loads(args["metadata"])})
        return {"results": [{"id": mems[-1]["id"], "event": "ADD"}]}

    def search(args):
        words = set(args["query"].lower().split())
        return {"results": [m for m in mems if words & set(m["memory"].lower().split())]}

    handlers = {
        "conversation_create": conv,
        "datapack_search": lambda a: {"datapacks": [{"datapack_name": "demo", "datapack_id": "dp1"}]},
        "memory_add": add,
        "memory_search": search,
        "memory_promote": lambda a: {"promoted": a["memory_ids"]},
        "artifact_put": lambda a: {"content_hash": "abc", "filename": a["filename"]},
        "conversation_add_message": lambda a: {"status": "accepted", "echo": json.loads(a["output"])},
    }
    return FakeTransport(handlers), mems


def test_initialize_handshake_once():
    t, _ = make_store()
    c = MekoClient(t)
    c.call("conversation_create", agent_id="a")
    c.call("conversation_create", agent_id="b")
    methods = [m["method"] for m in t.sent]
    assert methods[:2] == ["initialize", "notifications/initialized"]
    assert methods.count("initialize") == 1


def test_none_args_dropped():
    t, _ = make_store()
    MekoClient(t).call("conversation_create", agent_id="a", title=None)
    assert "title" not in t.sent[-1]["params"]["arguments"]


def test_cross_agent_share_and_decision():
    t, mems = make_store()
    sm = SharedMemory.open(MekoClient(t), "demo")
    assert sm.datapack_id == "dp1"
    sm.add_memory("claude_code:x", "store money as integer cents", ["convention"])
    hits = sm.search("money cents", agent_id="aider:x")
    assert hits and hits[0]["metadata"]["author_agent"] == "claude_code:x"
    dec = sm.record_decision("aider:x", [hits[0]["id"]], "followed", task="t1")
    assert dec["echo"]["memory_ids_used"] == ["m0"]
    assert sm.promote("claude_code:x", ["m0"])["promoted"] == ["m0"]
    assert sm.put_artifact("aider:x", "n.txt", b"hi")["content_hash"] == "abc"
    # one conversation per agent, reused
    sm.search("money", agent_id="aider:x")
    assert sm._conv.keys() == {"claude_code:x", "aider:x"}


def test_error_payload_raises():
    t = FakeTransport({"datapack_list": lambda a: {"error": "conversation_id_required", "detail": "x"}})
    with pytest.raises(MekoError):
        MekoClient(t).call("datapack_list")


def test_tool_iserror_raises():
    class T(FakeTransport):
        def post(self, msg):
            if msg.get("method") == "tools/call":
                return {"id": msg["id"], "result": {"isError": True, "content": [{"type": "text", "text": "boom"}]}}
            return super().post(msg)
    with pytest.raises(MekoError):
        MekoClient(T({})).call("memory_add", text="x")


def test_parse_sse_takes_last_data():
    body = 'event: message\ndata: {"a": 1}\n\nevent: message\ndata: {"a": 2}\n\n'
    assert _parse_body(body, "text/event-stream") == {"a": 2}


@pytest.mark.live
@pytest.mark.skipif(not os.environ.get("MEKO_API_KEY"), reason="MEKO_API_KEY not set")
def test_live_roundtrip():
    from sharedmem import HttpTransport
    sm = SharedMemory.open(MekoClient(HttpTransport()), "contextcon-demo")
    sm.add_memory("claude_code:shared-memory-agents",
                  "Project convention: test files live in tests/ and are named test_<module>.py.", ["convention"])
    hits = sm.search("where do test files go and how are they named?", agent_id="aider:shared-memory-agents")
    assert any("test_<module>.py" in h.get("memory", "") for h in hits)

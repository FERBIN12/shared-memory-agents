"""Minimal Meko MCP client over streamable HTTP (stdlib only).

The transport is pluggable so unit tests can run without the network.
"""
from __future__ import annotations

import json
import os
import urllib.request

DEFAULT_URL = "https://mcp.mekodata.ai/mcp"
PROTOCOL = "2025-06-18"


class MekoError(RuntimeError):
    pass


def _parse_body(body: str, content_type: str) -> dict:
    """Return the JSON-RPC message from a JSON or SSE response body."""
    if "text/event-stream" in content_type:
        last = None
        for line in body.splitlines():
            if line.startswith("data:"):
                data = line[5:].strip()
                if data:
                    last = json.loads(data)
        if last is None:
            raise MekoError("empty SSE response")
        return last
    return json.loads(body) if body.strip() else {}


class HttpTransport:
    """POSTs JSON-RPC messages to a streamable-HTTP MCP endpoint."""

    def __init__(self, url: str = DEFAULT_URL, api_key: str | None = None, timeout: float = 60):
        self.url = url
        self.api_key = api_key or os.environ.get("MEKO_API_KEY")
        if not self.api_key:
            raise MekoError("MEKO_API_KEY is not set")
        self.timeout = timeout
        self.session_id: str | None = None

    def post(self, message: dict) -> dict:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "Authorization": f"Bearer {self.api_key}",
            "MCP-Protocol-Version": PROTOCOL,
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        req = urllib.request.Request(self.url, data=json.dumps(message).encode(), headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                sid = resp.headers.get("Mcp-Session-Id")
                if sid:
                    self.session_id = sid
                body = resp.read().decode()
                return _parse_body(body, resp.headers.get("Content-Type", ""))
        except urllib.error.HTTPError as e:
            raise MekoError(f"HTTP {e.code}: {e.read().decode()[:300]}") from None


class MekoClient:
    """Calls Meko MCP tools and returns their decoded JSON results."""

    def __init__(self, transport):
        self.t = transport
        self._id = 0
        self._ready = False

    def _rpc(self, method: str, params: dict | None = None, notify: bool = False) -> dict:
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            self._id += 1
            msg["id"] = self._id
        out = self.t.post(msg)
        if notify:
            return {}
        if "error" in out:
            raise MekoError(f"{method}: {out['error']}")
        return out.get("result", {})

    def initialize(self) -> dict:
        res = self._rpc("initialize", {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "sharedmem", "version": "0.1.0"},
        })
        self._rpc("notifications/initialized", notify=True)
        self._ready = True
        return res

    def call(self, tool: str, **args) -> dict | list | str:
        if not self._ready:
            self.initialize()
        args = {k: v for k, v in args.items() if v is not None}
        res = self._rpc("tools/call", {"name": tool, "arguments": args})
        if res.get("isError"):
            raise MekoError(f"{tool}: {_text(res)[:300]}")
        out = res.get("structuredContent")
        if isinstance(out, dict) and set(out) == {"result"}:
            out = out["result"]
        if out is None:
            out = _text(res)
        if isinstance(out, str):
            try:
                out = json.loads(out)
            except json.JSONDecodeError:
                pass
        if isinstance(out, dict) and "error" in out and len(out) <= 3:
            raise MekoError(f"{tool}: {out}")
        return out


def _text(res: dict) -> str:
    return "".join(c.get("text", "") for c in res.get("content", []) if c.get("type") == "text")

"""High-level shared memory for several coding agents on one Meko datapack."""
from __future__ import annotations

import base64
import json

from .client import MekoClient, MekoError


def _id_of(obj) -> str | None:
    if isinstance(obj, dict):
        for k in ("datapack_id", "id", "conversation_id"):
            if isinstance(obj.get(k), str):
                return obj[k]
    return None


class SharedMemory:
    """One datapack, many agents. Each agent gets its own conversation for traces."""

    def __init__(self, client: MekoClient, datapack_id: str):
        self.c = client
        self.datapack_id = datapack_id
        self._conv: dict[str, str] = {}

    @classmethod
    def open(cls, client: MekoClient, name: str) -> "SharedMemory":
        """Reuse the datapack called `name`, or create it."""
        boot = client.call("conversation_create", agent_id="sharedmem", title="sharedmem bootstrap")
        cv = _id_of(boot)
        found = client.call("datapack_search", name=name, conversation_id=cv)
        rows = found.get("datapacks", found.get("results", [])) if isinstance(found, dict) else found
        for row in rows or []:
            if name in (row.get("name"), row.get("datapack_name")):
                return cls(client, _id_of(row))
        made = client.call("datapack_create", name=name, conversation_id=cv)
        dp = made.get("datapack", made) if isinstance(made, dict) else made
        dp_id = _id_of(dp)
        if not dp_id:
            raise MekoError(f"datapack_create returned no id: {made}")
        return cls(client, dp_id)

    def conversation(self, agent_id: str) -> str:
        if agent_id not in self._conv:
            res = self.c.call("conversation_create", agent_id=agent_id, datapack_id=self.datapack_id,
                              title=f"sharedmem session for {agent_id}")
            conv = _id_of(res.get("conversation", res) if isinstance(res, dict) else res)
            if not conv:
                raise MekoError(f"conversation_create returned no id: {res}")
            self._conv[agent_id] = conv
        return self._conv[agent_id]

    def add_memory(self, agent_id: str, text: str, tags: list[str] | None = None):
        meta = json.dumps({"tags": tags or [], "author_agent": agent_id})
        return self.c.call("memory_add", text=text, agent_id=agent_id, metadata=meta,
                           conversation_id=self.conversation(agent_id), datapack_id=self.datapack_id)

    def search(self, query: str, agent_id: str = "sharedmem", limit: int = 5) -> list[dict]:
        res = self.c.call("memory_search", query=query, agent_id=agent_id, limit=limit,
                          conversation_id=self.conversation(agent_id), datapack_id=self.datapack_id)
        return res.get("results", []) if isinstance(res, dict) else (res or [])

    def promote(self, agent_id: str, memory_ids: list[str]):
        return self.c.call("memory_promote", memory_ids=memory_ids, agent_id=agent_id,
                           conversation_id=self.conversation(agent_id), datapack_id=self.datapack_id)

    def put_artifact(self, agent_id: str, filename: str, data: bytes, content_type: str = "text/plain"):
        return self.c.call("artifact_put", filename=filename, content_type=content_type,
                           content_base64=base64.b64encode(data).decode(),
                           conversation_id=self.conversation(agent_id), datapack_id=self.datapack_id,
                           agent_id=agent_id)

    def record_decision(self, agent_id: str, memory_ids_used: list[str], outcome: str, task: str = ""):
        """Decision trace: which shared memories an agent used and what happened."""
        payload = {"task": task, "memory_ids_used": memory_ids_used, "outcome": outcome}
        return self.c.call("conversation_add_message", conversation_id=self.conversation(agent_id),
                           agent_id=agent_id, datapack_id=self.datapack_id,
                           input=f"decision trace: {task}", output=json.dumps(payload))

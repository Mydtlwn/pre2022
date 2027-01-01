# -*- coding: utf-8 -*-
"""Pluggable model backends for the room (configurable, offline by default).

Multiple models join one group chat.  Each Identity names a backend; the
adapter keeps that name explicit so the non-self-model judgement in
identities.py always knows which model produced a message.  The HTTP adapter
is a DEFINITION ONLY: it never opens a connection, never reads credentials
and never sends a request unless a caller explicitly invokes it with its own
client.  LocalPolicyAdapter is deterministic and used for tests and replays.
"""
from dataclasses import dataclass, field


@dataclass
class ModelRequest:
    observer: str
    backend: str
    visible_log: list
    own_private: dict
    roster: list
    game_state: dict = field(default_factory=dict)


@dataclass
class ModelReply:
    backend: str
    observer: str
    action: str
    body: str = ""

    def as_dict(self):
        return {"backend": self.backend, "observer": self.observer,
                "action": self.action, "body": self.body}


class ModelAdapter:
    name = "base"

    def decide(self, request):
        raise NotImplementedError


class LocalPolicyAdapter(ModelAdapter):
    """Deterministic offline policy; no external model is contacted."""

    def __init__(self, backend="local"):
        self.name = backend

    def describe(self):
        return {"backend": self.name, "enabled": False,
                "dispatcher": "external",
                "note": "offline local policy; no model contacted"}

    def decide(self, request):
        legal = request.game_state.get("legal_actions") or []
        if legal:
            return ModelReply(self.name, request.observer, str(legal[0]),
                              "chosen first legal action from public state")
        return ModelReply(self.name, request.observer, "pass",
                          "no legal action in public state")


class HttpModelAdapter(ModelAdapter):
    """Configuration holder for a real backend, disabled by default."""

    def __init__(self, backend, endpoint="", model="", enabled=False):
        if not backend:
            raise ValueError("backend is required")
        self.name = backend
        self.endpoint = endpoint
        self.model = model
        self.enabled = enabled

    def describe(self):
        return {"backend": self.name, "endpoint": self.endpoint,
                "model": self.model, "enabled": self.enabled,
                "note": "no request is issued by this tool; the caller supplies its own client"}

    def decide(self, request):
        if not self.enabled:
            return LocalPolicyAdapter(self.name).decide(request)
        raise RuntimeError(
            "network calls are intentionally not performed by this offline tool")


def adapters_from_config(doc):
    """Build one adapter per configured model backend."""
    out = {}
    for item in doc.get("models", []):
        a = HttpModelAdapter(item["backend"], item.get("endpoint", ""),
                             item.get("model", ""), item.get("enabled", False))
        out[a.name] = a
    if not out:
        out["local"] = LocalPolicyAdapter()
    return out

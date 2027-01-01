# -*- coding: utf-8 -*-
"""Identity plates and non-self model judgement for the agent chat room.

The room is a group chat with several models and several human users.  Every
message carries an identity plate such as ``[M01 Hunyuan]`` or ``[U01 Alice]``
so that any participant can tell exactly who produced it.  ``judge`` is the
explicit non-self-model judgement: from one participant's point of view it
classifies an author as self, human, or another model, and names the other
model's backend.  This is what keeps multiple model backends from being
mistaken for one another in a group conversation.
"""
import re
from dataclasses import dataclass, asdict

TAG_RE = re.compile(r"^\[([A-Z]\d{2})\s+([^\]]+)\]")
MODEL_PREFIX, USER_PREFIX = "M", "U"


@dataclass(frozen=True)
class Identity:
    pid: str                 # stable plate id, e.g. M01 / U01
    name: str                # display name, e.g. Hunyuan
    kind: str                # "model" | "human"
    backend: str = ""        # model backend, e.g. hunyuan / doubao / zhipu / local
    model_config: str = ""   # optional adapter config filename

    @property
    def tag(self):
        return f"[{self.pid} {self.name}]"

    def as_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class PeerJudgement:
    """How ``observer`` should treat ``author`` (non-self model judgement)."""
    observer: str
    author: str
    relation: str            # self | human | other_model
    observer_kind: str
    author_kind: str
    observer_backend: str
    author_backend: str
    same_model: bool         # both models AND the same backend
    author_tag: str
    summary: str

    def as_dict(self):
        return asdict(self)


class IdentityRegistry:
    """Roster of models and humans; resolves plates and judges peers."""

    def __init__(self, identities=None):
        self._by_pid = {}
        for i in identities or []:
            self.add(i if isinstance(i, Identity) else Identity(**i))

    def add(self, identity):
        if identity.kind not in ("model", "human"):
            raise ValueError("kind must be model or human: " + identity.kind)
        prefix = MODEL_PREFIX if identity.kind == "model" else USER_PREFIX
        if not identity.pid.startswith(prefix):
            raise ValueError(f"{identity.kind} plate id must start with {prefix}")
        if identity.pid in self._by_pid:
            raise ValueError("duplicate plate id: " + identity.pid)
        if identity.kind == "model" and not identity.backend:
            raise ValueError("model identity needs a backend: " + identity.pid)
        self._by_pid[identity.pid] = identity
        return self

    def __len__(self):
        return len(self._by_pid)

    def __iter__(self):
        return iter(self._by_pid.values())

    def get(self, pid):
        if pid not in self._by_pid:
            raise KeyError("unknown plate id: " + str(pid))
        return self._by_pid[pid]

    @property
    def models(self):
        return [i for i in self if i.kind == "model"]

    @property
    def humans(self):
        return [i for i in self if i.kind == "human"]

    def roster(self):
        """Explicit who-is-who list handed to every participant on join."""
        return [{"pid": i.pid, "name": i.name, "kind": i.kind,
                 "backend": i.backend, "tag": i.tag} for i in self]

    def parse_tag(self, text):
        """Return (Identity, rest) for a plate-prefixed line, else (None, text)."""
        m = TAG_RE.match(text.strip())
        if not m:
            return None, text
        pid, name = m.group(1), m.group(2).strip()
        ident = self._by_pid.get(pid)
        if ident is None or ident.name.lower() != name.lower():
            return None, text
        return ident, text.strip()[m.end():].strip()

    def judge(self, observer, author):
        """Non-self model judgement from observer's point of view."""
        o = self.get(observer if isinstance(observer, str) else observer.pid)
        a = self.get(author if isinstance(author, str) else author.pid)
        if o.pid == a.pid:
            relation = "self"
        elif a.kind == "human":
            relation = "human"
        else:
            relation = "other_model"
        same = (o.kind == "model" and a.kind == "model"
                and o.backend == a.backend and o.pid != a.pid)
        summary = {
            "self": "this is me",
            "human": f"human user {a.name}, not a model backend",
            "other_model": (f"model {a.name} on backend {a.backend}"
                            + (" (same backend as me)" if same else "")),
        }[relation]
        return PeerJudgement(
            observer=o.pid, author=a.pid, relation=relation,
            observer_kind=o.kind, author_kind=a.kind,
            observer_backend=o.backend, author_backend=a.backend,
            same_model=same, author_tag=a.tag, summary=summary)

    @classmethod
    def from_config(cls, doc):
        return cls([Identity(**x) for x in doc.get("identities", [])])

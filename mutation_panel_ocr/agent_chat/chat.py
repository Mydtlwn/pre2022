# -*- coding: utf-8 -*-
"""Append-only group chat with identity plates and per-observer judgement.

Public messages live in the common box.  A private note is stored ONLY in the
sender's own private box (and, when addressed to another participant, a copy
is written by the recipient's own store), never in the common log.  Reading
the log through a viewer-bound BoxStore attaches the non-self model judgement
of every other speaker to that viewer.
"""
import json
import os
from dataclasses import dataclass, asdict

try:
    from .identities import IdentityRegistry
    from .boxes import BoxStore, CONFIG_NAME
except ImportError:  # direct script / flat sys.path mode
    from identities import IdentityRegistry
    from boxes import BoxStore, CONFIG_NAME

PUBLIC = "public"


@dataclass
class Message:
    round_no: int
    speaker: str
    tag: str
    body: str
    audience: str = PUBLIC
    kind: str = "chat"          # chat | system | action | deal | result
    seq: int = 0

    def as_dict(self):
        return asdict(self)

    def render(self):
        """Human-readable identity-plate line, like the earlier chat files."""
        return f"{self.tag} r{self.round_no} {self.kind}: {self.body}"


class GroupChat:
    def __init__(self, room_dir, registry):
        self.room_dir = room_dir
        self.registry = registry
        self.common_dir = os.path.join(room_dir, "boxes", "common")

    def _seq(self):
        path = os.path.join(self.common_dir, "chat.jsonl")
        if not os.path.isfile(path):
            return 0
        with open(path, encoding="utf-8") as f:
            return sum(1 for line in f if line.strip())

    def say(self, store, body, round_no=0, kind="chat", audience=PUBLIC):
        """Append one public message; store must be the speaker's own handle."""
        ident = self.registry.get(store.viewer)
        msg = Message(round_no=round_no, speaker=ident.pid, tag=ident.tag,
                      body=body, audience=audience, kind=kind,
                      seq=self._seq())
        store.write_public("chat.jsonl", msg.as_dict())
        return msg

    def system(self, store, body, round_no=0, kind="system"):
        return self.say(store, body, round_no=round_no, kind=kind)

    def private_note(self, store, body, round_no=0):
        """Write to the speaker's own private box only."""
        ident = self.registry.get(store.viewer)
        msg = Message(round_no=round_no, speaker=ident.pid, tag=ident.tag,
                      body=body, audience="private:" + ident.pid,
                      kind="note", seq=self._seq())
        notes = store.read_private("notes.json", default=[]) or []
        notes.append(msg.as_dict())
        store.write_private("notes.json", notes)
        return msg

    def visible(self, store):
        """Public log filtered for this viewer, with per-message judgement."""
        out = []
        path = os.path.join(self.common_dir, "chat.jsonl")
        if not os.path.isfile(path):
            return out
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                d = json.loads(line)
                if d.get("audience", PUBLIC) not in (PUBLIC,
                                                      "private:" + store.viewer):
                    continue
                d = dict(d)
                d["judgement"] = self.registry.judge(
                    store.viewer, d["speaker"]).as_dict()
                out.append(d)
        return out

    def roster_text(self):
        lines = ["Room roster (identity plates):"]
        for r in self.registry.roster():
            lines.append(f"  {r['tag']} kind={r['kind']} backend={r['backend'] or '-'}")
        return "\n".join(lines)

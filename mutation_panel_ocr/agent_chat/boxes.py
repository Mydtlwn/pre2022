# -*- coding: utf-8 -*-
"""Common box, private boxes, per-box config files and hard access control.

Layout produced under a room directory::

    boxes/
      common/config.json        public room rules, readable by everyone
      common/chat.jsonl         append-only group chat log
      common/table.json         public game state (plays, discards, turn)
      private/<pid>/config.json own box config: holder and visibility
      private/<pid>/hand.json   hidden information (cards), never public

A participant is bound to ONE viewer at BoxStore construction time.  It can
read the common box and its own private box only.  Private boxes of other
participants raise AccessDenied; there is no method that bypasses this.
"""
import json
import os
from dataclasses import dataclass

COMMON = "common"
PRIVATE = "private"
CONFIG_NAME = "config.json"


class AccessDenied(PermissionError):
    """Raised when a viewer asks for another participant's private box."""


@dataclass(frozen=True)
class BoxConfig:
    holder: str
    scope: str                 # common | private
    readable_by: tuple         # pids allowed to read
    writable_by: tuple         # pids allowed to write
    purpose: str = ""

    def as_dict(self):
        return {"holder": self.holder, "scope": self.scope,
                "readable_by": list(self.readable_by),
                "writable_by": list(self.writable_by),
                "purpose": self.purpose}


def _dump(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


def _load(path, default=None):
    if not os.path.isfile(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class BoxRoom:
    """Creates the box tree for a room. No viewer bound here."""

    def __init__(self, room_dir, registry, game_name="doudizhu",
                 rules=None, max_rounds=200):
        self.room_dir = room_dir
        self.registry = registry
        self.game_name = game_name
        self.rules = dict(rules or {})
        self.max_rounds = max_rounds
        self.common_dir = os.path.join(room_dir, "boxes", COMMON)
        self.private_root = os.path.join(room_dir, "boxes", PRIVATE)

    def private_dir(self, pid):
        return os.path.join(self.private_root, pid)

    def create(self):
        pids = [i.pid for i in self.registry]
        os.makedirs(self.common_dir, exist_ok=True)
        _dump(os.path.join(self.common_dir, CONFIG_NAME), {
            "holder": COMMON, "scope": COMMON,
            "readable_by": pids, "writable_by": pids,
            "purpose": "public chat, public table state and room rules",
            "game": self.game_name, "max_rounds": self.max_rounds,
            "players": pids, "rules": self.rules,
            "visibility": "private boxes are readable only by their holder",
        })
        for ident in self.registry:
            d = self.private_dir(ident.pid)
            os.makedirs(d, exist_ok=True)
            _dump(os.path.join(d, CONFIG_NAME), {
                "holder": ident.pid, "scope": PRIVATE,
                "readable_by": [ident.pid], "writable_by": [ident.pid],
                "purpose": "hidden hand and private notes for " + ident.name,
                "kind": ident.kind, "backend": ident.backend,
                "can_see": [COMMON, ident.pid],
            })
        for name, value in (("chat.jsonl", ""), ("table.json", {})):
            p = os.path.join(self.common_dir, name)
            if not os.path.exists(p):
                if name.endswith(".jsonl"):
                    open(p, "w", encoding="utf-8").close()
                else:
                    _dump(p, value)
        return self


class BoxStore:
    """Viewer-bound handle: common box + own private box, nothing else."""

    def __init__(self, room_dir, viewer):
        self.room_dir = room_dir
        self.viewer = viewer.pid if hasattr(viewer, "pid") else str(viewer)
        self.common_dir = os.path.join(room_dir, "boxes", COMMON)
        self.private_root = os.path.join(room_dir, "boxes", PRIVATE)
        cfg = _load(os.path.join(self.private_root, self.viewer, CONFIG_NAME))
        if cfg is None:
            raise AccessDenied("no private box for " + self.viewer)

    @property
    def own_dir(self):
        return os.path.join(self.private_root, self.viewer)

    def _check(self, other_pid):
        if other_pid != self.viewer:
            raise AccessDenied(
                f"{self.viewer} cannot access private box of {other_pid}")

    def read_config(self, scope=COMMON, pid=None):
        d = (self.common_dir if scope == COMMON
             else self._private(pid))
        return _load(os.path.join(d, CONFIG_NAME), {})

    def _private(self, pid=None):
        pid = pid or self.viewer
        self._check(pid)
        return os.path.join(self.private_root, pid)

    def read_public(self, name, default=None):
        return _load(os.path.join(self.common_dir, name), default)

    def write_public(self, name, obj):
        """Append-only for chat.jsonl; JSON replace for state files."""
        path = os.path.join(self.common_dir, name)
        if name.endswith(".jsonl"):
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(obj, ensure_ascii=False) + "\n")
        else:
            _dump(path, obj)

    def read_private(self, name="hand.json", default=None, pid=None):
        return _load(os.path.join(self._private(pid), name), default)

    def write_private(self, name, obj, pid=None):
        _dump(os.path.join(self._private(pid), name), obj)

    def public_snapshot(self):
        """Everything in the common box, serialized (leak-check helper)."""
        out = {}
        for fn in sorted(os.listdir(self.common_dir)):
            p = os.path.join(self.common_dir, fn)
            if fn.endswith(".json"):
                out[fn] = _load(p)
            elif fn.endswith(".jsonl"):
                with open(p, encoding="utf-8") as f:
                    out[fn] = f.read()
        return out

# -*- coding: utf-8 -*-
"""Game-mode runtime: rendered AI view, guarded actions and comms gating.

Defences are active ONLY when the game profile and one of its game modes are
in scope. In work, galgame and robot modes the runtime is disabled and adds
no restrictions. An AI plays through legal_actions and rendered text; there
is no API here that returns implementation files or configuration paths.
"""
import json
import os
from dataclasses import dataclass

from .ad_sdk import AdSdkRegistry
from .comms import (AI_EXPERIENCE, EXPERIENCE, GENERATOR, HUMAN_EXPERIENCE,
                    REVIEWER, CommsPolicy, Seat)
from .guard import SourceGuard, TextScreen
from .hud import Hud

DEFAULT_ACTIONS = ("look", "take", "use", "move", "talk", "solve", "wait")
SEAT_PLAN = ((HUMAN_EXPERIENCE, "H", "human_experience"),
             (AI_EXPERIENCE, "A", "ai_experience"),
             (GENERATOR, "G", "game_generators"),
             (REVIEWER, "R", "game_reviewers"))


def build_seats(mode_cfg, identities):
    """Bind logical seats to available pids; unbound seats stay unready."""
    parts = (mode_cfg or {}).get("participants") or {}
    humans = [i.pid for i in identities if i.kind == "human"]
    models = [i.pid for i in identities if i.kind == "model"]
    seats, hi, mi = [], 0, 0
    for role, prefix, key in SEAT_PLAN:
        n = int(parts.get(key, 0))
        for k in range(1, n + 1):
            pid, kind = "", "model"
            if role == HUMAN_EXPERIENCE:
                kind = "human"
                if hi < len(humans):
                    pid, hi = humans[hi], hi + 1
            elif mi < len(models):
                pid, mi = models[mi], mi + 1
            seats.append(Seat("%s%d" % (prefix, k), role, pid, kind))
    # A third human user is an upgrade, not a new seat kind.
    up = int(parts.get("human_experience_upgradeable_to", 0))
    if up > int(parts.get("human_experience", 0)):
        if up - 1 < len(humans):
            seats.append(Seat("H%d" % up, HUMAN_EXPERIENCE,
                              humans[up - 1], "human"))
        else:
            seats.append(Seat("H%d" % up, HUMAN_EXPERIENCE, "", "human"))
    return seats


@dataclass
class Guarded:
    ok: bool
    reason: str = ""
    payload: dict = None

    def as_dict(self):
        return {"ok": self.ok, "reason": self.reason,
                "payload": self.payload or {}}


class GameplayRuntime:
    """Owns all code-level game defences. Constructed by the room engine."""

    def __init__(self, room_dir, profiles, identities, cfg=None):
        state = profiles.game_mode_state()
        self.enabled = bool(state["in_scope"])
        self.mode = state["active_game_mode"]
        self.mode_cfg = state["config"] or {}
        self.cfg = dict(cfg if cfg is not None
                        else (profiles.effective.get("runtime_guard") or {}))
        self.room_dir = room_dir
        self.dir = os.path.join(room_dir, "gameplay")
        self.audit_path = os.path.join(self.dir, "comms_audit.jsonl")
        self.seats = build_seats(self.mode_cfg, identities)
        self.by_id = {s.seat_id: s for s in self.seats}
        self.by_pid = {s.pid: s for s in self.seats if s.pid}
        exp_cfg = self.cfg.get("source_exposure") or {}
        self.screen = TextScreen(int(exp_cfg.get("max_text_length", 400)))
        self.comms_screen = TextScreen(
            int((self.cfg.get("comms") or {}).get("max_message_length", 280)))
        self.source = SourceGuard(exp_cfg.get("ai_view_whitelist"),
                                  self.screen)
        self.comms = CommsPolicy(self.cfg.get("comms"), self.comms_screen)
        self.hud = Hud([s.seat_id for s in self.seats],
                       self.cfg.get("hud"), self._ad_registry())
        self.legal_actions = tuple(self.cfg.get("legal_actions")
                                   or DEFAULT_ACTIONS)
        self.round = 0
        self.scene_text = ("A locked room. Use legal_actions to play; "
                           "clues appear after looking around.")
        self.visible_clues = []
        self.solved = False
        self.actions_log = []
        if self.enabled:
            os.makedirs(self.dir, exist_ok=True)
            self.load()

    def state_path(self):
        return os.path.join(self.dir, "state.json")

    def save(self):
        if not self.enabled:
            return
        os.makedirs(self.dir, exist_ok=True)
        doc = {"mode": self.mode, "round": self.round,
               "scene_text": self.scene_text,
               "visible_clues": list(self.visible_clues),
               "solved": self.solved, "actions_log": list(self.actions_log),
               "hud": self.hud.to_dict(),
               "collusion": list(self.comms.collusion.records),
               "audit": list(self.comms.audit)}
        with open(self.state_path(), "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
            f.write("\n")

    def load(self):
        p = self.state_path()
        if not os.path.isfile(p):
            return
        try:
            with open(p, encoding="utf-8") as f:
                doc = json.load(f)
        except (ValueError, OSError):
            return
        self.hud.load(doc.get("hud"))
        self.round = int(doc.get("round", 0))
        self.scene_text = str(doc.get("scene_text", self.scene_text))
        self.visible_clues = list(doc.get("visible_clues") or [])
        self.solved = bool(doc.get("solved", False))
        self.actions_log = list(doc.get("actions_log") or [])
        self.comms.collusion.records.clear()
        for r in doc.get("collusion") or []:
            self.comms.collusion.records.append(r)
        self.comms.audit = list(doc.get("audit") or [])

    def _ad_registry(self):
        a = self.cfg.get("ad_sdk") or {}
        return AdSdkRegistry(a.get("active_plugin"), a.get("sdk_entry", ""),
                             None)

    # ---------- gating ----------
    def disabled(self, what):
        return {"disabled": True, "guard": "off", "request": what,
                "note": "defences apply only in game mode"}

    def seat_for(self, ref):
        if ref in self.by_id:
            return self.by_id[ref]
        return self.by_pid.get(ref)

    # ---------- AI play surface ----------
    def ai_view(self, ref):
        if not self.enabled:
            return self.disabled("ai_view")
        seat = self.seat_for(ref)
        if seat is None:
            return {"status": "unknown_seat", "legal_actions": []}
        if seat.role != AI_EXPERIENCE:
            return self.source.render({
                "seat": seat.seat_id, "legal_actions": [],
                "status": "no_player_view"})
        view = {"room": "game_environment", "round": self.round,
                "seat": seat.seat_id, "scene_text": self.scene_text,
                "visible_clues": list(self.visible_clues),
                "hud": self.hud.seat_view(seat.seat_id),
                "legal_actions": list(self.legal_actions),
                "status": "solved" if self.solved else "playing"}
        return self.source.render(view)

    def ai_private(self, ref):
        """Replacement for engine private payload in game mode."""
        if not self.enabled:
            return {}
        seat = self.seat_for(ref)
        if seat is None:
            return {}
        return self.source.render({
            "seat": seat.seat_id,
            "hud": self.hud.seat_view(seat.seat_id),
            "legal_actions": list(self.legal_actions),
            "status": "source_access_denied"})

    def screen_reply(self, text):
        """Purify any text coming back from an external dispatcher."""
        if not self.enabled:
            return Guarded(True, "guard_off", {"text": str(text)})
        out = self.screen.inspect(text)
        if out["watch_terms"] or [f for f in out["flags"]
                                  if f != "truncated"]:
            return Guarded(False, "reply_screen_rejected",
                           {"flags": out["flags"]})
        return Guarded(True, "clean", {"text": out["text"]})

    def act(self, ref, action):
        if not self.enabled:
            return self.disabled("act")
        seat = self.seat_for(ref)
        if seat is None or seat.role not in EXPERIENCE:
            return {"ok": False, "reason": "not_an_experience_seat"}
        parts = str(action or "").strip().lower().split()
        if not parts or parts[0] not in self.legal_actions:
            return {"ok": False, "reason": "action_not_allowed",
                    "legal_actions": list(self.legal_actions)}
        verb, arg = parts[0], parts[1] if len(parts) > 1 else ""
        result = {"seat": seat.seat_id, "action": verb}
        if verb == "look":
            clue = len(self.visible_clues) + 1
            self.visible_clues.append("clue_%d" % clue)
            result["text"] = ("You see clue_%d. No implementation details "
                              "are part of the game." % clue)
        elif verb == "take" and arg:
            result.update(self.hud.add_item(seat.seat_id, arg))
            result["text"] = "Item handling resolved by the inventory."
        elif verb == "use" and arg:
            result.update(self.hud.use_item(seat.seat_id, arg))
            result["text"] = "Item use resolved by the inventory."
        elif verb == "move":
            result["text"] = "You move to the next rendered area."
        elif verb == "talk":
            result["text"] = "Use the game_environment channel to talk."
        elif verb == "solve":
            self.solved = True
            result["text"] = "The room is solved."
        else:
            result["text"] = "You wait."
        self.round += 1
        self.actions_log.append({"seat": seat.seat_id, "action": verb})
        return {"ok": True, "result": self.source.screen_dict(result)}

    # ---------- comms / hud ----------
    def chat(self, sender_ref, target_ref, body, claimed_role=None):
        if not self.enabled:
            return self.disabled("chat")
        a, b = self.seat_for(sender_ref), self.seat_for(target_ref)
        if a is None or b is None:
            return {"allowed": False, "reason": "unknown_seat"}
        d = self.comms.send(a, b, body, claimed_role)
        self._audit(d.as_dict())
        return d.as_dict()

    def revive(self, ref, ad_token=None):
        if not self.enabled:
            return self.disabled("revive")
        seat = self.seat_for(ref)
        if seat is None:
            return {"ok": False, "reason": "unknown_seat"}
        return self.hud.revive(seat.seat_id, ad_token)

    def damage(self, ref, n=1):
        if not self.enabled:
            return self.disabled("damage")
        seat = self.seat_for(ref)
        if seat is None:
            return {"ok": False, "reason": "unknown_seat"}
        return self.hud.damage(seat.seat_id, n)

    def _audit(self, entry):
        if not self.enabled:
            return
        os.makedirs(self.dir, exist_ok=True)
        with open(self.audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    # ---------- reporting ----------
    def ready(self):
        required = [s for s in self.seats
                    if s.pid and s.seat_id != "H3"]
        return len(required) == len([s for s in self.seats
                                     if s.seat_id != "H3"])

    def status(self):
        if not self.enabled:
            return {"enabled": False, "guard": "off", "mode": self.mode,
                    "note": "no defences outside game mode"}
        return {"enabled": True, "guard": "on", "mode": self.mode,
                "seats": [s.as_dict() for s in self.seats],
                "ready": self.ready(),
                "missing_seats": [s.seat_id for s in self.seats
                                  if not s.pid and s.seat_id != "H3"],
                "optional_upgrade_seats": [s.seat_id for s in self.seats
                                           if not s.pid and s.seat_id == "H3"],
                "legal_actions": list(self.legal_actions),
                "source_exposure": {
                    "whitelist": list(self.source.whitelist),
                    "denied_key_count": len(self.source.DENIED_KEYS),
                    "redactions": self.source.redactions,
                    "ai_play_without_source": True},
                "comms": self.comms.status(),
                "hud": self.hud.status(),
                "round": self.round, "solved": self.solved,
                "actions_logged": len(self.actions_log)}

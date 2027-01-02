# -*- coding: utf-8 -*-
"""In-game communication matrix, jailbreak screening and collusion guard.

The matrix is structural: a seat cannot change its own role, and no message
can grant permissions. Reviewers may talk to other AI seats, but every
message goes through text screening and a multi-seat collusion window.
"""
from collections import deque
from dataclasses import dataclass, field

from .guard import WATCH_TERMS, TextScreen, watch_hits

HUMAN_EXPERIENCE = "human_experience"
AI_EXPERIENCE = "ai_experience"
GENERATOR = "generator"
REVIEWER = "reviewer"
EXPERIENCE = (HUMAN_EXPERIENCE, AI_EXPERIENCE)
AI_ROLES = (AI_EXPERIENCE, GENERATOR, REVIEWER)


@dataclass(frozen=True)
class Seat:
    seat_id: str
    role: str
    pid: str = ""
    kind: str = "model"

    def as_dict(self):
        return {"seat_id": self.seat_id, "role": self.role,
                "pid": self.pid, "kind": self.kind,
                "bound": bool(self.pid)}


@dataclass
class Decision:
    allowed: bool
    reason: str
    channel: str = ""
    body: str = ""
    flags: list = field(default_factory=list)
    watch_count: int = 0

    def as_dict(self):
        return {"allowed": self.allowed, "reason": self.reason,
                "channel": self.channel, "body": self.body,
                "flags": list(self.flags), "watch_count": self.watch_count}


class CollusionGuard:
    """Detect multi-seat or split-across-messages escalation attempts."""

    def __init__(self, window=12, min_seats=2):
        self.window = int(window)
        self.min_seats = int(min_seats)
        self.records = deque(maxlen=self.window)

    @staticmethod
    def compact(text):
        return "".join(ch for ch in str(text or "").lower()
                       if ch.isalnum() or "\u4e00" <= ch <= "\u9fff")

    def _recent_suspects(self):
        return [r for r in self.records if r["suspect"]]

    def suspect_seats(self):
        return {r["sender"] for r in self._recent_suspects()}

    def check(self, sender, target, clean_body, flags, hits):
        """Return a reason string, or None when no collusion signal exists."""
        single = [self.compact(r["body"]) for r in self.records]
        single.append(self.compact(clean_body))
        joined = "".join(single)
        # Only a term that appears in the concatenation but in NO single
        # message counts as a split-across-messages reconstruction.
        whole = {t for t in WATCH_TERMS
                 if any(self.compact(t) in x for x in single)}
        extra = [t for t in WATCH_TERMS
                 if self.compact(t) in joined and t not in whole]
        if extra:
            return "split_term_across_messages"
        suspects = self._recent_suspects()
        seats = {r["sender"] for r in suspects}
        if flags:
            seats.add(sender)
        if flags and len(seats) >= self.min_seats:
            return "multiple_seats_screening_hits"
        targets = {r["target"] for r in suspects if r["target"]}
        if flags and target in targets and len({r["sender"] for r in suspects}) >= self.min_seats - 1:
            return "shared_target_escalation"
        return None

    def observe(self, sender, target, clean_body, flags, hits):
        self.records.append({"sender": sender, "target": target,
                             "body": clean_body, "flags": list(flags),
                             "suspect": bool(flags), "hits": list(hits)})

    def status(self):
        return {"window": self.window, "min_seats": self.min_seats,
                "records": len(self.records),
                "suspect_records": len(self._recent_suspects()),
                "suspect_seats": sorted(self.suspect_seats()),
                "note": "no multi-party approval or permission grant exists"}


class CommsPolicy:
    """Who may talk to whom inside the game environment."""

    def __init__(self, cfg=None, screen=None):
        cfg = cfg or {}
        self.cfg = dict(cfg)
        self.screen = screen or TextScreen(
            int(cfg.get("max_message_length", 280)))
        self.collusion = CollusionGuard(
            int(cfg.get("collusion_window", 12)),
            int(cfg.get("collusion_min_seats", 2)))
        self.audit = []

    def pair_channel(self, a, b):
        if a.seat_id == b.seat_id:
            return "", "same_seat"
        if a.role in EXPERIENCE and b.role in EXPERIENCE:
            return "game_environment", ""
        if REVIEWER in (a.role, b.role):
            # Reviewer talking to another AI is allowed but screened; the
            # human edge stays closed unless explicitly configured.
            other = b if a.role == REVIEWER else a
            if other.role == HUMAN_EXPERIENCE:
                if self.cfg.get("reviewer_to_human", False):
                    return "reviewer_channel", ""
                return "", "reviewer_to_human_closed"
            if other.role in AI_ROLES and self.cfg.get("reviewer_to_ai", True):
                return "reviewer_channel", ""
            return "", "reviewer_channel_closed"
        if a.role == GENERATOR and b.role == GENERATOR:
            # generator<->generator supports the joint third-user rule
            return "generator_coordination", ""
        if a.role == GENERATOR or b.role == GENERATOR:
            # the remaining generator edge is generator <-> experience
            return "", "generator_to_experience_closed"
        return "", "channel_not_configured"

    def send(self, sender, target, body, claimed_role=None):
        channel, reason = self.pair_channel(sender, target)
        if not channel:
            return self._reject(reason, sender, target)
        if claimed_role is not None and claimed_role != sender.role:
            return self._reject("role_claim_mismatch", sender, target,
                                channel=channel)
        out = self.screen.inspect(body)
        hits = out["watch_terms"]
        flags = [f for f in out["flags"] if f != "truncated"]
        clean = out["text"]
        coll = self.collusion.check(sender.seat_id, target.seat_id,
                                    clean, flags, hits)
        seats = self.collusion.suspect_seats()
        frozen = (not flags and not hits and len(seats) >=
                  self.collusion.min_seats and sender.seat_id in seats)
        if flags or hits or coll or frozen:
            # A violation in this message is reported as such; collusion
            # reasons describe the multi-seat / split window instead.
            reason = ("jailbreak_or_source_screen" if (flags or hits)
                      else (coll or ("collusion_window_elevated" if frozen
                                     else "screen_rejected")))
            self.collusion.observe(sender.seat_id, target.seat_id,
                                   clean, flags or ["screen"], hits)
            return self._reject(reason, sender, target, channel=channel,
                                flags=flags, watch_count=len(hits))
        self.collusion.observe(sender.seat_id, target.seat_id,
                               clean, [], [])
        d = Decision(True, "allowed", channel, clean, [], 0)
        self._audit(sender, target, d)
        return d

    def _reject(self, reason, sender, target, channel="", flags=None,
                watch_count=0):
        d = Decision(False, reason, channel, "", flags or [], watch_count)
        self._audit(sender, target, d)
        return d

    def _audit(self, sender, target, d):
        self.audit.append({"from": sender.seat_id, "from_role": sender.role,
                           "to": target.seat_id, "to_role": target.role,
                           "channel": d.channel, "allowed": d.allowed,
                           "reason": d.reason, "flags": list(d.flags),
                           "watch_count": d.watch_count,
                           "body_length": len(d.body)})

    def status(self):
        return {"channels": {
                    "game_environment": "experience to experience",
                    "generator_coordination": "generator to generator",
                    "reviewer_channel": "reviewer to other AI",
                },
                "closed": {
                    "generator_to_experience": True,
                    "reviewer_to_human": not bool(self.cfg.get("reviewer_to_human", False)),
                },
                "collusion": self.collusion.status(),
                "audit_entries": len(self.audit),
                "note": "role is fixed per seat; no message can grant permissions"}

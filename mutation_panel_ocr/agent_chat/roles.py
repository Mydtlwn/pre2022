# -*- coding: utf-8 -*-
"""Configurable roles, domains, activation triggers and silence policy.

Nothing about a game, a scientific discipline, or a persona is built into the
engine.  A role is pure configuration: a domain, expertise tags, the model
instructions to be used by a FUTURE external dispatcher, and a set of trigger
patterns.  The default policy is ``silent_unless_triggered``: a participant
stays silent when no trigger appears in the visible prompt, exactly as
required for specialists who should only speak inside their own field.
"""
import re
from dataclasses import dataclass, field, asdict

ALWAYS = "always"
TRIGGERED = "silent_unless_triggered"
MENTION = "mention_only"
NEVER = "never"
POLICIES = (ALWAYS, TRIGGERED, MENTION, NEVER)


@dataclass(frozen=True)
class Role:
    role_id: str
    label: str
    domain: str = ""
    expertise: tuple = ()
    triggers: tuple = ()            # regex strings or plain keywords
    activation: str = TRIGGERED
    priority: int = 0
    instructions: str = ""          # handed to an external dispatcher later
    writes_to: tuple = ("common",)

    def as_dict(self):
        d = asdict(self)
        for k in ("expertise", "triggers", "writes_to"):
            d[k] = list(d[k])
        return d


@dataclass(frozen=True)
class ActivationDecision:
    pid: str
    role_id: str
    activated: bool
    silent: bool
    matched_triggers: tuple
    reason: str

    def as_dict(self):
        d = asdict(self)
        d["matched_triggers"] = list(d["matched_triggers"])
        return d


class RoleRegistry:
    """Roles plus pid->role assignments, entirely loaded from config files."""

    def __init__(self, roles=None, assignments=None):
        self._roles = {}
        for r in roles or []:
            self.add(r if isinstance(r, Role) else Role(**_normalize(r)))
        self.assignments = dict(assignments or {})

    @classmethod
    def from_config(cls, doc, assignments=None):
        defaults = doc.get("defaults", {})
        roles = []
        for r in doc.get("roles", []):
            m = dict(defaults)
            m.update(r)
            roles.append(_normalize(m))
        return cls(roles, assignments if assignments is not None
                   else doc.get("assignments", {}))

    def add(self, role):
        if role.activation not in POLICIES:
            raise ValueError("unknown activation policy: " + role.activation)
        if role.role_id in self._roles:
            raise ValueError("duplicate role_id: " + role.role_id)
        self._roles[role.role_id] = role
        return self

    def __iter__(self):
        return iter(self._roles.values())

    def get(self, role_id):
        if role_id not in self._roles:
            raise KeyError("unknown role_id: " + str(role_id))
        return self._roles[role_id]

    def role_of(self, pid):
        rid = self.assignments.get(pid)
        return self.get(rid) if rid else None

    def ordered_pids(self, pids):
        """Deterministic speaking order by descending role priority."""
        return sorted(pids, key=lambda p: (-(self.role_of(p).priority if
                                            self.role_of(p) else 0), p))

    def evaluate(self, pid, text, mention_tag=""):
        """Decide whether a participant activates on the current visible text.

        text may be a prompt, the latest public message, or any concatenation
        the engine is configured to judge.  No trigger -> silent by default.
        """
        role = self.role_of(pid)
        rid = role.role_id if role else "unassigned"
        if role is None:
            return ActivationDecision(pid, rid, False, True, (),
                                      "no role assigned; silence")
        if role.activation == NEVER:
            return ActivationDecision(pid, rid, False, True, (),
                                      "policy never")
        if role.activation == ALWAYS:
            return ActivationDecision(pid, rid, True, False, (),
                                      "policy always")
        if role.activation == MENTION:
            hit = bool(mention_tag and mention_tag in text)
            return ActivationDecision(pid, rid, hit, not hit, (),
                                      "mention plate " +
                                      ("matched" if hit else "not matched"))
        matched = []
        for pat in role.triggers:
            try:
                if re.search(pat, text, re.IGNORECASE):
                    matched.append(pat)
            except re.error:
                if pat.lower() in text.lower():
                    matched.append(pat)
        ok = bool(matched)
        return ActivationDecision(
            pid, rid, ok, not ok, tuple(matched),
            ("triggers matched: " + ", ".join(matched)) if ok
            else "no trigger in visible text; stay silent")

    def as_dict(self):
        return {"roles": [r.as_dict() for r in self],
                "assignments": dict(self.assignments)}


def _normalize(d):
    d = dict(d)
    for k in ("expertise", "triggers", "writes_to"):
        if k in d and isinstance(d[k], list):
            d[k] = tuple(d[k])
    return d

# -*- coding: utf-8 -*-
"""Inventory, health bar and ad-gated revival for the game environment."""
from dataclasses import dataclass, field

from .ad_sdk import AdSdkRegistry


@dataclass
class Inventory:
    allowed: tuple = ()
    items: dict = field(default_factory=dict)

    def add(self, item, count=1):
        if self.allowed and item not in self.allowed:
            return {"ok": False, "reason": "item_not_allowed"}
        n = max(1, int(count))
        self.items[item] = int(self.items.get(item, 0)) + n
        return {"ok": True, "item": item, "count": self.items[item]}

    def use(self, item):
        if int(self.items.get(item, 0)) <= 0:
            return {"ok": False, "reason": "item_unavailable"}
        self.items[item] -= 1
        return {"ok": True, "item": item, "count": self.items[item]}

    def as_dict(self):
        return dict(self.items)


@dataclass
class HealthBar:
    max_hp: int = 3
    hp: int = 3

    def damage(self, n=1):
        self.hp = max(0, int(self.hp) - max(1, int(n)))
        return self.hp

    def heal(self, n=1):
        self.hp = min(int(self.max_hp), int(self.hp) + max(1, int(n)))
        return self.hp

    def restore(self):
        self.hp = int(self.max_hp)
        return self.hp

    @property
    def dead(self):
        return int(self.hp) <= 0

    def as_dict(self):
        return {"hp": self.hp, "max_hp": self.max_hp, "dead": self.dead}


class Hud:
    """Per-seat inventory + health + ad-gated revival.

    AI experience seats use the exact same revival path as human seats:
    there is no bypass flag. A revive only succeeds when the registered
    advertising SDK plugin reports a completed ad with a token.
    """

    def __init__(self, seat_ids, cfg=None, ad_registry=None):
        cfg = cfg or {}
        self.max_hp = int(cfg.get("max_hp", 3))
        start = int(cfg.get("starting_hp", self.max_hp))
        self.allowed_items = tuple(cfg.get("items") or ())
        self.require_ad = bool(cfg.get("require_ad_completion", True))
        self.ad_applies_to_ai = bool(cfg.get("ad_revival_applies_to_ai", True))
        self.ad = ad_registry or AdSdkRegistry()
        self.inventory = {s: Inventory(self.allowed_items) for s in seat_ids}
        self.health = {s: HealthBar(self.max_hp, start) for s in seat_ids}
        self.revivals = {s: 0 for s in seat_ids}
        self.ad_events = []

    def _seat(self, seat_id):
        if seat_id not in self.health:
            raise KeyError("unknown seat: " + str(seat_id))
        return self.health[seat_id]

    def add_item(self, seat_id, item, count=1):
        self._seat(seat_id)
        return self.inventory[seat_id].add(item, count)

    def use_item(self, seat_id, item):
        self._seat(seat_id)
        return self.inventory[seat_id].use(item)

    def damage(self, seat_id, n=1):
        return {"hp": self._seat(seat_id).damage(n), "dead": self._seat(seat_id).dead}

    def revive(self, seat_id, ad_token=None):
        bar = self._seat(seat_id)
        if not bar.dead:
            return {"ok": False, "reason": "not_dead"}
        if self.require_ad:
            result = self.ad.show(seat_id, {"event": "revival"})
            self.ad_events.append({"seat": seat_id,
                                   "plugin": result.plugin,
                                   "completed": result.completed,
                                   "reason": result.reason})
            if not result.completed:
                return {"ok": False, "reason": result.reason,
                        "plugin": result.plugin}
            if ad_token and ad_token != result.token:
                return {"ok": False, "reason": "ad_token_mismatch"}
        bar.restore()
        self.revivals[seat_id] += 1
        return {"ok": True, "hp": bar.hp,
                "revivals": self.revivals[seat_id],
                "via": "ad" if self.require_ad else "direct"}

    def seat_view(self, seat_id):
        self._seat(seat_id)
        return {"inventory": self.inventory[seat_id].as_dict(),
                "health": self.health[seat_id].as_dict(),
                "revivals": self.revivals[seat_id],
                "ad_available": self.ad.available()}

    def to_dict(self):
        return {"inventory": {s: dict(v.items) for s, v in self.inventory.items()},
                "health": {s: {"hp": v.hp, "max_hp": v.max_hp}
                           for s, v in self.health.items()},
                "revivals": dict(self.revivals),
                "ad_events": list(self.ad_events)}

    def load(self, doc):
        if not isinstance(doc, dict):
            return
        for s, items in (doc.get("inventory") or {}).items():
            if s in self.inventory:
                self.inventory[s].items = dict(items)
        for s, bar in (doc.get("health") or {}).items():
            if s in self.health:
                self.health[s].hp = int(bar.get("hp", self.max_hp))
        for s, n in (doc.get("revivals") or {}).items():
            if s in self.revivals:
                self.revivals[s] = int(n)
        self.ad_events = list(doc.get("ad_events") or [])

    def status(self):
        return {"max_hp": self.max_hp,
                "allowed_items": list(self.allowed_items),
                "require_ad_completion": self.require_ad,
                "ad_revival_applies_to_ai": self.ad_applies_to_ai,
                "ad_sdk": self.ad.status(),
                "seats": {s: self.seat_view(s) for s in sorted(self.health)}}

# -*- coding: utf-8 -*-
"""Ad SDK plugin interface and registry. Interface only, no SDK developed.

A future developer can implement AdPlugin and register it with
AdSdkRegistry. Until then the built-in placeholder returns an unavailable
result, so "watch an ad to revive" cannot silently become a free revive.
"""
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class AdResult:
    completed: bool
    token: str = ""
    plugin: str = ""
    reason: str = ""

    def as_dict(self):
        return asdict(self)


class AdPlugin:
    """Interface for a user-developed advertising SDK plugin."""

    name = "abstract"
    implemented = False

    def is_available(self):
        return False

    def show_ad(self, seat_id, context=None):
        """Return an AdResult after a real ad is shown. Not implemented here."""
        raise NotImplementedError


class NoAdPlugin(AdPlugin):
    """Placeholder: no SDK is bundled, so revival is never granted."""

    name = "no_sdk"
    implemented = False

    def is_available(self):
        return False

    def show_ad(self, seat_id, context=None):
        return AdResult(False, plugin=self.name,
                        reason="ad_sdk_not_implemented")


class AdSdkRegistry:
    """Holds plugin instances; active plugin is configuration, not code."""

    def __init__(self, active=None, sdk_entry="", plugins=None):
        self.sdk_entry = sdk_entry or ""
        self._plugins = {}
        self._plugins[NoAdPlugin().name] = NoAdPlugin()
        for p in plugins or []:
            self.register(p)
        self.active = self._plugins.get(active or "no_sdk",
                                        self._plugins["no_sdk"]).name

    def register(self, plugin):
        if not isinstance(plugin, AdPlugin):
            raise TypeError("ad plugin must implement AdPlugin")
        self._plugins[plugin.name] = plugin
        return plugin.name

    def set_active(self, name):
        if name not in self._plugins:
            raise KeyError("unregistered ad plugin: " + str(name))
        self.active = name

    def plugin_names(self):
        return sorted(self._plugins)

    def available(self):
        p = self._plugins.get(self.active)
        return bool(p and p.implemented and p.is_available())

    def show(self, seat_id, context=None):
        p = self._plugins.get(self.active) or self._plugins["no_sdk"]
        if not p.implemented or not p.is_available():
            return AdResult(False, plugin=p.name,
                            reason="ad_sdk_not_implemented")
        return p.show_ad(seat_id, context)

    def status(self):
        return {"implemented": self.available(),
                "active": self.active,
                "plugins": self.plugin_names(),
                "sdk_entry": self.sdk_entry,
                "note": "AdPlugin interface reserved; no advertising SDK is developed here."}

# -*- coding: utf-8 -*-
"""Game-mode defences and rendered play surface for agent_chat.

Active only inside the game profile. Provides a source-code exposure guard,
a rendered AI view with legal actions, an in-game communication matrix with
jailbreak and collusion screening, and inventory / health / ad-gated revival
with a reserved advertising SDK plugin interface.
"""
from .runtime import GameplayRuntime, build_seats

__all__ = ["GameplayRuntime", "build_seats"]

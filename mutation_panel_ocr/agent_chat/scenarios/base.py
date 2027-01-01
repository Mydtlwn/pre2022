# -*- coding: utf-8 -*-
"""Minimal scenario plugin interface.

No card game, escape room, or scientific workflow is implemented here.  A
scenario is any object providing these six methods; room.json selects one by
``module`` + ``class``.  Engines never import a concrete scenario by name.
"""
from dataclasses import dataclass, field


@dataclass
class ScenarioContext:
    room_id: str
    max_rounds: int
    registry: object
    roles: object
    chat: object
    room_dir: str
    options: dict = field(default_factory=dict)
    rules: dict = field(default_factory=dict)


class Scenario:
    """All methods are optional; the engine falls back to no-ops."""

    def initial_state(self, ctx):
        return {"round": 0, "moves": []}

    def public_view(self, ctx, state):
        return dict(state)

    def legal_actions(self, ctx, pid, state):
        return []

    def apply(self, ctx, pid, action, state):
        return state

    def advance(self, ctx, state, round_no):
        state = dict(state)
        state["round"] = round_no
        return state

    def finished(self, ctx, state, round_no):
        return round_no >= ctx.max_rounds


def load_scenario(module, class_name, package_candidates):
    """Import a configured plugin without hard-coding any scenario name."""
    import importlib
    last = None
    for pkg in package_candidates:
        target = f"{pkg}.{module}" if pkg else module
        try:
            mod = importlib.import_module(target)
            return getattr(mod, class_name)()
        except (ImportError, AttributeError) as e:
            last = e
    raise ImportError(f"cannot load scenario {module}.{class_name}: {last}")

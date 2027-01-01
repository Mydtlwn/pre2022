# -*- coding: utf-8 -*-
"""Default initial scenario: a silent round loop with no built-in rules.

It records that activation happened and stores opaque ``moves`` supplied by an
external dispatcher reply, but it knows nothing about mahjong, doudizhu,
escape rooms, or biology.  Replace it through room.json to get other play.
"""
from .base import Scenario


class SilentRoundScenario(Scenario):
    def initial_state(self, ctx):
        return {"round": 0, "moves": [], "activated": [],
                "scenario": "silent_round", "rules": dict(ctx.rules)}

    def public_view(self, ctx, state):
        # Only public fields are ever written to the common table.
        return {"round": state.get("round", 0),
                "moves": state.get("moves", []),
                "activated": state.get("activated", []),
                "scenario": state.get("scenario", "silent_round")}

    def legal_actions(self, ctx, pid, state):
        return ctx.options.get("legal_actions", [])

    def apply(self, ctx, pid, action, state):
        state = dict(state)
        state["moves"] = list(state.get("moves", [])) + [
            {"pid": pid, "action": str(action), "round": state.get("round", 0)}]
        return state

    def finished(self, ctx, state, round_no):
        return round_no >= ctx.max_rounds

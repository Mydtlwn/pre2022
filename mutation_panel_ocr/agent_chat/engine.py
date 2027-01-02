# -*- coding: utf-8 -*-
"""Configuration-driven room engine (no model is contacted by this tool).

The engine's only jobs: load config files, create the common/private boxes,
bind each participant to its own viewer-bound store, compute identity-plate
judgements, apply the configurable trigger/silence policy, prepare a
``pending_request.json`` in the private box for a FUTURE external dispatcher,
and advance an opaque scenario plugin.  If an external dispatcher ever drops
``pending_reply.json`` into that private box, the engine consumes it and posts
the reply to the common log.  Nothing here decides a card rule, a persona's
opinion, or a scientific conclusion.
"""
import json
import os
from dataclasses import dataclass

try:
    from .adapters import ModelRequest, adapters_from_config
    from .boxes import BoxRoom, BoxStore
    from .chat import GroupChat
    from .identities import IdentityRegistry
    from .roles import RoleRegistry
    from .profiles import PROFILE_FILES, ProfileManager
    from .scenarios.base import ScenarioContext, load_scenario
    from .gameplay import GameplayRuntime
except ImportError:  # direct script / flat sys.path mode
    from adapters import ModelRequest, adapters_from_config
    from boxes import BoxRoom, BoxStore
    from chat import GroupChat
    from identities import IdentityRegistry
    from roles import RoleRegistry
    from profiles import PROFILE_FILES, ProfileManager
    from scenarios.base import ScenarioContext, load_scenario
    from gameplay import GameplayRuntime

CONFIG_FILES = ("identities.json", "models.json", "roles.json", "room.json")
PENDING_REQUEST = "pending_request.json"
PENDING_REPLY = "pending_reply.json"
DECISIONS = "decisions.json"
PROFILE_STATE = "profile_state.json"


def _json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@dataclass
class TickReport:
    rounds: int
    activated: list
    silent: list
    replies_consumed: list
    scenario: str
    round_end: int

    def as_dict(self):
        return {"rounds": self.rounds, "activated": self.activated,
                "silent": self.silent, "replies_consumed": self.replies_consumed,
                "scenario": self.scenario, "round_end": self.round_end}


class RoomEngine:
    def __init__(self, config_dir, room_dir=None, mode=None,
                 cli_settings=None):
        self.config_dir = os.path.abspath(config_dir)
        self.room_dir = os.path.abspath(room_dir or
                                        os.path.join(self.config_dir, "..", "room"))
        self.docs = {n: _json(os.path.join(self.config_dir, n))
                     for n in CONFIG_FILES}
        room_doc = self.docs["room.json"]
        default_mode = room_doc.get("profile_mode", "work")
        declared_default = room_doc.get("default_profile")
        if declared_default and declared_default != default_mode:
            raise ValueError("room.json profile_mode/default_profile mismatch: "
                             "%s vs %s" % (default_mode, declared_default))
        active = room_doc.get("default_active_profiles")
        inactive = room_doc.get("default_inactive_profiles")
        if active is not None and list(active) != [default_mode]:
            raise ValueError("room.json default_active_profiles must be exactly [%s]"
                             % default_mode)
        if inactive is not None:
            expected = [n for n in PROFILE_FILES if n != default_mode]
            if set(inactive) != set(expected):
                raise ValueError("room.json default_inactive_profiles must be %s"
                                 % expected)
        self.profiles = ProfileManager(
            self.config_dir, mode=mode, cli_settings=cli_settings,
            default_mode=default_mode)
        room = self.profiles.apply_room(room_doc)
        self.registry = IdentityRegistry.from_config(self.docs["identities.json"])
        self.roles = RoleRegistry.from_config(
            self.docs["roles.json"], room.get("assignments"))
        self.adapters = adapters_from_config(self.docs["models.json"])
        self.room_id = room.get("room_id", "room")
        self.max_rounds = int(room.get("max_rounds", 200))
        self.rules = dict(room.get("rules", {}))
        self.activation_source = room.get("activation_source", "prompt_or_public")
        self.initial_prompt = room.get("initial_prompt", "")
        spec = room.get("scenario", {"module": "scenarios.silent_round",
                                     "class": "SilentRoundScenario"})
        self.scenario_spec = spec
        self.gameplay = GameplayRuntime(
            self.room_dir, self.profiles, self.registry,
            self.profiles.effective.get("runtime_guard"))
        self.scenario = load_scenario(
            spec.get("module", "scenarios.silent_round"),
            spec.get("class", "SilentRoundScenario"),
            [__package__, os.path.basename(os.path.dirname(os.path.abspath(__file__)))])
        boxroom = BoxRoom(self.room_dir, self.registry,
                          game_name=room.get("game", "configurable"),
                          rules=self.rules, max_rounds=self.max_rounds)
        boxroom.create()
        self.chat = GroupChat(self.room_dir, self.registry)
        self.ctx = ScenarioContext(
            room_id=self.room_id, max_rounds=self.max_rounds,
            registry=self.registry, roles=self.roles, chat=self.chat,
            room_dir=self.room_dir, options=spec.get("options", {}),
            rules=self.rules)

    # ---------- config ----------
    def validate(self):
        errors, notes = [], []
        for ident in self.registry:
            if ident.kind == "model":
                if ident.backend not in self.adapters:
                    errors.append(f"no backend config for {ident.pid}/{ident.backend}")
                role = self.roles.role_of(ident.pid)
                if role is None:
                    notes.append(f"{ident.pid} has no role assignment; silent")
        for pid, rid in self.roles.assignments.items():
            try:
                self.registry.get(pid)
            except KeyError:
                errors.append("assignment to unknown pid: " + pid)
            try:
                self.roles.get(rid)
            except KeyError:
                errors.append("unknown role: " + rid)
        m = self.docs["models.json"]
        for item in m.get("models", []):
            if item.get("enabled"):
                notes.append("backend enabled but this tool never connects: "
                             + item["backend"])
            if item.get("dispatcher", "external") == "external":
                notes.append("external dispatcher expected for " + item["backend"])
        notes.append("scenario plugin: " + self.scenario_spec.get("module", ""))
        ps = self.profiles.summary()
        notes.append("profile mode: %s (chain: %s, active: %s)" %
                     (ps["mode"], " -> ".join(ps["chain"]), ps["active"]))
        cap = self.registry.capacity()
        if cap["models"] > cap["model_capacity"]:
            errors.append("model count exceeds capacity")
        if cap["users"] > cap["user_capacity"]:
            errors.append("user count exceeds capacity")
        notes.append("models %d/%d (default %d), users %d/%d (default %d, "
                     "upgradeable to %d)" %
                     (cap["models"], cap["model_capacity"], cap["model_default"],
                      cap["users"], cap["user_capacity"], cap["user_default"],
                      cap["user_capacity"]))
        gm = self.profiles.game_mode_state()
        if gm["in_scope"] and gm["config"]:
            cap_cfg = gm["config"].get("capacity") or {}
            req = cap_cfg.get("required_models")
            ucap = cap_cfg.get("user_capacity_required")
            if isinstance(req, int) and req > cap["model_capacity"]:
                errors.append("game mode %s needs %d models but capacity is %d"
                              % (gm["active_game_mode"], req,
                                 cap["model_capacity"]))
            if isinstance(ucap, int) and ucap > cap["user_capacity"]:
                errors.append("game mode %s needs user capacity %d but it is %d"
                              % (gm["active_game_mode"], ucap,
                                 cap["user_capacity"]))
            notes.append("game mode: %s (in scope; custom/escape_room only "
                         "inside --mode game)" % gm["active_game_mode"])
        elif gm["available"]:
            notes.append("game modes inherited but out of scope: %s"
                         % "/".join(gm["available"]))
        if self.gameplay.enabled:
            notes.append("gameplay guard: on (%s), source exposure blocked, "
                         "comms matrix active" % self.gameplay.mode)
        else:
            notes.append("gameplay guard: off (defences apply only in game mode)")
        return {"ok": not errors, "errors": errors, "notes": notes,
                "identities": len(self.registry), "roles": len(list(self.roles)),
                "backends": list(self.adapters), "capacity": cap,
                "profile": self.profiles.summary()}

    # ---------- state ----------
    def _public_text(self):
        if self.activation_source == "prompt":
            return self.initial_prompt
        recs = []
        path = os.path.join(self.room_dir, "boxes", "common", "chat.jsonl")
        if os.path.isfile(path):
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        recs.append(json.loads(line).get("body", ""))
        tail = "\n".join(recs[-int(self.rules.get("activation_window", 20)):])
        if self.activation_source == "public":
            return tail
        return (self.initial_prompt + "\n" + tail).strip()

    def judgement_matrix(self):
        """Who-is-who from every participant's point of view."""
        out = {}
        for o in self.registry:
            out[o.pid] = {a.pid: self.registry.judge(o.pid, a.pid).as_dict()
                          for a in self.registry}
        return out

    def roster(self):
        out = []
        for i in self.registry:
            r = self.roles.role_of(i.pid)
            out.append({"pid": i.pid, "tag": i.tag, "kind": i.kind,
                        "backend": i.backend,
                        "role": r.role_id if r else None,
                        "domain": r.domain if r else "",
                        "activation": r.activation if r else "unassigned",
                        "triggers": list(r.triggers) if r else []})
        return out

    # ---------- engine loop ----------
    def tick(self, prompt=None, rounds=1):
        if prompt is not None:
            self.initial_prompt = str(prompt)
        state = _table(self.room_dir)
        if not state:
            state = self.scenario.initial_state(self.ctx)
        acts, silents, replies = [], [], []
        for _ in range(rounds):
            rno = int(state.get("round", 0)) + 1
            text = (str(prompt) if prompt is not None else "") + "\n" + \
                   self._public_text()
            text = text.strip()
            for pid in self.roles.ordered_pids(
                    [i.pid for i in self.registry if i.kind == "model"]):
                ident = self.registry.get(pid)
                store = BoxStore(self.room_dir, ident)
                role = self.roles.role_of(pid)
                decision = self.roles.evaluate(
                    pid, text, mention_tag=ident.tag)
                matrix = {a.pid: self.registry.judge(pid, a.pid).as_dict()
                          for a in self.registry}
                log_entry = {"round": rno, "pid": pid,
                             "decision": decision.as_dict(),
                             "judgement": matrix}
                notes = store.read_private(DECISIONS, default=[]) or []
                notes.append(log_entry)
                store.write_private(DECISIONS, notes)
                if decision.silent:
                    silents.append(pid)
                    continue
                acts.append(pid)
                guarded = self.gameplay.enabled
                req = ModelRequest(
                    observer=pid, backend=ident.backend,
                    visible_log=self.chat.visible(store),
                    own_private=(self.gameplay.ai_private(pid) if guarded else
                                 {"role": role.as_dict() if role else {},
                                  "box_config": store.read_config("private")}),
                    roster=self.registry.roster(),
                    game_state=(self.gameplay.ai_view(pid) if guarded else
                                self.scenario.public_view(self.ctx, state)))
                payload = {"round": rno, "request": req.__dict__,
                           "role_instructions": role.instructions if role else "",
                           "judgement": matrix,
                           "dispatch": self.adapters[ident.backend].describe()
                           if ident.backend in self.adapters else {},
                           "note": "no model contacted; external dispatcher "
                                   "may consume this and write " + PENDING_REPLY}
                if guarded:
                    payload["source_access"] = "denied"
                    payload["gameplay"] = {
                        "mode": self.gameplay.mode,
                        "view": "rendered",
                        "legal_actions": list(self.gameplay.legal_actions)}
                store.write_private(PENDING_REQUEST, payload)
                rep = store.read_private(PENDING_REPLY)
                if isinstance(rep, dict) and rep.get("action"):
                    action = str(rep["action"])
                    body = str(rep.get("body", ""))
                    rejected = None
                    if guarded:
                        a_chk = self.gameplay.screen_reply(action)
                        b_chk = self.gameplay.screen_reply(body)
                        if a_chk.ok and b_chk.ok:
                            action, body = (a_chk.payload["text"],
                                            b_chk.payload["text"])
                        else:
                            rejected = [a_chk.reason, b_chk.reason]
                    if rejected is None:
                        state = self.scenario.apply(self.ctx, pid, action, state)
                        msg = self.chat.say(
                            store, body, round_no=rno,
                            kind=str(rep.get("kind", "action")),
                            audience="public")
                        replies.append({"pid": pid, "action": action,
                                        "seq": msg.seq})
                    else:
                        log = store.read_private(DECISIONS, default=[]) or []
                        log.append({"round": rno, "pid": pid,
                                    "reply_screen": "rejected",
                                    "reasons": rejected})
                        store.write_private(DECISIONS, log)
                    # one-shot: the external dispatcher must drop a new reply
                    store.write_private(PENDING_REPLY, {})
                state["activated"] = list(state.get("activated", [])) + [pid]
            state = self.scenario.advance(self.ctx, state, rno)
            _save_table(self.room_dir,
                        self.scenario.public_view(self.ctx, state))
            if self.scenario.finished(self.ctx, state, rno):
                break
        if self.gameplay.enabled:
            self.gameplay.save()
        return TickReport(rounds=rounds, activated=acts, silent=silents,
                          replies_consumed=replies,
                          scenario=self.scenario_spec.get("module", ""),
                          round_end=int(state.get("round", 0)))

    def init_profile(self, force=False):
        """Apply the profile's initialization: boxes, switches, initial state.

        The CLI settings that produced this state are recorded next to it for
        any future external dispatcher. Nothing here contacts a model.
        """
        try:
            from .boxes import _dump
        except ImportError:
            from boxes import _dump
        eff = self.profiles.effective
        sw = eff.get("switches", {})
        state = _table(self.room_dir)
        applied = False
        initial = self.profiles.initial_state()
        if sw.get("auto_init", True):
            if not state or force:
                merged = dict(initial)
                merged.update(state or {})
                _save_table(self.room_dir,
                            self.scenario.public_view(self.ctx, merged))
                applied = True
        doc = {"mode": self.profiles.selected,
               "chain": list(self.profiles.chain),
               "active": eff["active"],
               "switches": dict(sw),
               "cli_settings": dict(self.profiles.cli_settings),
               "initial_state_applied": applied,
               "configured_initial_state": initial,
               "public_initial_state": self.scenario.public_view(self.ctx, initial),
               "create_boxes": bool(sw.get("create_boxes", True)),
               "room_id": self.room_id,
               "game": self.profiles.apply_room(self.docs["room.json"])
                       .get("game"),
               "scenario": self.scenario_spec}
        path = os.path.join(self.room_dir, PROFILE_STATE)
        _dump(path, doc)
        return doc

    def status(self):
        first = next(i.pid for i in self.registry)
        store = BoxStore(self.room_dir, first)
        return {"room_id": self.room_id,
                "profile": self.profiles.summary(),
                "capacity": self.registry.capacity(),
                "validate": self.validate(),
                "roster": self.roster(),
                "judgement_matrix": self.judgement_matrix(),
                "public_snapshot": store.public_snapshot(),
                "private_box_files": sorted(os.listdir(store.own_dir)),
                "chat_visible_count": len(self.chat.visible(store)),
                "scenario": self.scenario_spec,
                "gameplay": self.gameplay.status()}


def _table(room_dir):
    p = os.path.join(room_dir, "boxes", "common", "table.json")
    return _json(p) if os.path.isfile(p) and os.path.getsize(p) else {}


def _save_table(room_dir, obj):
    try:
        from .boxes import _dump
    except ImportError:
        from boxes import _dump
    _dump(os.path.join(room_dir, "boxes", "common", "table.json"), obj)

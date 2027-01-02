#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI for the nested agent chat tool (configuration only, no model access)."""
import argparse
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(HERE))
    __package__ = os.path.basename(HERE)
try:
    from .engine import RoomEngine, CONFIG_FILES
    from .profiles import PROFILE_FILES, scalar
except ImportError:  # direct script / flat sys.path mode
    from engine import RoomEngine, CONFIG_FILES
    from profiles import PROFILE_FILES, scalar


def _settings(a):
    """Turn --set / --switch into runtime-only profile overrides."""
    sets = []
    for raw in a.set:
        path, sep, value = raw.partition("=")
        if not sep:
            raise SystemExit("--set needs PATH=VALUE, got: " + raw)
        sets.append((path.strip(), scalar(value)))
    switches = {}
    for raw in a.switch:
        key, sep, value = raw.partition("=")
        if not sep:
            raise SystemExit("--switch needs KEY=on|off, got: " + raw)
        v = scalar(value)
        if str(v).lower() in ("true", "on", "yes", "1"):
            b = True
        elif str(v).lower() in ("false", "off", "no", "0"):
            b = False
        else:
            raise SystemExit("--switch value must be on/off: " + raw)
        switches[key.strip()] = b
    # --game-mode is a shortcut for setting active_game_mode at runtime.
    # It implies --mode game when no profile was chosen explicitly, and is
    # ignored outside the game profile (game modes belong to game.yaml).
    if a.game_mode and (a.mode in (None, "auto", "game")):
        sets.append(("active_game_mode", scalar(a.game_mode)))
    return {"sets": sets, "switches": switches}


def _engine(a):
    mode = a.mode
    if a.game_mode and mode in (None, "auto"):
        mode = "game"
    return RoomEngine(a.config, a.room, mode=mode,
                      cli_settings=_settings(a))


def cmd_validate(a):
    e = _engine(a)
    v = e.validate()
    print(json.dumps(v, ensure_ascii=False, indent=1))
    return 0 if v["ok"] else 1


def cmd_profiles(a):
    e = _engine(a)
    print(json.dumps(e.profiles.summary(), ensure_ascii=False, indent=1))
    return 0


def cmd_init(a):
    e = _engine(a)
    v = e.validate()
    state = e.init_profile(force=a.force)
    print(json.dumps({"room_dir": e.room_dir, "validate": v,
                      "profile_state": state, "roster": e.roster()},
                     ensure_ascii=False, indent=1))
    return 0 if v["ok"] else 1


def cmd_config_template(a):
    src = os.path.join(HERE, "config")
    os.makedirs(a.out, exist_ok=True)
    copied = []
    for n in CONFIG_FILES + tuple(PROFILE_FILES.values()):
        shutil.copyfile(os.path.join(src, n), os.path.join(a.out, n))
        copied.append(n)
    print(json.dumps({"config_dir": os.path.abspath(a.out),
                      "files": copied,
                      "note": "edit these files; no model is contacted"},
                     ensure_ascii=False, indent=1))
    return 0


def cmd_tick(a):
    e = _engine(a)
    print(json.dumps(e.tick(prompt=a.prompt, rounds=a.rounds).as_dict(),
                     ensure_ascii=False, indent=1))
    return 0


def cmd_status(a):
    e = _engine(a)
    print(json.dumps(e.status(), ensure_ascii=False, indent=1))
    return 0


def cmd_gameplay(a):
    e = _engine(a)
    g = e.gameplay
    act = a.action
    if act == "status":
        out = g.status()
    elif act == "view":
        out = g.ai_view(a.pid)
    elif act == "chat":
        out = g.chat(a.sender, a.target, a.text)
    elif act == "act":
        out = g.act(a.pid, a.text)
    elif act == "revive":
        out = g.revive(a.pid)
    elif act == "damage":
        out = g.damage(a.pid, a.n)
    else:
        out = {"audit_entries": len(g.comms.audit),
               "audit": list(g.comms.audit[-20:])}
    g.save()
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", default=os.path.join(HERE, "config"))
    p.add_argument("--room", default=None)
    p.add_argument("--mode", default=None,
                   choices=["auto", "work", "game", "galgame", "robot"],
                   help="select a yaml profile; defaults to room.json profile_mode")
    p.add_argument("--set", action="append", default=[], metavar="PATH=VALUE",
                   help="runtime config override, e.g. --set init.max_rounds=50")
    p.add_argument("--switch", action="append", default=[],
                   metavar="KEY=on|off",
                   help="runtime switch, e.g. --switch scenarios=off")
    p.add_argument("--game-mode", default=None, metavar="MODE",
                   help="game profile only: custom or escape_room; implies "
                        "--mode game and is a runtime override of "
                        "active_game_mode, never written to yaml")
    sub = p.add_subparsers(dest="command")
    q = sub.add_parser("validate"); q.set_defaults(fn=cmd_validate)
    q = sub.add_parser("profiles"); q.set_defaults(fn=cmd_profiles)
    q = sub.add_parser("init")
    q.add_argument("--force", action="store_true",
                   help="re-apply initial_state even if a table already exists")
    q.set_defaults(fn=cmd_init)
    q = sub.add_parser("config-template")
    q.add_argument("--out", required=True); q.set_defaults(fn=cmd_config_template)
    q = sub.add_parser("tick")
    q.add_argument("--prompt", default=None)
    q.add_argument("--rounds", type=int, default=1); q.set_defaults(fn=cmd_tick)
    q = sub.add_parser("status"); q.set_defaults(fn=cmd_status)
    q = sub.add_parser("gameplay")
    q.add_argument("--action", default="status",
                   choices=["status", "view", "chat", "act", "revive",
                            "damage", "audit"])
    q.add_argument("--sender", default=None)
    q.add_argument("--target", default=None)
    q.add_argument("--pid", default=None)
    q.add_argument("--text", default="")
    q.add_argument("--n", type=int, default=1)
    q.set_defaults(fn=cmd_gameplay)
    a = p.parse_args()
    if not getattr(a, "fn", None):
        p.print_help(); return 0
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

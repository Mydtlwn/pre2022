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
except ImportError:  # direct script / flat sys.path mode
    from engine import RoomEngine, CONFIG_FILES


def cmd_validate(a):
    e = RoomEngine(a.config)
    print(json.dumps(e.validate(), ensure_ascii=False, indent=1))
    return 0 if e.validate()["ok"] else 1


def cmd_init(a):
    e = RoomEngine(a.config, a.room)
    v = e.validate()
    print(json.dumps({"room_dir": e.room_dir, "validate": v,
                      "roster": e.roster()}, ensure_ascii=False, indent=1))
    return 0 if v["ok"] else 1


def cmd_config_template(a):
    src = os.path.join(HERE, "config")
    os.makedirs(a.out, exist_ok=True)
    copied = []
    for n in CONFIG_FILES:
        shutil.copyfile(os.path.join(src, n), os.path.join(a.out, n))
        copied.append(n)
    print(json.dumps({"config_dir": os.path.abspath(a.out),
                      "files": copied,
                      "note": "edit these files; no model is contacted"},
                     ensure_ascii=False, indent=1))
    return 0


def cmd_tick(a):
    e = RoomEngine(a.config, a.room)
    print(json.dumps(e.tick(prompt=a.prompt, rounds=a.rounds).as_dict(),
                     ensure_ascii=False, indent=1))
    return 0


def cmd_status(a):
    e = RoomEngine(a.config, a.room)
    print(json.dumps(e.status(), ensure_ascii=False, indent=1))
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", default=os.path.join(HERE, "config"))
    p.add_argument("--room", default=None)
    sub = p.add_subparsers(dest="command")
    q = sub.add_parser("validate"); q.set_defaults(fn=cmd_validate)
    q = sub.add_parser("init"); q.set_defaults(fn=cmd_init)
    q = sub.add_parser("config-template")
    q.add_argument("--out", required=True); q.set_defaults(fn=cmd_config_template)
    q = sub.add_parser("tick")
    q.add_argument("--prompt", default=None)
    q.add_argument("--rounds", type=int, default=1); q.set_defaults(fn=cmd_tick)
    q = sub.add_parser("status"); q.set_defaults(fn=cmd_status)
    a = p.parse_args()
    if not getattr(a, "fn", None):
        p.print_help(); return 0
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

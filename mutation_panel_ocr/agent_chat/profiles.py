# -*- coding: utf-8 -*-
"""Mode profiles: work.yaml / game.yaml / galgame.yaml / robot.yaml.

A profile is a configuration mode, not code.  Only the SELECTED profile (and
the ancestors it ``extends``) takes effect; the other yaml files are loaded for
reporting but never applied.  All profiles share the same base JSON files
(``uses``), and may override room fields, switches and initialization through
``init``.  CLI settings (``--mode``, ``--set``, ``--switch``) are runtime-only
overrides and are recorded in the room's profile_state.json, never in the yaml
files themselves.

YAML loading uses PyYAML when available and a tiny standard-library subset
parser otherwise, so the package has no hard third-party dependency.
"""
import copy
import json
import os

PROFILE_FILES = {
    "work": "work.yaml",
    "game": "game.yaml",
    "galgame": "galgame.yaml",
    "robot": "robot.yaml",
}
BASE_ROOM_KEYS = ("room_id", "game", "initial_prompt", "activation_source",
                  "max_rounds")
FALLBACK_SCENARIO = {
    "module": "scenarios.silent_round",
    "class": "SilentRoundScenario",
    "options": {"legal_actions": []},
}


def scalar(text):
    """Parse a YAML-ish scalar (also accepts JSON-style {} and [])."""
    s = text.strip()
    if not s:
        return None
    if (s[0] == '"' and s[-1] == '"') or (s[0] == "'" and s[-1] == "'"):
        return s[1:-1]
    if s[0] in "[{":
        try:
            return json.loads(s)
        except ValueError:
            return s
    low = s.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if low in ("null", "none", "~"):
        return None
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


def _clean_lines(text):
    """Yield (indent, content), dropping blank lines and comments.

    Folded/literal block scalars (``>`` / ``|``) are folded into one quoted
    scalar so the standard-library fallback stays dependency-free.
    """
    raw_lines = text.splitlines()
    out = []
    i = 0
    while i < len(raw_lines):
        raw = raw_lines[i]
        i += 1
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        # strip trailing comments outside quotes
        quote, cut = None, None
        for ci, ch in enumerate(line):
            if quote:
                if ch == quote:
                    quote = None
            elif ch in "\"'":
                quote = ch
            elif ch == "#" and (ci == 0 or line[ci - 1] in " \t"):
                cut = ci
                break
        if cut is not None:
            line = line[:cut].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip(" "))
        content = line.strip()
        if content.endswith(": >") or content.endswith(": |") or \
                content.endswith(": >-") or content.endswith(": |-"):
            key = content.rsplit(":", 1)[0]
            parts = []
            while i < len(raw_lines):
                nxt = raw_lines[i]
                ni = len(nxt) - len(nxt.lstrip(" "))
                if nxt.strip() and ni <= indent:
                    break
                if nxt.strip():
                    parts.append(nxt.strip())
                i += 1
            sep = "\n" if content.endswith("|") or content.endswith("|-") else " "
            out.append((indent, key + ": " + json.dumps(sep.join(parts))))
            continue
        out.append((indent, content))
    return out


def mini_yaml(text):
    """Small YAML subset: nested maps, lists, list-of-maps, scalars."""
    lines = _clean_lines(text)

    def block(ls, pos, indent):
        if pos >= len(ls):
            return None, pos
        is_list = ls[pos][1].startswith("- ") or ls[pos][1] == "-"
        node = [] if is_list else {}
        while pos < len(ls):
            ind, content = ls[pos]
            if ind < indent:
                break
            if ind > indent:
                raise ValueError("unexpected indent at: " + content)
            item_is_list = content.startswith("- ") or content == "-"
            if item_is_list != is_list:
                break
            # continuation lines belonging to this item / key
            j = pos + 1
            while j < len(ls) and ls[j][0] > ind:
                j += 1
            cont = ls[pos + 1:j]
            if is_list:
                item = content[1:].strip() if content != "-" else ""
                if not item:
                    sub, _ = block(cont, 0, cont[0][0] if cont else ind + 2)
                    node.append(sub)
                elif ": " in item or item.endswith(":"):
                    sub, used = block([(ind + 2, item)] + cont, 0, ind + 2)
                    if used != 1 + len(cont):
                        raise ValueError("bad list-of-maps at: " + item)
                    node.append(sub)
                else:
                    if cont:
                        raise ValueError("scalar item with sub-block: " + item)
                    node.append(scalar(item))
            else:
                key, sep, value = content.partition(":")
                if not sep:
                    raise ValueError("not a mapping line: " + content)
                key = key.strip()
                if value.strip():
                    if cont:
                        raise ValueError("scalar key with sub-block: " + key)
                    node[key] = scalar(value)
                else:
                    sub, _ = block(cont, 0, cont[0][0] if cont else ind + 2)
                    node[key] = sub
            pos = j
        return node, pos

    doc, _ = block(lines, 0, lines[0][0] if lines else 0)
    return doc if isinstance(doc, dict) else {}


def load_yaml_file(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    try:
        import yaml  # optional
        return yaml.safe_load(text) or {}
    except ImportError:
        return mini_yaml(text)


def deep_merge(a, b):
    """Merge b over a without destroying shared sections."""
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def set_path(doc, dotted, value):
    """Apply a dotted CLI override, e.g. --set init.max_rounds=50."""
    parts = str(dotted).split(".")
    cur = doc
    for p in parts[:-1]:
        if not isinstance(cur.get(p), dict):
            cur[p] = {}
        cur = cur[p]
    cur[parts[-1]] = value
    return doc


class ProfileManager:
    def __init__(self, config_dir, mode=None, cli_settings=None,
                 default_mode="work", auto_enable_on_select=True):
        self.config_dir = os.path.abspath(config_dir)
        self.docs = {name: load_yaml_file(os.path.join(self.config_dir, fn))
                     for name, fn in PROFILE_FILES.items()
                     if os.path.isfile(os.path.join(self.config_dir, fn))}
        self.cli_settings = dict(cli_settings or {})
        self.default_mode = default_mode
        self.selected = mode or default_mode
        if self.selected == "auto":
            self.selected = default_mode
        if self.selected not in PROFILE_FILES:
            raise ValueError("unknown mode (choose from %s): %s"
                             % ("/".join(PROFILE_FILES), self.selected))
        self.selected_explicit = bool(mode and mode not in ("auto", default_mode))
        self.auto_enable_on_select = auto_enable_on_select
        self.notes = []
        self._check_defaults()
        self._resolve()

    def _check_defaults(self):
        """Fail fast if the static default-on / default-off contract is broken.

        Exactly one profile (``default_mode``, normally work.yaml) may be on
        by default. Every other profile must declare ``enabled: false``,
        ``switches.enabled: false`` and ``default_active: false``. A missing
        or mistyped switch is rejected rather than silently treated as on.
        """
        if self.default_mode not in PROFILE_FILES:
            raise ValueError("unknown default_mode: " + str(self.default_mode))
        problems = []
        for name, fn in PROFILE_FILES.items():
            d = self.docs.get(name)
            if d is None:
                continue
            want = (name == self.default_mode)
            sw = d.get("switches")
            sw_enabled = sw.get("enabled") if isinstance(sw, dict) else None
            for label, got in (("enabled", d.get("enabled")),
                               ("switches.enabled", sw_enabled),
                               ("default_active", d.get("default_active"))):
                if got is not want:
                    problems.append("%s: %s=%r (expected %r)"
                                    % (fn, label, got, want))
        if self.default_mode not in self.docs:
            problems.append("default profile %s.yaml is missing"
                            % self.default_mode)
        if problems:
            raise ValueError(
                "profile default invariant violated; exactly one default-on "
                "profile (%s) is allowed: %s"
                % (self.default_mode, "; ".join(problems)))

    # ---------- resolution ----------
    def _chain(self):
        chain, cur, seen = [], self.selected, set()
        while cur and cur in self.docs and cur not in seen:
            seen.add(cur)
            chain.append(cur)
            ext = self.docs[cur].get("extends")
            cur = ext if isinstance(ext, str) and ext != "null" else None
        return list(reversed(chain))  # ancestors first

    def _resolve(self):
        self.chain = self._chain()
        eff = {}
        for name in self.chain:
            eff = deep_merge(eff, self.docs.get(name, {}))
        eff.setdefault("switches", {})
        eff.setdefault("init", {})
        eff.setdefault("uses", [])
        eff["profile"] = self.selected
        eff["chain"] = list(self.chain)
        # switches from CLI: --switch key=on/off
        for key, val in (self.cli_settings.get("switches") or {}).items():
            eff["switches"][key] = val
            self.notes.append("cli switch %s=%s" % (key, val))
        # generic dotted overrides: --set path=value
        for dotted, val in (self.cli_settings.get("sets") or []):
            set_path(eff, dotted, val)
            self.notes.append("cli set %s=%s" % (dotted, val))
        # selecting a mode means that mode is in play, so turn it on unless
        # the caller explicitly disabled it on the command line
        if (self.auto_enable_on_select and self.selected_explicit
                and not any(k == "enabled"
                            for k in (self.cli_settings.get("switches") or {}))
                and eff["switches"].get("enabled") is False):
            eff["switches"]["enabled"] = True
            self.notes.append("mode selection auto-enabled switches.enabled")
        # Fail closed: a profile with no explicit enabled switch is off,
        # so a missing field can never turn a non-default mode on by accident.
        eff["active"] = bool(eff["switches"].get("enabled", False))
        self.effective = eff
        self._check_game_modes()

    def _check_game_modes(self):
        """Validate the two game modes and keep them scoped to the game profile.

        ``game_modes`` and ``active_game_mode`` live in game.yaml. Because
        galgame.yaml extends game.yaml, those keys are inherited, so the mode
        is only *in scope* when the selected profile is exactly ``game`` and
        its switches are on. No mode ever turns a profile on by itself.
        """
        modes = self.effective.get("game_modes")
        self.game_modes = dict(modes) if isinstance(modes, dict) else {}
        sel = self.effective.get("active_game_mode")
        self.game_mode_in_scope = (self.selected == "game"
                                   and self.effective["active"])
        if not self.game_modes:
            return
        if sel is not None and sel not in self.game_modes:
            raise ValueError("unknown active_game_mode %r (choose from %s)"
                             % (sel, "/".join(sorted(self.game_modes))))
        for name, m in self.game_modes.items():
            if not isinstance(m, dict):
                raise ValueError("game_modes.%s must be a mapping" % name)
            parts, cap = m.get("participants"), m.get("capacity")
            if not (isinstance(parts, dict) and isinstance(cap, dict)):
                continue
            keys = ("human_experience", "ai_experience",
                    "game_generators", "game_reviewers")
            if not all(isinstance(parts.get(k), int) for k in keys):
                continue
            he, ae, gen, rev = (parts[k] for k in keys)
            if he + ae != gen:
                raise ValueError(
                    "game_modes.%s: one generator per experience participant "
                    "requires human_experience + ai_experience == "
                    "game_generators (%d + %d != %d)" % (name, he, ae, gen))
            req = cap.get("required_models")
            if isinstance(req, int) and ae + gen + rev != req:
                raise ValueError(
                    "game_modes.%s: ai_experience + game_generators + "
                    "game_reviewers must equal required_models (%d != %d)"
                    % (name, ae + gen + rev, req))
            up = parts.get("human_experience_upgradeable_to")
            ucap = cap.get("user_capacity_required")
            if isinstance(up, int) and isinstance(ucap, int) and up != ucap:
                raise ValueError(
                    "game_modes.%s: human_experience_upgradeable_to "
                    "must equal user_capacity_required" % name)

    def game_mode_state(self):
        """Runtime-only view of the active game mode (never edits yaml)."""
        sel = self.effective.get("active_game_mode")
        cfg = self.game_modes.get(sel) if isinstance(sel, str) else None
        return {"active_game_mode": sel,
                "available": sorted(self.game_modes),
                "in_scope": bool(self.game_mode_in_scope and cfg),
                "config": copy.deepcopy(cfg) if cfg else None,
                "in_scope_note": (
                    "game_modes belong to the game profile; inherited keys "
                    "in galgame are reported but never applied there")}

    # ---------- effect on the shared base config ----------
    def apply_room(self, room_doc):
        """Overlay the active profile's init onto room.json (shared base)."""
        out = copy.deepcopy(room_doc)
        init = self.effective.get("init", {})
        if not self.effective["active"]:
            self.notes.append("profile disabled: base room.json only")
            return out
        for k in BASE_ROOM_KEYS:
            if k in init:
                out[k] = copy.deepcopy(init[k])
        if self.effective["switches"].get("scenarios"):
            if init.get("scenario"):
                out["scenario"] = copy.deepcopy(init["scenario"])
        else:
            out["scenario"] = copy.deepcopy(FALLBACK_SCENARIO)
        if init.get("rules"):
            out["rules"] = deep_merge(out.get("rules", {}), init["rules"])
        if init.get("assignments"):
            out["assignments"] = copy.deepcopy(init["assignments"])
        return out

    def initial_state(self):
        return copy.deepcopy(self.effective.get("init", {})
                             .get("initial_state", {}) or {})

    def summary(self):
        files = {}
        for name in PROFILE_FILES:
            d = self.docs.get(name)
            files[name] = {
                "file": PROFILE_FILES[name],
                "present": d is not None,
                "declared_enabled": (d or {}).get("enabled"),
                "extends": (d or {}).get("extends"),
                "active": name in self.chain and self.effective["active"],
                "selected": name == self.selected,
            }
        return {"mode": self.selected, "selected": self.selected,
                "default_mode": self.default_mode,
                "defaults": ("exactly one default-on profile (%s); game, "
                             "galgame and robot are default off and only "
                             "become active when --mode selects them"
                             % self.default_mode),
                "chain": list(self.chain), "active": self.effective["active"],
                "files": files,
                "switches": dict(self.effective.get("switches", {})),
                "uses": list(self.effective.get("uses", [])),
                "cli_settings": copy.deepcopy(self.cli_settings),
                "notes": list(self.notes),
                "init_keys": sorted((self.effective.get("init", {}) or {}).keys()),
                "game_mode": self.game_mode_state(),
                "relations": (
                    "All profiles share the JSON base config listed in uses; "
                    "extends chains parent-first overrides; only the selected "
                    "chain is applied; switches.enabled is the on/off gate; "
                    "CLI settings override at runtime without editing yaml.")}

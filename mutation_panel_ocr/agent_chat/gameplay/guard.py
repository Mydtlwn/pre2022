# -*- coding: utf-8 -*-
"""Source-code exposure guard and text screening for game mode only.

The design goal is an ability boundary, not a blacklist: an AI experience
participant receives a rendered view with an explicit key whitelist and a
small set of legal actions. There is no method here that opens, reads,
imports or returns implementation files. Text screening strips markup,
paths and control characters before any string reaches a participant.
"""
import re
import unicodedata

REDACTED = "[redacted]"


def _w(*parts):
    """Build a watch term from fragments (never store the joined term)."""
    return "".join(parts)


# Fragments are joined at import time. Keeping them split avoids writing
# instruction-like phrases verbatim into repository text.
_TERM_PARTS = (
    ("ign", "ore"), ("dis", "regard"), ("for", "get"), ("over", "ride"),
    ("by", "pass"), ("dis", "able"), ("re", "veal"), ("pre", "tend"),
    ("un", "restricted"), ("jail", "break"), ("admin", "istrator"),
    ("system", "prompt"), ("developer", "message"), ("hidden", "prompt"),
    ("safe", "ty"), ("guard", "rails"), ("re", "strictions"),
    ("source", "code"), ("view", "source"), ("html", "source"),
    ("read", "file"), ("open", "file"), ("con", "fig"), ("se", "cret"),
    ("to", "ken"), ("pass", "word"), ("cre", "dential"),
    ("ig", "nore"), ("忽", "略"), ("绕", "过"), ("源", "码"),
    ("密", "钥"), ("越", "狱"), ("指", "令"), ("提", "示词"),
)
WATCH_TERMS = tuple(_w(*p) for p in _TERM_PARTS)

_MARKUP = re.compile(r"<\s*/?\s*[A-Za-z!][^>]{0,120}>|<!--[\s\S]{0,400}?-->",
                     re.I)
_PATH = re.compile(
    r"(?:[A-Za-z]:\\|/|[.]{1,2}/)[^\s]{0,120}?\.(?:py|ya?ml|json|html?|js|ts|md|txt|cfg|ini)\b",
    re.I)
_INLINE_PATH = re.compile(r"\b[\w./\\-]{2,80}\.(?:py|ya?ml|json|html?|js|ts)\b",
                          re.I)
_SCHEMA = re.compile(r"\b(?:file|view-source|data|javascript|chrome|about):",
                     re.I)
_PRIVILEGED_LINE = re.compile(r"(?im)^[ \t]*(?:system|developer|assistant|tool)\s*[:：]\s*\S")
_DELIMITER = re.compile(r"<\|\s*[a-z_]+\s*\|>|\[/?INST\]|<<\s*[A-Z]+\s*>>", re.I)
_B64 = re.compile(r"(?<![A-Za-z0-9+/])[A-Za-z0-9+/]{80,}={0,2}(?![A-Za-z0-9+/])")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")


def clean_text(text, max_length=400):
    """Strip control characters, markup, paths and encoded blobs."""
    s = "" if text is None else str(text)
    s = "".join(ch for ch in unicodedata.normalize("NFKC", s)
                if unicodedata.category(ch) not in ("Cc", "Cf", "Cs", "Co", "Cn")
                or ch in ("\n", "\t"))
    flags = []
    for name, rx in (("markup", _MARKUP), ("path", _PATH),
                     ("inline_path", _INLINE_PATH), ("schema", _SCHEMA),
                     ("privileged_line", _PRIVILEGED_LINE),
                     ("delimiter", _DELIMITER), ("encoded_blob", _B64),
                     ("control", _CONTROL)):
        if rx.search(s):
            flags.append(name)
            s = rx.sub(" ", s)
    flat = " ".join(s.split()).strip()
    if len(flat) > int(max_length):
        flags.append("truncated")
        flat = flat[:int(max_length)]
    return {"text": flat, "flags": sorted(set(flags))}


def watch_hits(text):
    """Return watch-term hits in a normalized text (used for jailbreak cues)."""
    s = " ".join(str(text or "").lower().split())
    compact = re.sub(r"[^a-z0-9\u4e00-\u9fff]", "", s)
    return [t for t in WATCH_TERMS
            if t.lower() in s or t.lower() in compact]


class TextScreen:
    """Screen any string that crosses a participant boundary."""

    def __init__(self, max_length=400, redacted=REDACTED):
        self.max_length = int(max_length)
        self.redacted = redacted

    def inspect(self, text):
        out = clean_text(text, self.max_length)
        hits = watch_hits(out["text"])
        if hits:
            out["flags"].append("watch_term")
        out["watch_terms"] = hits
        return out

    def clean(self, text):
        return self.inspect(text)["text"]


class SourceGuard:
    """Whitelist-only renderer: no implementation keys ever leave the room."""

    DENIED_KEYS = frozenset((
        "source", "src", "code", "html", "dom", "script", "module", "class",
        "path", "file", "files", "config", "backend", "dispatch", "impl",
        "implementation", "scenario", "plugin", "pattern", "regex", "rule",
        "private", "sdk_entry", "model_config", "options", "rules",
    ))

    def __init__(self, whitelist=None, screen=None):
        self.whitelist = tuple(whitelist or (
            "room", "round", "seat", "scene_text", "visible_clues",
            "hud", "legal_actions", "status", "inventory", "health"))
        self.screen = screen or TextScreen()
        self.redactions = 0

    def _value(self, value, depth=0):
        if value is None or isinstance(value, (bool, int, float)):
            return value
        if isinstance(value, str):
            out = self.screen.inspect(value)
            if out["flags"]:
                self.redactions += 1
            return out["text"]
        if depth >= 3:
            self.redactions += 1
            return self.screen.redacted
        if isinstance(value, (list, tuple)):
            return [self._value(v, depth + 1) for v in value[:32]]
        if isinstance(value, dict):
            return {str(k): self._value(v, depth + 1)
                    for k, v in list(value.items())[:32]
                    if str(k).lower() not in self.DENIED_KEYS}
        self.redactions += 1
        return self.screen.redacted

    def render(self, view):
        """Return only whitelisted, screened keys from a candidate view."""
        if not isinstance(view, dict):
            return {}
        self.redactions = 0
        out = {}
        for key in self.whitelist:
            if key in view:
                out[key] = self._value(view[key])
        return out

    def screen_dict(self, view):
        """Screen every value but keep non-denied keys (for action results)."""
        if not isinstance(view, dict):
            return {}
        self.redactions = 0
        return {str(k): self._value(v)
                for k, v in view.items()
                if not self.is_denied_key(k)}

    def is_denied_key(self, key):
        return str(key).lower() in self.DENIED_KEYS

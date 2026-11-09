#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
json_transform.py -- driven by jsonTConfig.yml; convert JSON to YAML / TOML / JSON, etc.

    python json_transform.py                          # run all rules from the config
    python json_transform.py -n demo --dry-run       # run only "demo", print the plan without writing
    python json_transform.py -i a.json -f yaml,toml  # quick mode, ignore rules
    python json_transform.py -i a.json -f toml -o out/a.toml
    python json_transform.py -c other.yml

Adding a new output format ("etc."):
    1) write a def _render_xxx(obj, defaults) -> str
    2) register it in HANDLERS and give it a default extension in EXTENSIONS
    3) add the extension mapping under the "formats" section of jsonTConfig.yml
"""
from __future__ import annotations

import argparse
import copy
import glob
import json
import math
import re
import sys
from datetime import date, datetime
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("Missing dependency PyYAML. Install it with: pip install pyyaml")

DEFAULT_CONFIG_NAME = "jsonTConfig.yml"

BUILTIN_FORMATS = {
    "yaml": ["yml", "yaml"],
    "toml": ["toml"],
    "json": ["json"],
}

BASE_DEFAULTS = {
    "output_dir": "./output",
    "indent": 2,
    "encoding": "utf-8",
    "overwrite": True,
    "sort_keys": True,
    "toml_array_key": "items",
    "null_policy": "skip",  # skip | empty | error
}

_SKIP = object()
_BARE_KEY = re.compile(r"^[A-Za-z0-9_-]+$")


# ------------------------- TOML writer (zero dependency, self-implemented) -------------------------

def _fmt_key(key):
    key = str(key)
    return key if _BARE_KEY.fullmatch(key) else json.dumps(key, ensure_ascii=False)


def _fmt_val(value, null_policy):
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        if null_policy == "empty":
            return '""'
        raise ValueError("TOML has no null; set null_policy to skip or empty")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if math.isnan(value):
            return "nan"
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        return repr(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, dict):
        parts = []
        for k, v in value.items():
            if v is None and null_policy == "skip":
                continue
            parts.append(f"{_fmt_key(k)} = {_fmt_val(v, null_policy)}")
        return "{ " + ", ".join(parts) + " }"
    if isinstance(value, (list, tuple)):
        # TOML 1.0 allows nested arrays and inline tables inside arrays.
        # (In UShER trees, meta.colorings[].scale is an array of string arrays.)
        parts = []
        for item in value:
            if item is None and null_policy == "skip":
                continue
            parts.append(_fmt_val(item, null_policy))
        return "[" + ", ".join(parts) + "]"
    raise TypeError(f"Unsupported TOML type: {type(value).__name__}")


def _none_guard(value, key, null_policy):
    if value is None:
        if null_policy == "skip":
            return _SKIP
        if null_policy == "empty":
            return ""
        raise ValueError(f"Field {key} is null and cannot be written to TOML (null_policy=error)")
    return value


def _dump_table(table, prefix, lines, null_policy, header=None):
    """header: None emits no header / 'table' -> [a.b] / 'array' -> [[a.b]]"""
    scalars, subtables = [], []
    for key, value in table.items():
        key = str(key)
        value = _none_guard(value, key, null_policy)
        if value is _SKIP:
            continue
        if isinstance(value, dict):
            subtables.append((key, value, "table"))
        elif isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
            subtables.append((key, value, "array"))
        else:
            # Mixed-type arrays are delegated to _fmt_val as inline-table arrays
            # (TOML allows heterogeneous array elements).
            scalars.append((key, value))

    if header and prefix:
        if lines:
            lines.append("")
        path = ".".join(_fmt_key(p) for p in prefix)
        lines.append(f"[[{path}]]" if header == "array" else f"[{path}]")

    for key, value in scalars:
        lines.append(f"{_fmt_key(key)} = {_fmt_val(value, null_policy)}")

    for key, value, kind in subtables:
        path = prefix + [key]
        if kind == "table":
            _dump_table(value, path, lines, null_policy, header="table")
        else:
            for item in value:
                _dump_table(item, path, lines, null_policy, header="array")


def dump_toml(obj, array_key="items", null_policy="skip"):
    if not isinstance(obj, dict):
        obj = {array_key: obj}
    lines = []
    _dump_table(obj, [], lines, null_policy, header=None)
    return "\n".join(lines).rstrip() + "\n"


# ------------------------- Renderer registry (extension point) -------------------------

def _render_yaml(obj, d):
    return yaml.safe_dump(obj, allow_unicode=True, sort_keys=False,
                          indent=d["indent"], default_flow_style=False)


def _render_toml(obj, d):
    return dump_toml(obj, d["toml_array_key"], d["null_policy"])


def _render_json(obj, d):
    return json.dumps(obj, ensure_ascii=False, indent=d["indent"]) + "\n"


HANDLERS = {
    "yaml": _render_yaml,
    "toml": _render_toml,
    "json": _render_json,
}

EXTENSIONS = {"yaml": "yml", "toml": "toml", "json": "json"}


# ------------------------- Config / paths / field transforms -------------------------

def load_config(path):
    p = Path(path)
    if not p.exists():
        return None, p.parent.resolve()
    with p.open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    return cfg, p.parent.resolve()


def _sort_deep(obj):
    if isinstance(obj, dict):
        return {k: _sort_deep(obj[k]) for k in sorted(obj)}
    if isinstance(obj, list):
        return [_sort_deep(x) for x in obj]
    return obj


def _locate(obj, dotted):
    parts = str(dotted).split(".")
    cur = obj
    for p in parts[:-1]:
        if not isinstance(cur, dict) or p not in cur:
            return None, None
        cur = cur[p]
    return cur, parts[-1]


def apply_transform(obj, transform, sort_keys=True):
    obj = copy.deepcopy(obj)
    if isinstance(obj, dict):
        pick = transform.get("pick") or []
        if pick:
            keep = set(map(str, pick))
            obj = {k: v for k, v in obj.items() if k in keep}
        for dotted in (transform.get("drop") or []):
            parent, key = _locate(obj, dotted)
            if isinstance(parent, dict):
                parent.pop(key, None)
        for src, dst in (transform.get("rename") or {}).items():
            parent, key = _locate(obj, src)
            if isinstance(parent, dict) and key in parent:
                parent[str(dst)] = parent.pop(key)
    return _sort_deep(obj) if sort_keys else obj


def expand_inputs(spec):
    if isinstance(spec, (list, tuple)):
        result = []
        for s in spec:
            result.extend(expand_inputs(s))
        return result
    text = str(spec)
    hits = sorted(glob.glob(text))
    if not hits:
        if any(c in text for c in "*?["):
            print(f"[warn] glob matched nothing: {text}", file=sys.stderr)
        return [Path(text)]
    return [Path(h) for h in hits]


def resolve(base, text):
    p = Path(text)
    return p if p.is_absolute() else (base / p)


def render_path(template, inp, base, out_base):
    text = (str(template)
            .replace("{{stem}}", inp.stem)
            .replace("{{name}}", inp.name)
            .replace("{{dir}}", str(inp.parent)))
    p = Path(text)
    if p.is_absolute():
        return p
    # A template containing a directory (e.g. ./output/x.yml) is resolved against
    # the config dir; a bare filename goes into output_dir.
    return (base / p) if len(p.parts) > 1 else (out_base / p)


def infer_format(path, fmt_map):
    if not path:
        return None
    return fmt_map.get(Path(path).suffix.lower().lstrip("."))


def build_jobs(cfg, base, args, fmt_map, defaults):
    global_transform = (cfg.get("transform") or {})
    jobs = []

    # Quick mode: -i overrides rules
    if args.input:
        inputs = []
        for s in args.input:
            inputs.extend(expand_inputs(s))
        inputs = [resolve(base, str(p)) for p in inputs]
        formats = [x.strip().lower() for x in (args.format or "yaml").split(",") if x.strip()]
        out_base = resolve(base, defaults["output_dir"])
        for f in formats:
            if f not in HANDLERS:
                raise ValueError(f"Unknown format {f}; available: {', '.join(HANDLERS)}")
        for inp in inputs:
            outs = []
            for f in formats:
                if args.out and len(formats) == 1 and len(inputs) == 1:
                    target = resolve(base, args.out)
                else:
                    target = out_base / f"{inp.stem}.{EXTENSIONS[f]}"
                outs.append((f, target))
            jobs.append((inp, outs, global_transform, defaults))
        return jobs

    for rule in (cfg.get("rules") or []):
        if args.name and rule.get("name") != args.name:
            continue
        rdefaults = {**defaults, **(rule.get("defaults") or {})}
        transform = {**global_transform, **(rule.get("transform") or {})}
        out_base = resolve(base, rdefaults["output_dir"])

        declared = rule.get("outputs")
        if declared is None and rule.get("formats"):
            declared = [{"format": f, "path": f"{{{{stem}}}}.{EXTENSIONS.get(f, f)}"}
                        for f in rule["formats"]]

        for inp_raw in expand_inputs(rule["input"]):
            inp = resolve(base, str(inp_raw))
            outs = []
            for o in (declared or [{"format": "yaml"}]):
                fmt = (o.get("format") or infer_format(o.get("path"), fmt_map) or "yaml").lower()
                if fmt not in HANDLERS:
                    raise ValueError(f"Rule {rule.get('name')} contains unknown format {fmt}; available: {', '.join(HANDLERS)}")
                tpl = o.get("path") or f"{{{{stem}}}}.{EXTENSIONS[fmt]}"
                outs.append((fmt, render_path(tpl, inp, base, out_base)))
            jobs.append((inp, outs, transform, rdefaults))
    return jobs


def dedupe_targets(jobs):
    """When several inputs share one output path (glob + hard-coded filename), append the input stem to avoid overwrites."""
    seen = {}
    for inp, outs, _, _ in jobs:
        for _, target in outs:
            seen.setdefault(str(target), []).append(inp)
    conflicted = {k for k, v in seen.items() if len(v) > 1}
    if not conflicted:
        return jobs
    print(f"[info] {len(conflicted)} output path(s) are shared by multiple inputs; input stems appended to avoid overwrites:")
    fixed = []
    for inp, outs, transform, d in jobs:
        new_outs = []
        for fmt, target in outs:
            if str(target) in conflicted:
                target = target.with_name(f"{target.stem}_{inp.stem}{target.suffix}")
            new_outs.append((fmt, target))
        fixed.append((inp, new_outs, transform, d))
    return fixed


def run(jobs, args):
    written, errors = 0, []
    for inp, outs, transform, d in jobs:
        if not inp.exists():
            errors.append(f"Input not found: {inp}")
            continue
        try:
            with inp.open("r", encoding=d["encoding"]) as f:
                raw = json.load(f)
        except Exception as e:
            errors.append(f"Failed to parse JSON {inp}: {e}")
            continue
        obj = apply_transform(raw, transform, d.get("sort_keys", True))
        for fmt, target in outs:
            try:
                text = HANDLERS[fmt](obj, d)
            except Exception as e:
                errors.append(f"Failed to render {fmt} ({inp.name}): {e}")
                continue
            if args.dry_run:
                print(f"[dry-run] {inp.name} -> {fmt} -> {target}  ({len(text)} chars)")
                continue
            if target.exists() and not d.get("overwrite", True):
                print(f"[skip] already exists: {target}")
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding=d["encoding"])
            print(f"[OK] {inp.name} -> {target}  ({fmt}, {len(text)} chars)")
            written += 1

    print(f"\nDone: {written} file(s), {len(errors)} error(s)")
    for e in errors:
        print(f"  [error] {e}", file=sys.stderr)
    return 1 if errors else 0


def main():
    ap = argparse.ArgumentParser(description="Convert JSON to YAML/TOML/etc. according to jsonTConfig.yml")
    ap.add_argument("-c", "--config", default=DEFAULT_CONFIG_NAME, help="Path to the config file")
    ap.add_argument("-i", "--input", nargs="+", help="Quick mode: input JSON file(s), glob supported")
    ap.add_argument("-f", "--format", help="Quick mode: comma-separated formats, e.g. yaml,toml")
    ap.add_argument("-o", "--out", help="Quick mode: output path when a single format and a single input are given")
    ap.add_argument("-n", "--name", help="Run only the rule with this name")
    ap.add_argument("--dry-run", action="store_true", help="Print the plan without writing files")
    args = ap.parse_args()

    cfg, base = load_config(args.config)
    if cfg is None and not args.input:
        sys.exit(f"Config file {args.config} not found; or use -i for quick mode")
    cfg = cfg or {}
    defaults = {**BASE_DEFAULTS, **(cfg.get("defaults") or {})}

    fmt_map = {}
    for fmt, exts in {**BUILTIN_FORMATS, **(cfg.get("formats") or {})}.items():
        for ext in exts:
            fmt_map[str(ext).lower().lstrip(".")] = fmt.lower()

    try:
        jobs = dedupe_targets(build_jobs(cfg, base, args, fmt_map, defaults))
    except Exception as e:
        sys.exit(f"Config error: {e}")
    if not jobs:
        sys.exit("No conversion jobs matched (check rules / --name / glob)")

    print(f"Config: {Path(args.config).name} | {len(jobs)} job(s) | formats: {', '.join(HANDLERS)}")
    return run(jobs, args)


if __name__ == "__main__":
    sys.exit(main())

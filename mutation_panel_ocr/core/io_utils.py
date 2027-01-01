# -*- coding: utf-8 -*-
"""Reference loading and structured output."""
import json
import os
import re


def load_reference(path):
    seq = "".join(l.strip() for l in open(path, encoding="utf-8")
                  if not l.startswith(">"))
    return seq.upper()


def list_images(path):
    if os.path.isfile(path):
        return [path]
    return sorted(os.path.join(path, f) for f in os.listdir(path)
                  if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))


def segment_s_changes(text):
    """Locate the ``S Changes (N):`` block and return (declared, segment)."""
    m = re.search(r"S\s*Changes\s*\(?\s*(\d+)\s*\)?\s*:?(.*)", text,
                  re.I | re.S)
    if not m:
        # cropped variants often contain only the token block, no heading
        return None, text[:8000]
    return int(m.group(1)), m.group(2)[:8000]


def segment_nt_changes(text):
    m = re.search(r"(?:Nt|Nucleotide)\s*Changes\s*\(?\s*(\d+)\s*\)?\s*:?(.*)",
                  text, re.I | re.S)
    if not m:
        return None, text[:12000]
    return int(m.group(1)), m.group(2)[:12000]


def dump(obj, path):
    if path in (None, "", "-"):
        print(json.dumps(obj, ensure_ascii=False, indent=1))
    else:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)

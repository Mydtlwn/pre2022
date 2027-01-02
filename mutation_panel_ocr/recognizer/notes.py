# -*- coding: utf-8 -*-
"""Versioned user-supplied OCR identification notes (v1, 1.7.0).

The first note set is ``knowledge/ocr_notes_v1.json``.  It is *data*: a later
note set can be dropped in as ``ocr_notes_v2.json`` and selected with
``--notes-version v2`` without changing this module.  Three v1 rules:

1. The 19000-19999 genomic region has very few mutations. If a token there
   cannot be identified precisely, record the recognizer's own reading as-is
   (no correctness enforcement). Implemented as a labelled passthrough sighting.
2. C->T is the most common substitution. With one confirmed direct C->T
   reading in the same panel, an unidentifiable substitution is preferably
   treated as C->T. Implemented as a labelled, low-weight fallback sighting.
3. In reversion mutations, reverting to T is about 4/7 of cases; the remaining
   3/7 is shared by the other alternatives. Exposed to the analyzer as a
   soft evidence layer (analyzer/notes_v1.py).

Only the nt family can create sightings here: aa decoding and the benchmark
path stay byte-for-byte equivalent to 1.6.1. Every new sighting is explicitly
labelled in provenance, reported in notes_info, and kept below the consensus
pool threshold; the declared count is never a padding target.
"""
import json
import os
import re

from core.grammar import parse_position

from .base import Observation
from .nt_format import split_raw

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE_DIR = os.path.join(HERE, "knowledge")
NT_TOKEN = re.compile(r"^([ACGT])(\d+)([ACGT])$")
BASES = frozenset("ACGT")
CHUNK = re.compile(r"[\s,;:()\[\]{}]+")
REV_HEADING = re.compile(r"\bReversions\s+to\s+root\b", re.I)
REV_STOP = re.compile(r"\b(?:Gaps?\s*\(|Codons\s*\(|S\s+Changes|ORF\s*\w*\s+Changes)",
                      re.I)
SHAPE = re.compile(r"^([A-Za-z])(\d{1,5})([A-Za-z?])$")
POOL_THRESHOLD = 1.0


def available_versions(knowledge_dir=None):
    d = os.path.abspath(knowledge_dir or KNOWLEDGE_DIR)
    out = []
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            m = re.match(r"^ocr_notes_(v[0-9A-Za-z_.-]+)\.json$", fn)
            if m:
                out.append(m.group(1))
    return out


def _norm(raw):
    return str(raw or "").strip().strip(".,;:()[]{}\"'").upper()


class RecognitionNotes:
    """Load one notes version and apply its rules inside stage 1."""

    def __init__(self, version="v1", weight=1.0, enabled=True,
                 knowledge_dir=None):
        self.version = str(version or "v1")
        self.weight = float(weight)
        self.enabled = bool(enabled) and self.weight > 0
        self.knowledge_dir = os.path.abspath(knowledge_dir or KNOWLEDGE_DIR)
        self.path = os.path.join(self.knowledge_dir,
                                 "ocr_notes_%s.json" % self.version)
        with open(self.path, encoding="utf-8") as f:
            self.doc = json.load(f)
        self.rules = self.doc.get("rules", {})
        s = self.rules.get("sparse_region", {})
        self.sparse_start = int(s.get("start", 19000))
        self.sparse_end = int(s.get("end", 19999))
        a = self.rules.get("ambiguous_substitution", {})
        self.ct_weight = float(a.get("candidate_weight", 0.6)) * self.weight
        self.anchor_rule = a.get("anchor", "one_direct_ct_reading")
        r = self.rules.get("reversion_alt_distribution", {})
        self.to_T = float(r.get("to_T", 4.0 / 7.0))
        self.other_share = float(r.get("other_share", 3.0 / 7.0))

    # ---------- rule queries ----------
    def in_sparse_region(self, pos):
        return self.sparse_start <= int(pos) <= self.sparse_end

    @staticmethod
    def reversion_raws(text):
        """Token-shaped strings in the 'Reversions to root' footer block."""
        m = REV_HEADING.search(text or "")
        if not m:
            return []
        tail = text[m.end():]
        stop = REV_STOP.search(tail)
        if stop:
            tail = tail[:stop.start()]
        return [_norm(x) for x in CHUNK.split(tail) if _norm(x)]

    def summary(self):
        return {"version": self.version, "enabled": self.enabled,
                "path": self.path,
                "available_versions": available_versions(self.knowledge_dir),
                "source_doc": self.doc.get("source_doc"),
                "weight": self.weight,
                "sparse_region": [self.sparse_start, self.sparse_end],
                "dominant_substitution": self.rules.get(
                    "ambiguous_substitution", {}).get("dominant"),
                "anchor": self.anchor_rule,
                "reversion_to_T": self.to_T,
                "reversion_fraction_text": self.rules.get(
                    "reversion_alt_distribution", {}).get("fraction_text"),
                "rules": sorted(self.rules)}

    # ---------- stage-1 application ----------
    def _text_chunks(self, rec):
        raws = set()
        for text in rec.texts.values():
            for x in CHUNK.split(text or ""):
                n = _norm(x)
                if n:
                    raws.add(n)
        return raws

    def _add(self, rec, token, raw, kind, weight, report, key):
        """Append one labelled sighting and keep votes/vote_table in sync."""
        rec.observations.append(Observation(
            token=token, weight=weight, source="notes_" + self.version,
            raw=raw, kind=kind, family="nt"))
        rec.provenance[token] = (raw, kind)
        rec.votes[token] = rec.vote_table()[token]
        report[key].append({"token": token, "raw": raw,
                            "weight": round(weight, 4), "kind": kind})

    def apply(self, rec, genome, segment_fn=None):
        """Observe note-relevant structure; return an explainable report."""
        report = {
            "version": self.version, "enabled": self.enabled,
            "weight": self.weight, "path": self.path,
            "source_doc": self.doc.get("source_doc"),
            "family": None,
            "sparse_region": [self.sparse_start, self.sparse_end],
            "anchor_rule": self.anchor_rule,
            "anchor_present": False,
            "passthrough": [], "ct_fallback": [],
            "reversion_sightings": [],
            "sparse_tokens": [], "reversion_raws": [],
            "reversion_tokens": [],
            "correctness_checked": True,
        }
        if not self.enabled:
            rec.notes_info = report
            return report
        raws = self._text_chunks(rec)
        rev_raws = set()
        for text in rec.texts.values():
            rev_raws.update(self.reversion_raws(text))
        report["reversion_raws"] = sorted(rev_raws)[:40]
        rev_tokens = set()
        for o in rec.observations:
            if _norm(o.raw) in rev_raws:
                rev_tokens.add(o.token)
        report["reversion_tokens"] = sorted(rev_tokens)[:40]

        # Attach hints to existing sightings; never re-weight them.
        for o in rec.observations:
            try:
                pos = parse_position(o.token)
            except Exception:
                pos = None
            meta = dict(o.meta or {})
            if pos is not None and self.in_sparse_region(pos):
                meta["notes_sparse_region"] = True
                if pos not in report["sparse_tokens"]:
                    report["sparse_tokens"].append(pos)
            if _norm(o.raw) in rev_raws:
                meta["notes_reversion"] = True
            o.meta = meta

        # Only the nt family may create labelled sightings.
        fam = rec.observations[0].family if rec.observations else "aa"
        report["family"] = fam
        if fam != "nt":
            rec.notes_info = report
            return report

        # Rule 2 anchor: one direct, confirmed C->T reading in this panel.
        anchor = any(
            o.kind == "direct" and NT_TOKEN.match(o.token)
            and o.token[0] == "C" and o.token[-1] == "T"
            for o in rec.observations)
        report["anchor_present"] = anchor
        existing_raws = {_norm(o.raw) for o in rec.observations}
        existing = set(rec.votes)
        w = min(self.ct_weight, 0.99)      # below consensus-pool threshold
        # Rule 3: the "Reversions to root" footer is outside the Nt Changes
        # segment, so its token-shaped readings otherwise never reach the
        # analyzer. Add them as labelled, low-weight sightings; the analyzer
        # layer applies the ~4/7 T share to their alternates.
        for raw in sorted(rev_raws):
            m = NT_TOKEN.match(raw)
            if not m or m.group(1) == m.group(3) or raw in existing:
                continue
            self._add(rec, raw, raw, "notes_v1_reversion", w,
                      report, "reversion_sightings")
            if raw not in report["reversion_tokens"]:
                report["reversion_tokens"].append(raw)
            existing.add(raw)
        report["reversion_tokens"] = sorted(set(report["reversion_tokens"]))[:40]
        for raw in sorted(raws):
            m = SHAPE.match(raw)
            if not m:
                continue
            _left, digits, right = m.group(1).upper(), m.group(2), m.group(3).upper()
            pos = int(digits)
            if not (1 <= pos <= len(genome)):
                continue
            ref = genome[pos - 1]
            unresolved = right not in BASES or right == ref
            # Rule 1: sparse region, unresolved -> record the recognizer's
            # own reading without enforcing correctness.
            if (self.in_sparse_region(pos) and raw not in existing_raws
                    and raw not in existing):
                token = _norm(raw)
                self._add(rec, token, raw, "notes_v1_passthrough", w,
                          report, "passthrough")
                report["correctness_checked"] = False
                existing.add(token)
            # Rule 2: prefer C->T for an unidentifiable substitution.
            elif (anchor and unresolved and ref == "C" and right in "TCAG?"
                  and raw not in existing_raws):
                token = "C%dT" % pos
                if token not in existing:
                    self._add(rec, token, raw, "notes_v1_ct_fallback", w,
                              report, "ct_fallback")
                    existing.add(token)
        rec.notes_info = report
        # Hand the note digest to stage 2 through the existing format_info
        # channel, so the analyzer sees it without a new context field.
        fi = getattr(rec, "format_info", None)
        if isinstance(fi, dict):
            fi["notes_" + self.version] = {
                "version": self.version,
                "enabled": True,
                "sparse_region": [self.sparse_start, self.sparse_end],
                "passthrough_tokens": [x["token"] for x in report["passthrough"]],
                "ct_fallback_tokens": [x["token"] for x in report["ct_fallback"]],
                "reversion_tokens": report["reversion_tokens"],
                "reversion_raws": report["reversion_raws"],
                "anchor_present": anchor,
                "to_T": self.to_T,
                "other_share": self.other_share,
                "correctness_checked": report["correctness_checked"],
            }
        return report

# -*- coding: utf-8 -*-
"""Optional stage-2 layer for the v1 OCR identification notes (1.7.0).

Only active when the recognizer hands over a ``notes_v1`` digest in
``format_info``; with no notes the analyzer set is unchanged.  Evidence here
is soft: hard site validity is still evaluated by the site layers, and only
the labelled sparse-region passthrough sightings are allowed past a site hard
rejection by the voter.  T-targeting reversions get the 4/7 share stated in
the first note set; the other three alternatives share 3/7 evenly.
"""
from .base import Analyzer, Evidence


class NotesV1Analyzer(Analyzer):
    name = "notes_v1"
    layer = "notes_v1"
    weight = 1.0

    PASSTHROUGH = 3.0
    CT_FALLBACK = 1.0
    REVERSION_SCALE = 2.0

    def analyze(self, token, ctx):
        info = (ctx.format_info or {}).get("notes_v1") or {}
        if not info or not info.get("enabled"):
            return [], {}
        ev, facts = [], {}
        passthrough = set(info.get("passthrough_tokens") or [])
        ct = set(info.get("ct_fallback_tokens") or [])
        if token in passthrough or ctx.evidence_kind == "notes_v1_passthrough":
            facts["notes_v1_policy"] = "passthrough_when_unresolved"
            facts["correctness_checked"] = False
            ev.append(Evidence(
                self.layer, self.PASSTHROUGH,
                "sparse 19000-19999 region: record the recognizer reading "
                "as-is, without correctness enforcement"))
        elif token in ct or ctx.evidence_kind == "notes_v1_ct_fallback":
            facts["notes_v1_policy"] = "ambiguous_substitution_as_CtoT"
            ev.append(Evidence(
                self.layer, self.CT_FALLBACK,
                "with one confirmed direct C->T reading, an unidentifiable "
                "substitution is preferably C->T"))
        reversion_tokens = set(info.get("reversion_tokens") or [])
        if token in reversion_tokens:
            alt = token[-1] if token else ""
            share = (info.get("to_T", 4.0 / 7.0) if alt == "T"
                     else info.get("other_share", 3.0 / 7.0) / 3.0)
            facts["reversion_alt_share"] = round(share, 4)
            facts["notes_v1_policy"] = "reversion_alt_distribution"
            ev.append(Evidence(
                self.layer, self.REVERSION_SCALE * share,
                "reversion alt T is about 4/7; other bases share 3/7"))
        return ev, facts

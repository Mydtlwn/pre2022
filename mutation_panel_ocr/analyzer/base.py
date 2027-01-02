# -*- coding: utf-8 -*-
"""Analyzer layer: contracts, context and layered evaluation.

Stage 2 ANSWERS QUESTIONS about a candidate: is the site valid, is the
native/alternate residue transition plausible, does it create or destroy a
glycosylation motif, does it change charge or other physicochemical
properties?  Each analyzer returns small, named evidence items.  Nothing is
deleted silently: a hard rejection is explicit and its reason is kept.
"""
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Evidence:
    layer: str
    score: float
    reason: str
    hard_reject: bool = False


@dataclass
class AnalysisContext:
    genome: str = ""
    spike_ref: str = ""
    family: str = "aa"
    own_nt: set = field(default_factory=set)
    pool: dict = field(default_factory=dict)
    position_prior: dict = field(default_factory=dict)
    declared: int = None
    vote: float = 0.0
    raw: str = ""
    evidence_kind: str = ""
    # Same-site candidate peers as (token, literal_ocr_string, evidence_kind).
    # Filled by the layered voter so an analyzer can compare competing
    # alternate residues at one site without breaking the stage contract.
    site_peers: tuple = ()
    # Stage-1 nucleotide format observations handed to stage 2 (1.5.0).
    format_info: dict = field(default_factory=dict)


@dataclass
class AnalysisReport:
    token: str
    score: float
    evidence: List[Evidence]
    facts: Dict[str, object]
    rejected: bool

    def as_dict(self):
        return {
            "token": self.token,
            "score": round(self.score, 3),
            "rejected": self.rejected,
            "facts": self.facts,
            "evidence": [{"layer": e.layer, "score": round(e.score, 3),
                          "reason": e.reason,
                          "hard_reject": e.hard_reject}
                         for e in self.evidence],
        }


class Analyzer:
    """Interface for one analysis layer."""
    name = "base"
    layer = "base"
    weight = 1.0

    def analyze(self, token, ctx):
        """Return (evidence_list, facts_dict)."""
        raise NotImplementedError


class LayeredAnalyzer:
    """Ordered multi-layer analyzer."""

    def __init__(self, analyzers=None):
        self.analyzers = list(analyzers or [])

    def add(self, analyzer):
        self.analyzers.append(analyzer)
        return self

    @property
    def layers(self):
        return [a.layer for a in self.analyzers]

    def evaluate(self, token, ctx):
        total = 0.0
        ev, facts = [], {}
        rejected = False
        for a in self.analyzers:
            e, f = a.analyze(token, ctx)
            ev.extend(e)
            facts.update(f)
            for item in e:
                total += a.weight * item.score
                if item.hard_reject:
                    rejected = True
        return AnalysisReport(token=token, score=total, evidence=ev,
                              facts=facts, rejected=rejected)

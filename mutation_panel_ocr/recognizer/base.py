# -*- coding: utf-8 -*-
"""Recognizer layer: data contracts shared by all recognition backends.

Stage 1 of the pipeline OBSERVES and re-ranks its own sightings with
crawled domain regularities (nucleotide substitution spectrum, recurrent
spike mutations).  It never decides whether a token is biologically
plausible; that is the analyzer layer's job.  Priors only re-weight existing
candidates, so a new OCR engine can be added without touching any analysis rule.
"""
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Observation:
    """One candidate token sighting."""
    token: str
    weight: float
    source: str                 # variant / psm that produced it
    raw: str = ""               # literal OCR string it came from
    kind: str = "direct"        # direct | fuzzy | flow
    family: str = "aa"          # aa | nt
    meta: Dict = field(default_factory=dict)   # stage-1 format hints


@dataclass
class Recognition:
    """Output of the recognizer stage for one image."""
    key: str
    texts: Dict[str, str] = field(default_factory=dict)
    observations: List[Observation] = field(default_factory=list)
    declared: int = None
    variant_count: int = 0
    votes: Dict[str, float] = field(default_factory=dict)
    provenance: Dict[str, tuple] = field(default_factory=dict)
    prior_info: Dict = field(default_factory=dict)
    format_info: Dict = field(default_factory=dict)
    handed_to_analyzer: bool = False

    def vote_table(self):
        """Token -> summed per-variant weight (one vote per variant)."""
        out = {}
        for o in self.observations:
            # per source, keep the strongest sighting of a token
            k = (o.source, o.token)
            out[k] = max(out.get(k, 0.0), o.weight)
        summed = {}
        for (_src, tok), w in out.items():
            summed[tok] = summed.get(tok, 0.0) + w
        return summed


class Recognizer:
    """Interface for a recognition backend."""
    name = "base"

    def recognize(self, image, **kwargs):
        raise NotImplementedError

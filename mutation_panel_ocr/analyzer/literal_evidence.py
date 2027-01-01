# -*- coding: utf-8 -*-
"""Layer 4a: literal OCR evidence (recognizer -> analyzer channel).

Before 1.2.2 the recognizer produced Observations with ``raw`` and ``kind``
fields that were never filled, and ``AnalysisContext.raw`` was never set, so
the OCR-confusion check in the residue-transition layer could never fire.
This layer makes the provenance explicit and reportable: every candidate now
carries WHY it exists (a literal reference-valid reading, a fuzzy confusion
correction, a glued-token reconstruction, or a flow-scan sighting).

Scores are deliberately small: they annotate and mildly rank evidence, they
do not override the vote. Selection stays with the layered voter.
"""
from .base import Analyzer, Evidence

_KIND_SCORE = {
    "direct": 0.4,          # exact token with correct reference residue/base
    "fuzzy": 0.0,           # confusion-table correction of an illegal token
    "reconstruction": -0.2, # second-pass string rescue
    "flow": -0.2,           # glued-token character-stream reconstruction
}


class LiteralEvidenceAnalyzer(Analyzer):
    name = "literal_evidence"
    layer = "literal_evidence"
    weight = 0.5

    def analyze(self, token, ctx):
        kind = getattr(ctx, "evidence_kind", "") or "unknown"
        raw = getattr(ctx, "raw", "") or ""
        facts = {"evidence_kind": kind, "literal_ocr_string": raw}
        score = _KIND_SCORE.get(kind, 0.0)
        return ([Evidence(self.layer, score,
                          f"candidate originated as {kind} evidence"
                          + (f" from '{raw}'" if raw else ""))], facts)

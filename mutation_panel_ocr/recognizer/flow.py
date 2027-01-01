# -*- coding: utf-8 -*-
"""Glued-token recognizer.

On dark TA.1-style panels the OCR engine merges several mutations into one
string.  This recognizer emits the *sightings* recovered by the flow scan;
whether they are used is decided later by the voting layer (adaptively), so
the recognizer itself stays purely observational.
"""
from core import io_utils, layout

from .base import Observation


class FlowRecognizer:
    name = "glued_token_flow"

    def __init__(self, spike_ref, segment_fn=None, pos_prior=None):
        self.spike_ref = spike_ref
        self.segment_fn = segment_fn
        self.pos_prior = pos_prior

    def observations(self, recognition):
        """Return flow-scan sightings for each OCR text of a Recognition."""
        out = []
        for source, text in recognition.texts.items():
            cands = layout.flow_candidates(
                text, self.spike_ref, pos_prior=self.pos_prior,
                segment_fn=self.segment_fn)
            for tok, w in cands.items():
                out.append(Observation(token=tok, weight=w, source=source,
                                       raw="", kind="flow", family="aa"))
        return out

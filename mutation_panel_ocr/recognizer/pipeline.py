# -*- coding: utf-8 -*-
"""Recognizer orchestration: image -> Recognition with candidate sightings.

The candidate-generation grammar lives in `core.grammar`; this module wires
it into the layered architecture, decides when the glued-token rescue is
needed (a structural decision), and applies the crawled mutation-regularity
priors to the sighting weights (1.4.0).  Priors never add or remove tokens.
"""
import functools

from core import consensus, grammar, io_utils, layout

from .base import Observation
from .flow import FlowRecognizer
from .nt_format import NucleotideFormatRecognizer
from .priors import MutationPriors
from .notes import RecognitionNotes
from .variants import VariantRecognizer


class RecognizerPipeline:
    """Stage 1. Produces Recognitions; never judges biological plausibility."""

    def __init__(self, genome, spike_ref, family="aa",
                 backend="tesseract", box=None, whitelist=False,
                 segment_fn=None, decoder="v2", position_prior=None,
                 psms=(6, 4), flow_weight=0.5, priors=None,
                 priors_dir=None, spectrum_weight=1.0,
                 convergent_weight=1.0, min_support=0.5,
                 nt_format=True, pathogen=None, notes=True,
                 notes_version="v1", notes_weight=1.0, notes_dir=None,
                 notes_obj=None):
        self.genome = genome
        self.spike_ref = spike_ref
        self.pathogen = pathogen
        self.family = family
        self.segment_fn = segment_fn or (
            io_utils.segment_s_changes if family == "aa"
            else io_utils.segment_nt_changes)
        self.variants = VariantRecognizer(box=box, psms=psms,
                                         backend=backend,
                                         whitelist=whitelist)
        self.flow = (FlowRecognizer(spike_ref, self.segment_fn, position_prior)
                     if family == "aa" and decoder == "v2" else None)
        self.flow_weight = flow_weight
        self.priors = priors if priors is not None else MutationPriors(
            knowledge_dir=priors_dir, spectrum_weight=spectrum_weight,
            convergent_weight=convergent_weight)
        self.min_support = min_support
        self.notes = (notes_obj if notes_obj is not None else
                      RecognitionNotes(version=notes_version,
                                       weight=notes_weight, enabled=notes,
                                       knowledge_dir=notes_dir))
        if family == "nt" and nt_format:
            if pathogen is not None:
                if hasattr(pathogen, "ensure_usable"):
                    pathogen.ensure_usable()
                self.nt_format = NucleotideFormatRecognizer.from_pathogen(
                    pathogen, genome_length=len(genome))
            else:
                self.nt_format = NucleotideFormatRecognizer(
                    genome_length=len(genome))
        else:
            self.nt_format = None
        # NOTE: a conditional expression inside a lambda body silently
        # returned a *function* for the nt family (1.4.0 bug); explicit
        # partials bind the reference once and behave the same for both.
        self.candidate_fn = (
            functools.partial(grammar.aa_candidates, spike_ref=spike_ref)
            if family == "aa" else
            functools.partial(grammar.nt_candidates, genome=genome))

    def recognize_image(self, path):
        from PIL import Image
        import os
        key = os.path.basename(path)
        rec = self.variants.recognize(
            Image.open(path), key=key, segment_fn=self.segment_fn)
        rec.observations = self._candidates(rec)
        return rec

    def recognize_texts(self, key, texts, declared=None):
        """Offline entry point used by benchmarks and unit tests."""
        from .base import Recognition
        rec = Recognition(key=key, texts=texts, declared=declared,
                          variant_count=len(texts))
        rec.observations = self._candidates(rec)
        return rec

    def _candidates(self, rec):
        # provenance carries the literal OCR string and the evidence kind
        # (direct / fuzzy / reconstruction / flow) from the recognizer to
        # the analyzer.  Before 1.2.2 this channel was declared but never
        # filled, so the OCR-confusion evidence in the residue-transition
        # layer could never fire.
        prov = {}
        base, decl = consensus.candidates_from_variants(
            rec.texts, self.candidate_fn, self.segment_fn,
            declared=rec.declared, family=self.family,
            genome=self.genome, spike_ref=self.spike_ref,
            flow_weight=self.flow_weight, provenance=prov)
        if decl is not None:
            rec.declared = decl
        obs = [Observation(token=t, weight=w, source="aggregate",
                           raw=prov.get(t, ("", "reconstruction"))[0],
                           kind=prov.get(t, ("", "reconstruction"))[1],
                           family=self.family)
               for t, w in base.items()]
        rec.votes = dict(base)
        rec.provenance = dict(prov)
        rec.observations = obs
        # Adaptive glued-token rescue: only when the conventional reader
        # finds far fewer directly legal tokens than the panel declares.
        direct = sum(1 for _t, c in base.items() if c >= 2.0)
        if (self.flow is not None and self.family == "aa"
                and rec.declared and direct < 0.5 * rec.declared):
            flow_votes, _ = consensus.candidates_from_variants(
                rec.texts, self.candidate_fn, self.segment_fn,
                declared=rec.declared, family=self.family,
                genome=self.genome, spike_ref=self.spike_ref,
                flow_fn=lambda text: layout.flow_candidates(
                    text, self.spike_ref, segment_fn=self.segment_fn),
                flow_weight=self.flow_weight, provenance=prov)
            rec.votes = dict(flow_votes)
            rec.provenance = dict(prov)
            # Rebuild observations from the rescanned vote table so that
            # rec.vote_table() matches rec.votes before priors run.  The
            # previous incremental append could keep stale aggregate weights
            # and duplicate/miss flow-rescue sightings.
            obs = []
            for t, w in flow_votes.items():
                raw, kind = prov.get(t, ("", "flow"))
                obs.append(Observation(
                    token=t, weight=w,
                    source="flow" if kind == "flow" else "aggregate",
                    raw=raw, kind=kind, family="aa"))
            rec.observations = obs
        # 1.4.0: crawled nucleotide-spectrum and convergence regularities
        # re-rank EXISTING sightings only; no candidate is added or removed.
        self.priors.apply(rec, self.genome, self.spike_ref, self.family,
                          min_support=self.min_support)
        # 1.5.0: the nucleotide format observer runs last in stage 1 and
        # hands its format_info to the analyzer (analysis context).
        if self.nt_format is not None:
            self.nt_format.apply(rec, segment_fn=self.segment_fn)
        # 1.7.0: versioned user identification notes (v1 = first version).
        # Runs last in stage 1 so its digest is attached to format_info and
        # handed to the analyzer through the existing channel.
        self.notes.apply(rec, self.genome, segment_fn=self.segment_fn)
        return rec.observations

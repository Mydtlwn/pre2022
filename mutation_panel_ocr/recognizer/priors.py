# -*- coding: utf-8 -*-
"""Recognizer priors built from crawled mutation regularities (1.4.0).

Two open, citable knowledge files live in ``recognizer/knowledge/``:

* ``nt_mutation_spectrum.json`` - relative rates of the 12 nucleotide
  substitutions, from jbloomlab/SARS2-mut-fitness (4-fold degenerate
  synonymous sites, medians across 24 Nextstrain clades).
* ``convergent_aa_mutations.json`` - recurrent / convergent spike amino-acid
  changes, from pango-designation lineage_notes.txt (distinct lineage-note
  lines), lineage-proposals ``S:<site>`` labels, covSPECTRUM collection 42
  (FLiRT / FLuQE), MurrellGroup convergent-mutation modelling, neherlab
  variant reports and public wastewater / variant-tracker notes.

Design constraints (the audit discipline of this project):

* Only EXISTING candidate sightings are boosted. No token is created, no
  candidate is deleted, provenance (literal OCR string + evidence kind) is
  untouched, so the literal-evidence and site-literal-competition layers
  keep seeing the original observations.
* The declared count is never a padding target.
* A candidate below the batch-consensus threshold (vote < 1.0) is never
  boosted across it, so the consensus pool membership cannot change.
* Bonuses are small additive vote amounts, capped well below the strength of
  literal OCR evidence, own-nucleotide codon support and layout priors.
"""
import json
import os
import re
from functools import lru_cache

from core.codons import minimal_nt_options
from core.grammar import parse_position

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWLEDGE_DIR = os.path.join(HERE, "knowledge")
NT_TOKEN = re.compile(r"^([ACGT])(\d+)([ACGT])$")
AA_TOKEN = re.compile(r"^([A-Z])(\d+)([A-Z*])$")

# Maximum vote-unit bonuses, selected by three-dataset regression
# (SW.2.1 63 images, TA.1_429, TA.1_001): SW.2.1 F1 0.9749 unchanged,
# 429 F1 0.8955 -> 0.9104, 001 F1 0.6094 unchanged; no new error classes.
# A direct reading is 2.0, a fuzzy correction 1.0, a reconstruction 0.5.
# The recurrent-token bonus is deliberately the strongest: convergence is
# the most specific evidence that a same-site wrong residue is wrong.
SPECTRUM_CAP = 0.5
CONVERGENT_TOKEN_CAP = 1.0
CONVERGENT_SITE_CAP = 0.2
POOL_THRESHOLD = 1.0
POOL_GUARD = 0.99


def _load(name):
    with open(os.path.join(KNOWLEDGE_DIR, name), encoding="utf-8") as f:
        return json.load(f)


class MutationPriors:
    """Nucleotide-spectrum and convergence priors for the recognizer."""

    def __init__(self, knowledge_dir=None, spectrum_weight=1.0,
                 convergent_weight=1.0, enabled=True):
        self.knowledge_dir = os.path.abspath(knowledge_dir or KNOWLEDGE_DIR)
        self.spectrum_weight = float(spectrum_weight)
        self.convergent_weight = float(convergent_weight)
        self.enabled = bool(enabled) and (
            self.spectrum_weight > 0 or self.convergent_weight > 0)
        self.nt_doc = self._doc("nt_mutation_spectrum.json")
        self.aa_doc = self._doc("convergent_aa_mutations.json")
        self.substitutions = self.nt_doc.get("substitutions", {})
        self.tokens = self.aa_doc.get("tokens", {})
        self.sites = self.aa_doc.get("sites", {})

    def _doc(self, name):
        with open(os.path.join(self.knowledge_dir, name), encoding="utf-8") as f:
            return json.load(f)

    # ---------- knowledge queries ----------
    def nt_relative(self, ref, alt):
        """Normalized rate (0..1) of a ref->alt nucleotide substitution."""
        return float(self.substitutions.get(f"{ref}to{alt}", {})
                     .get("relative", 0.0))

    @lru_cache(maxsize=20000)
    def codon_spectrum(self, pos, ref_aa, alt_aa, genome, spike_ref):
        """Best nucleotide-spectrum support over ALL minimal codon options.

        The option set is exhaustive (core/codons.py), so a residue reachable
        only through rare substitutions scores lower than one reachable via
        C->T / G->T / A->G.  Returns (best_relative, option_count).
        """
        opts, _ = minimal_nt_options(pos, ref_aa, alt_aa, genome, spike_ref)
        if not opts:
            return 0.0, 0
        best = 0.0
        for opt in opts:
            rels = []
            for tok in opt:
                m = NT_TOKEN.match(tok)
                if m:
                    rels.append(self.nt_relative(m.group(1), m.group(3)))
            if rels:
                best = max(best, sum(rels) / len(rels))
        return best, len(opts)

    def convergent(self, token):
        """(token strength, site strength) of a recurrent S mutation."""
        t = self.tokens.get(token, {})
        p = parse_position(token)
        s = self.sites.get(str(p), {})
        return float(t.get("strength", 0.0)), float(s.get("strength", 0.0))

    # ---------- recognizer application ----------
    def spectrum_score(self, token, family, genome, spike_ref):
        """Normalized 0..1 nucleotide regularity support for one candidate."""
        if family == "nt":
            m = NT_TOKEN.match(token)
            return self.nt_relative(m.group(1), m.group(3)) if m else 0.0
        m = AA_TOKEN.match(token)
        if not m:
            return 0.0
        rel, _ = self.codon_spectrum(int(m.group(2)), m.group(1), m.group(3),
                                     genome, spike_ref)
        return rel

    def apply(self, rec, genome, spike_ref, family, min_support=0.5):
        """Boost existing candidate votes; return an explainable report."""
        report = {"enabled": self.enabled,
                  "spectrum_weight": self.spectrum_weight,
                  "convergent_weight": self.convergent_weight,
                  "knowledge_dir": self.knowledge_dir,
                  "tokens_boosted": 0, "max_boost": 0.0,
                  "pool_membership_changed": False, "examples": []}
        if not self.enabled:
            rec.prior_info = report
            return report
        obs_by_token = {}
        for o in rec.observations:
            obs_by_token.setdefault(o.token, []).append(o)
        for token, c in list(rec.votes.items()):
            if c < min_support:
                continue
            sp = (self.spectrum_weight * SPECTRUM_CAP
                  * self.spectrum_score(token, family, genome, spike_ref))
            ts, ss = self.convergent(token) if family == "aa" else (0.0, 0.0)
            cv = (self.convergent_weight
                  * (CONVERGENT_TOKEN_CAP * ts + CONVERGENT_SITE_CAP * ss))
            bonus = sp + cv
            if bonus <= 0:
                continue
            # Never let a sub-threshold candidate enter the consensus pool.
            ceiling = c + bonus if c >= POOL_THRESHOLD else POOL_GUARD
            new = min(c + bonus, ceiling)
            if new <= c:
                continue
            rec.votes[token] = new
            # Keep Recognition.vote_table() consistent even when a token has
            # several observations (per-variant or flow-rescue sightings).
            # Scaling every observation preserves relative support while
            # making the sum of per-source maxima equal the new vote.
            obs_list = obs_by_token.get(token, [])
            if obs_list:
                src_max = {}
                for o in obs_list:
                    if o.weight > src_max.get(o.source, float("-inf")):
                        src_max[o.source] = o.weight
                current = sum(max(0.0, w) for w in src_max.values())
                if current > 0:
                    scale = new / current
                    for o in obs_list:
                        o.weight *= scale
                else:
                    obs_list[0].weight = new
            else:
                # A caller may build a Recognition with votes only; retain
                # the audit record instead of letting vote_table() diverge.
                from .base import Observation
                rec.observations.append(Observation(
                    token=token, weight=new, source="prior", kind="prior",
                    family=family))
            report["tokens_boosted"] += 1
            report["max_boost"] = max(report["max_boost"], new - c)
            if len(report["examples"]) < 8:
                report["examples"].append({
                    "token": token, "vote_before": round(c, 4),
                    "vote_after": round(new, 4),
                    "spectrum": round(sp, 4), "convergent": round(cv, 4)})
        rec.prior_info = report
        return report

    def summary(self):
        return {"enabled": self.enabled,
                "spectrum_weight": self.spectrum_weight,
                "convergent_weight": self.convergent_weight,
                "nt_substitutions": len(self.substitutions),
                "convergent_tokens": len(self.tokens),
                "convergent_sites": len(self.sites),
                "sources": [s.get("name", "") for s in self.aa_doc.get("sources", [])]
                + [self.nt_doc.get("source", {}).get("repository", "")],
                "dominant_substitutions": self.nt_doc.get("rules", {})
                                          .get("dominant", [])}

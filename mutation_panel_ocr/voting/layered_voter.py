# -*- coding: utf-8 -*-
"""Stage 3: layered voting / screening for the most probable token set.

Pipeline
--------
1. HARD SCREEN: analyzer layers with ``hard_reject`` remove impossible
   candidates (wrong reference base / residue, out-of-range site).
2. EVIDENCE SCORE: each surviving candidate is scored by all analyzer layers
   (site validity, residue transition, glycosylation, charge, properties).
3. VOTE: cross-variant vote weight + batch consensus pool + optional layout
   prior + own-nt codon support form the observational score; the analyzer
   score is added with a tunable weight.
4. SCREEN AGAIN: at most one alternate residue per site (the panel lists one
   change per residue), then take at most the declared count.
5. REPORT: the chosen tokens carry their full layered evidence, so the output
   is explainable and never padded.
"""
from collections import Counter

from analyzer import default_analyzers
from analyzer.base import AnalysisContext
from core.grammar import parse_position


class LayeredVoter:
    def __init__(self, genome="", spike_ref="", family="aa",
                 analyzer=None, analysis_weight=0.5,
                 consensus_weight=0.6, position_prior=None,
                 min_support=0.5, literal_weight=1.5):
        self.genome = genome
        self.spike_ref = spike_ref
        self.family = family
        self.analyzer = analyzer or default_analyzers()
        self.analysis_weight = analysis_weight
        self.consensus_weight = consensus_weight
        self.position_prior = position_prior or {}
        self.min_support = min_support
        self.literal_weight = literal_weight
        for a in self.analyzer.analyzers:
            if a.layer == "site_literal_competition":
                a.weight = literal_weight

    def decode_batch(self, recognitions, own_nt_map=None, declared_map=None):
        """recognitions: iterable of Recognition objects (stage-1 output)."""
        recs = list(recognitions)
        own_nt_map = own_nt_map or {}
        declared_map = declared_map or {}
        for r in recs:
            if r.declared is None:
                r.declared = declared_map.get(r.key)

        pool = Counter()
        for r in recs:
            for t, c in r.votes.items():
                if c >= 1.0:
                    pool[(parse_position(t), t[-1])] += 1
        self.pool = pool

        out = {}
        for r in recs:
            own = own_nt_map.get(r.key, set())
            notes_digest = ((getattr(r, "format_info", {}) or {})
                            .get("notes_v1") or {})
            passthrough = set(notes_digest.get("passthrough_tokens") or [])
            reports, base_scores = {}, {}
            ctx_common = dict(genome=self.genome, spike_ref=self.spike_ref,
                              family=self.family, own_nt=own, pool=pool,
                              position_prior=self.position_prior,
                              declared=r.declared,
                              format_info=getattr(r, "format_info", {}) or {})
            # Stage-1 provenance -> stage-2 context (was missing in 1.2.1)
            prov = getattr(r, "provenance", {}) or {}
            obs_kind = {o.token: o.kind for o in r.observations if o.kind}
            obs_raw = {o.token: o.raw for o in r.observations if o.raw}

            def origin(tok):
                return prov.get(tok, (obs_raw.get(tok, ""),
                                     obs_kind.get(tok, "")))

            # Same-site peers are handed to the analyzer so literal-vs-
            # expansion competition is resolved *within* the site (1.3.0).
            by_site = {}
            for t in r.votes:
                by_site.setdefault(parse_position(t), []).append(t)
            for t, c in r.votes.items():
                raw, kind = origin(t)
                peers = tuple((u, origin(u)[0], origin(u)[1])
                              for u in by_site[parse_position(t)])
                ctx = AnalysisContext(**ctx_common, vote=c, raw=raw,
                                      evidence_kind=kind, site_peers=peers)
                rep = self.analyzer.evaluate(t, ctx)
                reports[t] = rep
                s = (c * 10
                     + self.consensus_weight * pool.get((parse_position(t), t[-1]), 0)
                     + 12.0 * self.position_prior.get(parse_position(t), 0.0))
                # Own-nucleotide support is an explicit analyzer evidence
                # (see ResidueTransitionAnalyzer), not a hidden voter bonus.
                base_scores[t] = s

            def total(item):
                t, _c = item
                return base_scores[t] + self.analysis_weight * reports[t].score

            ranked = sorted(
                [(t, c) for t, c in r.votes.items()
                 if c >= self.min_support
                 and (not reports[t].rejected or t in passthrough)],
                key=total, reverse=True)
            # one alternate per site
            best = {}
            for t, c in ranked:
                p = parse_position(t)
                if p not in best:
                    best[p] = (t, c)
            unique = sorted(best.values(), key=total, reverse=True)
            cap = r.declared if r.declared is not None else len(unique)
            chosen = [t for t, _ in unique[:cap]]
            chosen.sort(key=parse_position)
            out[r.key] = {
                "tokens": chosen,
                "decoded_count": len(chosen),
                "declared_count": r.declared,
                "padded": False,
                "missing_count": max(0, (r.declared or 0) - len(chosen)),
                "conflicts": [], "conflict_count": 0,
                "candidate_count": len(r.votes),
                "hard_rejected": sum(1 for x in reports.values() if x.rejected),
                "suppressed_same_site_variants": len(r.votes) - len(best),
                "vote_table": dict(r.votes),
                "analysis": {t: reports[t].as_dict() for t in chosen},
                "layers": self.analyzer.layers,
                "passthrough_tokens": [t for t in chosen
                                       if t in passthrough],
                "notes_v1": ({"version": notes_digest.get("version"),
                              "passthrough": notes_digest.get("passthrough_tokens"),
                              "ct_fallback": notes_digest.get("ct_fallback_tokens"),
                              "reversion_tokens": notes_digest.get("reversion_tokens"),
                              "anchor_present": notes_digest.get("anchor_present"),
                              "correctness_checked": notes_digest.get("correctness_checked")}
                             if notes_digest else None),
            }
        return out, {
            "pool_size": len(pool),
            "consensus_weight": self.consensus_weight,
            "analysis_weight": self.analysis_weight,
            "layers": self.analyzer.layers,
            "min_support": self.min_support,
            "literal_weight": self.literal_weight,
        }

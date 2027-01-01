# -*- coding: utf-8 -*-
"""Layer 2: plausibility of the native -> altered residue transition.

Three independent signals, none of them an answer key:
  * BLOSUM62 substitution acceptability (evolutionary prior),
  * the number of nucleotide changes the codon needs (genetic reachability),
  * whether the altered letter is an OCR-confusion of the literal character
    the engine actually saw.
"""
from core.codons import minimal_nt_options
from core.grammar import L2C, AA20

from .base import Analyzer, Evidence
from .sites import AA_TOKEN

_BLOSUM_ORDER = "ARNDCQEGHILKMFPSTWYV"
_BLOSUM62 = """
  4 -1 -2 -2  0 -1 -1  0 -2 -1 -1 -1 -1 -2 -1  1  0 -3 -2  0
 -1  5  0 -2 -3  1  0 -2  0 -3 -2  2 -1 -3 -2 -1 -1 -3 -2 -3
 -2  0  6  1 -3  0  0  0  1 -3 -3  0 -2 -3 -2  1  0 -4 -2 -3
 -2 -2  1  6 -3  0  2 -1 -1 -3 -4 -1 -3 -3 -1  0 -1 -4 -3 -3
  0 -3 -3 -3  9 -3 -4 -3 -3 -1 -1 -3 -1 -2 -3 -1 -1 -2 -2 -1
 -1  1  0  0 -3  5  2 -2  0 -3 -2  1  0 -3 -1  0 -1 -2 -1 -2
 -1  0  0  2 -4  2  5 -2  0 -3 -3  1 -2 -3 -1  0 -1 -3 -2 -2
  0 -2  0 -1 -3 -2 -2  6 -2 -4 -4 -2 -3 -3 -2  0 -2 -2 -3 -3
 -2  0  1 -1 -3  0  0 -2  8 -3 -3 -1 -2 -1 -2 -1 -2 -2  2 -3
 -1 -3 -3 -3 -1 -3 -3 -4 -3  4  2 -3  1  0 -3 -2 -1 -3 -1  3
 -1 -2 -3 -4 -1 -2 -3 -4 -3  2  4 -2  2  0 -3 -2 -1 -2 -1  1
 -1  2  0 -1 -3  1  1 -2 -1 -3 -2  5 -1 -3 -1  0 -1 -3 -2 -2
 -1 -1 -2 -3 -1  0 -2 -3 -2  1  2 -1  5  0 -2 -1 -1 -1 -1  1
 -2 -3 -3 -3 -2 -3 -3 -3 -1  0  0 -3  0  6 -4 -2 -2  1  3 -1
 -1 -2 -2 -1 -3 -1 -1 -2 -2 -3 -3 -1 -2 -4  7 -1 -1 -4 -3 -2
  1 -1  1  0 -1  0  0  0 -1 -2 -2  0 -1 -2 -1  4  1 -3 -2 -2
  0 -1  0 -1 -1 -1 -1 -2 -2 -1 -1 -1 -1 -2 -1  1  5 -2 -2  0
 -3 -3 -4 -4 -2 -2 -3 -2 -2 -3 -2 -3 -1  1 -4 -3 -2 11  2 -3
 -2 -2 -2 -3 -2 -1 -2 -3  2 -1 -1 -2 -1  3 -3 -2 -2  2  7 -1
  0 -3 -3 -3 -1 -2 -2 -3 -3  3  1 -2  1 -1 -2 -2  0 -3 -1  4
"""


def _matrix():
    rows = [r.split() for r in _BLOSUM62.strip().splitlines()]
    assert len(rows) == 20 and all(len(r) == 20 for r in rows)
    return {(a, b): int(rows[i][j])
            for i, a in enumerate(_BLOSUM_ORDER)
            for j, b in enumerate(_BLOSUM_ORDER)}


BLOSUM62 = _matrix()


class ResidueTransitionAnalyzer(Analyzer):
    name = "residue_transition"
    layer = "residue_transition"
    weight = 0.6

    def analyze(self, token, ctx):
        m = AA_TOKEN.match(token)
        if not m:
            return [], {}
        ref, ps, alt = m.group(1), m.group(2), m.group(3)
        pos = int(ps)
        ev = []
        facts = {"native_aa": ref, "altered_aa": alt}
        b = BLOSUM62.get((ref, alt), -4)
        facts["blosum62"] = b
        ev.append(Evidence(self.layer, 0.25 * max(-4, min(4, b)),
                           f"BLOSUM62 {ref}->{alt} = {b}"))
        if ctx.genome and ctx.spike_ref:
            opts, codon = minimal_nt_options(pos, ref, alt, ctx.genome,
                                             ctx.spike_ref)
            if opts:
                n = min(len(o) for o in opts)
                facts["min_nt_changes"] = n
                facts["codon_options"] = len(opts)
                facts["native_codon"] = codon
                ev.append(Evidence(self.layer, {1: 0.8, 2: 0.2, 3: -0.3}.get(n, -0.4),
                                   f"{n} minimal nucleotide change(s), "
                                   f"{len(opts)} codon option(s)"))
                if ctx.own_nt:
                    supported = any(all(x in ctx.own_nt for x in o) for o in opts)
                    facts["own_nt_support"] = supported
                    if supported:
                        ev.append(Evidence(self.layer, 1.5,
                                           "minimal codon option present in own nt list"))
        if ctx.raw and len(ctx.raw) >= 1:
            tail = ctx.raw[-1]
            explainable = alt in L2C.get(tail, ())
            facts["ocr_confusion_explainable"] = explainable
            ev.append(Evidence(self.layer, 0.4 if explainable else -0.3,
                               f"altered letter {'is' if explainable else 'is not'} "
                               f"an OCR confusion of literal '{tail}'"))
        return ev, facts

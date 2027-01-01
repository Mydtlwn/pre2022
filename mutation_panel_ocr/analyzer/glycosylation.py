# -*- coding: utf-8 -*-
"""Layer 3a: N-linked glycosylation sequon gain / loss (deglycosylation).

SARS-CoV-2 spike uses the canonical N-X-[S/T] (X != P) sequon.  Adding or
removing such a motif is a recurrent immune-escape event, so a candidate that
explains a sequon change is biologically meaningful and worth reporting.
This layer reports FACTS and contributes only a small plausibility score.
"""
from .base import Analyzer, Evidence
from .sites import AA_TOKEN


def _is_sequon(seq, i):
    """True if a sequon starts at 1-based position i."""
    if i < 1 or i + 2 > len(seq):
        return False
    return seq[i - 1] == "N" and seq[i] != "P" and seq[i + 1] in "ST"


def sequon_starts(seq):
    return [i for i in range(1, len(seq) - 1) if _is_sequon(seq, i)]


class GlycosylationAnalyzer(Analyzer):
    name = "glycosylation"
    layer = "glycosylation"
    weight = 0.5

    def analyze(self, token, ctx):
        m = AA_TOKEN.match(token)
        if not m or not ctx.spike_ref:
            return [], {}
        pos, alt = int(m.group(2)), m.group(3)
        seq = ctx.spike_ref
        mutant = seq[:pos - 1] + alt + seq[pos:]
        starts = range(max(1, pos - 2), min(len(seq) - 2, pos) + 1)
        gained = [i for i in starts
                  if _is_sequon(mutant, i) and not _is_sequon(seq, i)]
        lost = [i for i in starts
                if _is_sequon(seq, i) and not _is_sequon(mutant, i)]
        facts = {
            "native_sequon_count": len(sequon_starts(seq)),
            "sequons_gained": gained,
            "sequons_lost": lost,
            "glycosylation_event": ("gain_N_linked_sequon" if gained else
                                    "loss_N_linked_sequon" if lost else "none"),
            "affects_known_sequon": bool(gained or lost),
        }
        ev = []
        if gained:
            ev.append(Evidence(self.layer, 0.6,
                               f"creates N-X-S/T sequon at {gained} "
                               "(potential new glycosylation site)"))
        if lost:
            ev.append(Evidence(self.layer, 0.6,
                               f"removes N-X-S/T sequon at {lost} "
                               "(deglycosylation)"))
        if not gained and not lost:
            ev.append(Evidence(self.layer, 0.0, "no sequon change"))
        return ev, facts

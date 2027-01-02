# -*- coding: utf-8 -*-
"""Optional analyzer layer consuming stage-1 nucleotide format info (1.5.0).

This is the first consumer of the reserved pathogen interface.  It answers
format questions using the selected YAML config plus the ``format_info``
handed over by the recognizer: alphabet / letter confusion, digit length,
position range, five-digit leading digit, local density and boundary hints.

It is inert unless BOTH the pathogen is selected (``--pathogen``) and the
recognition is in the ``nt`` family with format information present, so the
default amino-acid pipeline is bit-for-bit unchanged.
"""
from .base import Analyzer, Evidence
from recognizer.nt_format import letter_similarity, split_raw


class PathogenFormatAnalyzer(Analyzer):
    name = "pathogen_format"
    layer = "pathogen_format"
    weight = 0.5

    def __init__(self, profile):
        self.profile = profile

    def analyze(self, token, ctx):
        info = getattr(ctx, "format_info", None) or {}
        if not info or getattr(ctx, "family", "") != "nt":
            return [], {}
        p = self.profile
        parts = split_raw(token)
        if not parts:
            return [], {}
        left, digits, right = parts
        length = len(digits)
        lo, hi = p.length_range(length) or (None, None)
        pos = int(digits)
        in_range = (lo is None or lo <= pos <= min(hi, int(p.max_position or 30000)))
        leading_ok = (length != 5 or not digits or
                      str(digits[0]) in {str(x) for x in p.five_digit_leading})
        sim_left = max((letter_similarity(b, left) for b in "TCAG"), default=0.0)
        sim_right = max((letter_similarity(b, right) for b in "TCAG"), default=0.0)
        hint = next((h for h in info.get("token_hints", [])
                     if h.get("raw") == getattr(ctx, "raw", "")), None)
        facts = {
            "pathogen": p.name,
            "format_length": length,
            "format_leading_digit_ok": leading_ok,
            "format_in_range": in_range,
            "format_letter_similarity": [round(sim_left, 3), round(sim_right, 3)],
            "format_length_prior": p.length_prior(length),
            "format_dominant_length": info.get("dominant_length"),
            "format_high_density_implies_five": info.get("high_density_implies_five"),
            "format_two_three_boundary": bool(hint and hint.get("two_three_boundary")),
        }
        ev = []
        score = 0.0
        if in_range:
            score += 0.2
            ev.append(Evidence(self.layer, 0.2,
                               "digit length and position inside configured range"))
        else:
            ev.append(Evidence(self.layer, -0.4,
                               "position outside configured range"))
            score -= 0.4
        if not leading_ok:
            ev.append(Evidence(self.layer, -0.4,
                               "five-digit leading digit is not 1 or 2"))
            score -= 0.4
        if p.length_prior(length):
            s = 0.2 * p.length_prior(length)
            ev.append(Evidence(self.layer, s,
                               "digit length prior from %s config" % p.name))
            score += s
        if p.spectrum:
            s = 0.1 * p.spectrum_relative(left, right)
            ev.append(Evidence(self.layer, s,
                               "nucleotide substitution spectrum of %s" % p.name))
            score += s
        if sim_left < 0.5 or sim_right < 0.5:
            ev.append(Evidence(self.layer, -0.2,
                               "letter outside the stable / confusable alphabet"))
            score -= 0.2
        return ev, facts

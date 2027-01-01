# -*- coding: utf-8 -*-
"""Site analyzers: nucleotide-position and amino-acid-position validity."""
import re

from core.codons import SPIKE_START, minimal_nt_options

from .base import Analyzer, Evidence

NT_TOKEN = re.compile(r"^([ACGT])(\d+)([ACGT])$")
AA_TOKEN = re.compile(r"^([ACDEFGHIKLMNPQRSTVWY])(\d+)([ACDEFGHIKLMNPQRSTVWY])$")

# Spike landmarks (1-based amino-acid coordinates of the S protein)
REGIONS = (
    (1, 13, "signal_peptide"),
    (14, 305, "NTD"),
    (306, 318, "RBD_linker"),
    (319, 541, "RBD"),
    (542, 680, "S1_subdomain"),
    (681, 685, "furin_cleavage_site"),
    (686, 815, "S2_fusion_peptide"),
    (816, 1140, "S2_core"),
    (1141, 1273, "cytoplasmic_tail"),
)


def spike_region(pos):
    for lo, hi, name in REGIONS:
        if lo <= pos <= hi:
            return name
    return "unknown"


class NucleotideSiteAnalyzer(Analyzer):
    """Layer 1a: is this a real genomic position with the right reference base?"""
    name = "nucleotide_site"
    layer = "nucleotide_site"

    def analyze(self, token, ctx):
        m = NT_TOKEN.match(token)
        if not m:
            return [], {}
        ref, ps, alt = m.group(1), m.group(2), m.group(3)
        pos = int(ps)
        ev = []
        facts = {"family": "nt", "position": pos, "ref_base": ref,
                 "alt_base": alt, "genomic_position": pos}
        if not ctx.genome:
            return ev, facts
        if pos < 1 or pos > len(ctx.genome):
            ev.append(Evidence(self.layer, -100, "position outside genome", True))
            return ev, facts
        actual = ctx.genome[pos - 1]
        facts["reference_base"] = actual
        if actual != ref:
            ev.append(Evidence(self.layer, -100,
                               f"reference base at {pos} is {actual}, not {ref}",
                               True))
            return ev, facts
        ev.append(Evidence(self.layer, 1.0, "reference base matches MN908947"))
        kind = "transition" if {ref, alt} in ({"A", "G"}, {"C", "T"}) else "transversion"
        facts["substitution_class"] = kind
        ev.append(Evidence(self.layer, 0.2 if kind == "transition" else 0.0,
                           f"{kind} (neutral-rate prior)"))
        if SPIKE_START <= pos <= SPIKE_START + 3 * 1273:
            facts["in_spike_cds"] = True
            aa_pos = (pos - SPIKE_START) // 3 + 1
            facts["spike_codon_position"] = aa_pos
            facts["codon_offset"] = (pos - SPIKE_START) % 3 + 1
        else:
            facts["in_spike_cds"] = False
        return ev, facts


class AminoAcidSiteAnalyzer(Analyzer):
    """Layer 1b: is this a real spike position with the right native residue?"""
    name = "amino_acid_site"
    layer = "amino_acid_site"

    def analyze(self, token, ctx):
        m = AA_TOKEN.match(token)
        if not m:
            return [], {}
        ref, ps, alt = m.group(1), m.group(2), m.group(3)
        pos = int(ps)
        ev = []
        facts = {"family": "aa", "position": pos, "native_aa": ref,
                 "altered_aa": alt, "region": spike_region(pos)}
        if not ctx.spike_ref:
            return ev, facts
        if pos < 1 or pos > len(ctx.spike_ref):
            ev.append(Evidence(self.layer, -100, "position outside spike", True))
            return ev, facts
        actual = ctx.spike_ref[pos - 1]
        facts["reference_residue"] = actual
        if actual != ref:
            ev.append(Evidence(self.layer, -100,
                               f"native residue at S:{pos} is {actual}, not {ref}",
                               True))
            return ev, facts
        ev.append(Evidence(self.layer, 1.0, "native residue matches translated MN908947"))
        if ctx.position_prior:
            p = ctx.position_prior.get(pos, 0.0)
            if p:
                facts["layout_prior"] = round(p, 3)
                ev.append(Evidence(self.layer, 0.5 * p,
                                   "position frequent across same-layout panels"))
        return ev, facts

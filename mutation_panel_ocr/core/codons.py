# -*- coding: utf-8 -*-
"""Codon table and ALL-minimal-codon-option derivation.

The panel lists accumulated changes from root (MN908947 / Wuhan-Hu-1).
For an amino-acid change ``refAA+pos+altAA`` there can be several codons for
the alternate amino acid; we derive *every* minimal nucleotide-change set
instead of picking one arbitrarily.  Picking a single option was the source of
the "false conflicts" found in earlier audits, so this is deliberately strict.
"""
from itertools import product

BASES = "TCAG"
AAS = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODON = {}
_i = 0
for _a in BASES:
    for _b in BASES:
        for _c in BASES:
            CODON[_a + _b + _c] = AAS[_i]
            _i += 1

AA20 = frozenset("ACDEFGHIKLMNPQRSTVWY")
SPIKE_START = 21563  # 1-based genomic coordinate of the S CDS start
SPIKE_LEN = 1273     # amino acids, stop codon excluded


def spike_reference(genome):
    """Translate the S CDS from a full-genome string (1-based coordinates)."""
    out = []
    for k in range(SPIKE_LEN):
        s = SPIKE_START - 1 + 3 * k
        out.append(CODON[genome[s:s + 3]])
    return "".join(out)


def minimal_nt_options(pos, ref_aa, alt_aa, genome, spike_ref=None):
    """Return (sorted tuple of required-nt-change sets, observed codon).

    Each option is a minimal set of ``<refBase><genomicPos><altBase>`` tokens
    whose simultaneous application turns the reference codon into a codon
    coding for ``alt_aa``.  All minimal options are returned, never one.
    """
    if spike_ref is not None:
        if pos < 1 or pos > len(spike_ref) or spike_ref[pos - 1] != ref_aa:
            return [], ""
    cs = SPIKE_START + (pos - 1) * 3          # 1-based codon start
    codon = genome[cs - 1:cs + 2]
    if CODON.get(codon) != ref_aa:
        return [], codon
    opts = []
    for target, aa in CODON.items():
        if aa != alt_aa:
            continue
        diff = tuple(f"{codon[k]}{cs + k}{target[k]}" for k in range(3)
                     if codon[k] != target[k])
        opts.append((len(diff), diff))
    if not opts:
        return [], codon
    mn = min(n for n, _ in opts)
    return tuple(sorted({d for n, d in opts if n == mn})), codon


def nt_supports_aa(nt_tokens, pos, ref_aa, alt_aa, genome, spike_ref=None):
    """True iff some minimal option is fully contained in the nt token set."""
    opts, _ = minimal_nt_options(pos, ref_aa, alt_aa, genome, spike_ref)
    return any(all(x in nt_tokens for x in opt) for opt in opts)

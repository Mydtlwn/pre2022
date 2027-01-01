# -*- coding: utf-8 -*-
"""Domain grammar for SARS-CoV-2 mutation-panel screenshots.

Two token families are recognised:
  nucleotide : [ACGT]<1..5 digits>[ACGT]      e.g. C23277T
  amino acid : [20 AA letters]<pos>[20 AA]    e.g. S375F, no-S:S31del

Hard constraints (kept from the v2 audit work):
  * the first letter of a nucleotide token MUST equal the reference base at
    that genomic position (panel lists changes from root);
  * the first letter of an amino-acid token MUST equal the reference residue;
  * positions are strictly increasing within a panel list;
  * the number of position digits follows the local neighbourhood;
  * conflicts are reported, never padded to the declared count.
"""
import re
from collections import defaultdict

from .codons import AA20, CODON

BASES = frozenset("ACGT")
NT_RE = re.compile(r"\b([ACGT])(\d{1,5})([ACGT])\b")
AA_RE = re.compile(r"\b([ACDEFGHIKLMNPQRSTVWY])(\d{1,4})([ACDEFGHIKLMNPQRSTVWY*])\b")

# OCR confusion tables: what a character in a given slot may actually mean.
LETTER_MAP = {
    "A": ["A", "4", "^"], "C": ["C", "(", "[", "<"], "D": ["D", "0", "O"],
    "E": ["E", "F"], "F": ["F", "7", "E"], "G": ["G", "6", "C"],
    "H": ["H", "4", "A"], "I": ["I", "1", "|", "!", "l", "L", "T"],
    "K": ["K", "X", "H"], "L": ["L", "1", "|", "I", "!"], "M": ["M", "N", "H"],
    "N": ["N", "M", "H"], "P": ["P", "F", "7"], "Q": ["Q", "O", "0", "9"],
    "R": ["R", "B", "8", "P"], "S": ["S", "5", "$", "3", "8"],
    "T": ["T", "7", "1", "I"], "V": ["V", "Y", "U"], "W": ["W", "V"],
    "Y": ["Y", "V", "7"],
}
DIGIT_EXTRA = {
    "0": "OoQD", "1": "IlL|!4i", "2": "Zz", "3": "BES", "4": "AH&",
    "5": "Ss", "6": "Gb", "7": "TFI", "8": "BS", "9": "GQgI",
}

L2C = defaultdict(set)
for _a in AA20:
    L2C[_a].add(_a)
for _a, _cs in LETTER_MAP.items():
    for _c in _cs:
        if len(_c) == 1:
            L2C[_c].add(_a)
D2C = defaultdict(set)
for _d in "0123456789":
    D2C[_d].add(_d)
for _d, _cs in DIGIT_EXTRA.items():
    for _c in _cs:
        if len(_c) == 1:
            D2C[_c].add(_d)


def digit_expansions(s, cap=256):
    out = [""]
    for ch in s:
        cand = D2C.get(ch, ())
        if not cand:
            return []
        out = [p + d for p in out for d in sorted(cand)]
        if len(out) > cap:
            return []
    return out


def nt_candidates(raw, genome, prev_pos=None, next_pos=None):
    """All reference-valid nucleotide tokens consistent with one OCR token."""
    s = raw.strip().strip(".,;:()[]\"'")
    if not s or len(s) < 3:
        return set()
    out = set()
    for a in (1, 2):
        for b in (1, 2):
            if a + b >= len(s):
                continue
            L, M, R = s[:a], s[a:len(s) - b], s[len(s) - b:]
            rcands = L2C.get(L[0], ()) if len(L) == 1 else (L,)
            acands = L2C.get(R[0], ()) if len(R) == 1 else (R,)
            poss = digit_expansions(M)
            for ps in poss:
                if not ps or len(ps) > 5:
                    continue
                pos = int(ps)
                if not (1 <= pos <= len(genome)):
                    continue
                ref = genome[pos - 1]
                if ref not in rcands or ref not in BASES:
                    continue
                if prev_pos is not None and len(str(pos)) != len(str(prev_pos)) \
                        and abs(pos - prev_pos) < 100:
                    continue
                if next_pos is not None and len(str(pos)) != len(str(next_pos)) \
                        and abs(pos - next_pos) < 100:
                    continue
                for alt in acands:
                    if alt in BASES and alt != ref:
                        out.add(f"{ref}{pos}{alt}")
    return out


def aa_candidates(raw, spike_ref, prev_pos=None, next_pos=None):
    """All reference-valid amino-acid tokens consistent with one OCR token."""
    s = raw.strip().strip(".,;:()[]\"'")
    if not s or len(s) < 3:
        return set()
    out = set()
    for a in (1, 2):
        for b in (1, 2):
            if a + b >= len(s):
                continue
            L, M, R = s[:a], s[a:len(s) - b], s[len(s) - b:]
            rcands = L2C.get(L[0], ()) if len(L) == 1 else (L,)
            acands = L2C.get(R[0], ()) if len(R) == 1 else (R,)
            for ps in digit_expansions(M):
                if not ps or len(ps) > 4:
                    continue
                pos = int(ps)
                if not (1 <= pos <= len(spike_ref)):
                    continue
                ref = spike_ref[pos - 1]
                if ref not in rcands:
                    continue
                if prev_pos is not None and len(str(pos)) != len(str(prev_pos)) \
                        and abs(pos - prev_pos) < 100:
                    continue
                if next_pos is not None and len(str(pos)) != len(str(next_pos)) \
                        and abs(pos - next_pos) < 100:
                    continue
                for alt in acands:
                    if alt in AA20 and alt != ref:
                        out.add(f"{ref}{pos}{alt}")
    return out


def parse_position(token):
    m = re.search(r"\d+", token)
    return int(m.group()) if m else 0


def chain(candidate_lists, consensus=None, own_nt=None, genome=None,
          spike_ref=None, family="aa"):
    """Pick at most one candidate per slot with strictly increasing positions.

    Linear-space DP whose state is only the last chosen token (not the whole
    prefix), so the cost stays O(slots x states x candidates) instead of
    growing with the product of all candidate sets.
    """
    if not candidate_lists:
        return []
    from .codons import minimal_nt_options

    def bonus(c):
        if c is None:
            return 0.0
        p = parse_position(c)
        s = 1.0
        if consensus:
            s += 10 * consensus.get((p, c[-1]), 0)
        if family == "aa" and own_nt and genome:
            opts, _ = minimal_nt_options(p, c[0], c[-1], genome, spike_ref)
            if opts and any(all(x in own_nt for x in o) for o in opts):
                s += 100
        return s

    # state: last token (or None), value: (score, path)
    states = {None: (0.0, [])}
    for cands in candidate_lists:
        options = sorted(cands or ()) + [None]
        nxt = {}
        for last, (score, path) in states.items():
            last_p = parse_position(last) if last else -1
            for c in options:
                if c is not None:
                    p = parse_position(c)
                    if p <= last_p:
                        continue
                key = c
                cand = (score + bonus(c), path + ([c] if c else []))
                if key not in nxt or cand[0] > nxt[key][0]:
                    nxt[key] = cand
        states = nxt
        if not states:
            return []
        # cap the beam to keep the worst case bounded
        if len(states) > 64:
            states = dict(sorted(states.items(),
                                 key=lambda kv: kv[1][0], reverse=True)[:64])
    return max(states.values(), key=lambda x: (x[0], len(x[1])))[1]


def raw_tokens(text):
    """Split an OCR text block into plausible token strings."""
    return [x for x in re.split(r"[\s,;]+", text) if x]

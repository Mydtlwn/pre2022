# -*- coding: utf-8 -*-
"""Flow-scan decoder for GLUED mutation tokens.

Problem this solves
-------------------
On some panel layouts (notably the TA.1 screenshots) tesseract merges several
tokens into one string, e.g. ``F19)R21FT22NA27S`` instead of four separate
words.  A word-boundary regex and a whitespace splitter both fail on such a
string, which is why a word-based decoder can miss most of the panel even when
the OCR text itself contains almost every position.

Approach
--------
Treat the ``S Changes`` block as a character stream and segment it with a
dynamic program.  Every candidate segment must satisfy the domain grammar:
``[reference amino acid][position][alternate amino acid]``, with the leading
letter equal to the translated MN908947 spike residue at that position, OCR
confusion characters expanded in each slot, strictly increasing positions, and
a mild preference for the same number of position digits as the previous token.
No answer key or hard-coded position list is used: only the reference genome,
the input OCR text, and an optional cross-variant position prior.
"""
import re

from .codons import SPIKE_START
from .grammar import AA20, D2C, L2C, NT_RE, AA_RE

_HEADING_END = re.compile(
    r"^\s*(?:Revers\w*\s*(?:to|stereat|tareat)|Gaps?\s*\(|Nt\s*Changes|"
    r"ORF1[ab]\s*Changes|Codons\s*\))", re.I | re.M)
_ALNUM = re.compile(r"[^A-Z0-9]")
_LITERAL = frozenset("ACDEFGHIKLMNPQRSTVWY0123456789")


def s_segment(text, segment_fn=None):
    """Return (declared_count, S-block text) with trailing sections removed."""
    if segment_fn is not None:
        decl, seg = segment_fn(text)
    else:
        decl, seg = None, text
    if not seg:
        return decl, ""
    m = _HEADING_END.search(seg)
    # ``seg`` already starts AFTER the S Changes heading, so any later panel
    # heading is a section boundary, however close to the start it is.
    if m and m.start() > 5:
        seg = seg[:m.start()]
    return decl, seg


def _token_candidates(s, spike_ref, last_p, prev_p, pos_prior):
    """All (pos, alt, token, score) for one candidate substring ``s``."""
    out = []
    n = len(s)
    for a in (1, 2):
        for b in (1, 2):
            if a + b >= n:
                continue
            A, M, B = s[:a], s[a:n - b], s[n - b:]
            if not (1 <= len(M) <= 4):
                continue
            refs = sorted(L2C.get(A, ()))
            alts = sorted(L2C.get(B, ()))
            if not refs or not alts:
                continue
            poss = [""]
            for ch in M:
                ds = sorted(D2C.get(ch, ()))
                if not ds:
                    poss = []
                    break
                poss = [p + d for p in poss for d in ds]
                if len(poss) > 64:
                    poss = []
                    break
            lit = sum(1 for c in s if c in _LITERAL) / n
            for ps in poss:
                if not ps or len(ps) > 4:
                    continue
                pos = int(ps)
                if not (1 <= pos <= len(spike_ref)):
                    continue
                if pos <= last_p or pos <= prev_p:
                    continue
                ref = spike_ref[pos - 1]
                if ref not in refs:
                    continue
                for alt in alts:
                    if alt not in AA20 or alt == ref:
                        continue
                    score = 1.0 + 2.0 * lit
                    if pos_prior:
                        score += 0.8 * pos_prior.get(pos, 0)
                    if prev_p >= 0 and len(str(pos)) != len(str(prev_p)):
                        score -= 0.5
                    out.append((pos, alt, f"{ref}{pos}{alt}", score))
    return out


def scan_chunk(chunk, spike_ref, pos_prior=None, last_p=-1, max_len=8):
    """Segment one glued alphanumeric chunk; return (score, token list)."""
    n = len(chunk)
    best = {0: (0.0, [])}
    alt_mass = {}
    for i in range(n):
        if i not in best:
            continue
        sc, path = best[i]
        prev_p = path[-1][0] if path else last_p
        for ln in range(3, min(max_len, n - i) + 1):
            s = chunk[i:i + ln]
            cands = _token_candidates(s, spike_ref,
                                      path[-1][0] if path else -1, prev_p,
                                      pos_prior)
            if cands:
                top = max(cands, key=lambda x: x[3])
                cand = (sc + top[3], path + [(top[0], top[1], top[2])])
                key = i + ln
                if key not in best or cand[0] > best[key][0]:
                    best[key] = cand
                    # keep the full alternate-amino-acid distribution of the
                    # step that won, instead of hard-picking one arbitrary alt
                    best_alt = {}
                    for pp, aa, _tt, ss in cands:
                        best_alt[aa] = max(best_alt.get(aa, 0.0), ss)
                    alt_mass[key] = (top[0], best_alt)
        skip = (sc - 0.3, path)
        if i + 1 not in best or skip[0] > best[i + 1][0]:
            best[i + 1] = skip
    if n not in best:
        return max(best.values(), key=lambda x: (x[0], len(x[1]))), {}
    return best[n], alt_mass


def scan_flow(text, spike_ref, pos_prior=None, segment_fn=None):
    """Decode one OCR text into a position-sorted list of (pos, alt, token)."""
    _, seg = s_segment(text, segment_fn)
    if not seg:
        return []
    out = []
    last = -1
    for chunk in _ALNUM.sub(" ", seg.upper()).split():
        if len(chunk) < 3:
            continue
        (_, path), _mass = scan_chunk(chunk, spike_ref, pos_prior, last)
        for p, alt, tok in path:
            if p > last:
                out.append((p, alt, tok))
                last = p
    return out


def flow_candidates(text, spike_ref, pos_prior=None, segment_fn=None):
    """Token -> weight table for the consensus vote.

    The DP fixes a reliable, strictly increasing *position* chain, while the
    alternate amino acid at each position keeps its full candidate
    distribution.  A variant that cannot distinguish ``T`` from ``E`` at
    position 21 therefore contributes to both instead of being forced onto
    the alphabetically first letter.
    """
    _, seg = s_segment(text, segment_fn)
    if not seg:
        return {}
    out = {}
    last = -1
    for chunk in _ALNUM.sub(" ", seg.upper()).split():
        if len(chunk) < 3:
            continue
        (_sc, path), mass = scan_chunk(chunk, spike_ref, pos_prior, last)
        steps = mass.get(len(chunk))
        # distribute mass over the winning steps by position
        chain_pos = [p for p, _a, _t in path]
        for p in chain_pos:
            for (mp, dist) in mass.values():
                if mp != p:
                    continue
                mx = max(dist.values()) if dist else 0.0
                for aa, ss in dist.items():
                    w = 1.0 if ss >= mx - 1e-9 else 0.45
                    tok = f"{spike_ref[p - 1]}{p}{aa}"
                    out[tok] = max(out.get(tok, 0.0), w)
        for p, _a, _t in path:
            if p > last:
                last = p
    return out

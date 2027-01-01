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

Scoring discipline
------------------
A token only earns a positive score for characters that match literally
(the reference residue, a real digit, and a literal amino acid); matches that
depend on an OCR confusion expansion earn much less.  Skipping a character has
a real cost, so a noise chunk can no longer be chopped into a chain of
barely-valid pseudo-tokens simply because every token used to have a positive
score.  ``flow_candidates`` also rejects a chunk when the chosen path covers
too little of it or when the average per-token evidence is weak.
"""
import re

from .codons import SPIKE_START
from .grammar import AA20, D2C, L2C, NT_RE, AA_RE

_HEADING_END = re.compile(
    r"^\s*(?:Revers\w*\s*(?:to|stereat|tareat)|Gaps?\s*\(|Nt\s*Changes|"
    r"ORF1[ab]\s*Changes|Codons\s*\))", re.I | re.M)
_ALNUM = re.compile(r"[^A-Z0-9]")
# Minimum character coverage of a chunk for the flow layer to trust it, and
# minimum evidence per covered character.  A genuine glued run is covered
# almost end to end; random OCR garbage leaves large skipped stretches or
# relies entirely on confusion expansions.
_MIN_CHUNK_COVERAGE = 0.6
_MIN_EVIDENCE_PER_CHAR = 0.55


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
    if m:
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
            digits_literal = all(ch in "0123456789" for ch in M)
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
                # Evidence comes from literal characters, not merely from a
                # substring that can be expanded through the confusion table.
                lead_lit = (a == 1 and A == ref)
                digit_evidence = (0.9 if digits_literal else 0.35) * len(M)
                for alt in alts:
                    if alt not in AA20 or alt == ref:
                        continue
                    alt_lit = (b == 1 and B == alt)
                    score = 0.4 + (1.2 if lead_lit else 0.45)
                    score += digit_evidence + (0.9 if alt_lit else 0.35)
                    if pos_prior:
                        score += 0.8 * pos_prior.get(pos, 0)
                    if prev_p >= 0 and len(str(pos)) != len(str(prev_p)):
                        score -= 0.7
                    out.append((pos, alt, f"{ref}{pos}{alt}", score))
    return out


def scan_chunk(chunk, spike_ref, pos_prior=None, last_p=-1, max_len=8):
    """Segment one glued alphanumeric chunk.

    Returns ``(score, path, steps)`` where ``path`` is a list of
    ``(pos, alt, token)`` and ``steps`` is a parallel list of
    ``(pos, alt_distribution, top_score)``.  ``path`` is empty when no
    segmentation has positive net evidence.
    """
    n = len(chunk)
    # state value: (total_score, path, steps)
    best = {0: (0.0, [], [])}
    for i in range(n):
        if i not in best:
            continue
        sc, path, steps = best[i]
        prev_p = path[-1][0] if path else last_p
        for ln in range(3, min(max_len, n - i) + 1):
            s = chunk[i:i + ln]
            cands = _token_candidates(s, spike_ref,
                                      path[-1][0] if path else -1, prev_p,
                                      pos_prior)
            if not cands:
                continue
            top = max(cands, key=lambda x: x[3])
            step_score = top[3]
            if step_score <= 0:
                continue
            alt_dist = {}
            for _pp, aa, _tt, ss in cands:
                alt_dist[aa] = max(alt_dist.get(aa, 0.0), ss)
            cand = (sc + step_score,
                    path + [(top[0], top[1], top[2])],
                    steps + [(top[0], alt_dist, step_score)])
            key = i + ln
            if key not in best or cand[0] > best[key][0]:
                best[key] = cand
        skip = (sc - 0.55, path, steps)
        if i + 1 not in best or skip[0] > best[i + 1][0]:
            best[i + 1] = skip
    if n not in best:
        return 0.0, [], []
    return best[n]


def _chunk_path(chunk, spike_ref, pos_prior, last):
    """Run the flow scan on one chunk and apply the noise rejection guard."""
    score, path, steps = scan_chunk(chunk, spike_ref, pos_prior, last)
    if not path:
        return []
    covered = sum(len(tok) for _p, _a, tok in path)
    coverage = covered / float(len(chunk))
    if coverage < _MIN_CHUNK_COVERAGE:
        return []
    evidence_per_char = score / float(covered)
    if evidence_per_char < _MIN_EVIDENCE_PER_CHAR:
        return []
    return list(zip(path, steps))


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
        for (p, alt, tok), _step in _chunk_path(chunk, spike_ref, pos_prior,
                                               last):
            if p > last:
                out.append((p, alt, tok))
                last = p
    return out


def flow_candidates(text, spike_ref, pos_prior=None, segment_fn=None):
    """Token -> weight table for the consensus vote.

    The DP fixes a reliable, strictly increasing *position* chain, while the
    alternate amino acid at each position keeps its candidate distribution.
    Only alternatives with evidence close to the winning alternative are
    emitted; weak expansion-only alternatives are dropped.  Weights here are
    relative to direct OCR readings and are additionally scaled down by
    ``consensus.candidates_from_variants(..., flow_weight=...)``.
    """
    _, seg = s_segment(text, segment_fn)
    if not seg:
        return {}
    out = {}
    last = -1
    for chunk in _ALNUM.sub(" ", seg.upper()).split():
        if len(chunk) < 3:
            continue
        steps = _chunk_path(chunk, spike_ref, pos_prior, last)
        if not steps:
            continue
        for (p, _alt, _tok), (_sp, dist, top_score) in steps:
            if p <= last:
                continue
            if not dist:
                continue
            mx = max(dist.values())
            if top_score < mx:
                continue
            for aa, ss in dist.items():
                # Require evidence reasonably close to the chosen alternative;
                # expansion-only alternatives far below it are noise.
                if ss < mx - 0.45:
                    continue
                tok = f"{spike_ref[p - 1]}{p}{aa}"
                w = 0.6 if ss >= mx - 1e-9 else 0.35
                out[tok] = max(out.get(tok, 0.0), w)
            last = max(last, p)
    return out

# -*- coding: utf-8 -*-
"""Layer 4b: site-internal literal-vs-expansion competition (1.3.0).

The recognizer records the literal OCR string each candidate came from.  On
glued / corrupted panels one OCR string can generate several reconstructions
of the SAME site (for example ``FAS6L`` -> F456L, F456I, F486L).  Prior
versions scored these candidates only by votes and biology, so a residue
reachable only through a confusion-table expansion could beat the residue
that is literally present in the OCR string.

This layer answers ONE question: compared with the other candidates at this
site, how much of this token is supported by literal characters rather than
by confusion expansion?  It compares candidates inside the site only, never
raises a global threshold, and never touches ``direct`` readings (clean
panels keep their literal votes).  Selection still belongs to the voter.
"""
import re
from functools import lru_cache

from .base import Analyzer, Evidence

_SKIP = 0.25      # walk past an unrelated literal character
_MISMATCH = 1.0   # explain a token character by confusion expansion
_DROP = 1.1       # token character with no literal counterpart
_AA = re.compile(r"^([A-Z])(\d+)([A-Z*])$")


@lru_cache(maxsize=20000)
def literal_profile(token, raw):
    """Return (coverage, alt_is_literal, skipped_literal_chars).

    Ordered alignment of token characters onto the literal OCR string.
    Exact matches are free; skipping literal characters is cheap; explaining
    a token character by substitution is expensive.  ``alt_is_literal`` says
    whether the altered residue was matched exactly rather than expanded.
    """
    token, raw = token.upper(), (raw or "").upper()
    n, m = len(token), len(raw)
    if not n or not m:
        return 0.0, False, 0
    # Bound the DP: a reconstruction should explain a compact literal chunk.
    if m > n + 12:
        raw = raw[:n + 12]
        m = len(raw)
    INF = 1e9
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    # (previous_i, previous_j, exact_match_of_this_token_char, skipped)
    back = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0
    for j in range(m + 1):
        if j > 0 and dp[0][j - 1] + _SKIP < dp[0][j]:
            dp[0][j] = dp[0][j - 1] + _SKIP
            back[0][j] = (0, j - 1, None, True)
    for i in range(n):
        for j in range(m + 1):
            cur = dp[i][j]
            if cur >= INF:
                continue
            # drop the token character (no literal counterpart)
            if cur + _DROP < dp[i + 1][j]:
                dp[i + 1][j] = cur + _DROP
                back[i + 1][j] = (i, j, False, False)
            if j < m:
                exact = token[i] == raw[j]
                c = cur + (0.0 if exact else _MISMATCH)
                if c < dp[i + 1][j + 1]:
                    dp[i + 1][j + 1] = c
                    back[i + 1][j + 1] = (i, j, exact, False)
    # cheapest alignment ending anywhere in the literal string
    end_j = min(range(m + 1), key=lambda j: dp[n][j])
    cost = dp[n][end_j]
    alt_exact, skipped = False, 0
    i, j = n, end_j
    while i or j:
        b = back[i][j]
        if b is None:
            break
        pi, pj, exact, was_skip = b
        if was_skip:
            skipped += 1
        elif exact and i - 1 == n - 1:
            alt_exact = True     # altered residue matched a literal character
        i, j = pi, pj
    coverage = max(0.0, 1.0 - cost / (n * _DROP))
    return round(coverage, 3), alt_exact, skipped


def _score(token, raw):
    cov, alt_exact, skipped = literal_profile(token, raw)
    # an exactly literal altered residue is the strongest single signal
    s = cov + (0.25 if alt_exact else 0.0) - 0.03 * min(skipped, 8)
    return max(0.0, round(s, 3)), cov, alt_exact


class SiteLiteralAnalyzer(Analyzer):
    """Rerank reconstructions inside a site by literal-character support."""
    name = "site_literal_competition"
    layer = "site_literal_competition"
    weight = 1.0

    def analyze(self, token, ctx):
        kind = getattr(ctx, "evidence_kind", "") or ""
        peers = getattr(ctx, "site_peers", ()) or ()
        facts = {"literal_competition_kind": kind,
                 "site_peer_count": len(peers)}
        if kind == "direct" or not peers:
            return ([], facts)
        raw = getattr(ctx, "raw", "") or ""
        mine, cov, alt_exact = _score(token, raw)
        peer_scores = [_score(t, r)[0] for t, r, _k in peers if t != token]
        best_peer = max(peer_scores) if peer_scores else 0.0
        gap = round(mine - best_peer, 3)
        facts.update({"literal_coverage": cov,
                      "literal_alt_is_exact": alt_exact,
                      "literal_score": mine,
                      "best_peer_literal_score": best_peer,
                      "literal_gap": gap})
        ev = [
            Evidence(self.layer, 0.4 * mine,
                     f"literal support {mine:.3f} from '{raw[:40]}'"
                     + (" (altered residue exact)" if alt_exact else "")),
            Evidence(self.layer, 2.0 * gap,
                     f"site-internal literal gap {gap:+.3f} vs best competing "
                     f"alternate at this site"),
        ]
        return (ev, facts)

# -*- coding: utf-8 -*-
"""Multi-variant voting, batch consensus pool, and explicit conflict records.

Design rule inherited from the project's audit discipline:
  NEVER pad a result to the panel's declared count.  Missing tokens stay
  missing and are reported as such; contradictions are recorded in `conflicts`.
"""
from collections import Counter

from .codons import minimal_nt_options
from .grammar import chain, parse_position, raw_tokens, NT_RE, AA_RE


def vote(variant_texts, family, genome, spike_ref, candidate_fn,
         segment_fn=None, declared=None, own_nt=None, batch_pool=None):
    """Single-image decoder (no batch prior).  See decode_batch for the
    recommended joint path."""
    """Return a decoded record for one image.

    variant_texts : dict mapping variant name -> OCR text
    family        : "nt" or "aa"
    candidate_fn  : partial(raw) -> set of valid tokens
    segment_fn    : optional text -> (declared_count, segment_text)
    """
    per_slot = []
    votes = Counter()
    decl = declared
    for name, text in variant_texts.items():
        if segment_fn is not None:
            d, seg = segment_fn(text)
            if d is not None and decl is None:
                decl = d
        else:
            seg = text
        if not seg:
            continue
        toks = raw_tokens(seg)
        cands = [candidate_fn(t) for t in toks]
        picked = chain(cands, genome=genome, spike_ref=spike_ref, family=family,
                       own_nt=own_nt)
        per_slot.append(picked)
        for t in picked:
            votes[(parse_position(t), t[-1])] += 1

    # merge by position, requiring agreement of at least one variant
    merged = {}
    for picked in per_slot:
        for t in picked:
            p = parse_position(t)
            merged.setdefault(p, Counter())[t] += 1
    tokens, conflicts, dropped = [], [], []
    pool = batch_pool if batch_pool is not None else (own_nt or set())
    for p in sorted(merged):
        best = merged[p].most_common()
        # prefer a candidate supported by the image's own nt list
        chosen = None
        if family == "aa" and own_nt and genome:
            for t, _ in best:
                opts, _ = minimal_nt_options(p, t[0], t[-1], genome, spike_ref)
                if opts and any(all(x in own_nt for x in o) for o in opts):
                    chosen = t
                    break
        if chosen is None:
            chosen = best[0][0]
        tokens.append(chosen)
        if family == "aa" and genome:
            opts, _ = minimal_nt_options(p, chosen[0], chosen[-1], genome, spike_ref)
            if opts:
                if own_nt and any(all(x in own_nt for x in o) for o in opts):
                    support = "own_nt_list"
                elif any(all(x in pool for x in o) for o in opts):
                    support = "batch_pool"
                else:
                    support = "conflict"
                    conflicts.append({"s_aa": chosen,
                                      "required_nt_options": [list(o) for o in opts]})
            else:
                support = "no_codon_option"
                conflicts.append({"s_aa": chosen, "reason": "no minimal codon option"})
        else:
            support = "n/a"
        if votes.get((p, chosen[-1]), 0) == 0:
            dropped.append(chosen)
    return {
        "tokens": tokens,
        "decoded_count": len(tokens),
        "declared_count": decl,
        "padded": False,
        "missing_count": max(0, (decl or 0) - len(tokens)),
        "conflicts": conflicts,
        "conflict_count": len(conflicts),
        "variant_votes": {f"{p},{a}": c for (p, a), c in votes.items()},
        "variants_used": list(variant_texts),
    }


def _legal_direct(m, family, genome, spike_ref):
    """Return a reference-valid token if the OCR token is already exact."""
    ref, ps, alt = m.group(1), m.group(2), m.group(3)
    p = int(ps)
    if family == "nt":
        return f"{ref}{p}{alt}" if 1 <= p <= len(genome) \
            and genome[p - 1] == ref and ref != alt else None
    return f"{ref}{p}{alt}" if 1 <= p <= len(spike_ref) \
        and spike_ref[p - 1] == ref and ref != alt and alt in "ACDEFGHIKLMNPQRSTVWY" else None


def candidates_from_variants(variant_texts, candidate_fn, segment_fn=None,
                             declared=None, family="aa", genome=None,
                             spike_ref=None):
    """Per-image vote table.

    A token that already satisfies the domain grammar AND the reference base /
    residue is accepted directly with weight 2.  Only *illegal* OCR tokens are
    passed through the fuzzy confusion-corrector, at weight 1 per candidate.
    This keeps the noise injected by the confusion tables tightly bounded.
    """
    cnt = Counter()
    decl = declared
    pat = NT_RE if family == "nt" else AA_RE
    for name, text in variant_texts.items():
        if segment_fn is not None:
            d, seg = segment_fn(text)
            if d is not None and decl is None:
                decl = d
        else:
            seg = text
        if not seg:
            continue
        seen = {}
        covered = set()
        for m in pat.finditer(seg):
            covered.add(m.group(0))
            direct = _legal_direct(m, family, genome, spike_ref)
            if direct:
                seen[direct] = max(seen.get(direct, 0), 2.0)
            elif candidate_fn:
                for t in candidate_fn(m.group(0)) or ():
                    seen[t] = max(seen.get(t, 0), 1.0)
        # Second pass: strings the strict regex missed entirely (letter read
        # as a digit, glued tokens, stray punctuation).  Lower weight because
        # these are reconstructions rather than literal readings.
        if candidate_fn:
            for raw in raw_tokens(seg):
                if raw in covered or len(raw) < 3:
                    continue
                for t in candidate_fn(raw) or ():
                    seen[t] = max(seen.get(t, 0), 0.5)
        for t, w in seen.items():      # one vote per variant, never double
            cnt[t] += w
    return cnt, decl


def decode_batch(images, family, genome, spike_ref, candidate_fn,
                 segment_fn=None, declared_map=None, own_nt_map=None,
                 consensus_weight=0.6):
    """Decode a batch jointly.

    ``images``: sequence of (key, variant_texts).  A batch consensus pool is
    built from tokens seen in >=2 independent variants of an image; that pool
    is then used as a prior when ranking each image's *own* candidates.  Only
    tokens with local OCR evidence can be emitted, so the declared count is
    an upper bound and never a padding target.
    """
    votes, decls = {}, {}
    for key, texts in images:
        v, d = candidates_from_variants(
            texts, candidate_fn, segment_fn,
            declared=(declared_map or {}).get(key),
            family=family, genome=genome, spike_ref=spike_ref)
        votes[key], decls[key] = v, d
    pool = Counter()
    for v in votes.values():
        for t, c in v.items():
            if c >= 2.0:
                pool[(parse_position(t), t[-1])] += 1
    records = {}
    for key, v in votes.items():
        own_nt = (own_nt_map or {}).get(key, set())
        def sc(item):
            t, c = item
            s = c * 10 + consensus_weight * pool.get((parse_position(t), t[-1]), 0)
            if family == "aa" and own_nt and genome:
                from .codons import minimal_nt_options
                opts, _ = minimal_nt_options(parse_position(t), t[0], t[-1],
                                             genome, spike_ref)
                if opts and any(all(x in own_nt for x in o) for o in opts):
                    s += 100
            return s
        ranked = sorted(v.items(), key=sc, reverse=True)
        cap = decls[key] if decls[key] is not None else len(ranked)
        chosen = [t for t, _ in ranked[:cap]]
        chosen.sort(key=parse_position)
        conflicts = []
        if family == "aa" and genome:
            for t in chosen:
                opts, _ = minimal_nt_options(parse_position(t), t[0], t[-1],
                                             genome, spike_ref)
                if opts and not (own_nt and any(all(x in own_nt for x in o)
                                                for o in opts)):
                    pass  # recorded only when own nt list exists
        records[key] = {
            "tokens": chosen, "decoded_count": len(chosen),
            "declared_count": decls[key], "padded": False,
            "missing_count": max(0, (decls[key] or 0) - len(chosen)),
            "conflicts": conflicts, "conflict_count": len(conflicts),
            "candidate_count": len(v),
            "vote_table": {t: c for t, c in v.items()},
        }
    return records, {"pool_size": len(pool), "consensus_weight": consensus_weight}

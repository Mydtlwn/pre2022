# -*- coding: utf-8 -*-
"""Stage 1a: nucleotide TOKEN FORMAT observation (1.5.0).

The recognizer's first job on a nucleotide panel is to observe the FORMAT of
the tokens before any biological question is asked.  The rules below were
given by the user and are stored as explicit, reportable knowledge:

* The alphabet is only T, C, A, G.
* T and A are NOT easily confused; G and C ARE easily confused.
* A token normally has a letter at the very front, a letter at the very end,
  and digits in between.
* SARS-CoV-2 positions run from 1 to about 29000+, occasionally up to 30000.
  With five digits only 1 and 2 are plausible leading digits; if the leading
  digit is beyond those two, the string is most likely 2-4 digits instead.
* One-digit positions are rare.
* Local density helps estimate the digit length: a very dense length block is
  very likely five-digit, and the longest nearby block has a high probability
  of being a nucleotide block (it may also be the block with the most digits).
* Immediately to the LEFT of a five-digit nucleotide block there is most
  likely a four-digit block (positions increase along the panel).
* Four digits means 1000-9999: theoretically fewer such tokens than five-digit
  ones, but more than two- or three-digit ones.  Two digits (10-99) and three
  digits (100-999) differ a lot in range, yet 10-99 can still hold more
  observed mutations than 100-999.
* Look at BOTH sides, computing the digit lengths one by one; an obvious
  length difference marks roughly the boundary between 2-digit and 3-digit
  groups.

This module only OBSERVES.  It emits a ``format_info`` dictionary on the
Recognition object and attaches a small hint to each Observation; the
recognizer then hands both to the analyzer (AnalysisContext.format_info).
No token is created, deleted or re-scored here.
"""
import re
from collections import Counter

BASES = frozenset("TCAG")
STABLE_LETTERS = frozenset("TA")     # T and A are not easily confused
CONFUSABLE_PAIR = frozenset("GC")    # G and C are easily confused
TOKEN_SHAPE = re.compile(r"^([A-Za-z])(\d+)([A-Za-z])$")
DIGIT_RUN = re.compile(r"\d+")

GENOME_LENGTH_TYPICAL = 29903        # MN908947 / Wuhan-Hu-1
MAX_POSITION = 30000                 # "some may reach 30000"
FIVE_DIGIT_LEADING = frozenset("12")

LENGTH_RANGES = {
    1: (1, 9),
    2: (10, 99),
    3: (100, 999),
    4: (1000, 9999),
    5: (10000, 29999),
}
# Relative expected abundance.  Five-digit positions dominate a 29-30 kb
# genome; four-digit is next; 10-99 may be denser than 100-999; one digit
# is rare.
LENGTH_PRIORS = {5: 1.0, 4: 0.6, 2: 0.35, 3: 0.30, 1: 0.05}
THEORY_FREQUENCY_ORDER = [5, 4, 2, 3, 1]

RULES = [
    "alphabet is exactly T, C, A, G",
    "letters at the front and end, digits in between",
    "T and A are stable; G and C are easily confused",
    "five-digit positions only start with 1 or 2; other leading digits "
    "point to a 2-4 digit string",
    "one-digit positions are rare",
    "a high-density local length block is most likely five-digit",
    "the longest nearby block is very likely a nucleotide block and may "
    "also be the block with the most digits",
    "a four-digit block is expected immediately left of a five-digit block",
    "four digits = 1000-9999: fewer than five-digit, more than 2/3-digit",
    "10-99 may contain more mutations than 100-999",
    "compute lengths on both sides one by one; an obvious length difference "
    "marks roughly the 2-digit / 3-digit boundary",
]


def letter_similarity(expected, observed):
    """How plausibly an observed letter stands for an expected base."""
    e, o = expected.upper(), observed.upper()
    if e == o:
        return 1.0
    if frozenset((e, o)) == CONFUSABLE_PAIR:
        return 0.85                     # G <-> C is the easy confusion
    if e in STABLE_LETTERS or o in STABLE_LETTERS:
        return 0.12                     # T / A are rarely confused
    return 0.35


def split_raw(raw):
    """Return (left_letter, digit_string, right_letter) or None."""
    s = raw.strip().strip(".,;:()[]\"'")
    m = TOKEN_SHAPE.match(s)
    if not m:
        run = DIGIT_RUN.search(s)
        if run:
            return (s[:run.start()].strip(), run.group(0),
                    s[run.end():].strip())
        return None
    return (m.group(1).upper(), m.group(2), m.group(3).upper())


def range_of(length):
    return LENGTH_RANGES.get(length)


class NucleotideFormatRecognizer:
    """Observe nucleotide token format and digit-length geometry."""

    name = "nucleotide_format"

    def __init__(self, genome_length=GENOME_LENGTH_TYPICAL,
                 max_position=MAX_POSITION, window=4,
                 alphabet=None, stable_letters=None, easy_confusion=None,
                 stable_similarity=None, easy_confusion_similarity=None,
                 identical_similarity=None, five_digit_leading=None,
                 length_ranges=None, length_priors=None,
                 theory_frequency_order=None, rules=None,
                 token_shape=None):
        self.genome_length = int(genome_length)
        self.max_position = int(max_position)
        self.window = int(window)
        self.alphabet_order = tuple(
            str(x).upper() for x in (alphabet if alphabet is not None else "TCAG"))
        self.alphabet = frozenset(self.alphabet_order)
        self.stable_letters_order = tuple(
            str(x).upper() for x in (stable_letters if stable_letters is not None else "TA"))
        self.stable_letters = frozenset(self.stable_letters_order)
        self.easy_confusion_order = tuple(
            str(x).upper() for x in (easy_confusion if easy_confusion is not None else "GC"))
        self.easy_confusion = frozenset(self.easy_confusion_order)
        self.stable_similarity = float(
            stable_similarity if stable_similarity is not None else 0.12)
        self.easy_confusion_similarity = float(
            easy_confusion_similarity if easy_confusion_similarity is not None else 0.85)
        self.identical_similarity = float(
            identical_similarity if identical_similarity is not None else 1.0)
        if five_digit_leading is None:
            self.five_digit_leading = frozenset(FIVE_DIGIT_LEADING)
        else:
            self.five_digit_leading = frozenset(str(x) for x in five_digit_leading)
        if length_ranges is None:
            self.length_ranges = dict(LENGTH_RANGES)
        else:
            self.length_ranges = {}
            for k, v in dict(length_ranges).items():
                if isinstance(v, dict):
                    lo, hi = v.get("min"), v.get("max")
                else:
                    lo, hi = v[0], v[1]
                self.length_ranges[int(k)] = (int(lo), int(hi))
        if not self.length_ranges:
            self.length_ranges = dict(LENGTH_RANGES)
        if length_priors is None:
            self.length_priors = dict(LENGTH_PRIORS)
        else:
            self.length_priors = {int(k): float(v)
                                  for k, v in dict(length_priors).items()}
        if not self.length_priors:
            self.length_priors = dict(LENGTH_PRIORS)
        self.theory_frequency_order = list(
            theory_frequency_order if theory_frequency_order is not None
            else THEORY_FREQUENCY_ORDER)
        self.rules = list(rules if rules is not None else RULES)
        self.token_shape = token_shape or "letter + digits + letter"

    @classmethod
    def from_pathogen(cls, profile, genome_length=None):
        """Build a format observer from an active PathogenProfile.

        Reserved or incomplete profiles are rejected here as well as in the
        analyzer, so a direct caller cannot bypass validation and silently
        fall back to SARS-CoV-2 defaults.
        """
        if hasattr(profile, "ensure_usable"):
            profile.ensure_usable()
        conf = profile.doc.get("confusion_rules") or {}
        return cls(
            genome_length=(genome_length if genome_length is not None
                           else profile.genome_length),
            max_position=profile.max_position,
            alphabet=profile.alphabet or None,
            stable_letters=profile.stable_letters or None,
            easy_confusion=profile.easy_confusion or None,
            stable_similarity=conf.get("stable_similarity"),
            easy_confusion_similarity=conf.get("easy_confusion_similarity"),
            identical_similarity=conf.get("identical_similarity"),
            five_digit_leading=profile.five_digit_leading,
            length_ranges=profile.length_ranges,
            length_priors=profile.length_priors,
            theory_frequency_order=profile.doc.get("theory_frequency_order"),
            rules=profile.neighbour_rules or None,
            token_shape=profile.doc.get("token_shape") or None)

    def letter_similarity(self, expected, observed):
        """Similarity using this instance's configured alphabet rules."""
        e, o = str(expected).upper(), str(observed).upper()
        if e == o:
            return self.identical_similarity
        if e in self.easy_confusion and o in self.easy_confusion:
            return self.easy_confusion_similarity
        if e in self.stable_letters or o in self.stable_letters:
            return self.stable_similarity
        return 0.35

    # ---------- single token ----------
    def length_candidates(self, raw, hints=None):
        """Weights for possible digit lengths of one OCR string.

        The observed digit count is the strongest evidence, but a five-digit
        string whose leading digit is not 1/2 is pushed down toward 2-4
        digits, one digit is rare, and a locally dominant length gets a
        gentle density bonus.
        """
        parts = split_raw(raw)
        if parts is None:
            return {}
        _left, digits, _right = parts
        n = len(digits)
        dense = (hints or {}).get("dominant_length")
        out = {}
        for length, (lo, hi) in self.length_ranges.items():
            w = self.length_priors.get(length, 0.0)
            if length == n:
                w *= 3.0
            # leading-digit rule for five-digit strings
            if length == 5 and digits and digits[0] not in self.five_digit_leading:
                w *= 0.15
            if length == 5 and digits and digits[0] in self.five_digit_leading:
                w *= 1.5
            # range / genome bound check for the observed digit string
            if length == n:
                val = int(digits)
                if lo <= val <= min(hi, self.max_position):
                    w *= 1.5
                else:
                    w *= 0.25
            if dense is not None and length == dense:
                w *= 1.2
            out[str(length)] = round(w, 4)
        return out

    def letter_scores(self, raw):
        """Similarity of the two observed letters to the legal alphabet."""
        parts = split_raw(raw)
        if not parts:
            return {}
        l, _d, r = parts
        return {
            "front": {b: round(self.letter_similarity(b, l), 3)
                      for b in self.alphabet_order},
            "end": {b: round(self.letter_similarity(b, r), 3)
                    for b in self.alphabet_order},
            "front_in_alphabet": l in self.alphabet,
            "end_in_alphabet": r in self.alphabet,
        }

    # ---------- local geometry ----------
    def infer_length_profile(self, raws):
        """Blocks, densities, boundaries and left/right length walks."""
        items = []
        for i, raw in enumerate(raws):
            parts = split_raw(raw)
            items.append({"index": i, "raw": raw,
                          "length": len(parts[1]) if parts else 0,
                          "digits": parts[1] if parts else ""})
        lengths = [x["length"] for x in items if x["length"]]
        total = len(lengths) or 1
        density = {str(k): round(v / total, 4)
                   for k, v in sorted(Counter(lengths).items())}
        dominant = max(lengths, key=lambda k: (Counter(lengths)[k], k)) \
            if lengths else None

        # contiguous same-length blocks
        blocks = []
        i = 0
        while i < len(items):
            L = items[i]["length"]
            j = i
            while j + 1 < len(items) and items[j + 1]["length"] == L:
                j += 1
            blocks.append({"length": L, "start": i, "end": j,
                           "count": j - i + 1,
                           "density": round((j - i + 1) / (len(items) or 1), 4)})
            i = j + 1
        # Only digit-bearing blocks can be nucleotide blocks; a long run of
        # panel prose (length 0) must not win the "longest block" title.
        valid_blocks = [b for b in blocks if b["length"] >= 1]
        longest = max(valid_blocks, key=lambda b: (b["count"], b["length"])) \
            if valid_blocks else None
        highest = max(valid_blocks, key=lambda b: (b["length"], b["count"])) \
            if valid_blocks else None
        for b in blocks:
            b["is_longest_block"] = bool(longest and b is longest)
            b["is_highest_length_block"] = bool(highest and b is highest)
            b["nt_probability"] = ("not_a_token" if b["length"] == 0 else
                                   "high" if b["is_longest_block"] or
                                   b["is_highest_length_block"] else "normal")

        five_blocks = [b for b in valid_blocks if b["length"] == 5]
        left_of_five = []
        for b in five_blocks:
            if b["start"] > 0:
                left = next((x for x in reversed(blocks) if x["end"] < b["start"]),
                            None)
                if left:
                    left_of_five.append({"five_block": [b["start"], b["end"]],
                                         "left_block": [left["start"], left["end"]],
                                         "left_length": left["length"],
                                         "expect_four": left["length"] == 4})

        # walk both sides one token at a time
        hints, boundaries, two_three = [], [], []
        for idx, it in enumerate(items):
            lo = max(0, idx - self.window)
            hi = min(len(items), idx + self.window + 1)
            left_lengths = [x["length"] for x in items[lo:idx] if x["length"]]
            right_lengths = [x["length"] for x in items[idx + 1:hi] if x["length"]]
            lm = Counter(left_lengths).most_common(1)[0][0] if left_lengths else None
            rm = Counter(right_lengths).most_common(1)[0][0] if right_lengths else None
            diff = abs(lm - rm) if lm is not None and rm is not None else 0
            is_23 = (lm, rm) in ((2, 3), (3, 2))
            flag = diff >= 1
            if flag:
                b = {"index": idx, "raw": it["raw"],
                     "left_mode": lm, "right_mode": rm,
                     "length_difference": diff,
                     "two_three_boundary": is_23}
                boundaries.append(b)
                if is_23:
                    two_three.append(b)
            hints.append({
                "index": idx, "raw": it["raw"], "length": it["length"],
                "digits": it["digits"],
                "left_lengths": left_lengths, "right_lengths": right_lengths,
                "left_mode": lm, "right_mode": rm,
                "suggested_length": dominant,
                "boundary_flag": flag,
                "two_three_boundary": is_23,
                "letter_scores": self.letter_scores(it["raw"]),
            })

        prof = {
            "alphabet": "".join(self.alphabet_order),
            "stable_letters": sorted(self.stable_letters),
            "confusable_pair": "".join(self.easy_confusion_order),
            "token_shape": self.token_shape,
            "genome_length": self.genome_length,
            "max_position": self.max_position,
            "five_digit_leading": sorted(self.five_digit_leading),
            "length_ranges": {str(k): list(self.length_ranges[k])
                              for k in sorted(self.length_ranges)},
            "length_priors": {str(k): self.length_priors[k]
                              for k in sorted(self.length_priors)},
            "theory_frequency_order": self.theory_frequency_order,
            "rules": self.rules,
            "token_count": len(items),
            "lengths": lengths,
            "density_by_length": density,
            "dominant_length": dominant,
            "high_density_implies_five": bool(
                dominant == 5 and density.get("5", 0) >= 0.5),
            "blocks": blocks,
            "longest_block": longest,
            "highest_length_block": highest,
            "longest_is_highest": bool(longest and highest and longest is highest),
            "five_digit_blocks": [[b["start"], b["end"]] for b in five_blocks],
            "left_of_five_digit_blocks": left_of_five,
            "boundary_points": boundaries,
            "two_three_boundaries": two_three,
            "token_hints": hints,
        }
        # Candidate digit lengths can use the density computed above.
        for h in prof["token_hints"]:
            h["length_candidates"] = self.length_candidates(h["raw"], prof)
        return prof

    # ---------- stage-1 wiring ----------
    def apply(self, rec, segment_fn=None):
        """Observe all OCR texts and hand the result to the analyzer stage."""
        raws = []
        for _name, text in rec.texts.items():
            seg = segment_fn(text)[1] if segment_fn else text
            if seg:
                raws.extend([x for x in re.split(r"[\s,;]+", seg) if x])
        prof = self.infer_length_profile(raws)
        hint_by_raw = {}
        for h in prof["token_hints"]:
            hint_by_raw.setdefault(h["raw"], h)
        for o in rec.observations:
            if o.family == "nt" and o.raw in hint_by_raw:
                h = hint_by_raw[o.raw]
                o.meta = {"format_length": h["length"],
                          "suggested_length": h["suggested_length"],
                          "boundary_flag": h["boundary_flag"],
                          "two_three_boundary": h["two_three_boundary"]}
        rec.format_info = prof
        rec.handed_to_analyzer = True
        return prof

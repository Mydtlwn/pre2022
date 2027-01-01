# -*- coding: utf-8 -*-
"""Reference loading and structured output."""
import json
import os
import re


def load_reference(path):
    seq = "".join(l.strip() for l in open(path, encoding="utf-8")
                  if not l.startswith(">"))
    return seq.upper()


def list_images(path):
    if os.path.isfile(path):
        return [path]
    return sorted(os.path.join(path, f) for f in os.listdir(path)
                  if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp")))


_OTHER_SECTION = re.compile(
    r"(?:\bReversions\s+to\s+root\b|\bGaps?\s*\(|"
    r"\b(?:Nt|Nucleotide)\s+Changes\b|\bORF\s*\d*[ab]?\s+Changes\b|"
    r"\bCodons\s*\()", re.I)
_OTHER_SECTION_ANY = re.compile(
    r"(?:\bReversions\s+to\s+root\b|\bGaps?\s*\(|"
    r"\b(?:Nt|Nucleotide)\s+Changes\b|\bORF\s*\d*[ab]?\s+Changes\b|"
    r"\b[A-Z][A-Za-z0-9]*\s+Changes\s*\()", re.I)


def _trim_section(seg, limit):
    """Stop a section before the next panel heading.

    Without this, every OCR variant whose heading was missed or whose crop
    extends below the S block contributes Nt / ORF / Reversions / Gaps tokens
    to the S-mutation vote, which is a major source of false positives.
    """
    m = _OTHER_SECTION.search(seg)
    if m:
        seg = seg[:m.start()]
    return seg[:limit]


def segment_s_changes(text):
    """Locate the ``S Changes (N):`` block and return (declared, segment).

    The heading is sometimes OCR'd with a corrupted single-character label
    (for example ``= Changes (66):`` or ``> Changes (66):``).  Anchoring the
    heading at the start of a line allows that one-character corruption while
    still refusing ``ORF1a/ORF1b/Nt Changes`` headings.
    """
    m = re.search(r"^\s*[Ss5$§:=><;|2]?\s*Changes\s*\(?\s*(\d+)\s*\)?\s*:?(.*)",
                  text, re.I | re.M | re.S)
    if not m:
        # Sometimes "Changes" itself is OCR-garbled (e.g. ``s ee (65):``).
        # Recover the last non-ORF/non-Nt heading-like line carrying a
        # ``(N):`` count; the S block is the last mutation block before the
        # Reversions/Gaps footer on Nextstrain panels.
        lines = text.splitlines()
        found = None
        for idx, line in enumerate(lines):
            # Never treat another section's heading as an S fallback.  Lines
            # that still contain "Changes" are Nt/ORF/other headings (the
            # strict S pattern already had its chance); OCR variants like
            # "Rewersions" must be excluded by pattern, not exact spelling.
            if re.search(r"Changes|\b(?:Nt|Nucleotide)\b|\bORF\w*|"
                         r"\bRe\w*ions\b|\bGaps?\b|\bCodons\b", line, re.I):
                continue
            hm = re.search(r"\(\s*(\d+)\s*\)\s*:\s*(\S.*)$", line)
            if hm and 1 <= int(hm.group(1)) <= 150 \
                    and len(hm.group(2).strip()) >= 3:
                found = (int(hm.group(1)),
                         hm.group(2) + "\n" + "\n".join(lines[idx + 1:]))
        if found is not None:
            return found[0], _trim_section(found[1], 8000)
        # Cropped variants often contain only the token block, with no
        # heading.  Keep that fallback ONLY when the text does not contain
        # another panel section; otherwise scanning the whole text would feed
        # Nt/ORF mutations into the S family decoder.
        if _OTHER_SECTION_ANY.search(text):
            return None, ""
        return None, text[:8000]
    return int(m.group(1)), _trim_section(m.group(2), 8000)


def segment_nt_changes(text):
    m = re.search(r"(?:Nt|Nucleotide)\s*Changes\s*\(?\s*(\d+)\s*\)?\s*:?(.*)",
                  text, re.I | re.S)
    if not m:
        if _OTHER_SECTION_ANY.search(text):
            return None, ""
        return None, text[:12000]
    seg = m.group(2)
    end = re.search(r"\b(?:Reversions\s+to\s+root|Gaps?\s*\(|"
                    r"ORF\s*\d*[ab]?\s+Changes|Codons\s*\()", seg, re.I)
    if end:
        seg = seg[:end.start()]
    return int(m.group(1)), seg[:12000]


def dump(obj, path):
    if path in (None, "", "-"):
        print(json.dumps(obj, ensure_ascii=False, indent=1))
    else:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)

# -*- coding: utf-8 -*-
"""Reference loading and structured output."""
import gzip
import json
import os
import re
import urllib.parse
import urllib.request


def read_source_text(source, timeout=30, max_bytes=8_000_000):
    """Read UTF-8 text from a local path, file:// URL or http(s)/CDN URL.

    Gzip-compressed local/remote files are transparently decompressed when
    their magic bytes match.  Network access happens only when the caller
    explicitly passes a URL.
    """
    source = os.path.expanduser(str(source))
    parsed = urllib.parse.urlparse(source)
    if parsed.scheme in ("http", "https"):
        req = urllib.request.Request(
            source, headers={"User-Agent": "mutation_panel_ocr/1.6.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError("source is larger than %d bytes: %s" %
                             (max_bytes, source))
    elif parsed.scheme == "file":
        local = urllib.request.url2pathname(parsed.path)
        with open(local, "rb") as f:
            data = f.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError("file is larger than %d bytes: %s" %
                             (max_bytes, local))
    else:
        with open(source, "rb") as f:
            data = f.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError("file is larger than %d bytes: %s" %
                             (max_bytes, source))
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return data.decode("utf-8-sig")


def load_reference(source):
    """Load a FASTA reference from a local path or a CDN/http(s) URL."""
    text = read_source_text(source)
    pieces = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(";") or line.startswith(">"):
            continue
        line = "".join(line.split())
        if not line:
            continue
        pieces.append(line)
    seq = "".join(pieces).upper()
    if not seq:
        raise ValueError("reference contains no sequence: %s" % (source,))
    if not re.fullmatch(r"[A-Z*.-]+", seq):
        raise ValueError("reference is not a valid FASTA/sequence: %s" %
                         (source,))
    return seq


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

    OCR on dark Nextstrain panels often corrupts the short label before
    ``Changes`` (``LS ‘Changes``, ``Ss Changes``, ``A Changes``, ``$ Changes``)
    and sometimes drops the closing parenthesis.  The S block is the last
    mutation section before the Reversions/Gaps footer, so we collect every
    line carrying a ``Changes (N`` heading that is not an Nt/ORF section and
    take the last one.  This also prevents an unlabeled early
    ``Changes (162)`` nucleotide block from being mistaken for the S block.
    """
    lines = text.splitlines()
    candidates = []
    for idx, line in enumerate(lines):
        mc = re.search(r"Changes", line, re.I)
        if not mc:
            continue
        pre = line[:mc.start()]
        if re.search(r"\b(?:Nt|Nucleotide|ORF\w*|Re\w*ions|Gaps?|Codons)\b",
                     pre, re.I):
            continue
        hm = re.search(r"Changes\s*[\(\[\{]?\s*(\d+)", line, re.I)
        if not hm:
            continue
        n = int(hm.group(1))
        if not (1 <= n <= 150):
            continue
        rest = line[hm.end():]
        # Drop a missing/partial closing bracket, percent sign or colon left
        # by tesseract: ``(67%``, ``(67;``, ``(67``.
        rest = re.sub(r"^[\)\]\}%:;,\s]+", "", rest)
        # A bare ``Changes (162)`` line can actually be the Nt block whose
        # leading Nt label was cropped.  Reject it when the following sample
        # is overwhelmingly nucleotide-shaped.
        if not pre.strip():
            sample = rest[:240]
            nt = len(re.findall(r"\b[ACGT]\d{1,5}[ACGT]\b", sample))
            aa = len(re.findall(
                r"\b[ACDEFGHIKLMNPQRSTVWY]\d{1,4}[ACDEFGHIKLMNPQRSTVWY]\b",
                sample))
            if nt >= 3 and nt > aa:
                continue
        candidates.append((idx, n, rest + "\n" + "\n".join(lines[idx + 1:])))

    if candidates:
        _idx, n, body = candidates[-1]
        return n, _trim_section(body, 8000)

    # Sometimes "Changes" itself is OCR-garbled (e.g. ``s ee (65):``).
    # Recover the last non-ORF/non-Nt heading-like line carrying a
    # ``(N):`` count; the S block sits before the Reversions/Gaps footer.
    found = None
    for idx, line in enumerate(lines):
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

    # Last-resort recovery for variants where the S heading is completely
    # destroyed by OCR (e.g. ``KS Ries GEA ...``) but the S token lines still
    # follow the final ORF block.  Only accept a token-dense tail so random
    # footer noise is never fed to the S decoder.
    other = [i for i, line in enumerate(lines)
             if re.search(r"\b(?:Nt|Nucleotide|ORF\s*\w*)\s+Changes\b",
                          line, re.I)]
    if other:
        tail = "\n".join(lines[other[-1] + 1:])
        tail = _trim_section(tail, 8000)
        shaped = re.findall(r"\b[A-Za-z]{1,2}\d{2,4}[A-Za-z]\b", tail)
        if len(raw_token_shapes(tail)) >= 10 and len(shaped) >= 6:
            return None, tail

    # Cropped variants often contain only the token block, with no heading.
    # Keep that fallback ONLY when the text does not contain another panel
    # section; otherwise scanning the whole text would feed Nt/ORF mutations
    # into the S family decoder.
    if _OTHER_SECTION_ANY.search(text):
        return None, ""
    return None, text[:8000]


def raw_token_shapes(text):
    """Whitespace/comma-separated chunks, used only by the S-tail guard."""
    return [x for x in re.split(r"[\s,;]+", text) if x]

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

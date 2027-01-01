#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Learn a cross-image spike-position prior from a batch of panel screenshots.

This is unsupervised consensus over OCR outputs of the SAME layout, not an
answer key: positions that survive in several independent screenshots are the
stable accumulated-change sites of that lineage's panel.  The target image
should be excluded when the prior is used for an honest evaluation.

    python3 build_position_prior.py --images ./shots --out position_prior.json
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import Counter
from PIL import Image
from core import codons, io_utils, layout, preprocess, engines


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--images", required=True)
    p.add_argument("--reference", default="ref.fasta")
    p.add_argument("--box", default="540,565,1660,675")
    p.add_argument("--out", required=True)
    p.add_argument("--variants", default="v5_gray,v4_inv_bin")
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--limit", type=int, default=0)
    a = p.parse_args()

    genome = io_utils.load_reference(a.reference).upper()
    sref = codons.spike_reference(genome)
    paths = io_utils.list_images(a.images)
    if a.limit:
        paths = paths[:a.limit]
    box = tuple(int(x) for x in a.box.split(",")) if a.box.lower() != "none" else None
    want = set(a.variants.split(","))
    counts = Counter()
    for path in paths:
        im = Image.open(path)
        vs = {n: v for n, v in preprocess.make_variants(im, box=box) if n in want}
        texts = engines.run("tesseract", list(vs.values()), psm=6, workers=1)
        for txt in texts:
            for pos, _alt, _tok in layout.scan_flow(
                    txt, sref, segment_fn=io_utils.segment_s_changes):
                counts[pos] += 1
        print("  learned", os.path.basename(path), flush=True)
    out = {"source": "cross-image OCR consensus (unsupervised)",
           "images": len(paths), "variants": sorted(want),
           "distinct_positions": len(counts),
           "positions": {str(k): v for k, v in sorted(counts.items())}}
    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("prior written", a.out, "distinct positions", len(counts))


if __name__ == "__main__":
    main()

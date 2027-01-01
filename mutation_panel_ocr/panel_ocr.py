#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI for domain-constrained OCR of Nextstrain mutation-panel screenshots.

Example
-------
python3 panel_ocr.py --images ./shots --reference ref.fasta \
    --family aa --out decoded.json

Only open, locally-runnable dependencies are required.  No network calls,
no external OCR service: everything runs on the input images plus the
reference genome supplied by the caller.
"""
import argparse
import functools
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import __version__, codons, consensus, engines, grammar, io_utils, layout, preprocess


def process_one(path, args, genome, spike_ref):
    from PIL import Image
    im = Image.open(path)
    box = (tuple(int(x) for x in args.box.split(","))
           if args.box and args.box.lower() != "none" else None)
    variants = dict(preprocess.make_variants(im, box=box))
    texts = {}
    for psm in (6, 4):
        names = list(variants)
        outs = engines.run(args.backend, [variants[n] for n in names],
                           psm=psm, workers=1, whitelist=args.whitelist)
        for n, t in zip(names, outs):
            texts[f"{n}_psm{psm}"] = t
    own_nt = set()
    if args.family == "aa" and args.use_nt_segment:
        d_nt, seg_nt = io_utils.segment_nt_changes(
            max(texts.values(), key=len))
        cf_nt = functools.partial(grammar.nt_candidates, genome=genome)
        rec_nt = consensus.vote({"raw": seg_nt}, "nt", genome, spike_ref,
                                cf_nt)
        own_nt = set(rec_nt["tokens"])
    return os.path.basename(path), texts, own_nt


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--images", required=True, help="image file or directory")
    p.add_argument("--reference", required=True, help="MN908947 full genome fasta")
    p.add_argument("--family", choices=("aa", "nt"), default="aa")
    p.add_argument("--backend", default="tesseract",
                   help=f"OCR backend ({', '.join(engines.available())})")
    p.add_argument("--box", default="540,565,1660,675",
                   help="panel crop x1,y1,x2,y2; default fits the 1920x993 "
                        "Nextstrain S-Changes panel. Pass 'none' for full image")
    p.add_argument("--out", default="-", help="output json, '-' for stdout")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--limit", type=int, default=0, help="only first N images")
    p.add_argument("--use-nt-segment", action="store_true",
                   help="also decode the Nt Changes block for aa support")
    p.add_argument("--consensus-weight", type=float, default=0.6)
    p.add_argument("--decoder", choices=("v1", "v2"), default="v2",
                   help="v2 adds the glued-token flow-scan decoder")
    p.add_argument("--position-prior",
                   help="JSON with a positions->count map learned from other "
                        "screenshots of the same panel layout")
    p.add_argument("--prior-min-count", type=int, default=2)
    p.add_argument("--whitelist", action="store_true",
                   help="restrict tesseract to a mutation-token alphabet "
                        "(off by default; degrades dark TA.1 panels)")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args()

    genome = io_utils.load_reference(a.reference)
    spike_ref = codons.spike_reference(genome)
    paths = io_utils.list_images(a.images)
    if a.limit:
        paths = paths[:a.limit]
    if not paths:
        p.error("no images found")
    with ThreadPoolExecutor(a.workers) as ex:
        triples = list(ex.map(functools.partial(process_one, args=a,
                                                genome=genome,
                                                spike_ref=spike_ref), paths))
    seg_fn = (io_utils.segment_s_changes if a.family == "aa"
              else io_utils.segment_nt_changes)
    cf = (functools.partial(grammar.aa_candidates, spike_ref=spike_ref)
          if a.family == "aa"
          else functools.partial(grammar.nt_candidates, genome=genome))
    prior = None
    if a.position_prior:
        pj = json.load(open(a.position_prior, encoding="utf-8"))
        mx = max(pj.get("positions", {}).values()) or 1
        prior = {int(k): v / mx for k, v in pj["positions"].items()
                 if v >= a.prior_min_count}
    flow_fn = (functools.partial(layout.flow_candidates, spike_ref=spike_ref,
                                 segment_fn=seg_fn, pos_prior=prior)
               if a.family == "aa" and a.decoder == "v2" else None)
    records, meta = consensus.decode_batch(
        [(name, texts) for name, texts, _ in triples], a.family,
        genome, spike_ref, cf, segment_fn=seg_fn,
        own_nt_map={name: own for name, _, own in triples},
        consensus_weight=a.consensus_weight, flow_fn=flow_fn,
        position_prior=prior)
    recs = []
    for name, _, _ in triples:
        r = dict(records[name]); r["image"] = name
        recs.append(r)
    out = {
        "tool": "mutation_panel_ocr", "version": __version__,
        "family": a.family, "backend": a.backend, "decoder": a.decoder,
        "image_count": len(recs), "batch_pool_size": meta["pool_size"],
        "position_prior_size": len(prior) if prior else 0,
        "consensus_weight": meta["consensus_weight"],
        "total_tokens": sum(len(r["tokens"]) for r in recs),
        "total_declared": sum(r["declared_count"] or 0 for r in recs),
        "total_conflicts": sum(r["conflict_count"] for r in recs),
        "images": recs,
    }
    io_utils.dump(out, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

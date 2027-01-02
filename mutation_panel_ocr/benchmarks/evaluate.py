#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Reproducible evaluation on SW.2.1 batch-1 screenshots.

Gold standard: the 63 audited ``s_aa_mutations`` lists in
``AI_Chat/AI_public.yml`` (each verified against its panel's
``S Changes (N)`` count).
General-OCR baseline: raw tesseract text plus a plain regex, i.e. the kind of
output a generic OCR service returns before any domain knowledge is applied.
The main result is produced through the SAME three-stage path the CLI uses:
recognizer -> analyzer layers -> layered voter.

Run from the repository root:
    python3 mutation_panel_ocr/benchmarks/evaluate.py
"""
import argparse
import functools
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
ROOT = os.path.dirname(PKG)
sys.path.insert(0, PKG)
from analyzer import default_analyzers
from core import codons, consensus, grammar, io_utils, layout
from recognizer import RecognizerPipeline
from voting import LayeredVoter

AA_RE = re.compile(r"\b([ACDEFGHIKLMNPQRSTVWY])(\d{1,4})([ACDEFGHIKLMNPQRSTVWY*])\b")


def regex_tokens(text):
    seg = io_utils.segment_s_changes(text)[1] or text
    return {f"{m.group(1)}{int(m.group(2))}{m.group(3)}"
            for m in AA_RE.finditer(seg)}


def score(pred_sets, gold_sets):
    """Token F1 plus the two error-class metrics requested in the OCR chat.

    site_hit_rate   = how many gold SITES were recovered (site correct,
                      residue may still be wrong)
    residue_accuracy = of those recovered sites, how many also have the
                      correct alternate residue
    Same-site wrong-residue errors (e.g. F456I for F456L) therefore show up
    as a residue-accuracy drop instead of hiding inside a full token count.
    """
    tp = fp = fn = exact = site_hits = gold_sites = 0
    for p, g in zip(pred_sets, gold_sets):
        tp += len(p & g); fp += len(p - g); fn += len(g - p)
        exact += (p == g)
        if re.match(r"^[A-Z]\d+[A-Z*]$", next(iter(g), "")):
            ps = {int(re.search(r"\d+", t).group()) for t in p}
            gs = {int(re.search(r"\d+", t).group()) for t in g}
            site_hits += len(ps & gs); gold_sites += len(gs)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    return {"precision": round(prec, 4), "recall": round(rec, 4),
            "f1": round(f1, 4), "tp": tp, "fp": fp, "fn": fn,
            "site_hit_rate": round(site_hits / gold_sites, 4) if gold_sites else None,
            "residue_accuracy": round(tp / site_hits, 4) if site_hits else None,
            "exact_images": exact, "images": len(gold_sets)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ocr-text", default=os.path.join(HERE, "ocr_text_cache.json"),
                    help="cached raw OCR texts of the screenshots")
    ap.add_argument("--gold", default=os.path.join(ROOT, "AI_Chat", "AI_public.yml"))
    ap.add_argument("--reference", default=os.path.join(ROOT, "ref.fasta"))
    ap.add_argument("--out", default=os.path.join(HERE, "BENCHMARK.json"))
    ap.add_argument("--analysis-weight", type=float, default=1.0)
    ap.add_argument("--literal-weight", type=float, default=1.5)
    ap.add_argument("--spectrum-weight", type=float, default=1.0)
    ap.add_argument("--convergent-weight", type=float, default=1.0)
    ap.add_argument("--no-priors", action="store_true")
    a = ap.parse_args()

    import yaml
    genome = io_utils.load_reference(a.reference).upper()
    sref = codons.spike_reference(genome)
    doc = yaml.safe_load(open(a.gold, encoding="utf-8"))
    gold_rows = {int(e["index"]): set(e["s_aa_mutations"])
                 for e in doc["hunyuan_part"]["entries"]
                 if e.get("s_aa_mutations")}
    raw = json.load(open(a.ocr_text, encoding="utf-8"))
    texts = {}
    for fn, vs in raw.items():
        m = re.search(r"SW2\.1_(\d+)_", fn)
        if m:
            texts[int(m.group(1))] = vs
    ids = sorted(set(gold_rows) & set(texts))
    g = [gold_rows[i] for i in ids]

    # Baseline 1: one generic OCR pass + plain regex
    b1 = [regex_tokens(texts[i].get("b_szone", "")) for i in ids]
    # Baseline 2: all generic OCR variants pooled + plain regex
    b2 = [set().union(*(regex_tokens(t) for t in texts[i].values())) for i in ids]

    # Three-stage path: recognizer -> analyzer -> layered voter
    pipe = RecognizerPipeline(genome, sref, family="aa",
                              segment_fn=io_utils.segment_s_changes,
                              decoder="v2",
                              spectrum_weight=0.0 if a.no_priors else a.spectrum_weight,
                              convergent_weight=0.0 if a.no_priors else a.convergent_weight)
    recs = [pipe.recognize_texts(str(i), texts[i],
                                 declared=len(gold_rows[i])) for i in ids]
    voter = LayeredVoter(genome, sref, "aa",
                         analyzer=default_analyzers(),
                         analysis_weight=a.analysis_weight,
                         literal_weight=a.literal_weight)
    records, meta = voter.decode_batch(recs)
    ours = [set(records[str(i)]["tokens"]) for i in ids]

    # Legacy monolithic consensus (1.1 path), kept as an internal control
    cf = functools.partial(grammar.aa_candidates, spike_ref=sref)
    flow_fn = functools.partial(layout.flow_candidates, spike_ref=sref,
                                segment_fn=io_utils.segment_s_changes)
    legacy, _ = consensus.decode_batch(
        list(texts.items()), "aa", genome, sref, cf,
        segment_fn=io_utils.segment_s_changes,
        declared_map={k: len(v) for k, v in gold_rows.items()},
        consensus_weight=0.6, flow_fn=flow_fn)
    legacy_sets = [set(legacy[i]["tokens"]) for i in ids]

    out = {
        "gold_source": "AI_Chat/AI_public.yml hunyuan_part.s_aa_mutations (audited)",
        "images": len(ids), "gold_tokens": sum(len(x) for x in g),
        "architecture": "recognizer / analyzer / layered_voter",
        "layers": meta["layers"], "analysis_weight": meta["analysis_weight"],
        "literal_weight": meta["literal_weight"],
        "spectrum_weight": 0.0 if a.no_priors else a.spectrum_weight,
        "convergent_weight": 0.0 if a.no_priors else a.convergent_weight,
        "prior_tokens_boosted": sum(r.prior_info.get("tokens_boosted", 0)
                                    for r in recs),
        "consensus_pool_size": meta["pool_size"],
        "baselines": {
            "generic_ocr_single_pass_regex": score(b1, g),
            "generic_ocr_multivariant_regex": score(b2, g),
        },
        "legacy_consensus_1_1": score(legacy_sets, g),
        "mutation_panel_ocr": score(ours, g),
        "per_image": [{"index": i, "gold": len(gold_rows[i]),
                       "generic": len(b1[k]), "our": len(ours[k])}
                      for k, i in enumerate(ids)],
    }
    json.dump(out, open(a.out, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "per_image"},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

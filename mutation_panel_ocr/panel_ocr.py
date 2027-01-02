#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI for domain-constrained OCR of Nextstrain mutation-panel screenshots.

Architecture (1.7.0)
---------------------
  recognizer/ : image variants, OCR engines, glued-token flow and crawled
                mutation-regularity priors; OBSERVES and re-ranks sightings
  analyzer/   : nucleotide site, amino-acid site, native/altered residue
                plausibility, glycosylation / deglycosylation, charge and
                other physicochemical properties; ANSWERS QUESTIONS
  voting/     : layered hard screen + evidence-weighted vote + one alternate
                per site; SELECTS the most probable tokens and explains them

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

from analyzer import (default_analyzers, load_pathogen, describe_all,
                      create_pathogen_config, PathogenConfigError,
                      DEFAULT_PATHOGEN)
from core import __version__, codons, consensus, engines, grammar, io_utils, layout, preprocess
from recognizer import (MutationPriors, RecognitionNotes, RecognizerPipeline,
                        available_versions)
from voting import LayeredVoter


def process_one(path, args, genome, spike_ref, pipeline):
    rec = pipeline.recognize_image(path)
    own_nt = set()
    if args.family == "aa" and not args.no_nt_segment:
        d_nt, seg_nt = io_utils.segment_nt_changes(
            max(rec.texts.values(), key=len))
        cf_nt = functools.partial(grammar.nt_candidates, genome=genome)
        rec_nt = consensus.vote({"raw": seg_nt}, "nt", genome, spike_ref,
                                cf_nt)
        own_nt = set(rec_nt["tokens"])
    return rec, own_nt


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--images", help="image file or directory (required for analysis)")
    p.add_argument("--reference", "--reference-fasta", dest="reference", default=None,
                   help="reference genome FASTA: local path, file://, or "
                        "http(s)/CDN URL; optional if the pathogen config "
                        "supplies reference_fasta/reference_path/reference_url")
    p.add_argument("--family", choices=("aa", "nt"), default="aa")
    p.add_argument("--backend", default="tesseract",
                   help=f"OCR backend ({', '.join(engines.available())})")
    p.add_argument("--box", default="540,565,1660,675",
                   help="panel crop x1,y1,x2,y2; default fits the 1920x993 "
                        "Nextstrain S-Changes panel. Pass 'none' for full image")
    p.add_argument("--out", default="-", help="output json, '-' for stdout")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--limit", type=int, default=0, help="only first N images")
    p.add_argument("--no-nt-segment", action="store_true",
                   help="disable the Nt Changes block as aa codon evidence "
                        "(enabled by default since 1.2.2)")
    p.add_argument("--consensus-weight", type=float, default=0.6)
    p.add_argument("--analysis-weight", type=float, default=1.0,
                   help="weight of the analyzer evidence in the final vote")
    p.add_argument("--flow-weight", type=float, default=0.5,
                   help="weight of flow-scan reconstructions relative to "
                        "direct OCR readings (default 0.5)")
    p.add_argument("--min-support", type=float, default=0.5,
                   help="minimum local OCR support needed to emit a token")
    p.add_argument("--decoder", choices=("v1", "v2"), default="v2",
                   help="v2 adds the glued-token flow-scan decoder")
    p.add_argument("--architecture", choices=("layered", "legacy"),
                   default="layered",
                   help="layered = recognizer/analyzer/voting; legacy = "
                        "pre-1.2 monolithic consensus (for comparison)")
    p.add_argument("--literal-weight", type=float, default=1.5,
                   help="weight of site-internal literal-vs-expansion "
                        "competition (1.3.0, default 1.5); 0 restores the 1.2.3 ranking")
    p.add_argument("--spectrum-weight", type=float, default=1.0,
                   help="weight of the crawled nucleotide substitution "
                        "spectrum prior (1.4.0); 0 disables it")
    p.add_argument("--convergent-weight", type=float, default=1.0,
                   help="weight of the crawled recurrent/convergent spike "
                        "mutation prior (1.4.0); 0 disables it")
    p.add_argument("--no-priors", action="store_true",
                   help="disable both crawled priors (1.3.0 ablation)")
    p.add_argument("--notes-version", default="v1",
                   help="version of the user OCR identification notes "
                        "(1.7.0; loads ocr_notes_<version>.json from "
                        "--notes-dir; known: %s)" %
                        ", ".join(available_versions()))
    p.add_argument("--notes-weight", type=float, default=1.0,
                   help="weight of the v1 note rules (0 disables them)")
    p.add_argument("--no-notes", action="store_true",
                   help="disable the versioned identification notes")
    p.add_argument("--notes-dir",
                   help="directory holding ocr_notes_<version>.json files; "
                        "default: mutation_panel_ocr/recognizer/knowledge")
    p.add_argument("--pathogen", default=DEFAULT_PATHOGEN,
                   help="pathogen config name or config path/URL (default: "
                        "sars_cov_2); any custom name is allowed when a "
                        "matching config exists in --pathogen-dir or builtin; "
                        "unconfigured configs fail validation with instructions")
    p.add_argument("--pathogen-dir",
                   help="directory containing custom pathogen YAML/JSON configs; "
                        "default: mutation_panel_ocr/analyzer/pathogens")
    p.add_argument("--pathogen-config", metavar="PATH_OR_URL",
                   help="explicit pathogen YAML/JSON config: local path, "
                        "file://, or http(s)/CDN URL")
    p.add_argument("--create-pathogen", metavar="NAME",
                   help="create a new pathogen config template and exit; use "
                        "--pathogen-dir or --pathogen-config <local target> to "
                        "choose where it is written")
    p.add_argument("--check-pathogen", action="store_true",
                   help="validate the selected pathogen config, print its "
                        "status/issues, and exit (0 usable, 2 unusable)")
    p.add_argument("--force", action="store_true",
                   help="overwrite an existing template with --create-pathogen")
    p.add_argument("--no-pathogen", action="store_true",
                   help="do not load any pathogen config (1.4.0 analyzer set)")
    p.add_argument("--priors-dir",
                   help="directory holding nt_mutation_spectrum.json and "
                        "convergent_aa_mutations.json")
    p.add_argument("--position-prior",
                   help="JSON with a positions->count map learned from other "
                        "screenshots of the same panel layout")
    p.add_argument("--prior-min-count", type=int, default=2)
    p.add_argument("--whitelist", action="store_true",
                   help="restrict tesseract to a mutation-token alphabet "
                        "(off by default; degrades dark TA.1 panels)")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args()

    if a.create_pathogen:
        try:
            target = create_pathogen_config(
                a.create_pathogen,
                config_dir=a.pathogen_dir,
                target_path=a.pathogen_config,
                reference_fasta=a.reference,
                force=a.force)
        except PathogenConfigError as exc:
            print("错误: %s" % exc, file=sys.stderr)
            return 2
        print("已创建病原体配置模板: %s" % target)
        print("请填写模板中的空字段，并把 filled 改为 true、status 改为 active；"
              "随后用 --check-pathogen 检查，再运行分析。")
        return 0

    if a.check_pathogen:
        try:
            profile = load_pathogen(
                a.pathogen, config_dir=a.pathogen_dir,
                config_path=a.pathogen_config, validate=False)
        except PathogenConfigError as exc:
            print("错误: %s" % exc, file=sys.stderr)
            return 2
        print(json.dumps(profile.summary(), ensure_ascii=False, indent=1))
        if profile.validate():
            try:
                profile.ensure_usable()
            except PathogenConfigError as exc:
                print("错误: %s" % exc, file=sys.stderr)
            return 2
        return 0

    pathogen = None
    if not a.no_pathogen:
        try:
            pathogen = load_pathogen(
                a.pathogen, config_dir=a.pathogen_dir,
                config_path=a.pathogen_config, validate=True)
        except PathogenConfigError as exc:
            p.error(str(exc))

    if not a.images:
        p.error("--images is required")

    ref_source = a.reference
    if not ref_source and pathogen is not None:
        ref_source = pathogen.reference_source()
    if not ref_source:
        p.error("缺少参考序列：请使用 --reference <FASTA 本地路径或 CDN/HTTP(S) URL>，"
                "或在病原体配置中填写 reference_fasta / reference_path / "
                "reference_url。")
    try:
        genome = io_utils.load_reference(ref_source)
    except Exception as exc:
        p.error("无法加载参考序列 %s: %s" % (ref_source, exc))
    if pathogen is not None and pathogen.genome_length:
        try:
            expected_len = int(pathogen.genome_length)
        except (TypeError, ValueError):
            expected_len = None
        if expected_len and len(genome) != expected_len:
            p.error("参考序列长度 %d 与病原体 \"%s\" 配置 genome_length=%d "
                    "不一致，请检查 FASTA 或配置文件。" %
                    (len(genome), pathogen.name, expected_len))
    try:
        spike_ref = codons.spike_reference(genome)
    except Exception:
        spike_ref = ""
    paths = io_utils.list_images(a.images)
    if a.limit:
        paths = paths[:a.limit]
    if not paths:
        p.error("no images found")
    seg_fn = (io_utils.segment_s_changes if a.family == "aa"
              else io_utils.segment_nt_changes)
    box = (tuple(int(x) for x in a.box.split(","))
           if a.box and a.box.lower() != "none" else None)
    notes = RecognitionNotes(version=a.notes_version,
                             weight=0.0 if a.no_notes else a.notes_weight,
                             enabled=not a.no_notes,
                             knowledge_dir=a.notes_dir)
    prior = None
    if a.position_prior:
        pj = json.load(open(a.position_prior, encoding="utf-8"))
        mx = max(pj.get("positions", {}).values()) or 1
        prior = {int(k): v / mx for k, v in pj["positions"].items()
                 if v >= a.prior_min_count}

    # ---- Stage 1: recognizer -------------------------------------------
    pipeline = RecognizerPipeline(
        genome=genome, spike_ref=spike_ref, family=a.family,
        backend=a.backend, box=box, whitelist=a.whitelist,
        segment_fn=seg_fn, decoder=a.decoder, position_prior=prior,
        flow_weight=a.flow_weight, priors_dir=a.priors_dir,
        spectrum_weight=0.0 if a.no_priors else a.spectrum_weight,
        convergent_weight=0.0 if a.no_priors else a.convergent_weight,
        min_support=a.min_support, pathogen=pathogen,
        notes_obj=notes)
    with ThreadPoolExecutor(a.workers) as ex:
        pairs = list(ex.map(functools.partial(
            process_one, args=a, genome=genome, spike_ref=spike_ref,
            pipeline=pipeline), paths))
    recs_in = [x[0] for x in pairs]
    own_nt_map = {r.key: x[1] for r, x in zip(recs_in, pairs)}

    # ---- Stage 2 + 3: analyzer layers and layered voting ---------------
    if a.architecture == "layered":
        voter = LayeredVoter(
            genome=genome, spike_ref=spike_ref, family=a.family,
            analyzer=default_analyzers(pathogen, notes=notes if notes.enabled
                                       else None),
            analysis_weight=a.analysis_weight,
            consensus_weight=a.consensus_weight,
            position_prior=prior, min_support=a.min_support,
            literal_weight=a.literal_weight)
        records, meta = voter.decode_batch(recs_in, own_nt_map=own_nt_map)
    else:
        cf = (functools.partial(grammar.aa_candidates, spike_ref=spike_ref)
              if a.family == "aa"
              else functools.partial(grammar.nt_candidates, genome=genome))
        flow_fn = (functools.partial(layout.flow_candidates,
                                    spike_ref=spike_ref,
                                    segment_fn=seg_fn, pos_prior=prior)
                   if a.family == "aa" and a.decoder == "v2" else None)
        records, meta = consensus.decode_batch(
            [(r.key, r.texts) for r in recs_in], a.family,
            genome, spike_ref, cf, segment_fn=seg_fn,
            own_nt_map=own_nt_map, consensus_weight=a.consensus_weight,
            flow_fn=flow_fn, position_prior=prior,
            flow_weight=a.flow_weight, min_support=a.min_support)

    recs = []
    for r in recs_in:
        d = dict(records[r.key]); d["image"] = r.key
        fi = getattr(r, "format_info", None) or {}
        if fi:
            d["format_info_digest"] = {
                "alphabet": fi.get("alphabet"),
                "token_count": fi.get("token_count"),
                "dominant_length": fi.get("dominant_length"),
                "high_density_implies_five": fi.get("high_density_implies_five"),
                "longest_block": fi.get("longest_block"),
                "two_three_boundary_count": len(fi.get("two_three_boundaries", [])),
                "handed_to_analyzer": getattr(r, "handed_to_analyzer", False),
            }
        recs.append(d)
    out = {
        "tool": "mutation_panel_ocr", "version": __version__,
        "architecture": a.architecture,
        "family": a.family, "backend": a.backend, "decoder": a.decoder,
        "image_count": len(recs), "batch_pool_size": meta["pool_size"],
        "position_prior_size": len(prior) if prior else 0,
        "consensus_weight": meta["consensus_weight"],
        "analysis_weight": meta.get("analysis_weight", 0.0),
        "flow_weight": a.flow_weight,
        "min_support": a.min_support,
        "literal_weight": a.literal_weight,
        "spectrum_weight": 0.0 if a.no_priors else a.spectrum_weight,
        "convergent_weight": 0.0 if a.no_priors else a.convergent_weight,
        "pathogen": pathogen.summary() if pathogen else None,
        "pathogen_config_path": pathogen.path if pathogen else None,
        "pathogen_configs": describe_all(a.pathogen_dir),
        "format_info_available": sum(1 for r in recs_in
                                     if getattr(r, "format_info", None)),
        "notes": notes.summary(),
        "notes_applied": sum(
            1 for r in recs_in if getattr(r, "notes_info", None)
            and r.notes_info.get("enabled")),
        "notes_passthrough": sum(
            len((getattr(r, "notes_info", {}) or {}).get("passthrough", []))
            for r in recs_in),
        "notes_ct_fallback": sum(
            len((getattr(r, "notes_info", {}) or {}).get("ct_fallback", []))
            for r in recs_in),
        "notes_reversion_tokens": sum(
            len((getattr(r, "notes_info", {}) or {}).get("reversion_tokens", []))
            for r in recs_in),
        "priors": MutationPriors(knowledge_dir=a.priors_dir,
            spectrum_weight=0.0 if a.no_priors else a.spectrum_weight,
            convergent_weight=0.0 if a.no_priors else a.convergent_weight).summary(),
        "prior_tokens_boosted": sum(
            (getattr(r, "prior_info", {}) or {}).get("tokens_boosted", 0)
            for r in recs_in),
        "layers": meta.get("layers", []),
        "total_tokens": sum(len(r["tokens"]) for r in recs),
        "total_declared": sum(r["declared_count"] or 0 for r in recs),
        "total_conflicts": sum(r["conflict_count"] for r in recs),
        "images": recs,
    }
    io_utils.dump(out, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())

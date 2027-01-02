# -*- coding: utf-8 -*-
"""Tests for the first version of the user OCR identification notes (1.7.0)."""
import json
import os
import subprocess
import sys
import unittest

PKG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(PKG)
sys.path.insert(0, PKG)

from analyzer import AnalysisContext, default_analyzers
from analyzer.notes_v1 import NotesV1Analyzer
from core import io_utils
from recognizer import RecognizerPipeline, RecognitionNotes, available_versions
from voting import LayeredVoter

KNOWLEDGE = os.path.join(PKG, "recognizer", "knowledge")
GENOME = "A" * 29903
GENOME = GENOME[:3036] + "C" + GENOME[3037:]   # pos 3037 is C
GENOME = GENOME[:4999] + "C" + GENOME[5000:]   # pos 5000 is C
SPIKE = "A" * 1273


def panel_text(anchor=True, reversion=True):
    rows = ["Nt Changes (6):"]
    if anchor:
        rows.append("C3037T A19123T C19123? C19124T A19125T C5000?")
    else:
        rows.append("A19123T C19123? C19124T A19125T C5000?")
    if reversion:
        rows.append("Reversions to root: A19125T A19126G")
    rows.append("Gaps (2): 100-200")
    return "\n".join(rows) + "\n"


def build(texts=None, genome=GENOME, notes=None, family="nt"):
    notes = notes or RecognitionNotes()
    pipe = RecognizerPipeline(genome, SPIKE, family=family,
                              segment_fn=io_utils.segment_nt_changes
                              if family == "nt" else io_utils.segment_s_changes,
                              notes_obj=notes)
    rec = pipe.recognize_texts("img", texts or {"v1": panel_text()})
    return rec, notes, pipe


class ConfigTests(unittest.TestCase):
    def test_v1_config_is_versioned_and_extensible(self):
        self.assertIn("v1", available_versions())
        p = os.path.join(KNOWLEDGE, "ocr_notes_v1.json")
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(d["notes_version"], "v1")
        self.assertEqual(d["source_doc"], "OCR识别说明.txt")
        self.assertEqual(d["stage"], "recognizer")
        self.assertIn("file_pattern", d)
        self.assertEqual(set(d["rules"]),
                         set(["sparse_region", "ambiguous_substitution",
                             "reversion_alt_distribution"]))
        self.assertTrue(d["rules"]["sparse_region"]["policy"],
                        "passthrough_when_unresolved")
        self.assertEqual(d["rules"]["ambiguous_substitution"]["dominant"],
                         "CtoT")
        self.assertEqual(d["rules"]["reversion_alt_distribution"]
                         ["fraction_text"], "4/7")

    def test_summary_exposes_rules_and_versions(self):
        s = RecognitionNotes().summary()
        self.assertEqual(s["version"], "v1")
        self.assertEqual(s["sparse_region"], [19000, 19999])
        self.assertEqual(s["dominant_substitution"], "CtoT")
        self.assertEqual(s["reversion_fraction_text"], "4/7")
        self.assertAlmostEqual(s["reversion_to_T"], 4.0 / 7.0, places=3)
        self.assertIn("v1", s["available_versions"])

    def test_sparse_region_boundaries(self):
        n = RecognitionNotes()
        self.assertFalse(n.in_sparse_region(18999))
        self.assertTrue(n.in_sparse_region(19000))
        self.assertTrue(n.in_sparse_region(19999))
        self.assertFalse(n.in_sparse_region(20000))

    def test_reversion_footer_extraction(self):
        raws = RecognitionNotes.reversion_raws(panel_text())
        self.assertIn("A19125T", raws)
        self.assertIn("A19126G", raws)
        self.assertNotIn("C3037T", raws)
        self.assertEqual(RecognitionNotes.reversion_raws("Nt Changes (3): C3037T"), [])


class SparseRegionTests(unittest.TestCase):
    def test_unresolved_sparse_reading_is_recorded_as_is(self):
        rec, _n, _p = build()
        info = rec.notes_info
        self.assertTrue(info["enabled"])
        raws = {x["raw"] for x in info["passthrough"]}
        self.assertIn("C19123?", raws)
        self.assertIn("C19124T", raws)  # wrong leading letter, still recorded
        self.assertFalse(info["correctness_checked"])
        for x in info["passthrough"]:
            self.assertEqual(x["kind"], "notes_v1_passthrough")
            self.assertLess(x["weight"], 1.0)
            self.assertEqual(rec.provenance[x["token"]][1],
                             "notes_v1_passthrough")
        # A resolved reading in the same region is NOT passed through.
        self.assertNotIn("A19123T", raws)

    def test_sparse_hints_are_attached_to_existing_sightings(self):
        rec, _n, _p = build()
        marks = [o for o in rec.observations
                 if (o.meta or {}).get("notes_sparse_region")]
        self.assertTrue(marks)
        self.assertTrue(any(o.token == "A19123T" for o in marks))
        self.assertTrue(19123 in rec.notes_info["sparse_tokens"])

    def test_no_passthrough_outside_sparse_region_or_when_disabled(self):
        rec, _n, _p = build()
        for x in rec.notes_info["passthrough"]:
            pos = int("".join(c for c in x["raw"] if c.isdigit()))
            self.assertTrue(19000 <= pos <= 19999)
        rec2, _n2, _p2 = build(notes=RecognitionNotes(enabled=False))
        self.assertEqual(rec2.notes_info["passthrough"], [])
        self.assertFalse(rec2.notes_info["enabled"])

    def test_voter_lets_labelled_passthrough_past_site_hard_rejection(self):
        rec, notes, _p = build()
        voter = LayeredVoter(GENOME, SPIKE, "nt",
                             analyzer=default_analyzers(notes=notes))
        out, _meta = voter.decode_batch([rec])
        chosen = set(out["img"]["tokens"])
        self.assertIn("C19124T", chosen)
        self.assertIn("C19124T", out["img"]["passthrough_tokens"])
        self.assertEqual(out["img"]["notes_v1"]["version"], "v1")
        self.assertFalse(out["img"]["notes_v1"]["correctness_checked"])


class AmbiguousSubstitutionTests(unittest.TestCase):
    def test_ct_fallback_requires_a_confirmed_direct_ct_anchor(self):
        rec, _n, _p = build(notes=RecognitionNotes(),
                            texts={"v1": panel_text(anchor=True)})
        self.assertTrue(rec.notes_info["anchor_present"])
        self.assertTrue(any(x["token"] == "C5000T"
                            for x in rec.notes_info["ct_fallback"]))
        self.assertNotIn("C5000?", {x["raw"] for x in rec.notes_info["passthrough"]})
        rec2, _n2, _p2 = build(texts={"v1": panel_text(anchor=False)})
        self.assertFalse(rec2.notes_info["anchor_present"])
        self.assertEqual(rec2.notes_info["ct_fallback"], [])

    def test_fallback_is_labelled_low_weight_and_pool_safe(self):
        rec, _n, _p = build()
        d = rec.format_info["notes_v1"]
        self.assertIn("C5000T", d["ct_fallback_tokens"])
        for x in rec.notes_info["ct_fallback"]:
            self.assertEqual(x["kind"], "notes_v1_ct_fallback")
            self.assertLess(x["weight"], 1.0)
            self.assertLess(rec.votes[x["token"]], 1.0)
        self.assertEqual(rec.votes, rec.vote_table())

    def test_fallback_only_at_reference_C_positions(self):
        # Genome all-A except 3037: no C->T candidate can be built elsewhere.
        rec, _n, _p = build(genome="A" * 29903)
        self.assertEqual(rec.notes_info["ct_fallback"], [])


class ReversionTests(unittest.TestCase):
    def test_footer_tokens_become_labelled_sightings(self):
        rec, _n, _p = build()
        info = rec.format_info["notes_v1"]
        self.assertIn("A19125T", info["reversion_tokens"])
        self.assertIn("A19126G", info["reversion_tokens"])
        self.assertIn("A19125T", rec.votes)
        self.assertIn("A19126G", rec.votes)

    def test_self_identical_footer_readings_are_not_sightings(self):
        text = panel_text().replace("A19125T A19126G",
                                    "A19125T A19126A A19127G")
        rec, _n, _p = build(texts={"v1": text})
        tokens = [x["token"] for x in rec.notes_info["reversion_sightings"]]
        self.assertNotIn("A19126A", tokens)
        self.assertIn("A19127G", tokens)

    def test_4_7_T_share_and_even_3_7_remainder(self):
        notes = RecognitionNotes()
        layer = NotesV1Analyzer()
        ctx = AnalysisContext(genome=GENOME, family="nt",
                              format_info={"notes_v1": {
                                  "enabled": True,
                                  "reversion_tokens": ["A19125T", "A19126G"],
                                  "to_T": notes.to_T,
                                  "other_share": notes.other_share}})
        t = layer.analyze("A19125T", ctx)[0]
        g = layer.analyze("A19126G", ctx)[0]
        self.assertGreater(t[0].score, g[0].score)
        self.assertAlmostEqual(t[0].score / layer.REVERSION_SCALE,
                               4.0 / 7.0, places=3)
        self.assertAlmostEqual(g[0].score / layer.REVERSION_SCALE,
                               (3.0 / 7.0) / 3.0, places=3)
        self.assertIn("reversion_alt_share", layer.analyze("A19125T", ctx)[1])

    def test_analyzer_layer_is_optional(self):
        self.assertNotIn("notes_v1", default_analyzers().layers)
        self.assertIn("notes_v1", default_analyzers(notes=RecognitionNotes()).layers)
        ev, facts = NotesV1Analyzer().analyze("A19125T", AnalysisContext())
        self.assertEqual((ev, facts), ([], {}))


class WiringTests(unittest.TestCase):
    def test_notes_digest_is_handed_to_analyzer(self):
        rec, notes, _p = build()
        self.assertIn("notes_v1", rec.format_info)
        layer = default_analyzers(notes=notes)
        ctx = AnalysisContext(genome=GENOME, family="nt",
                              format_info=rec.format_info,
                              evidence_kind="notes_v1_passthrough")
        ev, facts = layer.analyzers[-1].analyze("C19124T", ctx)
        self.assertTrue(any(e.layer == "notes_v1" for e in ev))
        self.assertFalse(facts["correctness_checked"])

    def test_aa_family_and_benchmark_path_are_unchanged(self):
        notes = RecognitionNotes()
        pipe = RecognizerPipeline(GENOME, SPIKE, family="aa",
                                  segment_fn=io_utils.segment_s_changes,
                                  notes_obj=notes)
        rec = pipe.recognize_texts("aa", {"v1": "S Changes (2):\nS375F T19I\n"})
        self.assertEqual(rec.notes_info["passthrough"], [])
        self.assertEqual(rec.notes_info["ct_fallback"], [])
        voter = LayeredVoter(GENOME, SPIKE, "aa",
                             analyzer=default_analyzers())
        out, meta = voter.decode_batch([rec])
        self.assertNotIn("notes_v1", meta["layers"])
        self.assertIsNone(out["aa"]["notes_v1"])

    def test_notes_can_be_disabled_and_weighted(self):
        rec0, _n0, _p0 = build(notes=RecognitionNotes(enabled=False))
        rec1, _n1, _p1 = build(notes=RecognitionNotes(weight=0.5))
        self.assertEqual(rec0.notes_info["passthrough"], [])
        self.assertLess(rec1.notes_info["passthrough"][0]["weight"],
                        RecognitionNotes().ct_weight)

    def test_cli_exposes_versioned_notes_controls(self):
        r = subprocess.run([sys.executable, os.path.join(PKG, "panel_ocr.py"),
                            "--help"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        for flag in ("--notes-version", "--notes-weight", "--no-notes",
                     "--notes-dir"):
            self.assertIn(flag, r.stdout)
        v = subprocess.run([sys.executable, os.path.join(PKG, "panel_ocr.py"),
                            "--version"], capture_output=True, text=True)
        self.assertEqual(v.stdout.strip(), "1.7.0")


if __name__ == "__main__":
    unittest.main()

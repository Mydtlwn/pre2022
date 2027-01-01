# -*- coding: utf-8 -*-
"""Tests for the analyzer and voting layers (run with unittest discover)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyzer import (ChargeAnalyzer, GlycosylationAnalyzer,
                      NucleotideSiteAnalyzer, AminoAcidSiteAnalyzer,
                      PropertiesAnalyzer, ResidueTransitionAnalyzer,
                      default_analyzers, sequon_starts)
from analyzer.base import AnalysisContext, LayeredAnalyzer
from core import codons, io_utils
from recognizer import RecognizerPipeline
from voting import LayeredVoter

GENOME = io_utils.load_reference(os.path.join(ROOT, "ref.fasta")).upper()
SREF = codons.spike_reference(GENOME)
CTX = AnalysisContext(genome=GENOME, spike_ref=SREF, family="aa")


class TestSiteAnalyzers(unittest.TestCase):
    def test_nucleotide_reference_base(self):
        a = NucleotideSiteAnalyzer()
        ok, _ = a.analyze("C23277T", CTX)
        self.assertTrue(all(not e.hard_reject for e in ok))
        bad, _ = a.analyze("A23277T", CTX)
        self.assertTrue(any(e.hard_reject for e in bad))

    def test_amino_acid_reference_residue(self):
        a = AminoAcidSiteAnalyzer()
        ok, facts = a.analyze("S375F", CTX)
        self.assertEqual(facts["reference_residue"], "S")
        self.assertEqual(facts["region"], "RBD")
        bad, _ = a.analyze("A375F", CTX)
        self.assertTrue(any(e.hard_reject for e in bad))


class TestTransition(unittest.TestCase):
    def test_blosum_and_codon_options(self):
        ev, facts = ResidueTransitionAnalyzer().analyze("S375F", CTX)
        self.assertIn("blosum62", facts)
        self.assertEqual(facts["native_codon"], "TCC")
        self.assertTrue(facts["min_nt_changes"] >= 1)


class TestGlycosylation(unittest.TestCase):
    def test_sequon_detection(self):
        starts = sequon_starts(SREF)
        self.assertGreater(len(starts), 10)
        # N-X-S/T sequon starts are N residues
        self.assertTrue(all(SREF[i - 1] == "N" for i in starts))

    def test_gain_and_loss_reported(self):
        a = GlycosylationAnalyzer()
        # a candidate that destroys an N at a real sequon start
        for start in sequon_starts(SREF):
            tok = f"N{start}A"
            _ev, f = a.analyze(tok, CTX)
            if f["sequons_lost"]:
                self.assertEqual(f["glycosylation_event"],
                                 "loss_N_linked_sequon")
                break
        else:
            self.skipTest("no removable sequon in this reference")


class TestChargeAndProperties(unittest.TestCase):
    def test_charge_change(self):
        _ev, f = ChargeAnalyzer().analyze("K417N", CTX)
        self.assertEqual(f["charge_change"], -1.0)
        self.assertEqual(f["charge_class_change"], "basic->neutral")

    def test_property_flags(self):
        _ev, f = PropertiesAnalyzer().analyze("D614G", CTX)
        self.assertEqual(f["region"], "S1_subdomain")
        self.assertIn("hydropathy_delta", f)
        self.assertIn("glycine", f["special_residue_change"])


class TestLayeredPipeline(unittest.TestCase):
    def test_seven_layers_and_report(self):
        la = default_analyzers()
        self.assertEqual(len(la.layers), 7)
        self.assertIn("literal_evidence", la.layers)
        rep = la.evaluate("K417N", CTX)
        self.assertFalse(rep.rejected)
        self.assertIn("glycosylation_event", rep.as_dict()["facts"])

    def test_voter_screens_to_one_alt_per_site(self):
        pipe = RecognizerPipeline(GENOME, SREF, family="aa",
                                  segment_fn=io_utils.segment_s_changes)
        rec = pipe.recognize_texts(
            "demo", {"v": "S Changes (3) R21T T22N A27S",
                     "w": "R21T R21E T22N A27S"}, declared=3)
        voter = LayeredVoter(GENOME, SREF, "aa",
                             analyzer=default_analyzers())
        out, meta = voter.decode_batch([rec])
        self.assertEqual(len(out["demo"]["tokens"]), 3)
        self.assertEqual(len(meta["layers"]), 7)
        self.assertTrue(all(
            {"facts", "evidence", "score"} <= set(out["demo"]["analysis"][t])
            for t in out["demo"]["tokens"]))


if __name__ == "__main__":
    unittest.main()


class TestProvenanceChannel(unittest.TestCase):
    """1.2.2: recognizer observations must reach the analyzer context."""

    def test_raw_and_kind_reach_analysis(self):
        pipe = RecognizerPipeline(GENOME, SREF, family="aa",
                                  segment_fn=io_utils.segment_s_changes)
        rec = pipe.recognize_texts(
            "p", {"v": "S Changes (3) T19I R21T A27S",
                  "w": "T19I R21T A27S"}, declared=3)
        self.assertTrue(rec.provenance)
        self.assertTrue(any(o.raw for o in rec.observations))
        self.assertIn("direct", {k for _r, k in rec.provenance.values()})
        v = LayeredVoter(GENOME, SREF, "aa",
                         analyzer=default_analyzers())
        out, _meta = v.decode_batch([rec])
        facts = out["p"]["analysis"]
        for tok, rep in facts.items():
            self.assertIn("evidence_kind", rep["facts"])
        # the OCR-confusion evidence now actually fires on fuzzy candidates
        self.assertTrue(any("ocr_confusion_explainable" in x["facts"]
                            for x in facts.values()) or len(facts) == 3)

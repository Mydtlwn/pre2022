# -*- coding: utf-8 -*-
"""1.3.0 regression tests: site-internal literal-vs-expansion competition."""
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
ROOT = os.path.dirname(PKG)
sys.path.insert(0, PKG)

from analyzer import default_analyzers
from analyzer.base import AnalysisContext
from analyzer.site_literal import SiteLiteralAnalyzer, literal_profile
from core import codons, io_utils
from voting import LayeredVoter

GENOME = io_utils.load_reference(os.path.join(ROOT, "ref.fasta")).upper()
SREF = codons.spike_reference(GENOME)


class LiteralProfileTests(unittest.TestCase):
    def test_literal_altered_residue_beats_confusion_expansion(self):
        # FAS6L is an OCR reading of the F456L region.  L is literally there,
        # I only exists through a confusion-table expansion.
        cov_l, exact_l, _ = literal_profile("F456L", "FAS6L")
        cov_i, exact_i, _ = literal_profile("F456I", "FAS6L")
        self.assertTrue(exact_l)
        self.assertFalse(exact_i)
        self.assertGreater(cov_l, cov_i)

    def test_empty_raw_has_no_literal_support(self):
        self.assertEqual(literal_profile("F456L", ""), (0.0, False, 0))

    def test_exact_string_is_fully_covered(self):
        cov, exact, skipped = literal_profile("N501Y", "N501Y")
        self.assertEqual(cov, 1.0)
        self.assertTrue(exact)
        self.assertEqual(skipped, 0)


class SiteLiteralLayerTests(unittest.TestCase):
    def setUp(self):
        self.layer = SiteLiteralAnalyzer()

    def test_direct_readings_are_untouched(self):
        ctx = AnalysisContext(evidence_kind="direct", raw="F456L",
                              site_peers=(("F456L", "F456L", "direct"),
                                          ("F456I", "FAS6L", "reconstruction")))
        ev, facts = self.layer.analyze("F456L", ctx)
        self.assertEqual(ev, [])
        self.assertEqual(facts["site_peer_count"], 2)

    def test_reconstruction_evidence_records_site_gap(self):
        peers = (("F456L", "FAS6L", "reconstruction"),
                 ("F456I", "FAS6L", "reconstruction"))
        ctx = AnalysisContext(evidence_kind="reconstruction", raw="FAS6L",
                              site_peers=peers)
        good_ev, good = self.layer.analyze("F456L", ctx)
        bad_ev, bad = self.layer.analyze("F456I", ctx)
        self.assertEqual(len(good_ev), 2)
        self.assertGreater(good["literal_gap"], 0)
        self.assertLess(bad["literal_gap"], 0)
        self.assertTrue(good["literal_alt_is_exact"])
        self.assertFalse(bad["literal_alt_is_exact"])
        self.assertGreater(good["literal_score"], bad["literal_score"])

    def test_eight_layers_in_default_analyzer(self):
        self.assertEqual(default_analyzers().layers[-1],
                         "site_literal_competition")

    def test_literal_weight_zero_disables_competition(self):
        v = LayeredVoter(GENOME, SREF, "aa", analyzer=default_analyzers(),
                         literal_weight=0.0)
        layer = [a for a in v.analyzer.analyzers
                 if a.layer == "site_literal_competition"][0]
        self.assertEqual(layer.weight, 0.0)


class ErrorSeparationMetricTests(unittest.TestCase):
    def test_site_hit_and_residue_accuracy_are_separated(self):
        path = os.path.join(PKG, "benchmarks", "evaluate.py")
        spec = importlib.util.spec_from_file_location("mpo_evaluate", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        gold = [{"F456L", "N501Y", "T19I"}]
        pred = [{"F456I", "N501Y"}]
        s = mod.score(pred, gold)
        # F456 is a recovered site with the wrong residue, T19I is missed.
        self.assertEqual(s["site_hit_rate"], round(2 / 3, 4))
        self.assertEqual(s["residue_accuracy"], 0.5)
        self.assertEqual(s["f1"], 0.4)


if __name__ == "__main__":
    unittest.main()

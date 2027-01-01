# -*- coding: utf-8 -*-
"""Run with: python3 -m unittest discover -s tests"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import codons, grammar, consensus

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GENOME = "".join(l.strip() for l in open(os.path.join(ROOT, "ref.fasta"))
                 if not l.startswith(">")).upper()
SREF = codons.spike_reference(GENOME)


class TestCodons(unittest.TestCase):
    def test_spike_reference(self):
        self.assertEqual(len(SREF), 1273)
        self.assertEqual(SREF[49], "S")
        self.assertEqual(SREF[613], "D")   # D614G background

    def test_all_minimal_options(self):
        opts, codon = codons.minimal_nt_options(375, "S", "F", GENOME, SREF)
        self.assertEqual(codon, "TCC")
        self.assertIn(("C22686T",), opts)

    def test_reference_mismatch_rejected(self):
        opts, _ = codons.minimal_nt_options(375, "A", "F", GENOME, SREF)
        self.assertEqual(opts, [])


class TestGrammar(unittest.TestCase):
    def test_ref_base_hard_constraint(self):
        # position 23277 in MN908947 is C; a wrong leading base must not pass
        self.assertIn("C23277T", grammar.nt_candidates("C23277T", GENOME))
        self.assertNotIn("A23277T", grammar.nt_candidates("A23277T", GENOME))

    def test_ref_residue_hard_constraint(self):
        self.assertIn("S375F", grammar.aa_candidates("S375F", SREF))
        self.assertNotIn("A375F", grammar.aa_candidates("A375F", SREF))

    def test_strictly_increasing_chain(self):
        r = consensus.vote({"v": "T19I S50L S375F"}, "aa", GENOME, SREF,
                           lambda t: grammar.aa_candidates(t, SREF))
        ps = [grammar.parse_position(t) for t in r["tokens"]]
        self.assertEqual(ps, sorted(ps))
        self.assertFalse(r["padded"])


if __name__ == "__main__":
    unittest.main()

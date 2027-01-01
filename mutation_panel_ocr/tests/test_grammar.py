# -*- coding: utf-8 -*-
"""Run with: python3 -m unittest discover -s tests"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import codons, grammar, consensus, io_utils, layout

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


class TestLayout(unittest.TestCase):
    def test_glued_tokens_recovered(self):
        # tesseract merges tokens on dark TA.1 panels
        txt = "S Changes (67) F19 R21T T22N A27S S31P S50L V127F\n"
        got = layout.scan_flow(txt, SREF,
                               segment_fn=io_utils.segment_s_changes)
        pos = [p for p, _a, _t in got]
        self.assertIn(21, pos)
        self.assertIn(27, pos)
        self.assertEqual(pos, sorted(pos))
        cands = layout.flow_candidates(txt, SREF,
                                      segment_fn=io_utils.segment_s_changes)
        self.assertIn("R21T", cands)

    def test_trailing_sections_excluded(self):
        txt = ("S Changes (67) R21T T22N A27S\n"
               "Reversions to root (3): V1104V\n"
               "Gaps (5 regions, 8 codons): 24..26 69..70\n")
        _d, seg = layout.s_segment(txt, io_utils.segment_s_changes)
        self.assertNotIn("V1104V", seg)
        self.assertIn("R21T", seg)


class TestUniqueSite(unittest.TestCase):
    def test_one_alt_per_position(self):
        recs, _ = consensus.decode_batch(
            [("x", {"v": "S Changes (3) R21T T22N A27S",
                    "w": "R21T R21E T22N A27S"})], "aa", GENOME, SREF,
            lambda t: grammar.aa_candidates(t, SREF),
            segment_fn=io_utils.segment_s_changes,
            declared_map={"x": 3})
        toks = recs["x"]["tokens"]
        ps = [grammar.parse_position(t) for t in toks]
        self.assertEqual(len(ps), len(set(ps)))

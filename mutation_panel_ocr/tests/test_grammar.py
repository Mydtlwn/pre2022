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


class TestSegmentationHardening(unittest.TestCase):
    def test_corrupted_s_heading_symbol(self):
        # tesseract often turns the S label into a symbol on SW panels
        txt = ("ORF1b Changes (5): P218L P314L\n"
               "= Changes (3): R21T T22N A27S\n"
               "Reversions to root (1): V1104V\n")
        d, seg = io_utils.segment_s_changes(txt)
        self.assertEqual(d, 3)
        self.assertIn("R21T", seg)
        self.assertNotIn("P218L", seg)
        self.assertNotIn("V1104V", seg)

    def test_garbled_changes_word_recovered_by_count_line(self):
        txt = ("ORF1b Changes (5): P218L P314L\n"
               "s ee (3): R21T T22N A27S\n"
               "Reversions to root (1): V1104V\n")
        d, seg = io_utils.segment_s_changes(txt)
        self.assertEqual(d, 3)
        self.assertIn("A27S", seg)
        self.assertNotIn("P218L", seg)

    def test_no_s_block_does_not_feed_other_sections(self):
        txt = "Nt Changes (3): C241T C3037T\nORF1a Changes (2): N310T T654I\n"
        d, seg = io_utils.segment_s_changes(txt)
        self.assertIsNone(d)
        self.assertEqual(seg, "")

    def test_long_corrupted_s_prefix_and_missing_closing_paren(self):
        # TA.1 dark-panel OCR: ``LS ‘Changes (67%`` / ``Ss Changes (67``.
        txt = ("ORF1b Changes (4): P314L R1315C\n"
               "Nt Changes (162): C241T C3037T\n"
               "LS ‘Changes (67% T191 R217 T22N A27S\n"
               "Reversions to root (1): V1104V\n")
        d, seg = io_utils.segment_s_changes(txt)
        self.assertEqual(d, 67)
        self.assertIn("T22N", seg)
        self.assertNotIn("P314L", seg)
        self.assertNotIn("C3037T", seg)

    def test_unlabeled_nucleotide_changes_not_taken_as_s(self):
        # A cropped ``Changes (162) C217 ...`` line is the Nt block, not S.
        txt = ("Changes (162) C217 C44T C2447 C497A\n"
               "s Changes (67; T19I R21T T22N A27S\n")
        d, seg = io_utils.segment_s_changes(txt)
        self.assertEqual(d, 67)
        self.assertIn("R21T", seg)
        self.assertNotIn("C44T", seg)

    def test_tail_fallback_after_orf_when_s_heading_destroyed(self):
        # The heading line can be total garbage while the S token line remains.
        txt = ("ORF1b Changes (4): P314L R1315C\n"
               "KS Ries GEA EA SE IES Sse Soe SSS SS Bea SE ee\n"
               "NS325 ESS4K AS7OV D614 P621S V642G H655Y N679R P681R\n"
               "N764K D796Y S939F Q954H N969K P1143L V1264L\n"
               "tered tiecktl a SCRE a\n")
        d, seg = io_utils.segment_s_changes(txt)
        self.assertIsNone(d)
        self.assertIn("N764K", seg)
        self.assertNotIn("P314L", seg)

    def test_long_garbled_variant_is_gated(self):
        # A long variant with almost no legal reference-valid tokens must not
        # contribute expansion noise to the vote table.
        good = "S Changes (3): R21T T22N A27S"
        garbage = "S Changes (3): " + " ".join(["QQQQ"] * 30)
        votes, _d = consensus.candidates_from_variants(
            {"good": good, "garbage": garbage},
            lambda raw: grammar.aa_candidates(raw, SREF),
            io_utils.segment_s_changes, declared=3,
            family="aa", genome=GENOME, spike_ref=SREF)
        self.assertIn("R21T", votes)
        self.assertLessEqual(len(votes), 3)


class TestNoiseRejection(unittest.TestCase):
    def test_noise_chunk_does_not_yield_flow_tokens(self):
        txt = "S Changes (5): RENE AO BATS AT ah ACT Ey Se\n"
        cands = layout.flow_candidates(txt, SREF,
                                       segment_fn=io_utils.segment_s_changes)
        self.assertEqual(cands, {})

    def test_low_support_candidate_not_emitted_to_fill_count(self):
        recs, _ = consensus.decode_batch(
            [("x", {"v": "S Changes (3): R21T T22N A27S",
                    "w": "R21T T22N A27S"})], "aa", GENOME, SREF,
            lambda t: grammar.aa_candidates(t, SREF),
            segment_fn=io_utils.segment_s_changes,
            declared_map={"x": 3}, min_support=0.9)
        # all three direct readings have strong support
        self.assertEqual(len(recs["x"]["tokens"]), 3)
        recs2, _ = consensus.decode_batch(
            [("y", {"v": "S Changes (3): R21T T22N A27S",
                    "w": "S Changes (3): R21T"})], "aa", GENOME, SREF,
            lambda t: grammar.aa_candidates(t, SREF),
            segment_fn=io_utils.segment_s_changes,
            declared_map={"y": 3}, min_support=2.5)
        # a declared count of 3 must not force low-support fillers
        self.assertLessEqual(len(recs2["y"]["tokens"]), 2)

# -*- coding: utf-8 -*-
"""Tests for the crawled mutation-regularity priors in the recognizer (1.4.0)."""
import functools
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
from core import codons, io_utils
from core.grammar import parse_position
from recognizer import MutationPriors, RecognizerPipeline

GENOME = io_utils.load_reference('/data/workspace/ref.fasta').upper()
SPIKE = codons.spike_reference(GENOME)
KDIR = os.path.join(PKG, 'recognizer', 'knowledge')


class KnowledgeTests(unittest.TestCase):
    def test_knowledge_files_are_complete_and_citable(self):
        with open(os.path.join(KDIR, 'nt_mutation_spectrum.json'), encoding='utf-8') as f:
            nt = json.load(f)
        with open(os.path.join(KDIR, 'convergent_aa_mutations.json'), encoding='utf-8') as f:
            aa = json.load(f)
        self.assertEqual(len(nt['substitutions']), 12)
        self.assertEqual(nt['source']['repository'], 'jbloomlab/SARS2-mut-fitness')
        self.assertTrue(nt['source']['blob_sha'])
        self.assertEqual(nt['rules']['dominant'][0], 'CtoT')
        self.assertIn('CtoG', nt['rules']['rare'])
        self.assertGreater(len(aa['tokens']), 30)
        self.assertGreater(len(aa['sites']), 30)
        for tok in ('FLiRT', 'FLuQE'):
            self.assertIn(tok, aa['named_patterns'])
        self.assertEqual(aa['named_patterns']['FLiRT'], ['F456L', 'R346T'])
        self.assertIn('R346T', aa['tokens'])
        self.assertIn('F456L', aa['tokens'])
        self.assertGreaterEqual(len(aa['sources']), 5)
        self.assertTrue(any('covSPECTRUM' in s['name'] for s in aa['sources']))

    def test_spectrum_ordering_and_relative_range(self):
        p = MutationPriors()
        self.assertGreater(p.nt_relative('C', 'T'), p.nt_relative('C', 'G'))
        self.assertGreater(p.nt_relative('G', 'T'), p.nt_relative('G', 'C'))
        self.assertAlmostEqual(p.nt_relative('C', 'T'), 1.0, places=3)
        self.assertEqual(p.nt_relative('A', 'A'), 0.0)
        for k, v in p.substitutions.items():
            self.assertTrue(0.0 <= v['relative'] <= 1.0, k)
        self.assertEqual(len(p.summary()['sources']) >= 6, True)

    def test_codon_spectrum_uses_all_minimal_options(self):
        p = MutationPriors()
        rel, n = p.codon_spectrum(456, 'F', 'L', GENOME, SPIKE)
        self.assertGreaterEqual(n, 1)
        self.assertTrue(0.0 < rel <= 1.0)
        # Different altered residues at the same site can need different
        # nucleotide substitution classes; the prior must be able to tell
        # them apart (this is what fixes same-site wrong-residue errors).
        values = {alt: p.codon_spectrum(456, 'F', alt, GENOME, SPIKE)[0]
                  for alt in 'ACDEFGHIKLMNPQRSTVWY'}
        self.assertGreater(len(set(round(v, 4) for v in values.values())), 4)

    def test_convergent_strength_is_bounded(self):
        p = MutationPriors()
        ts, ss = p.convergent('R346T')
        self.assertGreater(ts, 0.5)
        self.assertGreater(ss, 0.5)
        self.assertEqual(p.convergent('A1B'), (0.0, 0.0))
        for t, v in p.tokens.items():
            self.assertTrue(0.0 <= v['strength'] <= 1.0)


class ApplyTests(unittest.TestCase):
    def setUp(self):
        self.votes = {'R346T': 2.0, 'F456L': 1.0, 'F456I': 0.5,
                      'A27S': 0.5, 'Q853R': 0.25}
        self.texts = {'b_szone_psm6': 'S Changes (67): R346T F456L',
                      'b_szone_psm4': 'S Changes (67): R346T F456L'}

    def _rec(self, weights=(1.0, 1.0), min_support=0.5):
        from recognizer.base import Observation, Recognition
        r = Recognition(key='x', texts=self.texts, declared=67,
                        variant_count=len(self.texts))
        r.votes = dict(self.votes)
        r.provenance = {t: (t, 'direct') for t in self.votes}
        r.observations = [Observation(token=t, weight=c, source='aggregate',
                                      kind='direct', family='aa')
                          for t, c in self.votes.items()]
        p = MutationPriors(spectrum_weight=weights[0],
                           convergent_weight=weights[1])
        rep = p.apply(r, GENOME, SPIKE, 'aa', min_support=min_support)
        return r, p, rep

    def test_only_existing_candidates_are_reweighted(self):
        r, p, rep = self._rec()
        self.assertEqual(set(r.votes), set(self.votes))
        self.assertEqual(r.provenance, {t: (t, 'direct') for t in self.votes})
        self.assertGreater(rep['tokens_boosted'], 0)
        self.assertFalse(rep['pool_membership_changed'])
        for t, c in self.votes.items():
            self.assertGreaterEqual(r.votes[t], c)
        for o in r.observations:
            self.assertAlmostEqual(o.weight, r.votes[o.token])
        self.assertEqual(r.prior_info['enabled'], True)

    def test_consensus_pool_membership_cannot_change(self):
        r, _, _ = self._rec()
        before = {t for t, c in self.votes.items() if c >= 1.0}
        after = {t for t, c in r.votes.items() if c >= 1.0}
        self.assertEqual(before, after)
        self.assertLess(r.votes['F456I'], 1.0)
        self.assertLess(r.votes['A27S'], 1.0)

    def test_sub_min_support_candidate_is_never_touched(self):
        r, _, _ = self._rec()
        self.assertEqual(r.votes['Q853R'], 0.25)

    def test_disabled_priors_restore_1_3_0_weights(self):
        r, _, rep = self._rec(weights=(0.0, 0.0))
        self.assertEqual(r.votes, self.votes)
        self.assertFalse(rep['enabled'])
        self.assertEqual(rep['tokens_boosted'], 0)

    def test_recurrent_token_beats_same_site_invented_residue(self):
        r, _, _ = self._rec()
        self.assertGreater(r.votes['F456L'] - self.votes['F456L'],
                           r.votes['F456I'] - self.votes['F456I'])

    def test_nt_family_uses_direct_substitution_spectrum(self):
        from recognizer.base import Recognition
        p = MutationPriors()
        r = Recognition(key='n', texts={'v': 'C23277T C23277G'}, declared=2)
        r.votes = {'C23277T': 2.0, 'C23277G': 1.0}
        r.observations = []
        rep = p.apply(r, GENOME, SPIKE, 'nt')
        self.assertGreater(r.votes['C23277T'] - 2.0,
                           r.votes['C23277G'] - 1.0)
        self.assertGreater(rep['tokens_boosted'], 0)
        for t, c in r.votes.items():
            self.assertAlmostEqual(r.vote_table()[t], c, places=6)

    def test_vote_table_stays_synchronized_with_multiple_observations(self):
        from recognizer.base import Observation, Recognition
        p = MutationPriors()
        r = Recognition(key='x', texts=self.texts, declared=67)
        r.votes = {'R346T': 3.0, 'F456L': 2.0}
        r.provenance = {t: (t, 'direct') for t in r.votes}
        r.observations = [
            Observation(token='R346T', weight=1.5, source='variant1',
                        kind='direct', family='aa'),
            Observation(token='R346T', weight=1.5, source='variant2',
                        kind='direct', family='aa'),
            Observation(token='F456L', weight=2.0, source='variant1',
                        kind='direct', family='aa'),
        ]
        rep = p.apply(r, GENOME, SPIKE, 'aa', min_support=0.5)
        self.assertGreater(rep['tokens_boosted'], 0)
        vt = r.vote_table()
        for t, c in r.votes.items():
            self.assertAlmostEqual(vt[t], c, places=6)

    def test_pipeline_applies_priors_and_can_disable_them(self):
        texts = self.texts
        kw = dict(genome=GENOME, spike_ref=SPIKE, family='aa',
                  segment_fn=io_utils.segment_s_changes, decoder='v2')
        a = RecognizerPipeline(**kw).recognize_texts('x', texts, declared=67)
        b = RecognizerPipeline(spectrum_weight=0.0, convergent_weight=0.0,
                               **kw).recognize_texts('x', texts, declared=67)
        self.assertEqual(set(a.votes), set(b.votes))
        self.assertTrue(a.prior_info['tokens_boosted'] > 0)
        self.assertFalse(b.prior_info['enabled'])
        self.assertTrue(any(a.votes[t] > b.votes[t] for t in a.votes))
        for t, c in a.votes.items():
            self.assertAlmostEqual(a.vote_table()[t], c, places=6)


if __name__ == '__main__':
    unittest.main()

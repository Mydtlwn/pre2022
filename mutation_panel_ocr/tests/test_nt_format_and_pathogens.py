# -*- coding: utf-8 -*-
"""Tests for stage-1 nucleotide format observation and the three-pathogen
reserved analyzer interface (1.5.0)."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
from analyzer import (default_analyzers, available_pathogens, load_pathogen,
                      describe_all, DEFAULT_PATHOGEN)
from analyzer.base import AnalysisContext
from analyzer.pathogen_format import PathogenFormatAnalyzer
from core import codons, io_utils
from recognizer import (NucleotideFormatRecognizer, BASES, LENGTH_RANGES,
                        letter_similarity, split_raw, RecognizerPipeline)
from voting import LayeredVoter

GENOME = io_utils.load_reference('/data/workspace/ref.fasta').upper()
SPIKE = codons.spike_reference(GENOME)


class FormatRulesTests(unittest.TestCase):
    def test_alphabet_and_confusion(self):
        self.assertEqual(BASES, frozenset("TCAG"))
        self.assertEqual(letter_similarity('A', 'A'), 1.0)
        self.assertGreater(letter_similarity('G', 'C'),
                           letter_similarity('T', 'A'))
        self.assertLess(letter_similarity('A', 'T'), 0.2)
        self.assertGreater(letter_similarity('C', 'G'), 0.8)

    def test_token_shape(self):
        self.assertEqual(split_raw('C23277T'), ('C', '23277', 'T'))
        self.assertEqual(split_raw('A1000G,'), ('A', '1000', 'G'))
        self.assertIsNone(split_raw('S Changes'))
        self.assertEqual(split_raw('T19I')[:2], ('T', '19'))

    def test_length_ranges_and_priors(self):
        self.assertEqual(LENGTH_RANGES[4], (1000, 9999))
        self.assertEqual(LENGTH_RANGES[5][1], 29999)
        r = NucleotideFormatRecognizer()
        p = r.infer_length_profile([])
        self.assertEqual(p['max_position'], 30000)
        self.assertEqual(p['genome_length'], 29903)
        self.assertEqual(p['five_digit_leading'], ['1', '2'])
        self.assertEqual(p['theory_frequency_order'], [5, 4, 2, 3, 1])
        self.assertLess(p['length_priors']['1'], p['length_priors']['5'])
        self.assertGreater(p['length_priors']['4'], p['length_priors']['3'])
        self.assertGreaterEqual(p['length_priors']['2'], p['length_priors']['3'])

    def test_five_digit_leading_digit_rule(self):
        r = NucleotideFormatRecognizer()
        ok = r.length_candidates('C23277T')
        bad = r.length_candidates('C93277T')
        self.assertGreater(ok['5'], bad['5'])
        self.assertGreater(bad['4'] / bad['5'], ok['4'] / ok['5'])
        self.assertLess(r.length_candidates('A1G')['1'],
                        r.length_candidates('A1000G')['4'])

    def test_density_implies_five_and_longest_block(self):
        r = NucleotideFormatRecognizer()
        toks = ['C23277T', 'A24000G', 'G25011T', 'T28001C', 'C29002A',
                'A1000G', 'T1234C']
        p = r.infer_length_profile(toks)
        self.assertEqual(p['dominant_length'], 5)
        self.assertTrue(p['high_density_implies_five'])
        self.assertEqual(p['longest_block']['length'], 5)
        self.assertEqual(p['highest_length_block']['length'], 5)
        self.assertTrue(p['longest_is_highest'])
        self.assertEqual(p['longest_block']['nt_probability'], 'high')

    def test_four_digit_left_of_five_digit(self):
        r = NucleotideFormatRecognizer()
        p = r.infer_length_profile(['A1000G', 'T1234C', 'C23277T', 'G25011T'])
        self.assertTrue(p['left_of_five_digit_blocks'])
        self.assertEqual(p['left_of_five_digit_blocks'][0]['left_length'], 4)
        self.assertTrue(p['left_of_five_digit_blocks'][0]['expect_four'])

    def test_two_three_digit_boundary(self):
        r = NucleotideFormatRecognizer(window=3)
        toks = ['A10G', 'C22T', 'G45A', 'T123C', 'A456G', 'C789T']
        p = r.infer_length_profile(toks)
        self.assertTrue(p['two_three_boundaries'])
        b = p['two_three_boundaries'][0]
        self.assertEqual(sorted([b['left_mode'], b['right_mode']]), [2, 3])
        self.assertTrue(any(h['two_three_boundary'] for h in p['token_hints']))
        for h in p['token_hints']:
            self.assertIn('left_lengths', h)
            self.assertIn('right_lengths', h)
            self.assertIn('letter_scores', h)
            self.assertIn('length_candidates', h)

    def test_apply_hands_format_info_to_recognition(self):
        from recognizer.base import Recognition, Observation
        rec = Recognition(key='n', declared=4,
                          texts={'v': 'C23277T A24000G G25011T T28001C'})
        rec.observations = [Observation(token='C23277T', weight=2.0,
                                        source='aggregate', raw='C23277T',
                                        family='nt')]
        p = NucleotideFormatRecognizer().apply(rec)
        self.assertEqual(rec.format_info, p)
        self.assertTrue(rec.handed_to_analyzer)
        self.assertEqual(rec.observations[0].meta['format_length'], 5)


class PathogenConfigTests(unittest.TestCase):
    def test_three_configs_exist(self):
        self.assertEqual(set(available_pathogens()),
                         {'sars', 'sars_cov_2', 'mers'})
        self.assertEqual(DEFAULT_PATHOGEN, 'sars_cov_2')
        s = describe_all()
        self.assertEqual(s['sars_cov_2']['status'], 'active')
        self.assertEqual(s['sars_cov_2']['spectrum_entries'], 12)
        self.assertGreater(s['sars_cov_2']['recurrent_tokens'], 10)

    def test_sars_and_mers_are_two_empty_objects(self):
        for name in ('sars', 'mers'):
            p = load_pathogen(name)
            self.assertTrue(p.is_reserved())
            self.assertEqual(len(p.objects), 2)
            self.assertTrue(p.objects)
            for obj in p.objects:
                self.assertIsInstance(obj, dict)
                self.assertTrue(obj)
                for v in obj.values():
                    self.assertEqual(v, "", (name, obj))
            self.assertEqual(p.spectrum, {})

    def test_only_selected_config_is_active(self):
        p = load_pathogen('sars_cov_2')
        self.assertFalse(p.is_reserved())
        self.assertTrue(p.pending_user_content)
        self.assertEqual(p.doc.get('user_notes'), "")
        self.assertEqual(p.alphabet, ['T', 'C', 'A', 'G'])
        self.assertEqual(p.stable_letters, ['T', 'A'])
        self.assertEqual(p.easy_confusion, ['G', 'C'])
        self.assertEqual(p.length_range(4), (1000, 9999))
        self.assertAlmostEqual(p.spectrum_relative('C', 'T'), 1.0)
        self.assertLess(p.spectrum_relative('C', 'G'), 0.02)
        self.assertIn('FLiRT', p.named_patterns)
        self.assertEqual(p.length_prior(5), 1.0)

    def test_default_analyzer_unchanged_and_optional_layer(self):
        base = default_analyzers()
        self.assertEqual(len(base.layers), 8)
        with_p = default_analyzers(load_pathogen('sars_cov_2'))
        self.assertEqual(with_p.layers[-1], 'pathogen_format')
        self.assertEqual(len(with_p.layers), 9)

    def test_format_layer_is_inert_for_aa(self):
        a = PathogenFormatAnalyzer(load_pathogen('sars_cov_2'))
        self.assertEqual(a.analyze('R346T', AnalysisContext(family='aa',
                         format_info={'dominant_length': 5})), ([], {}))
        self.assertEqual(a.analyze('C23277T', AnalysisContext(family='nt')),
                         ([], {}))
        ev, facts = a.analyze('C23277T', AnalysisContext(
            family='nt', raw='C23277T', format_info={'dominant_length': 5}))
        self.assertTrue(ev)
        self.assertEqual(facts['pathogen'], 'sars_cov_2')
        self.assertTrue(facts['format_in_range'])
        self.assertEqual(facts['format_length'], 5)

    def test_pipeline_nt_passes_format_info_to_voter(self):
        text = 'C23277T A24000G G25011T T28001C'
        pipe = RecognizerPipeline(GENOME, SPIKE, family='nt')
        rec = pipe.recognize_texts('n', {'v': text}, declared=4)
        self.assertTrue(rec.format_info['token_hints'])
        voter = LayeredVoter(GENOME, SPIKE, 'nt',
                             analyzer=default_analyzers(load_pathogen('sars_cov_2')))
        out, _ = voter.decode_batch([rec])
        self.assertIn('n', out)


if __name__ == '__main__':
    unittest.main()

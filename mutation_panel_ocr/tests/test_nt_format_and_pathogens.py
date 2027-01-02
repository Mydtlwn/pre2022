# -*- coding: utf-8 -*-
"""Tests for stage-1 nucleotide format observation and the three-pathogen
reserved analyzer interface (1.5.0)."""
import http.server
import os
import pathlib
import sys
import tempfile
import threading
import unittest

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
from analyzer import (default_analyzers, available_pathogens, load_pathogen,
                      describe_all, create_pathogen_config, DEFAULT_PATHOGEN,
                      PathogenConfigError)
from analyzer.pathogens import CONFIG_DIR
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
            p = load_pathogen(name, validate=False)
            self.assertTrue(p.is_reserved())
            self.assertEqual(len(p.objects), 2)
            self.assertTrue(p.objects)
            for obj in p.objects:
                self.assertIsInstance(obj, dict)
                self.assertTrue(obj)
                for v in obj.values():
                    self.assertEqual(v, "", (name, obj))
            self.assertEqual(p.spectrum, {})

    def test_reserved_configs_fail_with_actionable_error(self):
        for name in ('sars', 'mers'):
            with self.assertRaises(PathogenConfigError) as ctx:
                load_pathogen(name)
            msg = str(ctx.exception)
            self.assertIn('没有配置数据', msg)
            self.assertIn('--create-pathogen', msg)
            self.assertIn('--pathogen-config', msg)
            summary = describe_all()[name]
            self.assertFalse(summary['usable'])
            self.assertIn('没有配置数据', summary['issues'][0])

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


def _base_doc(name='custom_virus', ref=''):
    with open(os.path.join(CONFIG_DIR, 'sars_cov_2.yaml'), encoding='utf-8') as f:
        doc = yaml.safe_load(f)
    doc['pathogen'] = name
    doc['filled'] = True
    doc['status'] = 'active'
    doc['pending_user_content'] = False
    doc['user_notes'] = ''
    doc['reference'] = ref or '/tmp/demo.fasta'
    doc['genome_length'] = 12
    doc['max_position'] = 12
    doc['five_digit_leading'] = []
    return doc


class CustomPathogenConfigTests(unittest.TestCase):
    def test_create_template_is_arbitrary_name_and_starts_unfilled(self):
        with tempfile.TemporaryDirectory() as d:
            path = create_pathogen_config('new_virus_variant', config_dir=d)
            self.assertTrue(os.path.isfile(path))
            self.assertTrue(path.endswith('new_virus_variant.yaml'))
            with open(path, encoding='utf-8') as f:
                text = f.read()
            # YAML file content is English-only per project convention.
            self.assertIn('# Pathogen config template', text)
            self.assertNotIn('病原体', text)
            with self.assertRaises(PathogenConfigError) as ctx:
                load_pathogen('new_virus_variant', config_dir=d)
            self.assertIn('没有配置数据', str(ctx.exception))

    def test_create_template_prefills_lengths_from_local_fasta(self):
        with tempfile.TemporaryDirectory() as d:
            fa = pathlib.Path(d) / 'demo.fasta'
            fa.write_text('>demo\nACGTACGTACGT\n', encoding='utf-8')
            path = create_pathogen_config('fasta_virus', config_dir=d,
                                          reference_fasta=str(fa))
            with open(path, encoding='utf-8') as f:
                doc = yaml.safe_load(f)
            self.assertEqual(doc['reference'], str(fa))
            self.assertEqual(doc['genome_length'], 12)
            self.assertEqual(doc['max_position'], 12)

    def test_custom_config_can_be_completed_and_loaded(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / 'custom_virus.yaml'
            doc = _base_doc('custom_virus', ref='/tmp/custom.fasta')
            doc['nucleotide_alphabet'] = ['A', 'C', 'G', 'R']
            doc['confusion_rules'] = {
                'stable_letters': ['A', 'C'],
                'easy_confusion': ['G', 'R'],
                'stable_similarity': 0.3,
                'easy_confusion_similarity': 0.77,
                'identical_similarity': 1.0,
            }
            doc['five_digit_leading'] = ['5']
            doc['length_ranges'] = {
                '1': {'min': 1, 'max': 9},
                '2': {'min': 10, 'max': 12},
            }
            doc['length_priors'] = {'1': 0.2, '2': 1.0}
            doc['theory_frequency_order'] = [2, 1]
            doc['nucleotide_spectrum'] = {'AtoC': {'relative': 0.2}}
            path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding='utf-8')
            p = load_pathogen('custom_virus', config_dir=d)
            self.assertEqual(p.name, 'custom_virus')
            self.assertTrue(p.summary()['usable'])
            self.assertIn('custom_virus', available_pathogens(d))
            self.assertEqual(p.letter_similarity('G', 'R'), 0.77)
            self.assertEqual(p.letter_similarity('A', 'C'), 0.3)
            # nt-format observer uses the config, not hardcoded SARS values.
            r = NucleotideFormatRecognizer.from_pathogen(p)
            self.assertEqual(r.alphabet_order, ('A', 'C', 'G', 'R'))
            self.assertEqual(r.max_position, 12)
            self.assertEqual(r.length_ranges[2], (10, 12))
            self.assertEqual(r.length_candidates('G12R')['2'],
                             round(1.0 * 3.0 * 1.5, 4))

    def test_incomplete_filled_config_lists_empty_attributes(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / 'broken.yaml'
            doc = _base_doc('broken', ref='/tmp/broken.fasta')
            doc['genome_length'] = None
            doc['confusion_rules'] = {}
            doc['nucleotide_spectrum'] = {}
            path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding='utf-8')
            with self.assertRaises(PathogenConfigError) as ctx:
                load_pathogen('broken', config_dir=d)
            msg = str(ctx.exception)
            self.assertIn('不能用于判定', msg)
            self.assertIn('genome_length', msg)
            self.assertIn('confusion_rules', msg)
            self.assertIn('nucleotide_spectrum', msg)

    def test_explicit_config_path_and_file_uri(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / 'explicit.yaml'
            path.write_text(yaml.safe_dump(_base_doc('explicit', ref='/tmp/x.fasta'),
                                           sort_keys=False), encoding='utf-8')
            p1 = load_pathogen(config_path=str(path))
            p2 = load_pathogen(config_path=path.as_uri())
            self.assertEqual(p1.name, 'explicit')
            self.assertEqual(p2.name, 'explicit')

    def test_cdn_http_config_and_reference_urls(self):
        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *args):
                pass
        with tempfile.TemporaryDirectory() as d:
            fa = pathlib.Path(d) / 'cdn.fasta'
            fa.write_text('>cdn\nACGTACGTACGT\n', encoding='utf-8')
            cfg = pathlib.Path(d) / 'cdn_virus.yaml'
            doc = _base_doc('cdn_virus', ref='placeholder')
            doc['reference'] = '__BASE__cdn.fasta'
            cfg.write_text(yaml.safe_dump(doc, sort_keys=False), encoding='utf-8')
            server = http.server.ThreadingHTTPServer(
                ('127.0.0.1', 0),
                lambda *a, **k: Handler(*a, directory=d, **k))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = 'http://127.0.0.1:%d/' % server.server_address[1]
                text = cfg.read_text(encoding='utf-8').replace('__BASE__', base)
                cfg.write_text(text, encoding='utf-8')
                p = load_pathogen(config_path=base + 'cdn_virus.yaml')
                self.assertEqual(p.reference_source(), base + 'cdn.fasta')
                seq = io_utils.load_reference(p.reference_source())
                self.assertEqual(len(seq), 12)
            finally:
                server.shutdown()
                server.server_close()

    def test_format_analyzer_refuses_reserved_profile(self):
        p = load_pathogen('mers', validate=False)
        with self.assertRaises(PathogenConfigError):
            PathogenFormatAnalyzer(p)
        with self.assertRaises(PathogenConfigError):
            NucleotideFormatRecognizer.from_pathogen(p)

    def test_format_analyzer_uses_custom_alphabet_and_rules(self):
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / 'custom_virus.yaml'
            doc = _base_doc('custom_virus', ref='/tmp/custom.fasta')
            doc['nucleotide_alphabet'] = ['A', 'C', 'G', 'R']
            doc['confusion_rules'] = {
                'stable_letters': ['A', 'C'],
                'easy_confusion': ['G', 'R'],
                'stable_similarity': 0.3,
                'easy_confusion_similarity': 0.77,
                'identical_similarity': 1.0,
            }
            doc['five_digit_leading'] = ['5']
            doc['length_ranges'] = {
                '1': {'min': 1, 'max': 9},
                '2': {'min': 10, 'max': 12},
            }
            doc['length_priors'] = {'1': 0.2, '2': 1.0}
            doc['theory_frequency_order'] = [2, 1]
            doc['nucleotide_spectrum'] = {'AtoC': {'relative': 0.2}}
            path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding='utf-8')
            p = load_pathogen('custom_virus', config_dir=d)
            a = PathogenFormatAnalyzer(p)
            ev, facts = a.analyze('T12R', AnalysisContext(
                family='nt', raw='T12R', format_info={'token_hints': []}))
            self.assertTrue(ev)
            # T is not in the configured alphabet (A,C,G,R), so it must not
            # receive the old hardcoded TCAG identity score 1.0.
            self.assertEqual(facts['format_letter_similarity'], [0.35, 1.0])
            self.assertTrue(facts['format_in_range'])
            self.assertEqual(facts['pathogen'], 'custom_virus')


if __name__ == '__main__':
    unittest.main()

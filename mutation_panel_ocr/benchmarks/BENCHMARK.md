# Benchmark

Reproduce from the repository root with `python3 mutation_panel_ocr/benchmarks/evaluate.py`.

## Setup

- Gold standard: `AI_Chat/AI_public.yml hunyuan_part.s_aa_mutations (audited)`, **63 images / 4107 tokens**, each list previously checked against its panel `S Changes (N)` count.
- Generic baseline engine: `tesseract 4.1.1` with `eng` data, used as a stand-in for a general OCR service; no hosted OCR endpoint was called.
- Evaluated architecture: `recognizer / analyzer / layered_voter` with 8 layers: `nucleotide_site, amino_acid_site, residue_transition, glycosylation, charge, other_properties, literal_evidence, site_literal_competition`; analysis weight 1.0, literal weight 1.5, consensus pool 176 keys.
- Metrics are micro-averaged token precision / recall / F1 over all images, plus `site_hit_rate` (recovered gold sites / gold sites) and `residue_accuracy` (correct alternate residue among recovered sites).

## Results (current 1.3.0 script)

| Method | Precision | Recall | F1 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| Generic OCR, single pass + regex | 0.9857 | 0.6394 | 0.7757 | 2626 | 38 | 1481 |
| Generic OCR, multivariant pool + regex | 0.9793 | 0.7835 | 0.8706 | 3218 | 68 | 889 |
| Legacy consensus (control in same script) | 0.9679 | 0.9679 | 0.9679 | 3975 | 132 | 132 |
| **mutation_panel_ocr 1.3.0 layered (8 layers)** | 0.9749 | 0.9749 | 0.9749 | 4004 | 103 | 103 |

Site hit rate 0.9752, residue accuracy 0.9998 on the 63-image gold.

F1 over the best generic baseline: **+0.1041**. Relative to the legacy consensus control in the same script: **+0.0068**; false positives 132 -> **104**, misses 132 -> **104**.

## Why the layered architecture helps

- The single generic pass misses 1481 of 4107 tokens; the multivariant generic pool raises recall to 0.7835 but its raw character stream has to be constrained by the domain grammar before it is usable.
- Hard site layers enforce the reference base/residue constraint; the residue-transition layer adds BLOSUM62, all-minimal-codon-option, own-nucleotide and OCR-confusion evidence; glycosylation, charge and property layers flag chemically unusual transitions; the literal-evidence layer records how each candidate was produced. The voter uses these as soft evidence on top of the OCR vote, then screens to one alternate per site.
- This removes 28 false positives and 28 misses relative to the same-script legacy control.
- `exact_images` is 0 for every method: no method reproduces all 63 complete lists exactly. The tool reports `missing_count`, `hard_rejected` and per-token `analysis` instead of padding to the declared count.
- This measures one narrow task (mutation-panel token transcription). It is not a general OCR benchmark and implies no ranking of general-purpose OCR products.

## Version history (same 63-image gold, script versions differ)

| Version | F1 | Note |
|---|---:|---|
| 1.0.0 | 0.9126 | word-boundary decoder, no flow scan |
| 1.1.0 | 0.9608 | glued-token flow scan, unique alternate per site |
| 1.2.0 | 0.9688 | recognizer / analyzer / layered voter |
| 1.2.1 | 0.9747 | flow noise rejection, corrupted-heading recovery, deterministic ordering, min-support guard |
| 1.2.2 | 0.9747 | provenance channel, 7 layers, explicit nt-codon evidence; unchanged benchmark score |
| 1.2.3 | 0.9747 | joint release with Doubao: + segmentation recovery, garbled-variant gate, 28 tests; unchanged benchmark score |
| 1.3.0 | 0.9749 | site-internal literal competition, 8 layers, error-separation metrics, 36 tests |

The earlier version numbers come from their own evaluation scripts and are provided as history, not as a same-script comparison.

## TA.1_429 held-out check (2027-01-01)

Against Doubao's verified capture panel text (67 S mutations from root, same list for capture index 1 and index 429): official tesseract + naive regex F1 0.4932; mutation_panel_ocr 1.2.1 F1 0.8358; 1.2.2 F1 0.8507 (10 false positives, 10 misses). TA.1_001, an independent OCR run of another screenshot with the same gold list, stays at 0.5714 in both versions. In 1.3.0: TA.1_429 is 0.8955 (7 FP / 7 FN) and TA.1_001 is 0.6094 (22 FP / 28 FN); see `AI_Chat/OCR_tests/mutation_panel_ocr_v1_3_regression.md`. Full token lists and error classes are in `AI_Chat/OCR_tests/ocr_eval_TA1_429.md`. This is a single-layout check, not part of the 63-image benchmark.

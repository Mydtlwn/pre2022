# Benchmark

Reproduce from the repository root with `python3 mutation_panel_ocr/benchmarks/evaluate.py`.

## Setup

- Gold standard: `AI_Chat/AI_public.yml hunyuan_part.s_aa_mutations (audited)`, **63 images / 4107 tokens**, each list previously checked against its panel `S Changes (N)` count.
- Generic baseline engine: `tesseract 4.1.1` with `eng` data, used as a stand-in for a general OCR service; no hosted OCR endpoint was called.
- Evaluated architecture: `recognizer / analyzer / layered_voter` with layers `nucleotide_site, amino_acid_site, residue_transition, glycosylation, charge, other_properties`, analysis weight 1.0, consensus pool 177 keys.
- Metrics are micro-averaged token precision / recall / F1 over all images.

## Results

| Method | Precision | Recall | F1 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| Generic OCR, single pass + regex | 0.9857 | 0.6394 | 0.7757 | 2626 | 38 | 1481 |
| Generic OCR, multivariant pool + regex | 0.9793 | 0.7835 | 0.8706 | 3218 | 68 | 889 |
| Legacy consensus (1.1 path, control) | 0.9679 | 0.9679 | 0.9679 | 3975 | 132 | 132 |
| **mutation_panel_ocr 1.2.1 layered** | 0.9747 | 0.9747 | 0.9747 | 4003 | 104 | 104 |

F1 over the best generic baseline: **+0.1041** (12.0% relative). Relative to the legacy consensus control in the same script: **+0.0068**; false positives 132 -> **104**, misses 132 -> **104**.

## Why the layered architecture helps

- The generic engines either miss about a third of the tokens (single pass) or emit 2007 false positives (multivariant pool).
- Hard site layers enforce the reference base/residue constraint; the residue-transition layer adds BLOSUM62, all-minimal-codon-option and OCR-confusion evidence; glycosylation, charge and property layers flag chemically unusual transitions. The voter uses these as soft evidence on top of the OCR vote, then screens to one alternate per site.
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
| 1.2.2 | 0.9747 | multi-char corrupted S headings, bare-Nt rejection, destroyed-heading tail recovery, garbled-variant gate; TA.1_429 offline F1 0.8358 -> 0.8657 |

Numbers are reproducible from the current script; the earlier version numbers come from their own evaluation scripts and are provided as history, not as a same-script comparison.

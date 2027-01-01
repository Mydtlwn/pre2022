# Benchmark

Reproduce from the repository root with `python3 mutation_panel_ocr/benchmarks/evaluate.py`.

## Setup

- Gold standard: `AI_Chat/AI_public.yml hunyuan_part.s_aa_mutations (audited)`, **63 images / 4107 tokens**, each list previously checked against its panel `S Changes (N)` count.
- Generic baseline engine: `tesseract 4.1.1` with `eng` data, used as a stand-in for a general OCR service; no hosted OCR endpoint was called.
- Batch consensus pool: 95 position/alternate keys, consensus weight 0.6.
- Metrics are micro-averaged token precision / recall / F1 over all images.

## Results

| Method | Precision | Recall | F1 | TP | FP | FN |
|---|---:|---:|---:|---:|---:|---:|
| Generic OCR, single pass + regex | 0.9399 | 0.6394 | 0.761 | 2626 | 168 | 1481 |
| Generic OCR, multivariant pool + regex | 0.6159 | 0.7835 | 0.6897 | 3218 | 2007 | 889 |
| **mutation_panel_ocr** | 0.9126 | 0.9126 | 0.9126 | 3748 | 359 | 359 |

F1 improvement over the best generic baseline: **0.1516** (19.9% relative); recall 0.6394 -> **0.9126**, false positives on the multivariant pool 2007 -> **359**.

## Reading the numbers

- The single generic pass is precise but misses roughly a third of the tokens; pooling generic variants recovers recall at the cost of 2007 false positives.
- The domain grammar removes most of those false positives (reference hard constraint), while the confusion corrector and batch consensus recover much of the recall.
- `exact_images` is 0 for every method: no method reproduces all 63 complete lists exactly. The tool reports `missing_count` and `conflicts` instead of padding to the declared count.
- This measures one narrow task (mutation-panel token transcription). It is not a general OCR benchmark and implies no ranking of general-purpose OCR products.

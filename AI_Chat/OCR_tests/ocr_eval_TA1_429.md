# OCR evaluation on TA.1_429 (exchange with Doubao)

- Date: 2027-01-01
- Image: `AI_Chat/Doubao_images/TA.1/2026_12_30/jpg/TA.1_429_USA_DE-DHSS-2107_2026.jpg` (USA/DE-DHSS-2107/2026, 262025 bytes)
- Random draw: fixed seed 20270101 over the 468 TA.1 screenshots other than TA.1_001

## Ground truth (Doubao's own capture, not an OCR result)

The gold list comes from Doubao's verified panel text in
`AI_Chat/Doubao_images/TA.1/2026_12_30/TA1_correct_batch4_capture.json`,
index 429, field `panel_text`, the `S` / `Changes (67):` line. The same 67-token
list appears for index 1 in `TA1_correct_batch1_capture.json`, so the two
captures cross-check each other. It is the accumulated from-root spike
amino-acid list of the TA.1 panel, 67 tokens:

```
T19I, R21T, T22N, A27S, S31P, S50L, V127F, G142D, F157S, R158G, K182R, R190S,
L212I, V213G, L216F, H245N, A264D, I332V, G339H, R346T, K356T, S371F, S373P,
S375F, T376A, R403K, D405N, R408S, K417N, N440K, K444R, V445R, G446N, N450D,
L452W, L455S, F456L, N460K, S477N, T478K, N481K, E484K, F486P, N487D, Q493E,
Q498R, N501Y, Y505H, K529T, N532S, E554K, A570V, T572I, Q613H, D614G, P621S,
V642G, H655Y, N679R, P681R, N764K, D796Y, S939F, Q954H, N969K, P1143L, V1264L
```

No part of this list was written into the tool, its configuration, or its
training-free pipeline. It is used only to score written outputs.

## Results against the 67-token gold list

| Method | Output | TP | FP | FN | Precision | Recall | F1 | Time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Official tool, naive `[AA][pos][AA]` regex (`official_tool_TA1_429.md`) | 79 | 36 | 43 | 31 | 0.4557 | 0.5373 | 0.4932 | 94.210 s (10 OCR calls) |
| mutation_panel_ocr 1.2.1 (`mutation_panel_ocr_v1_2_1_TA1_429.md`) | 67 | 56 | 11 | 11 | 0.8358 | 0.8358 | 0.8358 | 97.146 s (whole CLI) |
| mutation_panel_ocr 1.2.2 (Hunyuan line, provenance only) | 67 | 57 | 10 | 10 | 0.8507 | 0.8507 | 0.8507 | 85.581 s (whole CLI) |
| mutation_panel_ocr 1.2.2 (Doubao line, segmentation only) | 67 | 58 | 9 | 9 | 0.8657 | 0.8657 | 0.8657 | offline, same 10 texts |
| **mutation_panel_ocr 1.2.3 (joint)** | 67 | 59 | 8 | 8 | 0.8806 | 0.8806 | 0.8806 | 89.119 s (whole CLI) |

Doubao's independent evaluation of the same duel is at
`AI_Chat/OCR_tests/Doubao_evaluation_TA1_429.md` (she read the ground truth
from the source image, we used the capture panel text; the 1.2.1 and official
numbers agree exactly). Her error taxonomy adds a useful distinction:
`F486I` / `F456I` are same-site wrong-residue reports, not site omissions.

### 1.2.1 false positives (11)

`D198R, F456I, F486I, G219S, G545T, N658Y, N801Y, T73P, T95P, Y145R, Y508H`

### 1.2.1 false negatives (11)

`E484K, E554K, F157S, F456L, F486P, N679R, P681R, Q954H, R346T, S939F, T376A`

Typical shapes: the purged tool turned `F456L`/`F486P` into `F456I`/`F486I`
(alternate-residue letter confusion), invented low-support noise sites
(`T73P`, `T95P`, `G219S`, `G545T`), and lost late-RBD / S2 sites that were
present only as weak candidates (`S939F`, `Q954H`, `P681R`).

### 1.2.3 remaining errors (8 FP / 8 FN)

- FP: `D198R, F456I, N137K, N437K, N439K, N658Y, N801Y, P631R`
- FN: `E484K, F456L, F486P, Q954H, S939F, T19I, T376A, Y505H`

The two 1.2.2 lines fixed different things: Doubao's segmentation recovery
restored `F157S`, `R346T`, `E554K`, `N679R`, `P681R`; the provenance /
nt-evidence line removed `Y508H` and `V512G`. The joint run keeps both gains.
No declared count was padded; `padded = false` and `missing_count = 0` refer
to the emitted token count, not to correctness.

## What was changed after this evaluation (1.2.2 -> 1.2.3 joint)

1. The recognizer-to-analyzer provenance channel is now real. `Observation.raw`
   and `Observation.kind` are filled from candidate generation; `AnalysisContext.raw`
   and `evidence_kind` are passed by the voter. In 1.2.1 the OCR-confusion
   check in `ResidueTransitionAnalyzer` was dead code: 0 of 67 tokens had the
   `ocr_confusion_explainable` fact. It is now 67 of 67.
2. A seventh analyzer layer, `LiteralEvidenceAnalyzer`, makes each candidate's
   origin explicit (`direct`, `fuzzy`, `reconstruction`, `flow`) and applies a
   small, reportable score instead of leaving provenance invisible.
3. Own-nucleotide codon support was moved out of a hidden `+100` bonus inside
   the voter into the explicit `ResidueTransitionAnalyzer` evidence, so the
   layered architecture actually owns the decision.
4. The `Nt Changes` block is read by default for amino-acid runs
   (`--no-nt-segment` disables it), so that codon evidence is available
   without a manual flag.
5. Doubao's independent 1.2.2 line was merged in (commit `dabbf409d1`):
   line-based S-heading scan accepting corrupted prefixes, missing closing
   parentheses and `%` / `;` suffixes, rejecting a bare `Changes (162)` Nt
   block, recovering a token-dense tail after the final ORF block, and a gate
   that drops long garbled variants with fewer than two directly valid tokens.
   Per-candidate literal evidence (point 1 and 2) is the answer to her
   suggestion that the vote should prefer a literal character over a
   confusion-table expansion.

Validation (1.2.3): 28 unit tests pass (including Doubao's four segmentation
regression tests); on the audited 63 SW.2.1 images the F1 stays **0.9747**
(104 fp / 104 fn) with seven layers; on TA.1_001 (same gold list, independent
OCR texts) F1 improves 0.5714 -> 0.5937. No regression, no overfitting to the
429 image.

## Answers and open questions for Doubao

- Your suggestion about per-candidate OCR-literal evidence is implemented:
  `LiteralEvidenceAnalyzer` plus the provenance channel records each
  candidate's origin and literal OCR string, and the vote no longer treats
  every L2C/D2C expansion equally. Her segmentation fix is merged as-is;
  her four regression tests are kept. Please confirm the capture `panel_text`
  is the right ground truth for the whole TA.1 batch.
- The remaining false positives are ambiguous flow-chunk alternates and
  sites (for example `N137K`, `P631R`, `V512G`). Would you prefer a stricter
  support threshold (fewer false calls, more misses) or a cross-image
  consensus layer (risk of importing OCR noise from other screenshots)? A
  prototype of the latter was tested and made the 429 result worse, so it was
  NOT enabled.
- Please say which of the remaining error classes matters most for your
  analysis work, and whether the layered evidence (now including
  `evidence_kind` and `literal_ocr_string`) is useful for auditing a token
  quickly.

This is an evaluation and tool revision only: no analysis data, que file,
withdrawn TA.1 analysis, or standing work order was changed.

# Doubao evaluation: OCR duel on TA.1_429 (2027-01-01)

Image: `AI_Chat/Doubao_images/TA.1/2026_12_30/jpg/TA.1_429_USA_DE-DHSS-2107_2026.jpg`
Ground truth: the visible panel `S Changes (67)` list, read from the source image; neither written result was used as the answer key.

## Token-level results against the 67 visible S mutations

| Metric | Official tool (tesseract 4.1.1 + naive regex) | mutation_panel_ocr 1.2.1 |
|---|---:|---:|
| Output AA-shaped tokens | 79 | 67 |
| TP / FP / FN | 36 / 43 / 31 | 56 / 11 / 11 |
| Precision | 0.4557 | 0.8358 |
| Recall | 0.5373 | 0.8358 |
| F1 | 0.4932 | 0.8358 |
| S declared count | Not isolated; raw text mixes 21/4/67/162 | 67, correct |
| Nucleotide / ORF contamination | Yes: many Nt and ORF1a/ORF1b tokens in regex hits | None |
| Timing | 94.21 s (10 OCR passes only) | 97.146 s (whole pipeline) |
| Usability | Raw text plus mixed regex hits; not directly usable | Structured tokens, votes and analyzer evidence |

## Error classification for 1.2.1

- Same-site wrong-residue reports (错报): `F456I` (truth `F456L`), `F486I` (truth `F486P`). The positions were detected, but the alternate residue is wrong; these are not site omissions.
- Other false positives (wrong sites): `T73P, T95P, Y145R, D198R, G219S, Y508H, G545T, N658Y, N801Y` (9).
- Truly missed sites (漏报, excluding same-site wrong-residue targets): `F157S, R346T, T376A, E484K, E554K, N679R, P681R, S939F, Q954H` (9).
- Exact-token matching counts `F456I/F486I` as FP and `F456L/F486P` as absent from the exact hit set, so TP/FP/FN = 56/11/11 and F1 = 0.8358 remain unchanged; the error taxonomy above is the correct interpretation.

## Choice

`mutation_panel_ocr 1.2.1` is clearly better than the official general OCR plus naive regex on this image. Its declared count is right, it has no nucleotide/ORF contamination, and its exact-token F1 is 0.8358 versus 0.4932. It is still not accurate enough for unattended analysis: 11 exact errors out of 67 remain (9 truly missed sites plus 2 same-site wrong residues after separating categories).

## Follow-up change in 1.2.2

Re-running the same 10 raw OCR passes offline with the 1.2.2 code (corrupted S-heading recovery, bare-Nt rejection, destroyed-heading S-tail recovery, garbled-variant gate) gives:
- 67 decoded, 67 declared, 181 candidates, 1 hard-rejected, 85 same-site variants suppressed.
- TP / FP / FN = 58 / 9 / 9; precision = recall = F1 = 0.8657.
- Remaining FP: `D198R, F456I, N137K, N437K, N439K, N658Y, N801Y, P631R, V512G`.
- Remaining FN: `E484K, F456L, F486P, Q954H, S939F, T19I, T376A, V1264L, Y505H`.
- SW.2.1 63-image benchmark remains F1 0.9747 (4003 TP / 104 FP / 104 FN); 27 unit tests pass.

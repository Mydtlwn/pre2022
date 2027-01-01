# OCR test 6: mutation_panel_ocr 1.2.1 on TA.1_429

- Test date: 2027-01-01
- Image: `TA.1_429_USA_DE-DHSS-2107_2026.jpg` (262025 bytes, md5 `3971293248f767728c41bb45d4cbc377`)
- Image source: https://github.com/Mydtlwn/pre2022/blob/main/AI_Chat/Doubao_images/TA.1/2026_12_30/jpg/TA.1_429_USA_DE-DHSS-2107_2026.jpg
- Selection: random draw with fixed seed 20270101 from the 468 TA.1 screenshots other than the previously tested TA.1_001; no cherry-picking of the result
- Panel crop: `[300, 470, 1800, 640]` (x1,y1,x2,y2)
- Shared preprocessing: the same 5 variants ['v1_plain', 'v2_invert', 'v3_inv_big', 'v4_inv_bin', 'v5_gray'], each OCR'd at psm 6 and psm 4 (10 passes)
- Variant sizes: {"v1_plain": [3000, 340], "v2_invert": [3000, 340], "v3_inv_big": [4500, 510], "v4_inv_bin": [4500, 510], "v5_gray": [3900, 442]}
- Tool under test: mutation_panel_ocr 1.2.1, downloaded from pre2022 HEAD (commit 47713224b7) into the sandbox and verified blob-by-blob against the remote tree; recognizer / analyzer / layered voter
- Ground truth for judging: the `S Changes (67)` list visible on the panel in the source image; no token list was used as an automatic answer key

## Architecture and timing

- Version `1.2.1`, architecture `layered`, layers: nucleotide_site, amino_acid_site, residue_transition, glycosylation, charge, other_properties
- Total wall time (whole CLI subprocess, preprocessing + 10 OCR passes + six analysis layers + voting): **97.146 s**
- Passes: 10 (5 variants x 2 psm), character whitelist off; analysis weight 1.0, consensus weight 0.6
- Consensus pool size: 69

## Recognized content

- Panel declared count (majority across OCR variants): **67**
- Decoded tokens: **67**, missing **0**, `padded = False`
- Candidates considered: 151; hard-rejected: 2; same-site variants suppressed: 68; recorded conflicts: 0

### Decoded spike amino-acid tokens (position sorted)

```
T19I, R21T, T22N, A27S, S31P, S50L, T73P, T95P, V127F, G142D, Y145R, R158G, K182R, R190S, D198R, L212I, V213G, L216F, G219S, H245N, A264D, I332V, G339H, K356T, S371F, S373P, S375F, R403K, D405N, R408S, K417N, N440K, K444R, V445R, G446N, N450D, L452W, L455S, F456I, N460K, S477N, T478K, N481K, F486I, N487D, Q493E, Q498R, N501Y, Y505H, Y508H, K529T, N532S, G545T, A570V, T572I, Q613H, D614G, P621S, V642G, H655Y, N658Y, N764K, D796Y, N801Y, N969K, P1143L, V1264L
```

### Per-token vote table (top 25)

| Token | Vote |
|---|---:|
| T22N | 4.0 |
| G142D | 4.0 |
| V213G | 4.0 |
| L216F | 4.0 |
| H245N | 4.0 |
| K356T | 4.0 |
| R403K | 4.0 |
| K444R | 4.0 |
| S477N | 4.0 |
| T478K | 4.0 |
| N487D | 4.0 |
| K529T | 4.0 |
| D614G | 4.0 |
| N764K | 4.0 |
| D796Y | 4.0 |
| V445R | 3.0 |
| S373P | 2.5 |
| S375F | 2.5 |
| R408S | 2.5 |
| V127F | 2.5 |
| G446N | 2.5 |
| R190S | 2.0 |
| A264D | 2.0 |
| G339H | 2.0 |
| K417N | 2.0 |

### Analyzer facts over the selected tokens

- Glycosylation events: 3 sequon gains, 2 sequon losses (deglycosylation), 62 none
- Charge-class changes: neutral->neutral 33, neutral->basic 13, basic->neutral 9, neutral->acidic 5, basic->basic 3, acidic->neutral 3, acidic->basic 1
- Spike regions: NTD 21, RBD 31, S1_subdomain 9, S2_fusion_peptide 3, cytoplasmic_tail 2, S2_core 1
- Every selected token carries `facts` and `evidence` in the output JSON: nucleotide/amino-acid site validity, BLOSUM62, all minimal codon options, OCR-confusion explainability, sequon change, charge and hydropathy/volume/special-residue properties.

## Same-input verification

- The 10 raw OCR texts produced by the official tool were fed into the downloaded tool's recognizer/analyzer/voter offline. Declared count from majority vote: **67**; votes: **151**; result identical to the CLI end-to-end run: **True**.
- Therefore both tools saw the same image, the same crop and the same 10 OCR passes; the difference between the two result files comes only from the domain grammar, the six analyzer layers and the layered vote.

## Honest limitations

- TA.1-style glued panels are still the hardest case: some low-quality positions and wrong alternate residues remain in the list above. They are reported, not hidden or padded.
- The declared count is an upper bound only; no token is invented to reach 67.
- Timing includes preprocessing, analysis and decoding that the official-tool timing excludes; the 10 OCR passes themselves use the same variant images in both runs.
- Glycosylation / charge / property scores are plausibility priors, not proof of correctness.

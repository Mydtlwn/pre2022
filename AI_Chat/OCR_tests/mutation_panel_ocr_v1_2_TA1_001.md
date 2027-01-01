# OCR test 4: mutation_panel_ocr 1.2.0 layered architecture on TA.1_001

- Test date: 2027-01-01
- Image: `TA.1_001_OZ588762.jpg` (258690 bytes, md5 `fba425035e96`)
- Image source: https://github.com/Mydtlwn/pre2022/blob/main/AI_Chat/Doubao_images/TA.1/2026_12_30/jpg/TA.1_001_OZ588762.jpg
- Panel crop `[300, 470, 1800, 640]`, 5 variants x psm 6 and 4 (10 passes), decoder v2, consensus weight 0.6, analysis weight 1.0, no position prior
- Ground truth for judging: the `S Changes (67)` list visible on the panel; no token list was used as an automatic answer key

## Architecture used in this run

`recognizer/` (observation only) -> `analyzer/` (six layers) -> `voting/` (hard screen, evidence-weighted vote, one alternate per site). Layers: `nucleotide_site, amino_acid_site, residue_transition, glycosylation, charge, other_properties`.

The analyzer reports nucleotide-site validity, amino-acid-site validity, native/altered residue plausibility (BLOSUM62, all minimal codon options, OCR-confusion explainability), N-X-S/T glycosylation and deglycosylation, side-chain charge, and hydropathy/volume/aromatic/special-residue properties. The voter screens impossible candidates, weights the layered evidence on top of the OCR votes, and selects the most probable token set without padding.

## Timing and counts

- Total wall time (whole CLI subprocess): **86.569 s**
- Declared **67**, decoded **67**, missing **0**, `padded = False`
- Candidates 253, hard-rejected 6, same-site variants suppressed 146
- Consensus pool 150, layers 6, analysis weight 1.0
- Version 1.1.0 on the same image: 67/67 decoded, 91.067 s (v1.1 CLI) / 87.373 s (v1.1 test run), no analyzer evidence

## Recognized content

### Decoded spike amino-acid tokens (position sorted)

```
V3M, F4I, L5I, L7F, L8I, R21F, T22N, A27S, S31P, F58S, V127F, G142D, F157S, R158G, S172N, K182R, R190S, D198R, L212I, V213G, H245N, A262D, L276R, V308M, I332V, K356T, S371F, S373P, S375F, T376S, N388Y, R403K, D405N, R408S, K417N, N440K, K444R, V445R, G446N, N450D, L455S, N460K, S477N, N481K, F486P, N487D, Q493E, Q498R, N501Y, V503M, Y505H, Y508H, A520P, K529T, N540K, E554K, D614G, P621S, I670G, N801Y, D808N, Q853R, T881I, A893T, G971N, G1044P, V1104Y
```

### Analyzer facts over the 67 selected tokens

- Glycosylation events: gain_N_linked_sequon = 3, loss_N_linked_sequon = 1, none = 63
- Charge-class changes: acidic->basic = 2, acidic->neutral = 3, basic->basic = 3, basic->neutral = 8, neutral->acidic = 5, neutral->basic = 10, neutral->neutral = 36
- Spike regions: NTD = 18, RBD = 31, RBD_linker = 1, S1_subdomain = 4, S2_core = 6, S2_fusion_peptide = 2, signal_peptide = 5
- Every selected token carries `facts` and `evidence` in `ours_v12.json`; examples: `R21F` (BLOSUM62 -3, 3 minimal nt changes, hydropathy +7.3), `A27S` (BLOSUM62 +1, 1 nt change, charge-neutral), `K417N` (RBD, basic->neutral), `D614G` (acidic->neutral, glycine).

## Comparison and honest limitations

- On the 63 audited SW.2.1 images the layered architecture scores F1 **0.9688** (128 fp / 128 fn) vs **0.9464** for the legacy consensus control in the same evaluation script; see `mutation_panel_ocr/benchmarks/BENCHMARK.md`.
- TA.1-style glued panels remain the hardest case. Biological evidence improves the selected alternates, but low-quality sites and wrong residues remain in the list above; they are reported, not hidden or padded.
- Glycosylation / charge / property scores are plausibility priors, not proof of correctness; `--analysis-weight` controls their influence and `--architecture legacy` disables them.
- Timing includes preprocessing and decoding that the official-tool timing excludes; the 10 OCR passes use the same variant images in both runs.

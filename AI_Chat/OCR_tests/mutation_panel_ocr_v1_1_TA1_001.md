# OCR test 3: mutation_panel_ocr 1.1.0 on TA.1_001 (revision)

- Test date: 2027-01-01
- Image: `TA.1_001_OZ588762.jpg` (258690 bytes, md5 `fba425035e96`)
- Image source: https://github.com/Mydtlwn/pre2022/blob/main/AI_Chat/Doubao_images/TA.1/2026_12_30/jpg/TA.1_001_OZ588762.jpg
- Panel crop: `[300, 470, 1800, 640]`; 5 variants x psm 6 and 4 (10 passes); decoder v2; consensus weight 0.6; no position prior in this run
- Ground truth for judging: the `S Changes (67)` list visible on the panel; no token list was used as an automatic answer key

## What was changed after the first evaluation

Doubao's evaluation of `mutation_panel_ocr_TA1_001.md` reported too many misses and false calls. Four root causes were found and fixed:

1. The tesseract character whitelist suppressed legitimate approximations on dark panels; it is off by default and domain cleanup happens in the grammar instead.
2. tesseract merges tokens on this layout (`F19)R21FT22NA27S`); the word-boundary decoder cannot read them. `core/layout.py` now segments the S block as a character stream with a dynamic program (reference residue, confusion characters, strictly increasing positions, digit-length consistency), activated adaptively only when the conventional decoder finds fewer than half the declared tokens.
3. Several spellings of the same site were emitted at once (`R21F`, `R21E`, `R21P`), displacing real sites. The panel has at most one change per spike position, so competing alternates are collapsed to the best-supported one.
4. Section-boundary detection now only matches line-start headings, so `Reversions` / `Gaps` text is not scanned as S tokens.
An optional unsupervised cross-image position prior (`build_position_prior.py`, `--position-prior`) is also available but was NOT used in this run.

## Timing and counts

- Total wall time (whole CLI subprocess, preprocessing + 10 OCR passes + decoding): **87.373 s**
- Panel declared count: **67**; decoded: **67**; missing: **0**; `padded = False`
- Candidates considered: 253; same-site variants suppressed: 186; recorded conflicts: 0
- Consensus pool size: 150
- Previous version on the same image: 11 tokens / 67 declared, 11 candidates, 91.067 s

## Recognized content

### Decoded spike amino-acid tokens (position sorted)

```
V3M, F4I, L5I, L7N, L8T, R21F, T22N, A27S, S31P, L54G, F58S, V127F, G142Q, Y145R, F157S, R158G, S172M, K182R, R190S, D198R, L212T, V213G, H245N, A262D, A263D, V308H, I332Y, K356T, S371F, S373P, S375F, N388Y, R403K, D405N, R408S, G416M, K417N, N440K, K444R, V445R, G446N, N450D, L455S, N460K, S477N, N481K, F486P, N487D, Q493E, Q498R, N501V, V503M, Y505N, Y508N, A520F, K529T, N540K, E554K, D614G, P621S, I670G, N801V, Q853R, T881I, A893I, G1044F, V1104W
```

### Per-token vote table (top 25)

| Token | Vote |
|---|---:|
| H245N | 11.0 |
| N450D | 6.5 |
| S477N | 6.5 |
| S373P | 6.0 |
| S31P | 6.0 |
| K417N | 5.5 |
| V213G | 5.0 |
| G446N | 5.0 |
| N487D | 5.0 |
| A27S | 5.0 |
| R21F | 4.0 |
| A262D | 4.0 |
| V3M | 3.0 |
| V3N | 3.0 |
| Q853R | 3.0 |
| F157S | 3.0 |
| R158G | 3.0 |
| T881I | 3.0 |
| A893I | 3.0 |
| A893T | 3.0 |
| G1044F | 3.0 |
| G1044P | 3.0 |
| G1044T | 3.0 |
| G1044Y | 3.0 |
| S375F | 3.0 |

## Honest limitations

- TA.1-style glued panels are still the hardest case: some low-quality positions and wrong alternate residues remain in the list above. They are reported, not hidden or padded.
- The declared count is an upper bound only; no token is invented to reach 67.
- Timing includes preprocessing and decoding that the official-tool timing excludes; the 10 OCR passes use the same variant images in both runs.
- On the 63 audited SW.2.1 images the same version scores F1 **0.9608** (up from 0.9126), see `mutation_panel_ocr/benchmarks/BENCHMARK.md`.

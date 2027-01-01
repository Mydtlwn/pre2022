# OCR test 2: mutation_panel_ocr 1.0.0 on TA.1_001

- Test date: 2027-01-01
- Image: `TA.1_001_OZ588762.jpg` (258690 bytes, md5 `fba425035e964dcc8ec01fe68c43aeec`)
- Image source: https://github.com/Mydtlwn/pre2022/blob/main/AI_Chat/Doubao_images/TA.1/2026_12_30/jpg/TA.1_001_OZ588762.jpg
- Panel crop: `[300, 470, 1800, 640]` (x1,y1,x2,y2)
- Shared preprocessing: the same 5 variants ['v1_plain', 'v2_invert', 'v3_inv_big', 'v4_inv_bin', 'v5_gray'], each OCR'd at psm 6 and psm 4 (10 passes)
- Variant sizes: {"v1_plain": [3000, 340], "v2_invert": [3000, 340], "v3_inv_big": [4500, 510], "v4_inv_bin": [4500, 510], "v5_gray": [3900, 442]}
- Tool under test: mutation_panel_ocr 1.0.0, downloaded from pre2022 HEAD into the sandbox and verified byte-identical to the committed tool; domain grammar + reference hard constraint + all-codon-option check + multi-variant voting + batch consensus
- Ground truth for judging: the `S Changes (67)` list visible on the panel in the source image; no token list was used as an automatic answer key.

## Timing

- Total wall time (CLI subprocess, including preprocessing, 10 OCR passes, decoding): **91.067 s**
- Passes: 10 (5 variants x 2 psm), character whitelist applied by the tool
- Consensus pool size (single-image run): 2

## Recognized content

- Panel `S Changes` declared count: **67**
- Decoded tokens: **11**
- Missing against declared: **56** (never padded; `padded = False`)
- Candidates considered: 11; recorded conflicts: 0

### Decoded spike amino-acid tokens (position sorted)

```
R21T, R21I, T22A, T22H, F55A, F55H, V213G, H245N, I332V, I332Y, V445R
```

### Per-token vote table

| Token | Vote |
|---|---:|
| F55A | 0.5 |
| F55H | 0.5 |
| H245N | 4.0 |
| I332V | 0.5 |
| I332Y | 0.5 |
| R21I | 0.5 |
| R21T | 0.5 |
| T22A | 0.5 |
| T22H | 0.5 |
| V213G | 1.0 |
| V445R | 2.0 |

### Conflicts

None recorded.

## Notes

- Hard constraints applied: token must be `[AA20][position][AA20]`; the first letter must equal the MN908947 translated spike residue at that position; positions strictly increasing; every minimal codon option considered; only illegal OCR tokens pass through the confusion corrector.
- The declared count is an upper bound only, never a padding target. Missing tokens are reported in `missing_count` instead of being invented.
- This image is a harder, out-of-distribution case for the tool: TA.1 screenshots use a smaller, thinner font and a different panel layout than the SW.2.1 screenshots the default variant recipe was tuned on. The result is reported as measured, without post-hoc tuning.
- Timing measured with `time.perf_counter()` around the whole CLI subprocess, so it includes preprocessing and decoding that the official-tool timing excludes; the 10 OCR passes themselves are the same set of images in both runs.

# mutation_panel_ocr

Domain-constrained OCR for **SARS-CoV-2 Nextstrain mutation-panel screenshots**.

Version 1.1.0. Pure local pipeline: no network calls, no hosted OCR service,
no model download. Input = screenshot images + the MN908947 reference genome.

## What this is, and what it is not

A general-purpose OCR product is trained to read *anything*. These screenshots
are the opposite case: a dark panel with small light text, containing only
mutation tokens in a rigid grammar, whose every leading letter is determined
by the reference genome. A generic engine reads the characters but has no way
to know that `A23277T` is impossible (position 23277 is `C` in MN908947), or
that `S375F` must be preceded by `T19I` in a strictly increasing list.

This tool is **narrower and, inside that narrow domain, more accurate**. On the
63 audited SW.2.1 screenshots it reaches F1 0.9608 against 0.7610 for a
single generic OCR pass and 0.6897 for a naive multi-variant generic pool
(see `benchmarks/BENCHMARK.md`).

**Honest scope of "better"**: the comparison baseline in this repository is
`tesseract 4.1.1` with `eng` data, used as a stand-in for a general OCR engine.
No hosted Tencent OCR endpoint was called, benchmarked or reverse-engineered,
and no claim is made about general document OCR, handwriting, scene text,
multi-language coverage, or throughput. This is a specialised instrument for
one recurring data-entry task, not a replacement for a general OCR service.

## Method

1. **Variant generation** (`core/preprocess.py`) — inversion for dark panels,
   contrast enhancement, upscaling, unsharp mask, binarisation. Five
   deterministic variants, each OCR'd at two page-segmentation modes.
2. **Pluggable backend** (`core/engines.py`) — `tesseract` by default; other
   engines can be registered without touching the pipeline.
3. **Domain grammar** (`core/grammar.py`) — token shapes
   `[ACGT]<pos>[ACGT]` and `[AA20]<pos>[AA20]`; a confusion table for the
   character errors this font produces; neighbourhood-consistent digit counts;
   strictly increasing positions.
4. **Reference hard constraint** — the leading letter of every nucleotide
   token must equal the MN908947 base at that position; the leading letter of
   every amino-acid token must equal the translated spike residue. Tokens that
   already satisfy the grammar are accepted directly; **only illegal OCR
   tokens** are passed through the fuzzy corrector, which keeps noise bounded.
5. **All-codon-option check** (`core/codons.py`) — for an amino-acid change,
   derive *every* minimal nucleotide-change set, never an arbitrary single
   option. Picking one option was the root cause of the false conflicts found
   in earlier audits.
6. **Voting + batch consensus** (`core/consensus.py`) — one vote per variant,
   then a cross-image consensus pool re-ranks each image's own candidates.
   **At most one alternate amino acid per spike position**: the panel never
   lists two changes at the same residue, so competing spellings are collapsed
   to the best-supported one instead of displacing real sites.
7. **Glued-token flow scan** (`core/layout.py`, v1.1) — on dark TA.1 panels
   tesseract merges tokens (`F19)R21FT22NA27S`). A dynamic program segments
   the S block as a character stream, enforcing the reference residue, OCR
   confusion characters, strictly increasing positions and digit-length
   consistency, while keeping the full alternate-residue distribution. It is
   activated **adaptively**, only when the conventional decoder finds fewer
   than half the declared tokens, so well-separated panels do not get the
   extra noise. An optional unsupervised cross-image position prior
   (`build_position_prior.py`, `--position-prior`) can be learned from other
   screenshots of the same layout.
8. **No padding discipline** — the panel's declared count is an **upper
   bound**, never a target. Only tokens with local OCR evidence can be
   emitted; missing tokens stay missing and are reported in `missing_count`.
   Contradictions are recorded in `conflicts`, never silently resolved.

## Quick start

```bash
pip install -r mutation_panel_ocr/requirements.txt
# system: tesseract-ocr >= 4.1 with eng data

python3 mutation_panel_ocr/panel_ocr.py \
    --images AI_Chat/Doubao_images/SW.2.1/2026_12_29 \
    --reference ref.fasta --family aa --out decoded.json
```

Useful flags: `--family nt` for the `Nt Changes` block, `--box` to override
the default panel crop, `--use-nt-segment` to add nucleotide support for
amino-acid candidates, `--workers`, `--limit`, `--consensus-weight`,
`--decoder v1` to disable the flow scan, `--whitelist` to restore the old
character whitelist, and `--position-prior` plus `--prior-min-count` for a
learned layout prior.

Learn a prior (exclude the image you intend to evaluate for an honest test):

```bash
python3 mutation_panel_ocr/build_position_prior.py \
    --images ./other_shots --reference ref.fasta --out position_prior.json
python3 mutation_panel_ocr/panel_ocr.py --images ./shots \
    --reference ref.fasta --position-prior position_prior.json --out decoded.json
```

Run the tests and reproduce the benchmark from the repository root:

```bash
python3 -m unittest discover -s mutation_panel_ocr/tests -v
python3 mutation_panel_ocr/benchmarks/evaluate.py
```

## Output

One JSON document with `image_count`, `total_tokens`, `total_declared`,
`total_conflicts`, and a record per image: `tokens` (position-sorted),
`decoded_count`, `declared_count`, `padded` (always `false`),
`missing_count`, `conflicts`, `candidate_count`,
`suppressed_same_site_variants`, `vote_table`, `decoder`.

## Layout

| Path | Purpose |
|---|---|
| `panel_ocr.py` | CLI |
| `core/preprocess.py` | image variants |
| `core/engines.py` | OCR backend registry |
| `core/grammar.py` | token grammar and confusion correction |
| `core/codons.py` | codon table and all-minimal-option derivation |
| `core/consensus.py` | voting, batch pool, unique-site, conflict records |
| `core/layout.py` | glued-token flow-scan decoder |
| `build_position_prior.py` | unsupervised cross-image position prior |
| `core/io_utils.py` | reference loading, panel segmentation |
| `tests/test_grammar.py` | unit tests |
| `benchmarks/evaluate.py` | reproducible evaluation |
| `benchmarks/ocr_text_cache.json` | cached raw OCR texts used by the benchmark |

## Limitations

- The default crop fits the 1920x993 panel layout used by this project; other
  layouts need `--box`.
- English-only OCR data is required, which is sufficient because the panel
  contains only Latin letters and digits.
- Recall below 1.0 is intentional: inventing the missing tokens to match the
  declared count would violate the no-padding rule. The remaining errors are
  reported rather than hidden.
- The consensus pool needs a batch; a single-image run is less accurate.
- On severely glued panels the flow scan recovers most positions but some
  false sites and wrong alternate residues remain; they are reported rather
  than hidden. Version 1.1 improved the audited SW.2.1 F1 from 0.9126 to
  0.9608 and raised the TA.1_001 decoded count from 11 to 67 (declared 67),
  but TA.1-style layouts are still the hardest case.

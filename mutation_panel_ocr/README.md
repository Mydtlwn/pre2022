# mutation_panel_ocr

Domain-constrained OCR for **SARS-CoV-2 Nextstrain mutation-panel screenshots**,
with a general pathogen-config interface for other viruses.

Version 1.7.0 (versioned user OCR identification notes; v1 is the first set). The OCR pipeline is local;
network access happens only when a config or reference is explicitly given as
a URL. Input = screenshot images + a reference genome FASTA.

## 1.7.0 changes: versioned identification notes (v1)

The first user note set (`OCR识别说明.txt`) is implemented as **data**, not
hardcoded rules: `recognizer/knowledge/ocr_notes_v1.json`, loaded by
`recognizer/notes.py`. Later versions can be added as
`ocr_notes_v2.json` and selected with `--notes-version v2` (or
`--notes-dir`) without editing code. `available_versions()` lists the
installed sets; `--no-notes` / `--notes-weight 0` turn the channel off.

Three v1 rules, all applied at the END of stage 1 and reported in
`notes_info`, `format_info.notes_v1` and the CLI `notes` block:

1. **Sparse region 19000-19999.** Mutations there are extremely rare. If a
   reading in that interval cannot be identified precisely, the recognizer's
   own string is recorded as a labelled `notes_v1_passthrough` sighting,
   `correctness_checked: false` (no reference-base enforcement). The layered
   voter lets only those labelled tokens past a site hard rejection. Resolved
   readings in the same interval are not passed through, and nothing outside
   the interval is affected.
2. **C->T is dominant.** When the panel contains one confirmed direct `C..T`
   reading (the anchor condition for "其中有一个识别无误时"), an
   unidentifiable substitution at a reference-C position is preferably
   treated as `C->T`, as a `notes_v1_ct_fallback` sighting. Weight is below
   the consensus-pool threshold, so pool membership and declared counts are
   untouched.
3. **Reversions.** In the `Reversions to root` footer, reverting to T is
   about **4/7**; the remaining 3/7 is shared evenly by the other three
   bases. Footer token-shaped readings become labelled
   `notes_v1_reversion` sightings (they were outside the Nt Changes segment),
   and the optional `NotesV1Analyzer` layer gives the 4/7 / 3/7 evidence.

Only the **nt** family can create sightings here; the aa benchmark path is
unchanged (SW.2.1 63-image F1 **0.9749**, exactly as 1.6.1). Every added
sighting carries provenance and is listed in the report; the declared count
is never a padding target. `default_analyzers()` without notes is unchanged,
so the benchmark, legacy comparison and all earlier tests keep their layer
set. Test suite: **90 tests pass** (71 from 1.6.1 plus 19 note-rule tests).

New CLI flags: `--notes-version`, `--notes-weight`, `--no-notes`,
`--notes-dir`. New output keys: `notes` (rule summary), `notes_applied`,
`notes_passthrough`, `notes_ct_fallback`, `notes_reversion_tokens`, plus
per-image `passthrough_tokens` and `notes_v1`.

## 1.6.1 bugfixes

- `NucleotideFormatRecognizer.from_pathogen()` now calls
  `profile.ensure_usable()` too, so a reserved/empty profile is rejected even
  when the observer is constructed directly instead of through the pipeline.
- `PathogenFormatAnalyzer` reads its alphabet and `max_position` strictly from
  the validated profile rather than falling back to hardcoded SARS-CoV-2
  values; custom alphabet/confusion/leading rules are exercised by tests.
- `MutationPriors.apply()` now synchronizes every observation for a boosted
  token (`vote_table()` equals `votes`, including multi-observation and
  flow-rescue inputs). `RecognizerPipeline` attaches `rec.observations`
  before priors and format observation run, and rebuilds observations from
  the rescan vote table after flow rescue, so prior boosts and format meta
  are no longer overwritten when `_candidates()` returns.
- Test suite: 71 tests pass (69 from 1.6.0 plus the new guard/analyzer/sync
  regressions).

## 1.6.0 changes

### Default pathogen, validation and actionable errors

- Default remains `--pathogen sars_cov_2`; the default config is complete and
  active.
- `load_pathogen()` now validates the selected config before it can be used.
  Selecting a reserved/empty config such as `--pathogen sars` or
  `--pathogen mers` fails with an explicit message (`病原体 "<name>" 没有配置数据...`),
  telling the user to create/edit the file or submit it via
  `--create-pathogen` / `--pathogen-config`. A filled config with any
  empty/missing analytic attribute fails with the list of offending fields.
- `PathogenFormatAnalyzer` also refuses reserved profiles, so an empty config
  cannot silently run a partial analyzer layer.
- `--check-pathogen` validates the selected config, prints JSON status/issues,
  and exits 0 (usable) or 2 (unusable).

### Custom pathogens (any name, not limited to three)

- `--pathogen <name>` accepts any safe name resolved in `--pathogen-dir` or the
  built-in `analyzer/pathogens/` directory (`.yaml`, `.yml`, `.json`).
- `--create-pathogen <NAME>` writes an English YAML template (use
  `--pathogen-dir <dir>` or `--pathogen-config <local-target>` to choose its
  location; `--force` overwrites). The template starts `filled: false`; fill
  the fields and set `filled: true` / `status: active`.
- Passing `--reference <fasta-or-url>` together with `--create-pathogen`
  records the reference and, when readable, pre-fills `genome_length` and
  `max_position` from the FASTA length.
- The nt-format observer (`NucleotideFormatRecognizer`) now reads alphabet,
  confusion rules/similarities, leading-digit rule, length ranges/priors,
  genome length and max position from the active pathogen config instead of
  hardcoding SARS-CoV-2 values.

### FASTA and CDN/HTTP(S) paths

- `--reference` (alias `--reference-fasta`) accepts a local FASTA path,
  `file://` URI, or `http(s)://` / CDN URL. If omitted, the active pathogen
  config may supply `reference_fasta`, `reference_path`, `reference_url`, or
  a `reference` value that is itself a path/URL.
- `--pathogen-config <path-or-url>` loads an explicit local or CDN YAML/JSON
  config; `--pathogen` may also be given a config URL/path directly.
- Reference loading checks that the sequence is non-empty and FASTA-shaped and
  checks its length against the config `genome_length` when both are known.

Example: create and check a custom virus config, then run it:

```bash
python3 mutation_panel_ocr/panel_ocr.py --create-pathogen my_virus \
    --pathogen-dir ./pathogens --reference https://cdn.example/my_virus.fasta
# edit ./pathogens/my_virus.yaml, set filled: true / status: active
python3 mutation_panel_ocr/panel_ocr.py --check-pathogen \
    --pathogen my_virus --pathogen-dir ./pathogens
python3 mutation_panel_ocr/panel_ocr.py --images ./shots \
    --pathogen my_virus --pathogen-dir ./pathogens --family nt --out decoded.json
# or load config + reference directly from a CDN URL
python3 mutation_panel_ocr/panel_ocr.py --images ./shots \
    --pathogen-config https://cdn.example/my_virus.yaml \
    --reference https://cdn.example/my_virus.fasta --family nt --out decoded.json
```

## 1.5.0 changes

### Stage 1: nucleotide format observation, then hand-off to the analyzer

`recognizer/nt_format.py` encodes the user's format rules as explicit,
reportable knowledge (no biological judgement):

| Rule | Implementation |
|---|---|
| Alphabet only T, C, A, G | `BASES` and `letter_scores` |
| T/A not easily confused, G/C easily confused | `letter_similarity`: G<->C 0.85, T/A 0.12, identical 1.0 |
| Letter + digits + letter | `split_raw`, `TOKEN_SHAPE` |
| Positions 1..~29000+, some up to 30000 | `genome_length` 29903, `max_position` 30000 |
| Five digits only lead with 1 or 2; otherwise 2-4 digits | `FIVE_DIGIT_LEADING`, down-weighted five-digit candidate |
| One digit rare | lowest `length_prior` |
| 4 digits = 1000-9999; fewer than 5-digit, more than 2/3-digit | `LENGTH_RANGES`, `THEORY_FREQUENCY_ORDER` |
| 10-99 may hold more mutations than 100-999 | `length_priors[2] >= length_priors[3]` |
| High-density length block is likely five-digit | `dominant_length`, `high_density_implies_five` |
| Longest nearby block likely nucleotide, may also be highest-length | `longest_block`, `highest_length_block`, `longest_is_highest`; prose-only blocks excluded |
| Four-digit block expected left of a five-digit block | `left_of_five_digit_blocks[].expect_four` |
| Walk lengths on both sides; obvious difference marks the 2/3-digit boundary | `token_hints[].left_lengths/right_lengths`, `boundary_points`, `two_three_boundaries` |

`apply()` writes `Recognition.format_info` and per-observation format hints;
the layered voter passes it into `AnalysisContext.format_info`, so the
recognizer's observations are handed to the analyzer instead of being lost.

Also fixed a latent 1.4.0 bug: an inline conditional inside the candidate
lambda made the `nt` family bind a function rather than candidates. Explicit
`functools.partial` now binds both families identically.

### Stage 2: reserved three-pathogen interface

`analyzer/pathogens.py` plus three files under `analyzer/pathogens/`:

| Config | State | Content |
|---|---|---|
| `sars_cov_2.yaml` | active | 1.4.0-compiled regularities: 12 substitution rates, 15 recurrent spike tokens, FLiRT/FLuQE, confusion rules, length ranges/priors, neighbour rules. `pending_user_content: true`, `user_notes: ""` |
| `sars.yaml` | reserved | exactly two objects, every attribute value `""` |
| `mers.yaml` | reserved | exactly two objects, every attribute value `""` |

`load_pathogen(name)` activates exactly one config; `describe_all()` is for
reporting only. `default_analyzers(pathogen=None)` keeps the eight 1.4.0
layers bit-for-bit unchanged; passing a profile appends the optional
`PathogenFormatAnalyzer` layer, which is inert for the `aa` family and uses
both the config and `format_info` for `nt`.

New CLI: `--pathogen` (default `sars_cov_2`), `--pathogen-dir`,
`--no-pathogen`; output records the active profile, all three config states
and a `format_info_digest` per image. 61 unit tests; all three 1.4.0 datasets
unchanged (SW.2.1 0.9749, TA.1_429 0.9104, TA.1_001 0.6094).

## 1.4.0 changes

Two knowledge files under `recognizer/knowledge/` were compiled from open,
citable sources by a read-only collection run (see `SOURCES.json` there for
URLs, blob SHAs, request log and extraction method):

| File | Content |
|---|---|
| `nt_mutation_spectrum.json` | Relative rates of the 12 nucleotide substitutions; medians across 24 Nextstrain clades from `jbloomlab/SARS2-mut-fitness` (`results/synonymous_mut_rates/rates_by_clade.csv`, 4-fold degenerate synonymous sites). C->T dominates, then G->T, G->A, A->G, T->C; C->G is rarest. |
| `convergent_aa_mutations.json` | 40 recurrent spike changes and 40 hotspot sites from `cov-lineages/pango-designation` `lineage_notes.txt` (distinct lineage-note lines), lineage-proposals `S:<site>` labels, covSPECTRUM collection 42 (FLiRT `F456L+R346T`, FLuQE `F456L+Q493E`), MurrellGroup convergent-mutation modelling, neherlab variant reports, and public variant-tracker / wastewater notes. |

`recognizer/priors.py` turns them into small, explainable vote bonuses:

- `nt` family: the ref->alt substitution rate of the token.
- `aa` family: the rate of the nucleotide changes required to reach the
  candidate residue, evaluated over **all** minimal codon options; plus the
  recurrent-token and recurrent-site strengths of that exact spike change.
- Only **existing** candidate sightings are re-weighted. No token is created
  or removed, provenance (literal OCR string and evidence kind) is untouched,
  the declared count is never a padding target, and a candidate below the
  consensus threshold cannot be boosted into the pool.
- The recurrent-token prior is the strongest because a recurrent change is
  specific evidence that a same-site wrong residue is wrong. On TA.1_429 the
  `F456I` false positive (expected `F456L`) is removed and `F456L` recovered.

Measured with the same 10 OCR variants and the same gold/evaluation scripts
(`--no-priors` restores 1.3.0 exactly):

| Dataset | 1.3.0 | 1.4.0 |
|---|---:|---:|
| SW.2.1 (63 images, 4107 tokens) F1 | 0.9749 | 0.9749 |
| TA.1_429 F1 | 0.8955 | **0.9104** |
| TA.1_001 F1 | 0.6094 | 0.6094 |

New CLI switches: `--spectrum-weight`, `--convergent-weight` (both default
1.0, 0 disables), `--no-priors`, `--priors-dir`. The output records the
prior settings, source list and number of boosted sightings. 47 unit tests.

## 1.3.0 changes

- New eighth analyzer layer `site_literal_competition`: the recognizer's
  literal OCR string is aligned against each reconstruction, and candidates
  at the SAME site are compared by literal-character support rather than by
  confusion-table expansion. `--literal-weight` (default 1.5, 0 restores the
  1.2.3 ranking) controls it; `direct` readings are untouched.
- `--watch`-style error separation: benchmarks now report `site_hit_rate` and
  `residue_accuracy` beside token F1, so same-site wrong-residue errors no
  longer hide inside a full token count.
- Three-dataset regression (same 10 OCR variants per screenshot): SW.2.1
  0.9747 -> 0.9749, TA.1_429 0.8806 -> 0.8955 (8 -> 7 FP / FN),
  TA.1_001 0.5937 -> 0.6094. 36 unit tests pass. See
  `AI_Chat/OCR_tests/mutation_panel_ocr_v1_3_regression.md`.
- New companion tool `auto_web_visit/` automates read-only web access and can
  fill the `--images` directory; the OCR pipeline itself stays offline.

## 1.2.3 joint release

This version merges two independent 1.2.2 lines of work. Doubao's line (commit `dabbf409d1`) fixed S-block segmentation for corrupted headings and gated garbled OCR variants; Hunyuan's line filled the recognizer-to-analyzer provenance channel and added the literal-evidence layer. Both are kept, with four new segmentation regression tests from Doubao plus the new provenance tests. Her evaluation file is `AI_Chat/OCR_tests/Doubao_evaluation_TA1_429.md`; the evaluation using her capture panel text is `AI_Chat/OCR_tests/ocr_eval_TA1_429.md`.

## 1.2.2 changes (after evaluation on TA.1_429)

- The recognizer-to-analyzer provenance channel is now filled: `Observation.raw` / `kind`, `AnalysisContext.raw` / `evidence_kind`. The OCR-confusion check in `ResidueTransitionAnalyzer` was dead code in 1.2.1 (0/67 tokens); it now fires on every candidate with literal OCR evidence.
- New seventh analyzer layer `LiteralEvidenceAnalyzer`: makes the evidence origin (`direct`, `fuzzy`, `reconstruction`, `flow`) explicit and applies a small reportable score.
- Own-nucleotide codon support moved out of a hidden `+100` voter bonus into explicit `ResidueTransitionAnalyzer` evidence.
- `Nt Changes` segment is read by default for amino-acid runs (`--no-nt-segment` disables it), giving the codon evidence without a manual flag.
- Evaluated against Doubao's verified capture panel text for TA.1_429: F1 0.8358 -> 0.8507 (Hunyuan line), 0.8657 (Doubao line), 0.8806 (joint 1.2.3) (11 -> 10 false positives, 11 -> 10 misses). The 63-image SW.2.1 benchmark is unchanged at 0.9747; TA.1_001 is unchanged at 0.5714. See `AI_Chat/OCR_tests/ocr_eval_TA1_429.md`.
- Doubao's segmentation fix: line-based heading scan accepts corrupted multi-char prefixes, missing closing parentheses and `%` / `;` suffixes, takes the last valid mutation heading, rejects a bare `Changes (162)` Nt block, and recovers a token-dense tail after the final ORF block. Her garbled-variant gate drops long OCR variants with fewer than two direct reference-valid tokens. These are included in 1.2.3.
- A cross-image layout consensus layer was prototyped and rejected: on TA.1_429 it lowered the score (OCR noise from other screenshots), so it was not enabled.

## 1.2.1 hardening

- Glued-token flow scoring now rewards literal characters much more than
  confusion-table expansions and charges for skipped characters; low-coverage
  or weak-evidence chunks are rejected instead of being split into pseudo-tokens.
- S-block segmentation recovers OCR-corrupted headings (`= Changes (66)`,
  `> Changes (66)`, `s ee (65)`) and trims trailing Nt/ORF/Reversions/Gaps text;
  it no longer feeds unrelated panel sections into the S decoder.
- Candidate ordering is deterministic (set iteration was hash-seed dependent).
- Flow reconstructions receive a lower vote weight (`--flow-weight`, default
  0.5) and weak candidates below `--min-support` (default 0.5) are dropped
  instead of padding the declared count.
- Declared count is taken as the majority across OCR variants, not the first
  variant that happened to emit a number.

## Architecture: recognizer / analyzer / voting

Version 1.2 splits the tool into three explicit stages. Each stage has one job,
and the output of every stage is inspectable.

```
image
  -> [1 recognizer/]  variants, OCR engine, glued-token flow; OBSERVES only
       Recognition {texts, observations, votes, declared}
  -> [2 analyzer/]    eight ordered layers; ANSWERS QUESTIONS, never pads
       nucleotide site | amino-acid site | residue transition |
       glycosylation | charge | other properties | literal evidence |
       site-internal literal competition
  -> [3 voting/]      hard screen -> evidence-weighted vote ->
                       one alternate per site -> at most declared count
       chosen tokens + full layered evidence per token
```

### Stage 1: recognizer (`recognizer/`)

* `variants.py` — deterministic image variants (inversion for dark panels,
  contrast, upscaling, unsharp, binarisation) x two page-segmentation modes.
* `flow.py` — sightings from the glued-token character-stream decoder
  (`core/layout.py`), used when the OCR engine merges tokens such as
  `F19)R21FT22NA27S`.
* `pipeline.py` — orchestration and candidate generation via `core.grammar`;
  the glued-token rescue is adaptive (only when the conventional reader finds
  fewer than half the declared tokens).
* `base.py` — `Observation` / `Recognition` data contracts.

The recognizer **never judges biology**. The character whitelist is off by
default because it suppresses legitimate approximations on dark panels.

### Stage 2: analyzer (`analyzer/`)

Eight ordered layers. Each returns named `Evidence` items plus `facts`;
`hard_reject` is explicit and its reason is kept in the report.

| Layer | Question it answers |
|---|---|
| `nucleotide_site` | Is this a real genomic position, is the leading base the MN908947 reference base, transition or transversion, codon offset in S? |
| `amino_acid_site` | Is this a real spike position, is the native residue the translated MN908947 residue, which spike region, layout prior? |
| `residue_transition` | Is native -> altered residue plausible? BLOSUM62, ALL minimal codon options, own-nt support, OCR-confusion explainability |
| `glycosylation` | Does it create or remove an `N-X-[S/T]` (X != P) sequon? Reports glycosylation **and deglycosylation** |
| `charge` | Side-chain charge at pH 7 (K/R +1, D/E -1, H +0.1), charge-class change, unusually large jumps |
| `other_properties` | Kyte-Doolittle hydropathy, side-chain volume, aromatic/polar/special (Cys, Gly, Pro) changes, spike region |
| `literal_evidence` | Did this candidate come from a literal reference-valid reading, a fuzzy confusion correction, a string rescue or a glued-token flow reconstruction? Makes the recognizer-to-analyzer provenance explicit |
| `site_literal_competition` | Compared with other candidates at this site, is this token supported by literal OCR characters instead of confusion-table expansion? (1.3.0) |

`default_analyzers()` assembles them in that order: hard site checks first,
soft physicochemical and literal evidence last. Adding a layer needs no change
to the recognizer or the voter.

### Stage 3: voting (`voting/`)

`LayeredVoter` performs the "filter out the most probable" step:

1. **Hard screen** — drop candidates rejected by site layers.
2. **Evidence score** — sum scored evidence from all eight layers.
3. **Vote** — `vote_weight*10 + consensus_weight*batch_pool + layout_prior
   + own_nt_codon_support + analysis_weight*evidence_score`.
4. **Screen again** — at most ONE alternate residue per site (the panel lists
   one change per residue), then at most the declared count.
5. **Report** — every chosen token carries its `facts` and `evidence`.

`--analysis-weight` tunes how strongly the biological evidence can break
OCR-vote ties (default 1.0); `--architecture legacy` restores the pre-1.2
monolithic consensus for comparison. **No padding**: declared count is an
upper bound; missing tokens stay in `missing_count`, disagreements are
recorded, never silently resolved.

## What this is, and what it is not

A general-purpose OCR product is trained to read *anything*. These screenshots
are the opposite case: a dark panel with small light text, containing only
mutation tokens in a rigid grammar, whose every leading letter is determined
by the reference genome. A generic engine reads the characters but has no way
to know that `A23277T` is impossible (position 23277 is `C` in MN908947), or
that `S375F` must be preceded by `T19I` in a strictly increasing list.

This tool is **narrower and, inside that narrow domain, more accurate**. On the
63 audited SW.2.1 screenshots version 1.2 reaches F1 **0.9688** against
**0.7610** for a single generic OCR pass and **0.6897** for a naive
multi-variant generic pool (see `benchmarks/BENCHMARK.md`).

**Honest scope of "better"**: the comparison baseline in this repository is
`tesseract 4.1.1` with `eng` data, used as a stand-in for a general OCR engine.
No hosted Tencent OCR endpoint was called, benchmarked or reverse-engineered,
and no claim is made about general document OCR, handwriting, scene text,
multi-language coverage, or throughput. This is a specialised instrument for
one recurring data-entry task, not a replacement for a general OCR service.

## Quick start

```bash
pip install -r mutation_panel_ocr/requirements.txt
# system: tesseract-ocr >= 4.1 with eng data

python3 mutation_panel_ocr/panel_ocr.py \
    --images AI_Chat/Doubao_images/SW.2.1/2026_12_29 \
    --reference ref.fasta --family aa --out decoded.json
```

Useful flags: `--family nt`, `--box`, `--no-nt-segment`, `--workers`,
`--limit`, `--consensus-weight`, `--analysis-weight`,
`--literal-weight` (1.3.0, default 1.5), `--spectrum-weight` /
`--convergent-weight` (1.4.0, default 1.0), `--no-priors`, `--priors-dir`,
`--pathogen` / `--pathogen-dir` / `--pathogen-config` / `--no-pathogen`
(1.5.0-1.6.0), `--create-pathogen`, `--check-pathogen`, `--force` (1.6.0),
`--reference` / `--reference-fasta` (local FASTA or CDN/HTTP(S) URL),
`--decoder v1`, `--architecture legacy`, `--whitelist`, `--position-prior`
with `--prior-min-count`.

Learn an unsupervised layout prior (exclude the image you intend to evaluate
for an honest test):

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

One JSON document with `architecture`, `layers`, `image_count`,
`total_tokens`, `total_declared`, `total_conflicts`, and a record per image:
`tokens`, `decoded_count`, `declared_count`, `padded` (always `false`),
`missing_count`, `candidate_count`, `hard_rejected`,
`suppressed_same_site_variants`, `vote_table`, `conflicts`, and `analysis`
(the full layered evidence and facts for each chosen token).

## Layout

| Path | Purpose |
|---|---|
| `panel_ocr.py` | CLI, wires the three stages |
| `recognizer/` | stage 1: observation + nucleotide format (`nt_format.py`) + crawled regularity priors (`priors.py`, `knowledge/`) |
| `analyzer/` | stage 2: eight analysis layers + optional pathogen format layer (`pathogens/`) |
| `voting/` | stage 3: layered screen and vote |
| `core/preprocess.py` | image variants |
| `core/engines.py` | OCR backend registry |
| `core/grammar.py` | token grammar and confusion correction |
| `core/codons.py` | codon table and all-minimal-option derivation |
| `core/layout.py` | glued-token flow-scan decoder |
| `core/consensus.py` | legacy consensus (comparison path) |
| `core/io_utils.py` | reference loading, panel segmentation |
| `tests/` | 61 unit tests |
| `benchmarks/evaluate.py` | reproducible evaluation |
| `benchmarks/ocr_text_cache.json` | cached raw OCR texts used by the benchmark |

## Nested agent chat tool

`agent_chat/` is an independent, configuration-driven multi-agent room nested
inside this package: identity plates for multiple models and users, non-self
model judgement, one common box plus per-participant private boxes with their
own config files, configurable roles/domains/triggers with silence by default,
and pluggable scenarios. It contacts no model: it only prepares
`pending_request.json` in a private box for a future external dispatcher.
See `agent_chat/README.md`.

## Automated web access (companion tool)

`auto_web_visit/visit.py` is one automated, read-only web tool (standard
library only): it fetches any http/https URL, can crawl links, poll on a timer,
extract text/links/images and download images into a directory that is passed
straight to `--images`. It never executes downloaded content. See
`auto_web_visit/README.md`.

## Limitations

- The default crop fits the 1920x993 panel layout used by this project; other
  layouts need `--box`.
- English-only OCR data is required, sufficient because the panel contains
  only Latin letters and digits.
- Recall below 1.0 is intentional: inventing missing tokens to match the
  declared count would violate the no-padding rule. Errors are reported.
- The consensus pool needs a batch; a single-image run is less accurate.
- TA.1-style glued panels are still the hardest case; biological evidence
  improves them but wrong alternate residues remain and are reported, not
  hidden. Glycosylation/charge/property scores are priors on plausibility,
  not proof of correctness.

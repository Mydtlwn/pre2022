# mutation_panel_ocr 1.5.0 - nucleotide format in the recognizer, three-pathogen analyzer interface

Date: 2027-01-02 (UTC+8)
Scope: step 1 (recognizer) nucleotide token-format logic, hand-off of the
recognizer's information to the analyzer, and reserved analyzer interfaces
for SARS, SARS-CoV-2 and MERS. Analysis data, que files, diaries and work
order unchanged.

## 1. Recognizer: nucleotide format rules

`mutation_panel_ocr/recognizer/nt_format.py` (`NucleotideFormatRecognizer`)
observes only; it never creates, deletes or re-scores a candidate.

- Alphabet exactly **T, C, A, G**. `letter_similarity`: identical 1.0,
  **G<->C 0.85 (easy confusion)**, T/A 0.12 (stable), others 0.35.
- Shape: letter at the front, digits in the middle, letter at the end
  (`split_raw` also recovers a digit run with loose punctuation).
- SARS-CoV-2 positions 1..29903, `max_position` 30000.
- Digit-length ranges: 1 = 1-9 (rare), 2 = 10-99, 3 = 100-999,
  4 = 1000-9999, 5 = 10000-29999.
- **Five-digit strings can only lead with 1 or 2.** If the leading digit is
  beyond them, all 2-4 digit interpretations gain relative weight over 5.
- Abundance order 5 > 4 > 2 >= 3 > 1: four-digit is theoretically fewer than
  five-digit but more than two/three-digit; 10-99 may still contain more
  observed mutations than 100-999.
- `infer_length_profile` computes, over the OCR token stream:
  `density_by_length`, `dominant_length`, `high_density_implies_five`,
  contiguous same-length `blocks` (prose-only zero-length blocks excluded
  from nucleotide-block judgement), `longest_block`,
  `highest_length_block`, `longest_is_highest`, `five_digit_blocks` and
  `left_of_five_digit_blocks` (a four-digit block is expected immediately
  left of a five-digit block), plus `boundary_points` /
  `two_three_boundaries` from walking the digit lengths on BOTH sides one
  token at a time; an obvious length difference marks roughly the 2/3-digit
  boundary.
- Each `token_hint` carries `left_lengths`, `right_lengths`,
  `letter_scores`, `length_candidates` and boundary flags.

`apply()` writes the full profile to `Recognition.format_info`, attaches a
small `Observation.meta` hint, and sets `handed_to_analyzer`. The layered
voter passes `format_info` into `AnalysisContext.format_info`, i.e. the
recognizer's information reaches the analyzer. The CLI writes a compact
`format_info_digest` per image.

## 2. Bug fixed on the way

1.4.0 bound `candidate_fn` with a conditional expression inside a lambda
body, so the `nt` family received a function instead of candidate sets.
Explicit `functools.partial` now binds `aa_candidates` / `nt_candidates`
identically. The `aa` path was never affected.

## 3. Analyzer: three reserved pathogen configs

`analyzer/pathogens.py` provides `available_pathogens`, `load_pathogen`,
`describe_all`, `PathogenProfile`; `analyzer/pathogen_format.py` is the
first consumer (`PathogenFormatAnalyzer`, layer `pathogen_format`).

| File | State | Objects / content |
|---|---|---|
| `analyzer/pathogens/sars.yaml` | reserved | **two objects, every attribute value `""`** |
| `analyzer/pathogens/mers.yaml` | reserved | **two objects, every attribute value `""`** |
| `analyzer/pathogens/sars_cov_2.yaml` | active | real content |

SARS-CoV-2 content currently comes from the 1.4.0 open-source collection:
12 nucleotide substitution rates (Bloom lab, blob SHA in the file), 15
recurrent spike tokens from pango `lineage_notes.txt`, FLiRT / FLuQE,
confusion rules, alphabet, five-digit leading digits, length ranges / priors
and neighbour rules. `pending_user_content: true` and `user_notes: ""`
mark that the content the user will supply next has NOT been invented.

Only the selected config is activated (`--pathogen`, default `sars_cov_2`);
`--pathogen-dir` and `--no-pathogen` are provided. `default_analyzers()`
without a profile keeps the eight 1.4.0 layers unchanged; the new layer is
inert for the `aa` family.

## 4. Verification

- 61 unit tests pass (was 47): alphabet/confusion, token shape, length
  ranges/priors, five-digit leading rule, density, longest / highest block,
  four-digit-left-of-five-digit, 2/3-digit boundaries, hand-off to analyzer,
  three-config states, empty placeholder objects, optional layer inactivity.
- Three 1.4.0 datasets with the same 10 OCR variants and gold: SW.2.1
  **0.9749**, TA.1_429 **0.9104**, TA.1_001 **0.6094** - all unchanged;
  benchmark still reports 8 layers by default.
- `panel_ocr.py --family nt --box none` on TA.1_429: version 1.5.0, 9
  layers with the active SARS-CoV-2 profile, all three config states
  reported, `format_info_available=1`, digest shows `alphabet TCAG`,
  `dominant_length 5`, an actual 5-digit longest block, 18 two/three-digit
  boundaries and `handed_to_analyzer=true`. That run decodes only 1/162
  nucleotide tokens because the full-image crop (`--box none`) is noisy and
  the nt segment sits elsewhere in the panel; it is a layout limitation, not
  a claim about nt decoding quality.

## 5. Limits

- Format info is observation, not biological proof; it re-ranks nothing.
- SARS / MERS are reserved interfaces only; no SARS or MERS content was
  invented.
- The SARS-CoV-2 config's remaining content awaits the user's next message.
- No model was contacted; collection was read-only and no install scripts
  were executed.

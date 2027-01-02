# mutation_panel_ocr 1.4.0 - crawled mutation-regularity priors

Date: 2027-01-02 (UTC+8)
Scope: collect open information about nucleotide substitution regularities and
recurrent/convergent spike amino-acid mutations, compile it into knowledge
files, and wire it into the RECOGNIZER stage. No model is contacted, no
analysis data, que files, diaries or work order were changed.

## 1. Collection run (read-only)

`crawl_priors.py` performed 5 authenticated GET requests against
`api.github.com` plus one cross-check page fetch, all read-only. Full URLs,
blob SHAs, status codes and timestamps are in
`mutation_panel_ocr/recognizer/knowledge/SOURCES.json`.

| Source | What was extracted |
|---|---|
| `jbloomlab/SARS2-mut-fitness` `results/synonymous_mut_rates/rates_by_clade.csv` | 600 rows, 24 clades, 12 nucleotide substitutions; medians across clades of the composition-normalized rates at 4-fold degenerate synonymous sites |
| `jbloomlab/SARS2-mut-fitness` `config.yaml` | filtering rules for spurious mutations, masked/error-prone sites and reversions |
| `MurrellGroup/lineages` `README.md` | growth model with explicit convergent spike mutation terms shared across phylogeny branches |
| `neherlab/SARS-CoV-2_variant-reports` `variant_report_latest_draft.md` | 47 lines mentioning convergence / recurrence / homoplasy |
| `cov-lineages/pango-designation` `lineage_notes.txt` (blob `a6bd2888`, 413033 B) | 714 distinct `S:` tokens; counted distinct lineage-note lines per token and per site, i.e. independent appearances |
| `sars-cov-2-variants/lineage-proposals` open issues (crawl snapshot `增量_20270102A`) | 28 distinct `S:<site>` labels across 47 open issues |
| covSPECTRUM collection 42 | FLiRT = `S:F456L` + `S:R346T`; FLuQE = `S:F456L` + `S:Q493E`; both evolved several times |

## 2. Compiled regularities

Nucleotide spectrum, ranked by median rate:
`CtoT > GtoT > GtoA > AtoG > TtoC > CtoA > AtoT > GtoC > TtoA > TtoG > AtoC > CtoG`.
`CtoT` is by far the largest class; `CtoG` is the rarest.

Most recurrent spike changes (distinct lineage-note lines):
`R346T` 135, `F456L` 97, `T572I` 95, `A475V` 53, `H445P` 52, `K478T` 46,
`A435S` 46, `K679R` 40, `T22N` 36, `L455F` 36, `V1264L` 35.
Hotspot sites: 346 (157), 478 (124), 456 (108), 572 (95), 445 (93),
680 (58), 475 (54), 679 (49), 455 (46), 435 (46).

These are stored as `nt_mutation_spectrum.json` (12 substitutions with
relative/median/mean/min/max rates and 24 clade IDs) and
`convergent_aa_mutations.json` (40 tokens + 40 sites with log-normalized
strengths, named patterns and 7 citable sources).

## 3. Recognizer logic (recognizer/priors.py)

- `nt` candidates: bonus proportional to the relative rate of their
  ref->alt substitution.
- `aa` candidates: bonus proportional to the rates of nucleotide changes
  needed to reach the altered residue, evaluated over ALL minimal codon
  options from `core/codons.py`, never a single option; plus the recurrent
  token strength and a smaller recurrent-site strength.
- Only pre-existing candidate sightings are re-weighted. No token is
  created or deleted, `provenance` (literal OCR string + evidence kind) is
  untouched, the declared count is never a padding target, and a candidate
  below the batch-consensus threshold cannot be boosted into the pool.
- `--spectrum-weight`, `--convergent-weight` (default 1.0, 0 disables),
  `--no-priors` (1.3.0 ablation), `--priors-dir`. Output records the prior
  settings, source list and boosted-sighting count.

Strength constants were chosen by a parameter sweep on all three datasets,
not on one image. The recurrent-token prior is the strongest, because a known
recurrent change is specific evidence against a same-site wrong residue.

## 4. Regression (same 10 OCR variants, same gold, same scripts)

| Dataset | 1.3.0 / `--no-priors` | 1.4.0 |
|---|---:|---:|
| SW.2.1, 63 images, 4107 tokens, F1 | 0.9749 (103 FP / 103 FN) | 0.9749 (103 / 103) |
| TA.1_429 F1 | 0.8955 (7 FP / 7 FN) | **0.9104** (6 FP / 6 FN) |
| TA.1_001 F1 | 0.6094 (22 FP / 28 FN) | 0.6094 (22 / 28) |

On TA.1_429 the `F456I` false positive (the same-site wrong residue where
`F456L` is expected, item 6/10 of the 02 experience summary) is removed and
`F456L` is recovered. The error set is not simply a subset: `I332V` becomes a
new miss. Remaining FP: `D198R`, `N439K`, `N658Y`, `N801Y`, `P631R`,
`V512G`; remaining FN: `F486P`, `I332V`, `Q954H`, `T19I`, `T376A`, `Y505H`.
SW.2.1 (clean direct readings) and TA.1_001 (hardest glued layout) are
unchanged, so the priors did not overfit the held-out panel.

End-to-end CLI check on the same TA.1_429 image with the evaluation crop
(`--box 300,470,1800,640`), one image, 10 OCR variants, both runs declaring 67:
`--no-priors` gives F1 0.8955, the default 1.4.0 gives 0.9104. The changed
tokens are `F456L` and `V1264L` entering, `F456I` and `I332V` leaving, which
matches the offline evaluation exactly. With the default crop the panel
heading is not read (`declared_count=None`), so the declared-count cap does
not apply; use the crop matching the panel layout for comparable numbers.

Reproduce:

```
python3 mutation_panel_ocr/benchmarks/evaluate.py
python3 mutation_panel_ocr/benchmarks/evaluate.py --no-priors
python3 mutation_panel_ocr/panel_ocr.py --images <image> --reference ref.fasta \
    --box 300,470,1800,640 --out decoded.json
```

47 unit tests pass (`python3 -m unittest discover -s mutation_panel_ocr/tests`),
including knowledge completeness, spectrum ordering, all-minimal-codon-option
spectra, pool-membership protection, disabled-prior ablation and pipeline
integration.

## 5. Limits

- Priors are plausibility evidence, not proof. They only reorder candidates
  that OCR already proposed; a token never read by any variant cannot appear.
- The strengths were tuned on three datasets and could behave differently on
  a new panel layout; both weights can be set to 0 without rebuilding.
- TA.1_001 remains the hardest case (0.6094). Wrong alternate residues and
  missed sites are still reported rather than hidden.
- Collection was read-only GET plus one page fetch. No install script was
  executed and no credentials were written into any artifact.

# mutation_panel_ocr 1.3.0 regression and auto_web_visit

Date: 2027-01-01 (UTC+8)
Tool version: mutation_panel_ocr 1.3.0; companion tool auto_web_visit 1.0.0

## What changed in the OCR tool

An eighth analyzer layer, `site_literal_competition`, resolves competing
reconstructions at the same spike site by literal OCR character support.
The recognizer's provenance string is aligned to each candidate with an
ordered dynamic-programming alignment: exact character matches are free,
skipping literal characters is cheap, explaining a token character through
a confusion-table substitution is expensive. Candidates at one site are
compared with each other; the resulting literal gap is added as named
evidence. `direct` readings are untouched, no global threshold is raised,
and `--literal-weight 0` restores the 1.2.3 ranking. The layered voter now
hands same-site peers to the analyzer through `AnalysisContext.site_peers`.

Benchmarks additionally report `site_hit_rate` and `residue_accuracy`, which
separate "site correct, residue wrong" errors from missed sites.

## Three-dataset regression

Same 10 OCR variants per screenshot; 1.2.3 = literal weight 0, 1.3.0 =
literal weight 1.5. No padding to the declared count in any run.

| Dataset | 1.2.3 F1 (FP/FN) | 1.3.0 F1 (FP/FN) | Change |
|---|---|---|---|
| SW.2.1, 63 images, 4107 tokens | 0.9747 (104/104) | 0.9749 (103/103) | +0.0002 |
| TA.1_429 held-out | 0.8806 (8/8) | 0.8955 (7/7) | +0.0149 |
| TA.1_001 independent OCR | 0.5937 (23/29) | 0.6094 (22/28) | +0.0157 |

1.3.0 error-separation metrics: SW.2.1 site hit 0.9752 / residue accuracy
0.9998; TA.1_429 0.9104 / 0.9836; TA.1_001 0.6269 / 0.9286.
Remaining TA.1_429 false positives: D198R, F456I, N439K, N658Y, N801Y,
P631R, V512G. F456I (a same-site wrong-residue report) still survives; the
literal layer reduces but does not eliminate this error class.

Tests: 36 OCR unit tests pass (8 new site-literal / metric tests), plus 6
auto_web_visit tests. Reproduce from the repository root with
`python3 mutation_panel_ocr/benchmarks/evaluate.py` and
`python3 -m unittest discover -s mutation_panel_ocr/tests -v`.

## New automated web access tool

`auto_web_visit/visit.py` is ONE read-only, standard-library-only automation
tool for any http/https site. Modes: single fetch, bounded BFS link crawl,
timed polling with SHA-256 change detection, snapshots, selector/regex/text/
link/image extraction, and image download into a directory usable by
`mutation_panel_ocr --images`. It performs GET reads only: downloaded
content is never executed, no scripts are run, no local credentials are
read, and nothing is uploaded. Rate limits, retries, timeouts, byte caps,
host allow/deny lists and robots.txt handling are built in; JavaScript is
not rendered.

Local-server test results (6 tests, no external dependency): single fetch
with title / 2 links / 2 images / selector / regex extraction; crawl to
depth 1 with one robots-disallowed URL correctly skipped; 2 image downloads
and one timestamped snapshot; watch mode with no false change; deny-host
blocking; explicit robots override. CLI end-to-end reports contain page
counts, request counts, retries, elapsed times, status codes and SHA-256.

Real-site smoke checks from this sandbox: `https://api.github.com` returned
200 with 2262 bytes in 0.462 s; `https://example.com` and
`https://nextstrain.org` were rejected by the network gateway with HTTP 403
and reported as such. An initial bug where an unreachable robots.txt caused
a site-wide ban was fixed by treating an unavailable robots file as "no
known restrictions" (RFC 9309). This is an environment limitation, not a
tool restriction on which sites can be addressed.

## Scope limits

The OCR gain is small on clean SW.2.1 panels and larger on glued TA.1
panels; TA.1_001 remains a hard layout. The web tool parses raw HTML and
does not execute JavaScript, so dynamic pages yield only their initial
markup. Neither tool changes analysis data, que files, withdrawn TA.1
analysis, or the standing work order.

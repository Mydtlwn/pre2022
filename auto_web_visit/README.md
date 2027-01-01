# auto_web_visit

One automated, read-only web-access tool for this repository. Standard library
only (Python 3.8+), no browser, no third-party packages, no network service
credentials. Any `http`/`https` URL can be given as the seed.

## What it automates

| Capability | Flag |
|---|---|
| Fetch one URL, follow redirects, retry with backoff | `run <url>` |
| Follow extracted links automatically (BFS, bounded) | `--crawl-depth N --max-pages N` |
| Poll a URL on a timer and report content changes | `--watch INTERVAL ROUNDS` |
| Extract title, text, links, images | `--extract title,text,links,images` |
| Simple selector / regex extraction | `--selector tag.class` / `--pattern RE` |
| Save page images into a directory | `--download-images DIR` |
| Timestamped snapshots with SHA-256 change detection | `--save-dir DIR` |
| Rate limit, timeout, size cap, host allow/deny | `--delay`, `--timeout`, `--max-bytes`, `--allow-host`, `--deny-host` |
| robots.txt compliance (can be explicitly skipped) | `--ignore-robots` |

Every run writes a JSON report containing status codes, elapsed times, byte
counts, SHA-256 of each response, retry/request counts, extracted content and
the list of saved images. Use `--out report.json` to save it.

## Link to mutation_panel_ocr

The image downloader is the bridge to the OCR pipeline. A run that collects
panel screenshots produces an images directory that can be handed directly to
the OCR CLI:

```bash
python3 auto_web_visit/visit.py run https://example.org/panels \
    --download-images ./shots --out visit_report.json
python3 mutation_panel_ocr/panel_ocr.py --images ./shots \
    --reference ref.fasta --family aa --out decoded.json
```

The OCR tool itself stays fully offline; only this tool performs requests.

## Safety boundary

* GET reads only. Downloaded content is never executed, interpreted as code,
  or used to construct shell commands.
* No JavaScript rendering. Pages that require JS return their raw HTML; links,
  images and text are extracted from that HTML with `html.parser`.
* No local credentials, tokens, cookies or environment secrets are read.
* Nothing is uploaded or posted.
* `robots.txt` is respected by default; `--ignore-robots` is an explicit
  operator choice. Host allow/deny lists and a hard byte cap bound every run.

## Tests

```bash
python3 -m unittest discover -s auto_web_visit/tests -p 'test_*.py' -v
```

Tests start a local HTTP server; they do not depend on external sites.

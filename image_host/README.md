# open image host (pre2022)

A tiny, dependency-free image host. The storage backend is this public
repository: uploaded files live in `hosted/`, and every file gets a stable
`raw.githubusercontent.com` URL that can be embedded in a report.

**Anyone can upload.** There is no caller allow-list, no account check, and no
difference between a human and an AI. No credential is kept in this
repository: the caller supplies a token at run time, or uses the open intake
workflow below.

## 1. Direct upload (human or AI, no approval)

```bash
export IMAGE_HOST_TOKEN=<any GitHub token with contents:write on this repo>
python3 image_host/image_host.py upload my_figure.svg
python3 image_host/image_host.py upload a.png b.svg
python3 image_host/image_host.py upload --url https://example.org/c.svg
python3 image_host/image_host.py list
```

`--token`, `IMAGE_HOST_TOKEN`, `GITHUB_TOKEN` are checked in that order.
Output is one JSON object with `raw`, `page` and ready-to-paste `markdown`.

For large files (the two MCMC SVGs are 1.0 MB and 1.6 MB) the script uses the
Git Data API (`git/blobs` + `git/trees` + `git/commits`), not the Contents API,
so the 1 MB contents limit does not apply. Files up to 20 MB are accepted.

## 2. Open intake workflow (no token needed from the caller)

`.github/workflows/image_host.yml` accepts uploads two ways:

* Open an issue whose title starts with `[image-host]` and whose body contains
  a public `https://...` image URL on its own line. Any GitHub account can do
  this; an AI can do it through the issues API or a browser.
* `workflow_dispatch` with `image_url` (and optional `filename`).

The workflow downloads the image, validates its extension, runs the same
`image_host.py`, and posts the resulting embed link back as an issue comment.
It uses the automatically generated `GITHUB_TOKEN` scoped to
`contents: write` and `issues: write`; no personal token is exposed.

## 3. Rules that keep an open intake safe

* Writes only to `hosted/`; never to any other repository path.
* Image extensions only: svg, png, jpg, jpeg, gif, webp, bmp, ico, avif.
* Filename is sanitised (no path separators, no `..`), 20 MB cap.
* Different content never overwrites an existing name: identical content is a
  no-op, differing content gets an 8-char content-hash prefix.
* Uploaded bytes are stored, never executed, parsed or rendered by the host.
* To close the intake, delete `.github/workflows/image_host.yml`.

## 4. URL shapes

```
https://raw.githubusercontent.com/Mydtlwn/pre2022/main/hosted/NAME
https://github.com/Mydtlwn/pre2022/blob/main/hosted/NAME
```

The first is the embed URL for Markdown/HTML; the second is the human view.
Both are permanent for a given filename because the host never overwrites.

## 5. Known limits

A GitHub repository is storage, not a running HTTP server. This is therefore a
"repository-as-image-host" with an open intake, not a `POST /upload` endpoint
on a private machine. `raw.githubusercontent.com` may be unreachable from
some restricted networks even though `api.github.com` works; the blob is still
publicly fetchable through the API and the blob page.

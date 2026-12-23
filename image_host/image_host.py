#!/usr/bin/env python3
"""image_host.py - an open image host backed by a public GitHub repository.

Any person or any AI may upload. There is no caller allow-list, no account
check and no moderation of who is sending a file. A GitHub token is supplied
by the caller at run time; NO credential is stored in this repository.

    python3 image_host.py upload picture.svg [more.png ...]
    python3 image_host.py upload --url https://example.org/a.svg
    python3 image_host.py list

Token resolution order: --token, IMAGE_HOST_TOKEN, GITHUB_TOKEN.
One JSON object is printed on stdout so an AI can parse the result:

    {"ok": true, "repo": "...", "commit": "...", "files": [
      {"name": "a.svg", "bytes": 123, "blob": "...",
       "raw": "https://raw.githubusercontent.com/.../hosted/a.svg",
       "page": "https://github.com/.../blob/main/hosted/a.svg",
       "markdown": "![a.svg](https://raw.githubusercontent.com/.../hosted/a.svg)"}
    ]}

Design rules:
  * Writes ONLY under hosted/. Never touches any other path in the repo.
  * Never overwrites another caller's file: identical content is skipped,
    different content gets a short content-hash prefix.
  * Image extensions only, size capped, filename sanitised.
  * Standard library only (urllib), so it runs anywhere Python 3 exists.
"""

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

DEFAULT_REPO = "Mydtlwn/pre2022"
DEFAULT_BRANCH = "main"
DIR = "hosted"
API = "https://api.github.com"
EXT = {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".avif"}
MAX_BYTES = 20 * 1024 * 1024
SAFE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,120}$")
UA = "pre2022-open-image-host/1.0"


def token(cli=None):
    t = cli or os.environ.get("IMAGE_HOST_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not t:
        die("no token: pass --token or set IMAGE_HOST_TOKEN / GITHUB_TOKEN. "
            "The host intentionally stores no credential.")
    return t.strip()


def die(msg):
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
    sys.exit(1)


def api(path, tok, method="GET", body=None, tries=3):
    data = json.dumps(body).encode() if body is not None else None
    h = {"Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json",
         "X-GitHub-Api-Version": "2022-11-28", "User-Agent": UA}
    if data is not None:
        h["Content-Type"] = "application/json"
    for i in range(tries):
        req = urllib.request.Request(API + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                raw = r.read()
                return r.status, (json.loads(raw) if raw else {})
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            if e.code == 404:
                return 404, {}
            if e.code in (409, 422, 502, 503) and i + 1 < tries:
                time.sleep(1.5 * (i + 1))
                continue
            die("GitHub API %s %s -> %s: %s" % (method, path.split("?")[0], e.code, detail))
        except Exception as e:
            if i + 1 < tries:
                time.sleep(1.5 * (i + 1))
                continue
            die("network error: %s" % e)
    die("retries exhausted")


def sanitize(name):
    name = os.path.basename(name.strip())
    if not SAFE.match(name) or ".." in name:
        die("unsafe filename: %r" % name)
    if os.path.splitext(name)[1].lower() not in EXT:
        die("not an image extension: %r (allowed: %s)" % (name, ", ".join(sorted(EXT))))
    return name


def blob_sha(content):
    return hashlib.sha1(b"blob %d\0" % len(content) + content).hexdigest()


def existing(repo, tok, name):
    s, d = api("/repos/%s/contents/%s/%s" % (repo, DIR, name), tok)
    return d.get("sha") if s == 200 else None


def url_for(repo, branch, name):
    raw = "https://raw.githubusercontent.com/%s/%s/%s/%s" % (repo, branch, DIR, name)
    page = "https://github.com/%s/blob/%s/%s/%s" % (repo, branch, DIR, name)
    return raw, page


def commit_files(repo, branch, tok, items, message):
    """items: list of (name, bytes). Returns commit sha, or None if nothing to add."""
    if not items:
        return None
    for _ in range(4):
        _, ref = api("/repos/%s/git/ref/heads/%s" % (repo, branch), tok)
        head = ref["object"]["sha"]
        _, co = api("/repos/%s/git/commits/%s" % (repo, head), tok)
        base_tree = co["tree"]["sha"]
        tree = []
        for name, content in items:
            _, b = api("/repos/%s/git/blobs" % repo, tok, "POST",
                       {"content": base64.b64encode(content).decode(), "encoding": "base64"})
            if b["sha"] != blob_sha(content):
                die("blob integrity check failed for %s" % name)
            tree.append({"path": "%s/%s" % (DIR, name), "mode": "100644",
                         "type": "blob", "sha": b["sha"]})
        _, nt = api("/repos/%s/git/trees" % repo, tok, "POST",
                    {"base_tree": base_tree, "tree": tree})
        _, nc = api("/repos/%s/git/commits" % repo, tok, "POST",
                    {"message": message, "tree": nt["sha"], "parents": [head]})
        req = urllib.request.Request(
            API + "/repos/%s/git/refs/heads/%s" % (repo, branch),
            data=json.dumps({"sha": nc["sha"]}).encode(), method="PATCH",
            headers={"Authorization": "Bearer " + tok,
                     "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28", "User-Agent": UA,
                     "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                r.read()
            return nc["sha"]
        except urllib.error.HTTPError as e:
            if e.code in (409, 422):     # someone else pushed: rebuild on new head
                time.sleep(2)
                continue
            die("ref update -> %s" % e.code)
    die("concurrent pushes, could not land commit")


def prepare(repo, branch, tok, name, content):
    name = sanitize(name)
    if len(content) > MAX_BYTES:
        die("%s exceeds %d bytes" % (name, MAX_BYTES))
    sha = blob_sha(content)
    old = existing(repo, tok, name)
    if old == sha:
        return name, None, "unchanged"
    if old is not None:
        stem, ext = os.path.splitext(name)
        name = sanitize("%s_%s%s" % (stem, sha[:8], ext))
        if existing(repo, tok, name) == sha:
            return name, None, "unchanged"
        if existing(repo, tok, name) is not None:
            die("hash-prefixed name also taken: %s" % name)
    return name, content, "new"


def cmd_upload(a):
    tok = token(a.token)
    repo, branch = a.repo, a.branch
    pairs = []
    for f in a.files:
        with open(f, "rb") as x:
            pairs.append((sanitize(f), x.read()))
    if a.url:
        try:
            r = urllib.request.Request(a.url, headers={"User-Agent": UA})
            with urllib.request.urlopen(r, timeout=120) as x:
                data = x.read()
        except Exception as e:
            die("cannot fetch --url: %s" % e)
        pairs.append((sanitize(a.filename or a.url.split("?")[0]), data))
    if not pairs:
        die("nothing to upload")
    items, out = [], []
    for name, content in pairs:
        name, content, state = prepare(repo, branch, tok, name, content)
        raw, page = url_for(repo, branch, name)
        out.append({"name": name, "bytes": len(content) if content else 0,
                    "state": state, "blob": blob_sha(content) if content else None,
                    "raw": raw, "page": page, "markdown": "![%s](%s)" % (name, raw)})
        if content:
            items.append((name, content))
    commit = commit_files(repo, branch, tok, items, a.message or "image host: add %d file(s)" % len(items))
    print(json.dumps({"ok": True, "repo": repo, "branch": branch, "dir": DIR,
                      "commit": commit, "files": out}, ensure_ascii=False, indent=2))


def cmd_list(a):
    tok = token(a.token)
    s, d = api("/repos/%s/contents/%s" % (a.repo, DIR), tok)
    files = [{"name": i["name"], "bytes": i["size"], "blob": i["sha"],
              **dict(zip(("raw", "page"), url_for(a.repo, a.branch, i["name"])))}
             for i in d] if isinstance(d, list) else []
    print(json.dumps({"ok": True, "repo": a.repo, "dir": DIR,
                      "count": len(files), "files": files}, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--token"); p.add_argument("--repo", default=DEFAULT_REPO)
    p.add_argument("--branch", default=DEFAULT_BRANCH)
    sub = p.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("upload"); u.add_argument("files", nargs="*")
    u.add_argument("--url"); u.add_argument("--filename"); u.add_argument("--message")
    u.set_defaults(func=cmd_upload)
    l = sub.add_parser("list"); l.set_defaults(func=cmd_list)
    a = p.parse_args(); a.func(a)


if __name__ == "__main__":
    main()

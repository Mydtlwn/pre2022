#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""auto_web_visit - one automated web-access tool for the repository.

Read-only, standard-library-only automation over any http/https site:

  * run          fetch one URL and emit a structured JSON report
  * --crawl-depth  automatically follow extracted links (BFS, bounded)
  * --watch        automatically poll a URL and report content changes
  * --download-images  automatically save page images into a directory that
                       can be passed straight to mutation_panel_ocr --images
  * --selector / --pattern / --extract  automated content extraction
  * --save-dir    automatic timestamped snapshots with SHA-256 diff

Safety boundary: this tool only performs GET reads.  It never executes
downloaded content, never runs scripts, never reads local credentials, and
never uploads data.  Size caps, timeouts, retries, request delay, host
allow/deny lists and robots.txt handling are built in.  JavaScript is not
rendered; raw HTML, links, images and text are extracted from the response.

Examples
--------
python3 auto_web_visit/visit.py run https://example.com
python3 auto_web_visit/visit.py run https://nextstrain.org \\
    --crawl-depth 1 --max-pages 20 --delay 0.5 --out report.json
python3 auto_web_visit/visit.py run https://example.com \\
    --watch 5 3 --save-dir snapshots
python3 auto_web_visit/visit.py run https://example.com \\
    --download-images ./shots
"""
import argparse
import hashlib
import html.parser
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from collections import deque
from datetime import datetime, timezone

__version__ = "1.0.0"
DEFAULT_UA = "auto_web_visit/1.0.0 (read-only repository automation)"
MAX_BYTES = 8 * 1024 * 1024
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".tif", ".tiff")


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class PageParser(html.parser.HTMLParser):
    """Collect title, text, links, images and simple-selector matches."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title_parts, self.text_parts, self.links, self.images = [], [], [], []
        self.matches, self._stack, self._in_title = [], [], False
        self.selector = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self._stack.append((tag, a))
        if tag == "title":
            self._in_title = True
        href = a.get("href")
        if href and tag in ("a", "link", "area"):
            self.links.append(href)
        src = a.get("src") or a.get("data-src")
        if src and tag in ("img", "source"):
            self.images.append(src)
        if self.selector and self._matches(self.selector, tag, a):
            self.matches.append({"tag": tag, "attrs": a, "text": ""})

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                del self._stack[i:]
                break

    def handle_data(self, data):
        d = data.strip()
        if not d:
            return
        if self._in_title:
            self.title_parts.append(d)
        self.text_parts.append(d)
        for m in self.matches:
            if self._stack and self._matches(self.selector, self._stack[-1][0],
                                             self._stack[-1][1]):
                m["text"] = (m["text"] + " " + d).strip()

    @staticmethod
    def _matches(sel, tag, a):
        if sel.startswith("#"):
            return a.get("id") == sel[1:]
        if "[" in sel and sel.endswith("]"):
            base, _, rest = sel.partition("[")
            key = rest[:-1].split("=", 1)[0]
            return (not base or base == tag) and key in a
        tag_part, _, cls = sel.partition(".")
        if tag_part and tag_part != tag:
            return False
        return not cls or cls in (a.get("class") or "").split()

    def result(self, base):
        return {
            "title": " ".join(self.title_parts)[:300],
            "text": " ".join(self.text_parts)[:200000],
            "links": [urllib.parse.urljoin(base, x) for x in self.links],
            "images": [urllib.parse.urljoin(base, x) for x in self.images],
            "selector_matches": self.matches,
        }


class Visitor:
    """Bounded, rate-limited, read-only HTTP automation."""

    def __init__(self, delay=0.0, timeout=20, retries=2, max_bytes=MAX_BYTES,
                 user_agent=DEFAULT_UA, respect_robots=True,
                 allow_host=(), deny_host=()):
        self.delay, self.timeout, self.retries = delay, timeout, retries
        self.max_bytes, self.user_agent = max_bytes, user_agent
        self.respect_robots = respect_robots
        self.allow_host, self.deny_host = set(allow_host), set(deny_host)
        self._last_request = 0.0
        self._robots = {}
        self.request_count = 0
        self.retry_count = 0

    def _allowed(self, url):
        p = urllib.parse.urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname:
            return False, "unsupported scheme or missing host"
        h = p.hostname.lower()
        if self.allow_host and h not in self.allow_host:
            return False, "host not in allow list"
        if h in self.deny_host:
            return False, "host in deny list"
        if self.respect_robots:
            root = f"{p.scheme}://{p.netloc}"
            rp = self._robots.get(root)
            if root not in self._robots:
                # RFC 9309: an unavailable robots.txt (network error, 4xx
                # other than 429, 5xx) means no known restrictions, NOT a
                # site-wide ban.  urllib.robotparser.read() treats 401/403
                # as "disallow all", so fetch and parse explicitly.
                rp = None
                try:
                    rq = urllib.request.Request(
                        root + "/robots.txt",
                        headers={"User-Agent": self.user_agent})
                    with urllib.request.urlopen(rq, timeout=self.timeout) as r:
                        if r.status == 200:
                            rp = urllib.robotparser.RobotFileParser()
                            rp.parse(r.read(262144).decode("utf-8", "replace")
                                     .splitlines())
                except Exception:
                    rp = None
                self._robots[root] = rp
            rp = self._robots[root]
            if rp is not None and not rp.can_fetch(self.user_agent, url):
                return False, "robots.txt disallows this path"
        return True, ""

    def fetch(self, url):
        ok, reason = self._allowed(url)
        if not ok:
            return {"url": url, "ok": False, "error": reason,
                    "checked_at": utc_now()}
        wait = self.delay - (time.monotonic() - self._last_request)
        if wait > 0:
            time.sleep(wait)
        rec = {"url": url, "ok": False, "checked_at": utc_now(),
               "attempts": 0, "elapsed_seconds": 0.0}
        t0 = time.perf_counter()
        for attempt in range(self.retries + 1):
            rec["attempts"] = attempt + 1
            if attempt:
                self.retry_count += 1
                time.sleep(min(2 ** attempt, 8))
            self._last_request = time.monotonic()
            self.request_count += 1
            try:
                req = urllib.request.Request(
                    url, headers={"User-Agent": self.user_agent,
                                  "Accept": "text/html,application/xhtml+xml,"
                                            "application/json,*/*"})
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    body = r.read(self.max_bytes + 1)
                    rec.update({"ok": True, "status": r.status,
                                "final_url": r.geturl(),
                                "content_type": r.headers.get("Content-Type", ""),
                                "bytes": min(len(body), self.max_bytes),
                                "truncated": len(body) > self.max_bytes})
                    if len(body) > self.max_bytes:
                        body = body[:self.max_bytes]
                    rec["_body"] = body
                    break
            except urllib.error.HTTPError as e:
                rec.update({"status": e.code, "error": f"HTTP {e.code}"})
                if e.code in (400, 401, 403, 404, 410):
                    break
            except Exception as e:
                rec["error"] = type(e).__name__ + ": " + str(e)[:200]
        rec["elapsed_seconds"] = round(time.perf_counter() - t0, 3)
        return rec

    def visit(self, url, selector=None, pattern=None, extract=None,
              parse_html=True):
        rec = self.fetch(url)
        if not rec.get("ok"):
            return rec
        body = rec.pop("_body", b"")
        raw = body.decode("utf-8", "replace")
        rec["sha256"] = hashlib.sha256(body).hexdigest()
        if not parse_html:
            rec["raw"] = raw
            return rec
        ctype = (rec.get("content_type") or "").lower()
        if "html" not in ctype and not raw.lstrip().startswith(("<", "{")):
            rec["raw"] = raw
            return rec
        p = PageParser()
        p.selector = selector
        try:
            p.feed(raw)
        except Exception as e:
            rec["parse_error"] = type(e).__name__ + ": " + str(e)[:120]
        res = p.result(rec.get("final_url", url))
        want = set(extract or ("title", "text", "links", "images"))
        for k, v in res.items():
            if k in want or (k == "selector_matches" and selector):
                rec[k] = v
        if pattern:
            rx = re.compile(pattern)
            rec["pattern_matches"] = [m.group(0)
                                      for m in rx.finditer(res["text"])][:500]
        return rec

    def download_images(self, urls, out_dir, limit=50):
        os.makedirs(out_dir, exist_ok=True)
        saved = []
        for u in urls[:limit]:
            p = urllib.parse.urlparse(u)
            if not p.path.lower().endswith(IMAGE_EXT):
                continue
            rec = self.fetch(u)
            if not rec.get("ok"):
                continue
            body = rec.pop("_body", b"")
            name = os.path.basename(p.path) or "image"
            name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
            path = os.path.join(out_dir, name)
            with open(path, "wb") as f:
                f.write(body)
            saved.append({"url": u, "path": path, "bytes": len(body),
                          "sha256": hashlib.sha256(body).hexdigest()})
        return saved


def snapshot(rec, save_dir):
    if not save_dir or not rec.get("ok"):
        return None
    os.makedirs(save_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    host = urllib.parse.urlparse(rec["url"]).hostname or "site"
    name = f"{stamp}_{host}_{rec['sha256'][:10]}.txt"
    path = os.path.join(save_dir, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(rec.get("text") or rec.get("raw") or "")
    return path


def run(args):
    v = Visitor(delay=args.delay, timeout=args.timeout, retries=args.retries,
                max_bytes=args.max_bytes, user_agent=args.user_agent,
                respect_robots=not args.ignore_robots,
                allow_host=args.allow_host, deny_host=args.deny_host)
    extract = args.extract.split(",") if args.extract else None
    records, skipped, seen = [], [], set()
    queue = deque([(args.url, 0)])
    start = time.perf_counter()
    while queue and len(records) < args.max_pages:
        url, depth = queue.popleft()
        if url in seen:
            continue
        seen.add(url)
        rec = v.visit(url, selector=args.selector, pattern=args.pattern,
                      extract=extract)
        rec["depth"] = depth
        if not rec.get("ok"):
            # Policy-blocked URLs are reported, never crawled into or saved.
            skipped.append(rec)
            continue
        rec["snapshot"] = snapshot(rec, args.save_dir)
        records.append(rec)
        if args.download_images and rec.get("images"):
            rec["downloaded_images"] = v.download_images(
                rec["images"], args.download_images, args.max_images)
        if args.crawl_depth and depth < args.crawl_depth and rec.get("links"):
            for link in rec["links"]:
                if link in seen:
                    continue
                if args.same_host and urllib.parse.urlparse(link).hostname != \
                        urllib.parse.urlparse(args.url).hostname:
                    continue
                queue.append((link, depth + 1))
    if args.watch:
        interval, rounds = args.watch
        for i in range(1, rounds + 1):
            time.sleep(interval)
            rec = v.visit(args.url, selector=args.selector,
                          pattern=args.pattern, extract=extract)
            rec["depth"] = 0
            rec["watch_round"] = i
            rec["snapshot"] = snapshot(rec, args.save_dir)
            prev = next((r["sha256"] for r in reversed(records)
                         if r["url"] == args.url and r.get("sha256")), None)
            rec["changed_from_previous"] = (rec.get("sha256") != prev)
            (records if rec.get("ok") else skipped).append(rec)
    report = {
        "tool": "auto_web_visit", "version": __version__,
        "started_at": utc_now(), "elapsed_seconds": round(time.perf_counter() - start, 3),
        "seed_url": args.url, "mode": ("watch" if args.watch else
                                      "crawl" if args.crawl_depth else "single"),
        "options": {"crawl_depth": args.crawl_depth, "max_pages": args.max_pages,
                    "same_host": args.same_host, "delay": args.delay,
                    "timeout": args.timeout, "retries": args.retries,
                    "respect_robots": not args.ignore_robots,
                    "selector": args.selector, "pattern": args.pattern,
                    "extract": extract, "download_images": args.download_images},
        "request_count": v.request_count, "retry_count": v.retry_count,
        "page_count": len(records), "skipped_count": len(skipped),
        "skipped": skipped,
        "downloaded_image_count": sum(len(r.get("downloaded_images", []))
                                      for r in records),
        "pages": records,
    }
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if args.out == "-":
        print(text)
    else:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        print(f"wrote {args.out}: {len(records)} page(s), "
              f"{v.request_count} request(s), "
              f"{report['elapsed_seconds']} s")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("run",), help="run an automated visit")
    p.add_argument("url", help="any http or https URL")
    p.add_argument("--crawl-depth", type=int, default=0,
                   help="automatically follow links to this depth")
    p.add_argument("--max-pages", type=int, default=10)
    p.add_argument("--same-host", action="store_true")
    p.add_argument("--watch", nargs=2, type=float, metavar=("INTERVAL", "ROUNDS"),
                   help="automatically poll every INTERVAL seconds")
    p.add_argument("--delay", type=float, default=0.0,
                   help="minimum seconds between requests")
    p.add_argument("--timeout", type=float, default=20.0)
    p.add_argument("--retries", type=int, default=2)
    p.add_argument("--max-bytes", type=int, default=MAX_BYTES)
    p.add_argument("--user-agent", default=DEFAULT_UA)
    p.add_argument("--ignore-robots", action="store_true",
                   help="explicitly skip robots.txt checks")
    p.add_argument("--allow-host", action="append", default=[])
    p.add_argument("--deny-host", action="append", default=[])
    p.add_argument("--extract", help="comma list: title,text,links,images")
    p.add_argument("--selector", help="tag, tag.class, #id or tag[attr]")
    p.add_argument("--pattern", help="regex applied to extracted text")
    p.add_argument("--download-images", help="save page images into this directory")
    p.add_argument("--max-images", type=int, default=50)
    p.add_argument("--save-dir", help="directory for timestamped text snapshots")
    p.add_argument("--out", default="-", help="JSON report path, '-' for stdout")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args()
    if a.watch:
        a.watch[1] = int(a.watch[1])
    return run(a)


if __name__ == "__main__":
    sys.exit(main())

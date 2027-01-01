# -*- coding: utf-8 -*-
"""Local-server tests for auto_web_visit (no external network needed)."""
import importlib.util
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.dirname(HERE)
sys.path.insert(0, PKG)
spec = importlib.util.spec_from_file_location("auto_visit", os.path.join(PKG, "visit.py"))
visit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(visit)

PNG = (b"\x89PNG\r\n\x1a\n" + b"0" * 40)
PAGES = {
    "/": b"<html><head><title>Panel index</title></head><body>"
         b"<div class='panel' id='p1'>S:T19I S:L452W</div>"
         b"<a href='/page2'>next</a><a href='/private'>private</a>"
         b"<img src='/shot001.jpg'><img src='/shot002.png'></body></html>",
    "/page2": b"<html><head><title>Page two</title></head><body>"
              b"<a href='/'>home</a></body></html>",
    "/private": b"<html><title>Private</title></html>",
    "/shot001.jpg": PNG,
    "/shot002.png": PNG,
    "/robots.txt": b"User-agent: *\nDisallow: /private\n",
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGES.get(self.path)
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8"
                         if self.path.endswith((".html", "/")) or self.path in ("/page2", "/private")
                         else "image/png")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class VisitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        cls.t = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.t.start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def _visitor(self, **kw):
        return visit.Visitor(delay=0.0, timeout=5, retries=0,
                             respect_robots=kw.pop("respect_robots", True), **kw)

    def test_single_visit_extracts_everything(self):
        rec = self._visitor().visit(self.base + "/", selector=".panel",
                                    pattern=r"S:[A-Z]\d+[A-Z]")
        self.assertTrue(rec["ok"])
        self.assertEqual(rec["status"], 200)
        self.assertEqual(rec["title"], "Panel index")
        self.assertIn("S:T19I", rec["text"])
        self.assertIn(self.base + "/page2", rec["links"])
        self.assertEqual(len(rec["images"]), 2)
        self.assertEqual(len(rec["selector_matches"]), 1)
        self.assertEqual(rec["pattern_matches"], ["S:T19I", "S:L452W"])
        self.assertEqual(len(rec["sha256"]), 64)

    def test_cli_crawl_respects_robots_and_writes_report(self):
        import argparse
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "report.json")
            a = argparse.Namespace(
                url=self.base + "/", crawl_depth=1, max_pages=10,
                same_host=False, watch=None, delay=0.0, timeout=5,
                retries=0, max_bytes=visit.MAX_BYTES,
                user_agent=visit.DEFAULT_UA, ignore_robots=False,
                allow_host=[], deny_host=[], extract="title,text,links,images",
                selector=None, pattern=None,
                download_images=os.path.join(d, "shots"), max_images=10,
                save_dir=os.path.join(d, "snaps"), out=out)
            self.assertEqual(visit.run(a), 0)
            rep = json.load(open(out, encoding="utf-8"))
            urls = [r["url"] for r in rep["pages"]]
            self.assertIn(self.base + "/page2", urls)
            self.assertNotIn(self.base + "/private", urls)
            self.assertEqual(rep["skipped_count"], 1)
            self.assertIn("robots", rep["skipped"][0]["error"])
            self.assertEqual(rep["downloaded_image_count"], 2)
            self.assertTrue(any(r["snapshot"] for r in rep["pages"]))
            self.assertEqual(rep["mode"], "crawl")

    def test_cli_watch_reports_no_change(self):
        import argparse
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "watch.json")
            a = argparse.Namespace(
                url=self.base + "/", crawl_depth=0, max_pages=10,
                same_host=False, watch=[0.01, 2], delay=0.0, timeout=5,
                retries=0, max_bytes=visit.MAX_BYTES,
                user_agent=visit.DEFAULT_UA, ignore_robots=False,
                allow_host=[], deny_host=[], extract=None, selector=None,
                pattern=None, download_images=None, max_images=10,
                save_dir=None, out=out)
            self.assertEqual(visit.run(a), 0)
            rep = json.load(open(out, encoding="utf-8"))
            self.assertEqual(rep["mode"], "watch")
            rounds = [r for r in rep["pages"] if "watch_round" in r]
            self.assertEqual(len(rounds), 2)
            self.assertFalse(any(r["changed_from_previous"] for r in rounds))

    def test_download_images_and_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            v = self._visitor()
            rec = v.visit(self.base + "/")
            saved = v.download_images(rec["images"], os.path.join(d, "shots"))
            self.assertEqual(len(saved), 2)
            for s in saved:
                self.assertTrue(os.path.isfile(s["path"]))
            snap = visit.snapshot(rec, os.path.join(d, "snapshots"))
            self.assertTrue(os.path.isfile(snap))
            with open(snap, encoding="utf-8") as f:
                self.assertIn("Panel index", f.read())

    def test_watch_change_detection_and_deny_host(self):
        v = self._visitor()
        a = v.visit(self.base + "/")
        b = v.visit(self.base + "/")
        self.assertEqual(a["sha256"], b["sha256"])
        self.assertFalse(v.visit(self.base + "/", )["ok"] is False)
        denied = visit.Visitor(deny_host=["127.0.0.1"]).visit(self.base + "/")
        self.assertFalse(denied["ok"])
        self.assertIn("deny", denied["error"])

    def test_ignore_robots_allows_private(self):
        rec = visit.Visitor(respect_robots=False).visit(self.base + "/private")
        self.assertTrue(rec["ok"])
        self.assertEqual(rec["title"], "Private")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Workflow-side entry point. Reads HOST_URL / HOST_FILENAME from the
environment and calls the same library as image_host.py, so no shell quoting
or interpolation of untrusted issue text ever happens."""

import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import image_host as ih


class Args:
    token = None
    repo = ih.DEFAULT_REPO
    branch = ih.DEFAULT_BRANCH
    files = []
    url = os.environ.get("HOST_URL", "")
    filename = os.environ.get("HOST_FILENAME", "") or None
    message = "image host: open intake via workflow"


if __name__ == "__main__":
    if not Args.url.startswith("https://"):
        ih.die("HOST_URL must start with https://")
    ih.cmd_upload(Args())

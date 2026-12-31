#!/usr/bin/env python3
"""Static quality gate for the single-page GitHub Pages site."""
from html.parser import HTMLParser
from pathlib import Path
from collections import Counter
import re
import subprocess
import tempfile

page = Path("index.html")
if not page.is_file():
    raise SystemExit("FAIL: index.html is missing")
html = page.read_text(encoding="utf-8")

class Audit(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.fragments = []
        self.errors = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.append(attrs["id"])
        href = attrs.get("href", "")
        if href.startswith("#") and len(href) > 1:
            self.fragments.append(href[1:])

audit = Audit()
audit.feed(html)
audit.close()

duplicates = sorted(k for k, v in Counter(audit.ids).items() if v > 1)
if duplicates:
    raise SystemExit("FAIL: duplicate HTML IDs: " + ", ".join(duplicates))

id_set = set(audit.ids)
missing = sorted(set(audit.fragments) - id_set)
if missing:
    raise SystemExit("FAIL: broken in-page links: " + ", ".join(missing))

# Parse every inline JavaScript block. External scripts are checked by the browser.
scripts = re.findall(r"<script\b(?![^>]*\bsrc=)[^>]*>([\s\S]*?)</script\s*>", html, re.I)
if not scripts:
    raise SystemExit("FAIL: no inline JavaScript blocks found")
with tempfile.TemporaryDirectory() as tmp:
    for number, source in enumerate(scripts, 1):
        path = Path(tmp) / f"inline-{number}.js"
        path.write_text(source, encoding="utf-8")
        result = subprocess.run(["node", "--check", str(path)], capture_output=True, text=True)
        if result.returncode:
            print(result.stdout)
            print(result.stderr)
            raise SystemExit(f"FAIL: JavaScript syntax error in inline script {number}")

for token in ("journeyMusic", "musicEnable", "finale"):
    if token not in html:
        raise SystemExit(f"FAIL: expected site feature marker is missing: {token}")

print(f"PASS: {len(audit.ids)} unique IDs; {len(audit.fragments)} internal links; {len(scripts)} inline scripts syntax-checked.")

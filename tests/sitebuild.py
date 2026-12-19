"""Test helpers: build the site into a temp folder and inspect the HTML output.

Standard library only, so the tests run anywhere Python 3 and Hugo are installed.
Set the HUGO environment variable to point at a specific hugo binary if `hugo`
is not on PATH.
"""
import atexit
import os
import re
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
FIXTURES = REPO / "tests" / "fixtures"
HUGO = os.environ.get("HUGO") or shutil.which("hugo") or "hugo"

# Top-level entries never copied into the throwaway build folder.
_EXCLUDE = {".git", "public", "resources", "tests", ".superpowers", ".hugo_build.lock"}
# Fetched Bangumi data (scripts/fetch_bangumi.py) is left out too, so tests never see a real list.
_EXCLUDE_PATHS = {REPO / "data" / "bangumi.json", REPO / "assets" / "bangumi"}


def build_site(*, configs=(), drafts=False, extra_files=None, remove=()):
    """Copy the repo to a temp dir, apply fixtures, run Hugo, return the public dir.

    configs: file names in tests/fixtures/ merged after hugo.toml.
    extra_files: {repo-relative path: str | bytes} written into the copy.
    remove: repo-relative paths deleted from the copy.
    Raises AssertionError if Hugo fails or prints WARN/ERROR.
    """
    tmp = Path(tempfile.mkdtemp(prefix="sitetest-"))
    atexit.register(shutil.rmtree, tmp, True)
    src = tmp / "src"

    def ignore(directory, names):
        here = Path(directory).resolve()
        skip = [n for n in names if here / n in _EXCLUDE_PATHS]
        if here == REPO:
            skip += [n for n in names if n in _EXCLUDE]
        return skip

    shutil.copytree(REPO, src, ignore=ignore)

    for rel, content in (extra_files or {}).items():
        target = src / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            target.write_bytes(content)
        else:
            target.write_text(content, encoding="utf-8")
    for rel in remove:
        target = src / rel
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()

    config = ",".join(["hugo.toml"] + [str(FIXTURES / c) for c in configs])
    public = tmp / "public"
    cmd = [HUGO, "--gc", "--minify", "--source", str(src),
           "--destination", str(public), "--config", config]
    if drafts:
        cmd.append("--buildDrafts")
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    output = proc.stdout + proc.stderr
    if proc.returncode != 0 or re.search(r"\b(WARN|ERROR)\b", output):
        raise AssertionError(f"hugo build failed (exit {proc.returncode}):\n{output}")
    return public


def page(public, route):
    """HTML of a route: "/" -> index.html, "/projects/" -> projects/index.html."""
    rel = route.strip("/")
    path = Path(public) / rel / "index.html" if rel else Path(public) / "index.html"
    return path.read_text(encoding="utf-8")


class _TagCollector(HTMLParser):
    def __init__(self, name):
        super().__init__(convert_charrefs=True)
        self.name = name
        self.found = []

    def handle_starttag(self, tag, attrs):
        if tag == self.name:
            self.found.append({k: (v if v is not None else "") for k, v in attrs})

    handle_startendtag = handle_starttag


def tags(html, name):
    """Attribute dicts of every <name> element."""
    parser = _TagCollector(name)
    parser.feed(html)
    return parser.found


class _TextCollector(HTMLParser):
    # <annotation> holds MathML's TeX source for screen readers/copying; browsers don't display it.
    _SKIP = {"script", "style", "annotation"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skipping = 0

    def handle_starttag(self, tag, attrs):
        if tag in self._SKIP:
            self.skipping += 1

    def handle_endtag(self, tag):
        if tag in self._SKIP and self.skipping:
            self.skipping -= 1

    def handle_data(self, data):
        if not self.skipping:
            self.parts.append(data)


def text(html):
    """Visible text with scripts and styles removed and whitespace collapsed."""
    parser = _TextCollector()
    parser.feed(html)
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()


class _InnerText(HTMLParser):
    """Text inside the first element matching tag + class."""

    def __init__(self, tag, cls):
        super().__init__(convert_charrefs=True)
        self.tag, self.cls = tag, cls
        self.depth = 0
        self.done = False
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if self.done:
            return
        if self.depth:
            if tag == self.tag:
                self.depth += 1
        elif tag == self.tag and self.cls in (dict(attrs).get("class") or "").split():
            self.depth = 1

    def handle_endtag(self, tag):
        if self.depth and tag == self.tag:
            self.depth -= 1
            if not self.depth:
                self.done = True

    def handle_data(self, data):
        if self.depth and not self.done:
            self.parts.append(data)


def inner_text(html, tag, cls):
    """Collapsed text inside the first <tag class="cls"> element ("" if absent)."""
    parser = _InnerText(tag, cls)
    parser.feed(html)
    return re.sub(r"\s+", " ", " ".join(parser.parts)).strip()

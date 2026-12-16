"""Site tests. Run from the repo root:  py -3 tests/test_site.py -v  (Mac: python3 ...)"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sitebuild import REPO, FIXTURES, build_site, page, tags, text, inner_text  # noqa: E402


def robots_meta(html):
    return [m for m in tags(html, "meta") if m.get("name") == "robots"]


# ---------------------------------------------------------------- Task 1: shell
class ShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site()

    def test_home_builds_with_one_h1(self):
        self.assertEqual(len(tags(page(self.pub, "/"), "h1")), 1)

    def test_nav_order(self):
        nav = re.findall(r"<nav[^>]*>(.*?)</nav>", page(self.pub, "/"), re.S)[0]
        self.assertEqual(re.findall(r">([^<>]+)</a>", nav)[:6],
                         ["About", "Research", "Projects", "Coursework", "Teaching", "Photography"])

    def test_no_third_party_requests(self):
        h = page(self.pub, "/")
        for t in tags(h, "script") + tags(h, "link"):
            url = t.get("src") or t.get("href") or ""
            external = url.startswith(("http://", "https://", "//"))
            self.assertFalse(external and not url.startswith("https://strelitziall.github.io"), url)

    def test_noindex_while_todos_shown(self):
        self.assertEqual(len(robots_meta(page(self.pub, "/"))), 1)

    def test_no_js_fallbacks(self):
        css = next((self.pub / "css").glob("*.css")).read_text(encoding="utf-8")
        self.assertRegex(css, r"prefers-color-scheme:\s*dark")
        toggles = [b for b in tags(page(self.pub, "/"), "button")
                   if "theme-toggle" in b.get("class", "").split()]
        self.assertEqual(len(toggles), 1)
        self.assertIn("hidden", toggles[0])

    def test_assets_small(self):
        size = sum(p.stat().st_size for p in self.pub.rglob("*") if p.suffix in (".css", ".js"))
        self.assertLess(size, 20_000)


class HideTodosShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(configs=["hide-todos.toml"])

    def test_no_noindex(self):
        self.assertEqual(robots_meta(page(self.pub, "/")), [])


if __name__ == "__main__":
    unittest.main()

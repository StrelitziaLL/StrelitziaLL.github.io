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


def todo_chips(html):
    return [t for t in tags(html, "span") if "todo" in t.get("class", "").split()]


# ---------------------------------------------------------------- Task 2: home
class HomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site()

    def test_bio_and_tagline(self):
        t = text(page(self.pub, "/"))
        self.assertIn("interested in dynamical systems and the mathematical theory of large language models", t)
        self.assertIn("Strogatz", t)
        self.assertIn("street and portrait photography", t)

    def test_github_real_link(self):
        self.assertTrue(any(a.get("href") == "https://github.com/StrelitziaLL"
                            for a in tags(page(self.pub, "/"), "a")))

    def test_todo_chips_present(self):
        t = text(page(self.pub, "/"))
        for label in ("TODO: photo", "TODO: email", "TODO: CV (PDF)",
                      "TODO: confirm degree name", "TODO: other profiles"):
            self.assertIn(label, t)

    def test_cv_nav_chip_without_file(self):
        nav = re.findall(r"<nav[^>]*>(.*?)</nav>", page(self.pub, "/"), re.S)[0]
        self.assertIn("TODO: CV (PDF)", text(nav))

    def test_languages_not_shown(self):
        self.assertNotIn("Chinese", text(page(self.pub, "/")))

    def test_cv_link_absent_without_file(self):
        self.assertFalse(any(a.get("href", "").endswith("cv.pdf") for a in tags(page(self.pub, "/"), "a")))


class HomeEmailTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(configs=["email.toml"])

    def test_email_obfuscated(self):
        h = page(self.pub, "/")
        self.assertIn("test.user [at] example [dot] edu", text(h))
        self.assertNotIn("test.user@example.edu", h)
        self.assertNotIn("TODO: email", text(h))


class HomeCvTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(extra_files={"static/cv.pdf": b"%PDF-1.4 test"})

    def test_cv_link_present(self):
        h = page(self.pub, "/")
        self.assertTrue(any(a.get("href") == "/cv.pdf" for a in tags(h, "a")))
        self.assertNotIn("TODO: CV", text(h))
        self.assertTrue((self.pub / "cv.pdf").exists())


class HideTodosHomeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(configs=["hide-todos.toml"])

    def test_no_chips_no_dangling_separators(self):
        h = page(self.pub, "/")
        self.assertEqual(todo_chips(h), [])
        self.assertEqual(inner_text(h, "p", "links"), "GitHub")
        self.assertNotIn("TODO", text(h))


if __name__ == "__main__":
    unittest.main()

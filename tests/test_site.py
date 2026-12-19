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
                         ["About", "Research", "Projects", "Coursework", "Teaching", "Interests"])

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

    def test_theme_follows_browser(self):
        h = page(self.pub, "/")
        head = re.search(r"<script>(.*?)</script>", h, re.S).group(1)
        self.assertIn("prefers-color-scheme: dark", head)
        self.assertNotIn("localStorage.getItem", head)  # no choice kept across visits
        self.assertIn('localStorage.removeItem("theme")', head)
        js = next((self.pub / "js").glob("*.js")).read_text(encoding="utf-8")
        self.assertIn("sessionStorage", js)
        self.assertNotIn("localStorage.setItem", js)

    def test_browser_bar_color_matches_theme(self):
        metas = [m for m in tags(page(self.pub, "/"), "meta") if m.get("name") == "theme-color"]
        self.assertEqual(len(metas), 1)
        self.assertEqual(metas[0].get("content"), "#fdfdfb")

    def test_page_transitions_off_with_reduced_motion(self):
        css = next((self.pub / "css").glob("*.css")).read_text(encoding="utf-8")
        self.assertRegex(css, r"@view-transition\s*\{\s*navigation:\s*auto")
        reduced = css[css.rindex("prefers-reduced-motion"):]
        self.assertRegex(reduced, r"@view-transition\s*\{\s*navigation:\s*none")
        self.assertIn("::view-transition-group(*)", reduced)

    def test_assets_small(self):
        size = sum(p.stat().st_size for p in self.pub.rglob("*") if p.suffix in (".css", ".js"))
        self.assertLess(size, 45_000)

    def test_reveal_hidden_only_with_js(self):
        css = next((self.pub / "css").glob("*.css")).read_text(encoding="utf-8")
        self.assertIn(".js .reveal", css)
        self.assertNotRegex(css, r"(^|[},])\.reveal\{[^}]*opacity:0")

    def test_reduced_motion_shows_reveals(self):
        css = next((self.pub / "css").glob("*.css")).read_text(encoding="utf-8")
        reduced = css[css.rindex("prefers-reduced-motion"):]
        self.assertRegex(reduced, r"\.js \.reveal:not\(\.in\)\{[^}]*opacity:1")

    def _css(self):
        return next((self.pub / "css").glob("*.css")).read_text(encoding="utf-8")

    def test_card_hover_not_blocked_by_reveal(self):
        # Revealed cards must get their own hover lift back: hidden state only on :not(.in),
        # and site.js drops the reveal classes once the fade-in has finished.
        self.assertIn(".js .reveal:not(.in){", self._css())
        src = (REPO / "assets/js/site.js").read_text(encoding="utf-8")
        self.assertIn("transitionend", src)
        self.assertIn('classList.remove("reveal", "in")', src)

    def test_site_ready_set_only_after_reveals_handled(self):
        src = (REPO / "assets/js/site.js").read_text(encoding="utf-8")
        self.assertGreater(src.index("window.siteReady = true"), src.index("reveals.forEach"))

    def test_hero_loop_single_and_capped(self):
        src = (REPO / "assets/js/site.js").read_text(encoding="utf-8")
        self.assertIn("cancelAnimationFrame(rafId)", src)
        self.assertIn("entries[entries.length - 1]", src)
        self.assertIn("FRAME_MS", src)

    def test_header_keeps_height_on_scroll(self):
        css = self._css()
        self.assertNotIn(".scrolled .header-inner", css)

    def test_color_mix_has_fallback(self):
        css = self._css()
        # Browsers without color-mix() drop that declaration; an earlier plain one must remain.
        for sel in (".site-header{", ".hero::after{"):
            rule = css[css.index(sel):css.index("}", css.index(sel))]
            backgrounds = re.findall(r"background:([^;]*)", rule)
            self.assertGreaterEqual(len(backgrounds), 2, sel)
            self.assertNotIn("color-mix", backgrounds[0], sel)

    def test_no_js_dark_primary_button_readable(self):
        css = self._css()
        block = css[css.index("@media(prefers-color-scheme:dark)"):]
        block = block[:block.index("}}") + 2]
        self.assertIn(".btn-primary", block)

    def test_print_shows_everything(self):
        css = self._css()
        self.assertIn("@media print", css)
        pr = css[css.index("@media print"):]
        self.assertRegex(pr, r"\.js \.reveal:not\(\.in\)\{[^}]*opacity:1")
        self.assertRegex(pr, r"\.gradient-text\{[^}]*color:var\(--fg\)")

    def test_timeline_line_meets_dots(self):
        # The line is drawn per role, from its dot's centre to the next dot's centre;
        # one long line under the whole list drifted off the dots and ran past the last one.
        css = self._css()
        self.assertNotIn(".timeline::before", css)
        self.assertIn(".timeline>li::after", css)
        self.assertIn("--tl-c:14px", css)
        # After the last dot the line fades out instead of stopping dead.
        tail = re.findall(r"\.timeline>li:last-child::after\{([^}]*)\}", css)
        self.assertEqual(len(tail), 2, "one tail rule for each layout")
        for rule in tail:
            self.assertIn("transparent)", rule)

    def test_timeline_draws_line_then_roles(self):
        # The timeline is revealed as a whole: the line draws through the dots and each role floats up
        # as the line reaches it, rather than each role fading in with its own piece of line.
        h = page(self.pub, "/")
        tl = re.search(r'<ol class="?timeline"?>(.*?)</ol>', h, re.S).group(1)
        self.assertNotIn("reveal", tl)
        self.assertEqual(re.findall(r'style="?--i:(\d+)', tl), ["0", "1", "2", "3"])
        css = self._css()
        # The line draws by clip-path to an explicit inset(0): "none" cannot be animated to.
        self.assertRegex(css, r"\.js \.timeline>li::after\{clip-path:inset\(0\)")
        self.assertIn(".js .timeline:not(.in)>li::after{clip-path:inset(0 0 100% 0)}", css)
        self.assertIn(".js .timeline:not(.in)>li::after{clip-path:inset(0 100% 0 0)}", css)
        # Reduced motion and print show the whole timeline at once.
        for block in (css[css.rindex("prefers-reduced-motion"):], css[css.index("@media print"):]):
            self.assertRegex(block, r"\.js \.timeline:not\(\.in\)>li::after\{clip-path:inset\(0\)\}")
            self.assertRegex(block, r"\.js \.timeline:not\(\.in\)>li>\*\{opacity:1")
        src = (REPO / "assets/js/site.js").read_text(encoding="utf-8")
        self.assertIn("timelines.forEach(draw)", src)

    def test_head_marks_js(self):
        self.assertIn('classList.add("js")', page(self.pub, "/"))

    def test_reveals_show_if_script_never_runs(self):
        # If site.js is blocked or fails to load, the head script drops html.js so nothing stays hidden.
        h = page(self.pub, "/")
        self.assertRegex(h, r'setTimeout\(function\(\)\{window\.siteReady\|\|document\.documentElement\.classList\.remove\("js"\)\},3e3\)')
        js = next((self.pub / "js").glob("*.js")).read_text(encoding="utf-8")
        self.assertIn("window.siteReady=!0", js)

    def test_full_width_shell(self):
        h = page(self.pub, "/")
        self.assertNotIn('class=wrap', h)
        self.assertTrue(any("container" in t.get("class", "").split() for t in tags(h, "div")))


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

    def test_no_todo_chips_left_on_home(self):
        t = text(page(self.pub, "/"))
        for gone in ("TODO: photo", "TODO: email", "TODO: confirm degree name", "TODO: CV", "TODO: other profiles"):
            self.assertNotIn(gone, t)

    def test_linkedin_link(self):
        links = [a for a in tags(page(self.pub, "/"), "a")
                 if a.get("href") == "https://www.linkedin.com/in/linze-lyu-92a405378"]
        self.assertTrue(links)

    def test_degree_from_resume(self):
        t = text(page(self.pub, "/"))
        self.assertIn("B.S. in Mathematics, New York University", t)
        self.assertIn("Expected May 2028", t)

    def test_real_email_obfuscated(self):
        h = page(self.pub, "/")
        self.assertIn("lyulinze [at] gmail [dot] com", text(h))
        self.assertNotIn("lyulinze@gmail.com", h)

    def test_private_resume_details_absent(self):
        for r in ROUTES:
            t = text(page(self.pub, r))
            self.assertNotRegex(t, r"\(?646\)?[ -]?526|2108|GPA|3\.84", r)

    def test_real_cv_linked(self):
        h = page(self.pub, "/")
        self.assertTrue(any(a.get("href") == "/cv.pdf" for a in tags(h, "a")))
        self.assertTrue((self.pub / "cv.pdf").read_bytes().startswith(b"%PDF"))

    def test_home_hero(self):
        h = page(self.pub, "/")
        hero = re.search(r'<section class="?hero"?[^>]*>(.*?)</section>', h, re.S).group(1)
        canvases = tags(h, "canvas")
        self.assertEqual(len(canvases), 1)
        self.assertIn("hero-canvas", canvases[0].get("class", ""))
        self.assertEqual(canvases[0].get("aria-hidden"), "true")
        self.assertEqual(text(re.search(r"<h1[^>]*>(.*?)</h1>", hero, re.S).group(1)).strip(), "Linze Lyu")
        hrefs = {a.get("href") for a in tags(hero, "a")}
        self.assertTrue({"/research/", "/projects/", "/cv.pdf"} <= hrefs, hrefs)

    def test_home_bands(self):
        t = text(page(self.pub, "/"))
        for s in ("Dynamical systems and chaos", "Peer Tutor", "IT Support Specialist Assistant",
                  "Interests", "Photography", "Teaching & Work"):
            self.assertIn(s, t)

    def test_no_photography_band_on_home(self):
        h = page(self.pub, "/")
        self.assertNotIn("photo-strip", h)
        self.assertEqual([h2 for h2 in re.findall(r"<h2[^>]*>(.*?)</h2>", h) if "Photography" in h2], [])
        self.assertNotIn("/interests/photography/", {a.get("href") for a in tags(h, "a")})

    def test_languages_not_shown(self):
        self.assertNotIn("Chinese", text(page(self.pub, "/")))



class HomeNoCvTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(remove=["static/cv.pdf"])

    def test_cv_nav_chip_without_file(self):
        nav = re.findall(r"<nav[^>]*>(.*?)</nav>", page(self.pub, "/"), re.S)[0]
        self.assertIn("TODO: CV (PDF)", text(nav))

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
        self.assertEqual(inner_text(h, "p", "links"), "GitHub · lyulinze [at] gmail [dot] com · CV · LinkedIn")
        self.assertNotIn("TODO", text(h))


# ---------------------------------------------------------------- Task 3: data pages
class DataPagesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site()

    def test_projects_all_present_in_order(self):
        t = text(page(self.pub, "/projects/"))
        idx = [t.index(s) for s in ("Village Water-Quality Assessment", "Water Environment Monitoring",
                                    "Userscripts")]
        self.assertEqual(idx, sorted(idx))
        self.assertIn("Longjiao Village", t)
        self.assertIn("lake ecology", t)
        for gone in ("Counter-Mapping", "Red Hill", "Arknights", "TODO", "Other code", "Lean"):
            self.assertNotIn(gone, t)

    def test_water_project_links(self):
        hrefs = {a.get("href") for a in tags(page(self.pub, "/projects/"), "a")}
        self.assertIn("https://chinaglobaldialogue.com/2022/09/19/environment-guiyang/", hrefs)
        self.assertIn("https://doi.org/10.1016/j.envres.2023.116898", hrefs)

    def test_userscripts_link(self):
        self.assertTrue(any(a.get("href") == "https://github.com/StrelitziaLL/userscripts"
                            for a in tags(page(self.pub, "/projects/"), "a")))

    def test_no_project_list_on_home(self):
        t = text(page(self.pub, "/"))
        for s in ("Selected projects", "All projects", "Village Water-Quality", "Water Environment Monitoring",
                  "Userscripts", "Arknights"):
            self.assertNotIn(s, t)

    def test_coursework_and_no_grades(self):
        h = page(self.pub, "/coursework/")
        # Official descriptions are quoted text ("A first course ..."); check the rest of the page.
        t = text(re.sub(r'<div class="?course-detail"?>.*?</div>', "", h, flags=re.S))
        for s in ("MA-UY 4614", "Applied Analysis", "Lai-Sang Young", "CS-UY 1114",
                  "Fall 2024", "MA-UY 1044", "MA-UY 3014", "MA-UY 4444", "PH-UY 1013",
                  "STS-UY 2144",
                  "Advanced Seminar in Science and Technology", "Topic: Technology and Environmental Justice",
                  "Partial Differential Equations", "Theory of Probability", "Introduction to Mathematical Modeling"):
            self.assertIn(s, t)
        self.assertNotRegex(t, r"\b(GPA|grade:|[ABCDF][+-]?\s*\()")
        self.assertNotRegex(t, r"\s(TR|[AB][+-]?)\s")
        self.assertNotIn("environmental justice and ethics", t)
        self.assertNotIn("Applied Partial Differential Equations", t)
        for not_taken in ("Object-Oriented Programming", "Machine Learning", "TODO: course code",
                          "Planned", "Numerical Analysis", "CS-UY 1134"):
            self.assertNotIn(not_taken, t)

    def test_pde_notes_linked(self):
        h = page(self.pub, "/coursework/")
        self.assertIn("notes/ma-uy-4414-pde-lecture-notes.pdf", [a.get("href", "").lstrip("/") for a in tags(h, "a")])
        self.assertTrue((self.pub / "notes" / "ma-uy-4414-pde-lecture-notes.pdf").is_file())
        self.assertIn("feel free to use them for reference", text(h).lower())

    def test_course_descriptions(self):
        h = page(self.pub, "/coursework/")
        self.assertEqual(len(re.findall(r"<details", h)), 24)  # every course
        details = " ".join(re.findall(r'<div class="?course-detail"?>.*?</div>', h, re.S))
        for s in ("Fourier series and other orthogonal systems", "4 credits", "3 + 1 credits", "NYU Bulletin"):
            self.assertIn(s, text(details))
        # Prerequisite and enrollment notes are left on the Bulletin.
        for s in ("Prerequisite", "Restricted to", "Not open to", "grade", "ABET", "Albert"):
            self.assertNotIn(s, text(details))

    def test_teaching(self):
        t = text(page(self.pub, "/teaching/"))
        for s in ("Teaching & Work", "Peer Tutor", "Knack", "Spring 2027", "TOEFL", "ZhiLu",
                  "IT Support Specialist Assistant", "October 2025", "Discrete Mathematics"):
            self.assertIn(s, t)
        self.assertNotIn("TODO: other roles", t)
        self.assertNotIn("TODO: confirm course titles", t)

    def test_projects_cards(self):
        h = page(self.pub, "/projects/")
        self.assertIn("project-cards", h)
        self.assertEqual(len(re.findall(r'<li class="?card', h)), 3)

    def test_coursework_cards(self):
        h = page(self.pub, "/coursework/")
        self.assertEqual(len(re.findall(r'<section class="?card', h)), 6)

    def test_coursework_by_term(self):
        # One card per term, newest first, then exam credit; nothing else from the transcript.
        h = page(self.pub, "/coursework/")
        self.assertEqual([text(x) for x in re.findall(r"<h2>(.*?)</h2>", h)],
                         ["Fall 2026", "Spring 2026", "Fall 2025", "Spring 2025", "Fall 2024",
                          "Credit by exam (IB Higher Level)"])
        t = text(h)
        for s in ("GPA", "Credit Enrolled", "Credits Earned", "Academic Standing", "Good Academic",
                  "Sophomore", "Junior", "Freshman", "Examination Hour", "EX-UY", "Tandon Schl"):
            self.assertNotIn(s, t)

    def test_teaching_timeline(self):
        h = page(self.pub, "/teaching/")
        tl = re.search(r'<ol class="?timeline"?>(.*?)</ol>', h, re.S).group(1)
        self.assertEqual(len(re.findall(r"<li\b", tl)), 4)
        self.assertEqual(len(re.findall(r"<h2 class=\"?tl-title", tl)), 4)

    def test_inner_pages_have_page_hero(self):
        for r in ("/research/", "/projects/", "/coursework/", "/teaching/", "/interests/",
                  "/interests/photography/"):
            hero = re.search(r'<header class="?page-hero"?>(.*?)</header>', page(self.pub, r), re.S)
            self.assertIsNotNone(hero, r)
            self.assertIn("<h1", hero.group(1), r)

    def test_one_h1_each(self):
        for r in ("/projects/", "/coursework/", "/teaching/"):
            self.assertEqual(len(tags(page(self.pub, r), "h1")), 1, r)


class MinimalEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(extra_files={
            "data/projects.yaml": '- title: "Only a title"\n  status: "maintained"\n',
            "data/teaching.yaml": '- role: "Only a role"\n',
            "data/coursework.yaml": '- group: "Only a group"\n  courses:\n    - title: "Only a course"\n',
        })

    def test_minimal_entries_render_clean(self):
        for r in ("/", "/projects/", "/teaching/", "/coursework/"):
            h = page(self.pub, r)
            for bad in ("<ul></ul>", "·  ·", " · </", "<p></p>", "<span class=meta></span>"):
                self.assertNotIn(bad, h, f"{bad!r} on {r}")
            self.assertNotRegex(text(h), r"(^|\s)·(\s*·|\s*$)|\(\s*\)|,\s*,", r)


NOTES_YAML = """\
- group: "With notes"
  courses:
    - code: "MA-UY 4414"
      title: "Applied PDE"
      notes:
        - label: "Lecture notes"
          file: "notes/pde-notes.pdf"
        - label: "Problem sets on GitHub"
          url: "https://github.com/StrelitziaLL/example"
    - code: "MA-UY 1044"
      title: "Linear Algebra"
"""


class CourseNotesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(extra_files={
            "data/coursework.yaml": NOTES_YAML,
            "static/notes/pde-notes.pdf": b"%PDF-1.4\n%%EOF\n",
        })
        cls.html = page(cls.pub, "/coursework/")

    def test_file_note_linked_and_published(self):
        links = [a for a in tags(self.html, "a") if a.get("href", "").endswith("notes/pde-notes.pdf")]
        self.assertEqual(len(links), 1)
        self.assertTrue((self.pub / "notes" / "pde-notes.pdf").is_file())
        self.assertIn("Lecture notes", text(self.html))
        self.assertIn("PDF", text(self.html))

    def test_url_note_linked(self):
        self.assertIn("https://github.com/StrelitziaLL/example",
                      [a.get("href") for a in tags(self.html, "a")])

    def test_intro_shown_when_notes_exist(self):
        self.assertIn("feel free to use them for reference", text(self.html).lower())

    def test_course_without_notes_has_no_links(self):
        li = re.search(r"<li>(?:(?!</li>).)*Linear Algebra.*?</li>", self.html, re.S).group(0)
        self.assertNotIn("notes-link", li)

    def test_missing_file_stops_build(self):
        with self.assertRaises(AssertionError) as cm:
            build_site(extra_files={"data/coursework.yaml": NOTES_YAML})
        self.assertIn("notes/pde-notes.pdf", str(cm.exception))


DESC_YAML = """\
- group: "Described"
  courses:
    - code: "MA-UY 4414"
      title: "Applied PDE"
      description: |-
        First paragraph about PDEs.

        Second paragraph.
      notes:
        - label: "Lecture notes"
          url: "https://example.org/notes"
    - code: "MA-UY 1044"
      title: "Linear Algebra"
      description: "Vectors and matrices."
      source: "https://example.org/la"
    - code: "MA-UY 2314"
      title: "Discrete Mathematics"
"""


class CourseDescriptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = page(build_site(extra_files={"data/coursework.yaml": DESC_YAML}), "/coursework/")

    def _li(self, title):
        return re.search(r"<li>(?:(?!</li>).)*?" + title + r".*?</li>", self.html, re.S).group(0)

    def test_description_is_expandable(self):
        li = self._li("Applied PDE")
        d = re.search(r"<details[^>]*>(.*?)</details>", li, re.S).group(1)
        summary = re.search(r"<summary>(.*?)</summary>", d, re.S).group(1)
        self.assertIn("MA-UY 4414", text(summary))
        self.assertIn("Applied PDE", text(summary))
        self.assertEqual(len(tags(d, "p")), 3)  # two paragraphs + source line
        self.assertIn("Second paragraph.", text(d))

    def test_default_source_is_bulletin_search(self):
        li = self._li("Applied PDE")
        self.assertIn("https://bulletins.nyu.edu/search/?P=MA-UY+4414", [a.get("href") for a in tags(li, "a")])
        self.assertIn("NYU Bulletin", text(li))

    def test_custom_source(self):
        self.assertIn("https://example.org/la", [a.get("href") for a in tags(self._li("Linear Algebra"), "a")])

    def test_notes_stay_visible_outside_details(self):
        li = self._li("Applied PDE")
        after = li[li.index("</details>"):]
        self.assertIn("https://example.org/notes", after)

    def test_course_without_description_not_expandable(self):
        self.assertNotIn("<details", self._li("Discrete Mathematics"))


class NoNotesTests(unittest.TestCase):
    def test_no_intro_without_notes(self):
        pub = build_site(extra_files={"data/coursework.yaml": NOTES_YAML.split("      notes:")[0]})
        h = page(pub, "/coursework/")
        self.assertNotIn("feel free to use them for reference", text(h).lower())
        self.assertNotIn("notes-link", h)


class HideTodosDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(configs=["hide-todos.toml"])

    def test_todo_only_groups_hidden(self):
        t = text(page(self.pub, "/coursework/"))
        self.assertIn("Linear Algebra", t)
        self.assertIn("Fall 2026", t)
        self.assertNotIn("TODO", t)

    def test_no_todo_text_on_data_pages(self):
        for r in ("/projects/", "/teaching/"):
            self.assertNotIn("TODO", text(page(self.pub, r)), r)


# ---------------------------------------------------------------- Task 4: research + math
class MathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(drafts=True)

    def test_math_rendered(self):
        h = page(self.pub, "/math-test/")
        self.assertGreaterEqual(h.count("<math"), 2)
        self.assertTrue(any(m.get("display") == "block" for m in tags(h, "math")))
        body = text(h)
        self.assertNotIn("x^2", body)
        self.assertNotIn("\\frac", body)

    def test_escaped_dollar_literal(self):
        self.assertIn("costs $5 and $10", text(page(self.pub, "/math-test/")))

    def test_research_content(self):
        h = page(self.pub, "/research/")
        t = text(h)
        for s in ("Dynamical systems and chaos", "Mathematical theory of large models", "Hirsch",
                  "PhD in mathematics, applied math direction"):
            self.assertIn(s, t)
        self.assertNotRegex(t.lower(), r"mentor|supervis|advis(or|ed by)")
        self.assertEqual(len(tags(h, "h1")), 1)
        self.assertIn("<em>Nonlinear Dynamics and Chaos</em>", h)

    def test_interests_rendered_as_cards(self):
        h = page(self.pub, "/research/")
        cards = re.findall(r'<li class="?card"?>(.*?)</li>', h, re.S)
        self.assertEqual([text(c).strip() for c in cards],
                         ["Dynamical systems and chaos", "Mathematical theory of large models / LLMs",
                          "Partial differential equations"])
        t = text(re.search(r"<article[^>]*>(.*?)</article>", h, re.S).group(1))
        self.assertLess(t.index("Long-term goal"), t.index("Dynamical systems and chaos"))
        self.assertLess(t.index("Dynamical systems and chaos"), t.index("Current self-study"))

    def test_research_has_section_sidebar(self):
        h = page(self.pub, "/research/")
        toc = re.search(r'<aside class="?toc[^>]*>(.*?)</aside>', h, re.S).group(1)
        self.assertEqual([text(a).strip() for a in re.findall(r"<a[^>]*>(.*?)</a>", toc, re.S)],
                         ["Long-term goal", "Research interests", "Current self-study", "Earlier research experience"])

    def test_earlier_research_experience(self):
        h = page(self.pub, "/research/")
        t = text(h)
        for s in ("Earlier research experience", "Nanjing Forestry University", "China Global Dialogue"):
            self.assertIn(s, t)
        hrefs = {a.get("href") for a in tags(h, "a")}
        self.assertIn("https://doi.org/10.1016/j.envres.2023.116898", hrefs)
        self.assertIn("https://chinaglobaldialogue.com/2022/09/19/environment-guiyang/", hrefs)


class ProductionBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site()

    def test_math_test_not_in_production(self):
        self.assertFalse((self.pub / "math-test").exists())


# ---------------------------------------------------------------- Task 5: photography
FIXTURE_PHOTO = (FIXTURES / "photo-exif.jpg").read_bytes()
SECRET = b"SECRET-EXIF-MARKER-1234"
# The site's own photos; fixture-based gallery tests remove them to start from an empty folder.
REAL_PHOTOS = sorted(p.relative_to(REPO).as_posix() for p in (REPO / "content" / "photography").iterdir()
                     if p.suffix.lower() in (".jpg", ".jpeg", ".png"))


def gallery_imgs(html):
    return [t for t in tags(html, "img") if "srcset" in t]


class GalleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert SECRET in FIXTURE_PHOTO
        cls.pub = build_site(remove=REAL_PHOTOS, extra_files={
            "content/photography/01-fixture.jpg": FIXTURE_PHOTO,
            "assets/images/profile.jpg": FIXTURE_PHOTO,
        })

    def test_no_originals_or_metadata_published(self):
        self.assertEqual([p for p in self.pub.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")], [])
        for p in self.pub.rglob("*"):
            if p.is_file():
                self.assertNotIn(SECRET, p.read_bytes(), p)

    def test_orientation_applied(self):
        img = gallery_imgs(page(self.pub, "/interests/photography/"))[0]
        self.assertGreater(int(img["height"]), int(img["width"]))  # Orientation 6 -> portrait

    def test_lazy_and_sized(self):
        img = gallery_imgs(page(self.pub, "/interests/photography/"))[0]
        self.assertEqual(img["loading"], "lazy")
        self.assertIn("width", img)
        self.assertIn(".webp", img["srcset"])
        self.assertGreaterEqual(img["srcset"].count(".webp"), 2)

    def test_thumbnail_links(self):
        h = page(self.pub, "/interests/photography/")
        self.assertTrue(any(a.get("href", "").endswith(".webp") for a in tags(h, "a")))
        self.assertIn("TODO: alt text", text(h))

    def test_interests_cards_have_no_photo(self):
        self.assertEqual(tags(page(self.pub, "/interests/"), "img"), [])

    def test_profile_photo_processed(self):
        imgs = [t for t in tags(page(self.pub, "/"), "img") if "profile" in t.get("class", "")]
        self.assertEqual(len(imgs), 1)
        self.assertTrue(imgs[0]["src"].endswith(".webp"))
        self.assertNotEqual(imgs[0].get("loading"), "lazy")
        self.assertNotIn("TODO: photo", text(page(self.pub, "/")))


def webp_size(data):
    """(width, height) of a WebP file, from its header."""
    kind = data[12:16]
    if kind == b"VP8 ":
        return (int.from_bytes(data[26:28], "little") & 0x3FFF, int.from_bytes(data[28:30], "little") & 0x3FFF)
    if kind == b"VP8L":
        bits = int.from_bytes(data[21:25], "little")
        return ((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
    if kind == b"VP8X":
        return (int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1)
    raise ValueError(kind)


class RealProfilePhotoTests(unittest.TestCase):
    """The profile photo actually in assets/images/."""
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site()

    def test_profile_shown_whole_and_not_upscaled(self):
        imgs = [t for t in tags(page(self.pub, "/"), "img") if "profile" in t.get("class", "")]
        self.assertEqual(len(imgs), 1)
        self.assertEqual(imgs[0].get("alt"), "Linze Lyu")
        w, h = webp_size((self.pub / imgs[0]["src"].lstrip("/")).read_bytes())
        self.assertEqual((w, h), (295, 413))  # the whole source photo: not cropped, not stretched
        self.assertEqual(imgs[0].get("width"), "260")
        self.assertEqual(imgs[0].get("height"), str(round(260 * 413 / 295)))
        self.assertNotIn("TODO: photo", text(page(self.pub, "/")))

    def test_original_photo_not_published(self):
        self.assertEqual(list(self.pub.rglob("profile.jpg")), [])


class GalleryCaptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(remove=REAL_PHOTOS, extra_files={
            "content/photography/01-fixture.jpg": FIXTURE_PHOTO,
            "content/photography/index.md": (
                '---\ntitle: "Photography"\nlayout: "gallery"\nurl: "/interests/photography/"\nbuild:\n  publishResources: false\n'
                'resources:\n  - src: "01-fixture.jpg"\n    title: "Test caption"\n'
                '    params:\n      alt: "Test alt text"\n---\n'),
        })

    def test_alt_and_caption_from_front_matter(self):
        h = page(self.pub, "/interests/photography/")
        self.assertEqual(gallery_imgs(h)[0]["alt"], "Test alt text")
        self.assertIn("Test caption", text(h))
        self.assertNotIn("TODO: alt text", text(h))


class EmptyGalleryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(remove=REAL_PHOTOS)

    def test_placeholder_when_empty(self):
        h = page(self.pub, "/interests/photography/")
        self.assertIn("TODO: photos", text(h))
        self.assertIn("Sony A7 II", text(h))
        self.assertEqual(len(tags(h, "h1")), 1)

    def test_no_interests_cover_without_photos(self):
        self.assertEqual(tags(page(self.pub, "/interests/"), "img"), [])


class RealGalleryTests(unittest.TestCase):
    """The photos actually in content/photography/."""

    @classmethod
    def setUpClass(cls):
        cls.pub = build_site()

    def test_every_photo_has_alt_and_caption(self):
        h = page(self.pub, "/interests/photography/")
        imgs = gallery_imgs(h)
        self.assertEqual(len(imgs), len(REAL_PHOTOS))
        self.assertTrue(all(i.get("alt") for i in imgs))
        self.assertNotIn("TODO: alt text", text(h))
        self.assertNotIn("TODO: photos", text(h))
        self.assertEqual(text(h).count("Lake Minnewaska, NY"), 3)


# ---------------------------------------------------------------- Interests section
class InterestsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site()

    def test_interests_page_lists_photography(self):
        h = page(self.pub, "/interests/")
        self.assertEqual(text(re.search(r"<h1[^>]*>(.*?)</h1>", h, re.S).group(1)).strip(), "Interests")
        cards = re.search(r'<ul class="?cards[^>]*>(.*?)</ul>', h, re.S).group(1)
        self.assertIn("/interests/photography/", {a.get("href") for a in tags(cards, "a")})
        self.assertIn("Photography", text(cards))
        self.assertIn("Sony A7 II", text(cards))

    def test_interests_page_lists_anime_light_novels_and_games_in_order(self):
        h = page(self.pub, "/interests/")
        cards = re.search(r'<ul class="?cards[^>]*>(.*?)</ul>', h, re.S).group(1)
        hrefs = [a.get("href") for a in tags(cards, "a")]
        self.assertEqual(hrefs, ["/interests/photography/", "/interests/anime/", "/interests/light-novels/",
                                 "/interests/games/"])
        for s in ("Anime", "Japanese Light Novels", "Games"):
            self.assertIn(s, text(cards))
        self.assertIn("I’ve", text(cards))
        self.assertNotIn("&amp;rsquo;", cards)
        self.assertNotIn("&rsquo;", text(cards))

    def test_new_interest_pages_link_back(self):
        for route in ("/interests/anime/", "/interests/light-novels/", "/interests/games/"):
            hero = re.search(r'<header class="?page-hero"?>(.*?)</header>', page(self.pub, route), re.S).group(1)
            self.assertIn("/interests/", {a.get("href") for a in tags(hero, "a")}, route)

    def test_home_interests_card_lists_all(self):
        t = text(page(self.pub, "/"))
        for s in ("Photography", "Anime", "Japanese Light Novels", "Games"):
            self.assertIn(s, t)

    def test_old_photography_url_redirects(self):
        old = (self.pub / "photography" / "index.html").read_text(encoding="utf-8")
        self.assertIn("refresh", old)
        self.assertIn("/interests/photography/", old)

    def test_photography_links_back_to_interests(self):
        hero = re.search(r'<header class="?page-hero"?>(.*?)</header>',
                         page(self.pub, "/interests/photography/"), re.S).group(1)
        self.assertIn("/interests/", {a.get("href") for a in tags(hero, "a")})

    def test_nav_marks_interests_inside_section(self):
        for route in ("/interests/", "/interests/photography/", "/interests/anime/", "/interests/light-novels/",
                      "/interests/games/"):
            nav = re.findall(r"<nav[^>]*>(.*?)</nav>", page(self.pub, route), re.S)[0]
            current = [a for a in tags(nav, "a") if "aria-current" in a]
            self.assertEqual([a.get("href") for a in current], ["/interests/"], route)

    def test_home_interests_card(self):
        h = page(self.pub, "/")
        self.assertIn("/interests/", {a.get("href") for a in tags(h, "a")})
        self.assertNotIn('href="/photography/"', h)
        self.assertNotIn("href=/photography/", h)


# ---------------------------------------------------------------- Anime (Bangumi)
sys.path.insert(0, str(REPO / "scripts"))
import fetch_bangumi  # noqa: E402

ANIME_ROUTE = "/interests/anime/"


def bangumi_json(anime, user="fixture_user", light_novels=(), games=()):
    import json
    return json.dumps({"user": user, "fetched": "2026-12-19", "anime": anime,
                       "light_novels": list(light_novels), "games": list(games)}, ensure_ascii=False)


FIXTURE_ANIME = [
    {"id": 400602, "name": "葬送のフリーレン", "name_cn": "葬送的芙莉莲", "name_en": "Frieren: Beyond Journey's End",
     "aired": "2023-09-29", "eps": 28,
     "rating": 10, "watched": "2026-11-02", "cover": "bangumi/400602.jpg"},
    {"id": 1, "name": "ある映画", "name_cn": "ある映画", "name_en": "", "aired": "", "eps": 1,
     "rating": 0, "watched": "2026-03-01", "cover": ""},
    {"id": 2, "name": "Old Film", "name_cn": "", "name_en": "old film", "aired": "2005-04-01", "eps": 0,
     "rating": 7, "watched": "2024-08-15", "cover": ""},
]


class AnimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(configs=["bangumi.toml"], extra_files={
            "data/bangumi.json": bangumi_json(FIXTURE_ANIME),
            "assets/bangumi/400602.jpg": FIXTURE_PHOTO,
        })
        cls.html = page(cls.pub, ANIME_ROUTE)

    def test_grouped_by_year_aired_newest_first(self):
        years = [text(h) for h in re.findall(r"<h2[^>]*>(.*?)</h2>", self.html, re.S)]
        self.assertEqual(years, ["2023 1", "2005 1", "Year unknown 1"])  # by year aired
        t = text(self.html)
        self.assertLess(t.index("葬送のフリーレン"), t.index("Old Film"))
        self.assertLess(t.index("Old Film"), t.index("ある映画"))
        self.assertNotRegex(self.html, r'lang="?ja"?>Old Film')

    def test_links_to_bangumi(self):
        hrefs = [a.get("href") for a in tags(self.html, "a")]
        for i in (400602, 1, 2):
            self.assertIn(f"https://bgm.tv/subject/{i}", hrefs)
        self.assertIn("https://bgm.tv/anime/list/fixture_user/collect", hrefs)

    def test_details(self):
        t = text(self.html)
        self.assertIn("3 watched", t)
        self.assertIn("updated December 19, 2026", t)
        self.assertIn("Frieren: Beyond Journey's End", t)  # English title under the original
        self.assertNotIn("葬送的芙莉莲", t)                   # ...in place of the Chinese one
        self.assertEqual(t.count("ある映画"), 1)              # no English title: nothing under it
        self.assertNotIn("old film", t)                       # same as the original (any case): not repeated
        alts = re.findall(r'<p class="?poster-alt"?[^>]*>(.*?)</p>', self.html, re.S)
        self.assertEqual([text(a) for a in alts], ["Frieren: Beyond Journey's End"])
        self.assertNotIn("zh-Hans", self.html)
        self.assertIn("28 eps · ★ 10", t)
        self.assertIn("1 ep", t)
        self.assertNotIn("1 eps", t)
        self.assertIn("Old Film ★ 7", t)
        for meta in re.findall(r'<p class="?meta"?>(.*?)</p>', self.html, re.S):  # no dangling separators
            self.assertNotRegex(text(meta), r"^·|·$|·\s*·", meta)

    def test_cover_reencoded_and_placeholders(self):
        covers = [i for i in tags(self.html, "img") if "poster-cover" in i.get("class", "")]
        self.assertEqual(len(covers), 1)
        self.assertTrue(covers[0]["src"].endswith(".webp"))
        self.assertEqual(len(re.findall(r'<div class="?poster-cover', self.html)), 2)  # no cover: blank tile
        published = [p for p in self.pub.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg")]
        self.assertEqual(published, [])
        for p in self.pub.rglob("*"):
            if p.is_file():
                self.assertNotIn(SECRET, p.read_bytes(), p)

    def test_japanese_titles_marked(self):
        langs = {text(m.group(2)): m.group(1) for m in
                 re.finditer(r'<a class="?card-link"?[^>]*?(?: lang="?([\w-]+)"?)?>(.*?)</a>', self.html)}
        self.assertEqual(langs["葬送のフリーレン"], "ja")

    def test_one_h1_and_back_link(self):
        self.assertEqual(len(tags(self.html, "h1")), 1)
        self.assertIn("/interests/", {a.get("href") for a in tags(self.html, "a")})


class AnimeEmptyStatesTests(unittest.TestCase):
    def test_todo_without_username(self):
        self.assertIn("TODO: Bangumi username", text(page(build_site(configs=["no-bangumi.toml"]), ANIME_ROUTE)))

    def test_site_has_bangumi_user(self):
        self.assertTrue(fetch_bangumi.configured_user())

    def test_todo_when_list_not_fetched(self):
        self.assertIn("TODO: anime list", text(page(build_site(configs=["bangumi.toml"]), ANIME_ROUTE)))

    def test_list_of_another_user_not_shown(self):
        pub = build_site(configs=["bangumi.toml"], extra_files={
            "data/bangumi.json": bangumi_json(FIXTURE_ANIME, user="someone_else")})
        t = text(page(pub, ANIME_ROUTE))
        self.assertIn("TODO: anime list", t)
        self.assertNotIn("葬送", t)

    def test_hidden_todos_leave_intro_only(self):
        pub = build_site(configs=["bangumi.toml", "hide-todos.toml"])
        h = page(pub, ANIME_ROUTE)
        self.assertNotIn("TODO", text(h))
        self.assertIn("series and films", text(h))
        self.assertNotRegex(h, r"<p>\s*</p>")

    def test_empty_list(self):
        pub = build_site(configs=["bangumi.toml"], extra_files={"data/bangumi.json": bangumi_json([])})
        self.assertIn("Nothing marked as watched yet.", text(page(pub, ANIME_ROUTE)))

    def test_real_fetched_data_never_reaches_test_builds(self):
        import sitebuild
        self.assertIn(REPO / "data" / "bangumi.json", sitebuild._EXCLUDE_PATHS)
        self.assertIn(REPO / "assets" / "bangumi", sitebuild._EXCLUDE_PATHS)

    def test_fetched_files_not_committed(self):
        ignore = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("data/bangumi.json", ignore)
        self.assertIn("assets/bangumi/", ignore)


LN_ROUTE = "/interests/light-novels/"
FIXTURE_NOVELS = [
    {"id": 102468, "name": "青春ブタ野郎シリーズ", "name_cn": "青春猪头少年系列",
     "name_en": "Rascal Does Not Dream series", "aired": "2014-04-10",
     "eps": 0, "vols": 15, "rating": 9, "watched": "2026-12-20", "cover": "bangumi/102468.jpg"},
    {"id": 289878, "name": "夏へのトンネル、さよならの出口", "name_cn": "通往夏天的隧道，再见的出口",
     "name_en": "The Tunnel to Summer, the Exit of Goodbyes", "aired": "2019-07-18", "eps": 0, "vols": 1, "rating": 0, "watched": "2026-12-20", "cover": ""},
]


class LightNovelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(configs=["bangumi.toml"], extra_files={
            "data/bangumi.json": bangumi_json(FIXTURE_ANIME, light_novels=FIXTURE_NOVELS),
            "assets/bangumi/102468.jpg": FIXTURE_PHOTO,
        })
        cls.html = page(cls.pub, LN_ROUTE)

    def test_listed_newest_first_without_year_groups(self):
        t = text(self.html)
        self.assertIn("2 read", t)
        self.assertLess(t.index("夏へのトンネル"), t.index("青春ブタ野郎シリーズ"))
        self.assertEqual(re.findall(r"<h2[^>]*>(.*?)</h2>", self.html, re.S), [])
        self.assertNotIn("葬送", t)  # anime stay on the Anime page

    def test_volumes_rating_and_links(self):
        t = text(self.html)
        self.assertIn("15 vols · ★ 9", t)
        self.assertIn("1 vol", t)
        self.assertNotIn("1 vols", t)
        self.assertNotIn(" eps", t)
        self.assertIn("Rascal Does Not Dream series", t)
        self.assertNotIn("青春猪头少年系列", t)
        hrefs = [a.get("href") for a in tags(self.html, "a")]
        self.assertIn("https://bgm.tv/subject/102468", hrefs)
        self.assertIn("https://bgm.tv/book/list/fixture_user/collect", hrefs)

    def test_cover_reencoded(self):
        covers = [i for i in tags(self.html, "img") if "poster-cover" in i.get("class", "")]
        self.assertEqual(len(covers), 1)
        self.assertTrue(covers[0]["src"].endswith(".webp"))

    def test_anime_page_unchanged(self):
        self.assertIn("3 watched", text(page(self.pub, ANIME_ROUTE)))

    def test_one_h1_and_back_link(self):
        self.assertEqual(len(tags(self.html, "h1")), 1)
        self.assertIn("/interests/", {a.get("href") for a in tags(self.html, "a")})


class LightNovelEmptyStatesTests(unittest.TestCase):
    def test_todo_when_not_fetched(self):
        self.assertIn("TODO: light novel list", text(page(build_site(configs=["bangumi.toml"]), LN_ROUTE)))

    def test_todo_when_data_has_no_light_novels_yet(self):
        import json
        old = json.dumps({"user": "fixture_user", "fetched": "2026-12-19", "anime": FIXTURE_ANIME})
        pub = build_site(configs=["bangumi.toml"], extra_files={"data/bangumi.json": old})
        self.assertIn("TODO: light novel list", text(page(pub, LN_ROUTE)))
        self.assertIn("3 watched", text(page(pub, ANIME_ROUTE)))

    def test_empty(self):
        pub = build_site(configs=["bangumi.toml"], extra_files={"data/bangumi.json": bangumi_json([])})
        self.assertIn("Nothing marked as read yet.", text(page(pub, LN_ROUTE)))


GAMES_ROUTE = "/interests/games/"
FIXTURE_GAMES = [
    {"id": 284100, "name": "ELDEN RING", "name_cn": "艾尔登法环", "name_en": "Elden Ring", "aired": "2022-02-25",
     "eps": 0, "vols": 0, "rating": 10, "watched": "2026-06-01", "cover": "bangumi/284100.jpg"},
    {"id": 12345, "name": "ある冒険", "name_cn": "某次冒险", "name_en": "An Adventure", "aired": "2017-03-03",
     "eps": 0, "vols": 0, "rating": 0, "watched": "2026-12-01", "cover": ""},
    {"id": 6789, "name": "Undated Game", "name_cn": "", "aired": "",
     "eps": 0, "vols": 0, "rating": 8, "watched": "2025-01-01", "cover": ""},
]


class GamesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site(configs=["bangumi.toml"], extra_files={
            "data/bangumi.json": bangumi_json(FIXTURE_ANIME, light_novels=FIXTURE_NOVELS, games=FIXTURE_GAMES),
            "assets/bangumi/284100.jpg": FIXTURE_PHOTO,
        })
        cls.html = page(cls.pub, GAMES_ROUTE)

    def test_listed_by_release_newest_first_without_year_groups(self):
        t = text(self.html)
        self.assertIn("3 played", t)
        self.assertLess(t.index("ELDEN RING"), t.index("ある冒険"))
        self.assertLess(t.index("ある冒険"), t.index("Undated Game"))
        self.assertEqual(re.findall(r"<h2[^>]*>(.*?)</h2>", self.html, re.S), [])
        self.assertNotIn("葬送", t)       # anime stay on the Anime page
        self.assertNotIn("青春ブタ", t)   # light novels stay on theirs

    def test_release_year_rating_and_links(self):
        t = text(self.html)
        self.assertIn("2022 · ★ 10", t)   # release year instead of an episode count
        self.assertIn("2017", t)
        self.assertIn("Undated Game ★ 8", t)
        self.assertNotRegex(t, r"\d+ (eps?|vols?)\b")
        self.assertIn("An Adventure", t)       # English title under the Japanese one
        self.assertNotIn("Elden Ring", t)      # ...but not when the original is already English
        self.assertNotIn("艾尔登法环", t)
        hrefs = [a.get("href") for a in tags(self.html, "a")]
        for i in (284100, 12345, 6789):
            self.assertIn(f"https://bgm.tv/subject/{i}", hrefs)
        self.assertIn("https://bgm.tv/game/list/fixture_user/collect", hrefs)
        for meta in re.findall(r'<p class="?meta"?>(.*?)</p>', self.html, re.S):  # no dangling separators
            self.assertNotRegex(text(meta), r"^·|·$|·\s*·", meta)

    def test_cover_reencoded(self):
        covers = [i for i in tags(self.html, "img") if "poster-cover" in i.get("class", "")]
        self.assertEqual(len(covers), 1)
        self.assertTrue(covers[0]["src"].endswith(".webp"))

    def test_other_pages_unchanged(self):
        self.assertIn("3 watched", text(page(self.pub, ANIME_ROUTE)))
        self.assertIn("2 read", text(page(self.pub, LN_ROUTE)))

    def test_one_h1_and_back_link(self):
        self.assertEqual(len(tags(self.html, "h1")), 1)
        self.assertIn("/interests/", {a.get("href") for a in tags(self.html, "a")})


class GamesEmptyStatesTests(unittest.TestCase):
    def test_todo_when_not_fetched(self):
        self.assertIn("TODO: game list", text(page(build_site(configs=["bangumi.toml"]), GAMES_ROUTE)))

    def test_todo_when_data_has_no_games_yet(self):
        import json
        old = json.dumps({"user": "fixture_user", "fetched": "2026-12-19", "anime": FIXTURE_ANIME,
                          "light_novels": FIXTURE_NOVELS})
        pub = build_site(configs=["bangumi.toml"], extra_files={"data/bangumi.json": old})
        self.assertIn("TODO: game list", text(page(pub, GAMES_ROUTE)))
        self.assertIn("3 watched", text(page(pub, ANIME_ROUTE)))

    def test_empty(self):
        pub = build_site(configs=["bangumi.toml"], extra_files={"data/bangumi.json": bangumi_json([])})
        self.assertIn("Nothing marked as played yet.", text(page(pub, GAMES_ROUTE)))


def api_entry(sid, updated, *, private=False, rate=0, cover=True):
    images = {"common": f"https://lain.bgm.tv/pic/cover/c/{sid}.jpg",
              "large": f"https://lain.bgm.tv/pic/cover/l/{sid}.jpg"} if cover else {}
    return {"updated_at": updated, "subject_id": sid, "type": 2, "rate": rate, "private": private,
            "comment": "a private thought", "tags": ["mine"],
            "subject": {"id": sid, "name": f"name {sid}", "name_cn": f"cn {sid}", "date": "2020-01-10",
                        "eps": 12, "images": images, "score": 8.1, "type": 2}}


class FetchScriptTests(unittest.TestCase):
    """scripts/fetch_bangumi.py with a fake network."""

    def test_pages_through_collection(self):
        import json
        import urllib.parse
        entries = [api_entry(i, f"2026-0{1 + i % 9}-01T00:00:00+08:00") for i in range(1, 121)]
        seen = []

        def fake_get(url):
            seen.append(url)
            q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query)
            self.assertEqual(q["subject_type"], ["2"])
            self.assertEqual(q["type"], ["2"])
            off, lim = int(q["offset"][0]), int(q["limit"][0])
            return json.dumps({"data": entries[off:off + lim], "total": len(entries),
                               "limit": lim, "offset": off}).encode()

        got = fetch_bangumi.fetch_collection("some user", get=fake_get)
        self.assertEqual(len(got), 120)
        self.assertEqual(len(seen), 3)
        self.assertTrue(seen[0].startswith("https://api.bgm.tv/v0/users/some%20user/collections?"))

    def test_build_keeps_public_fields_only_newest_first(self):
        items = fetch_bangumi.build([
            api_entry(1, "2025-01-01T10:00:00+08:00", rate=8),
            api_entry(2, "2026-05-01T10:00:00+08:00"),
            api_entry(3, "2026-06-01T10:00:00+08:00", private=True),
        ])
        self.assertEqual([i["id"] for i in items], [2, 1])
        self.assertEqual(items[1], {"id": 1, "name": "name 1", "name_en": "", "name_cn": "cn 1", "aired": "2020-01-10",
                                    "eps": 12, "vols": 0, "rating": 8, "watched": "2025-01-01", "cover": ""})

    def test_covers_downloaded_once(self):
        import tempfile
        folder = Path(tempfile.mkdtemp()) / "bangumi"
        entries = [api_entry(1, "2026-01-01"), api_entry(2, "2026-01-02", cover=False), api_entry(3, "2026-01-03")]
        entries[2]["subject"]["images"]["common"] = "https://lain.bgm.tv/pic/cover/c/3.png"
        items = fetch_bangumi.build(entries)
        calls = []

        def fake_get(url):
            calls.append(url)
            return b"jpeg"

        fetch_bangumi.download_covers(entries, items, folder, get=fake_get)
        fetch_bangumi.download_covers(entries, items, folder, get=fake_get)
        self.assertEqual(sorted(calls), ["https://lain.bgm.tv/pic/cover/c/1.jpg", "https://lain.bgm.tv/pic/cover/c/3.png"])
        self.assertEqual({i["id"]: i["cover"] for i in items}, {1: "bangumi/1.jpg", 2: "", 3: "bangumi/3.png"})
        self.assertEqual((folder / "1.jpg").read_bytes(), b"jpeg")

    def test_english_titles_by_id(self):
        import tempfile
        path = Path(tempfile.mkdtemp()) / "english_titles.toml"
        path.write_text('# comment\n1 = "One"  # 一\n3 = "Three"\n', encoding="utf-8")
        english = fetch_bangumi.load_english_titles(path)
        self.assertEqual(english, {"1": "One", "3": "Three"})
        items = {i["id"]: i for i in fetch_bangumi.build([api_entry(1, "2026-01-01"), api_entry(2, "2026-01-02")],
                                                         english)}
        self.assertEqual(items[1]["name_en"], "One")
        self.assertEqual(items[2]["name_en"], "")
        self.assertEqual(fetch_bangumi.load_english_titles(path.with_name("missing.toml")), {})

    def test_needs_english_only_for_japanese_or_chinese_titles(self):
        def item(name, name_en="", name_cn=""):
            return {"name": name, "name_en": name_en, "name_cn": name_cn}
        self.assertTrue(fetch_bangumi.needs_english(item("葬送のフリーレン")))
        self.assertTrue(fetch_bangumi.needs_english(item("黑神话：悟空")))
        self.assertTrue(fetch_bangumi.needs_english(item("CLANNAD 〜AFTER STORY〜")))
        self.assertTrue(fetch_bangumi.needs_english(item("", name_cn="某个")))
        self.assertFalse(fetch_bangumi.needs_english(item("葬送のフリーレン", "Frieren")))
        for latin in ("Fate/Zero", "SPY×FAMILY", "Cyberpunk 2077", "Clair Obscur: Expedition 33", "Pokémon"):
            self.assertFalse(fetch_bangumi.needs_english(item(latin)), latin)

    def test_site_english_titles_file_is_valid(self):
        import tomllib
        with open(REPO / "data" / "english_titles.toml", "rb") as f:
            titles = tomllib.load(f)
        self.assertGreater(len(titles), 100)
        for key, value in titles.items():
            self.assertRegex(key, r"^\d+$")
            self.assertIsInstance(value, str)
            self.assertTrue(value.strip(), key)

    def test_light_novels_need_the_tag(self):
        novel, manga = api_entry(1, "2026-01-01"), api_entry(2, "2026-01-01")
        novel["subject"]["tags"] = [{"name": "恋爱", "count": 9}, {"name": "轻小说", "count": 50}]
        manga["subject"]["tags"] = [{"name": "漫画", "count": 50}]
        self.assertTrue(fetch_bangumi.is_light_novel(novel))
        self.assertFalse(fetch_bangumi.is_light_novel(manga))

    def test_main_writes_anime_light_novels_and_games(self):
        import json
        import tempfile
        import unittest.mock as mock
        novel = api_entry(5, "2026-01-01")
        novel["subject"].update(tags=[{"name": "轻小说"}], volumes=15)
        book_pages = [novel, api_entry(6, "2026-01-01")]
        anime_pages = [api_entry(7, "2026-01-01")]
        anime_pages[0]["subject"]["name"] = "日本語のタイトル"
        game_pages = [api_entry(8, "2026-01-01")]
        root = Path(tempfile.mkdtemp())
        (root / "data").mkdir()

        def fake_fetch(user, subject_type=fetch_bangumi.ANIME, **kw):
            return {fetch_bangumi.ANIME: anime_pages, fetch_bangumi.BOOK: book_pages,
                    fetch_bangumi.GAME: game_pages}[subject_type]

        (root / "data" / "english_titles.toml").write_text('5 = "Light Novel Five"\n', encoding="utf-8")
        import contextlib
        import io
        printed = io.StringIO()
        with mock.patch.object(fetch_bangumi, "REPO", root), \
             mock.patch.object(fetch_bangumi, "ENGLISH_TITLES", root / "data" / "english_titles.toml"), \
             mock.patch.object(fetch_bangumi, "fetch_collection", fake_fetch), \
             contextlib.redirect_stdout(printed):
            self.assertEqual(fetch_bangumi.main(["--user", "u", "--no-covers"]), 0)
        self.assertIn('7 = ""  # 日本語のタイトル', printed.getvalue())  # missing English title listed
        self.assertNotIn("name 5", printed.getvalue())
        out = json.loads((root / "data" / "bangumi.json").read_text(encoding="utf-8"))
        self.assertEqual([a["id"] for a in out["anime"]], [7])
        self.assertEqual([(n["id"], n["vols"], n["name_en"]) for n in out["light_novels"]],
                         [(5, 15, "Light Novel Five")])
        self.assertEqual([g["id"] for g in out["games"]], [8])

    def test_username_from_config(self):
        self.assertEqual(fetch_bangumi.configured_user(FIXTURES / "bangumi.toml"), "fixture_user")

    def test_workflow_fetches_after_tests_before_build_and_daily(self):
        wf = (REPO / ".github/workflows/hugo.yml").read_text(encoding="utf-8")
        self.assertLess(wf.index("tests/test_site.py"), wf.index("scripts/fetch_bangumi.py"))
        self.assertLess(wf.index("scripts/fetch_bangumi.py"), wf.index("hugo --gc"))
        self.assertRegex(wf, r"schedule:\s*\n\s*- cron:")


# ---------------------------------------------------------------- Task 6: whole site
ROUTES = ["/", "/research/", "/projects/", "/coursework/", "/teaching/", "/interests/", "/interests/photography/",
          "/interests/anime/", "/interests/light-novels/", "/interests/games/"]
# Phone-number shapes, without tripping on years, date ranges or course codes.
PHONE_RE = (r"(?<!\d)(?:\+\d{1,3}[\s.-]?)?(?:\(\d{3}\)\s?|\d{3}[\s.-])\d{3}[\s.-]\d{4}(?!\d)"  # 212-555-0123
            r"|(?<!\d)1\d{2}[\s-]?\d{4}[\s-]?\d{4}(?!\d)"                                     # 138 1234 5678
            r"|(?<!\d)\d{10,}(?!\d)")                                                         # 10+ digits


class PhonePatternTests(unittest.TestCase):
    def test_phone_pattern(self):
        for s in ("(212) 555-0123", "+1 212 555 0123", "212-555-0123", "138 1234 5678", "13812345678"):
            self.assertRegex(s, PHONE_RE, s)
        for s in ("2025 - 2026", "Oct 2025 – Jul 2026", "Spring 2027", "© 2026",
                  "MA-UY 1124, MA-UY 2114 and MA-UY 2314", "2025-2026 (1 year)"):
            self.assertNotRegex(s, PHONE_RE, s)


class FixPassTests(unittest.TestCase):
    """Findings from the final review."""

    def test_hidden_todos_leave_no_empty_figcaption(self):
        pub = build_site(configs=["hide-todos.toml"], remove=REAL_PHOTOS,
                         extra_files={"content/photography/01-fixture.jpg": FIXTURE_PHOTO})
        h = page(pub, "/interests/photography/")
        self.assertEqual(len(gallery_imgs(h)), 1)
        self.assertNotRegex(h, r"<figcaption[^>]*>\s*</figcaption>")

    def test_readme_project_example_builds(self):
        readme = (REPO / "README.md").read_text(encoding="utf-8")
        example = re.search(r"### Add a project.*?```yaml\n(.*?)```", readme, re.S).group(1)
        pub = build_site(extra_files={"data/projects.yaml": example})
        t = text(page(pub, "/projects/"))
        self.assertIn("$5", t)
        self.assertIn("<math", page(pub, "/projects/"))


class AllPagesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pub = build_site()

    def test_each_page_one_h1_and_lang(self):
        for r in ROUTES:
            h = page(self.pub, r)
            self.assertEqual(len(tags(h, "h1")), 1, r)
            self.assertTrue(tags(h, "html")[0].get("lang", "").startswith("en"), r)

    def test_no_raw_math_or_private_data(self):
        for r in ROUTES:
            t = text(page(self.pub, r))
            self.assertNotRegex(t, r"\$[^$\s][^$]*\$|\\frac|\^\{", r)
            self.assertNotIn("@", t, r)
            self.assertNotRegex(t, PHONE_RE, r)

    def test_workflow_pins_version(self):
        wf = (REPO / ".github/workflows/hugo.yml").read_text(encoding="utf-8")
        self.assertIn("0.172.3", wf)
        self.assertIn("tests/test_site.py", wf)


if __name__ == "__main__":
    unittest.main()

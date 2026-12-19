# StrelitziaLL.github.io

Personal website of Linze Lyu, built with [Hugo](https://gohugo.io/) and a small custom theme.
Page text lives in `content/`, lists live in `data/`, and you never need to touch `layouts/` for everyday edits.

## Privacy rules (read before every commit)

This repository is **public**, so everything committed can be read by anyone, not just what the site shows.

- **Never on the site or in the repo:** home address or building, phone numbers, personal (non-school) email
  addresses, travel plans, grades or exam scores, or any pending research/mentorship arrangement.
- **Photos:** export without location data (in Lightroom: Export → Metadata → remove Location Info, or
  "Copyright Only"). The site only publishes resized copies with all metadata removed, but the original
  files you commit stay readable in the repo.
- **Portraits:** only of people who agreed to be online.
- **Drafts and notes** (the website brief, design notes) stay outside this folder.
- **Commit email:** every commit records an author email, and on a public repo anyone can read it. Commit with
  your GitHub "noreply" address (GitHub → Settings → Emails → "Keep my email addresses private" shows it), set
  for this repo with `git config user.email "<that address>"`.

## Install (once per computer)

Hugo **0.172.3** (standard edition), plus Python 3 for the tests.

| | Hugo | Python |
|---|---|---|
| Windows | `winget install --id Hugo.Hugo -e --version 0.172.3` | already installed (`py -3`) |
| Mac | download the macOS file for **v0.172.3** from https://github.com/gohugoio/hugo/releases/tag/v0.172.3 | `python3` (comes with Xcode tools) |

Use exactly 0.172.3 on both computers. The tests treat any Hugo warning as a failure, so a newer Hugo
(for example from `brew install hugo`) can make every test fail with a "deprecated" warning even though the site
itself is fine. The publishing workflow also uses 0.172.3; to upgrade, change the version in all three places.

## Run it locally

```
hugo server
```

Then open http://localhost:1313/. Pages reload as you save files. Press Ctrl+C to stop.

To also see draft pages (such as the math test page at `/math-test/`): `hugo server -D`.

## Run the tests

From this folder:

- Windows: `py -3 tests/test_site.py -v`
- Mac: `python3 tests/test_site.py -v`

They build the site into a temporary folder and check it: every page renders, TODOs show or hide
correctly, math is typeset, photos lose their metadata, nothing private leaks. Run them before publishing.

## Everyday edits

### Bio, tagline, links

- Bio: `content/_index.md` (the text under the `---` block).
- Tagline, GitHub link: `hugo.toml` → `[params]`.
- Degree line: `content/_index.md` → `affiliation`. Delete the `degreeTodo` line once confirmed.
- Profile photo: save it as `assets/images/profile.jpg`. It is shown whole (not cropped). For the sharpest
  result use a photo at least 640 px wide; a larger one is scaled down to that automatically.
- Research interests: `content/research.md` → the `interests` list at the top. They appear as cards on the
  Research page (where `{{< interests >}}` sits in the text) and on the home page.
- Other page text (Research, Projects intro, Photography intro): the Markdown files in `content/`. On text pages,
  every `##` heading also appears in the "On this page" sidebar.
- Interests: `content/interests.md` → the `categories` list. Each entry is a page in `content/` (Photography is
  `"/photography"`); its card shows that page's title and intro text. For a new category, add a page
  (for example `content/anime.md` with `title`, `url: "/interests/anime/"` and `parent: "/interests"`), then add
  `"/anime"` to the list.

### Email

In `hugo.toml`, fill in the two parts (never the whole address in one string):

```toml
[params.email]
  user = "your.name"
  domain = "nyu.edu"
```

The page shows `your.name [at] nyu [dot] edu`, which a script turns into a clickable link.

### CV

Save the PDF as `static/cv.pdf`. The CV link appears in the menu and on the home page automatically.

### Other profiles (LinkedIn, Google Scholar, ...)

In `hugo.toml`:

```toml
[[params.profiles]]
  label = "LinkedIn"
  url = "https://www.linkedin.com/in/..."
```

### Add a project

Add an entry to `data/projects.yaml` (the comment at the top lists every field):

```yaml
- title: "Project title"
  status: "in progress"
  description: |-
    A paragraph for the Projects page. *Markdown* and math like $x^2$ work,
    and a literal dollar sign is written \$5.
  tags: ["tag one", "tag two"]
  links:
    - label: "GitHub"
      url: "https://github.com/StrelitziaLL/repository-name"
```

Write `description` as a `|-` block like above: inside "double quotes",
YAML rejects `\$` and the build stops with "found unknown escape character".

### Add a course

In `data/coursework.yaml`, under the right term (terms run newest first; use the course title from the
[NYU Bulletin](https://bulletins.nyu.edu/), and leave out grades, GPA and other transcript details):

```yaml
    - code: "XX-UY 0000"
      title: "Course title"
      note: "optional note"
```

To show the official description when the course is clicked, add `credits` and `description`, copied
from the course's entry on the [NYU Bulletin](https://bulletins.nyu.edu/) (search for the course code):

```yaml
    - code: "XX-UY 0000"
      title: "Course title"
      credits: "4"
      description: |-
        The description, without the prerequisites and enrollment notes that follow it.
```

The course then gets a "Description from the NYU Bulletin" link to that entry. For an entry covering two codes,
like `"CM-UY 1003, 1001"`, also add `source:` with the Bulletin address of the main one.

### Attach your notes to a course

1. Put the file in `static/notes/`, named after the course, e.g. `static/notes/ma-uy-4414-lecture-notes.pdf`.
2. Under that course in `data/coursework.yaml`, add `notes`:

   ```yaml
       - code: "MA-UY 4414"
         title: "Partial Differential Equations"
         notes:
           - label: "Lecture notes"
             file: "notes/ma-uy-4414-lecture-notes.pdf"
           - label: "Notes on GitHub"          # a link elsewhere works too
             url: "https://github.com/StrelitziaLL/..."
   ```

Each note shows as a small link under the course (a file also shows its type, e.g. PDF). The line
"For some courses I've attached notes…" appears above the courses once any course has notes; change its
wording in `content/coursework.md` → `notesIntro`. If a `file` is missing, the build stops with an error
naming it, so a broken link never goes online.

Before adding a file, check that it is only **your own** writing: no grades or graded/marked pages, no
homework or exam solutions the course still uses, and no copies of the professor's slides or handouts.
A PDF exported from Word or LaTeX can also carry your name or a file path in its properties
(File → Properties in a PDF reader); the site publishes the file exactly as it is.

### Add a teaching role

In `data/teaching.yaml`:

```yaml
- role: "Role"
  org: "Organization"
  dates: "Season Year"
  details: "One line about it."
```

### Add a photo

1. Export the photo **without location data** and name it with a number prefix for its position, e.g.
   `content/photography/03-washington-square.jpg`.
2. Describe it in `content/photography/index.md`:

   ```yaml
   resources:
     - src: "03-washington-square.jpg"
       title: "Washington Square Park, 2026"   # optional caption
       params:
         alt: "A street musician playing under the arch at dusk"   # required
   ```

A photo without `alt` text shows a red TODO under it.

### Anime, light novel and game lists (from Bangumi)

All three pages are filled from your [Bangumi](https://bgm.tv/) collection; each poster links to its Bangumi page.

- **Anime** (`/interests/anime/`): every anime you've marked **看过 (watched)**, grouped by the year it first aired,
  newest first.
- **Japanese Light Novels** (`/interests/light-novels/`): every book you've marked **读过 (read)** that is tagged
  **轻小说** (light novel) on Bangumi, newest first. Manga and other books you mark as read stay off this page.
- **Games** (`/interests/games/`): every game you've marked **玩过 (played)**, newest release first, with its
  release year. To add a game: search for it on Bangumi (the search box, category 游戏), open its page, click
  **玩过**, optionally give it a score, and save. Games you're still playing (在玩) or dropped (抛弃) stay off the page.

The text above each list is the page's Markdown (`content/anime.md`, `content/light-novels.md`, `content/games.md`).

1. In `hugo.toml`, set your Bangumi username: the part after `/user/` in your profile address
   (`https://bgm.tv/user/<this>`); if you never set a username, that part is a number, which works too.

   ```toml
   [params.bangumi]
     user = "your_username"
   ```

2. Push. The publishing workflow runs `scripts/fetch_bangumi.py`, which downloads the list and covers, then builds the site.
   It also rebuilds the site **every day**, so new entries show up within a day without a push. To update right away:
   GitHub → Actions → "Deploy Hugo site to Pages" → **Run workflow**.

What's shown: the original title, its English title under it, episode or volume count (for games, the release year)
and your own rating (no comments or tags).

**English titles** come from `data/english_titles.toml`, which you edit by hand (Bangumi has no reliable English
title). Each line is a Bangumi id (the number in `https://bgm.tv/subject/<id>`) and the English title; the comment
after it is the original title, for reference:

```toml
400602 = "Frieren: Beyond Journey's End"  # 葬送のフリーレン
```

Titles already in English (Fate/Zero, Cyberpunk 2077) need no line. When you add a Japanese or Chinese title on
Bangumi, it shows without an English line until you add one: `scripts/fetch_bangumi.py` ends by listing every entry
still missing, as lines ready to paste in (on GitHub: Actions → the latest "Deploy Hugo site to Pages" run →
build → "Fetch … from Bangumi"). Use the official English release title where there is one.
Only public entries are visible to the script; anything you mark private on Bangumi stays off the site.
If Bangumi is down during a build, that build stops and the site stays as it was.

To see the lists on your own computer, run `py -3 scripts/fetch_bangumi.py` (Mac: `python3 ...`, Python 3.11 or newer),
then `hugo server`. The downloaded `data/bangumi.json` and `assets/bangumi/` are never committed (`.gitignore`), and the
tests ignore them.

## Math

Write LaTeX in Markdown pages and in project summaries and descriptions: `$...$` inline, `$$...$$` on its own line.
(Course `note` lines, teaching details and photo captions are plain text.) A long formula can't wrap on a phone, so put
long ones on their own line with `$$...$$`, which scrolls sideways instead of widening the page.
It is typeset when the site is built, so visitors download no math code, and a typo in a formula stops the
build with an error naming the page. For a literal dollar sign, write `\$`.

## TODO placeholders

Anything still missing shows as a red dashed **TODO** box. To hide them all (for example when you are ready to
go public with a few gaps), set `showTodos = false` in `hugo.toml`. While TODOs are shown, the site also asks
search engines not to index it.

## Publishing (when you're ready)

Nothing is online yet. To publish:

1. On GitHub, create a **public** repository named exactly `StrelitziaLL.github.io` (no README, no license).
2. In that repository: **Settings → Pages → Source: GitHub Actions**.
3. Here: make sure your work is on the `main` branch, then
   `git remote add origin https://github.com/StrelitziaLL/StrelitziaLL.github.io.git` and `git push -u origin main`.
4. The workflow in `.github/workflows/hugo.yml` runs the tests, builds the site and publishes it to
   https://strelitziall.github.io/ within a few minutes. Every later push to `main` updates the site.

"""Download your anime, light novels and games from Bangumi for the Anime, Light Novels and Games pages.

Run from the repo root:  py -3 scripts/fetch_bangumi.py  (Mac: python3 ...)

Reads the username from hugo.toml -> [params.bangumi] user, asks the public Bangumi API
(https://bangumi.github.io/api/) for that user's public collection, and writes:

  data/bangumi.json         "anime": everything marked 看过 (watched);
                            "light_novels": books marked 读过 (read) and tagged 轻小说 (light novel);
                            "games": everything marked 玩过 (played);
                            read by layouts/bangumi.html
  assets/bangumi/<id>.jpg   cover images (or .png etc., as Bangumi serves them); Hugo publishes resized copies, never these files

Both are build output: they are in .gitignore and the publishing workflow makes fresh ones
on every run. Entries you marked private on Bangumi are never returned by the API.
Standard library only.
"""
import argparse
import json
import sys
import time
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
API = "https://api.bgm.tv/v0"
# Bangumi asks API clients to identify themselves.
USER_AGENT = "StrelitziaLL/strelitziall.github.io (https://github.com/StrelitziaLL/strelitziall.github.io)"
BOOK, ANIME, GAME = 1, 2, 4   # subject_type
DONE = 2             # collection type: 看过/读过/玩过 (1 wish, 2 done, 3 in progress, 4 on hold, 5 dropped)
LIGHT_NOVEL_TAG = "轻小说"
PAGE_SIZE = 50
COVER_TYPES = {".jpg", ".jpeg", ".png", ".gif", ".webp"}


def get(url, *, retries=3):
    """GET a URL and return the body bytes, retrying a few times on network errors."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == retries - 1:
                raise
        except urllib.error.URLError:
            if attempt == retries - 1:
                raise
        time.sleep(2 ** attempt)


def fetch_collection(user, subject_type=ANIME, *, get=get):
    """Every public finished (watched/read/played) entry of one subject type, as the API returns them."""
    entries, offset = [], 0
    while True:
        query = urllib.parse.urlencode(
            {"subject_type": subject_type, "type": DONE, "limit": PAGE_SIZE, "offset": offset})
        page = json.loads(get(f"{API}/users/{urllib.parse.quote(user)}/collections?{query}"))
        batch = page.get("data") or []
        entries.extend(batch)
        offset += len(batch)
        if not batch or offset >= page.get("total", 0):
            return entries


def cover_url(subject):
    images = subject.get("images") or {}
    return images.get("common") or images.get("large") or images.get("medium") or ""


def simplify(entry):
    """The few fields the site shows, from one API collection entry."""
    s = entry.get("subject") or {}
    return {
        "id": s.get("id") or entry.get("subject_id"),
        "name": (s.get("name") or "").strip(),
        "name_cn": (s.get("name_cn") or "").strip(),
        "aired": s.get("date") or "",              # first air/publication date, YYYY-MM-DD
        "eps": s.get("eps") or 0,
        "vols": s.get("volumes") or 0,
        "rating": entry.get("rate") or 0,          # your own score, 0 = not rated
        "watched": (entry.get("updated_at") or "")[:10],  # when it was marked watched/read
        "cover": "",
    }


def build(entries):
    """Site entries, newest "watched" date first, private ones dropped."""
    items = [simplify(e) for e in entries if not e.get("private")]
    items = [i for i in items if i["id"]]
    return sorted(items, key=lambda i: i["watched"], reverse=True)


def is_light_novel(entry):
    tags = (entry.get("subject") or {}).get("tags") or []
    return any(t.get("name") == LIGHT_NOVEL_TAG for t in tags)


def download_covers(entries, items, folder, *, get=get):
    """Save each cover as <folder>/<id>.<ext> (skipping ones already there) and fill in "cover"."""
    folder.mkdir(parents=True, exist_ok=True)
    urls = {(e.get("subject") or {}).get("id"): cover_url(e.get("subject") or {}) for e in entries}
    for item in items:
        url = urls.get(item["id"])
        if not url:
            continue
        ext = Path(urllib.parse.urlsplit(url).path).suffix.lower()
        target = folder / f"{item['id']}{ext if ext in COVER_TYPES else '.jpg'}"
        if not target.exists():
            try:
                target.write_bytes(get(url))
            except (urllib.error.URLError, OSError) as e:
                print(f"  cover for {item['id']} skipped: {e}", file=sys.stderr)
                continue
            time.sleep(0.1)  # be gentle with Bangumi's image server
        item["cover"] = f"bangumi/{target.name}"


def configured_user(config=REPO / "hugo.toml"):
    with open(config, "rb") as f:
        params = tomllib.load(f).get("params", {})
    return str((params.get("bangumi") or {}).get("user") or "").strip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--user", help="Bangumi username or ID (default: hugo.toml [params.bangumi] user)")
    parser.add_argument("--no-covers", action="store_true", help="skip downloading cover images")
    args = parser.parse_args(argv)

    user = args.user or configured_user()
    if not user:
        print("No Bangumi username in hugo.toml ([params.bangumi] user); nothing to fetch.")
        return 0

    anime_entries = fetch_collection(user, ANIME)
    novel_entries = [e for e in fetch_collection(user, BOOK) if is_light_novel(e)]
    game_entries = fetch_collection(user, GAME)
    anime, novels, games = build(anime_entries), build(novel_entries), build(game_entries)
    if not args.no_covers:
        download_covers(anime_entries, anime, REPO / "assets" / "bangumi")
        download_covers(novel_entries, novels, REPO / "assets" / "bangumi")
        download_covers(game_entries, games, REPO / "assets" / "bangumi")

    out = REPO / "data" / "bangumi.json"
    out.write_text(json.dumps({
        "user": user,
        "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "anime": anime,
        "light_novels": novels,
        "games": games,
    }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Wrote {len(anime)} anime, {len(novels)} light novels and {len(games)} games for {user}"
          f" to {out.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

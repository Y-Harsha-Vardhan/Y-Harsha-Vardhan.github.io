#!/usr/bin/env python3
"""Refresh the open-source PR counts and lists on the site from GitHub.

Run from anywhere:  python3 tools/update_prs.py [--check] [--allow-drop]
  --check       report what would change, write nothing
  --allow-drop  accept a lower merged count (e.g. a project was deleted)

Counts public PRs in other people's repos. Edits only the marked blocks and the
count phrases in index.html and assets/writeups/open-source.html. The "as of"
date moves only when something else changed. On any problem it writes nothing.
"""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USER = "Y-Harsha-Vardhan"
ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"
WRITEUP = ROOT / "assets/writeups/open-source.html"
NOTES = ROOT / "tools/pr_notes.json"  # "owner/repo#number" -> short description
AS_OF = r"As of \d{1,2} \w{3} \d{4}\."
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


class UpdateError(Exception):
    pass


def fetch():
    """Every public PR by USER outside their own repos."""
    query = f"author:{USER} type:pr is:public -user:{USER}"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "portfolio-pr-updater"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    items, page = [], 1
    while True:
        params = urllib.parse.urlencode(
            {"q": query, "sort": "created", "order": "asc", "per_page": 100, "page": page})
        request = urllib.request.Request(f"https://api.github.com/search/issues?{params}", headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            data = json.load(response)
        if data["incomplete_results"]:
            raise UpdateError("GitHub returned incomplete search results")
        items += data["items"]
        if len(items) >= data["total_count"]:
            return items
        if not data["items"]:
            raise UpdateError(f"GitHub returned {len(items)} of {data['total_count']} PRs")
        page += 1


def parse(items):
    prs = []
    for item in items:
        merged_at = item["pull_request"]["merged_at"]
        prs.append({
            "repo": item["repository_url"].split("/repos/")[1],
            "number": item["number"],
            "title": item["title"],
            "url": item["html_url"],
            "open": item["state"] == "open",
            "merged": datetime.fromisoformat(merged_at.replace("Z", "+00:00")).date() if merged_at else None,
        })
    return prs


def day(d):
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def date_range(first, last):
    if first == last:
        return day(last)
    if (first.year, first.month) == (last.year, last.month):
        return f"{first.day}&ndash;{day(last)}"
    if first.year == last.year:
        return f"{first.day} {MONTHS[first.month - 1]} &ndash; {day(last)}"
    return f"{day(first)} &ndash; {day(last)}"


def sub_once(pattern, new, text):
    text, n = re.subn(pattern, lambda _: new, text)
    if n != 1:
        raise UpdateError(f"expected one match for {pattern!r}, found {n}")
    return text


def fill(text, name, body):
    """Replace what is between <!-- oss:NAME --> and <!-- /oss:NAME -->."""
    start, end = f"<!-- oss:{name} -->", f"<!-- /oss:{name} -->"
    body = f"{body}\n      " if body else ""
    return sub_once(f"(?s){re.escape(start)}.*?{re.escape(end)}", f"{start}\n      {body}{end}", text)


def pr_list(prs, notes):
    rows = []
    for pr in prs:
        label = f"{pr['repo'].split('/')[1]} #{pr['number']}"
        text = notes.get(f"{pr['repo']}#{pr['number']}", pr["title"])
        rows.append(f'        <li><a href="{html.escape(pr["url"])}" target="_blank" rel="noopener noreferrer">'
                    f"{html.escape(label)}</a>: {html.escape(text)}</li>")
    return "<ul>\n" + "\n".join(rows) + "\n      </ul>"


def render(index, writeup, prs, notes, today, allow_drop=False):
    merged = sorted((p for p in prs if p["merged"]), key=lambda p: (p["merged"], p["url"]), reverse=True)
    opened = sorted((p for p in prs if p["open"]), key=lambda p: (p["repo"].lower(), p["number"]))
    if not merged:
        raise UpdateError("no merged PRs found")

    shown = re.search(r"(\d+) merged PRs", index)
    if not shown:
        raise UpdateError("merged count not found in index.html")
    if len(merged) < int(shown[1]) and not allow_drop:
        raise UpdateError(f"merged count fell from {shown[1]} to {len(merged)}; use --allow-drop if that is right")

    n, projects = len(merged), len({p["repo"].lower() for p in merged})
    long_count = f"{n} merged pull requests in {projects} public projects"
    long_pattern = r"\d+ merged pull requests in \d+ public projects"

    new_index = sub_once(long_pattern, long_count, index)
    new_index = sub_once(r"\d+ merged PRs · \d+ projects", f"{n} merged PRs · {projects} projects", new_index)

    # a merged PR counts as written up once the page links to it outside the generated blocks
    by_hand = re.sub(r"(?s)<!-- oss:(\w+) -->.*?<!-- /oss:\1 -->", "", writeup)
    linked = set(re.findall(r'href="([^"]+)"', by_hand))
    unwritten = [p for p in merged if p["url"] not in linked]

    new_writeup = sub_once(long_pattern, long_count, writeup)
    new_writeup = sub_once(
        r"<dd>\d+ pull requests in \d+ projects, [^<]*</dd>",
        f"<dd>{n} pull requests in {projects} projects, {date_range(merged[-1]['merged'], merged[0]['merged'])}</dd>",
        new_writeup)
    new_writeup = fill(new_writeup, "recent",
                       "<h2>Recently merged</h2>\n      " + pr_list(unwritten, notes) if unwritten else "")
    new_writeup = fill(new_writeup, "open",
                       "<h2>In review</h2>\n      " + pr_list(opened, notes) if opened else "")
    if (new_index, new_writeup) != (index, writeup):
        new_writeup = sub_once(AS_OF, f"As of {day(today)}.", new_writeup)
    return new_index, new_writeup


def main(args):
    unknown = set(args) - {"--check", "--allow-drop"}
    if unknown:
        raise UpdateError(f"unknown option: {', '.join(sorted(unknown))}")
    index, writeup = INDEX.read_text(encoding="utf-8"), WRITEUP.read_text(encoding="utf-8")
    notes = json.loads(NOTES.read_text(encoding="utf-8"))
    prs = parse(fetch())
    new_index, new_writeup = render(index, writeup, prs, notes, datetime.now(timezone.utc).date(),
                                    "--allow-drop" in args)
    print(f"{sum(bool(p['merged']) for p in prs)} merged, {sum(p['open'] for p in prs)} open")
    changed = [(path, new) for path, old, new in ((INDEX, index, new_index), (WRITEUP, writeup, new_writeup))
               if new != old]
    for path, new in changed:
        if "--check" not in args:
            path.write_text(new, encoding="utf-8")
        print(f"{'would update' if '--check' in args else 'updated'} {path.relative_to(ROOT)}")
    if not changed:
        print("nothing changed")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (UpdateError, OSError, KeyError, ValueError) as error:
        sys.exit(f"update_prs: {type(error).__name__}: {error}. Nothing was written.")

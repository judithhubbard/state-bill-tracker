#!/usr/bin/env python3
"""Which hearings and floor sessions have a recording (2026-12-03: the bills' "Video" links), from the two houses'
media archives, into data/ca/videos.json. robots.txt (both Drupal's stock file) bars neither page; we read the lists,
never the videos.

- The Assembly's past events, www.assembly.ca.gov/events/past?page=<n>: ten or so rows a page, newest first, each with
  its day (<time datetime="2026-08-31...">), title ("Assembly Utilities and Energy Committee", "Assembly Floor Session -
  Part 1") and, when recorded, its page (/media/assembly-utilities-and-energy-committee-20260831).
- The Senate's media archive, www.senate.ca.gov/media-archive?page=<n>: about 100 rows a page, the same shape
  (/media/senate-health-committee-20261112).

Kept as {"assembly": [[day, title, url], ...], "senate": [...], "_back": {site: [the oldest day reached, the next older
page]}, "_read": ...}.
Each run reads from the newest page until it reaches what it already has (two weeks' overlap, for late postings), and
then, until it reaches December 2020 (the 2021-22 session's start, the oldest kept), 60 more older pages a run. One
request a second; a failed page stops that site's reading for the run and keeps what it has. convert.py's videos() ties
a bill's committee votes and floor votes to them (only where one recording of that committee or house is listed that
day).

Usage: python3 states/ca/videos.py
"""
import html, json, os, re, sys, time, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ca import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
SITES = {"assembly": ("https://www.assembly.ca.gov", "/events/past"), "senate": ("https://www.senate.ca.gov", "/media-archive")}
OLDEST = "2020-12-01"
BACKFILL = 60  # older pages a run, per site


def get(url):
    time.sleep(1)
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def rows(page, host):
    out = []
    for r in re.findall(r"<tr>(.*?)</tr>", page, re.S):
        t = re.search(r'<time datetime="(\d{4}-\d\d-\d\d)', r)
        title = re.search(r'views-field-title">(.*?)</td>', r, re.S)
        link = re.search(r'href="(/media/[a-z0-9-]+)"', r)
        if t and title and link:
            out.append([t.group(1), html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", title.group(1)))).strip(),
                        host + link.group(1)])
    return out


def read(site, have, back):
    """New rows: pages from the newest until they reach the newest day held (less two weeks), then, while the oldest
    day reached is after OLDEST, BACKFILL older pages from where the last run stopped (back: [oldest day, next page]).
    New rows only push older ones to later pages, so carrying on from a page number re-reads a few, never skips any."""
    host, path = SITES[site]
    known = {e[2] for e in have}
    newest = max((e[0] for e in have), default="")
    oldest, nxt = back or [newest or "9999", 0]
    until = (date.fromisoformat(newest) - timedelta(days=14)).isoformat() if newest else OLDEST
    got, n = [], 0
    for n in range(BACKFILL if not newest else 1000):
        page = rows(get(f"{host}{path}?page={n}"), host)
        got += [e for e in page if e[2] not in known]
        if not page or page[-1][0] < until:
            break
    if not newest:
        return got, [min([e[0] for e in got], default=OLDEST), n + 1]
    for n in range(nxt, nxt + BACKFILL) if oldest > OLDEST else ():
        page = rows(get(f"{host}{path}?page={n}"), host)
        if not page:
            oldest = OLDEST
            break
        got += [e for e in page if e[2] not in known and e not in got]
        oldest, nxt = min(oldest, page[-1][0]), n + 1
        if oldest < OLDEST:
            break
    return got, [oldest, nxt]


def main():
    path = os.path.join(P.DATA, "videos.json")
    now = datetime.now(ZoneInfo(P.TIMEZONE))
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    if have.get("_read", "")[:10] == now.date().isoformat():
        return
    back = have.get("_back") or {}
    for site in SITES:
        try:
            got, oldest = read(site, have.get(site) or [], back.get(site))
        except Exception as e:  # noqa: BLE001  (a failed page: what's read is kept)
            print(f"videos {site}: {e.__class__.__name__}: {e}", file=sys.stderr)
            continue
        have[site] = sorted(e for e in (have.get(site) or []) + got if e[0] >= OLDEST)
        back[site] = oldest
        print(f"videos {site}: {len(got)} new, {len(have[site])} kept, back to {oldest[0]}")
    have["_back"] = back
    have["_read"] = now.isoformat(timespec="minutes")
    with open(path + ".tmp", "w") as f:
        json.dump(have, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)


if __name__ == "__main__":
    main()

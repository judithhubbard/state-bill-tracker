#!/usr/bin/env python3
"""Download the Oklahoma governor's veto pages (oklahoma.gov; robots.txt "User-agent: * Allow: /"). LegiScan carries no
veto letters.

- The vetoes index, /governor/vetoes.html: every veto since 2019 (the 57th Legislature) as a folded item titled "59th
  legis. 2R House Bill:3186" (or "... (overridden)"), most with a paragraph or two of the governor's reasons, a few with
  nothing (line-item vetoes) and 2026's with only a link to the Secretary of State's copy of the letter. One page for
  every year (about 0.9 MB), read weekly into data/ok/vetoes_index.html.
- The yearly pages in PAGES (addresses aren't predictable; add each new year's after the session if the index again
  gives only links): each veto under a "House Bill 3660 Veto Message" heading with his reasons. Only 2026's. Read weekly
  through the year after its own (vetoes are final once the governor's time is up), into data/ok/vetoes_<year>.html.
A failure keeps the last copy. convert.py's veto_reasons() reads both. Never holds the run back.
Usage: python3 states/ok/vetoes.py
"""
import os, sys, time, urllib.request
from datetime import date

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ok"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
INDEX = "https://oklahoma.gov/governor/vetoes.html"
PAGES = {2026: "https://oklahoma.gov/governor/newsroom/newsroom/2026-veto-page.html"}
WEEK = 7 * 86400


def fetch(url, path, marker, label):
    time.sleep(2)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            page = r.read()
    except Exception as e:  # noqa: BLE001 (kept the last copy)
        print(f"{label}: {e}")
        return
    if marker in page:
        with open(path + ".tmp", "wb") as f:
            f.write(page)
        os.replace(path + ".tmp", path)
        print(f"{label}: read ({len(page)} bytes)")
    else:
        print(f"{label}: no vetoes on the page; kept the last copy")


def main():
    os.makedirs(DATA, exist_ok=True)
    today = date.today()
    path = os.path.join(DATA, "vetoes_index.html")
    if not (os.path.exists(path) and time.time() - os.path.getmtime(path) < WEEK):
        fetch(INDEX, path, b"legis. ", "veto index")
    for year, url in sorted(PAGES.items()):
        path = os.path.join(DATA, f"vetoes_{year}.html")
        fresh = os.path.exists(path) and time.time() - os.path.getmtime(path) < WEEK
        if (os.path.exists(path) and today.year > year + 1) or fresh:
            continue
        fetch(url, path, b"Veto Message", f"{year} veto page")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # noqa: BLE001
        print(f"veto pages: failed ({type(e).__name__}: {e})")
    sys.exit(0)

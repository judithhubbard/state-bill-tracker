#!/usr/bin/env python3
"""Texas's House and Senate floor calendars, from Texas Legislature Online (capitol.texas.gov), into
data/tx/<code>/calendars.json (states/floorcal.py; read by convert.py's agendas()).

The owner's decision (2026-12-02, asked directly): read the calendars at capitol.texas.gov/tlodocs/ although robots.txt
says "Disallow: /TLODOCS/" in capitals. Her reasoning: the Legislature publishes this data on purpose and the capitalized
rule looks like an oversight; the FTP site (ftp.legis.state.tx.us, everything else Texas reads) has no calendars. Only the
upcoming House and Senate floor calendars, a few files a day, 4 seconds apart, identified as statebilltracker.org.

Each run, at most every FEEDS_EVERY hours: the two RSS feeds of upcoming calendars (/MyTLO/RSS/RSS.aspx?Type=upcomingcalendarshouse and ...senate, an
allowed path; "No calendars are available." out of session), then each calendar document they link (its HTML copy,
/tlodocs/<code>/calendars/html/<H|S><n><YYYYMMDD>.htm) not read yet today. A calendar ("Daily House Calendar / Friday,
May 9, 2025", then sections such as "GENERAL STATE CALENDAR / HOUSE BILLS / SECOND READING") lists bills as "HB 21 Gates /
...", "HJR 175", "SB 12": every bill and joint resolution on it is kept (other resolutions aren't records). Old days drop
out. A failure keeps the last file.

Usage (a test): python3 states/tx/calendars.py <calendar.htm>   prints what a calendar says.
"""
import html, json, os, re, sys, time, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

SITE = "https://capitol.texas.gov"
FEEDS = {"House": "/MyTLO/RSS/RSS.aspx?Type=upcomingcalendarshouse", "Senate": "/MyTLO/RSS/RSS.aspx?Type=upcomingcalendarssenate"}
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
GAP = 4.0
MAX_DOCS = 8  # calendar documents read a run at most
FEEDS_EVERY = 4  # hours between readings of the two feeds (so at most 12 feed requests a day, plus new calendars)
LAST = [0.0]


def get(path):
    wait = LAST[0] + GAP - time.time()
    if wait > 0:
        time.sleep(wait)
    try:
        req = urllib.request.Request(SITE + path, headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    except (OSError, ValueError) as e:
        print(f"calendars: {path}: {type(e).__name__}", flush=True)
        return None
    finally:
        LAST[0] = time.time()


def parse(page):
    """A calendar document -> (house, "YYYY-MM-DD", [bills]) or None: "Daily House Calendar" (or Senate, "Supplemental
    House Calendar" ...) and its day, then every "HB 21" / "HJR 175" / "SB 3" / "SJR 2" opening a line."""
    t = html.unescape(re.sub(r"<[^>]+>", "\n", page))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    head = re.search(r"\b(House|Senate)\b[^\n]*Calendar[^\n]*\n\s*\w+day, (\w+ \d{1,2}, \d{4})", t)
    if not head:
        return None
    try:
        day = datetime.strptime(head.group(2), "%B %d, %Y").date().isoformat()
    except ValueError:
        return None
    bills = []
    for m in re.finditer(r"^\s*(HB|SB|HJR|SJR) (\d+)\b", t, re.M):
        k = f"{m.group(1)}{int(m.group(2))}"
        if k not in bills:
            bills.append(k)
    return head.group(1), day, bills


def run(folder, tz="America/Chicago"):
    """One run's reading into <folder>/calendars.json: {path: {"read": day, "house", "day", "bills"}}."""
    path = os.path.join(folder, "calendars.json")
    today = datetime.now(ZoneInfo(tz)).date().isoformat()
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    feeds_read = have.pop("_feeds", 0)
    if time.time() - feeds_read < FEEDS_EVERY * 3600:
        return  # the feeds were read within the last FEEDS_EVERY hours: nothing new to look for this run
    have = {k: v for k, v in have.items() if (v.get("day") or "") >= today or v.get("read") == today}
    docs = []
    for house, feed in FEEDS.items():
        rss = get(feed)
        if rss is None:
            print(f"calendars: the {house} feed didn't answer; kept the last file", flush=True)
            return
        for link in re.findall(r"<link>\s*(?:https?://capitol\.texas\.gov)?(/tlodocs/[^<\s]+)\s*</link>", rss, re.I):
            link = re.sub(r"/calendars/pdf/(.+)\.pdf$", r"/calendars/html/\1.htm", html.unescape(link), flags=re.I)
            if link not in docs:
                docs.append(link)
    n = 0
    for d in docs:
        if (have.get(d) or {}).get("read") == today or n >= MAX_DOCS:
            continue
        page = get(d)
        n += 1
        got = parse(page) if page else None
        if got:
            have[d] = {"read": today, "house": got[0], "day": got[1], "bills": got[2]}
    have["_feeds"] = int(time.time())
    tmp = path + ".tmp"
    json.dump(have, open(tmp, "w"), indent=0)
    os.replace(tmp, path)
    print(f"calendars: {len(docs)} listed, {n} read, {sum(len(v['bills']) for v in have.values() if isinstance(v, dict))} bill listings", flush=True)


if __name__ == "__main__":
    print(parse(open(sys.argv[1], encoding="utf-8", errors="replace").read()))

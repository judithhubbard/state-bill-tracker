#!/usr/bin/env python3
"""Oklahoma's Senate floor agenda (states/floorcal.py), from accessible.oksenate.gov/floor-agenda, into
data/ok/floor.json. www.oksenate.gov serves the same page behind a Sucuri script challenge, which isn't worked around;
the accessible copy is the Senate's own plain-HTML site, and its robots.txt (Drupal's stock file, checked 2026-12-02)
bars only /core/, /admin/, /search/, /user/... and sets no crawl delay.

The page shows the next (or current) session day's agenda and its revisions ("2nd Revised Senate Floor Agenda / Thursday,
May 14th, 2026"), with sections (GENERAL ORDER, CONFERENCE COMMITTEE REPORTS, ACCEPTANCE OF HOUSE AMENDMENTS,
RESOLUTIONS ...) and each measure as "SB1572 By Rosino et al of the Senate and ..." (its fiscal impact files, "SB1572 INT
FI.PDF", are links of their own). Read at most every READ_EVERY hours, February to May (the regular session), one
request; a reading replaces that day's agenda (a revision can drop a bill). Days past are dropped. A failure keeps the
last file; never holds the run back.
Usage: python3 states/ok/floor.py [page.html]   (a saved page: prints what it says)
"""
import html, json, os, re, sys, time, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ok"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
URL = "https://accessible.oksenate.gov/floor-agenda"
READ_EVERY = 2  # hours
TZ = ZoneInfo("America/Chicago")


def parse(page):
    """(day, [[section, [bills]], ...]) or None. Bills and joint resolutions only (SB, HB, SJR, HJR); simple and
    concurrent resolutions aren't records."""
    t = re.sub(r"(?is)<script.*?</script>|<style.*?</style>", "", page or "")
    t = re.sub(r"(?i)<(br|/p|/div|/h\d|/li|/tr|/td)[^>]*>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    m = re.search(r"Senate Floor Agenda\s*\n\s*\w+day, (\w+) (\d{1,2})\s*(?:st|nd|rd|th)?\s*,\s*(\d{4})", t)
    if not m:
        return None
    try:
        day = datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%B %d %Y").date().isoformat()
    except ValueError:
        return None
    sections, cur = [], None
    for ln in t[m.end():].splitlines():
        ln = ln.strip()
        if re.fullmatch(r"[A-Z][A-Z ,&'/-]{5,}", ln) and ln not in ("REVISED",) and not ln.startswith("SESSION CONVENES"):
            cur = [ln, []]
            sections.append(cur)
            continue
        b = re.match(r"(SB|HB|SJR|HJR)(\d+) By\b", ln)
        if b and cur is not None and f"{b.group(1)}{int(b.group(2))}" not in cur[1]:
            cur[1].append(f"{b.group(1)}{int(b.group(2))}")
    return day, [s for s in sections if s[1]]


def run():
    now = datetime.now(TZ)
    if not 2 <= now.month <= 5:
        return
    path = os.path.join(DATA, "floor.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    if time.time() - have.get("_read", 0) < READ_EVERY * 3600:
        return
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": AGENT}), timeout=60) as r:
            page = r.read().decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001 (kept the last file)
        print(f"Senate floor agenda: not read ({type(e).__name__}); kept the last file")
        return
    got = parse(page)
    today = now.date().isoformat()
    have = {k: v for k, v in have.items() if k.startswith("_") or k >= today}
    if got and got[0] >= today:
        have[got[0]] = got[1]
    have["_read"] = int(time.time())
    os.makedirs(DATA, exist_ok=True)
    json.dump(have, open(path + ".tmp", "w"))
    os.replace(path + ".tmp", path)
    print(f"Senate floor agenda: {got[0] if got else 'none'}: {sum(len(b) for _, b in got[1]) if got else 0} measures")


if __name__ == "__main__":
    if sys.argv[1:]:
        print(parse(open(sys.argv[1], encoding="utf-8", errors="replace").read()))
    else:
        run()

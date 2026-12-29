#!/usr/bin/env python3
"""The session-opening watch (2026-12-29, the owner's yes; publish.yml's daily checks): a session that has convened
must become the place's main page within a few days. Until now a January list kept by hand (the january-2027-checks
notes); with 40-odd legislatures opening within three weeks, one slips.

For every place on the live site (/status.json), the session this year belongs to (the profile's session_of()) and its
first day (the profile.js's opening day, lists_pages/profilefacts.js, else next_session.OPENS):
  - FAIL when it opened GRACE days ago or more (counted from January 1 for a session that convenes in December) and the site's main page (the session at "./") is still an older one:
    the download isn't reading the new session, or it has no bills yet (states/window.py's opening() keeps the old
    session as the main page until the new one has bills), or the session isn't on the site at all.
  - LOOK when that session's first day isn't known (nothing to watch), or it opens within 21 days and isn't on the site
    yet (fine for a legislature with no prefiling; a note so the first week isn't a surprise).
Reads only the live site and the repository's profiles; no legislature's site.

Usage: python3 tools/session_watch.py [st ...]   (SITE=another site; WATCH_TODAY=2027-01-15 to try another day)"""
import importlib, json, os, subprocess, sys, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT]
import next_session  # noqa: E402

SITE = os.environ.get("SITE", "https://statebilltracker.org").rstrip("/")
GRACE = 3   # days after the first day: the first bills, the next download, the next publish


def get(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org"}), timeout=60).read())


def opens(st, session):
    prof = os.path.join(ROOT, "states", st, "profile.js")
    day = None
    if os.path.exists(prof):
        run = subprocess.run(["node", os.path.join(ROOT, "lists_pages", "profilefacts.js"), prof, str(session)], capture_output=True, text=True)
        if run.returncode == 0:
            day = (json.loads(run.stdout).get("opens") or {}).get(str(session))
    if not day and session == next_session.YEAR:
        day = next_session.OPENS.get(st)
    return day


def main(only):
    today = date.fromisoformat(os.environ["WATCH_TODAY"]) if os.environ.get("WATCH_TODAY") else datetime.now(ZoneInfo("America/New_York")).date()
    status = get(SITE + "/status.json")
    fails, looks, fine = [], [], 0
    for st in sorted(only or status):
        try:
            P = importlib.import_module(f"states.{st}.profile")
        except ImportError:
            looks.append(f"{st}: no profile in states/")
            continue
        sessions = status.get(st) or {}
        main_s = next((int(s) for s, v in sessions.items() if v.get("p") == "./"), None)
        # (This year's session, and next year's when it opens within three weeks: January's sessions seen in December.)
        for year in sorted({today.year, (today + timedelta(21)).year}):
            s = P.session_of(year)
            if main_s is not None and s <= main_s:
                continue
            day = opens(st, s)
            if not day:
                if year == today.year or str(s) in sessions:
                    looks.append(f"{st}: the {s} session's first day isn't known (profile.js's opening day)")
                continue
            first = date.fromisoformat(day[:10])
            # (The site's main page follows the calendar year (build_data.py's _current()): a session that convenes in
            # December, California's on December 7, 2026, becomes the main page on January 1.)
            due = max(first, date(year, 1, 1))
            if today >= due + timedelta(GRACE):
                where = f"on the site as {sessions[str(s)]['p']}" if str(s) in sessions else "not on the site at all"
                fails.append(f"{st}: the {s} session opened {first:%b %-d} (due on the main page {due:%b %-d}) and the main page is still {main_s} (the new session is {where})")
            elif today >= first - timedelta(21) and str(s) not in sessions:
                looks.append(f"{st}: the {s} session opens {first:%b %-d} and isn't on the site yet")
            else:
                fine += 1
    print(f"Session watch, {today}: {len(only or status)} places; {fine} sessions not open yet or on time")
    for m in looks:
        print("LOOK " + m)
    for m in fails:
        print("FAIL " + m)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and (fails or looks):
        with open(summary, "a") as fh:
            fh.write("### Session watch\n\n" + "\n".join(f"- {'**FAIL**' if m in fails else 'LOOK'} {m}" for m in fails + looks) + "\n\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

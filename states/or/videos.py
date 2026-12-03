#!/usr/bin/env python3
"""Which committee meetings have a recording (2026-12-03: the bills' "Video" links), into
data/or/<session>/videos.json. The OData tables have no video; each meeting's OLIS page
(olis.oregonlegislature.gov/liz/2025R1/Committees/HCCP/2025-03-25-13-00, the "Meeting Details" page the committee's
list links; olis has no robots.txt) links its recording: "liz/mediaplayer/?clientID=4879615486&eventID=2025031340".

Read here: the page of each past meeting at which a bill was heard (CommitteeAgendaItems' Action "Heard", "Heard and
Reported Out" ...: about 1,200 a long session), once; a page with no recording yet is asked again for two weeks after
the meeting. At most 200 pages or 12 minutes a run (fetch.py), one at a time, newest sessions first. Kept as {"HCCP/2025-03-25-13-00":
"https://olis.oregonlegislature.gov/liz/mediaplayer/?clientID=...&eventID=..." or "" (none), "_asked": {key: day}}.
convert.py's videos() links each bill heard there.

Usage: python3 states/or/videos.py [pages]
"""
import html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "or"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
SITE = "https://olis.oregonlegislature.gov"


def load(path):
    try:
        with open(path) as f:
            d = json.load(f)
        return d.get("value", d) if isinstance(d, dict) and "value" in d else d
    except (OSError, ValueError):
        return None


def heard_meetings(folder):
    """Meeting keys ("HCCP/2025-03-25-13-00") at which a bill was heard, before today."""
    today = date.today().isoformat()
    out = set()
    for a in load(os.path.join(folder, "CommitteeAgendaItems.json")) or []:
        when = a.get("MeetingDate") or ""
        if a.get("MeasureNumber") and (a.get("Action") or "").startswith("Heard") and a.get("CommitteCode") \
                and re.match(r"\d{4}-\d\d-\d\dT\d\d:\d\d", when) and when[:10] < today:
            out.add(f"{a['CommitteCode']}/{when[:10]}-{when[11:13]}-{when[14:16]}")
    return out


def recording(session, key):
    req = urllib.request.Request(f"{SITE}/liz/{session}/Committees/{key}", headers={"User-Agent": AGENT})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                page = r.read().decode("utf-8", "replace")
            break
        except urllib.error.HTTPError:
            raise
        except urllib.error.URLError:  # a dropped connection (about 1 in 6 here): again after a pause
            if attempt == 2:
                raise
            time.sleep(5 * (attempt + 1))
    m = re.search(r'href="(https://olis\.oregonlegislature\.gov/liz/mediaplayer/\?[^"]*eventID=\d+[^"]*)"', page)
    return html.unescape(m.group(1)) if m else ""


def main(budget=300, minutes=12):
    today = date.today()
    left = budget
    stop = time.time() + 60 * minutes  # (the pages are slow: about 4 seconds each with the pause)
    for session in sorted((d for d in os.listdir(DATA) if re.fullmatch(r"\d{4}R1", d)), reverse=True):
        folder = os.path.join(DATA, session)
        path = os.path.join(folder, "videos.json")
        have = load(path) or {}
        asked = have.setdefault("_asked", {})
        todo = []
        for key in sorted(heard_meetings(folder), reverse=True):
            day = key.split("/")[1][:10]
            if have.get(key):
                continue
            # Never asked, or no recording yet and the meeting within two weeks (asked again once a day).
            if key not in have or (day >= (today - timedelta(days=14)).isoformat() and asked.get(key) != today.isoformat()):
                todo.append(key)
        got = 0
        for key in todo[:max(0, left)]:
            if time.time() > stop:
                break
            time.sleep(1)
            try:
                have[key] = recording(session, key)
            except Exception as e:  # noqa: BLE001  (asked again next run)
                print(f"videos {session} {key}: {e.__class__.__name__}", file=sys.stderr)
                continue
            asked[key] = today.isoformat()
            got += 1
            left -= 1
        if got:
            with open(path + ".tmp", "w") as f:
                json.dump(have, f, separators=(",", ":"))
            os.replace(path + ".tmp", path)
        print(f"videos {session}: {got} meeting pages read, "
              f"{sum(1 for k, v in have.items() if not k.startswith('_') and v)} with a recording, {len(todo) - got} left")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 300)

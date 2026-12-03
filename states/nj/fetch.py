#!/usr/bin/env python3
"""Download New Jersey's legislative data files into data/nj/: each session's bill database
(DB<year>_TEXT.zip: bills, actions, sponsors, subjects, committees, agendas, roster) and its floor
and committee votes, all from pub.njleg.gov.

Usage: python3 states/nj/fetch.py [first_session]   (default 2018, through the current session)

Sessions start in even years and run two years (2026 = the 2026-27 session). Finished sessions'
files don't change, so they are downloaded only once; the current session's every time.
"""
import json, os, sys, time, urllib.error, urllib.request, zipfile
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.nj import profile as P

FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 2018
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
BASE = "https://pub.njleg.gov"


def files(session):
    """(address, file name) for one session: the database, then floor votes for each year
    (the second year's file also has the January days before the next session) and committee votes."""
    yield f"{BASE}/leg-databases/{session}data/DB{session}_TEXT.zip", f"DB{session}_TEXT.zip"
    for house in "AS":
        for year in (session, session + 1):
            yield f"{BASE}/votes/{house}{year}.zip", f"{house}{year}.zip"
        yield f"{BASE}/votes/C{house}{session}-{session + 1}.zip", f"C{house}{session}-{session + 1}.zip"


def get(url, path):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org data fetch"})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False
            print(f"  retry {attempt + 1}: {url}: {e}", file=sys.stderr)
        except Exception as e:
            print(f"  retry {attempt + 1}: {url}: {e}", file=sys.stderr)
        time.sleep(5 * (attempt + 1))
    else:
        raise SystemExit(f"failed: {url}")
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(body)
    if zipfile.ZipFile(tmp).testzip() is not None:
        raise SystemExit(f"damaged zip: {url}")
    os.replace(tmp, path)
    return True


def registrations():
    """The meetings whose online "Register to Testify" form is open, from the Legislature's Committee Registrations page's
    own source, www.njleg.gov/api/committeeRegisterToTestify/allRegistrations ([dates, meetings]; each meeting
    {"Committee_House": "AHE", "Agenda_Date_Parameter": "2026-12-03-10:00:00", "AgendaTypeDescription": "Meeting", ...},
    the parts of its form's address, /live-proceedings/<date>/<code>/<type>/register-to-testify). One request a run;
    robots.txt allows all. Into data/nj/registrations.json: [[code, date parameter, type], ...]; a failed read keeps the
    last copy. convert.agendas() puts the form's address on the meeting ({"reg": ...})."""
    try:
        req = urllib.request.Request("https://www.njleg.gov/api/committeeRegisterToTestify/allRegistrations",
                                     headers={"User-Agent": "statebilltracker.org data fetch"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.loads(r.read().decode("utf-8"))
        rows = body[1] if isinstance(body, list) and len(body) > 1 and isinstance(body[1], list) else None
        if rows is None:
            raise ValueError("unexpected reply")
    except Exception as e:
        print(f"registrations: {e!r}; kept the last copy")
        return
    out = sorted({(x["Committee_House"], x["Agenda_Date_Parameter"], x.get("AgendaTypeDescription") or "Meeting")
                  for x in rows if isinstance(x, dict) and x.get("Committee_House") and x.get("Agenda_Date_Parameter")})
    path = os.path.join(P.DATA, "registrations.json")
    with open(path + ".tmp", "w") as f:
        json.dump([list(x) for x in out], f)
    os.replace(path + ".tmp", path)
    print(f"registrations.json: {len(out)} meetings with Register to Testify open")


def main():
    os.makedirs(P.DATA, exist_ok=True)
    for session in range(FIRST, CURRENT + 1, 2):
        for url, name in files(session):
            path = os.path.join(P.DATA, name)
            if session < CURRENT and os.path.exists(path):
                continue
            # A second year that hasn't started has no floor votes yet.
            if get(url, path):
                print(f"{name}: {os.path.getsize(path) / 1e6:.1f} MB")
            else:
                print(f"{name}: not published yet")
    # The governor's veto messages (only ones not already saved are downloaded).
    from states.nj import vetoes
    for session in range(FIRST, CURRENT + 1, 2):
        if os.path.exists(os.path.join(P.DATA, f"DB{session}_TEXT.zip")):
            vetoes.main(session)
    # What each current bill does, in the Legislature's words (only documents not read before).
    from states.nj import texts
    texts.main(CURRENT)
    # Past sessions' too, once each, for at most 15 minutes a run (texts.backfill()).
    texts.backfill([s for s in range(FIRST, CURRENT, 2)], 15)
    # What each amendment changed (2026-12-03; states/nj/version_diffs.py): each reprint and its statement read once,
    # the current session and the one before (both pages show it).
    from states.nj import version_diffs
    for session in (CURRENT, CURRENT - 2):
        try:
            version_diffs.run(session, minutes=6 if session == CURRENT else 4)
        except Exception as e:  # noqa: BLE001  (never holds the run back)
            print(f"version diffs {session}: failed ({type(e).__name__}: {e})")
    # Which committee meetings have a recording, once a day (states/nj/videos.py; the bills' "Video" links).
    from states.nj import videos
    try:
        videos.main(CURRENT)
    except Exception as e:
        print(f"videos: {e!r}; kept the last copy")
    # Meetings with the online Register to Testify form open (2026-12-03, the owner: link it where a meeting has it).
    registrations()
    # The current session's legislators, committees and leaders, once a day (it's one request per legislator).
    from states.nj import contacts
    path = os.path.join(P.DATA, f"contacts_{CURRENT}.json")
    today = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    try:
        fresh = json.load(open(path)).get("fetched", "").startswith(today)
    except (OSError, ValueError):
        fresh = False
    if fresh:
        print(f"contacts_{CURRENT}.json: already refreshed today")
    else:
        contacts.main(CURRENT)


if __name__ == "__main__":
    main()

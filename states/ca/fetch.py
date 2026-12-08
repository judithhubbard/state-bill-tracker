#!/usr/bin/env python3
"""Download California's legislative database tables into data/ca/<session>/ (session = its first, odd year).

The Legislature publishes the whole database as zips (states/ca/pubinfo.py reads only the tables out of them):
pubinfo_<year>.zip for each two-year session, refreshed weekly while it's current, and pubinfo_daily_<Day>.zip,
the current session as of each day. Finished sessions are read once; the current one from the newest daily zip
whenever it changes. The governor's veto messages are kept as vetoes.json beside the tables, and the bill texts
(states/ca/texts.py) as digests.json, and the texts states/ca/folded_text.py compares, with its match when a
session has a new law, and each amended bill's versions, with what each amendment changed (states/ca/version_diffs.py).
Then the legislators (states/ca/contacts.py, once a day).

Usage: python3 states/ca/fetch.py [first_session]   (default 2021)
"""
import json, os, sys, time
from datetime import datetime
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ca import profile as P
from states.ca import texts
from states.ca import folded_text as FT
from states.ca import version_diffs as VD
from states.ca.pubinfo import BASE, Zip, head

FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 2021
# The text match's reading (a first copy of a session's texts, the previous session's code) stops 12 minutes into a run
# and a match starts only in the first 15 (one takes about 4 minutes), so a run stays well within its 30.
START = time.time()
LIMIT = float(os.environ.get("FETCH_MINUTES") or 30)
FOLD_UNTIL = START + 60 * min(12, LIMIT - 15)
MATCH_UNTIL = START + 60 * min(15, LIMIT - 12)
# What each amendment changed: its versions are read after the text match's step, until 22 minutes into the run (the
# legislators, about 3 minutes, come last).
VD_UNTIL = START + 60 * min(22, LIMIT - 8)
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
TABLES = ["BILL", "BILL_HISTORY", "BILL_VERSION", "BILL_VERSION_AUTHORS", "BILL_SUMMARY_VOTE", "BILL_DETAIL_VOTE",
          "BILL_MOTION", "BILL_ANALYSIS", "COMMITTEE_HEARING", "COMMITTEE_AGENDA", "DAILY_FILE", "LEGISLATOR",
          "LOCATION_CODE", "VETO_MESSAGE"]


def save(url, stamp, z=None):
    """Read the tables and veto messages out of one zip into the folder of the session it holds."""
    z = z or Zip(url)
    got = z.read([f"{t}_TBL.dat" for t in TABLES])
    if not any(line.count(b"\t") for line in got.get("BILL_TBL.dat", b"").split(b"\n")):
        # A new session's own zip before its first bills (pubinfo_2027.zip of 2026-12-07: only the motion, agenda and
        # legislator tables): nothing to keep yet, as for the daily zip in main(); the next run looks again.
        print(f"{url.rsplit('/', 1)[1]} ({stamp}): no bill table yet ({', '.join(sorted(got)) or 'empty'})")
        return None
    # The session it holds: the newest one its bill table names (a daily zip around a new session's first day, in
    # December of an even year, may hold both; the converter keeps each session's own bills).
    years = {line.split(b"\t")[1].strip(b"`")[:4] for line in got["BILL_TBL.dat"].split(b"\n") if line.count(b"\t")}
    session = max(int(y) for y in years if y.isdigit())
    folder = os.path.join(P.DATA, str(session))
    os.makedirs(folder, exist_ok=True)
    for name, body in got.items():
        with open(os.path.join(folder, name + ".tmp"), "wb") as f:
            f.write(body)
        os.replace(os.path.join(folder, name + ".tmp"), os.path.join(folder, name))
    lobs = [n for n in z.files if n.startswith("VETO_MESSAGE_TBL_") and n.endswith(".lob")]
    vetoes = {n: b.decode("utf-8", "replace") for n, b in z.read(lobs).items()}
    json.dump(vetoes, open(os.path.join(folder, "vetoes.json"), "w"), ensure_ascii=False)
    json.dump({"source": url, "modified": stamp}, open(os.path.join(folder, "source.json"), "w"))
    print(f"{session}: {len(got)} tables, {len(vetoes)} veto messages, from {url.rsplit('/', 1)[1]} ({stamp})")
    read = texts.update(session, z)
    if session >= FT.FIRST:
        # (The versions the text match needs, the new latest ones from what texts.py just read.)
        try:
            FT.update(session, z, read, FOLD_UNTIL)
        except Exception as e:  # (main() tries again at its end)
            print(f"{session}: texts for the text match not read: {e!r}", file=sys.stderr)
    return session


def had(session):
    try:
        return json.load(open(os.path.join(P.DATA, str(session), "source.json")))
    except (OSError, ValueError):
        return None


def main():
    os.makedirs(P.DATA, exist_ok=True)
    # The newest daily zip holds the current session (and, from December of an even year, perhaps the next).
    days = [(head(f"{BASE}/pubinfo_daily_{d}.zip"), d) for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")]
    days = [(parsedate_to_datetime(h[1]), d) for h, d in days if h]
    daily_session = None
    moved_on = False
    if days:
        when, day = max(days)
        url, stamp = f"{BASE}/pubinfo_daily_{day}.zip", when.isoformat()
        known = [had(s) for s in (CURRENT, CURRENT + 2)]
        hit = next((k for k in known if k and k["source"] == url and k["modified"] == stamp), None)
        if hit:
            print(f"{url.rsplit('/', 1)[1]}: unchanged since {stamp}")
        else:
            z = Zip(url)
            if "BILL_TBL.dat" in z.files:
                daily_session = save(url, stamp, z)
            else:
                # The new Legislature's first daily zips (pubinfo_daily_Tue.zip of 2026-12-02: 1.3 MB, only the motion,
                # agenda and legislator tables) have no bills yet: the daily zip has moved on from the session before,
                # whose own zip has its last days.
                moved_on = True
                print(f"{url.rsplit('/', 1)[1]} ({stamp}): no bill table yet ({', '.join(sorted(z.files)) or 'empty'})")
    # Each session's own zip: finished sessions once, and the current one if the daily zip has moved on.
    for session in range(FIRST, CURRENT + 3, 2):
        if session == daily_session:
            continue
        # A copy from the daily zip stays current until the daily zip moves on to the next session (in December
        # of an even year); then this session's own zip has its final days.
        k = had(session)
        if k and "daily" in k["source"] and not daily_session and not moved_on:
            continue
        h = head(f"{BASE}/pubinfo_{session}.zip")
        if not h:
            continue
        stamp = parsedate_to_datetime(h[1]).isoformat()
        if k and (session < CURRENT or k["modified"] == stamp):
            continue
        # (Not a session zip older than the daily copy kept.)
        if k and "daily" in k["source"] and parsedate_to_datetime(h[1]) <= datetime.fromisoformat(k["modified"]):
            continue
        save(f"{BASE}/pubinfo_{session}.zip", stamp)
    # Bill texts not read yet (a session saved before texts were read, or files that didn't match last time), from
    # the zip the tables came from, if it hasn't changed since.
    for session in range(FIRST, CURRENT + 3, 2):
        k = had(session)
        cached = texts.load(session)
        if not k or not any(v not in cached or "xhtml:" in cached[v]["digest"] for v in texts.latest(session)):
            continue
        h = head(k["source"])
        if h and parsedate_to_datetime(h[1]).isoformat() == k["modified"]:
            texts.update(session, Zip(k["source"]))
    # Bills whose text became law inside another bill (states/ca/folded_text.py): the versions still to read and the
    # previous session's code (once a session), within FOLD_UNTIL, then the match when the session has a new law.
    for session in range(FT.FIRST, CURRENT + 3, 2):
        try:
            FT.run(session, FOLD_UNTIL, MATCH_UNTIL)
        except Exception as e:  # never the tables' download: the next run tries again
            print(f"{session}: text match not done: {e!r}", file=sys.stderr)
    # What each amendment changed (states/ca/version_diffs.py): the versions and analyses still to read, then the records.
    for session in range(VD.FIRST, CURRENT + 3, 2):
        try:
            VD.run(session, VD_UNTIL, final=session < CURRENT)
        except Exception as e:  # never the tables' download: the next run tries again
            print(f"{session}: version diffs not done: {e!r}", file=sys.stderr)


def legislators():
    """The current legislators and committees, once a day (about 200 pages)."""
    from states.ca import contacts
    today = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    # (From December of an election year contacts.main() writes the next session's file instead: contacts.py's
    # docstring. One written from the election results isn't fresh: the next run looks again at the houses' lists.)
    for session in (CURRENT + 2, CURRENT):
        try:
            done = json.load(open(os.path.join(P.DATA, f"contacts_{session}.json")))
        except (OSError, ValueError):
            continue
        if done.get("fetched", "").startswith(today) and done.get("source") != contacts.FROM_RESULTS:
            print(f"contacts_{session}.json: already refreshed today")
            return
    try:
        contacts.main(CURRENT)
    except Exception as e:  # a site down for the day: keep yesterday's file
        print(f"contacts not refreshed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
    legislators()
    try:  # the Assembly's and Senate's recorded hearings and floor sessions (2026-12-03), once a day; never breaks the run
        from states.ca import videos
        videos.main()
    except Exception as e:  # noqa: BLE001
        print(f"videos: failed ({type(e).__name__}: {e})", file=sys.stderr)

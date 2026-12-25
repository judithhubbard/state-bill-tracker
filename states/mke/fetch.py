#!/usr/bin/env python3
"""Download the Milwaukee Common Council's ordinances from its Legistar Web API (states/legistar.py; no key; one request a
second as statebilltracker.org; states/mke/NOTES.md). Two types: Ordinance (3) and Charter Ordinance (8). Sessions are
the Council's four-year terms from April (terms.py: 2020-24, 2024-28); a file belongs to the term holding its
introduction date. Terms in the window (states/window.py: any year in it): 2020, 2024.

Each run, for each term:
- matters: every ordinance introduced in the term, its fields as the API gives them.
- each ordinance's details, read when its MatterLastModifiedUtc changed or it was never read, and re-read once a day while
  its newest history row is under 30 days old, once in 14 days for any other bill still open, and once in 60 days for
  the rest (rows are entered late, as New York City's): histories (sorted by their time), sponsors, and the member votes of each vote row (eventitems/<history id>/votes; a history row's id is its meeting
  item's; rows with a pass or fail flag).
- the files of the term before the window still open (data/mke/legistar/older/: they carry into the newest term).
- members (officerecords, persons, bodies), once a day.
- upcoming meetings (events from today for 60 days, with their items), each run.

Into data/mke/legistar/<term>/: matters.json, details/<MatterId>.json; data/mke/legistar/: officerecords.json,
persons.json, bodies.json, events.json, meta.json ({"details": {id: [modified, read time, last action day]}, "people":
time}). A run stops reading details a few minutes before FETCH_MINUTES; the rest come next run. Until every listed bill's
details have been read once, data/mke/incomplete holds Milwaukee back from the build (build_site.sh), as Seattle's.
Usage: python3 states/mke/fetch.py [--minutes N] [term ...]
"""
import json, os, sys, time
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W
from states import legistar as LG
from states.mke import profile as P
from states.mke import convert as C
from states.mke import terms as T

ROOT = os.path.join(P.DATA, "legistar")
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
STARTED = time.time()
TYPES = (3, 8)  # Ordinance, Charter Ordinance (MatterTypeId)
DAY = 86400


def sessions():
    """Terms reaching the window: 2020-24 counts because it runs into 2023 and 2024."""
    first = f"{W.first_year()}-01-01"
    return [s for s in T.starts(date.today().year) if T.term_end(s) >= first]


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def out_of_time(limit):
    return limit and time.time() - STARTED > limit


def matters(c, session):
    start, end = T.inauguration(session), T.inauguration(session + 4)
    types = " or ".join(f"MatterTypeId eq {t}" for t in TYPES)
    return c.all_pages("matters", **{
        "$filter": f"({types}) and MatterIntroDate ge datetime'{start}' and MatterIntroDate lt datetime'{end}'",
        "$orderby": "MatterId"})


def details(c, m):
    mid = m["MatterId"]
    hist = c.get(f"matters/{mid}/histories")
    hist.sort(key=lambda h: (h.get("MatterHistoryActionDate") or "", h.get("MatterHistoryId") or 0))
    votes = {}
    for h in hist:
        if h.get("MatterHistoryPassedFlagName") and h.get("MatterHistoryEventId"):
            try:
                votes[str(h["MatterHistoryId"])] = c.get(f"eventitems/{h['MatterHistoryId']}/votes")
            except LG.LegistarError:
                votes[str(h["MatterHistoryId"])] = None
    return {"histories": hist, "sponsors": c.get(f"matters/{mid}/sponsors"), "votes": votes,
            "read": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def due(m, meta, now):
    """Why this bill's details should be read now, or ""."""
    had = meta.get(str(m["MatterId"]))
    if not had:
        return "new"
    mod, read = had[0], had[1]
    if (m.get("MatterLastModifiedUtc") or "") != mod:
        return "changed"
    age = now - datetime.fromisoformat(read).timestamp()
    last = (had[2] if len(had) > 2 else "") or ""
    if last and last >= (date.today() - timedelta(days=30)).isoformat() and age > DAY:
        return "recent"
    open_ = (m.get("MatterStatusName") or "") not in ("Passed", "Placed On File", "Dead")
    if open_ and age > 14 * DAY:
        return "open"
    if age > 60 * DAY:
        return "refresh"
    return ""


def main(args):
    limit = BUDGET
    if "--minutes" in args:
        i = args.index("--minutes")
        limit = float(args[i + 1]) * 60
        args = args[:i] + args[i + 2:]
    want = [int(a) for a in args] or sessions()
    c = LG.Client("milwaukee")
    meta_path = os.path.join(ROOT, "meta.json")
    meta = load(meta_path, {"details": {}, "people": ""})
    now = time.time()

    # Members, once a day.
    if not meta.get("people") or now - datetime.fromisoformat(meta["people"]).timestamp() > DAY:
        orc = c.all_pages("officerecords", **{"$filter": f"OfficeRecordEndDate ge datetime'{min(sessions())}-01-01'"})
        save(os.path.join(ROOT, "officerecords.json"), orc)
        save(os.path.join(ROOT, "bodies.json"), c.all_pages("bodies"))
        ids = sorted({r["OfficeRecordPersonId"] for r in orc if r.get("OfficeRecordBodyName") == "COMMON COUNCIL"})
        try:
            save(os.path.join(ROOT, "persons.json"), [c.get(f"persons/{i}") for i in ids])
        except LG.LegistarError as e:
            print(f"members' records not read ({e}): the last copy kept")
        meta["people"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        save(meta_path, meta)

    # Upcoming meetings, each run.
    today = date.today().isoformat()
    until = (date.today() + timedelta(days=60)).isoformat()
    evs = c.all_pages("events", **{"$filter": f"EventDate ge datetime'{today}' and EventDate lt datetime'{until}'",
                                    "$orderby": "EventDate"})
    for e in evs:
        if e.get("EventAgendaStatusName") != "Deferred":
            try:
                e["_items"] = [{k: i.get(k) for k in ("EventItemMatterId", "EventItemMatterFile", "EventItemTitle", "EventItemAgendaSequence", "EventItemActionName")}
                               for i in c.get(f"events/{e['EventId']}/eventitems") if i.get("EventItemMatterId")]
            except LG.LegistarError as x:
                print(f"  meeting {e.get('EventId')}: {x}")
                e["_items"] = []
    save(os.path.join(ROOT, "events.json"), evs)

    read = 0
    for s in want + (["older"] if not args else []):
        if s == "older":
            # (The term before the window's files still open: they carry into the newest term, convert.py's
            # load_session(); 2019's file 191677 was placed on file in 2026.)
            ms = [m for m in matters(c, min(sessions()) - 4) if (m.get("MatterStatusName") or "") not in ("Passed", "Placed On File", "Dead")]
        else:
            ms = matters(c, s)
        save(os.path.join(ROOT, str(s), "matters.json"), ms)
        # (The routine ordinances, left out of the site by convert.py's ROUTINE: listed, their details not read.)
        todo = [(due(m, meta["details"], now), m) for m in ms if not C.ROUTINE.search(m.get("MatterTitle") or "")]
        order = {"new": 0, "changed": 1, "recent": 2, "open": 3, "refresh": 4}
        todo = sorted([(w, m) for w, m in todo if w], key=lambda x: (order[x[0]], -(x[1]["MatterId"])))
        print(f"{s}: {len(ms)} ordinances; {len(todo)} to read ({', '.join(f'{k} {sum(1 for w, _ in todo if w == k)}' for k in order)})", flush=True)
        n = 0
        for w, m in todo:
            if out_of_time(limit):
                print(f"  stopped for time: {len(todo) - n} left this term")
                break
            try:
                d = details(c, m)
            except LG.LegistarError as e:
                print(f"  {m.get('MatterFile')}: {e}")
                continue
            save(os.path.join(ROOT, str(s), "details", f"{m['MatterId']}.json"), d)
            hd = [h.get("MatterHistoryActionDate") or "" for h in d["histories"]]
            meta["details"][str(m["MatterId"])] = [m.get("MatterLastModifiedUtc") or "", d["read"], max(hd)[:10] if hd else ""]
            read += 1
            n += 1
            if read % 25 == 0:
                save(meta_path, meta)
        save(meta_path, meta)
        if out_of_time(limit):
            break

    # (Every listed bill read at least once, or data/mke/incomplete keeps a partial Milwaukee out of the build.)
    never = 0
    for s in sessions() + ["older"]:
        ms = load(os.path.join(ROOT, str(s), "matters.json"), None if s != "older" else [])
        never += 1 if ms is None else sum(1 for m in ms if str(m["MatterId"]) not in meta["details"] and not C.ROUTINE.search(m.get("MatterTitle") or ""))
    marker = os.path.join(P.DATA, "incomplete")
    if never:
        open(marker, "w").write(f"{never} ordinances not read yet\n")
        print(f"{never} ordinances not read yet: data/mke/incomplete")
    elif os.path.exists(marker):
        os.remove(marker)
    open(os.path.join(P.DATA, "last_checked"), "w").write(datetime.now(timezone.utc).isoformat(timespec="seconds"))
    print(f"read {read} ordinances' details; {LG.summary(c)}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])

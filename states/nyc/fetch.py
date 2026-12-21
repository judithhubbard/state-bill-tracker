#!/usr/bin/env python3
"""Download the New York City Council's local law bills ("Introductions") from its Legistar Web API (states/legistar.py;
notes/nyc-council-survey.md). Sessions are Council terms (profile.py: 2022-23, 2024-25, 2026-29); bills are numbered
afresh each session ("Int 1252-2026", the suffix the year it was introduced) and die on December 31 of its last year
("Filed (End of Session)"). Sessions in the window (states/window.py: any year in it): 2022, 2024, 2026.

Each run, for each session:
- matters: every Introduction introduced in the session (one or two pages), its fields as the API gives them.
- each bill's details, read when its MatterLastModifiedUtc changed or it was never read, and re-read (rows are entered
  late and change without the bill's date changing: the survey, item 7) once a day while its newest history row is under
  30 days old, and once in 14 days for any other bill of the current session: histories (sorted by their time),
  sponsors, attachments (names and links), and the member votes of each vote row (eventitems/<history id>/votes; a
  history row's id is its meeting item's).
- members (officerecords, persons for phones and offices, bodies), once a day.
- upcoming meetings (events from today for 60 days, with their items), each run.

Into data/nyc/legistar/<session>/: matters.json, details/<MatterId>.json; data/nyc/legistar/: officerecords.json,
persons.json, bodies.json, events.json, meta.json ({"details": {id: [modified, read time]}, "people": time}).
A run stops reading details a few minutes before FETCH_MINUTES; the rest come next run (the first copy: ~14,000 requests,
about four hours, so several runs).
Usage: python3 states/nyc/fetch.py [--minutes N] [session ...]
"""
import json, os, sys, time
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W
from states import legistar as LG
from states.nyc import profile as P

ROOT = os.path.join(P.DATA, "legistar")
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
STARTED = time.time()
# History rows whose meeting item carries a roll call (the survey: the history's own roll-call fields are always empty).
VOTE_ROWS = {"Approved by Committee", "P-C Item Approved by Comm", "Approved by Council", "Overridden by Council",
             "Disapproved by Committee", "Disapproved by Council", "Failed by Committee", "Failed by Council"}
DAY = 86400


def sessions():
    """The sessions in the window (profile.py's terms: 2022-23, 2024-25, 2026-29): any of whose years is in it."""
    first = W.first_year()
    return [s for s in P.starts(date.today().year) if P.session_end(s) >= first]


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
    start, end = f"{session}-01-01", f"{P.session_end(session) + 1}-01-01"
    return c.all_pages("matters", **{
        "$filter": f"MatterTypeName eq 'Introduction' and MatterIntroDate ge datetime'{start}' and MatterIntroDate lt datetime'{end}'",
        "$orderby": "MatterId"})


def details(c, m):
    mid = m["MatterId"]
    hist = c.get(f"matters/{mid}/histories")
    hist.sort(key=lambda h: (h.get("MatterHistoryActionDate") or "", h.get("MatterHistoryId") or 0))
    votes = {}
    for h in hist:
        if (h.get("MatterHistoryActionName") or "").strip() in VOTE_ROWS:
            try:
                votes[str(h["MatterHistoryId"])] = c.get(f"eventitems/{h['MatterHistoryId']}/votes")
            except LG.LegistarError:
                votes[str(h["MatterHistoryId"])] = None
    return {"histories": hist, "sponsors": c.get(f"matters/{mid}/sponsors"),
            "attachments": c.get(f"matters/{mid}/attachments"), "votes": votes,
            "read": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def due(m, meta, current, now):
    """Why this bill's details should be read now, or ""."""
    had = meta.get(str(m["MatterId"]))
    if not had:
        return "new"
    mod, read = had[0], had[1]  # (and had[2], the last action's day: below)
    if (m.get("MatterLastModifiedUtc") or "") != mod:
        return "changed"
    age = now - datetime.fromisoformat(read).timestamp()
    last = (had[2] if len(had) > 2 else "") or ""
    if last and last >= (date.today() - timedelta(days=30)).isoformat() and age > DAY:
        return "recent"
    if current and age > 14 * DAY:
        return "fortnight"
    return ""


def main(args):
    limit = BUDGET
    if "--minutes" in args:
        i = args.index("--minutes")
        limit = float(args[i + 1]) * 60
        args = args[:i] + args[i + 2:]
    want = [int(a) for a in args] or sessions()
    c = LG.Client("nyc")
    meta_path = os.path.join(ROOT, "meta.json")
    meta = load(meta_path, {"details": {}, "people": ""})
    now = time.time()

    # Members, once a day.
    if not meta.get("people") or now - datetime.fromisoformat(meta["people"]).timestamp() > DAY:
        orc = c.all_pages("officerecords", **{"$filter": f"OfficeRecordEndDate ge datetime'{min(sessions())}-01-01'"})
        save(os.path.join(ROOT, "officerecords.json"), orc)
        save(os.path.join(ROOT, "bodies.json"), c.all_pages("bodies"))
        ids = sorted({r["OfficeRecordPersonId"] for r in orc if r.get("OfficeRecordBodyName") == "City Council"})
        # (Members' phones and offices. 2026-12-21: refused (HTTP 403) from GitHub's machines though it answers from the
        # owner's computer: the run goes on with the last copy rather than stopping; not worked around: NOTES.md.)
        try:
            save(os.path.join(ROOT, "persons.json"), [c.get(f"persons/{i}") for i in ids])
        except LG.LegistarError as e:
            print(f"members' phones and offices not read ({e}): the last copy kept")
        meta["people"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        save(meta_path, meta)

    # Upcoming meetings, each run.
    today = date.today().isoformat()
    until = (date.today() + timedelta(days=60)).isoformat()
    evs = c.all_pages("events", **{"$filter": f"EventDate ge datetime'{today}' and EventDate lt datetime'{until}'",
                                    "$orderby": "EventDate"})
    for e in evs:
        if e.get("EventAgendaStatusName") != "Deferred":
            e["_items"] = [{k: i.get(k) for k in ("EventItemMatterId", "EventItemMatterFile", "EventItemTitle", "EventItemAgendaSequence")}
                           for i in c.get(f"events/{e['EventId']}/eventitems") if i.get("EventItemMatterId")]
    save(os.path.join(ROOT, "events.json"), evs)

    current = max(sessions())
    read = 0
    for s in want:
        ms = matters(c, s)
        save(os.path.join(ROOT, str(s), "matters.json"), ms)
        todo = [(due(m, meta["details"], s == current, now), m) for m in ms]
        order = {"new": 0, "changed": 1, "recent": 2, "fortnight": 3}
        todo = sorted([(w, m) for w, m in todo if w], key=lambda x: (order[x[0]], -(x[1]["MatterId"])))
        print(f"{s}: {len(ms)} bills; {len(todo)} to read ({', '.join(f'{k} {sum(1 for w, _ in todo if w == k)}' for k in order)})")
        for w, m in todo:
            if out_of_time(limit):
                print(f"  stopped for time: {len(todo) - read} left this session")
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
            if read % 25 == 0:
                save(meta_path, meta)
        save(meta_path, meta)
        if out_of_time(limit):
            break
    open(os.path.join(P.DATA, "last_checked"), "w").write(datetime.now(timezone.utc).isoformat(timespec="seconds"))
    print(f"read {read} bills' details; {LG.summary(c)}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])

#!/usr/bin/env python3
"""Rhode Island's bills from Open States' public-domain CSV bulk files (the owner's plan of 2026-12-27 to move the
LegiScan states off LegiScan: its terms bar reselling its data; Open States' bulk files are public domain), turned into
the folders LegiScan's downloads make, so states/ri/convert.py and states/legiscan_convert.py read them unchanged, as
Maine's (states/me/openstates_source.py). LegiScan's copy (data/ri/legiscan/) is kept, never deleted; profile.py's
SOURCE says which one the site is built from (states/ri/NOTES.md, "Open States as the source").

Download (`python3 states/ri/openstates_source.py [--minutes N]`, in the LegiScan job): once a day one API request (the
jurisdiction's sessions and their bulk files' names, states/openstates_actions.py's sessions_of(); the owner's free key,
OPENSTATES_API_KEY or ~/.openstates_api_key, never printed), then each regular session in the window (states/window.py)
whose CSV file (data.openstates.org/csv/latest/, no API request) has a new name or "updated_at" is downloaded. Open
States reads the General Assembly's site twice a day and rebuilds a file about 23:00 UTC on days its data changed, so the
copy is up to a day behind. Kept in data/ri/openstates/:
- tables_<year>.json.gz: the tables the records are made from (states/openstates_tables.py), so a change here rebuilds
  the folders without a download;
- <year>.json.gz: the history lines alone, in states/openstates_actions.py's shape (what its merge() adds to LegiScan's
  records while LegiScan's copy is the source; this module writes it, so the LegiScan job no longer runs
  openstates_actions.py for Rhode Island);
- people.json: who each Open States person id is (states/openstates_tables.py's refresh_people(); data/ri/ in the Open
  States people repository), else Open States' list of current legislators (data/ri/openstates_people.csv, contacts.py's
  copy);
- <year>/: the LegiScan-shaped folder (meta.json, bill/H7183.json, vote/<id>.json, people/<id>.json), rewritten only
  where a file changed.

How Open States' records are made into LegiScan's shape (each checked against LegiScan's copy of 2025 and 2026:
states/ri/NOTES.md):
- numbers "HB 7183" -> "H7183", "SR 2001" -> "S2001"; bills "B"; resolutions "JR" when the title is a joint
  resolution's, else "R" (convert.py keeps bills and the joint resolutions amending the Constitution);
- title and description as LegiScan writes them (2,983 of 3,017 records of 2026 the same; the rest differ in spacing or a
  summary Open States has newer): an act "AN ACT RELATING TO <HEADING>" with the General Assembly's summary (the
  abstract) is title <summary>, description "<HEADING> - <summary>"; a local act's ("AN ACT AUTHORIZING THE CITY OF
  ...") title is the act's own words, its description the summary; a resolution's title is its own words with the
  summary in brackets;
- history: each line's "01/21/2026 " date prefix taken off and its spacing made single, as LegiScan writes them; the
  house: the floor's lines their house, a committee's lines (Open States files them under the legislature) the house the
  bill is in (the last referral or floor line), the governor's the house the bill started in (as LegiScan files them);
- hearings: LegiScan's calendar for each bill is made from the history's "Scheduled for hearing and/or consideration
  (03/11/2026)" lines (a "Hearing" on that day, the committee the bill was last referred to), so agendas come from the
  same lines (Open States has no Rhode Island events);
- sponsors: Open States lists them in reverse and marks every one primary; reversed, the first is the primary sponsor and
  the rest cosponsors, as LegiScan's and the General Assembly's lists;
- roll calls: floor votes only (Open States has none of the committees': Senate committee votes are lost, states/ri/
  NOTES.md); the motion as LegiScan writes it ("PASSAGE" -> "Passage", "IN CONCURRENCE" -> "Passage In Concurrence",
  "AS AMENDED" -> "Passage As Amended", amendments "Approval Of Amendment"); yes, no and other as Yea, Nay and NV; a voter
  with no person id takes the id of the one member of that house with that family name who sat that year, else a
  made-up one from the name ("ri:S:Appollonio, Jr.");
- texts: the bill's one version Open States lists (the latest: "Introduced", or "Amended" for a "SUB A"), at its address
  on webserver.rilegislature.gov.
"""
import collections, glob, json, os, re, sys, time, urllib.error, urllib.parse, zipfile
from datetime import date, datetime, timezone

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import window as W
from states import openstates_tables as OT
import openstates_people as OP
from states.openstates_tables import read_json, write_gz, write_if_changed, tables_from_zip, wanted_ids
from states.ri import profile as P

BASE = os.path.join(P.DATA, "openstates")
CSV_URL = "https://data.openstates.org/csv/latest/"
PEOPLE_CSV = os.path.join(P.DATA, "openstates_people.csv")
# Bumped when the shape made here changes: every folder is made again from the saved tables.
VERSION = 6


def key_of(ident):
    """Open States' session identifier ("2026") -> our session key (2026), or None for a special session."""
    return int(ident) if re.fullmatch(r"\d{4}", ident or "") else None


def folder(key):
    return os.path.join(BASE, str(key))


def tables_path(key):
    return OT.tables_path(BASE, key)


def people_db():
    return OT.people_db(BASE)


def refresh_people(wanted, deadline):
    return OT.refresh_people("ri", BASE, PEOPLE_CSV, wanted, deadline)


clean = OT.clean


def person_record(pid, p, key, house_hint):
    """LegiScan's person shape for one Open States person in the General Assembly of the year `key`."""
    return OT.person_record(pid, p, f"{key}-01-01", f"{key}-12-31", house_hint)


# ---------------------------------------------------------------- one record

def number_of(ident):
    m = re.fullmatch(r"([HS])([BR])\s*0*(\d+)", clean(ident))
    return (f"{m.group(1)}{m.group(3)}", m.group(2)) if m else (None, None)


def texts_of(t, abstract):
    """(title, description) as LegiScan writes them (the module's docstring)."""
    T = re.sub(r"\s*--\s*", " -- ", clean(t))
    a = clean(abstract)
    if not a:
        # (2023's and 2024's files have no abstracts: the summary is in the title, in brackets, sometimes cut short
        # without its closing bracket: "AN ACT RELATING TO INSURANCE -- ... (Requires insurers to provide ...)".)
        m = re.match(r"^(.*?)\s+\(([A-Z][a-z].*?)\)?$", T)
        if m:
            T, a = m.group(1), m.group(2)
    if re.match(r"(?:JOINT |CONCURRENT )?RESOLUTION|(?:HOUSE|SENATE)(?: CONCURRENT)? RESOLUTION", T):
        return T + (f" ({a})" if a else ""), T.title() + (f" ({a})" if a else "")
    m = re.match(r"AN ACT RELATING TO (.+)$", T)
    if m:
        return a or m.group(1), m.group(1).replace(" - ", " -- ") + (f" - {a}" if a else "")
    t2 = re.sub(r"^AN ACT (?:TO )?", "", T)
    return t2, a or t2


REFER = re.compile(r"(?:Introduced, referred to|Referred to|Committee transferred to|(?:House|Senate) voted to recommit to)\s+((?:House|Senate)\s+.+)$")
SCHEDULED = re.compile(r"Scheduled for (hearing(?: and/or consideration)?|consideration)\s*\((\d\d)/(\d\d)/(\d{4})\)", re.I)


def history(b, origin):
    """(LegiScan-shaped history lines, hearing calendar entries)."""
    out, cal = [], []
    house, comm = origin, None
    for order, day, org, desc, cls in b["actions"]:
        t = clean(re.sub(r"^\s*\d\d/\d\d/\d{4}\s+", "", desc or ""))
        if not t:
            continue
        m = re.match(r"(?:Introduced, referred to |Referred to |Committee transferred to |Placed on (?:the )?)?(House|Senate)\b", t)
        named = {"House": "H", "Senate": "S"}[m.group(1)] if m else None
        if org == "lower":
            ch = "H"
        elif org == "upper":
            ch = "S"
        elif org == "executive":
            ch = origin
        else:
            ch = named or house
        if org in ("lower", "upper"):
            house = ch
        if named and org != "executive":
            house = named
        r = REFER.match(t)
        if r:
            comm = r.group(1)
        s = SCHEDULED.match(t)
        if s and comm:
            when = f"{s.group(4)}-{s.group(2)}-{s.group(3)}"
            kind = "Consideration" if s.group(1).lower() == "consideration" else "Hearing"
            cal.append({"type_id": 1, "type": "Hearing", "date": when, "time": "00:00", "location": "",
                        "description": f"{comm} {kind}", "event_hash": ""})
        out.append({"date": day[:10], "action": t, "chamber": ch, "chamber_id": 0, "importance": 0})
    return out, cal


def motion(m):
    """Open States' motion as LegiScan's desc."""
    x = clean(m).lower()
    if x == "passage":
        return "Passage"
    if x in ("in concurrence", "passage in concurrence"):
        return "Passage In Concurrence"
    if x in ("as amended", "passage as amended"):
        return "Passage As Amended"
    if x in ("passage of amendment", "approval of amendment"):
        return "Approval Of Amendment"
    if re.search(r"\bof the governor\.?$", x):
        return "Override Of The Governor's Veto"
    if x in ("reconsideration", "ruling of the chair"):
        return clean(m).title()
    # (A title's words or an agenda item where the clerk's report has the bill's name: a floor passage.)
    return "Passage"


def documents(b):
    texts = []
    for note, cls, day, urls in b["versions"]:
        url = next((u for u in urls if u), "")
        if not url:
            continue
        url = re.sub(r"^http://", "https://", url)
        kind = "Amended" if re.search(r"\bSUB\s+[A-Z]\b|as amended", note, re.I) else "Introduced"
        texts.append({"date": day or "", "type": kind, "state_link": url, "text_hash": "", "note": clean(note)})
    return texts


def build(key, tables=None, db=None):
    """data/ri/openstates/<key>/ from the saved tables. Returns the number of files written."""
    tables = tables or read_json(tables_path(key))
    if not tables:
        return 0
    db = db if db is not None else people_db()
    persons = db.get("people") or {}
    out_dir = folder(key)
    meta_in = tables.get("_meta") or {}
    end = meta_in.get("end_date") or ""
    sine_die = bool(end) and end < date.today().isoformat()
    session = {"session_id": f"os{key}", "state_id": 39, "year_start": key, "year_end": key, "prefile": 0,
               "sine_die": int(sine_die), "prior": 0, "special": 0, "session_tag": "Regular Session",
               "session_title": f"{key} Regular Session", "session_name": f"{key} Regular Session"}
    lo, hi = f"{key}-01-01", f"{key}-12-31"
    sat = OT.sat_in(persons, lo, hi)
    house_of_vote = {"lower": "H", "upper": "S"}
    hint = {}
    for v in tables["votes"].values():
        for opt, name, pid in v["people"]:
            if pid:
                hint.setdefault(pid, house_of_vote.get(v["org"], ""))
    # The year's members, for a name with no id: family name -> ids, by house.
    family = {}
    for pid, hs in sat.items():
        p = persons[pid]
        fam = re.sub(r"[^a-z]", "", (p.get("family") or (clean(p.get("name")).split() or [""])[-1]).lower())
        for h in hs:
            family.setdefault((h, fam), set()).add(pid)
    name_ids = {}
    for v in tables["votes"].values():
        h = house_of_vote.get(v["org"], "")
        for opt, name, pid in v["people"]:
            if pid:
                name_ids.setdefault((h, name), set()).add(pid)

    def match(name, h):
        ids = name_ids.get((h, name)) or set()
        if len(ids) == 1:
            return next(iter(ids))
        fam = re.sub(r",?\s+(?:Jr|Sr|II|III|IV)\.?$", "", clean(name)).split(",")[0].strip().lower()
        # (Letters only, the whole family name first: the reports' "Shallcross Smith" is Open States' "Shallcross-Smith".)
        whole = re.sub(r"[^a-z]", "", fam)
        if any(family.get((x, whole)) for x in ([h] if h else ["H", "S"])):
            fam = whole
        else:
            fam = re.sub(r"[^a-z]", "", fam.split()[-1]) if fam else ""
        hits = set().union(*(family.get((x, fam), set()) for x in ([h] if h else ["H", "S"])))
        return next(iter(hits)) if len(hits) == 1 else None
    recs = {}

    def person(pid, h, fallback):
        if pid not in recs:
            p = persons.get(pid)
            if p:
                recs[pid] = person_record(pid, p, key, hint.get(pid) or h)
            else:
                nm = clean(fallback)
                recs[pid] = {"people_id": pid, "name": nm, "first_name": "", "middle_name": "",
                             "last_name": nm.split(",")[0].split()[-1] if nm else "", "suffix": "", "nickname": "",
                             "party": "", "role": {"H": "Rep", "S": "Sen"}.get(h, ""), "district": ""}
        return recs[pid]

    number, kinds = {}, {}
    for bid, b in tables["bills"].items():
        num, kind = number_of(b["identifier"])
        if num:
            number[bid], kinds[bid] = num, kind
    # (A bill made a resolution by a substitute is two records in Open States' file under one number, "HB 5502" with
    # the lines up to "Proposed Substitute" and "HR 5502" with all of them, the same sponsors: 4-7 numbers a year.
    # LegiScan's one record is the later; here too the record with more lines is kept, with both records' roll calls.)
    keep, alias = {}, {}
    for bid, num in number.items():
        other = keep.get(num)
        if other is None:
            keep[num] = bid
            continue
        a, b = (other, bid) if len(tables["bills"][other]["actions"]) >= len(tables["bills"][bid]["actions"]) else (bid, other)
        keep[num], alias[b] = a, a
    number = {bid: num for num, bid in keep.items()}
    hists = {bid: history(tables["bills"][bid], num[0]) for bid, num in number.items()}
    rolls = []  # [(order, roll without its id, members)]
    for vid, v in sorted(tables["votes"].items(), key=lambda kv: (kv[1]["date"], kv[1]["org"], kv[0])):
        v = dict(v, bill=alias.get(v["bill"], v["bill"]))
        # (The house from who voted: Open States files some of the House's votes on Senate bills under the Senate, S 1145
        # of 2025's 60-0 on 2025-06-20; else from the organization; a roll call of more than 38 is the House's.)
        seats = collections.Counter(h for _, _, pid in v["people"] if pid and len(sat.get(pid) or ()) == 1 for h in sat[pid])
        # (More than the Senate's 38 is the House whatever the ids say: two of the House's 75 on H 7220 of 2024-06-05 carry
        # senators' ids, 178 such roll calls of 2024.)
        h = "H" if sum(v["counts"].values()) > 38 else (seats.most_common(1)[0][0] if seats else house_of_vote.get(v["org"]))
        if v["bill"] not in number or not h:
            continue
        members = []
        for opt, name, pid in v["people"]:
            pid = pid or match(name, h) or f"ri:{h}:{clean(name)}"
            person(pid, h, name)
            members.append({"people_id": pid, "vote_id": {"yes": 1, "no": 2}.get(opt, 3),
                            "vote_text": {"yes": "Yea", "no": "Nay"}.get(opt, "NV")})
        c = v["counts"]
        roll = {"bill_id": v["bill"], "date": v["date"], "desc": motion(v["motion"]),
                "yea": c.get("yes", 0), "nay": c.get("no", 0), "nv": c.get("other", 0), "absent": 0,
                "total": c.get("yes", 0) + c.get("no", 0) + c.get("other", 0),
                "passed": 1 if v["result"] == "pass" else 0, "chamber": h, "chamber_id": 0}
        rolls.append(((v["date"], h, 0, vid), roll, members))
    # The General Assembly's own roll calls (states/ri/rollcalls.py) replace Open States' on each day they were read whole.
    from states.ri import rollcalls as RC
    rolls = RC.merge(key, rolls, {num: bid for bid, num in number.items()}, {bid: hists[bid][0] for bid in number},
                     sat, persons, lambda name, h: match(name, h), person)
    votes_of, vote_files = {}, {}
    for i, (_, roll, members) in enumerate(sorted(rolls, key=lambda x: x[0]), 1):
        rid = 1_000_000 * (key - 2000) + i  # (an int, ordered by day, as LegiScan's roll_call_id)
        roll = dict(roll, roll_call_id=rid)
        vote_files[rid] = dict(roll, votes=members)
        votes_of.setdefault(roll["bill_id"], []).append(roll)
    bills = {}
    for bid, num in number.items():
        b = tables["bills"][bid]
        origin = num[0]
        hist, cal = hists[bid]
        title, desc = texts_of(b["title"], b.get("abstract"))
        kind = "B" if kinds[bid] == "B" else ("JR" if title.startswith("JOINT RESOLUTION") else "R")
        sponsors = []
        for k, (name, pid, primary, cls) in enumerate(b["sponsors"][::-1], 1):
            pid = pid or match(name, origin) or f"ri:sponsor:{clean(name)}"
            p = person(pid, origin, name)
            sponsors.append(dict(p, sponsor_type_id=1 if k == 1 else 2, sponsor_order=k, committee_sponsor=0))
        last = max((a["date"] for a in hist), default="")
        bills[num] = {"bill_id": bid, "change_hash": "", "session_id": session["session_id"], "session": session,
                      "url": f"https://openstates.org/ri/bills/{key}/{num}/",
                      "state_link": "https://status.rilegislature.gov/",
                      "completed": 0, "status": 0, "status_date": last, "progress": [], "state": "RI", "state_id": 39,
                      "bill_number": num, "bill_type": kind, "bill_type_id": "1", "body": origin, "body_id": 0,
                      "current_body": next((a["chamber"] for a in reversed(hist) if a["chamber"] in ("H", "S")), origin),
                      "current_body_id": 0, "title": title, "description": desc, "pending_committee_id": 0,
                      "committee": [], "referrals": [], "history": hist, "sponsors": sponsors, "sasts": [],
                      "subjects": [{"subject_id": 0, "subject_name": s} for s in b["subject"]], "texts": documents(b),
                      "votes": sorted(votes_of.get(bid, []), key=lambda r: r["roll_call_id"]), "amendments": [],
                      "supplements": [], "calendar": cal, "source": "openstates"}
    return OT.write_folder(out_dir, bills, vote_files, recs, session, meta_in, VERSION)


def folders():
    """{session: folder} of the built sessions (states/openstates_tables.py's folders())."""
    return OT.folders(BASE)


def fetch(minutes=8):
    from states import openstates_actions as OSA
    deadline = time.time() + minutes * 60
    OT.fetch_files("ri", BASE, key_of, lambda key: key >= W.first_year(date.today()), deadline)
    all_tables = OT.saved_tables(BASE)
    ids = set().union(*(wanted_ids(t) for t in all_tables.values() if t)) if all_tables else set()
    if not os.path.exists(PEOPLE_CSV):
        try:
            body = OP.download("ri")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
            if body and body.startswith(b"id,"):
                with open(PEOPLE_CSV, "wb") as f:
                    f.write(body)
        except (urllib.error.URLError, OSError):
            pass
    db = refresh_people(ids, deadline + 120)
    for k, t in all_tables.items():
        if t:
            print(f"ri {k}: folder {folder(k)}: {build(k, t, db)} files written", flush=True)


def main(argv):
    minutes = 8
    if "--minutes" in argv:
        minutes = float(argv[argv.index("--minutes") + 1])
    if "--from-zip" in argv:
        # Local test: python3 states/ri/openstates_source.py --from-zip 2026 /path/RI_2026_csv_....zip
        i = argv.index("--from-zip")
        key, path = int(argv[i + 1]), argv[i + 2]
        tables = tables_from_zip(open(path, "rb").read())
        tables["_meta"] = {"file": os.path.basename(path), "updated_at": "", "read": "local", "end_date": f"{key}-06-30"}
        write_gz(tables_path(key), tables)
        print(f"ri {key}: {len(tables['bills'])} records from {path}")
        return
    if "--build" in argv:
        keys = sorted(int(m.group(1)) for f in os.listdir(BASE) if (m := re.fullmatch(r"tables_(\d+)\.json\.gz", f)))
        tables = {k: read_json(tables_path(k)) for k in keys}
        db = refresh_people(set().union(*(wanted_ids(t) for t in tables.values())), time.time() + minutes * 60) \
            if "--people" in argv else people_db()
        for k in keys:
            print(f"ri {k}: {build(k, tables[k], db)} files written")
        return
    fetch(minutes)


if __name__ == "__main__":
    main(sys.argv[1:])

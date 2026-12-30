#!/usr/bin/env python3
"""Tennessee's bills from Open States' public-domain CSV bulk files (the owner's plan of 2026-12-27 to move the LegiScan
states off LegiScan), turned into the folders LegiScan's downloads make, so states/tn/convert.py and
states/legiscan_convert.py read them unchanged, as Maine's and Rhode Island's (states/ri/openstates_source.py; the
shared parts in states/openstates_tables.py). LegiScan's copy (data/tn/legiscan/) is kept, never deleted; profile.py's
SOURCE says which one the site is built from (states/tn/NOTES.md, "Open States as the source").

Download (`python3 states/tn/openstates_source.py [--minutes N]`, in the LegiScan job): once a day one API request (the
sessions and their files' names; the owner's free key, never printed), then each regular session in the window whose CSV
file changed (data.openstates.org/csv/latest/). Kept in data/tn/openstates/: tables_<year>.json.gz, <year>.json.gz (the
history lines states/openstates_actions.py's merge() adds while LegiScan's copy is the source), people.json, and
<year>/ (meta.json, bill/HB134.json, vote/<id>.json, people/<id>.json). Keys are the General Assembly's first year (the
114th is 2025).

How Open States' records are made into LegiScan's shape (checked against LegiScan's copy of 2025-26: states/tn/NOTES.md):
- numbers "HB 134" -> "HB134"; bills "B", joint resolutions "JR", resolutions "R";
- the summary: Open States' title is "<subject> - <the General Assembly's summary> -" ("Local Education Agencies - As
  enacted, requires ... - Amends TCA Title 49. -"): the summary is LegiScan's description (8,995 of 9,092 the same), the
  subject its one subject (Open States' subject list splits it at its commas: "Courts", "Supreme Court of Tennessee" for
  "Courts, Supreme Court of Tennessee");
- the caption ("AN ACT to amend Tennessee Code Annotated, Title 49, relative to student nutrition."): not in Open States'
  files. LegiScan's caption is kept where its copy has the bill (CC BY, already downloaded); a bill it doesn't have has
  none (convert.py's title comes from the summary; its summary line is then empty);
- companions from the file's related bills ("companion"), as LegiScan's sasts ("Crossfiled");
- history: the lines as written, each day's in the reverse of Open States' order (LegiScan's), the house from each line's
  organization (the governor's lines and "Pub. Ch." filed
  under none, as LegiScan does);
- sponsors: the prime sponsor only (Open States' file has no co-sponsors: lost, states/tn/NOTES.md);
- roll calls: the committees' and the floor's, the motion as LegiScan's desc ("HOUSE EDUCATION COMMITTEE: Rec. for pass.
  ...", "FLOOR VOTE: ..."), only those dated within the General Assembly's two years that name their voters or count
  any (Open States' file also hangs on some bills roll calls of earlier General Assemblies' bills of the same number, and
  empty entries for a placement on a calendar); yes, no and not voting as Yea, Nay and NV;
- no extraordinary sessions (Open States keeps them as their own sessions; LegiScan's inline 6001 ... blocks stay the
  source of those until they're read here too).
"""
import collections, os, re, sys, time, urllib.error
from datetime import date

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import window as W
from states import openstates_tables as OT
import openstates_people as OP
from states.openstates_tables import read_json, wanted_ids, clean
from states.tn import profile as P

BASE = os.path.join(P.DATA, "openstates")
PEOPLE_CSV = os.path.join(P.DATA, "openstates_people.csv")
VERSION = 2


def key_of(ident):
    """Open States' session identifier ("114") -> our key (2025), or None for an extraordinary session ("1141S")."""
    return 2025 + 2 * (int(ident) - 114) if re.fullmatch(r"\d{3}", ident or "") else None


def folder(key, special=None):
    return os.path.join(BASE, "special", special) if special else os.path.join(BASE, str(key))


def special_of(ident):
    """"114S1" (the 114th General Assembly's first extraordinary session) -> 2025, else None."""
    m = re.fullmatch(r"(\d+)S(\d+)", ident or "")
    return key_of(m.group(1)) if m else None


def number_of(ident):
    m = re.fullmatch(r"(HB|SB|HJR|SJR|HR|SR)\s*0*(\d+)", clean(ident))
    return (f"{m.group(1)}{m.group(2)}", m.group(1)) if m else (None, None)


def split_title(t):
    """(subject, summary) from Open States' title "<subject> - <summary> -"."""
    t = re.sub(r"\s*-\s*$", "", clean(t))
    m = re.match(r"(.+?) - (.+)$", t)
    return (m.group(1), m.group(2)) if m else ("", t)


def captions(key):
    """{number: LegiScan's caption} from its kept copy of the General Assembly, where there is one."""
    from states import legiscan_convert as L
    f = L.folders(P.DATA).get(key)
    if not f:
        return {}
    return {L.number(b.get("bill_number") or ""): L.text(b.get("title")) for b in L.bills(f)}


def build(key, tables=None, db=None, special=None):
    """data/tn/openstates/<key>/ from the saved tables, or an extraordinary session's data/tn/openstates/special/114S1/
    (special: Open States' identifier; key: its General Assembly's). Returns the number of files written."""
    tables = tables or read_json(OT.tables_path(BASE, key))
    if not tables:
        return 0
    db = db if db is not None else OT.people_db(BASE)
    persons = db.get("people") or {}
    meta_in = tables.get("_meta") or {}
    end = meta_in.get("end_date") or ""
    session = {"session_id": f"os{key}", "state_id": 42, "year_start": key, "year_end": key + 1, "prefile": 0,
               "sine_die": int(bool(end) and end < date.today().isoformat()), "prior": 0, "special": 0,
               "session_tag": "Regular Session", "session_title": f"{key}-{key + 1} Regular Session",
               "session_name": f"{114 + (key - 2025) // 2}th General Assembly"}
    sp_k = int(special.split("S")[-1]) if special else 0
    if special:
        y = int((meta_in.get("start_date") or str(key))[:4])
        session.update(session_id=f"os{special}", year_start=y, year_end=y, special=1, session_tag="Extraordinary Session",
                       session_title=f"{y} Extraordinary Session {sp_k}", session_name=f"{session['session_name']}, Extraordinary Session {sp_k}")
    lo, hi = f"{key}-01-01", f"{key + 1}-12-31"
    sat = OT.sat_in(persons, lo, hi)
    family = {}
    for pid, hs in sat.items():
        p = persons[pid]
        fam = (p.get("family") or (clean(p.get("name")).split() or [""])[-1]).lower()
        for h in hs:
            family.setdefault((h, fam), set()).add(pid)
    name_ids = {}
    for v in tables["votes"].values():
        h = {"lower": "H", "upper": "S"}.get(v["org"], "")
        for opt, name, pid in v["people"]:
            if pid:
                name_ids.setdefault((h, name), set()).add(pid)

    def match(name, h):
        ids = name_ids.get((h, name)) or set()
        if len(ids) == 1:
            return next(iter(ids))
        fam = re.sub(r",?\s+(?:Jr|Sr|II|III|IV)\.?$", "", clean(name)).split(",")[0].strip().lower()
        fam = fam.split()[-1] if fam else ""
        hits = set().union(*(family.get((x, fam), set()) for x in ([h] if h else ["H", "S"])))
        return next(iter(hits)) if len(hits) == 1 else None
    recs = {}

    def person(pid, h, fallback):
        if pid not in recs:
            p = persons.get(pid)
            if p:
                recs[pid] = OT.person_record(pid, p, lo, hi, h)
            else:
                nm = clean(fallback)
                recs[pid] = {"people_id": pid, "name": nm, "first_name": "", "middle_name": "",
                             "last_name": nm.split(",")[0].split()[-1] if nm else "", "suffix": "", "nickname": "",
                             "party": "", "role": {"H": "Rep", "S": "Sen"}.get(h, ""), "district": ""}
        return recs[pid]

    number, kinds = {}, {}
    for bid, b in tables["bills"].items():
        num, kind = number_of(b["identifier"])
        if num and num not in number.values():
            number[bid], kinds[bid] = num, kind
    rolls = []
    years = (str(key), str(key + 1))
    for vid, v in sorted(tables["votes"].items(), key=lambda kv: (kv[1]["date"], kv[1]["org"], kv[0])):
        h = {"lower": "H", "upper": "S"}.get(v["org"])
        c = v["counts"]
        if v["bill"] not in number or not h or v["date"][:4] not in years or not (v["people"] or sum(c.values())):
            continue
        members = []
        for opt, name, pid in v["people"]:
            pid = pid or match(name, h) or f"tn:{h}:{clean(name)}"
            person(pid, h, name)
            members.append({"people_id": pid, "vote_id": {"yes": 1, "no": 2}.get(opt, 3),
                            "vote_text": {"yes": "Yea", "no": "Nay"}.get(opt, "NV")})
        other = sum(n for k, n in c.items() if k not in ("yes", "no"))
        rolls.append(((v["date"], h, vid), {
            "bill_id": v["bill"], "date": v["date"], "desc": clean(v["motion"]), "yea": c.get("yes", 0),
            "nay": c.get("no", 0), "nv": other, "absent": 0, "total": c.get("yes", 0) + c.get("no", 0) + other,
            "passed": 1 if v["result"] == "pass" else 0, "chamber": h, "chamber_id": 0}, members))
    votes_of, vote_files = {}, {}
    for i, (_, roll, members) in enumerate(sorted(rolls, key=lambda x: x[0]), 1):
        # (An int, ordered by day, as LegiScan's roll_call_id; an extraordinary session's from 900,000 up.)
        rid = 1_000_000 * (key - 2000) + (900_000 + 10_000 * sp_k if special else 0) + i
        roll = dict(roll, roll_call_id=rid)
        vote_files[rid] = dict(roll, votes=members)
        votes_of.setdefault(roll["bill_id"], []).append(roll)
    caps = {} if special else captions(key)  # (an extraordinary session's numbers aren't the regular session's)
    bills = {}
    for bid, num in number.items():
        b = tables["bills"][bid]
        origin = num[0]
        subject, summary = split_title(b["title"])
        hist = [{"date": day[:10], "action": clean(desc), "chamber": {"lower": "H", "upper": "S"}.get(org, ""),
                 "chamber_id": 0, "importance": 0} for _, day, org, desc, cls in b["actions"] if clean(desc)]
        # (Each day's lines in the reverse of Open States' order, as LegiScan's copy has them: 7,710 of 2025-26's
        # records, every one with a difference in order; convert.py's rules read them in that order.)
        days = {}
        for a in hist:
            days.setdefault(a["date"], []).append(a)
        hist = [a for d in sorted(days) for a in days[d][::-1]]
        sasts = [{"type_id": 5, "type": "Crossfiled", "sast_bill_number": number_of(ident)[0], "sast_bill_id": 0}
                 for ident, rel in b.get("related") or [] if rel == "companion" and number_of(ident)[0]]
        sponsors = []
        for k, (name, pid, primary, cls) in enumerate(sorted(b["sponsors"], key=lambda s: not s[2]), 1):
            pid = pid or match(name, origin) or f"tn:sponsor:{clean(name)}"
            p = person(pid, origin, name)
            sponsors.append(dict(p, sponsor_type_id=1 if primary else 2, sponsor_order=k, committee_sponsor=0))
        texts = []
        for note, cls, day, urls in b["versions"]:
            url = next((u for u in urls if u), "")
            if url:
                texts.append({"date": day or "", "type": "Amended" if cls == "amendment" else "Introduced",
                              "state_link": url, "text_hash": "", "note": clean(note)})
        n0 = re.match(r"([A-Z]+)(\d+)", num)
        bills[num] = {"bill_id": bid, "change_hash": "", "session_id": session["session_id"], "session": session,
                      "url": f"https://openstates.org/tn/bills/{114 + (key - 2025) // 2}/{num}/",
                      "state_link": f"https://wapp.capitol.tn.gov/apps/BillInfo/Default.aspx?BillNumber={n0.group(1)}{int(n0.group(2)):04d}&GA={114 + (key - 2025) // 2}",
                      "completed": 0, "status": 0, "status_date": max((a["date"] for a in hist), default=""), "progress": [],
                      "state": "TN", "state_id": 42, "bill_number": num,
                      "bill_type": {"HB": "B", "SB": "B", "HJR": "JR", "SJR": "JR"}.get(kinds[bid], "R"), "bill_type_id": "1",
                      "body": origin, "body_id": 0,
                      "current_body": next((a["chamber"] for a in reversed(hist) if a["chamber"] in ("H", "S")), origin),
                      "current_body_id": 0, "title": caps.get(num, ""), "description": summary, "pending_committee_id": 0,
                      "committee": [], "referrals": [], "history": hist, "sponsors": sponsors, "sasts": sasts,
                      "subjects": [{"subject_id": 0, "subject_name": subject}] if subject else [], "texts": texts,
                      "votes": votes_of.get(bid, []), "amendments": [], "supplements": [], "calendar": [], "source": "openstates"}
    return OT.write_folder(folder(key, special), bills, vote_files, recs, session, meta_in, VERSION)


def folders():
    return OT.folders(BASE)


def fetch(minutes=8):
    from states import openstates_actions as OSA
    deadline = time.time() + minutes * 60
    # (Only the sessions not kept on LegiScan's copy, profile.py's LEGISCAN_KEPT: states/openstates_actions.py still
    # downloads the files of those that ended this year or last, for the lines it merges into LegiScan's records.)
    OT.fetch_files("tn", BASE, key_of, lambda key: key + 1 >= W.first_year(date.today()) and key not in P.LEGISCAN_KEPT, deadline,
                   special_of=special_of)
    all_tables = OT.saved_tables(BASE)
    specials = OT.saved_specials(BASE)
    ids = set().union(set(), *(wanted_ids(t) for t in list(all_tables.values()) + list(specials.values()) if t))
    if not os.path.exists(PEOPLE_CSV):
        try:
            body = OP.download("tn")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
            if body and body.startswith(b"id,"):
                with open(PEOPLE_CSV, "wb") as f:
                    f.write(body)
        except (urllib.error.URLError, OSError):
            pass
    db = OT.refresh_people("tn", BASE, PEOPLE_CSV, ids, deadline + 120)
    build_all(all_tables, specials, db)


def build_all(all_tables, specials, db):
    for k, t in all_tables.items():
        if t:
            print(f"tn {k}: folder {folder(k)}: {build(k, t, db)} files written", flush=True)
    for ident, t in specials.items():
        if t and special_of(ident) not in P.LEGISCAN_KEPT:
            print(f"tn {ident}: folder {folder(0, ident)}: {build(special_of(ident), t, db, ident)} files written", flush=True)


def main(argv):
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 8
    if "--build" in argv:
        build_all(OT.saved_tables(BASE), OT.saved_specials(BASE), OT.people_db(BASE))
        return
    fetch(minutes)


if __name__ == "__main__":
    main(sys.argv[1:])

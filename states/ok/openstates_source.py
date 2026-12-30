#!/usr/bin/env python3
"""Oklahoma's bills from Open States' public-domain CSV bulk files (the owner's plan of 2026-12-27 to move the LegiScan
states off LegiScan), turned into the folders LegiScan's downloads make, so states/ok/convert.py and
states/legiscan_convert.py read them unchanged, as Tennessee's and Rhode Island's (shared parts in
states/openstates_tables.py). LegiScan's copy (data/ok/legiscan/) is kept, never deleted; profile.py's SOURCE says which
one the site is built from, and finished Legislatures stay on LegiScan's copy (LEGISCAN_KEPT; states/ok/NOTES.md, "Open
States as the source").

Download (`python3 states/ok/openstates_source.py [--minutes N]`, in the LegiScan job): once a day one API request, then
each Legislature not kept whose CSV file changed. Open States files each year as a session; the even year's file holds
the whole Legislature (bills carry over), so it's read as the Legislature's (keyed by the odd year, as convert.py's
session_folders() keys LegiScan's), the odd year's only until the even year's is listed. Kept in data/ok/openstates/:
tables_<odd year>.json.gz, people.json and <odd year>/ (LegiScan's folder shape).

How Open States' records are made into LegiScan's shape (checked against LegiScan's copy of 2025-26: states/ok/NOTES.md):
- numbers "HB 1001" -> "HB1001"; bills "B", joint resolutions "JR", the others "R";
- the title (the official title, "Crimes and punishments; Lauria and Ashley's Law; ...; effective date.") as LegiScan's
  title and description (5,927 of 6,005 the same);
- history: the lines as written, the house from each line's organization (the governor's filed under the house of
  origin, as LegiScan does);
- sponsors: the authors (primary), as Open States lists them, then the coauthors from the history's "Coauthored by
  Representative(s) Archer, Moore" lines (Open States lists none; LegiScan's co-sponsors are those lines);
- roll calls: the motion written as LegiScan writes it, "House: Civil Judiciary Committee: DO PASS", "Senate: THIRD
  READING" (Open States' Senate committee votes name only the committee or only the result: the rest from the bill's
  "Reported Do Pass ... committee" line, desc_of()); yes, no, excused and other as Yea, Nay, Absent and NV;
- special sessions ("2027S1") from their own files, into data/ok/openstates/special/<identifier>/ (for Legislatures not
  kept on LegiScan's copy);
- no staff summaries (LegiScan's supplements; data/ok/summaries.json keeps those read) and no hearing calendar.
"""
import os, re, sys, time, urllib.error
from datetime import date, timedelta

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import window as W
from states import openstates_tables as OT
import openstates_people as OP
from states.openstates_tables import read_json, wanted_ids, clean
from states.ok import profile as P

BASE = os.path.join(P.DATA, "openstates")
PEOPLE_CSV = os.path.join(P.DATA, "openstates_people.csv")
VERSION = 4
FLOOR = re.compile(r"(?:third|fourth) reading|veto override|emergency|reconsider|adopt|amendment|advance|table|suspend|"
                   r"spec'?l election|motion|conference|ccr\b", re.I)
RESULT = re.compile(r"do (?:not )?pass\b.*", re.I)
REPORTED = re.compile(r"^Reported (Do (?:Not )?Pass)(,? (?:as amended|amended by committee substitute))?,?\s+(.+?)\s+committee\b", re.I)
SMALL = re.compile(r"(?<=\S )(And|On|Of|The|For|In|To)\b")


def key_of(ident):
    """Open States' session identifier ("2026") -> the Legislature's odd year (2025), or None for a special session."""
    if not re.fullmatch(r"\d{4}", ident or ""):
        return None
    n = int(ident)
    return n if n % 2 else n - 1


def skip(ident, idents):
    """The odd year's file once the even year's (the whole Legislature) is listed."""
    return int(ident) % 2 == 1 and str(int(ident) + 1) in idents


def folder(key, special=None):
    return os.path.join(BASE, "special", special) if special else os.path.join(BASE, str(key))


def special_of(ident):
    """"2027S1", "2017SS1" (a special session) -> its Legislature's odd year, else None."""
    m = re.fullmatch(r"(\d{4})S+(\d+)", ident or "")
    return key_of(m.group(1)) if m else None


def number_of(ident):
    m = re.fullmatch(r"(HB|SB|HJR|SJR|HR|SR|HCR|SCR)\s*0*(\d+)", clean(ident))
    return (f"{m.group(1)}{m.group(2)}", m.group(1)) if m else (None, None)


def desc_of(v, h, actions):
    """Open States' motion as LegiScan's desc (the module's docstring). Its Senate committee votes name either only the
    committee ("Judiciary") or only the result ("Do Pass Amended Cs", 666 of 2025-26's): the other half from the
    bill's "Reported Do Pass, amended by committee substitute Business and Insurance committee; CR filed" line within a
    week of the vote."""
    m = SMALL.sub(lambda x: x.group(1).lower(), clean(v["motion"]))
    house = {"H": "House", "S": "Senate"}[h]
    if ":" in m:
        name, res = (x.strip() for x in m.split(":", 1))
        return f"{house}: {name}: {res.upper()}"
    if FLOOR.match(m):
        return f"{house}: {m.upper()}"
    rep = next((REPORTED.match(clean(a[3])) for a in actions
                if v["date"] <= a[1][:10] <= (date.fromisoformat(v["date"]) + timedelta(days=7)).isoformat()
                and REPORTED.match(clean(a[3]))), None)
    if RESULT.fullmatch(m) or ";" in m:  # (some motions are a piece of the bill's title: "Daniels Public Finance; ...")
        if not RESULT.fullmatch(m):
            m = (rep.group(1) + (" Amended" if rep.group(2) else "")) if rep else \
                ("Do Pass" if v["result"] == "pass" else "Do Not Pass")
        # (A failed vote has no "Reported" line: the committee the house last sent the bill to.)
        refs = [re.match(r"(?:Second Reading )?referred to (.+)$", clean(a[3]), re.I) for a in actions
                if a[1][:10] <= v["date"] and a[2] == ("lower" if h == "H" else "upper")]
        refs = [r.group(1) for r in refs if r]
        name = rep.group(3) if rep else re.split(r"\s+(?:Committee\s+)?then to\s+", refs[-1], flags=re.I)[0] if refs else ""
        name = re.sub(r"\s+Committee$", "", name, flags=re.I)
        return f"{house}: {name} Committee: {m.upper()}" if name else f"{house}: Committee: {m.upper()}"
    if rep:
        how = rep.group(2) or ""
        res = rep.group(1) + (" Amended Cs" if "substitute" in how else " Amended" if how else "")
    else:
        res = "Do Pass" if v["result"] == "pass" else "Do Not Pass"
    name = m if re.search(r"\bcommittee\b", m, re.I) else f"{m} Committee"
    return f"{house}: {name}: {res.upper()}"


def build(key, tables=None, db=None, special=None):
    """data/ok/openstates/<key>/ from the saved tables, or a special session's data/ok/openstates/special/2027S1/
    (special: Open States' identifier; key: its Legislature's). Returns the number of files written."""
    tables = tables or read_json(OT.tables_path(BASE, key))
    if not tables:
        return 0
    db = db if db is not None else OT.people_db(BASE)
    persons = db.get("people") or {}
    meta_in = tables.get("_meta") or {}
    end = meta_in.get("end_date") or ""
    leg = 60 + (key - 2025) // 2
    session = {"session_id": f"os{key}", "state_id": 36, "year_start": key, "year_end": key + 1, "prefile": 0,
               "sine_die": int(bool(end) and end < date.today().isoformat() and end[:4] == str(key + 1)), "prior": 0,
               "special": 0, "session_tag": "Regular Session", "session_title": f"{key}-{key + 1} Regular Session",
               "session_name": f"{leg}th Legislature"}
    sp_k = int(re.sub(r"^\d{4}S+", "", special)) if special else 0
    if special:
        y = int((meta_in.get("start_date") or str(key))[:4])
        session.update(session_id=f"os{special}", year_start=y, year_end=y, special=1, session_tag="Special Session",
                       session_title=f"{y} Special Session {sp_k}", session_name=f"{leg}th Legislature, Special Session {sp_k}")
    lo, hi = f"{key - 1}-11-15", f"{key + 1}-11-14"
    sat = OT.sat_in(persons, lo, hi)
    family = {}
    for pid, hs in sat.items():
        p = persons[pid]
        fam = (p.get("family") or (clean(p.get("name")).split() or [""])[-1]).lower()
        for h in hs:
            family.setdefault((h, fam.replace("-", " ")), set()).add(pid)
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

    def by_name(nm, h):
        """"West (Josh)", "Caldwell (Trey)", "Moore" -> the one member of house h of that family (and first) name."""
        m = re.match(r"(.+?)\s*\((.+?)\)$", clean(nm))
        fam, first = (m.group(1), m.group(2)) if m else (clean(nm), "")
        ids = name_ids.get((h, fam)) or set()
        if len(ids) == 1 and not first:
            return next(iter(ids))
        hits = family.get((h, fam.lower().replace("-", " ")), set())
        if len(hits) > 1 and first:
            hits = {pid for pid in hits if first.lower() in clean(persons[pid].get("name")).lower()}
        if not hits and not first:
            return f"ok:{h}:{fam}"  # (as the roll calls name a member Open States' people don't have: Ty Burns)
        return next(iter(hits)) if len(hits) == 1 else None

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
    for vid, v in sorted(tables["votes"].items(), key=lambda kv: (kv[1]["date"], kv[1]["org"], kv[0])):
        h = {"lower": "H", "upper": "S"}.get(v["org"])
        c = v["counts"]
        if v["bill"] not in number or not h or not (v["people"] or sum(c.values())):
            continue
        members = []
        for opt, name, pid in v["people"]:
            pid = pid or match(name, h) or f"ok:{h}:{clean(name)}"
            person(pid, h, name)
            members.append({"people_id": pid, "vote_id": {"yes": 1, "no": 2, "excused": 4}.get(opt, 3),
                            "vote_text": {"yes": "Yea", "no": "Nay", "excused": "Absent"}.get(opt, "NV")})
        nv = sum(n for k, n in c.items() if k not in ("yes", "no", "excused"))
        rolls.append(((v["date"], h, vid), {
            "bill_id": v["bill"], "date": v["date"], "desc": desc_of(v, h, tables["bills"][v["bill"]]["actions"]), "yea": c.get("yes", 0), "nay": c.get("no", 0),
            "nv": nv, "absent": c.get("excused", 0), "total": sum(c.values()),
            "passed": 1 if v["result"] == "pass" else 0, "chamber": h, "chamber_id": 0}, members))
    votes_of, vote_files = {}, {}
    for i, (_, roll, members) in enumerate(sorted(rolls, key=lambda x: x[0]), 1):
        # (An int, ordered by day, as LegiScan's roll_call_id; a special session's from 900,000 up.)
        rid = 1_000_000 * (key - 2000) + (900_000 + 10_000 * sp_k if special else 0) + i
        roll = dict(roll, roll_call_id=rid)
        vote_files[rid] = dict(roll, votes=members)
        votes_of.setdefault(roll["bill_id"], []).append(roll)
    bills = {}
    for bid, num in number.items():
        b = tables["bills"][bid]
        origin = num[0]
        hist = [{"date": day[:10], "action": clean(desc), "chamber": {"lower": "H", "upper": "S"}.get(org, origin),
                 "chamber_id": 0, "importance": 0} for _, day, org, desc, cls in b["actions"] if clean(desc)]
        sponsors = []
        for k, (name, pid, primary, cls) in enumerate(sorted(b["sponsors"], key=lambda s: not s[2]), 1):
            pid = pid or match(name, "") or f"ok:sponsor:{clean(name)}"
            p = person(pid, "", name)
            sponsors.append(dict(p, sponsor_type_id=1 if primary else 2, sponsor_order=k, committee_sponsor=0))
        # Coauthors, which Open States' sponsor list lacks, from the history: "Coauthored by Representative(s) Archer,
        # Moore", "Coauthored by Senator Hamilton", "Coauthored by Representative(s) West (Josh)"; "Remove as coauthor
        # Senator McIntosh" takes one off (LegiScan's co-sponsors are the same lines).
        have = {sp["people_id"] for sp in sponsors}
        for a in b["actions"]:
            m = re.match(r"(Remove as coauthor|Coauthored by|Authored by)\s+(Representative|Senator)(?:\(s\)|s)?\s+(.+)$", clean(a[3]), re.I)
            if not m:
                continue
            h = "H" if m.group(2).lower() == "representative" else "S"
            names = re.split(r",\s*|\s+and\s+", re.sub(r"\s*\(principal (?:House|Senate) author\)", "", m.group(3)))
            # ("Authored by Representative Caldwell (Trey), Kane": the author, then coauthors.)
            for nm in (names[1:] if m.group(1).lower() == "authored by" else names):
                pid = by_name(nm, h)
                if not pid:
                    continue
                if m.group(1).lower().startswith("remove"):
                    sponsors = [sp for sp in sponsors if sp["people_id"] != pid or sp["sponsor_type_id"] == 1]
                    have.discard(pid)
                elif pid not in have:
                    have.add(pid)
                    sponsors.append(dict(person(pid, h, nm), sponsor_type_id=2, sponsor_order=len(sponsors) + 1,
                                         committee_sponsor=0))
        texts = []
        for note, cls, day, urls in b["versions"]:
            url = next((u for u in urls if u), "")
            if url:
                texts.append({"date": day or "", "type": "Introduced" if not texts else "Amended", "state_link": url,
                              "text_hash": "", "note": clean(note)})
        title = clean(b["title"])
        bills[num] = {"bill_id": bid, "change_hash": "", "session_id": session["session_id"], "session": session,
                      "url": f"https://openstates.org/ok/bills/{key + 1}/{num}/",
                      "state_link": f"https://www.oklegislature.gov/BillInfo.aspx?Bill={num.lower()}&Session={str(key + 1)[2:]}00",
                      "completed": 0, "status": 0, "status_date": max((a["date"] for a in hist), default=""), "progress": [],
                      "state": "OK", "state_id": 36, "bill_number": num,
                      "bill_type": {"HB": "B", "SB": "B", "HJR": "JR", "SJR": "JR"}.get(kinds[bid], "R"), "bill_type_id": "1",
                      "body": origin, "body_id": 0,
                      "current_body": next((a["chamber"] for a in reversed(hist) if a["chamber"] in ("H", "S")), origin),
                      "current_body_id": 0, "title": title, "description": title, "pending_committee_id": 0,
                      "committee": [], "referrals": [], "history": hist, "sponsors": sponsors, "sasts": [],
                      "subjects": [], "texts": texts, "votes": votes_of.get(bid, []), "amendments": [], "supplements": [],
                      "calendar": [], "source": "openstates"}
    return OT.write_folder(folder(key, special), bills, vote_files, recs, session, meta_in, VERSION)


def folders():
    return OT.folders(BASE)


def fetch(minutes=8, kept=True):
    from states import openstates_actions as OSA
    deadline = time.time() + minutes * 60
    OT.fetch_files("ok", BASE, key_of, lambda key: key + 1 >= W.first_year(date.today()) and (not kept or key not in P.LEGISCAN_KEPT),
                   deadline, skip, special_of)
    all_tables = OT.saved_tables(BASE)
    specials = OT.saved_specials(BASE)
    ids = set().union(set(), *(wanted_ids(t) for t in list(all_tables.values()) + list(specials.values()) if t))
    if not os.path.exists(PEOPLE_CSV):
        try:
            body = OP.download("ok")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
            if body and body.startswith(b"id,"):
                with open(PEOPLE_CSV, "wb") as f:
                    f.write(body)
        except (urllib.error.URLError, OSError):
            pass
    db = OT.refresh_people("ok", BASE, PEOPLE_CSV, ids, deadline + 120)
    build_all(all_tables, specials, db)


def build_all(all_tables, specials, db):
    for k, t in all_tables.items():
        if t:
            print(f"ok {k}: folder {folder(k)}: {build(k, t, db)} files written", flush=True)
    for ident, t in specials.items():
        if t and special_of(ident) not in P.LEGISCAN_KEPT:
            print(f"ok {ident}: folder {folder(0, ident)}: {build(special_of(ident), t, db, ident)} files written", flush=True)


def main(argv):
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 8
    if "--build" in argv:
        build_all(OT.saved_tables(BASE), OT.saved_specials(BASE), OT.people_db(BASE))
        return
    # (--all: the kept Legislatures' files too, for a comparison with LegiScan's copy.)
    fetch(minutes, kept="--all" not in argv)


if __name__ == "__main__":
    main(sys.argv[1:])

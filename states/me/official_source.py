#!/usr/bin/env python3
"""Maine's bills from the Legislature's own data services on legislature.maine.gov (2026-12-30, the owner's ok: in place
of Open States' bulk files, whose commercial use needs Plural's paid subscription, and the same day instead of a day
late), made into the folders LegiScan's downloads make by states/me/openstates_source.py's build(), so
states/me/convert.py reads them unchanged. Open States' folders (data/me/openstates/) are kept as the fallback for a
session this hasn't built; profile.py's SOURCE says which is used ("official", "openstates" or "legiscan").

The services answer without a key (the Legislature's API document, "Legislature API backend breeze.pdf": "It's all
public data"; "This API and the entire website are subject to change without notice"):
- LawMakerWeb's, https://legislature.maine.gov/backendLM/breeze/data/: LegislativeItem, one a paper (LD number, paper,
  original title), with its Stamps (each house's entries, the floor's lines, timed, "^^" between lines), Sponsors (P the
  one who presented it, L the first cosponsor, O the others, numbered in the Legislature's order) and Subjects;
  Rollcall with RollcallDetails (each member's Y, N, E excused, X absent); LegislativeSession (SessionID 16 is the 132nd).
- the drafting system's, https://legislature.maine.gov/backend/breeze/data/: Request, one an LR (LD number, paper, the
  governor's latest action and its date), with its RequestAction (the joint committee's lines, LegislativeBody "C":
  "Work Session Held" with "TABLED", "Voted" with the vote, "Reported Out" with the report, as the bill page shows them)
  and RequestItem (the documents: item 1 the bill as printed, each amendment with its filing number, the chaptered law;
  each at legis/bills/getPDF.asp?paper=HP1310&item=2&snum=132); LawMakerMemberDomain (each member's code, house,
  district number and party in each Legislature); /api/QRY-META-ACTION the actions' names.

Download (`python3 states/me/official_source.py [--minutes N]`, Maine's own job): each Legislature from 2025 on in the
window (states/window.py; 2023-24 stays on LegiScan's copy, profile.py's LEGISCAN_KEPT) is downloaded whole (only the
papers with an LD number, and their roll calls; the 132nd is about 35 MB in 45 requests) the first time, then weekly
while it sits and monthly after; between those, the sitting Legislature's changes since the last run: the papers with a
new stamp, new papers and roll calls (by id), and the requests whose actions or record were edited (about 6 small
requests a run, more for what changed). Each request 2 s after the last, as statebilltracker.org. A failed request keeps
the last copy and tries again the next run. Kept in data/me/official/:
- raw_<session>.json.gz: the services' records (trimmed of their bookkeeping), so a change here rebuilds the folders
  without a download;
- <session>/: the LegiScan-shaped folder, made by openstates_source.build() from the records turned into Open States'
  table shape (states/openstates_tables.py) by tables_of() below.

How the records are made into Open States' table shape (and so LegiScan's), checked against Open States' copy of 2025-26
(states/me/NOTES.md, "The Legislature's own data services"):
- history: each stamp split at "^^" into the floor's lines, markup ([B]...[/B]) removed, each house from the stamp; the
  committee's lines from the request's "C" actions, "Voted - Ant. Div. Rep." written "Voted: Divided Report" as the bill
  page and Open States write it; the governor's latest action: "Signed by Governor" (the governor's line) or "Became Law
  without Governor's Signature" (filed under the house the bill started in, as Open States does), dated;
- texts: the request's items with a document: the bill as printed ("LD 1966 HP 1310"), each filed amendment ("Amendment
  C-A (H-930)"), the chaptered law ("Chapter 766");
- sponsors in the Legislature's order, the presenter primary; each member as the Open States people repository's person
  (data/me/openstates/people.json, public domain) of the same house, district and last name, else as the Legislature's
  member code ("me:BAILDA2") with its name, party and district;
- roll calls: "H-RC 713" the House's roll call 713, the motion as written ("ACC MAJ OTP AS AMENDED REP"), PREVAILS as
  passed, excused and absent as Absent.
"""
import gzip, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import window as W
from states.me import profile as P
from states.openstates_tables import read_json, write_gz, write_if_changed

BASE = os.path.join(P.DATA, "official")
LM = "https://legislature.maine.gov/backendLM/breeze/data/"
BK = "https://legislature.maine.gov/backend/breeze/data/"
META_ACTION = "https://legislature.maine.gov/api/QRY-META-ACTION"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
FIRST = 2025              # 2023-24 stays on LegiScan's copy (profile.py's LEGISCAN_KEPT)
SITTING_FULL = 7 * 86400  # the sitting Legislature downloaded whole weekly, its changes each run between
DONE_FULL = 30 * 86400    # a finished one monthly
PAGE = 200
GAP = 2.0                 # seconds between requests
LOCAL = ZoneInfo("America/New_York")  # (the services' times are Augusta's, with no zone)
VERSION = 1
# The committee's actions' names, should QRY-META-ACTION not answer (its "COM" list, 2026-12-30).
COM = {298: "AWD", 74: "Carry Over Approved", 71: "Carry Over Requested", 252: "Comes From Committee",
       70: "Extension Approved", 69: "Extension Requested", 262: "LTW Approved by Chairs", 62: "Public Hearing Held",
       171: "Pursuant to Joint Rule 309", 293: "Refer Approved by Chairs/Leads", 256: "Referred To", 4: "Reported Out",
       254: "Rescheduled Bill", 253: "Tabled", 68: "Voted", 63: "Work Session Held", 73: "Work Session Reconsidered"}
SIGNED, UNSIGNED = {21, 22}, {23, 24}   # GOV: Signed, Emergency Signed; Unsigned, Emergency Unsigned
PARTY = {"D": "Democratic", "R": "Republican", "I": "Independent", "U": "Independent", "G": "Green", "L": "Libertarian"}

_last = [0.0]


def get(url, timeout=120):
    """One answer of the services, parsed; 2 s after the last request; two more tries on a dropped connection."""
    for attempt in range(3):
        wait = _last[0] + GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code < 500 or attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
        time.sleep(10 * (attempt + 1))


def query(base, table, filt, expand="", order="", top=None, skip=None):
    q = [("$filter", filt)]
    if order:
        q.append(("$orderby", order))
    if top is not None:
        q += [("$top", str(top)), ("$skip", str(skip or 0))]
    if expand:
        q.append(("$expand", expand))
    return get(base + table + "?" + urllib.parse.urlencode(q, quote_via=urllib.parse.quote, safe="(),'$/"))


def rows(answer):
    return answer.get("Results") or [] if isinstance(answer, dict) else answer or []


def trim(x):
    """A record without the services' bookkeeping ($id, $type, $ref back-links, empty fields, who edited it)."""
    if isinstance(x, list):
        return [trim(v) for v in x if not (isinstance(v, dict) and "$ref" in v)]
    if isinstance(x, dict):
        return {k: trim(v) for k, v in x.items() if not k.startswith("$") and v not in (None, "", [])
                and not (isinstance(v, dict) and "$ref" in v) and k not in ("Oid", "Created", "CreatedBy", "LastEditedBy")}
    return x


def paged(base, table, filt, expand, order, deadline, top=PAGE):
    out, skip = [], 0
    while True:
        if time.time() > deadline:
            raise TimeoutError("out of time")
        page = rows(query(base, table, filt, expand, order, top, skip))
        out += [trim(r) for r in page]
        if len(page) < top:
            return out
        skip += top


ITEM_EXPAND = "Stamps,Sponsors,Subjects"
REQ_EXPAND = "RequestAction,RequestItem"


def sessions():
    """{legislature number: SessionID}, from LawMakerWeb's sessions ("133rd Legislature" is SessionID 17)."""
    out = {}
    for s in rows(get(LM + "LegislativeSession")):
        m = re.match(r"(\d+)", s.get("SessionType") or "")
        if m:
            out[int(m.group(1))] = s["SessionID"]
    return out


def full(leg, sid, deadline):
    """The Legislature's records, whole."""
    items = paged(LM, "LegislativeItem", f"SessionID eq {sid} and LDNum gt 0", ITEM_EXPAND, "LegislativeItemID", deadline)
    keep = {it["LegislativeItemID"] for it in items}
    rcs = [r for r in paged(LM, "Rollcall", f"SessionID eq {sid}", "RollcallDetails", "RollcallID", deadline, top=100)
           if r.get("LegislativeItemID") in keep]
    reqs = paged(BK, "Request", f"Legislature eq {leg} and LDNumber gt 0", REQ_EXPAND, "Id", deadline)
    members = [m for m in (trim(m) for m in rows(query(BK, "LawMakerMemberDomain", f"legislature eq {leg}"))) if m.get("MemberCode")]
    raw = {"items": {str(it["LegislativeItemID"]): it for it in items}, "rollcalls": {str(r["RollcallID"]): r for r in rcs},
           "requests": {str(r["Id"]): r for r in reqs}, "members": members}
    more_members(raw, deadline)
    return raw


def more_members(raw, deadline):
    """LawMakerWeb's own record (house, name, party; no district number) of each member code the roll calls and sponsors
    name that the member list lacks: the 132nd's roll calls name Christina Mitchell MITCCR and Pinny Beebe-Center
    BEEBE-CA (under her legal name, Anne), codes LawMakerMemberDomain doesn't have."""
    have = {m["MemberCode"] for m in raw["members"]}
    codes = {d["MemberCode"] for r in raw["rollcalls"].values() for d in r.get("RollcallDetails") or [] if d.get("MemberCode")}
    codes |= {s["MemberCode"] for it in raw["items"].values() for s in it.get("Sponsors") or [] if s.get("MemberCode")}
    codes |= {it["Introducer"] for it in raw["items"].values() if it.get("Introducer")}
    codes = sorted(c for c in codes - have if re.fullmatch(r"[A-Za-z0-9-]+", c))
    for i in range(0, len(codes), 25):
        if time.time() > deadline:
            raise TimeoutError("out of time")
        filt = " or ".join(f"(MemberCode eq '{c}')" for c in codes[i:i + 25])
        raw["members"] += [trim(m) for m in rows(query(LM, "Member", filt)) if m.get("MemberCode")]


def by_ids(base, table, key, ids, expand, deadline):
    out = []
    ids = sorted(set(ids))
    for i in range(0, len(ids), 25):
        if time.time() > deadline:
            raise TimeoutError("out of time")
        filt = " or ".join(f"({key} eq {n})" for n in ids[i:i + 25])
        out += [trim(r) for r in rows(query(base, table, filt, expand))]
    return out


def changes(raw, leg, sid, since, deadline):
    """The sitting Legislature's records changed since `since` (Augusta's time), into raw. Returns how many."""
    s = since.strftime("%Y-%m-%dT%H:%M:%S")
    items, rcs, reqs = raw["items"], raw["rollcalls"], raw["requests"]
    # Papers with a new stamp, and new papers.
    touched = {st["LegislativeItemID"] for st in rows(query(LM, "Stamp", f"StampDate ge datetime'{s}'")) if st.get("LegislativeItemID")}
    top_item = max((int(k) for k in items), default=0)
    new = rows(query(LM, "LegislativeItem", f"SessionID eq {sid} and LDNum gt 0 and LegislativeItemID gt {top_item}", ITEM_EXPAND))
    n = 0
    for it in [trim(r) for r in new] + by_ids(LM, "LegislativeItem", "LegislativeItemID", touched - {r["LegislativeItemID"] for r in new}, ITEM_EXPAND, deadline):
        if it.get("SessionID") == sid and it.get("LDNum"):
            items[str(it["LegislativeItemID"])] = it
            n += 1
    # New roll calls.
    top_rc = max((int(k) for k in rcs), default=0)
    for r in paged(LM, "Rollcall", f"SessionID eq {sid} and RollcallID gt {top_rc}", "RollcallDetails", "RollcallID", deadline, top=100):
        if str(r.get("LegislativeItemID")) in items:
            rcs[str(r["RollcallID"])] = r
            n += 1
    # Requests whose actions or record were edited.
    ids = {a["RequestId"] for a in rows(query(BK, "RequestAction", f"LastEdited ge datetime'{s}'")) if a.get("RequestId")}
    got = paged(BK, "Request", f"Legislature eq {leg} and LDNumber gt 0 and LastEdited ge datetime'{s}'", REQ_EXPAND, "Id", deadline)
    got += by_ids(BK, "Request", "Id", ids - {r["Id"] for r in got}, REQ_EXPAND, deadline)
    for r in got:
        if r.get("Legislature") == leg and r.get("LDNumber"):
            reqs[str(r["Id"])] = r
            n += 1
    more_members(raw, deadline)
    return n


# ---------------------------------------------------------------- into Open States' table shape

def clean(t):
    t = re.sub(r"\[/?[A-Za-z]+\]", "", t or "")
    return re.sub(r"\s+", " ", t).strip()


def paper_of(text):
    """"SP0008", "SP 8" -> "SP8"."""
    m = re.match(r"([A-Z]+)\s*0*(\d+)", (text or "").replace(" ", ""))
    return f"{m.group(1)}{m.group(2)}" if m else ""


def people_ids(members, persons, key):
    """{member code: person id}, and the made-up person records for members the people repository lacks. A member is the
    person who sat in the same house in the Legislature with the same last name, in the same district where the member
    list gives one; of two (a seat held by a Haggan before another Haggan), the one with the same first initial, then
    the one who sat longer in it."""
    lo, hi = f"{key - 1}-12-01", f"{key + 1}-11-30"
    try:
        with open(os.path.join(P.DATA, "openstates_people.csv"), encoding="utf-8") as f:
            current = {line.split(",", 1)[0] for line in f if line.startswith("ocd-person/")}
    except OSError:
        current = set()

    def days(r):
        a, b = max(r.get("start_date") or "0000-01-01", lo), min(r.get("end_date") or "9999-12-31", hi)
        return (date.fromisoformat(b) - date.fromisoformat(a)).days if a <= b else -1

    sat = []  # (pid, house, district, family words, first initial, days)
    for pid, p in persons.items():
        fam = {w for w in re.split(r"[- ]", (p.get("family") or (p.get("name") or " ").split()[-1]).lower()) if w}
        first = (p.get("given") or (p.get("name") or " ").split()[0])[:1].lower()
        for r in p.get("roles") or []:
            h = {"lower": "H", "upper": "S"}.get(r.get("type"))
            if h and days(r) >= 0:
                # (A seat from the current members' list alone is undated: for a finished Legislature it counts only
                # when no one else matches.)
                sat.append((pid, h, str(r.get("district") or ""), fam, first, 0 if p.get("from") == "csv" and sine_die(key) else days(r)))
    out, made = {}, {}
    for m in members:
        code, h = m.get("MemberCode"), m.get("Chamber")
        if not code or h not in ("H", "S") or code in out:
            continue
        last = {w for w in re.split(r"[- ]", (m.get("LastName") or "").lower()) if w}
        first = (m.get("FirstName") or "")[:1].lower()
        cands = [x for x in sat if x[1] == h and x[3] & last]
        if m.get("DistrictNumber") and any(x[2] == str(m["DistrictNumber"]) for x in cands):
            cands = [x for x in cands if x[2] == str(m["DistrictNumber"])]
        if len({x[0] for x in cands}) > 1 and any(x[4] == first for x in cands):
            cands = [x for x in cands if x[4] == first]
        if cands:
            best = max(x[5] for x in cands)
            top = {x[0] for x in cands if x[5] == best}
            # (Still two: the one with the same first name, Madison Cook not Mallory, where the member list gives no
            # district; then the one on the current members' list, where an older copy of it gave a member a second id.)
            given = (m.get("FirstName") or "").lower()
            for keep in (lambda i: (persons[i].get("given") or (persons[i].get("name") or " ").split()[0]).lower() == given,
                         lambda i: i in current):
                if len(top) > 1 and any(keep(i) for i in top):
                    top = {i for i in top if keep(i)}
            if len(top) == 1:
                out[code] = top.pop()
                continue
        pid = f"me:{code}"
        out[code] = pid
        name = " ".join(x for x in (m.get("FirstName"), m.get("LastName"), m.get("JrSr")) if x)
        made[pid] = {"name": name, "given": m.get("FirstName") or "", "family": m.get("LastName") or "",
                     "party": [{"name": PARTY.get(m.get("Party") or "", "")}],
                     "roles": [{"type": {"H": "lower", "S": "upper"}[h], "district": str(m.get("DistrictNumber") or ""),
                                "start_date": lo, "end_date": hi}]}
    return out, made


def tables_of(raw, key, persons, com=None):
    """The Legislature's records in Open States' table shape (states/openstates_tables.py's tables_of()), and the made-up
    person records."""
    com = com or COM
    leg = P.legislature(key)
    members = raw.get("members") or []
    pid_of, made = people_ids(members, persons, key)
    member = {m["MemberCode"]: m for m in members if m.get("MemberCode")}

    def name(code):
        m = member.get(code) or {}
        return f"{(m.get('LastName') or code).upper()} of {m.get('DistrictName') or ''}".strip()

    def pid(code):
        if code not in pid_of:  # (a code the member list lacks: its own id)
            pid_of[code] = f"me:{code}"
            made.setdefault(pid_of[code], {"name": code, "given": "", "family": code, "party": [], "roles": []})
        return pid_of[code]

    req_by_ld = {}
    for r in raw["requests"].values():
        req_by_ld.setdefault(r["LDNumber"], []).append(r)
    bills, bid_of = {}, {}
    for it in raw["items"].values():
        ld = it.get("LDNum")
        if not ld:
            continue
        paper = f"{it.get('PaperType') or ''}{it.get('PaperNum') or ''}"
        cands = req_by_ld.get(ld) or []
        r = next((x for x in cands if paper_of(x.get("PaperNumber")) == paper), cands[0] if len(cands) == 1 else {})
        bid = f"me-{leg}-{it['LegislativeItemID']}"
        bid_of[it["LegislativeItemID"]] = bid
        origin = "lower" if paper.startswith("H") else "upper"
        acts = []
        for st in sorted(it.get("Stamps") or [], key=lambda s: (s.get("StampDate") or "", s.get("StampID") or 0)):
            org = {"H": "lower", "S": "upper"}.get(st.get("Chamber"), "legislature")
            for part in re.split(r"\^+", st.get("StampText") or ""):
                t = clean(part)
                if t and not re.fullmatch(r"Unfinished Business\.?", t, re.I):
                    acts.append([st.get("StampDate") or "", org, t])
        for a in sorted(r.get("RequestAction") or [], key=lambda a: (a.get("Date") or "", a.get("Id") or 0)):
            if a.get("LegislativeBody") != "C":
                continue
            desc = com.get(a.get("ActionId")) or COM.get(a.get("ActionId"))
            if not desc:
                continue
            detail = clean(a.get("Detail"))
            if desc == "Voted" and re.match(r"ANT\W*\s*DIV", detail, re.I):
                detail = "Divided Report"
            acts.append([a.get("Date") or "", "legislature", desc + (f" - {detail}" if detail else "")])
        gov, gday = r.get("LatestGovernorActionId"), r.get("LatestGovernorActionDate") or ""
        if gday and gov in SIGNED:
            acts.append([gday, "executive", "Signed by Governor"])
        elif gday and gov in UNSIGNED:
            acts.append([gday, origin, "Became Law without Governor's Signature"])
        acts.sort(key=lambda a: a[0][:10])  # (stable: each house's lines keep their order within the day)
        sponsors = []
        # (A bill a committee or commission submitted has no sponsors but its "Introducer", the chair who presented it:
        # Open States and LegiScan list that member as the primary sponsor, as here.)
        listed = sorted(it.get("Sponsors") or [], key=lambda s: s.get("SeqNbr") or 0)
        if it.get("Introducer") and not any(s.get("SponsorType") == "P" for s in listed):
            listed = [{"MemberCode": it["Introducer"], "SponsorType": "P"}] + [s for s in listed if s.get("MemberCode") != it["Introducer"]]
        for s in listed:
            code = s.get("MemberCode")
            if not code:
                continue
            m = member.get(code) or {}
            nm = " ".join(x for x in (m.get("FirstName"), m.get("LastName")) if x) or code
            sponsors.append([nm, pid(code), s.get("SponsorType") == "P", "primary" if s.get("SponsorType") == "P" else "cosponsor"])
        versions = []
        padded = f"{it.get('PaperType') or ''}{int(it.get('PaperNum') or 0):04d}"
        url = f"https://legislature.maine.gov/legis/bills/getPDF.asp?paper={padded}&item={{}}&snum={leg}"
        item_of = {x.get("Id"): x for x in r.get("RequestItem") or []}
        for x in sorted(r.get("RequestItem") or [], key=lambda x: x.get("ItemNumber") or 0):
            kind, n = x.get("RequestItemType"), x.get("ItemNumber")
            if not n:
                continue
            if n == 1 and kind not in ("A", "C"):  # ("O", or "K" for a bill a committee submitted)
                versions.append([f"LD {ld} {paper[:2]} {paper[2:]}", "bill", "", [url.format(n)]])
            elif kind == "A" and x.get("AmendmentFilingNumber"):
                # ("S-A to C-A (S-705)": Senate Amendment "A" to Committee Amendment "A".)
                to = item_of.get(x.get("AffectedRequestItemId")) or {}
                to = f" to {to.get('AmendmentType') or ''}-{to.get('AmendmentSequenceLetter') or ''}" if to.get("RequestItemType") == "A" else ""
                versions.append([f"Amendment {x.get('AmendmentType') or ''}-{x.get('AmendmentSequenceLetter') or ''}{to} ({x['AmendmentFilingNumber'].strip()})",
                                 "amendment", "", [url.format(n)]])
            elif kind == "C" and r.get("ChapterNumber"):
                law = r.get("LawType") or "ACTPUB"
                versions.append([(f"ACTPS  Chapter {r['ChapterNumber']}" if law == "ACTPS" else f"Chapter {r['ChapterNumber']}"),
                                 "chapter", "", [url.format(n)]])
        subjects = []
        for s in it.get("Subjects") or []:
            t = " - ".join(x.title() for x in (s.get("MajorSubject"), s.get("MinorSubject")) if x)
            if t and t not in subjects:
                subjects.append(t)
        bills[bid] = {"identifier": f"LD {ld}", "title": it.get("OriginalTitle") or r.get("Title") or "",
                      "abstract": r.get("Summary") or "", "classification": ["bill"], "subject": subjects, "org": origin,
                      "session": str(leg), "actions": [[i, d, org, t, []] for i, (d, org, t) in enumerate(acts)],
                      "sponsors": sponsors, "versions": versions}
    votes = {}
    for rc in raw["rollcalls"].values():
        bid = bid_of.get(rc.get("LegislativeItemID"))
        h = rc.get("Chamber")
        if not bid or h not in ("H", "S"):
            continue
        # ("Z": a member not allowed to vote, Laurel Libby's 138 House roll calls while censured in 2025; left out, as
        # the roll call's own count leaves her out.)
        people = [[{"Y": "yes", "N": "no"}.get(d.get("Vote"), "other"), name(d["MemberCode"]), pid(d["MemberCode"])]
                  for d in rc.get("RollcallDetails") or [] if d.get("MemberCode") and d.get("Vote") != "Z"]
        votes[f"me-rc-{rc['RollcallID']}"] = {
            "identifier": f"{h}-RC {rc.get('SerialNumber')}", "motion": clean(rc.get("MotionText")),
            "date": (rc.get("RollcallDateTime") or "")[:10], "result": "pass" if rc.get("Outcome") == "PREVAILS" else "fail",
            "org": {"H": "lower", "S": "upper"}[h], "bill": bid,
            "counts": {"yes": rc.get("Yeas") or 0, "no": rc.get("Nays") or 0, "other": (rc.get("Excused") or 0) + (rc.get("NotVoting") or 0)},
            "people": people}
    return {"bills": bills, "votes": votes}, made


# ---------------------------------------------------------------- files

def raw_path(key):
    return os.path.join(BASE, f"raw_{key}.json.gz")


def folder(key):
    return os.path.join(BASE, str(key))


def folders():
    """{session: folder} of the built sessions (as openstates_source.folders())."""
    out = {}
    this_year = date.today().year
    if not os.path.isdir(BASE):
        return out
    for name in os.listdir(BASE):
        f = os.path.join(BASE, name)
        if not (name.isdigit() and os.path.exists(os.path.join(f, "meta.json"))):
            continue
        n = len(os.listdir(os.path.join(f, "bill"))) if os.path.isdir(os.path.join(f, "bill")) else 0
        if n >= (1 if int(name) >= this_year else 100):
            out[int(name)] = f
    return dict(sorted(out.items()))


def sine_die(key, today=None):
    """Over for good once the Legislature's second year's session is (it ends in April; any special session after it
    was counted in the same records)."""
    return (today or date.today()) >= date(key + 1, 5, 1)


def build(key, raw=None, db=None):
    from states.me import openstates_source as OS
    raw = raw or read_json(raw_path(key))
    if not raw or not raw.get("items"):
        return 0
    db = db if db is not None else OS.people_db()
    persons = dict(db.get("people") or {})
    tables, made = tables_of(raw, key, persons, {int(k): v for k, v in (raw.get("com") or {}).items()})
    persons.update(made)
    m = raw.get("_meta") or {}
    tables["_meta"] = {"file": "legislature.maine.gov", "updated_at": m.get("checked") or m.get("full") or "",
                       "read": m.get("checked") or ""}
    return OS.build(key, tables, dict(db, people=persons), sine_die=sine_die(key), out_dir=folder(key), official=True)


def keys(today=None):
    today = today or date.today()
    return sorted(k for k in {P.session_of(y) for y in W.years(today)} | {P.session_of(today.year + 1) if today.month == 12 and today.year % 2 == 0 else 0}
                  if k >= FIRST)


def fetch(minutes=8):
    deadline = time.time() + minutes * 60
    now = datetime.now(timezone.utc)
    local_now = now.astimezone(LOCAL).replace(tzinfo=None)
    try:
        sids = sessions()
    except (urllib.error.URLError, OSError, ValueError) as e:
        print(f"me: the Legislature's session list didn't answer ({type(e).__name__}); the last copy stays", flush=True)
        sids = {}
    com = None
    for key in keys():
        leg = P.legislature(key)
        sid = sids.get(leg)
        raw = read_json(raw_path(key))
        if not sid:
            if sids:
                print(f"me {key}: the {leg}th Legislature isn't in the services yet", flush=True)
            continue
        m = (raw or {}).get("_meta") or {}
        sitting = not sine_die(key)
        last_full = datetime.fromisoformat(m["full"]).timestamp() if m.get("full") else 0
        try:
            if not raw or m.get("session_id") != sid or time.time() - last_full > (SITTING_FULL if sitting else DONE_FULL):
                if time.time() > deadline - 60:
                    print(f"me {key}: out of time for the whole download; next run", flush=True)
                    continue
                if com is None:
                    try:
                        com = {int(x["id"]): x["description"] for x in (get(META_ACTION) or {}).get("COM") or []}
                    except (urllib.error.URLError, OSError, ValueError, KeyError, TypeError):
                        com = {}
                got = full(leg, sid, deadline)
                raw = dict(got, com=com or (raw or {}).get("com") or {},
                           _meta={"legislature": leg, "session_id": sid, "full": now.isoformat(timespec="seconds"),
                                  "checked": now.isoformat(timespec="seconds"), "since": local_now.isoformat(timespec="seconds")})
                print(f"me {key}: whole: {len(got['items'])} papers, {len(got['rollcalls'])} roll calls, {len(got['requests'])} requests, "
                      f"{len(got['members'])} members", flush=True)
            elif sitting:
                since = datetime.fromisoformat(m.get("since")) - timedelta(hours=2)
                n = changes(raw, leg, sid, since, deadline)
                m.update(checked=now.isoformat(timespec="seconds"), since=local_now.isoformat(timespec="seconds"))
                print(f"me {key}: {n} records changed since {since:%Y-%m-%d %H:%M}", flush=True)
            else:
                print(f"me {key}: finished; next whole download {datetime.fromtimestamp(last_full + DONE_FULL):%Y-%m-%d}", flush=True)
        except (urllib.error.URLError, OSError, ValueError, TimeoutError) as e:
            print(f"me {key}: the services didn't answer ({type(e).__name__}: {e}); the last copy stays", flush=True)
            continue
        os.makedirs(BASE, exist_ok=True)
        write_gz(raw_path(key), raw)
    # Who each member is: the Open States people repository's records (data/me/openstates/people.json, its listing on
    # GitHub weekly), with anyone on the current members' list it lacks (contacts.py's copy, from the same repository).
    from states.me import openstates_source as OS
    try:
        db = OS.refresh_people(set(), deadline + 60)
    except (urllib.error.URLError, OSError, ValueError) as e:
        print(f"me people: not refreshed ({type(e).__name__}); the last copy", flush=True)
        db = OS.people_db()
    for key in keys():
        raw = read_json(raw_path(key))
        if raw:
            print(f"me {key}: folder {folder(key)}: {build(key, raw, db)} files written", flush=True)


def main(argv):
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 8
    if "--build" in argv:
        for key in keys():
            print(f"me {key}: {build(key)} files written")
        return
    fetch(minutes)


if __name__ == "__main__":
    main(sys.argv[1:])

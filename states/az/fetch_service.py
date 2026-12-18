#!/usr/bin/env python3
"""Arizona's bills and votes from the Legislature's web service (www.azleg.gov/xml/legservice.asmx, states/az/
legservice.py: the webmaster's credentials and terms, one request every 10 seconds), built beside apps.azleg.gov's copy
(fetch_azleg.py) (states/az/NOTES.md, "The Legislature's web service", plan step 5; 2026-12-05). Since 2026-12-18 it is
the fallback for apps.azleg.gov's copy: convert.py's source() reads a session from here when apps.azleg.gov's copy isn't
whole or has stopped being read and this one is whole (AZ_BILLS=service reads it wherever it's whole, for comparing).

Per session from FIRST (2023) on, into data/az/legservice/<year>/:
- The session's logs, kept whole in log.json and reduced when a bill is assembled (`reduce()`):
  - committee actions: StandingBySessionID (one request, 3-4 MB: one row per bill, committee and referral, with the
    action, tally and dates; a record, not a log) once a day, StandingFromDate(the day before the last read) the other runs;
  - committee roll calls: StandingVoteFromDateToDate a month at a time for the first copy (the whole session in one
    StandingVoteFromDate answered 504 on 2026-12-05), then StandingVoteFromDate(the day before the last read);
  - floor roll calls: FloorVotesFromDate(session, from the session's start for the first copy, then the day before the
    last read): every third reading, final vote, COW amendment motion, reconsideration, with each member's vote.
  The vote answers are transaction logs: a roll call appears once as "A" (added) and again for each "U" (updated) or "D"
  (deleted; a re-posted roll call is D then A), each row with its own ID. "FromDate" is the day a row was written, not
  the vote's. `reduce()` keeps the newest row (highest ID) of each roll call, the bill, committee, referral and action
  time, and drops it when that row is a deletion.
- Per bill (only House and Senate bills and the concurrent resolutions convert.py shows): BillInfo (sponsors with
  member ids, readings, consent calendar, transmittals, the governor's action and chapter) and, for a bill that reached
  the floor, FloorActionsByBill (every floor action in order, the unrecorded ones too: Committee of the Whole, concurrence,
  conference committees, motions to return), kept in info/<HB2001>.json; read again when the session's change list
  (BillsUpdated, from the day before the last read), apps.azleg.gov's bill list (its entry changed) or a new log row shows
  the bill changed. The first copy is two requests a bill that reached the floor, one for the rest: some 5,700 for
  2025-26, over many runs.
- The members (MembersBySessionID, weekly) for parties and houses, and the committees (CommitteeByLegislature, weekly)
  for each committee's house and kind (a committee row carries only its id and name).
- Each bill assembled (`assemble()`) in apps.azleg.gov's saved shape (fetch_azleg.py's bills/<HB2001>.json: "detail",
  "sponsors", "votes", "committee"), so states/az/azleg_source.py reads either copy the same way: bills/<HB2001>.json.
  apps.azleg.gov's bill list (azleg_api/<year>/list.json) stays the source of the final disposition, substitutions, the
  BillId for the bill's link and, until a bill's BillInfo is read, its readings and governor's action ("partial").
A session's copy is whole (legservice/<year>/complete) once every bill has its BillInfo (and floor actions when needed).
Usage: python3 states/az/fetch_service.py [--minutes N] [--year 2026] [--bills HB2001,SB1002] [--assemble]
       (--assemble only rebuilds bills/ from what's saved: no requests.)
"""
import collections, html, json, os, re, sys, time
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.az import legservice as LS, profile as P

ROOT = os.path.join(P.DATA, "legservice")
APPS = os.path.join(P.DATA, "azleg_api")
# Every session from 2023 on (2025 on since 2026-12-05; 2023-24 since 2026-12-18, as the fallback for apps.azleg.gov's
# copies of them: convert.py's source()). The first copies of finished sessions come after the sessions kept up to date.
FIRST = int(os.environ.get("AZ_SERVICE_FROM") or 2023)
STARTED = time.time()
_args = sys.argv[1:]
BUDGET = (float(_args[_args.index("--minutes") + 1]) if "--minutes" in _args else 0) * 60
DAY = 86400
WEEK = 7 * DAY
KEEP = re.compile(r"^(HB|SB|HCR|SCR)\d+$")
# Rules committees: a bill they reported has reached the floor calendar (FloorActionsByBill is asked for).
RULES = "RULES"
# Floor roll calls that are the bill's own vote (fetch_azleg.py's ROLL, azleg_source.py's passages and failures).
ROLL = {"THIRD", "FINAL", "RECON", "OVERRIDE"}


def out_of_time():
    return bool(BUDGET) and time.time() - STARTED > BUDGET


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def age(stamp):
    try:
        return time.time() - datetime.fromisoformat(stamp).timestamp()
    except (TypeError, ValueError):
        return float("inf")


def before(stamp, days=1):
    """The day before a stamp ("2026-12-04"): FromDate calls ask again from a day before the last read, so nothing
    written while the last run was asking is missed (the logs are merged by row id)."""
    try:
        return (datetime.fromisoformat(stamp) - timedelta(days=days)).date().isoformat()
    except (TypeError, ValueError):
        return None


def legislature(year):
    return (year - 1913) // 2 + 1  # 57 = 2025-26


def num(x):
    try:
        return int(x)
    except (TypeError, ValueError):
        return 0


def clean_name(name):
    """A committee renamed during the session: the name before the note ("Federalism-Archived and Renamed Federalism and
    Family Law as of 03/10/2026" is Federalism), as the agendas do (azleg.py)."""
    name = " ".join(html.unescape(name or "").split())
    return re.split(r"\s*-\s*Archived\b", name)[0].strip() or name


# ---- Reading answers -------------------------------------------------------------------------------------------------

def rows_of(el, tag):
    """Elements written as child elements (<S><Bill_Number>..</Bill_Number>..</S>) -> dicts."""
    return [{c.tag: (c.text or "") for c in e} for e in (el.findall(tag) if el is not None else [])]


def trans(el):
    """Vote answers (<TRAN ID Type Bill CmteID ... ><VOTE MemID MemName Vote/>...</TRAN>) -> dicts with "votes"."""
    out = []
    for t in (el.iter("TRAN") if el is not None else []):
        r = dict(t.attrib)
        r["votes"] = [[v.get("MemID"), " ".join((v.get("MemName") or "").split()), v.get("Vote")] for v in t.findall("VOTE")]
        out.append(r)
    return out


def committees(year):
    """Committee id -> {"name", "short", "body", "type"} for the year's Legislature (CommitteeByLegislature, weekly)."""
    leg = legislature(year)
    path = os.path.join(ROOT, f"committees_{leg}.json")
    got = load(path, {})
    if age(got.get("read")) > WEEK and "--assemble" not in _args:
        try:
            el = LS.call("CommitteeByLegislature", Legislature=leg)
            rows = {}
            for t in (el.findall("type") if el is not None else []):
                for b in t.findall("body"):
                    for c in b.findall("committee"):
                        rows[c.get("Committee_ID")] = {"name": clean_name(c.get("Committee_Name")),
                                                       "short": c.get("Committee_Short_Name") or "", "body": b.get("Body"),
                                                       "type": t.get("Committee_Type")}
            if rows:
                got = {"read": now(), "rows": rows}
                save(path, got)
        except LS.Stop as e:
            print(f"legservice: committees of the {leg}th Legislature: {e}", flush=True)
    return got.get("rows") or {}


def members(year, sid):
    """Member id -> {"name", "body", "party", "district"} (MembersBySessionID, weekly)."""
    path = os.path.join(ROOT, str(year), "members.json")
    got = load(path, {})
    if age(got.get("read")) > WEEK and "--assemble" not in _args:
        try:
            el = LS.call("MembersBySessionID", SessionID=sid)
            rows = {m.get("Member_ID"): {"name": " ".join((m.get("Full_Name") or "").split()), "body": m.get("Body"),
                                         "party": m.get("Party"), "district": m.get("District")}
                    for m in (el.findall("MEMBER") if el is not None else [])}
            if rows:
                got = {"read": now(), "rows": rows}
                save(path, got)
        except LS.Stop as e:
            print(f"legservice: members of {year}: {e}", flush=True)
    return got.get("rows") or {}


# ---- The logs --------------------------------------------------------------------------------------------------------

def months(start, end):
    """[(first day, first day of the next month), ...] from start's month to end's."""
    y, m = start.year, start.month
    out = []
    while (y, m) <= (end.year, end.month):
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        out.append((f"{y}-{m:02d}-01", f"{ny}-{nm:02d}-01"))
        y, m = ny, nm
    return out


def session_start(year):
    """Where the first copy's FromDate calls begin: prefiling opens in the November before."""
    return date(year - 1, 10, 1)


def read_logs(year, sid):
    """Bring log.json up to date: committee actions, committee roll calls, floor roll calls. Returns the bill numbers that
    any new row touched."""
    path = os.path.join(ROOT, str(year), "log.json")
    log = load(path, {"standing": {}, "svotes": {}, "fvotes": {}, "read": {}})
    read = log["read"]
    touched = set()
    today = date.today()
    finished = year < today.year and os.path.exists(os.path.join(ROOT, str(year), "complete"))
    if finished and age(read.get("fvotes")) < WEEK:
        return touched
    # Committee actions: the whole session once a day (a record: it drops referrals the Legislature removed), else what
    # changed since the day before the last read.
    try:
        if age(read.get("standing_all")) > DAY:
            el = LS.call("StandingBySessionID", SessionID=sid)
            rows = rows_of(el, "S")
            if rows:
                new = {skey(r): r for r in rows}
                touched |= {r["Bill_Number"] for k, r in new.items() if log["standing"].get(k) != r}
                touched |= {log["standing"][k]["Bill_Number"] for k in set(log["standing"]) - set(new)}
                log["standing"] = new
                read["standing_all"] = read["standing"] = now()
        elif read.get("standing"):
            stamp = now()
            el = LS.call("StandingFromDate", SessionID=sid, StartDate=before(read["standing"]))
            for r in rows_of(el, "S"):
                k = skey(r)
                if log["standing"].get(k) != r:
                    touched.add(r["Bill_Number"])
                    log["standing"][k] = r
            read["standing"] = stamp
    except LS.Stop as e:
        print(f"legservice: committee actions of {year}: {e}", flush=True)
    # Committee roll calls: a month at a time for the first copy, then from the day before the last read.
    try:
        if not read.get("svotes"):
            spans = months(session_start(year), today)
            done = set(read.get("svotes_months") or [])
            for a, b in spans:
                if a in done:
                    continue
                if out_of_time():
                    break
                for r in trans(LS.call("StandingVoteFromDateToDate", SessionID=sid, StartDate=a, EndDate=b)):
                    if log["svotes"].get(r["ID"]) != r:
                        touched.add(r.get("Bill"))
                        log["svotes"][r["ID"]] = r
                done.add(a)
                read["svotes_months"] = sorted(done)
            if all(a in done for a, _ in spans):
                read["svotes"] = now()
                read.pop("svotes_months", None)
        else:
            stamp = now()
            for r in trans(LS.call("StandingVoteFromDate", SessionID=sid, StartDate=before(read["svotes"]))):
                if log["svotes"].get(r["ID"]) != r:
                    touched.add(r.get("Bill"))
                    log["svotes"][r["ID"]] = r
            read["svotes"] = stamp
    except LS.Stop as e:
        print(f"legservice: committee roll calls of {year}: {e}", flush=True)
    # Floor roll calls: the whole session from its start once (one request, about 6 MB, 30-50 s), then from the day
    # before the last read.
    try:
        stamp = now()
        start = before(read["fvotes"]) if read.get("fvotes") else session_start(year).isoformat()
        for r in trans(LS.call("FloorVotesFromDate", SessionID=sid, StartDate=start)):
            if log["fvotes"].get(r["ID"]) != r:
                touched.add(r.get("Bill"))
                log["fvotes"][r["ID"]] = r
        read["fvotes"] = stamp
    except LS.Stop as e:
        print(f"legservice: floor roll calls of {year}: {e}", flush=True)
    save(path, log)
    return touched - {None}


def skey(r):
    return f"{r.get('Bill_Number')}|{r.get('Committee_ID')}|{r.get('Referral_Number')}"


def reduce(rows):
    """A vote log -> its roll calls: the newest row (highest ID) of each (bill, committee, referral, action time), none
    where that row is a deletion ("D"). Returns (kept rows, {"repeated": n, "deleted": n})."""
    groups = collections.defaultdict(list)
    for r in rows:
        groups[(r.get("Bill"), r.get("CmteID"), r.get("Referral"), r.get("COW_Referral"), r.get("ActionDate"))].append(r)
    kept, stats = [], collections.Counter()
    for g in groups.values():
        g.sort(key=lambda r: num(r.get("ID")))
        last = g[-1]
        stats["repeated"] += len(g) - 1
        if last.get("Type") == "D":
            stats["deleted"] += 1
            continue
        kept.append(last)
    kept.sort(key=lambda r: (r.get("ActionDate") or "", num(r.get("ID"))))
    return kept, stats


# ---- Per bill ----------------------------------------------------------------------------------------------------------

def bill_info(sid, n):
    """BillInfo -> a dict (None when the bill isn't there)."""
    el = LS.call("BillInfo", SessionID=sid, BillNum=n)
    b = el.find("BILL") if el is not None else None
    if b is None:
        return None
    out = {c.tag: (c.text or "") for c in b if not len(c)}
    out["sponsors"] = [dict(s.attrib) for s in b.iter("SPONSOR")]
    out["transmit"] = [dict(t.attrib) for t in b.findall("TRANSMIT_TO/TRANSMIT_TO")]
    return out


def floor_actions(sid, n):
    el = LS.call("FloorActionsByBill", SessionID=sid, BillNum=n)
    return trans(el)


def on_floor(n, standing, fv):
    """Whether a bill reached the floor: a Rules committee reported it, or it has a floor roll call."""
    return n in fv or any(r.get("Committee_Short_Name") == RULES and (r.get("Report_Date") or "") for r in standing.get(n, []))


# ---- Assembling a record in apps.azleg.gov's shape -------------------------------------------------------------------

FLOOR_TYPE = "F"
GOV = {"S": "Signed", "V": "Vetoed"}
VOTE = {"Y": "Y", "N": "N", "NV": "NV", "E": "E", "AB": "AB", "A": "AB", "V": "V", "P": "P"}


def tally(votes):
    c = collections.Counter(v[2] for v in votes)
    return {"Ayes": c["Y"], "Nays": c["N"], "NotVoting": c["NV"], "Excused": c["E"], "Absent": c["AB"] + c["A"],
            "Present": c["P"], "Vacant": c["V"]}


def dt(s):
    s = (s or "").strip()
    return s or None


def assemble(year, n, entry, info, floor, standing, svotes, fvotes, comms, mems):
    """One bill -> {"detail", "sponsors", "votes", "committee", "service"} as fetch_azleg.py saves it. `entry` is
    apps.azleg.gov's list entry (final disposition, substitutions, BillId; the bill-level fields until BillInfo is read),
    `info` BillInfo's answer or None, `floor` FloorActionsByBill's rows or None, the rest the reduced logs' rows of this
    bill."""
    d = {k: v for k, v in (entry or {}).items()}
    d["Number"] = n
    partial = info is None
    if info is not None:
        f = lambda k: dt(info.get(k))
        d.update({
            "ShortTitle": d.get("ShortTitle") or info.get("Short_Title") or "",
            # (Introduced_Date isn't the prefiling day: HB 2008 of 2025, prefiled 2024-12-18, says 2025-01-07. The bill
            # list's PreFileDate is kept; without one, a bill introduced before the session's second Monday of January was
            # prefiled.)
            "PreFileDate": d.get("PreFileDate") if entry else
            ((f("Introduced_Date") or "")[:10] + "T00:00:00" if (f("Introduced_Date") or "9") < f"{year}-01-08" else None),
            # (BillInfo writes the governor's action as a code, "S" or "V"; apps.azleg.gov in words. Any other code is
            # kept as it is, and azleg_source.py's UNKNOWN lists it for the data check.)
            "GovernorAction": GOV.get(f("Governor_Action"), f("Governor_Action")), "GovernorActionDate": f("Governor_Action_Date"),
            "ChapterNumber": num(info.get("Chapter_Number")) or None,
        })
        for h, H in (("House", "House"), ("Senate", "Senate")):
            d[f"{H}1stRead"] = f(f"{h}_1st_Read")
            d[f"{H}2ndRead"] = f(f"{h}_2nd_Read")
            d[f"{H}ConsentCalendarDate"] = f(f"{h}_Consent_Calendar_Date")
        d["BodyTransmittedTo"] = [{"LegislativeBody": t.get("Body"), "TransmitDate": t.get("Date"),
                                   "TransmitToInd": num(t.get("Ind"))} for t in info.get("transmit") or []]
    else:
        d["BodyTransmittedTo"] = []
    acts = []
    # Committee actions (StandingBySessionID): one row per committee and referral.
    for r in standing:
        cid = r.get("Committee_ID")
        c = comms.get(cid) or {}
        acts.append({"CommitteeId": cid, "ReferralNumber": num(r.get("Referral_Number")),
                     "DisplayOrder": num(r.get("Display_Order")) or None, "AssignedDate": dt(r.get("Assigned_Date")),
                     "ReportDate": dt(r.get("Report_Date")), "Action": (r.get("Action") or "").strip(),
                     "Ayes": num(r.get("Ayes")), "Nays": num(r.get("Nays")), "Excused": num(r.get("Excused")),
                     "NotVoting": num(r.get("Not_Voting")), "Present": num(r.get("Present")),
                     "Absent": num(r.get("Absent")), "Vacant": num(r.get("Vacant")),
                     "Committee": {"CommitteeName": clean_name(r.get("Committee_Name")) or c.get("name"),
                                   "CommitteeShortName": r.get("Committee_Short_Name") or c.get("short"),
                                   "LegislativeBody": c.get("body"), "TypeName": "Standing"}})
    # Floor actions: FloorActionsByBill when read (every action, recorded or not), else the floor roll calls alone.
    heads, votes, other = [], {}, {}
    rolls = {(r.get("CmteID"), r.get("Referral"), r.get("ActionDate")): r for r in fvotes}

    def floor_row(r, roll, i):
        cid = r.get("CmteID")
        c = comms.get(cid) or {}
        vs = (roll or {}).get("votes") or []
        t = tally(vs)
        when = dt(r.get("ActionDate"))
        short = r.get("CmteShortName") or c.get("short")
        acts.append({"CommitteeId": cid, "ReferralNumber": num(r.get("Referral")), "DisplayOrder": None,
                     "AssignedDate": when, "ReportDate": when, "Action": (r.get("Action") or "").strip(), **t,
                     "Committee": {"CommitteeName": r.get("CmteName") or c.get("name"), "CommitteeShortName": short,
                                   "LegislativeBody": c.get("body"), "TypeName": "Floor"},
                     "_order": num(r.get("Order")) or i})
        if not vs:
            return
        aid = str(roll.get("ID") or f"{cid}-{r.get('ActionDate')}")
        row = [{"Action": (r.get("Action") or "").strip().title(), "ReportDate": when, "Comments": roll.get("Comments") or "",
                **t, "Votes": [{"Vote": VOTE.get(v[2], v[2]), "MemID": v[0],
                                "Legislator": {"FullName": v[1], "Body": c.get("body")}} for v in vs]}]
        # Only the bill's own votes (third reading, final vote, reconsideration, veto override) are its roll calls, as
        # fetch_azleg.py's ROLL: the Committee of the Whole's recorded amendment motions ("MOTION", "COW") and other
        # motions ("MISC", "RECON_3RD") are kept apart ("other_votes"), never read as a passage.
        if short in ROLL:
            heads.append({"CommitteeId": cid, "CommitteeShortName": short, "CommitteeName": r.get("CmteName"),
                          "LegislativeBody": c.get("body"), "BillStatusActionId": aid, "ActionDate": when,
                          "ReferralNumber": num(r.get("Referral")), "TotalVotes": t["Ayes"]})
            votes[aid] = row
        else:
            other[aid] = [{**row[0], "CommitteeShortName": short, "LegislativeBody": c.get("body")}]

    if floor is not None:
        # (FloorActionsByBill is a log too: HB 2949 of 2025's Senate third reading is there six times, an "A" row and five
        # "U" rows. Recorded rows are reduced as the vote logs are; unrecorded ones, without an ID, kept once each.)
        recorded, kept = reduce([r for r in floor if r.get("ID")])
        plain, once = [], set()
        for r in floor:
            k = (r.get("CmteID"), r.get("Referral"), r.get("COW_Referral"), r.get("ActionDate"), r.get("Action"))
            if not r.get("ID") and k not in once:
                once.add(k)
                plain.append(r)
        floor = sorted(plain + recorded, key=lambda r: (r.get("ActionDate") or "", num(r.get("Order"))))
        seen = set()
        for i, r in enumerate(floor):
            key = (r.get("CmteID"), r.get("Referral"), r.get("ActionDate"))
            # (The roll call from the reduced log, not the bill's own answer, so a replaced row is never used.)
            roll = rolls.get(key) or (r if r.get("votes") else None)
            seen.add(key)
            floor_row(r, roll, i)
        # (A roll call FloorActionsByBill didn't list: kept, so no vote is lost.)
        for r in fvotes:
            if (r.get("CmteID"), r.get("Referral"), r.get("ActionDate")) not in seen:
                floor_row(r, r, 1000)
    else:
        for i, r in enumerate(fvotes):
            floor_row(r, r, i)
    d["BillStatusAction"] = acts
    d["FloorHeaders"] = heads
    # Committee roll calls (the reduced StandingVote log), in fetch_azleg.py's stand_rows() shape.
    committee = []
    for r in svotes:
        cid = r.get("CmteID")
        c = comms.get(cid) or {}
        t = tally(r["votes"])
        committee.append({"ID": r.get("ID"), "CommitteeId": cid, "ReferralNumber": num(r.get("Referral")), "Action": (r.get("Action") or "").strip(),
                          "ReportDate": dt(r.get("ActionDate")), **t,
                          "Committee": {"CommitteeName": clean_name(r.get("CmteName")) or c.get("name"),
                                        "CommitteeShortName": r.get("CmteShortName"), "LegislativeBody": c.get("body"),
                                        "TypeName": "Standing"},
                          "Votes": [{"LegislatorId": v[0], "Vote": VOTE.get(v[2], v[2]), "FullName": v[1], "Body": c.get("body")}
                                    for v in r["votes"]]})
    sponsors = []
    for s in (info or {}).get("sponsors") or []:
        m = mems.get(s.get("Member_ID")) or mems.get("name:" + " ".join((s.get("Member_Name") or "").split()).lower()) or {}
        sponsors.append({"SponsorType": "Prime" if s.get("Type") == "P" else "Cosponsor",
                         "DisplayOrder": num(s.get("Display_Order")), "MemID": s.get("Member_ID"),
                         "Legislator": {"FullName": " ".join((s.get("Member_Name") or m.get("name") or "").split()),
                                        "Party": m.get("party"), "Body": m.get("body")}})
    return {"detail": d, "sponsors": sponsors, "votes": votes, "other_votes": other, "committee": committee,
            "service": {"partial": partial, "floor": floor is not None}}


def build(year, only=None):
    """Assemble every bill of the session from what's saved (no requests). Returns the counts for the log."""
    folder = os.path.join(ROOT, str(year))
    log = load(os.path.join(folder, "log.json"), {})
    if not log:
        return {}
    comms = load(os.path.join(ROOT, f"committees_{legislature(year)}.json"), {}).get("rows") or {}
    mems = dict(load(os.path.join(folder, "members.json"), {}).get("rows") or {})
    # A member the session's list doesn't have yet (2027's, 2026-12-05: the 60 representatives only, no senators) by
    # name from the latest earlier session's list (ids are new each Legislature: Jake Hoffman 2496 in 2027).
    for y in sorted((int(f) for f in os.listdir(ROOT) if f.isdigit() and int(f) < year), reverse=True):
        known = {m["name"].lower() for m in mems.values() if isinstance(m, dict) and m.get("name")}
        for m in (load(os.path.join(ROOT, str(y), "members.json"), {}).get("rows") or {}).values():
            if m.get("name") and m["name"].lower() not in known:
                mems["name:" + m["name"].lower()] = m
    entries = {e["Number"]: e for e in load(os.path.join(APPS, str(year), "list.json"), []) if KEEP.match(e.get("Number") or "")}
    standing = collections.defaultdict(list)
    for r in (log.get("standing") or {}).values():
        standing[r.get("Bill_Number")].append(r)
    sv, s_stats = reduce(list((log.get("svotes") or {}).values()))
    fv, f_stats = reduce(list((log.get("fvotes") or {}).values()))
    svotes, fvotes = collections.defaultdict(list), collections.defaultdict(list)
    for r in sv:
        svotes[r.get("Bill")].append(r)
    for r in fv:
        fvotes[r.get("Bill")].append(r)
    info_dir = os.path.join(folder, "info")
    names = set(entries) | set(standing) | set(load(os.path.join(folder, "titles.json"), {})) | \
        {os.path.splitext(f)[0] for f in (os.listdir(info_dir) if os.path.isdir(info_dir) else [])}
    wanted = shown(year, names)
    counts = collections.Counter()
    for n in sorted(wanted):
        if only and n not in only:
            continue
        saved = load(os.path.join(folder, "info", f"{n}.json"), {})
        rec = assemble(year, n, entries.get(n), saved.get("info"), saved.get("floor"), standing.get(n, []),
                       svotes.get(n, []), fvotes.get(n, []), comms, mems)
        save(os.path.join(folder, "bills", f"{n}.json"), rec)
        counts["bills"] += 1
        counts["partial"] += rec["service"]["partial"]
    counts.update({f"committee roll-call rows repeated": s_stats["repeated"], "committee roll calls deleted": s_stats["deleted"],
                   "floor roll-call rows repeated": f_stats["repeated"], "floor roll calls deleted": f_stats["deleted"]})
    save(os.path.join(folder, "reduce.json"), {"svotes": dict(s_stats), "fvotes": dict(f_stats), "built": now()})
    return counts


def shown(year, names):
    """House and Senate bills, and the concurrent resolutions that go to the voters (or aren't known yet),
    as fetch_azleg.py's wanted()."""
    kind = {k: v.get("kind") for k, v in load(os.path.join(P.DATA, "azleg", "resolutions.json"), {}).get(str(year), {}).items()}
    return {n for n in names if KEEP.match(n or "") and (n[:2] in ("HB", "SB") or kind.get(n) in (None, "amendment", "measure"))}


# ---- A run -------------------------------------------------------------------------------------------------------------

def updated(year, sid, state):
    """Bills the service's change list shows changed since the day before the last read (BillsUpdated)."""
    out = set()
    if not state.get("updated"):
        state["updated"] = now()
        return out
    try:
        stamp = now()
        el = LS.call("BillsUpdated", SessionID=sid, UpdatedDate=before(state["updated"]))
        out = {(b.findtext("BillNumber") or "").strip() for b in (el.findall("Bill") if el is not None else [])}
        state["updated"] = stamp
    except LS.Stop as e:
        print(f"legservice: changed bills of {year}: {e}", flush=True)
    return out - {""}


def apps_changed(year, state):
    """Bills whose apps.azleg.gov list entry changed since the last run (the list fetch_azleg.py reads)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from states.az.fetch_azleg import sig
    rows = load(os.path.join(APPS, str(year), "list.json"), [])
    old = state.get("sigs") or {}
    new = {e["Number"]: sig(e) for e in rows if KEEP.match(e.get("Number") or "")}
    state["sigs"] = new
    return {n for n, s in new.items() if old.get(n) != s} if old else set()


def main():
    from states import window as W
    years = [y for y in range(max(FIRST, W.first_year()), date.today().year + 2)]
    if "--year" in _args:
        years = [int(_args[_args.index("--year") + 1])]
    only = set(_args[_args.index("--bills") + 1].split(",")) if "--bills" in _args else None
    if "--assemble" in _args:
        for y in years:
            print(y, dict(build(y, only)), flush=True)
        return
    if not LS.available():
        print("legservice: no credentials; bills not read", flush=True)
        return
    for year in sorted(years, reverse=True):
        sid = LS.session_id(year)
        folder = os.path.join(ROOT, str(year))
        entries = [e for e in load(os.path.join(APPS, str(year), "list.json"), []) if KEEP.match(e.get("Number") or "")]
        try:
            listed = rows_of(LS.call("BillsBySessionID", SessionID=sid), "Bill") if not out_of_time() else []
        except LS.Stop as e:
            print(f"legservice: bills of {year}: {e}", flush=True)
            listed = []
        nums = {e["Number"] for e in entries} | {(b.get("BillNumber") or "").strip() for b in listed}
        if not nums:
            continue
        os.makedirs(folder, exist_ok=True)
        if listed:
            save(os.path.join(folder, "titles.json"), {b["BillNumber"].strip(): [b.get("Initial_Title"), b.get("Current_Title")]
                                                       for b in listed if b.get("BillNumber")})
        comms = committees(year)
        members(year, sid)
        state = load(os.path.join(folder, "state.json"), {})
        touched = read_logs(year, sid) if not out_of_time() else set()
        touched |= updated(year, sid, state) | apps_changed(year, state)
        log = load(os.path.join(folder, "log.json"), {})
        standing = collections.defaultdict(list)
        for r in (log.get("standing") or {}).values():
            standing[r.get("Bill_Number")].append(r)
        fv = {r.get("Bill") for r in reduce(list((log.get("fvotes") or {}).values()))[0]}
        todo = []
        for n in sorted(shown(year, nums)):
            if only and n not in only:
                continue
            path = os.path.join(folder, "info", f"{n}.json")
            saved = load(path, {})
            need_floor = on_floor(n, standing, fv)
            if saved.get("missing") and not saved.get("info") and age(saved["missing"]) < WEEK:
                continue
            if not saved.get("info") or n in touched or (need_floor and saved.get("floor") is None):
                # Laws and bills that reached the floor first, then the rest.
                todo.append((0 if need_floor else 1, n, path, need_floor))
        todo.sort()
        done = 0
        for _, n, path, need_floor in todo:
            if out_of_time() or LS.stopped[0]:
                break
            try:
                info = bill_info(sid, n)
                floor = floor_actions(sid, n) if need_floor else None
            except LS.Stop as e:
                print(f"legservice: {year} {n}: {e}", flush=True)
                if "Invalid Bill" in str(e):
                    # (A bill apps.azleg.gov lists and the service doesn't know: its SOAP fault isn't a refusal. Noted,
                    # asked again a week later, and the run goes on.)
                    LS.stopped[0] = ""
                    save(path, {**load(path, {}), "missing": now()})
                continue
            save(path, {"info": info, "floor": floor, "read": now()})
            done += 1
        save(os.path.join(folder, "state.json"), state)
        left = len(todo) - done
        counts = build(year)
        whole = shown(year, nums) <= {os.path.splitext(f)[0] for f in os.listdir(os.path.join(folder, "info"))} \
            if os.path.isdir(os.path.join(folder, "info")) else False
        if whole and not left and not os.path.exists(os.path.join(folder, "complete")):
            open(os.path.join(folder, "complete"), "w").write(now())
        print(f"legservice: {year}: {done} bills read, {left} left; built {dict(counts)}", flush=True)


if __name__ == "__main__":
    main()

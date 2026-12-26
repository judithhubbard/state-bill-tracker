"""The Seattle City Council's bills in the shape build_data.py reads (2026-12-23; the third city, modeled on New York
City's states/nyc/convert.py). A page per two-year Council period (2026 is 2026-27; profile.py).

Source: the Council's Legistar Web API, downloaded by states/sea/fetch.py into data/sea/legistar/<period>/ (matters.json
and details/<MatterId>.json: histories, sponsors, attachments, member votes). states/sea/NOTES.md has the fields, the
action names and the traps.

Bills only: council bills ("Council Bill (CB)" while pending, "Ordinance (Ord)" once passed: the same record and number,
"CB 121276"). Resolutions, appointments, clerk files, the budget's Council Budget Actions and Statements of Legislative
Intent are left out (the shared "bills only" rule). Numbers are kept as "CB121276" and shown "CB 121276"; the house letter
is "C" (P.LOWER).

The steps, as Legistar writes them (history rows, sorted by their time: the API returns them out of order):
- "Mayor's leg transmitted to Council" (the Mayor's bills), "sent for review" (the Clerk's and the Council President's
  routing: not shown), "referred" (on the Introduction and Referral Calendar: to a committee, or to the full Council),
  "re-referred" (a new committee, as at each new period's reorganization).
- In committee: "discussed", "held", "postponed" (a motion, sometimes with a vote), "not heard in Committee", "pass",
  "pass as amended" (the committee's recommendation, with a roll call), "do not pass" (a recommendation against; the bill
  still goes to the full Council).
- "passed", "passed as amended" (the full Council, with a roll call), "not passed"; "submitted for Mayor's signature";
  then "Signed", "returned unsigned" (law without the signature after 10 days) or "vetoed", then "overridden" or
  "sustained" (the Council's reconsideration: 6 of 9 to override; CB 121283's 5-4 in November 2026 sustained the veto).
- "returned" (the Mayor back to the Clerk) and "attested by City Clerk" are paperwork: not shown. "Retired" (the Clerk
  closing stale bills, now and then: 2023-12-12, 2025-04-22, 2026-06-09) ends a bill.
A law has an ordinance number, MatterEnactmentNumber "Ord 127537".

Bills don't die when a period ends. A bill still open (not law, vetoed, failed or retired) when a new period begins is
shown in the newest period, where it is still alive, and left out of its own (carried()).
"""
import json, os, re, sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone

from states.sea import profile as P
from states.sea import seats as S

H = P.LOWER
ROOT = os.path.join(P.DATA, "legistar")
_LOADED = {}
UNKNOWN = Counter()
# The weekly claims bills ("Appropriating money to pay certain claims for the week of ..."): about 50 a year, a quarter of
# all council bills, each passed the same way; routine payments, left out as Chicago's routine ordinances are
# (states/sea/NOTES.md).
ROUTINE = re.compile(r"^(?:AN ORDINANCE\s+)?(?:relating to\s+)?appropriating money to pay certain claims\b", re.I)

KIND = {
    "mayor's leg transmitted to council": "mayorsent", "legislation transmitted to council": "",
    "sent for review": "", "returned": "", "attested by city clerk": "",
    "referred": "refer", "re-referred": "refer", "rereferred": "refer",
    "discussed": "discussed", "held": "held", "postponed": "postponed", "not heard in committee": "notheard",
    "pass": "commpass", "pass as amended": "commpass", "do not pass": "commfail",
    "passed": "passed", "passed as amended": "passed", "not passed": "failed",
    "submitted for mayor's signature": "sent", "signed": "signed", "returned unsigned": "unsigned",
    "vetoed": "veto", "sustained": "sustained", "overridden": "override", "veto overridden": "override",
    "retired": "retired", "withdrawn": "withdrawn",
}


def sessions():
    out = []
    try:
        names = os.listdir(ROOT)
    except OSError:
        return out
    for n in names:
        if n.isdigit() and os.path.exists(os.path.join(ROOT, n, "matters.json")):
            out.append(int(n))
    return sorted(out)


def number(file):
    """"CB 121276" -> "CB121276"."""
    m = re.match(r"\s*CB\s*0*(\d+)\s*$", file or "", re.I)
    return f"CB{int(m.group(1))}" if m else None


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def comm_name(body):
    """"Land Use and Sustainability Committee" -> "Land Use and Sustainability"; "Transportation and Seattle Public
    Utilities" (2022-23's, without the word) as it is; the full Council and the offices -> ""."""
    b = clean(body)
    if not b or b in ("City Council", "City Clerk", "Mayor", "Council President's Office", "Council Briefing", "Law Department") \
            or re.search(r"Department|Office|Seattle Public Utilities$", b) and "Committee" not in b and not b.startswith("Transportation and"):
        return ""
    return re.sub(r"\s+Committee$", "", b).strip()


def fmt(day):
    y, m, d = day[:10].split("-")
    return f"{'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[int(m) - 1]} {int(d)}, {y}"


def _load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def seat(name, day):
    s = S.seat_of(name, day)
    return f"{H}:{s}" if s else f"{H}?{clean(name)}"


def vote_of(rows, day, label, kind):
    """A roll call in the shared shape: [house, "F" or "C", label, day, yes, no, [[seat, "N"/"A"/"B"], ...](, "P"/"F")]."""
    if not rows:
        return None
    yes = sum(1 for v in rows if v.get("VoteValueName") == "In Favor")
    no = sum(1 for v in rows if v.get("VoteValueName") == "Opposed")
    names = []
    for v in rows:
        val = v.get("VoteValueName") or ""
        if val == "In Favor":
            continue
        names.append([seat(v.get("VotePersonName"), day), "N" if val == "Opposed" else "B" if val in ("Abstain", "Recused") else "A"])
    v = [H, kind, label, day, yes, no, sorted(names)]
    if kind == "C":
        v.append("P" if yes > no else "F")
    return v


def to_committee(text):
    """The committee a referral names: "... referred to the Public Safety Committee." -> "Public Safety"; the full
    Council -> "Council"; none named -> ""."""
    m = re.search(r"\bto the ([^.]+?)\.?\s*$", clean(text))
    if not m:
        return ""
    t = m.group(1).strip()
    if t == "City Council":
        return "Council"
    return comm_name(t) or ""


def full_title(m):
    """The whole title without "AN ORDINANCE": "Relating to land use and zoning; amending Sections ..."."""
    t = clean(m.get("MatterTitle")).rstrip(".")
    t = re.sub(r"^An ordinance\s+", "", t, flags=re.I)
    return (t[:1].upper() + t[1:]) if t else ""


# Clauses of a title that list what it amends or ratifies, not what it does: where the short title stops.
_TAIL = re.compile(r"^(?:and )?(?:amending|adding|repealing|ratifying|recodifying|renumbering|declaring an emergency|"
                   r"making technical|and confirming|lifting a proviso)\b", re.I)


def title_of(m):
    """The short title for the list: the "Relating to ..." clause and the clauses after it that say what the bill does,
    up to the first that lists sections amended or acts ratified, or about 160 characters (Seattle's titles run to
    1,000 and more; the whole title is the record's "What it does")."""
    t = full_title(m)
    parts = t.split("; ")
    out = [parts[0]]
    for p in parts[1:]:
        if _TAIL.match(p) or len("; ".join(out + [p])) > 160 and len(out) >= 2:
            break
        out.append(p)
    # (Only the subject kept, "Relating to land use and zoning": the purpose an amending clause gives, in its own words,
    # "amending Sections ... of the Seattle Municipal Code to modify development standards ..." -> ", to modify ...".)
    if len(out) == 1:
        for p in parts[1:]:
            m = re.search(r"\b(?:Code|Ordinance \d+|Chapters? [\w.]+|Sections? [\w.]+),? to (?!the\b|a\b|an\b)([a-z].{10,})$", p)
            if m:
                return cut(f"{out[0]}, to {m.group(1)}")
    return cut("; ".join(out))


def cut(t, most=170):
    """A short title kept to about two lines in the list (2026-12-23: a long second clause made rows of seven lines):
    cut at the last word before `most` characters, with "…"."""
    if len(t) <= most + 20:
        return t
    return t[:most].rsplit(" ", 1)[0].rstrip(",;") + "…"


def record(session, m, d):
    n = number(m["MatterFile"])
    hist = d.get("histories") or []
    votes_of = d.get("votes") or {}
    today = date.today().isoformat()
    steps, votes = [], []   # steps: (day, kind, text, extra)
    passed = False
    routed = ""   # (the committee the routing rows name: "sent for review. to the X Committee")
    referred = False
    for h in hist:
        day = (h.get("MatterHistoryActionDate") or "")[:10]
        if not day or day > today:
            continue
        name = clean(h.get("MatterHistoryActionName"))
        low = name.lower()
        k = KIND.get(low)
        atext = clean(h.get("MatterHistoryActionText"))
        if low == "sent for review":
            routed = to_committee(atext) or routed
        if k is None:
            UNKNOWN[name] += 1
            k = "other"
        if not k:
            continue
        body = clean(h.get("MatterHistoryActionBodyName"))
        comm = comm_name(body)
        if k == "refer":
            comm = to_committee(atext) or routed
        rc = votes_of.get(str(h.get("MatterHistoryId")))
        tally = ""
        # (After a veto, the Council's vote is on overriding it: CB 120325 of 2022, "not passed ... the Mayor's Veto was
        # sustained", 5-3; a "passed" there overrides it.)
        if k in ("passed", "failed") and any(s[1] == "veto" for s in steps):
            k = "override" if k == "passed" else "sustained"
        if k in ("commpass", "commfail") and rc:
            v = vote_of(rc, day, comm or "Committee", "C")
            if v:
                votes.append(v)
                tally = f", {v[4]}-{v[5]}"
        elif k in ("passed", "failed") and rc:
            v = vote_of(rc, day, "Council vote", "F")
            if v:
                votes.append(v)
                tally = f", {v[4]}-{v[5]}"
        elif k in ("sustained", "override") and rc:
            v = vote_of(rc, day, "Veto override", "F")
            if v:
                # (Its outcome said, not taken from more yes than no: CB 121283's 5-4 fell short of the 6 needed.)
                v.append("P" if k == "override" else "F")
                votes.append(v)
                tally = f", {v[4]}-{v[5]} (6 needed)"
        the = "the full Council" if comm == "Council" else f"the {comm} Committee" if comm else "committee"
        amended = " as amended" if "amended" in low else ""
        if k == "refer":
            text = (f"Introduced and referred to {the}" if not referred else f"Referred to {the}") if comm != "Council" else \
                ("Introduced and sent straight to the full Council" if not referred else "Sent to the full Council")
            referred = True
        else:
            text = {
                "mayorsent": "Sent to the Council by the Mayor",
                "discussed": f"Discussed in {the}", "held": f"Held in {the}", "postponed": f"Postponed in {the}",
                "notheard": f"Not taken up in {the}",
                "commpass": f"Recommended{amended} by {the}{tally}", "commfail": f"Recommended not to pass by {the}{tally}",
                "passed": f"Passed the Council{amended}{tally}", "failed": f"Failed in the Council{tally}",
                "sent": "Sent to the Mayor", "signed": "Signed by the Mayor",
                "unsigned": "Returned unsigned by the Mayor: law without the signature",
                "veto": "Vetoed by the Mayor", "override": f"Veto overridden by the Council{tally}",
                "sustained": f"Veto upheld: the Council's vote to override fell short{tally}",
                "retired": "Retired by the City Clerk (closed without a vote)", "withdrawn": "Withdrawn",
            }.get(k, name[:1].upper() + name[1:])
        if k == "passed":
            passed = True
        steps.append((day, k, text, {"comm": comm if comm != "Council" else ""}))

    law = clean(m.get("MatterEnactmentNumber"))
    lm = re.match(r"Ord\.?\s*0*(\d+)$", law, re.I)
    kinds = [k for _, k, _, _ in steps]
    law_day = ""
    if lm:
        law_day = max([x for x, k, _, _ in steps if k in ("signed", "unsigned", "override")] or [""]) \
            or (m.get("MatterEnactmentDate") or m.get("MatterPassedDate") or "")[:10]
        law_day = min(law_day or today, today)
        steps.append((law_day, "law", f"Ordinance {int(lm.group(1))}", {}))
    steps.sort(key=lambda s: s[0])

    vetoed = "veto" in kinds and "override" not in kinds
    enacted = bool(lm) and not vetoed
    if enacted:
        stage = 5
    elif vetoed:
        stage = 6
    elif "sent" in kinds or (passed and set(kinds) & {"signed", "unsigned"}):
        stage = 4
    elif passed:
        stage = 3
    else:
        # (Recommended by a committee after its last referral: a re-referral starts the committee step over.)
        last_ref = max([i for i, (_, k, _, _) in enumerate(steps) if k == "refer"] or [-1])
        stage = 1 if any(k == "commpass" for _, k, _, _ in steps[last_ref + 1:]) else 0

    refs = list(dict.fromkeys(e["comm"] for _, k, _, e in steps if k in ("refer", "discussed", "held", "postponed", "commpass", "commfail") and e.get("comm")))
    body = comm_name(m.get("MatterBodyName"))
    ended = set(kinds) & {"retired", "withdrawn", "failed"}
    last_ref = [e["comm"] for _, k, _, e in steps if k == "refer"]
    comm_now = ((last_ref[-1] if last_ref and last_ref[-1] else None) or body or (refs[-1] if refs else None)) if stage == 0 and not ended else None
    title = title_of(m)
    topics = []
    lead = re.match(r"relating to ([^;]+)", title, re.I)
    for text in ([lead.group(1)] if lead else []) + [title]:
        for tp, rx in P.TOPIC_WORDS.items():
            if rx.search(text) and tp not in topics:
                topics.append(tp)
        if topics:
            break
    if not topics:
        for c in refs:
            tp = P.committee_topic(c)
            if tp and tp not in topics:
                topics.append(tp)

    sp = d.get("sponsors") or []
    ver = max([s.get("MatterSponsorMatterVersion") or "" for s in sp] or [""], key=lambda x: (len(x), x))
    sp = sorted([s for s in sp if (s.get("MatterSponsorMatterVersion") or "") == ver], key=lambda s: s.get("MatterSponsorSequence") or 0)
    names = list(dict.fromkeys(re.sub(r"\s+", " ", clean(s.get("MatterSponsorName"))) for s in sp if s.get("MatterSponsorName")))
    sponsor = names[0] if names else "—"
    first_day = (m.get("MatterIntroDate") or "")[:10] or today
    district = S.seat_of(sponsor, first_day) or 0 if names else 0
    by_mayor = "mayorsent" in kinds
    dsc = ("In committee" if comm_now else "Introduced") if stage == 0 else \
        {1: "Recommended by committee", 3: "Passed the Council", 4: "With the Mayor", 5: "Became law", 6: "Vetoed"}[stage]
    if stage < 3 and ended:
        dsc = "Withdrawn" if "withdrawn" in kinds else "Failed in the Council" if "failed" in kinds else "Retired (closed without a vote)"

    def dates(test, mode="last"):
        ds = sorted({x for x, k, _, _ in steps if test(k) and x})
        return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

    days = [x for x, _, _, _ in steps if x]
    intro = (m.get("MatterIntroDate") or "")[:10]
    votes.sort(key=lambda v: v[3])
    # (Legistar's forwarding address: the API's MatterId isn't the web page's ID, so LegislationDetail.aspx?ID=<MatterId>
    # answered "Invalid parameters!" for every bill; gateway.aspx?M=L&ID=<MatterId> sends to the bill's page. 2026-12-24.)
    link = f"https://seattle.legistar.com/gateway.aspx?M=L&ID={m['MatterId']}"
    return {
        "nums": [n], "base": [n], "prev": set(),
        "title": title, "summary": full_title(m), "act": "", "lawCode": f"Ordinance {int(lm.group(1))}" if lm else "", "law": None, "laws": [],
        "comms": sorted({f"{H} · {c}" for c in refs}), "topics": topics, "places": [],
        "narrow": P.narrow_kind(title), "shell": False,
        "commFate": "passed" if stage >= 1 else "none", "mainTopic": topics[0] if topics else "",
        "local": False, "senDeleg": False, "asmDeleg": False, "budget": False,
        "passedS": stage >= 3, "passedA": stage >= 3, "program": "Mayor" if by_mayor else None,
        "stage": stage, "passedIn": None, "chapter": None,
        "veto": None, "memo": "", "vetoMemo": None, "simText": title, "comm": comm_now,
        # (Introduced: the Council's first referral, where there is one, as "Every action" shows it; Legistar's intro date is
        # the day the bill was filed, a week earlier: CB 121283's history said Aug 11, its actions Aug 18. 2026-12-25.)
        "first": min([x for x, k, _, _ in steps if k == "refer" and x] or days + ([intro] if intro else []), default=f"{session}-01-01"),
        "last": max(days, default=intro or f"{session}-01-01"),
        "cosp": max(0, len(names) - 1),
        # (Reached the floor: the committee's recommendation, else the Council's vote itself: bills sent straight to the
        # full Council have no committee step.)
        "keyDates": [dates(lambda k: k == "commpass", "first") or dates(lambda k: k in ("passed", "failed"), "first"), "", dates(lambda k: k == "passed", "all"), "",
                     dates(lambda k: k == "sent") if stage >= 4 else "",
                     dates(lambda k: k in ("signed", "unsigned", "override")) or (law_day if stage == 5 else ""),
                     dates(lambda k: k == "veto")],
        "votes": votes, "firstComms": [(H, refs[0], stage >= 1)] if refs else [],
        "vers": [{"p": n, "sponsor": sponsor, "district": district, "cosponsors": names[1:], "primes": 1,
                  "cosp": max(0, len(names) - 1), "statusDesc": dsc, "committee": comm_now,
                  "actions": [[x, t] for x, _, t, _ in steps], "link": link}],
        "_id": m["MatterId"],
    }


def is_open(rec):
    """Still alive: not law, vetoed, failed, withdrawn or retired."""
    if rec["stage"] in (5, 6):
        return False
    return not re.match(r"(Withdrawn|Failed|Retired)", rec["vers"][0]["statusDesc"])


def _records(session):
    folder = os.path.join(ROOT, str(session))
    today = date.today().isoformat()
    ms = [m for m in _load(os.path.join(folder, "matters.json"), []) if number(m.get("MatterFile"))]
    out = []
    for m in sorted(ms, key=lambda m: int(number(m["MatterFile"])[2:])):
        if not clean(m.get("MatterTitle")) or ROUTINE.search(clean(m.get("MatterTitle"))):
            continue
        if (m.get("MatterIntroDate") or "")[:10] > today:
            continue  # (on an Introduction and Referral Calendar still to come)
        d = _load(os.path.join(folder, "details", f"{m['MatterId']}.json"), {})
        out.append(record(session, m, d))
    return out


def load_session(session):
    """(records, number -> record index, fetched time, delegation). The newest period also holds the earlier periods'
    bills still open; the earlier periods leave them out (carried over: bills don't die when a period ends)."""
    if session in _LOADED:
        return _LOADED[session]
    newest = max(sessions() or [session])
    own = _records(session)
    if session == newest:
        carried = [r for s in sessions() if s < session for r in _records(s) if is_open(r)]
        recs = carried + own
    else:
        recs = [r for r in own if not is_open(r)]
    out, index, texts = [], {}, {}
    for rec in recs:
        if rec["nums"][0] in index:
            continue
        index[rec["nums"][0]] = len(out)
        out.append(rec)
        # (The whole title, where the list shows a shorter one: what the bill does, in the Clerk's words.)
        if rec["summary"] != rec["title"]:
            texts[rec["nums"][0]] = {"statement": rec["summary"] + ".", "label": "From the bill's full title."}
    os.makedirs(P.DATA, exist_ok=True)
    json.dump(texts, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    fetched = ""
    try:
        fetched = open(os.path.join(P.DATA, "last_checked")).read().strip()
    except OSError:
        pass
    # (In the city's own time, as every place's stamp: last_checked is UTC.)
    try:
        from zoneinfo import ZoneInfo
        w = datetime.fromisoformat(fetched.replace("Z", "+00:00"))
        fetched = (w if w.tzinfo else w.replace(tzinfo=timezone.utc)).astimezone(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        fetched = fetched[:16].replace("T", " ")
    _LOADED[session] = (out, index, fetched, {"SENATE": [], "ASSEMBLY": []})
    return _LOADED[session]


def agendas(session):
    """Bills on upcoming meetings (fetch.py's events.json): {"CB121346": [["Council Transportation, ...",
    "2027-01-06T09:30:00", "hearing"]]}. A committee meeting is a hearing; the City Council's meeting a vote."""
    if session != max(sessions() or [0]):
        return {}
    out = defaultdict(list)
    for e in _load(os.path.join(ROOT, "events.json"), []):
        if e.get("EventAgendaStatusName") == "Deferred" or "cancel" in (e.get("EventAgendaStatusName") or "").lower():
            continue
        body = clean(e.get("EventBodyName"))
        when = (e.get("EventDate") or "")[:10] + "T" + _time(e.get("EventTime"))
        comm = comm_name(body)
        what = "hearing" if comm else "floor" if body == "City Council" else ""
        if not what:
            continue
        for i in e.get("_items") or []:
            n = number(i.get("EventItemMatterFile"))
            # ("Council floor" for the full Council's meeting: data_check's agenda shape.)
            e_ = [f"Council {comm}" if comm else "Council floor", when, what]
            if n and e_ not in out[n]:
                out[n].append(e_)
    return dict(out)


def _time(t):
    m = re.match(r"\s*(\d{1,2}):(\d{2})\s*([AP]M)", t or "", re.I)
    if not m:
        return "00:00:00"
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
    return f"{h:02d}:{m.group(2)}:00"


def parties(session, recs):
    """Seattle's Councilmembers are elected without party labels (nonpartisan): none."""
    return {}


def checks(session):
    recs = load_session(session)[0]
    c = Counter(r["stage"] for r in recs)
    return {"records": len(recs), "by stage": dict(sorted(c.items())),
            "ended": dict(Counter(r["vers"][0]["statusDesc"] for r in recs if r["stage"] < 3 and not is_open(r))),
            "carried in": sum(1 for r in recs if r["first"] < f"{session}-01-01"),
            "votes": sum(len(r["votes"]) for r in recs),
            "names not tied to a seat": sum(1 for r in recs for v in r["votes"] for s, _ in v[6] if "?" in s)}


if __name__ == "__main__":
    for s in sessions():
        print(s, checks(s))
    if UNKNOWN:
        print("action names not known:", dict(UNKNOWN))

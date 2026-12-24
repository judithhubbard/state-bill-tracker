"""The New York City Council's local law bills in the shape build_data.py reads (2026-12-20; the first city). A page per
two-year session (2026 is 2026-27). The model is the District of Columbia (states/dc/convert.py): one house, a Mayor who
signs or vetoes.

Source: the Council's Legistar Web API, downloaded by states/nyc/fetch.py into data/nyc/legistar/<session>/ (matters.json
and details/<MatterId>.json: histories, sponsors, attachments, member votes). notes/nyc-council-survey.md has the fields,
the action names and the traps.

Bills only: "Introduction" (local law bills, "Int 1252-2026"); resolutions, land use, oversight items and the Mayor's
messages are left out (the shared "bills only" rule). Numbers are kept as "INT1252" and shown "Int 1252"
(lists_pages/billfacts.js's numText()); the house letter is "I" (P.LOWER), so a number's first letter is its house, as
elsewhere.

The steps, as Legistar writes them (history rows, sorted by their time: the API returns them out of order):
- "Introduced by Council", "Referred to Comm by Council" (preconsidered bills, "P-C Item ...", go through committee
  before they're introduced, and show a stray referral after the Council's vote, which is ignored: the survey, item 9).
- "Hearing Held by Committee", "Laid Over by Committee", "Amended by Committee", "Approved by Committee" (a roll call).
- "Approved by Council" (a roll call: passed), "Sent to Mayor by Council", "Hearing Held by Mayor" (the Mayor's public
  hearing on local laws), then one of: "Signed Into Law by Mayor"; "Returned Unsigned by Mayor" and "City Charter Rule
  Adopted" (law without the Mayor's signature after 30 days, the most common route); "Vetoed by Mayor", then perhaps
  "Overridden by Council" (two-thirds, 34 of 51, a roll call; the new Council of 2026 overrode 17 vetoes of 2024-25 bills
  on 2026-01-29, so an override can come in the next session).
- "Filed (End of Session)" (December 31 of the odd year) and "Withdrawn" end a bill.
A law has a local law number, MatterEnactmentNumber "2026/178" ("Local Law 178 of 2026"; numbered by calendar year). A
bill marked enacted without one (Int 0908-2024, which needed a referendum that wasn't held) isn't counted a law.
"""
import json, os, re
from collections import Counter, defaultdict
from datetime import date

from states.nyc import profile as P

H = P.LOWER
ROOT = os.path.join(P.DATA, "legistar")
_LOADED = {}

KIND = {
    "Introduced by Council": "intro", "Referred to Comm by Council": "refer",
    "Hearing Held by Committee": "hearing", "Hearing on P-C Item by Comm": "hearing",
    "Laid Over by Committee": "laidover", "Amended by Committee": "amended", "P-C Item Laid Over by Comm": "laidover",
    "Approved by Committee": "commpass", "P-C Item Approved by Comm": "commpass",
    "Disapproved by Committee": "commfail", "Failed by Committee": "commfail",
    "Approved by Council": "passed", "Disapproved by Council": "failed", "Failed by Council": "failed",
    "Sent to Mayor by Council": "sent", "Hearing Held by Mayor": "mayorhearing", "Hearing Scheduled by Mayor": "mayorsched",
    "Signed Into Law by Mayor": "signed", "City Charter Rule Adopted": "nosign", "Returned Unsigned by Mayor": "unsigned",
    "Vetoed by Mayor": "veto", "Overridden by Council": "override", "Recved from Mayor by Council": "back",
    "Filed (End of Session)": "filed", "Withdrawn": "withdrawn",
    # (Closed during the session without a vote, 2026-12-20: five 2026 bills "Filed by Administration".)
    "Filed by Council": "closed", "Filed by Administration": "closed",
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
    """"Int 1252-2026" (or "int 0201-2026") -> "INT1252"."""
    m = re.match(r"\s*int\.?\s*0*(\d+)-\d{4}", file or "", re.I)
    return f"INT{int(m.group(1))}" if m else None


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def comm_name(body):
    """"Committee on General Welfare" -> "General Welfare"."""
    b = clean(body)
    return re.sub(r"^(?:Committee|Subcommittee) on (?:the )?", "", b) if re.match(r"(?:Sub)?[Cc]ommittee on", b) else ""


def fmt(day):
    y, m, d = day[:10].split("-")
    return f"{'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[int(m) - 1]} {int(d)}, {y}"


def _load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def members():
    """{PersonId: (seat "I:7", name)} for everyone who held a district seat since the window began (officerecords)."""
    out = {}
    for r in sorted(_load(os.path.join(ROOT, "officerecords.json"), []), key=lambda r: r.get("OfficeRecordStartDate") or ""):
        if r.get("OfficeRecordBodyName") != "City Council":
            continue
        m = re.match(r"District (\d+)", clean(r.get("OfficeRecordExtraText")))
        if m:
            out[r["OfficeRecordPersonId"]] = (f"{H}:{int(m.group(1))}", clean(r.get("OfficeRecordFullName")))
    return out


def seats_on(day):
    """{PersonId: seat} for the members in office on a day (a seat changes hands at a new term or a special election)."""
    out = {}
    for r in _load(os.path.join(ROOT, "officerecords.json"), []):
        if r.get("OfficeRecordBodyName") != "City Council":
            continue
        m = re.match(r"District (\d+)", clean(r.get("OfficeRecordExtraText")))
        if m and (r.get("OfficeRecordStartDate") or "")[:10] <= day <= (r.get("OfficeRecordEndDate") or "9999")[:10]:
            out[r["OfficeRecordPersonId"]] = f"{H}:{int(m.group(1))}"
    return out


_TERM_SEATS = {}


def term_seats(day):
    """{PersonId: seat} from the contact file of the term holding a day (2022-23's members who left in 2023, as Ari Kagan
    or Kristin Richardson Jordan, have office records without a district: their seats are in contacts_2022.json, from
    the archived district pages, 2026-12-20)."""
    y = int(day[:4])
    s = P.session_of(y)
    if s not in _TERM_SEATS:
        c = _load(os.path.join(P.DATA, f"contacts_{s}.json"), {}) or {}
        _TERM_SEATS[s] = {v["id"]: k for k, v in (c.get("people") or {}).items() if v.get("id")}
    return _TERM_SEATS[s]


def vote_of(rows, day, label, kind, comm=""):
    """A roll call in the shared shape: [house, "F" or "C", label, day, yes, no, [[seat, "N"/"A"/"B"], ...](, "P"/"F")]."""
    if not rows:
        return None
    seat = seats_on(day)
    who = members()
    yes = sum(1 for v in rows if v.get("VoteValueName") == "Affirmative")
    no = sum(1 for v in rows if v.get("VoteValueName") == "Negative")
    names = []
    for v in rows:
        val = v.get("VoteValueName") or ""
        if val == "Affirmative":
            continue
        s = (seat.get(v.get("VotePersonId")) or (who.get(v.get("VotePersonId")) or (None,))[0]
             or term_seats(day).get(v.get("VotePersonId")) or f"{H}?{clean(v.get('VotePersonName'))}")
        names.append([s, "N" if val == "Negative" else "B" if val in ("Abstain", "Present", "Conflict") else "A"])
    v = [H, kind, label, day, yes, no, sorted(names)]
    if kind == "C":
        v.append("P" if yes > no else "F")
    return v


def record(session, m, d):
    n = number(m["MatterFile"])
    hist = d.get("histories") or []
    votes_of = d.get("votes") or {}
    today = date.today().isoformat()
    steps, votes = [], []   # steps: (day, kind, text, extra)
    passed = False
    for h in hist:
        day = (h.get("MatterHistoryActionDate") or "")[:10]
        if not day or day > today:
            continue
        name = clean(h.get("MatterHistoryActionName"))
        k = KIND.get(name)
        comm = comm_name(h.get("MatterHistoryActionBodyName"))
        if k == "refer" and not comm:
            comm = comm_name(m.get("MatterBodyName"))  # (the referral is the full Council's act: the bill's committee)
        rc = votes_of.get(str(h.get("MatterHistoryId")))
        tally = ""
        if k in ("commpass", "commfail") and rc:
            v = vote_of(rc, day, comm or "Committee", "C", comm)
            if v:
                votes.append(v)
                tally = f", {v[4]}-{v[5]}"
        elif k in ("passed", "failed", "override") and rc:
            v = vote_of(rc, day, "Veto override" if k == "override" else "Council vote", "F")
            if v:
                votes.append(v)
                tally = f", {v[4]}-{v[5]}"
        if k == "refer" and passed:
            continue  # (a preconsidered bill's stray referral after the Council's vote)
        the = f"the Committee on {comm}" if comm else "committee"
        text = {
            "intro": "Introduced", "refer": f"Referred to {the}",
            "hearing": f"Hearing held by {the}", "laidover": f"Laid over by {the}", "amended": f"Amended by {the}",
            "commpass": f"Approved by {the}{tally}", "commfail": f"Not approved by {the}{tally}",
            "passed": f"Passed the Council{tally}", "failed": f"Failed in the Council{tally}",
            "sent": "Sent to the Mayor", "mayorhearing": "Public hearing held by the Mayor",
            "mayorsched": "Public hearing scheduled by the Mayor",
            "signed": "Signed into law by the Mayor", "nosign": "Became law without the Mayor's signature (30 days passed)",
            "unsigned": "Returned unsigned by the Mayor", "veto": "Vetoed by the Mayor",
            "override": f"Veto overridden by the Council{tally}", "back": "Returned to the Council by the Mayor",
            "filed": "Filed at the end of the session (died)", "withdrawn": "Withdrawn by the sponsor",
            "closed": "Filed by the Council, closed without a vote",
        }.get(k, name)
        if k == "passed":
            passed = True
        steps.append((day, k, text, {"comm": comm}))

    law = clean(m.get("MatterEnactmentNumber"))
    lm = re.match(r"(\d{4})/0*(\d+)$", law)
    kinds = [k for _, k, _, _ in steps]
    law_day = ""
    if lm:
        law_day = (m.get("MatterEnactmentDate") or "")[:10] or max([d for d, k, _, _ in steps if k in ("signed", "nosign", "unsigned", "override")] or [""])
        law_day = min(law_day or today, today)
        steps.append((law_day, "law", f"Local Law {int(lm.group(2))} of {lm.group(1)}", {}))
    steps.sort(key=lambda s: s[0])

    # (A law: its local law number; or, without one, the Council's own "Enacted" with the step that made it law: Int 908
    # of 2024, law without the Mayor's signature July 2024, unnumbered while its need for a referendum was disputed.)
    enacted = bool(lm) or (m.get("MatterStatusName") == "Enacted" and bool(set(kinds) & {"signed", "nosign", "override"}))
    vetoed = "veto" in kinds and "override" not in kinds
    if enacted:
        stage = 5
    elif vetoed:
        stage = 6
    elif "sent" in kinds or (passed and set(kinds) & {"mayorhearing", "signed", "nosign", "unsigned"}):
        stage = 4
    elif passed:
        stage = 3
    elif "commpass" in kinds:
        stage = 1
    else:
        stage = 0

    refs = list(dict.fromkeys(e["comm"] for _, k, _, e in steps if k in ("refer", "hearing", "laidover", "amended", "commpass") and e.get("comm")))
    body = comm_name(m.get("MatterBodyName"))
    if body and body not in refs:
        refs.insert(0, body)
    ended = set(kinds) & {"filed", "withdrawn", "closed"}
    comm_now = (body or (refs[-1] if refs else None)) if stage == 0 and not ended else None
    title = clean(m.get("MatterName")).rstrip(".")
    topics = []
    for c in refs:
        tp = P.committee_topic(c)
        if tp and tp not in topics:
            topics.append(tp)
    if not topics:
        for tp, rx in P.TOPIC_WORDS.items():
            if rx.search(title) and tp not in topics:
                topics.append(tp)

    sp = d.get("sponsors") or []
    ver = max([s.get("MatterSponsorMatterVersion") or "" for s in sp] or [""])
    sp = sorted([s for s in sp if (s.get("MatterSponsorMatterVersion") or "") == ver], key=lambda s: s.get("MatterSponsorSequence") or 0)
    by_mayor = any("request of the Mayor" in (s.get("MatterSponsorName") or "") for s in sp)
    names = list(dict.fromkeys(clean(s.get("MatterSponsorName")) for s in sp
                               if s.get("MatterSponsorName") and "request of" not in s["MatterSponsorName"]))
    sponsor = names[0] if names else "—"
    district = 0
    if sp:
        seat = (members().get(sp[0].get("MatterSponsorNameId")) or (None,))[0]
        district = int(seat.split(":")[1]) if seat else 0
    dsc = ("In committee" if comm_now else "Introduced") if stage == 0 else \
        {1: "Approved by committee", 3: "Passed the Council", 4: "With the Mayor", 5: "Became law", 6: "Vetoed"}[stage]
    if stage < 3 and ended:
        dsc = "Withdrawn" if "withdrawn" in kinds else "Closed without a vote" if "closed" in kinds else "Died at the end of the session"

    def dates(test, mode="last"):
        ds = sorted({x for x, k, _, _ in steps if test(k) and x})
        return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

    days = [x for x, _, _, _ in steps if x]
    intro = (m.get("MatterIntroDate") or "")[:10]
    votes.sort(key=lambda v: v[3])
    # (Legistar's forwarding address: the API's MatterId isn't the web page's ID, so LegislationDetail.aspx?ID=<MatterId>
    # answered "Invalid parameters!" for every bill; gateway.aspx?M=L&ID=<MatterId> sends to the bill's page. 2026-12-24.)
    link = f"https://legistar.council.nyc.gov/gateway.aspx?M=L&ID={m['MatterId']}"
    return {
        "nums": [n], "base": [n], "prev": set(),
        "title": title, "summary": title, "act": "", "lawCode": "", "law": None, "laws": [],
        "comms": sorted({f"{H} · {c}" for c in refs}), "topics": topics, "places": [],
        "narrow": P.narrow_kind(title), "shell": False,
        "commFate": "passed" if stage >= 1 else "none", "mainTopic": topics[0] if topics else "",
        "local": False, "senDeleg": False, "asmDeleg": False, "budget": False,
        "passedS": stage >= 3, "passedA": stage >= 3, "program": "Mayor" if by_mayor else None,
        "stage": stage, "passedIn": None, "chapter": None,
        "veto": None, "memo": "", "vetoMemo": None, "simText": title, "comm": comm_now,
        "first": min(days + ([intro] if intro else []), default=f"{session}-01-01"),
        "last": max(days, default=intro or f"{session}-01-01"),
        "cosp": max(0, len(names) - 1),
        # (Reached the floor: the committee's approval, else the Council's vote itself: a bill the Council passed got past
        # its committee, recorded or not.)
        "keyDates": [dates(lambda k: k == "commpass", "first") or dates(lambda k: k == "passed", "first"), "", dates(lambda k: k == "passed", "all"), "",
                     dates(lambda k: k == "sent") if stage >= 4 else "",
                     dates(lambda k: k in ("signed", "nosign", "override")) or (law_day if stage == 5 else ""),
                     dates(lambda k: k == "veto")],
        "votes": votes, "firstComms": [(H, refs[0], stage >= 1)] if refs else [],
        "vers": [{"p": n, "sponsor": sponsor, "district": district, "cosponsors": names[1:], "primes": 1,
                  "cosp": max(0, len(names) - 1), "statusDesc": dsc, "committee": comm_now,
                  "actions": [[x, t] for x, _, t, _ in steps], "link": link}],
        "_earlier": clean(m.get("MatterEXText1")),
        "_id": m["MatterId"],
    }


def load_session(session):
    """(records, number -> record index, fetched time, delegation)."""
    if session in _LOADED:
        return _LOADED[session]
    folder = os.path.join(ROOT, str(session))
    ms = [m for m in _load(os.path.join(folder, "matters.json"), []) if number(m.get("MatterFile")) and
          (m.get("MatterTypeName") or "") == "Introduction"]
    recs, index, texts = [], {}, {}
    for m in sorted(ms, key=lambda m: int(number(m["MatterFile"])[3:])):
        d = _load(os.path.join(folder, "details", f"{m['MatterId']}.json"), {})
        # (A number with no name, no title, no summary and no sponsor is a placeholder, not a bill: Int 612 and Int 634 of
        # 2026, "Introduced" with nothing else, 2026-12-21. Left out, as build_data.py leaves out numbers without dates.)
        if not (clean(m.get("MatterName")) or clean(m.get("MatterTitle")) or clean(m.get("MatterEXText5")) or d.get("sponsors")):
            continue
        rec = record(session, m, d)
        if rec["nums"][0] in index:
            continue
        index[rec["nums"][0]] = len(recs)
        recs.append(rec)
        s = clean(m.get("MatterEXText5"))
        if s:
            texts[rec["nums"][0]] = {"statement": s, "label": "From the Council's summary of the bill."}
    # The same bill in the session before: Legistar names it (MatterEXText1, "Int 0123-2024").
    for r in recs:
        e = re.match(r"\s*int\.?\s*0*(\d+)-(\d{4})", r.get("_earlier") or "", re.I)
        if e and P.session_of(int(e.group(2))) == P.previous_session(session):
            r["prev"].add((P.previous_session(session), f"INT{int(e.group(1))}"))
    os.makedirs(P.DATA, exist_ok=True)
    json.dump(texts, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    meta = _load(os.path.join(ROOT, "meta.json"), {})
    fetched = meta.get("people") or ""
    try:
        fetched = open(os.path.join(P.DATA, "last_checked")).read().strip()
    except OSError:
        pass
    # (In the city's own time, as every place's stamp: last_checked is UTC, which put the page's "updated" time hours
    # ahead; the site check caught it on launch day, 2026-12-21.)
    try:
        from datetime import datetime, timezone
        from zoneinfo import ZoneInfo
        w = datetime.fromisoformat(fetched.replace("Z", "+00:00"))
        fetched = (w if w.tzinfo else w.replace(tzinfo=timezone.utc)).astimezone(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        fetched = fetched[:16].replace("T", " ")
    _LOADED[session] = (recs, index, fetched, {"SENATE": [], "ASSEMBLY": []})
    return _LOADED[session]


def agendas(session):
    """Bills on upcoming meetings (fetch.py's events.json): {"INT167": [["Council Health", "2026-12-03T10:00:00", "hearing"]]}.
    A committee meeting is a hearing; the Stated Meeting (the full Council) a vote."""
    if session != max(sessions() or [0]):
        return {}
    out = defaultdict(list)
    for e in _load(os.path.join(ROOT, "events.json"), []):
        if e.get("EventAgendaStatusName") == "Deferred":
            continue
        body = clean(e.get("EventBodyName"))
        when = (e.get("EventDate") or "")[:10] + "T" + _time(e.get("EventTime"))
        comm = comm_name(body)
        what = "hearing" if comm else "floor" if body == "City Council" else ""
        if not what:
            continue
        for i in e.get("_items") or []:
            n = number(i.get("EventItemMatterFile"))
            if n:
                out[n].append([f"Council {comm}" if comm else "Council", when, what])
    return dict(out)


def _time(t):
    m = re.match(r"\s*(\d{1,2}):(\d{2})\s*([AP]M)", t or "", re.I)
    if not m:
        return "00:00:00"
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
    return f"{h:02d}:{m.group(2)}:00"


def checks(session):
    recs = load_session(session)[0]
    c = Counter(r["stage"] for r in recs)
    return {"records": len(recs), "by stage": dict(sorted(c.items())),
            "votes": sum(len(r["votes"]) for r in recs),
            "names not tied to a seat": sum(1 for r in recs for v in r["votes"] for s, _ in v[6] if "?" in s)}


if __name__ == "__main__":
    for s in sessions():
        print(s, checks(s))


def parties(session, recs):
    """(house, name) -> party, for the names bills use (sponsors, Legistar's names): from the Council's districts page
    (contacts_<session>.json, and the latest session's for members still sitting). Members who left before the page was
    first read (2026-12-20) have none yet."""
    words = {"Democratic": "D", "Republican": "R"}
    by_key = {}
    for s in sorted({session, max(sessions() or [session])}):
        c = _load(os.path.join(P.DATA, f"contacts_{s}.json"), {}) or {}
        for p in (c.get("people") or {}).values():
            if words.get(p.get("party")):
                by_key[re.sub(r"[^a-z ]", "", clean(p.get("name")).lower())] = words[p["party"]]
    names = {v["sponsor"] for r in recs for v in r["vers"]} | {n for r in recs for v in r["vers"] for n in v["cosponsors"]}
    names |= {n for _, n in members().values()}
    out = {}
    for n in names:
        k = re.sub(r"[^a-z ]", "", clean(n).lower())
        if k in by_key:
            out[(H, n)] = by_key[k]
    return out

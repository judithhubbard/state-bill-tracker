"""The Chicago City Council's ordinances in the shape build_data.py reads (2026-12-21; the second city, after New York
City). A page per Council term (2023 is May 2023 to May 2027: terms.py). The model is states/nyc/convert.py: one house, a
Mayor who can veto.

Source: the City Clerk's eLMS public API, downloaded by states/chi/fetch.py into data/chi/elms/ (<fileYear>.json lists and
matters/<matterId>.json records: actions with members' votes, sponsors, attachments). states/chi/NOTES.md has the fields,
the action names and the traps.

Ordinances only, and only those the Clerk doesn't mark routine (fetch.py); journal corrections are left out. Numbers are
the Clerk's ("O2025-0017549"; a substitute keeps the matter and its digits as "SO2025-0017549"): kept as "O20250017549"
and shown "O2025-0017549" (lists_pages/billfacts.js's numText()); the house letter is "O" (P.LOWER).

The steps (actions, sorted by their day and then the Clerk's `sort`: the API returns them out of order; a committee's
action dated 1900-01-01 is a placeholder, left out):
- "Referred" (to a committee, by the Council), "Re-Referred", "Recommended for Re-Referral", "Committee Discharged";
- "Recommended to Pass" (the committee's approval, often with a roll call of its members), "Recommended Do Not Pass",
  "Held in Committee", "Substituted" (in committee or on the floor), "Amended";
- "Deferred and Published" (two members delay the vote to the next meeting), "Passed" (the Council, a roll call of all
  50), "Failed to Pass", "Published in Special Pamphlet";
- "Signed by Mayor" (rare: most ordinances take effect without a signature), "Vetoed" (the veto letter is read at the
  next regular meeting at least five days after passage; overriding takes 34 of 50).
A passed ordinance becomes law when the Mayor hasn't vetoed it by the Council's next regular meeting at least five days
after its passage (the Council's vote days in the records: `_meetings`); until then it's with the Mayor.
"""
import json, os, re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

from states.chi import profile as P
from states.chi import terms as T

H = P.LOWER
ROOT = os.path.join(P.DATA, "elms")
_LOADED = {}
_ALL = None

KIND = {
    "Introduced": "intro", "Direct Introduction": "intro", "Referred": "refer", "Re-Referred": "refer",
    "Recommended for Re-Referral": "rerefer", "Committee Discharged": "discharged",
    "Recommended to Pass": "commpass", "Recommended Do Not Pass": "commfail", "Held in Committee": "held",
    "Substituted": "substituted", "Amended": "amended", "Deferred and Published": "deferred",
    "Immediate Consideration": "immediate", "Passed": "passed", "Passed as Substitute": "passed",
    "Failed to Pass": "failed", "Published in Special Pamphlet": "published", "Signed by Mayor": "signed",
    "Vetoed": "veto", "Repealed": "repealed", "Withdrawn": "withdrawn", "Filed": "filed",
    # (The records from before eLMS, filed 2019-2022, and a few since: 2026-12-21.)
    "Substituted in Committee": "substituted", "Substituted-Aggregated": "substituted", "Amended in Committee": "amended",
    "Placed on File": "filed", "Rules Suspended - Immediate Consideration": "immediate", "Add Co-Sponsor(s)": "cosponsor",
}
# Same-day actions in their natural order, where the record's own order (sort) doesn't tell: the older records give every
# action sort 0, and listed SO2021-5476's "Recommended to Pass" before its "Direct Introduction".
RANK = {k: i for i, k in enumerate(["intro", "refer", "cosponsor", "substituted", "amended", "rerefer", "held", "discharged",
                                    "commpass", "commfail", "deferred", "immediate", "published", "passed", "failed",
                                    "signed", "veto", "repealed", "withdrawn", "filed"])}


def clean(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def comm_name(body):
    """"Committee on Finance" -> "Finance"; "Joint Committee: Budget ...; Finance" -> "Budget ... and Finance"."""
    b = clean(body)
    if b.startswith("Joint Committee:"):
        parts = [clean(p) for p in b.split(":", 1)[1].split(";") if clean(p)]
        return " and ".join(parts)
    n = re.sub(r"^(?:Committee|Subcommittee) on (?:the )?", "", b) if re.match(r"(?:Sub)?[Cc]ommittee on", b) else ""
    # (The page adds " Committee" to a name ("Finance Committee"): "Committees and Rules Committee" read wrong, 2026-12-22,
    # so this one keeps its full name, which the page leaves as it is.)
    return "Committee on Committees and Rules" if n == "Committees and Rules" else n


def number(rec_no):
    """"O2025-0017549" or "SO2025-0017549" -> "O20250017549"; before 2023's new system, "O2021-5440" -> "O20215440" (the
    digits as the Clerk writes them, so the shown form, shown(), is the Clerk's)."""
    m = re.match(r"\s*S?O(\d{4})-(\d+)\s*$", rec_no or "")
    return f"O{m.group(1)}{m.group(2)}" if m else None


def shown(n):
    """"O20250017549" -> "O2025-0017549"."""
    return f"O{n[1:5]}-{n[5:]}"


def person_name(s):
    """"Lee, Nicole T." -> "Nicole T. Lee"; "Brian Hopkins" stays."""
    s = clean(s)
    # (Not people: the Clerk's sponsor for ordinances a city department sends, and for other bodies' transmittals.)
    s = {"Dept./Agency": "A city department", "Misc. Transmittal": "Transmitted to the Council"}.get(s, s)
    if "," in s:
        # ("Burnett, Jr., Walter" -> "Walter Burnett Jr.")
        last, first = s.split(",", 1)
        suffix = ""
        # (and "Scott, Jr. Michael" -> "Michael Scott Jr.", 2026-12-21: no comma after the suffix)
        m = re.match(r"\s*(Jr\.|Sr\.|Jr|Sr|III|II|IV)(?=[\s,])\s*,?\s*(.*)", first)
        if m:
            suffix, first = " " + m.group(1), m.group(2)
        s = f"{clean(first)} {clean(last)}{suffix}"
    return re.sub(r"\s+", " ", s).strip()


def _load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def lists():
    """Every downloaded list entry, by matterId."""
    out = {}
    try:
        names = os.listdir(ROOT)
    except OSError:
        return out
    for n in sorted(names):
        if re.match(r"^\d{4}\.json$", n):
            for m in _load(os.path.join(ROOT, n), []):
                out[m["matterId"]] = m
    return out


def all_matters():
    """[(list entry, record)] for every ordinance whose record has been read, journal corrections left out."""
    global _ALL
    if _ALL is None:
        _ALL = []
        for mid, m in lists().items():
            if (m.get("matterCategory") or "").startswith("JOURNAL CORRECTIONS"):
                continue
            # (Nor the Council's own meeting times, "Time fixed for next City Council Meeting ...": 119 in 2019-26, each
            # listed and counted as an ordinance passed; 2026-12-25, the review of small bodies.)
            if (m.get("matterCategory") or "").upper() == "CITY COUNCIL | REGULAR MEETINGS":
                continue
            d = _load(os.path.join(ROOT, "matters", f"{mid}.json"), None)
            if d and number(d.get("recordNumber") or m.get("recordNumber")):
                _ALL.append((m, d))
        # (A record another names as its legacyRecordNumber is that one's old copy: the Clerk renumbered items in June
        # 2023, "O2023-1609" became "O2023-0001684", and recorded the Council's vote only on the new one. The old copies
        # stayed "Recommended to Pass": 51 shown as waiting for the Council, though the Journal of June 21, 2023 has all
        # 51 passed 50-0 (2026-12-25, the review of small bodies). Only where the new record is here.)
        old = {(x.get("legacyRecordNumber") or "").strip() for pair in _ALL for x in pair} - {""}
        _ALL = [(m, d) for m, d in _ALL if (d.get("recordNumber") or m.get("recordNumber")) not in old]
        # (A new record the list leaves out as routine, fetch.py's routine_twins_2023.json: its outcome goes on the old
        # copy, a Council step on the day it was decided, so 11 honorary street names passed June 21, 2023 aren't left
        # waiting.)
        twins = _load(os.path.join(ROOT, "routine_twins_2023.json"), {})
        for m, d in _ALL:
            tw = twins.get(d.get("recordNumber") or m.get("recordNumber"))
            if tw and KIND.get(tw[1]) in ("passed", "failed") and tw[2] and not any(KIND.get(clean(a.get("actionName"))) == "passed" for a in acts(d)):
                d.setdefault("actions", []).append({"actionDate": f"{tw[2]}T12:00:00+00:00", "actionName": tw[1],
                                                    "actionByName": "City Council", "sort": 999})
        # (A record the Clerk closed as passed, "90-Final" / "Passed" on finalActionDate, whose actions stop at the
        # committee's recommendation: the Council's vote on that day, which the record leaves out. The landmark
        # designation of The Warehouse, O2023-0001746, read "Recommended to Pass" for three years; the Journal of June 21,
        # 2023 has it passed by roll call. 11 such records in 2023-26 (2026-12-26). Not "Failed to Pass": the two such
        # records' own actions disagree, one ending "Passed as Substitute".)
        for m, d in _ALL:
            final = day_of(d.get("finalActionDate"))
            if ((d.get("status") or "").startswith("90-Final") and d.get("subStatus") == "Passed" and final
                    and not any(KIND.get(clean(a.get("actionName"))) == "passed" for a in acts(d))
                    and all(day_of(a.get("actionDate")) <= final for a in acts(d))):
                d.setdefault("actions", []).append({"actionDate": f"{final}T12:00:00+00:00", "actionName": "Passed",
                                                    "actionByName": "City Council", "sort": 999})
    return _ALL


def day_of(s):
    d = (s or "")[:10]
    return d if d and d > "1901" else ""


def acts(d):
    """The record's actions in order, placeholders left out."""
    # (An action with no name is a meeting the record appeared at with nothing done: 275 in the older records, 22 since.)
    out = [a for a in (d.get("actions") or []) if day_of(a.get("actionDate")) and clean(a.get("actionName"))]
    # (The day in Chicago: actionDate is midnight Central given in UTC, "2026-12-16T06:00:00+00:00".)
    def sort(a):
        try:
            return int(a.get("sort") or 0)
        except ValueError:
            return 0
    return sorted(out, key=lambda a: (day_of(a.get("actionDate")), sort(a), RANK.get(KIND.get(clean(a.get("actionName"))), 9)))


def intro_day(m, d):
    days = [day_of(a.get("actionDate")) for a in acts(d)]
    return day_of(m.get("introductionDate")) or min([x for x in days if x] or [""])


def sessions():
    """Terms with at least one ordinance read, that reach the site's window (states/window.py: a term counts while any of
    its years is in it; the 2015-19 term's last months, ordinances filed January to May 2019, are left out, 2026-12-21)."""
    from states import window as W
    start = f"{W.first_year()}-01-01"
    return sorted(t for t in {T.term_of(intro_day(m, d)) for m, d in all_matters() if intro_day(m, d)} if T.term_end(t) >= start)


_PEOPLE = None


def people():
    """(persons by id, City Council seat records [(personId, ward, start, end)])."""
    global _PEOPLE
    if _PEOPLE is None:
        persons = {p["personId"]: p for p in _load(os.path.join(ROOT, "persons.json"), [])}
        seats = []
        for b in _load(os.path.join(ROOT, "bodies.json"), []):
            if b.get("body") == "City Council":
                for x in b.get("members") or []:
                    if str(x.get("ward") or "").isdigit():
                        seats.append((x["personId"], int(x["ward"]), (x.get("startDate") or "")[:10], (x.get("endDate") or "9999")[:10]))
        _PEOPLE = (persons, seats)
    return _PEOPLE


_SAME = None


def sponsor_name(s):
    """A sponsor's name as the member's current record spells it: the Clerk made Walter Burnett a second person record in
    2025 ("Burnett, Jr., Walter", then "Burnett, Walter R.", the same ward), so his term's ordinances came under two names
    and his page counted only one spelling's (66 of 112; 2026-12-25). An inactive record takes the active one's name when
    the ward, first name and last name are the same."""
    global _SAME
    if _SAME is None:
        persons = people()[0]
        def key(p):
            w = [x for x in re.sub(r"[^a-z ]", "", person_name(p.get("displayName")).lower()).split() if x not in ("jr", "sr", "ii", "iii", "iv")]
            return (str(p.get("ward") or ""), w[0] if w else "", w[-1] if w else "")
        active = defaultdict(list)
        for p in persons.values():
            if p.get("isActive") and str(p.get("ward") or "").isdigit():
                active[key(p)].append(p)
        _SAME = {}
        for p in persons.values():
            a = active.get(key(p)) if not p.get("isActive") and str(p.get("ward") or "").isdigit() else None
            if a and len(a) == 1:
                _SAME[person_name(p.get("displayName"))] = person_name(a[0].get("displayName"))
        # (And a name with no record behind it, O2023-2203's "Jessica Fuentes": the one active member of that first and last
        # name, "Jessica L. Fuentes".)
        by_name = defaultdict(list)
        for (_, f, l), ps in active.items():
            by_name[(f, l)] += ps
        _SAME["*"] = {k: person_name(ps[0].get("displayName")) for k, ps in by_name.items() if len(ps) == 1}
    name = person_name(s)
    if name in _SAME:
        return _SAME[name]
    w = [x for x in re.sub(r"[^a-z ]", "", name.lower()).split() if x not in ("jr", "sr", "ii", "iii", "iv")]
    return _SAME["*"].get((w[0], w[-1]), name) if len(w) > 1 else name


def seat_of(pid, day):
    """"O:23" for the member's ward on a day: the Council's member records, else the person's ward."""
    persons, seats = people()
    for p, w, a, b in seats:
        if p == pid and a <= day <= b:
            return f"{H}:{w}"
    w = str((persons.get(pid) or {}).get("ward") or "")
    return f"{H}:{int(w)}" if w.isdigit() else None


VOTE_WORDS = {"Yea": "Y", "Nay": "N", "Absent": "A", "Not Voting": "A", "Excused": "A", "Present": "B", "Recused": "B"}


def vote_of(rows, day, label, kind):
    """A roll call in the shared shape: [house, "F" or "C", label, day, yes, no, [[seat, "N"/"A"/"B"], ...](, "P"/"F")]."""
    # (A vacant ward is listed in the old roll calls as a voter, "(34th Ward) VACANCY", 2019-23: no one, so left out.)
    rows = [v for v in rows or [] if "VACANCY" not in (v.get("voterName") or "").upper()]
    if not rows:
        return None
    yes = sum(1 for v in rows if v.get("vote") == "Yea")
    no = sum(1 for v in rows if v.get("vote") == "Nay")
    if not yes and not no:
        # (A rising vote: every member listed as "Rising Vote", nobody's yes or no, O2020-5744 on 2020-11-24, the only one
        # in 2019-26; no roll call, so no tally.)
        return None
    names = []
    for v in rows:
        val = VOTE_WORDS.get(v.get("vote"), "A")
        if val == "Y":
            continue
        s = seat_of(v.get("personId"), day) or f"{H}?{person_name(v.get('voterName'))}"
        names.append([s, val])
    out = [H, kind, label, day, yes, no, sorted(names)]
    if kind == "C":
        out.append("P" if yes > no else "F")
    return out


_MAYORS = None


def mayors():
    """personIds of the Office of the Mayor's members (the Mayor sponsors many ordinances: budgets, agreements)."""
    global _MAYORS
    if _MAYORS is None:
        _MAYORS = {x["personId"] for b in _load(os.path.join(ROOT, "bodies.json"), []) if b.get("body") == "Office of the Mayor"
                   for x in b.get("members") or [] if x.get("memberType") == "Mayor"}
    return _MAYORS


_MEETINGS = None


def meetings():
    """The days the full Council voted, from every record (its regular and special meetings)."""
    global _MEETINGS
    if _MEETINGS is None:
        days = set()
        for _, d in all_matters():
            for a in acts(d):
                if a.get("actionByName") == "City Council" and (a.get("votes") or a.get("actionName") in ("Passed", "Referred")):
                    days.add(day_of(a["actionDate"]))
        _MEETINGS = sorted(days)
    return _MEETINGS


def veto_window_closed(passed_day):
    """The day of the Council's first meeting at least five days after passage (when a veto would have been read), or ""."""
    first = (date.fromisoformat(passed_day) + timedelta(days=5)).isoformat()
    return next((x for x in meetings() if x >= first), "")


def record(session, m, d):
    n = number(d.get("recordNumber") or m.get("recordNumber"))
    today = date.today().isoformat()
    steps, votes = [], []   # (day, kind, text, extra)
    passed_day = ""
    body = comm_name(m.get("committeReferral") or d.get("committeReferral") or "")
    intro = intro_day(m, d)
    for a in acts(d):
        day = day_of(a.get("actionDate"))
        if day > today:
            continue
        if day and intro and day < (date.fromisoformat(intro) - timedelta(days=365)).isoformat():
            # (A source typo: O2025-0016358 "Referred" on 2019-03-13. Days before the introduction are normal, for
            # ordinances introduced directly in committee (587, SO2019-9362's committee vote six days before); a year
            # before is a typo, given the introduction's day.)
            day = intro
        name = clean(a.get("actionName"))
        k = KIND.get(name)
        by = clean(a.get("actionByName"))
        comm = comm_name(by)
        if k in ("refer", "rerefer") and not comm:
            # ("The matter was Referred to Committee.": the committee is the record's own)
            comm = body
        rc = a.get("votes") or []
        if k == "failed" and not rc and day > T.term_end(session):
            # (At the new Council's first meetings the Clerk files every matter left from the term before as "Failed to
            # Pass", with no roll call: 617 of them on 2023-05-24 and 25. That's the term ending, not a vote.)
            k = "died"
        tally, accepted = "", False
        if k in ("commpass", "commfail") and rc:
            v = vote_of(rc, day, comm or "Committee", "C")
            if v:
                votes.append(v)
                tally = f", {v[4]}-{v[5]}"
        elif k in ("passed", "failed") and rc and by == "City Council":
            # (After a committee's "do not pass", the Council's "Failed to Pass" roll call is its vote to accept that report:
            # O2019-3815, 50-0, and 61 more in 2019-26. Labeled so, not "Failed in the Council, 50-0".)
            report = k == "failed" and any(k_ == "commfail" for _, k_, _, _ in steps)
            v = vote_of(rc, day, "Council vote on the committee's do-not-pass report" if report else "Council vote", "F")
            accepted = bool(v and report and v[4] > v[5])
            if v:
                votes.append(v)
                tally = f", {v[4]}-{v[5]}"
        the = (f"the Committees on {comm}" if " and " in comm and comm.count(" and ") > 0 and by.startswith("Joint") or (k in ("refer", "rerefer") and body and comm == body and (m.get("committeReferral") or "").startswith("Joint"))
               else f"the {comm}" if comm.startswith("Committee on") else f"the Committee on {comm}") if comm else "committee"
        text = {
            "intro": "Introduced", "refer": f"Referred to {the}", "rerefer": f"Sent on to {the}" if comm else "Re-referred",
            "discharged": "Taken from committee by the Council", "commpass": f"Recommended to pass by {the}{tally}",
            "commfail": f"Recommended not to pass by {the}{tally}", "held": f"Held by {the}",
            "substituted": "Rewritten on the floor (a substitute version)" if by == "City Council" else f"Rewritten in {the} (a substitute version)" if comm else "Rewritten (a substitute version)", "amended": "Amended",
            "deferred": "Vote put off to the next meeting (deferred and published)",
            "immediate": "Taken up by the Council at once", "passed": f"Passed the Council{tally}",
            "failed": f"Not passed: the Council accepted the committee's report{tally}" if accepted else f"Failed in the Council{tally}", "published": "Published in the Council's pamphlet",
            "signed": "Signed by the Mayor", "veto": "Vetoed by the Mayor", "repealed": "Repealed",
            "withdrawn": "Withdrawn", "died": "Died when the Council's term ended", "filed": "Placed on file (no further action)" if name == "Placed on File" else "Filed",
            "cosponsor": "Co-sponsors added",
        }.get(k, name)
        if k == "passed":
            passed_day = passed_day or day
        steps.append((day, k or "other", text, {"comm": comm}))

    kinds = [k for _, k, _, _ in steps]
    vetoed = "veto" in kinds
    end = T.term_end(session)
    law_day = ""
    if passed_day and not vetoed:
        law_day = next((x for x, k, _, _ in steps if k == "signed"), "") or veto_window_closed(passed_day)
        if law_day and law_day <= today:
            if "signed" not in kinds:
                steps.append((law_day, "law", "Became law: not vetoed by the Council's next meeting", {}))
        else:
            law_day = ""
    if not passed_day and today > end and not set(kinds) & {"failed", "withdrawn", "filed", "died"}:
        steps.append((end, "died", "Died when the Council's term ended", {}))
    steps.sort(key=lambda s: s[0])
    kinds = [k for _, k, _, _ in steps]

    if passed_day and vetoed:
        stage = 6
    elif law_day:
        stage = 5
    elif passed_day:
        stage = 3  # (passed; the Mayor can still veto it at the Council's next meeting: profile.js's noDesk)
    elif "commpass" in kinds and kinds.index("commpass") > max([i for i, k in enumerate(kinds) if k in ("refer", "rerefer")] or [-1]):
        # (Recommended, and not sent back to committee since: a deferred ordinance can be re-referred, O2026-0028871.)
        stage = 1
    else:
        stage = 0

    refs = list(dict.fromkeys(e["comm"] for _, k, _, e in steps if k in ("refer", "rerefer", "commpass", "commfail", "held") and e.get("comm")))
    if body and body not in refs:
        refs.insert(0, body)
    ended = set(kinds) & {"failed", "withdrawn", "filed", "died", "repealed"}
    comm_now = (refs[-1] if refs else None) if stage == 0 and not ended and "discharged" not in kinds else None
    title = clean(d.get("title") or m.get("title")).rstrip(".")
    cat = clean(d.get("matterCategory") or m.get("matterCategory"))
    topics = []
    tp = P.CATEGORY_TOPICS.get(cat.split(" | ")[0].strip())
    if tp:
        topics.append(tp)
    # (The Committee on Committees and Rules holds many ordinances only until they're assigned, and others it sends on to
    # no one: its "government" comes last, after the title's words, 2026-12-22: the tipped-wage ordinance O2025-0017549
    # was "Elections and government".)
    rules = [c for c in refs if re.search(r"Committees and Rules", c)]
    for c in refs:
        tp = P.committee_topic(c)
        if tp and tp not in topics and c not in rules:
            topics.append(tp)
    if not topics:
        for tp, rx in P.TOPIC_WORDS.items():
            if rx.search(title) and tp not in topics:
                topics.append(tp)
    if not topics and rules:
        topics.append(P.committee_topic(rules[0]))

    sp = d.get("sponsors") or []
    sp = sorted(sp, key=lambda s: (s.get("sponsorType") != "Sponsor"))
    # (By the person's record where the sponsor has one: the ordinances spell some members two ways, "Jessica Fuentes" and
    # the record's "Jessica L. Fuentes".)
    persons = people()[0]
    names = list(dict.fromkeys(sponsor_name((persons.get(s.get("personId")) or {}).get("displayName") or s.get("sponsorName"))
                               for s in sp if s.get("sponsorName")))
    by_mayor = bool(sp) and (sp[0].get("personId") in mayors() or str(sp[0].get("office") or "").lower() == "mayor")
    sponsor = names[0] if names else "—"
    district = 0
    if sp:
        seat = seat_of(sp[0].get("personId"), intro_day(m, d) or today)
        district = int(seat.split(":")[1]) if seat else 0
    dsc = ("In committee" if comm_now else "Introduced") if stage == 0 else \
        {1: "Recommended by committee", 3: "Passed the Council", 5: "Became law", 6: "Vetoed"}[stage]
    if stage < 3 and ended:
        dsc = ("Withdrawn" if "withdrawn" in kinds else "Failed in the Council" if "failed" in kinds
               else "Died when the term ended")

    def dates(test, mode="last"):
        ds = sorted({x for x, k, _, _ in steps if test(k) and x})
        return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

    days = [x for x, _, _, _ in steps if x]
    intro = intro_day(m, d)
    votes.sort(key=lambda v: v[3])
    link = f"https://chicityclerkelms.chicago.gov/Matter/?matterId={m['matterId']}"
    return {
        "nums": [n], "base": [n], "prev": set(),
        "title": title, "summary": title, "act": "", "lawCode": "", "law": None, "laws": [],
        "comms": sorted({f"{H} · {c}" for c in refs}), "topics": topics, "places": [],
        "narrow": P.narrow_kind(title, cat), "shell": False,
        # (A committee's "Recommended Do Not Pass" is its vote against, 62 in 2019-26; "Held in Committee", held. 2026-12-22.)
        "commFate": "passed" if stage >= 1 else "defeated" if "commfail" in kinds else "held" if "held" in kinds else "none", "mainTopic": topics[0] if topics else "",
        "local": False, "senDeleg": False, "asmDeleg": False, "budget": cat.startswith("BUDGET"),
        "passedS": stage >= 3, "passedA": stage >= 3, "program": "Mayor" if by_mayor else None,
        "stage": stage, "passedIn": None, "chapter": None,
        "veto": None, "memo": "", "vetoMemo": None, "simText": title, "comm": comm_now,
        "first": min(days + ([intro] if intro else []), default=f"{session}-05-15"),
        "last": max(days, default=intro or f"{session}-05-15"),
        "cosp": max(0, len(names) - 1),
        "keyDates": [dates(lambda k: k == "commpass", "first") or dates(lambda k: k == "passed", "first"), "", dates(lambda k: k == "passed", "all"), "",
                     "",
                     law_day if stage == 5 else "",
                     dates(lambda k: k == "veto")],
        "votes": votes, "firstComms": [(H, refs[0], stage >= 1)] if refs else [],
        "vers": [{"p": n, "sponsor": sponsor, "district": district, "cosponsors": names[1:], "primes": 1,
                  "cosp": max(0, len(names) - 1), "statusDesc": dsc, "committee": comm_now,
                  "actions": [[x, t] for x, _, t, _ in steps], "link": link}],
        "_id": m["matterId"],
    }


def load_session(session):
    """(records, number -> record index, fetched time, delegation)."""
    if session in _LOADED:
        return _LOADED[session]
    recs, index = [], {}
    rows = [(m, d) for m, d in all_matters() if intro_day(m, d) and T.term_of(intro_day(m, d)) == session]
    for m, d in sorted(rows, key=lambda x: number(x[1].get("recordNumber") or x[0].get("recordNumber"))):
        if not clean(d.get("title") or m.get("title")):
            continue
        # (Submitted to the Clerk for a meeting still to come, "introduced" on its day: not yet an ordinance before the
        # Council. O2026-0030791, introductionDate 2026-12-22, read on the 21st.)
        if intro_day(m, d) > date.today().isoformat():
            continue
        rec = record(session, m, d)
        if rec["nums"][0] in index:
            continue
        index[rec["nums"][0]] = len(recs)
        recs.append(rec)
    os.makedirs(P.DATA, exist_ok=True)
    json.dump({}, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"))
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
    _LOADED[session] = (recs, index, fetched, {"SENATE": [], "ASSEMBLY": []})
    return _LOADED[session]


def agendas(session):
    """Ordinances on upcoming meetings (fetch.py's meetings.json): {"O20260030801": [["Council Finance", "2027-01-13T10:00:00",
    "hearing"]]}. A committee meeting is a hearing; a City Council meeting a vote."""
    if session != max(sessions() or [0]):
        return {}
    out = defaultdict(list)
    for e in _load(os.path.join(ROOT, "meetings.json"), []):
        if "cancel" in (e.get("status") or "").lower():
            continue
        body = clean(e.get("body"))
        when = _local(e.get("date"))
        comm = comm_name(body)
        what = "hearing" if comm else "floor" if body == "City Council" else ""
        if not what or not when:
            continue
        ag = e.get("_agenda") or {}
        for line in _agenda_items(ag):
            n = number(line)
            if n:
                out[n].append([f"Council {comm}" if comm else "Council", when, what])
    return dict(out)


def _agenda_items(ag):
    """Every record number on a meeting's agenda, wherever the agenda's shape puts it."""
    found = []

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in ("recordNumber", "matterRecordNumber") and isinstance(v, str):
                    found.append(v)
                else:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(ag)
    return found


def _local(stamp):
    try:
        from zoneinfo import ZoneInfo
        w = datetime.fromisoformat((stamp or "").replace("Z", "+00:00"))
        return w.astimezone(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return ""


def checks(session):
    recs = load_session(session)[0]
    c = Counter(r["stage"] for r in recs)
    return {"records": len(recs), "by stage": dict(sorted(c.items())),
            "votes": sum(len(r["votes"]) for r in recs),
            "names not tied to a seat": sum(1 for r in recs for v in r["votes"] for s, _ in v[6] if "?" in s)}


def parties(session, recs):
    """Chicago's alderpersons are elected without party labels (nonpartisan, as Nebraska's senators): none."""
    return {}


if __name__ == "__main__":
    for s in sessions():
        print(s, checks(s))

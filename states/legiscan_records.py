"""Light history from LegiScan datasets for states whose own converter reads their legislature's files, not LegiScan
(states/LIGHT.md, "2015-16 from LegiScan"; the owner's decision, 2026-11-30): the years before the earliest file another
source has (Open States' bulk files start in 2017 for most states, 2018 for Florida, 2019 for Arkansas and Texas), and
Virginia's 2022 (the legacy LIS's 2022 BILLS.CSV holds 363 rows of about 2,800 bills). LegiScan's data is CC BY 4.0.

fetch() is states/legiscan_light.py's: one getDataset per LegiScan session (each zip kept, never asked for twice: LegiScan
suspends dataset access when an unchanged dataset is downloaded again), counted in data/legiscan/usage.json by legiscan.py's
own counter. records() turns the dataset's bills into light records (states/light.py's KEEP fields) the way
states/openstates_records.py does for Open States' files, with no state converter:

- Stages from LegiScan's progress events (1 introduced, 2 engrossed: passed the first house, 3 enrolled: passed both,
  4 passed: became law, 5 vetoed, 7 veto overridden, 8 chaptered, 10 committee report) and its status, checked against
  the history's own lines: a law is status 4 or an event 4, 7 or 8; a veto is status 5 (or an event 5 never followed by a
  law); a bill enrolled with neither is settled by the history's governor's lines where it has them (signed, became law,
  vetoed: openstates_records' patterns), else stage 4 when a line sends it to the governor, else 3. A law passed each
  house whatever its events say. Unicameral Nebraska: enrolled (passed on final reading) is passed both.
- Each house's passage day from events 2 and 3 (the first house's, then the second's); the first committee per house from
  the bill's referrals, its topics from the committee names (P.COMMITTEE_TOPICS, P.TOPICS' committee sets), else from the
  title, description and LegiScan subjects (P.TOPIC_WORDS).
- Bills only (LegiScan's bill type "B"; Florida's claim bills, type "CL", are bills there), plus constitutional amendments
  ("CA", or a joint or concurrent resolution, or a bill numbered as one, whose title proposes amending the constitution),
  tagged "const" and stopping at stage 3; other resolutions, memorials, study bills and initiatives left out.
- The description, where it says more than the title, is `what` (or, with summary=True, the summary: Virginia's and
  Hawaii's are the Legislature's own summaries, as their other light files' are); a title LegiScan cut short (Iowa's
  "... (See SF", Michigan's) is the description instead.
- Sponsors: LegiScan's primary sponsors; parties from LegiScan's people (D and R kept), keyed by the bill number's first
  letter as build_data.py's sponsor_class() reads them.
- The chapter where a history line names one ("Chapter 52 of the Acts of 2015", "Chapter No. 2015-12", "Act 123")."""
import glob, json, os, re

from states import legiscan_light as LL
from states import openstates_records as O
from states import overrides as OV
from stages import STAGE_LABEL

SOURCE = "LegiScan datasets (legiscan.com, CC BY 4.0)"

JOINT = {"JR", "CR", "CA"}
CONST_TITLE = re.compile(r"constitution", re.I)
PROPOSE = re.compile(r"\b(?:propos|amend)\w*", re.I)
CHAPTER = re.compile(r"\b(?:Chapter(?: No\.)?|Ch\.|Act No\.?|Public Act(?: No\.?)?|Session Law)\s*(\d{4}-\d+|\d{1,4})\b|"
                     r"\bnow Act (\d+)\b|^(?:Became law[^,]*, )?Act (\d+),|\bPa (\d+)'\d\d\b", re.I)  # (Arkansas, Hawaii, Michigan)
ACT_LINE = re.compile(r"\b(?:signed|approved|became law|enacted|chapter|chaptered|act no|public act|session law|now act|"
                      r"assigned pa|act \d+, |"
                      r"without (?:the )?governor|filed with (?:the )?secretary of state)\b", re.I)
# (openstates_records' GOV_NOT without "lieutenant": Utah's "Became Law w/o Governor Signature in Lieutenant Governor's
# office for filing" is the law, SB 1 of 2015. A line-item veto (GOV_LINE) is a law too.)
NOT_GOV = re.compile(r"deadline|recommendation|override|sustain|if not signed", re.I)
# (Nebraska's veto, and its override, in the history only: LegiScan's status stays "enrolled".)
RETURNED = re.compile(r"^\s*Returned by (?:the )?Governor without (?:his |her )?approval", re.I)
OVERRIDDEN = re.compile(r"^\s*Passed notwithstanding (?:the )?objections of (?:the )?Governor", re.I)
TIE_BAR = re.compile(r"\s*TIE BAR WITH:.*$", re.S)


# The states whose LegiScan description is the Legislature's own summary, kept as the summary (as their other light files'
# Open States abstracts are); elsewhere it's "What it does" (`what`) where it says more than the title.
SUMMARY_STATES = {"va", "hi"}
# Two-year Legislatures LegiScan files as one session a year (Hawaii's): a light session reads both years' datasets.
BOTH_YEARS = {"hi"}
# LegiScan's bill types kept as bills, where more than "B": Florida's claim bills ("CL").
TYPES = {"fl": ("B", "CL")}


def fetch(st, session, data):
    return LL.fetch(st, session, data, [session, session + 1] if st in BOTH_YEARS else [session])


def number(st, b, session):
    """LegiScan's bill number as the state's other light files write it: Colorado "HB15-1001" / "SJR15-001", Utah
    "H.B.76" (LegiScan "HB0076"), Virginia's joint resolutions "HJ12" (LegiScan "HJR12"), Florida "HB793" / "HJR7"
    (LegiScan "H0793" for each kind), Michigan "SB376" (LegiScan "SB0376"); the others as LegiScan writes them."""
    n = b["bill_number"]
    m = re.match(r"([A-Z]+)0*(\d+)$", n)
    if not m:
        return n
    pre, digits = m.group(1), m.group(2)
    if st == "co":
        return f"{pre}{str(session)[2:]}-{re.match(r'[A-Z]+(\d+)$', n).group(1)}"
    if st == "ut":
        return ".".join(pre) + "." + digits
    if st == "va" and pre in ("HJR", "SJR"):
        return pre[:2] + digits
    if st == "fl":
        return pre + ("JR" if b.get("bill_type") == "JR" else "B") + digits if pre in ("H", "S") else pre + digits
    return pre + digits


def _house(ch, P, uni):
    if uni:
        return P.LOWER
    return "S" if (ch or "").upper().startswith("S") else P.LOWER


def _bills(data):
    for f in sorted(glob.glob(os.path.join(data, "legiscan", "*", "bill", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            yield json.load(fh)["bill"]


def _kind(b, types):
    t, title = b.get("bill_type") or "", f"{b.get('title') or ''} {b.get('description') or ''}"
    if t == "CA":
        return "const"
    if t in types:
        if re.match(r"\s*(?:A )?Joint Resolution\b", b.get("description") or b.get("title") or "", re.I) \
                and CONST_TITLE.search(title) and PROPOSE.search(title):
            return "const"
        return "bill"
    if t in JOINT and CONST_TITLE.search(title) and PROPOSE.search(title):
        return "const"
    return None


def _same(a, b):
    w = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
    return w(a) == w(b)


def records(st, session, data, P, keep=None, narrow=None):
    """(records, parties) from the datasets fetch() unpacked. keep(bill) -> False leaves a bill out (Florida's
    appropriations project bills); narrow(title, bill) -> the narrow kind (else the profile's narrow_kind(title))."""
    uni = st == "ne"
    summary, types = st in SUMMARY_STATES, TYPES.get(st, ("B",))
    # (Committee names matched without case or "&": Pennsylvania's table says "JUDICIARY", LegiScan "Judiciary".)
    key = lambda c: re.sub(r"\s+", " ", (c or "").lower().replace("&", "and")).strip()
    table = {key(k): v for k, v in (getattr(P, "COMMITTEE_TOPICS", None) or {}).items()}
    by_comm = {}
    for k, v in (getattr(P, "TOPICS", None) or {}).items():
        for c in (v[1] if isinstance(v, (tuple, list)) and len(v) > 1 and isinstance(v[1], (set, frozenset, list)) else []):
            by_comm.setdefault(key(O._comm_name(c)), k)
    words = getattr(P, "TOPIC_WORDS", None) or {}
    narrow_kind = getattr(P, "narrow_kind", None)
    recs, parties = [], {}
    # (Hawaii's second-year dataset repeats every first-year bill carried over, with its whole history: 3,321 of 2015's
    # 3,647 in 2016's. The later session's copy is kept.)
    latest = {}
    for b in _bills(data):
        y = int((b.get("session") or {}).get("year_start") or 0)
        if b["bill_number"] not in latest or y >= latest[b["bill_number"]][0]:
            latest[b["bill_number"]] = (y, b)
    bills = [b for _, b in latest.values()]
    # (Whether the session's histories say when bills went to the governor: where they do, a bill LegiScan calls enrolled
    # with no such line and no outcome died between the houses. Hawaii 2015-16: 209 "enrolled" bills were the second
    # house's amended passage, then a conference that never reported.)
    receipts = any(O.GOV_SENT.search(h.get("action") or "") and not O.GOV_NOT.search(h.get("action") or "")
                   for b in bills for h in b.get("history") or [])
    for b in bills:
        kind = _kind(b, types)
        if not kind or (keep and not keep(b)):
            continue
        num = number(st, b, session)
        hist = sorted(b.get("history") or [], key=lambda h: h.get("date") or "")  # (stable: the file's order within a day)
        ev = {}
        for e in b.get("progress") or []:
            ev.setdefault(int(e["event"]), []).append(e.get("date") or "")
        status = int(b.get("status") or 0)
        origin = _house(b.get("body"), P, uni)
        other = P.LOWER if origin == "S" else "S"
        texts = [(h.get("date") or "", h.get("action") or "") for h in hist]

        def line_days(rx, not_rx=None):
            return sorted({d for d, t in texts if d and rx.search(t) and not (not_rx and not_rx.search(t))})

        law_days = sorted(set(ev.get(4, []) + ev.get(8, []) + ev.get(7, [])))
        veto_days = sorted(set(ev.get(5, [])))
        law = status == 4 or bool(ev.get(4) or ev.get(8) or ev.get(7))
        enrolled = bool(ev.get(3)) or status == 3
        # (A veto needs a bill that passed: LegiScan gives Florida's HB 455 of 2016, alimony, tabled in committee, its
        # companion SB 668's veto, status 5 and all. Not necessarily an "enrolled" event: Maryland's vetoed crossfiles
        # often have none, as 136 of its 2015 laws.)
        veto = not law and (status == 5 or bool(veto_days)) and (enrolled or uni or bool(ev.get(2)))
        signed_lines = sorted(set(line_days(O.GOV_SIGNED, NOT_GOV) + line_days(O.GOV_NOSIGN, NOT_GOV) + line_days(O.GOV_LINE)))
        veto_lines = sorted(set(line_days(O.GOV_VETO, re.compile(r"override|overrid|sustain|line[- ]item", re.I))
                                + line_days(RETURNED)))
        sent_days = line_days(O.GOV_SENT, O.GOV_NOT)
        if uni and veto_lines and not law and line_days(OVERRIDDEN):
            # (Nebraska's overrides: LegiScan's status stays "enrolled" on LB 268 of 2015, the death penalty's repeal.)
            law, law_days = True, line_days(OVERRIDDEN)
        if veto and not law and kind == "bill":
            # (A veto both houses overrode, with no "veto overridden" progress event: Kansas's SB 117 of 2015, "Motion to
            # override veto prevailed" in each house on May 5, 2015; Hawaii's SB 2077 of 2016, overridden July 20, 2016.
            # states/overrides.py, 2026-12-03.)
            day = OV.overridden([(h.get("date") or "", h.get("action") or "", _house(h.get("chamber"), P, uni))
                                 for h in hist], both=not uni)
            if day:
                law, veto, law_days = True, False, [day]
        if kind == "bill" and (enrolled or uni) and not law and not veto:
            # (Enrolled with no outcome in LegiScan's status: the history's own governor's lines decide, where it has them.)
            if signed_lines and (not veto_lines or max(signed_lines) >= max(veto_lines)):
                law, law_days = True, signed_lines
            elif veto_lines:
                veto, veto_days = True, veto_lines
        passed_first = ev.get(2, [])[:1]
        passed_second = ev.get(3, [])[:1]
        if kind == "const":
            law = veto = False
        both = enrolled or law or veto
        if uni:
            # (Nebraska: LegiScan's "enrolled" comes with "Advanced to Enrollment and Review", before Final Reading; 18 bills
            # of 2015-16 placed on Final Reading and then postponed read as passed. The Final Reading line decides.)
            final = line_days(re.compile(r"^\s*Passed on Final Reading", re.I))
            both = bool(final) or law or veto
            passed_second = final[:1]
        elif kind == "bill" and both and not law and not veto and not sent_days and receipts:
            both = enrolled = False
            passed_second = []
        if uni:
            dates = passed_second or law_days[:1] or veto_days[:1]
            passed = {P.LOWER: dates if both else [], "S": dates if both else []}
        else:
            passed = {origin: passed_first or (passed_second if both else []), other: passed_second if both else []}
            if both:
                # (A law or a vetoed bill passed each house, whatever the events list.)
                passed[origin] = passed[origin] or passed_second or law_days[:1] or veto_days[:1] or [""]
                passed[other] = passed[other] or law_days[:1] or veto_days[:1] or [""]
        reported = sorted(set(ev.get(10, [])))
        one = any(passed.values())
        if kind == "const":
            stage = 3 if both else 2 if one else 1 if reported else 0
        elif law:
            stage = 5
        elif veto:
            stage = 6
        elif both:
            stage = 4 if sent_days else 3
        elif one:
            stage = 2
        elif reported:
            stage = 1
        else:
            stage = 0
        refs = [(_house(r.get("chamber"), P, uni), O._comm_name(r.get("name") or "")) for r in b.get("referrals") or []
                if r.get("name")]
        firsts, seen = [], set()
        for h, c in refs:
            if h not in seen:
                seen.add(h)
                firsts.append((h, c, bool(passed.get(h)) or (h == origin and stage >= 1)))
        topics = ["const"] if kind == "const" else []
        for _, c in refs:
            tp = table.get(key(c)) or by_comm.get(key(c))
            if tp and tp not in topics:
                topics.append(tp)
        desc = TIE_BAR.sub("", re.sub(r"\s+", " ", b.get("description") or "")).strip()
        title = re.sub(r"\s+", " ", b.get("title") or "").strip()
        if title and desc.startswith(title) and len(desc) > len(title) and not re.search(r"[.;)]$", title):
            title = desc  # (a title LegiScan cut short: Iowa's "... (See SF", Michigan's)
        extra = desc if desc and not _same(desc, title) and not _same(desc.rstrip("."), title.rstrip(".")) else ""
        if len(topics) <= (1 if kind == "const" else 0):
            text = " ".join([title, extra] + [s.get("subject_name") or "" for s in b.get("subjects") or []])
            topics += [k for k, rx in words.items() if rx.search(text) and k not in topics]
        chapter = None
        if stage == 5:
            for d, t in texts:
                m = CHAPTER.search(t)
                if m and ACT_LINE.search(t) and not re.search(r"companion|see also|tie bar", t, re.I):
                    g = next(x for x in m.groups() if x)
                    chapter = g if "-" in g else int(g)
        sponsors = b.get("sponsors") or []
        primes = [x for x in sponsors if int(x.get("sponsor_type_id") or 0) == 1] or sponsors[:1]
        lead = (primes[0].get("name") or "").strip() if primes else ""
        for x in primes:
            if x.get("party") in ("D", "R") and not x.get("committee_sponsor") and x.get("name"):
                parties[(num[0], x["name"].strip())] = x["party"]
        dates = [d for d, _ in texts if d]
        law_day = (law_days or signed_lines)[-1:] if stage == 5 else []
        nk = narrow(title, b) if narrow else (narrow_kind(title) if narrow_kind else None)
        recs.append({
            "nums": [num], "title": title, "summary": extra if summary else "",
            **({} if summary or not extra else {"what": extra}),
            "stage": stage, "passedS": bool(passed["S"]) or stage >= 3, "passedA": bool(passed[P.LOWER]) or stage >= 3,
            "passedIn": ("Senate" if passed["S"] else getattr(P, "LOWER_NAME", "House")) if stage == 2 and not uni else None,
            "first": min(dates, default=f"{session}-01-01"), "last": max(dates, default=f"{session}-01-01"),
            "keyDates": [reported[0] if reported else "", ";".join(d for d in passed["S"] if d),
                         ";".join(d for d in passed[P.LOWER] if d), "",
                         sent_days[-1] if sent_days and stage >= 4 and kind != "const" else "",
                         law_day[0] if law_day else "", (veto_days or veto_lines)[-1] if stage == 6 else ""],
            "firstComms": firsts, "commFate": "passed" if reported or one else "none",
            "comms": sorted({f"{h} · {c}" for h, c in refs}), "topics": topics, "mainTopic": topics[0] if topics else "",
            "narrow": nk or None, "shell": False, "budget": bool(O.APPROP.search(title)),
            "ballot": False, "chapter": chapter, "local": "local" in topics, "places": [],
            "cosp": max(0, len(sponsors) - len(primes)),
            "vers": [{"p": num, "sponsor": lead, "district": None, "primes": max(1, len(primes)),
                      "cosp": max(0, len(sponsors) - len(primes)), "statusDesc": STAGE_LABEL[stage],
                      # (The history lines, for states/part_of.py: states/light.py's mark_part_of(); not kept in the file.)
                      "actions": [[d, t] for d, t in texts]}],
        })
    return recs, parties


def whats(st, session, data, legiscan=()):
    """"What it does" for a light session another source wrote (Open States' files, a legislature's own lists), from
    LegiScan's descriptions (states/light.py's --what; 2026-12-02, notes/older-summaries-survey.md): {number: description}
    where the description says more than the title (Florida's Senate one-liners, West Virginia's drafters' "The purpose
    of this bill is ...", Virginia's LIS summaries), numbered as number() writes them. One getDataset a LegiScan session
    (fetch(): GitHub only, each zip kept and never asked for twice). A session in `legiscan` (the hook's own LegiScan
    years) already has its descriptions from the same dataset and is never asked for again: {} without a query (its zip
    may be kept only on the computer that took it, so asking here would take the same dataset twice). None when a
    dataset couldn't be read."""
    if session in set(legiscan):
        print(f"{st} {session}: written from LegiScan already; its descriptions are in the file", flush=True)
        return {}
    if not fetch(st, session, data):
        return None
    latest = {}
    for b in _bills(data):
        y = int((b.get("session") or {}).get("year_start") or 0)
        if b["bill_number"] not in latest or y >= latest[b["bill_number"]][0]:
            latest[b["bill_number"]] = (y, b)
    out = {}
    for _, b in latest.values():
        desc = TIE_BAR.sub("", re.sub(r"\s+", " ", b.get("description") or "")).strip()
        title = re.sub(r"\s+", " ", b.get("title") or "").strip()
        if desc and not _same(desc, title) and not _same(desc.rstrip("."), title.rstrip(".")):
            out[number(st, b, session)] = desc
    return out

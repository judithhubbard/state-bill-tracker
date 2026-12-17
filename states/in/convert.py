"""Indiana's bills (downloaded by states/in/fetch.py from the General Assembly's API) in the shape build_data.py reads.
House and Senate bills of each year's regular session, plus the joint resolutions that propose amendments to the Indiana
Constitution; other resolutions (and the "Vehicle joint resolution" placeholders) are left out.

Each action has a time (the presiding officers' signatures and the governor's actions only a date), the chamber where
it happened and plain-English wording: "First reading: referred to Committee on Public Health", "Committee report: amend
do pass, adopted" (the house adopting its committee's report), "Recommitted to Committee on Ways and Means pursuant to
House Rule 126.3" (a bill that costs money), "Second reading: amended, ordered engrossed", "Third reading: passed; Roll
Call 143: yeas 40, nays 9" (the passage), "Referred to the House", "Returned to the Senate with amendments" (then "Senate
concurred with House amendments; Roll Call ...", or a dissent and a conference committee report that both houses have to
adopt), "Returned to the Senate without amendments" (passed both houses), "Signed by the Speaker", "... President Pro
Tempore", "... President of the Senate" (then presented to the governor; the presentment itself isn't recorded), "Signed
by the Governor", "Bill Became Law on 8th Day Without Signature", "Vetoed by the Governor", "Public Law 126". Joint
resolutions also get Public Law numbers but go to the voters, not the governor. Committees don't vote bills down: a bill
the chair doesn't hear dies there. Votes are tallies only (the roll calls' member lists are PDFs the API doesn't serve).
"What it does" is the Legislative Services Agency's digest of the latest version.
"""
import glob, importlib, json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo
from states import special as SP
from states import twins as TW
from states.undated import settle

P = importlib.import_module("states.in.profile")  # "in" is a Python keyword, so no import statement

HOUSE = {"S": "Senate", "H": "House"}
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
_PARTIES = {}



def _seq(v):
    """An action's sequence number; 2015-17's records have some "NaN" (sorted last on their day)."""
    try:
        return int(v)
    except (TypeError, ValueError):
        return 10 ** 6

def folder(session):
    return os.path.join(P.DATA, SP.code_of(session, str(session)))


def sessions():
    # This year's session (or next year's, prefiled) counts from its first bills; an older one once it has more than 100.
    return sorted(int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
                  if len(glob.glob(os.path.join(f, "bills", "*.json")))
                  > (0 if int(os.path.basename(f)) >= datetime.now().year else 100))


def text(x):
    return re.sub(r"\s+", " ", x or "").strip()


def house_of(a, default):
    return {"House": "H", "Senate": "S"}.get(((a.get("chamber") or {}).get("name") or ""), default)


def is_amendment(b):
    """A joint resolution proposing an amendment to the Indiana Constitution (not a placeholder, not a call for a federal
    convention or a ratification)."""
    return (b.get("billName") or "")[:2] in ("HJ", "SJ") and bool(re.search(
        r"proposing an amendment to .*?Constitution\s+of\s+the\s+State\s+of\s+Indiana", b.get("title") or "", re.I | re.S)) \
        and not re.match(r"vehicle", text(b.get("description")), re.I)


def is_shell(b):
    """A vehicle bill: a placeholder with no content ("Vehicle Bill."), filed so leaders can rewrite it later."""
    return bool(re.match(r"vehicle bill\b", text(b.get("description")), re.I))


def committee(c):
    """"Ways and Means pursuant to House Rule 126.3" -> "Ways and Means"; "Tax and Fiscal Policy." -> "Tax and Fiscal
    Policy"; "Committee on Joint Rules" -> "Joint Rules"; "Veterans Affairs and The Military" -> "... the Military"."""
    c = re.sub(r"\s+pursuant to .*$|[.;,\s]+$", "", text(c))
    c = re.sub(r"^(?:the )?Committee on ", "", c)
    return re.sub(r"(?<=\s)(And|Of|The|On|For|To|In)\b", lambda m: m.group(1).lower(), c)


def tally(a):
    m = re.search(r"yeas (\d+), nays (\d+)", a)
    return (int(m.group(1)), int(m.group(2))) if m else None


def decode(a, h):
    """One action's wording -> [(house, shared wording)] (a committee report that sends the bill on gives two steps)."""
    if re.search(r"\b(?:failed|Failed)\b", a) and re.search(r"(?:referred|Recommitted|Referred) to", a):
        return [(h, a)]  # a motion to send it to a committee that failed
    m = re.match(r"First reading: referred to (?:the )?Committee on (.+)$", a)
    if m:
        return [(h, f"REFERRED TO {committee(m.group(1)).upper()}")]
    if re.match(r"(?:Rules Suspended\. )?Committee report\b", a) and not re.search(r"motion to correct|technical correction", a, re.I):
        out = [(h, "REPORTED")]
        m = re.search(r"reassigned to (?:the )?Committee on (.+)$", a)
        if m:
            out.append((h, f"REFERRED TO {committee(m.group(1)).upper()}"))
        return out
    m = re.match(r"(?:Recommitted|Referred|Reassigned|Pursuant to Senate Rule [^;]+; reassigned) to (?:the )?Committee on (.+)$", a)
    if m:
        return [(h, f"REFERRED TO {committee(m.group(1)).upper()}")]
    if re.match(r"Third reading: passed", a):
        return [(h, f"PASSED {HOUSE[h].upper()}")]
    if re.match(r"Third reading: (?:defeated|failed)", a):
        return [(h, "FAILED")]
    if re.match(r"Referred to the (House|Senate)$", a):
        return [(h, a)]
    if re.search(r"(?:concurred (?:with|in) (?:House|Senate) amendments)", a) and not re.search(r"failed|defeated", a, re.I):
        t = tally(a)
        if not t or t[0] > t[1]:
            return [(h, "CONCURRED")]
    m = re.search(r"Conference Committee Report (\d+): (adopted|rejected) by the (House|Senate)", a)
    if m:
        return [({"House": "H", "Senate": "S"}[m.group(3)], f"CCR {m.group(1)} {m.group(2).upper()}")]
    if re.match(r"Returned to the (?:House|Senate) without amendments", a):
        return [(h, "RETURNED UNCHANGED")]
    if re.match(r"Signed by the (?:Speaker|President Pro Tempore|President of the Senate)$", a):
        return [(h, a)]
    if re.match(r"Signed by the Governor", a):
        return [("G", "SIGNED")]
    if re.match(r"Bill Became Law .*Without Signature", a, re.I):
        return [("G", a)]
    if re.match(r"Vetoed by the Governor", a):
        return [("G", "VETOED")]
    if re.search(r"veto", a, re.I) and re.search(r"overrid", a, re.I) and not re.search(r"fail|defeat|not ", a, re.I):
        return [(h, "VETO OVERRIDDEN")]
    if a == "Withdrawn":
        return [(h, "Withdrawn by the author")]
    return [(h, a)]


# A sentence's end: a period before a capitalized word or a parenthesis (not a list's "(2)"), not after an initial or an
# abbreviation ("U.S. Code", "No. 2").
SENTENCE_END = re.compile(r"(?<![A-Z]\.[A-Z])(?<!\b[A-Z])(?<!\bNo)(?<!\bSec)(?<!\bInc)\.\)?(?=\s+(?:[A-Z][a-z]|\((?![0-9]+\)|[A-Za-z]\))))")


SPONSOR_LINE = re.compile(r"(?:Authored by|Coauthored by|(?:Representatives?|Senators?) .* (?:added|removed) as|(?:House|Senate) sponsors?:|Cosponsors?:)")


def digest(b):
    """The Legislative Services Agency's digest of the latest version, up to about 3,000 characters at a sentence's end.
    The digest is one paragraph; it's split into paragraphs of a few sentences (about 400 characters) to read easily."""
    d = text((b.get("latestVersion") or {}).get("digest"))
    if len(d) > 3000:
        cut = [m.end() for m in SENTENCE_END.finditer(d[:3000])]
        d = d[:cut[-1]] if cut else d
    paras, start, last = [], 0, 0
    for m in SENTENCE_END.finditer(d):
        if m.end() - start > 400 and last > start:
            paras.append(d[start:last].strip())
            start = last
        last = m.end()
    paras.append(d[start:].strip())
    return "\n".join(p for p in paras if p)


def person(x):
    """An author or sponsor entry -> (house, "First Last", party letter)."""
    h = "S" if (x.get("position_title") or "").startswith("Senator") else "H"
    name = text(f"{x.get('firstName') or ''} {x.get('lastName') or ''}") or re.sub(r"^(?:Representative|Senator) ", "", text(x.get("fullName")))
    return h, name, (x.get("party") or "")[:1]


def bill_link(p, session):
    kind = "bills" if p[1] == "B" else "resolutions"
    house = "house" if p[0] == "H" else "senate"
    return f"https://iga.in.gov/legislative/{session}/{kind}/{house}/{'joint/' if p[1] == 'J' else ''}{int(p[2:])}/details"


# Members' votes from Open States' bulk files (states/in/os_votes.py): the groups other than yes, as the other states'
# records list them ([seat, code]); members voting yes are the house's other members.
VOTE_CODE = {"no": "N", "not voting": "A", "present": "B", "excused": "E"}


def os_votes(session):
    """{"HB1079|H|2025-02-20|76|11": {"yes", "no", "names"}} for the session (bill, house, day, tally: os_votes.py), or {}."""
    try:
        return json.load(open(os.path.join(folder(session), "os_votes.json"))).get("votes") or {}
    except (OSError, ValueError):
        return {}


def seat_finder(session):
    """A voter's name as the roll call prints it ("Jackson, C", "Bohacek") -> "H:18" (or "H?Jackson, C" when no member
    of that house, or more than one, fits)."""
    # (The session's member list shows who sits at its end: a member who left mid-session, Rep. Pat Boy in 2025, is
    # found in the years before, if no one now sitting has the name.)
    by = {}
    for year in (session, session - 1, session - 2):
        try:
            items = json.load(open(os.path.join(folder(year), "legislators.json")))
            items = items.get("items", items) if isinstance(items, dict) else items
        except (OSError, ValueError):
            continue
        found = {}
        for x in items:
            h = "S" if (x.get("position_title") or "").startswith("Senator") else "H"
            d = re.search(r"\d+", x.get("district") or "")
            if d:
                found.setdefault((h, (x.get("lastName") or x.get("lastname") or "").lower()), []).append(
                    ((x.get("firstName") or x.get("firstname") or "").upper(), int(d.group())))
        for k, v in found.items():
            by.setdefault(k, v)

    def seat(h, n):
        # "Jackson, C" in the House, "Ford J.D." in the Senate: the last name, then initials.
        n = (n or "").strip()
        # The presiding officer votes by title ("Mr. Speaker"): the profile's leader of that house.
        # (By session: the leaders chosen for the next Legislature, LEADERS_NEXT, preside from its first session; before
        # that the ones the profile names in PRESIDING_BEFORE, since build_data.py may already have put the next in LEADERS.)
        if re.fullmatch(r"(?:Mr\.|Madam) (?:Speaker|President Pro Tempore)", n, re.I):
            nxt = getattr(P, "LEADERS_NEXT", {}).get(h)
            who = nxt[0] if nxt and session > int(nxt[3][:4]) else getattr(P, "PRESIDING_BEFORE", {}).get(h)
            if who:
                n = who.split()[-1]
        last, _, ini = n.partition(",") if "," in n or (h, n.lower()) in by else n.partition(" ")
        fits = by.get((h, last.strip().lower()), [])
        ini = ini.strip().rstrip(".").upper()
        if ini:
            # (A first name that fits no one is someone else, not the only member with the surname: 2023's list gives
            # Sen. Jon Ford no district, so "Ford Jon" was J.D. Ford's seat; now it's "S?Ford Jon".)
            fits = [f for f in fits if f[0].startswith(ini)] or (fits if len(re.sub(r"\W", "", ini)) < 2 else [])
        return f"{h}:{fits[0][1]}" if len(fits) == 1 else f"{h}?{n}"
    return seat


def load_session(session):
    """Read one year's bills and return (records, bill number -> record index, fetched time, delegation)."""
    parties = _PARTIES.setdefault(session, {})
    osv, seat_of = os_votes(session), seat_finder(session)
    files = glob.glob(os.path.join(folder(session), "bills", "*.json"))
    fetched = datetime.fromtimestamp(max(os.path.getmtime(f) for f in files), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    texts, recs, index, raw = {}, [], {}, {}
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    for f in sorted(files, key=lambda f: (os.path.basename(f)[0], os.path.basename(f)[1], int(re.sub(r"\D", "", os.path.basename(f)) or 0))):
        b = json.load(open(f))
        name = (b.get("billName") or os.path.basename(f)[:-5]).upper()
        kind = name[:2]
        amendment = is_amendment(b)
        if kind not in ("HB", "SB") and not amendment:
            continue
        p = f"{kind[0]}{'J' if kind[1] == 'J' else 'B'}{int(re.sub(r'\D', '', name))}"
        origin = p[0]
        other = "S" if origin == "H" else "H"

        def order(a):
            """By day; within a day, timed lines first (the signatures and the governor's lines carry only a date)."""
            d = a.get("date") or ""
            return (d[:10], d[11:19] in ("", "00:00:00"), d[11:19], _seq(a.get("sequence")))
        acts = sorted(b.get("actions") or [], key=order)
        steps = []  # (date, house, shared wording, as written, tally)
        for a in acts:
            desc = text(a.get("description"))
            if SPONSOR_LINE.match(desc):
                continue  # who signed on, and when: the sponsor lists say it (and it would pass for the bill's latest step)
            for h, t in decode(desc, house_of(a, origin)):
                steps.append(((a.get("date") or "")[:10], h, t, desc, tally(desc)))
        # Nothing dated after today is a step (2026-12-17): the API lists a prefiled bill's first reading and referral
        # ahead of time, dated the session's second day ("First reading: referred to Committee on Elections",
        # 2027-01-19, on 42 bills prefiled in December 2026). History would show them as done. The committee is kept
        # (`ahead`: its committees list and topics), as Maryland's are (docs/data-traps.md, "Future-dated steps").
        ahead = [s_ for s_ in steps if s_[0] > today]
        steps = [s_ for s_ in steps if not s_[0] > today]
        texts_ = [s[2] for s in steps]
        passed = set()
        for _, h, t, _, _ in steps:
            if t.startswith("PASSED"):
                passed.add(h)
        ccr = {}
        for _, h, t, _, _ in steps:
            m = re.match(r"CCR (\d+) (ADOPTED|REJECTED)", t)
            if m:
                ccr.setdefault(m.group(1), {})[h] = m.group(2) == "ADOPTED"
        signed_by = {s[3] for s in steps if s[3].startswith("Signed by the") and s[1] != "G"}
        # Passed both houses: the second house passed it unchanged, the first agreed to its changes, both adopted the same
        # conference report, or the presiding officers signed it (enrollment).
        both = (len(passed) == 2 and ("RETURNED UNCHANGED" in texts_ or "CONCURRED" in texts_
                                      or any(v.get("H") and v.get("S") for v in ccr.values()))) or bool(signed_by)
        presented = {"Signed by the Speaker", "Signed by the President of the Senate"} <= signed_by
        law_no = next((m.group(1) for s in steps for m in [re.match(r"Public Law (\d+)(?:\(ss\))?$", s[3])] if m), None)
        overridden = {s[1] for s in steps if s[2] == "VETO OVERRIDDEN"} >= {"H", "S"}
        no_signature = any(re.match(r"Bill Became Law", s[3]) for s in steps)
        if amendment:
            stage = 3 if both else (2 if passed else None)
        elif "SIGNED" in texts_ or no_signature or overridden or (law_no and "VETOED" not in texts_):
            stage = 5
        elif "VETOED" in texts_:
            stage = 6
        elif presented:
            stage = 4
        elif both:
            stage = 3
        elif passed:
            stage = 2
        else:
            stage = None
        if stage is not None and stage >= 3:
            passed = {"S", "H"}
        where_h, place, comm = origin, "desk", None
        for _, h, t, a, _ in steps:
            if t.startswith("REFERRED TO"):
                where_h, place, comm = (h if h in HOUSE else where_h), "committee", t[len("REFERRED TO "):]
            elif t == "REPORTED" or re.match(r"(?:Second reading|Reread second time|Placed back on second reading)", a):
                where_h, place, comm = (h if h in HOUSE else where_h), "floor", None
            elif t.startswith("PASSED"):
                place, comm = "desk", None
                where_h = other if h == origin else origin
        if stage is None:
            stage = 1 if place == "floor" else 0
        # Passed both houses in different versions (2026-11-29, the shared "differ"): the second house amended and passed
        # it ("Returned to the House with amendments") and the first hasn't concurred nor both adopted one conference report
        # (stage 3): "differ" is the house that sent it back; "conf", a dissent, conferees or a report since ("House
        # dissented from Senate amendments", "House conferees appointed: ...", "CCR 1 filed in the Senate").
        differ, in_conf = None, False
        if stage == 2 and not amendment and passed >= {"S", "H"}:
            back = [i for i, s_ in enumerate(steps) if re.match(r"Returned to the (?:House|Senate) with amendments", s_[3])]
            if back:
                differ = "S" if re.match(r"Returned to the House", steps[back[-1]][3]) else "H"
                in_conf = any(re.search(r"dissented|conferees appointed|Conference Committee Report|^CCR\b", s_[3])
                              for s_ in steps[back[-1] + 1:])
        proper = lambda c: re.sub(r"(?<=\s)(And|Of|The|On|For|To|In)\b", lambda m: m.group(1).lower(), c.title())
        comm = proper(comm) if comm else None
        refs = [(s[1] if s[1] in HOUSE else origin, proper(s[2][len("REFERRED TO "):])) for s in steps if s[2].startswith("REFERRED TO")]
        refs_ahead = [(s[1] if s[1] in HOUSE else origin, proper(s[2][len("REFERRED TO "):])) for s in ahead if s[2].startswith("REFERRED TO")]
        comm_list = sorted({f"{h} · {c}" for h, c in refs + refs_ahead})
        title = text(b.get("description")).rstrip(".") or text(b.get("title"))
        if amendment and not re.match(r"constitutional amendment", title, re.I):
            title = f"Constitutional amendment: {title[:1].lower() + title[1:]}"
        elif amendment:
            title = "Constitutional amendment" + re.sub(r"^constitutional amendment( on| concerning)?", lambda m: ":" if m.group(1) else "", title, flags=re.I)
        what = digest(b)
        # The official title ("A BILL FOR AN ACT to amend the Indiana Code concerning ..."); the digest is "What it does".
        summary = text((b.get("latestVersion") or {}).get("title") or b.get("title"))
        if amendment:
            # "This proposed amendment has been agreed to by one general assembly": its second passage (STATE.amendmentFinal
            # reads it from the summary), kept after the title as a plain fact.
            agreed = re.search(r"This proposed amendment has (?:not )?been (?:previously )?agreed to by (?:one|a) general assembly\.", what.replace("\n", " "), re.I)
            if agreed and agreed.group(0) not in summary:
                summary = f"{summary} {agreed.group(0)}"
        subjects = [text(s.get("entry")).split(";")[0] for s in (b.get("latestVersion") or {}).get("subjects") or []]
        topics = list(dict.fromkeys((["const"] if amendment else []) +
                                    [P.COMMITTEE_TOPICS[c] for _, c in refs + refs_ahead if c in P.COMMITTEE_TOPICS] +
                                    [P.SUBJECT_TOPICS[s] for s in subjects if s in P.SUBJECT_TOPICS] +
                                    [k for k in P.TOPIC_WORDS if P.TOPIC_WORDS[k].search(title)]))
        # A bill's first committee: approved (its report adopted), or never heard (Indiana's committees don't vote bills down).
        left = "REPORTED" in texts_ or bool(passed)
        fate = "passed" if left else "none"
        names, seen = [], set()
        for group in ("authors", "coauthors", "sponsors", "cosponsors"):
            for x in b.get(group) or []:
                h, n, party = person(x)
                if party in ("D", "R"):
                    parties[(h, n)] = party
                if n and n not in seen:
                    seen.add(n)
                    names.append(n)
        sponsor = names[0] if names else "—"
        cos = names[1:]
        if what:
            texts[p] = {"statement": what, "label": "From the Legislative Services Agency's digest."}
        if stage == 0:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage == 1:
            desc = f"On the {HOUSE[where_h]} floor"
        else:
            desc = {2: f"Passed the {HOUSE[origin] if origin in passed else HOUSE[other]}", 3: "Passed both houses",
                    4: "On the governor's desk", 5: "Became law", 6: "Vetoed"}[stage]

        def dates(test, mode="last"):
            ds = sorted({s[0] for s in steps if test(s[1], s[2], s[3]) and s[0]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        votes = []
        for d, h, t, a, tl in steps:
            if tl and h in HOUSE and (t.startswith("PASSED") or t in ("FAILED", "CONCURRED", "VETO OVERRIDDEN") or t.startswith("CCR ")):
                # Members' names when Open States' copy of the same roll call has the same tally.
                # (Open States numbers them "SB1", "HJR2"; the API's names are padded, "SB0001", "HJ0002": before
                # 2026-12-03 only bills numbered 1000 and up found their names.)
                ov = osv.get(f"{kind}{'R' if kind[1] == 'J' else ''}{int(p[2:])}|{h}|{(d or '')[:10]}|{tl[0]}|{tl[1]}")
                names_ = [[seat_of(h, n), VOTE_CODE[g]] for g, ns in (ov or {}).get("names", {}).items() if g in VOTE_CODE for n in ns] \
                    if ov and (ov.get("yes"), ov.get("no")) == tuple(tl) else []
                votes.append([h, "F", None, d, tl[0], tl[1], names_])
        action_dates = [s[0] for s in steps if s[0]]
        rec = {
            "nums": [p], "base": [p], "prev": earlier(session, b, p),
            "title": title, "summary": summary, "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bbudget\b", title, re.I)),
            "shell": is_shell(b) and stage < 3,
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": (HOUSE[differ] if differ else HOUSE[origin] if origin in passed else HOUSE[other]) if stage == 2 else None,
            "differ": differ, "conf": in_conf,
            "chapter": int(law_no) if law_no and stage == 5 else None,
            "veto": None, "memo": "", "vetoMemo": None,
            "simText": f"{title} {what[:800]}".replace("\n", " "),
            "comm": comm if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(cos),
            "keyDates": [
                dates(lambda h, t, a: t == "REPORTED", "first"),
                dates(lambda h, t, a: t == "PASSED SENATE", "all"),
                dates(lambda h, t, a: t == "PASSED HOUSE", "all"),
                "",
                # The presiding officers' last signature (the day it's presented to the governor isn't recorded).
                dates(lambda h, t, a: a.startswith("Signed by the") and h != "G") if stage >= 4 and not amendment else "",
                dates(lambda h, t, a: t == "SIGNED" or a.startswith("Bill Became Law")) or (max(action_dates, default="") if stage == 5 else ""),
                dates(lambda h, t, a: t == "VETOED"),
            ],
            "votes": votes, "firstComms": [(refs[0][0], refs[0][1], left)] if refs else [],
            "vers": [{"p": p, "sponsor": sponsor, "district": 0, "cosponsors": cos, "primes": 1, "cosp": len(cos),
                      "statusDesc": desc, "committee": comm if place == "committee" and stage in (0, 2) else None,
                      "actions": [[s[0], s[2] if s[2].isupper() and not s[2].startswith(("CCR ", "RETURNED")) else s[3]] for s in steps],
                      "link": bill_link(p, SP.code_of(session, session))}],
        }
        index[p] = len(recs)
        recs.append(rec)
        raw[p] = b
    recs, index = twins(session, recs, index, raw)
    json.dump(texts, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    # The governor's veto letters, copied by hand into states/in/vetoes_by_hand.json (states/letters.py's by_hand()).
    from states import letters as _letters
    _letters.by_hand(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vetoes_by_hand.json"), session, recs,
                     P.governor_on)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical bills as one record (2026-11-30, the owner: as Kansas's and South Carolina's, states/twins.py's
# same_words()). Members sometimes file the same bill in both houses (HB 1124 and SB 94 of 2024, hair discrimination;
# about 10 to 20 a year). A pair is one House and one Senate bill of the year, of one kind, whose introduced versions'
# digests (the Legislative Services Agency's: "Prohibits race discrimination based on traits historically associated with
# race ...") are the same word for word and the only two that are, introduced within 60 days of each other. Vehicle bills
# are left out ("Vehicle bill." in either version's description). Indiana rewrites bills in conference committee, so each
# bill's latest digest must still hold at least 0.4 of its first digest's words (SB 78 of 2026, the phone policy, 0.46;
# a gutted bill would share almost none).
def _digest_words(t):
    return set(re.findall(r"[a-z]{4,}", (t or "").lower()))


def twins(session, recs, index, raw):
    first, latest = {}, {}
    for p, b in raw.items():
        vs = sorted(b.get("versions") or [], key=lambda v: v.get("printVersion") or 0)
        vehicle = is_shell(b) or any(re.match(r"vehicle bill\b", text(v.get("shortDescription")), re.I) for v in vs)
        first[p] = None if vehicle or not vs else text(vs[0].get("digest"))
        latest[p] = text((b.get("latestVersion") or {}).get("digest"))

    def kept(p):
        w = _digest_words(first[p])
        return not w or len(w & _digest_words(latest[p])) >= 0.4 * len(w)
    return TW.same_words("in", session, recs, index, first, check=lambda h, s: kept(h) and kept(s))


_TITLES = {}


def _titles(session):
    if session not in _TITLES:
        out = {}
        for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
            b = json.load(open(f))
            if is_shell(b) or any(re.match(r"Public Law \d+", text(a.get("description"))) for a in b.get("actions") or []):
                continue  # placeholders, and laws (yearly bills like "Technical corrections" share titles)
            n = (b.get("billName") or "").upper()
            if n[:2] not in ("HB", "SB") and not is_amendment(b):
                continue
            who = person(b["authors"][0])[1] if b.get("authors") else ""
            out.setdefault(text(b.get("description")).lower(), []).append((f"{n[0]}{'J' if n[1] == 'J' else 'B'}{int(re.sub(r'\D', '', n))}", who))
        _TITLES[session] = out
    return _TITLES[session]


def earlier(session, b, p):
    """The same bill in the two years before: the same short description with the same first author, or a description
    only one bill has in each year."""
    out = set()
    k = text(b.get("description")).lower()
    who = person(b["authors"][0])[1] if b.get("authors") else ""
    if len(k.split()) < 2 or is_shell(b):
        return out
    for y in (session - 1, session - 2):
        if y not in sessions():
            continue
        old = _titles(y).get(k, [])
        same = [n for n, sp in old if sp and sp == who]
        if same:
            out.add((y, same[0]))
        elif len(old) == 1 and len(_titles(session).get(k, [])) == 1:
            out.add((y, old[0][0]))
    return out


def agendas(session):
    """Bills on upcoming committee agendas (states/in/fetch.py's agendas(), from the API's meetings): bill -> [["House
    Public Policy", "2026-01-13T08:30:00"], ...], meetings from today on."""
    try:
        got = json.load(open(os.path.join(folder(session), "agendas.json")))
    except (OSError, ValueError):
        got = {}
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {k: [e for e in v if e[1][:10] >= today] for k, v in got.items()}
    out = {k: v for k, v in out.items() if v}
    from states import floorcal
    for bill, e in floor_days(session, floorcal.since(P.TIMEZONE)):
        floorcal.add(out, bill, e)
    return out


# Floor calendars (states/floorcal.py), from the API's daily calendars (fetch.py's calendars(), calendars.json): third
# reading, concurrences, conference committee reports and vetoes are votes set for the day; second reading (amendments,
# the vote comes the next day) is "listed". A bill set for a vote in any edition that day isn't also listed. Measured:
# states/in/NOTES.md.
SECOND = ("hb2head", "sb2head", "hjr2head", "sjr2head")


def floor_days(session, since, path=None):
    try:
        cals = json.load(open(path or os.path.join(folder(session), "calendars.json")))
    except (OSError, ValueError):
        return []
    sure, listed = set(), set()
    for c in cals.values():
        house = {"house": "House", "senate": "Senate"}.get((c.get("chamber") or "").lower())
        day = c.get("date") or ""
        if not house or day < since:
            continue
        for s, bills in (c.get("sections") or {}).items():
            for b in bills:
                (listed if s in SECOND else sure).add((b, house, day))
    out = [(b, floorcal_entry(h, d, False)) for b, h, d in sorted(sure)]
    out += [(b, floorcal_entry(h, d, True)) for b, h, d in sorted(listed - sure)]
    return out


def floorcal_entry(house, day, listed):
    from states import floorcal
    return floorcal.entry(house, f"{day}T00:00:00", listed=listed)


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}

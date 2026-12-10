"""Georgia's bills (downloaded by states/ga/fetch.py from the General Assembly's web services) in the shape build_data.py
reads. House and Senate bills of each two-year regular session, and the House and Senate resolutions proposing amendments
to the state Constitution (LegislationType "CA"); other resolutions are left out, and special sessions' bills are shown
with their General Assembly's (specials()). An amendment needs
two-thirds of each house and then goes to the voters at the next even-year general election (Constitution, Art. X,
Sec. I, Para. II); the governor can't veto it, though passed ones are still "sent to the Governor" and get Act numbers.

Each bill's status history is coded, with the house where the step happened as the code's first letter: HFR/HSR (House
first and second readers: read and sent to committee), SRAR (Senate read and referred), HCFR/SCFR (committee favorably
reported, sometimes "By Substitute"), HTR/STR (third reading), HPA/SPA (passed), HASAS/SAHAS (agreed to the other
house's amendment or substitute), HCA/SCRA (conference report adopted), HSG/SSG (sent to the governor), HDSG/SDSG
(signed), a pseudo-step "Signed Gov" with "Act 73" or "Veto V7", STAB (tabled), HRECM/SR (recommitted). The referrals
don't name the committee: it's the bill's committee in that house. Floor votes are member by member.
"""
import collections, glob, json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo

from states import letters as L
from states import special as SP
from states import twins as TW
from states.ga import profile as P
from states.undated import settle

HOUSE = {"S": "Senate", "H": "House"}
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
_PARTIES = {}
_IN_COMM = {}  # session -> {bill: House committee} for bills in a House committee now (agendas())
_HOUSE_COMMS = {}  # session -> the House committees bills were referred to
_KEYS = {}  # session -> record numbers


def folder(session):
    return os.path.join(P.DATA, SP.code_of(session, str(session)))


def specials(session):
    """The General Assembly's special sessions downloaded (data/ga/2026EX), in order."""
    codes = sorted(os.path.basename(f) for y in (session, session + 1) for f in glob.glob(os.path.join(P.DATA, f"{y}EX*"))
                   if glob.glob(os.path.join(f, "bills", "*.json")))
    return [SP.Special(session, k, c) for k, c in enumerate(codes, 1)]


def sessions():
    # (The next session's prefiled bills, before it convenes, count from the first one.)
    return sorted(int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
                  if len(glob.glob(os.path.join(f, "bills", "*.json"))) > (0 if int(os.path.basename(f)) > CURRENT else 100))


def text(x):
    return re.sub(r"\s+", " ", x or "").strip()


def load(session, name, default):
    try:
        return json.load(open(os.path.join(folder(session), name)))
    except (OSError, ValueError):
        return default


def purpose(summary):
    """The long title's purpose: "A BILL to be entitled an Act to amend ... so as to provide for X; to provide ..." ->
    "Provides for X; provides ..." (its verbs in the present tense), up to the stock closing clauses."""
    t = text(summary)
    m = re.search(r"\bso as to (.+)", t, re.I) or re.search(r"^A BILL to be entitled an Act to (.+)", t, re.I)
    if not m:
        return ""
    t = re.split(r";\s*to provide (?:for )?(?:an effective date|related matters)|;\s*to repeal conflicting laws", m.group(1), flags=re.I)[0]
    parts = [p.strip() for p in re.split(r";\s*to ", t) if p.strip()]
    def verb(p):
        w, _, rest = p.partition(" ")
        w = w.lower()
        v = (w[:-1] + "ies") if re.search(r"[^aeiou]y$", w) else (w + "es") if re.search(r"(s|sh|ch|x|z)$", w) else w + "s"
        return f"{v} {rest}".strip()
    out = "; ".join(verb(p) for p in parts[:6])
    return (out[:1].upper() + out[1:]).rstrip(" ;,") + "."


def staff_summaries(session):
    """{bill: summary} from the House Budget & Research Office's Daily Reports (states/ga/NOTES.md, "Summaries"): the
    reports read once into states/ga/summaries_<session>.json (`daily.py --backfill`), and those daily.py reads in a
    run (data/ga/<session>/daily.json), the latest report's summary for each bill (a committee substitute's, or the bill
    as the House passed it). A summary that only repeats the title says nothing: none of the reports' do (they open "HB
    320 restricts ..."), but one under 40 characters is left out all the same."""
    got = {}
    if SP.is_special(session):
        return got  # (the reports read are the regular sessions')
    try:
        got = dict(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"summaries_{session}.json"))))
    except (OSError, ValueError):
        pass
    for name, rep in (load(session, "daily.json", {}).get("reports") or {}).items():
        for bill, s in (rep.get("summaries") or {}).items():
            if bill not in got or got[bill][0] <= rep.get("date", ""):
                got[bill] = [rep.get("date", ""), name, s]
    return {k: v[2] for k, v in got.items() if len(v[2]) >= 40}


def is_amendment(b):
    """A House or Senate resolution proposing an amendment to the Georgia Constitution (SR 55 of 2023, also typed "CA",
    ratifies a federal amendment)."""
    return (b.get("DocumentType") in ("HR", "SR") and b.get("LegislationType") == "CA"
            and bool(re.match(r"A RESOLUTION proposing (?:an amendment|amendments) to the Constitution", text(b.get("Summary")), re.I)))


def kept(b):
    return b.get("DocumentType") in ("HB", "SB") or is_amendment(b)


def decode(h):
    """One status step -> (house, shared wording)."""
    code, desc = h.get("Code") or "", text(h.get("Description"))
    house = code[:1] if code[:1] in "HS" else "G"
    if code == "Signed Gov":
        return "G", "VETOED" if desc.startswith("Veto") else desc  # "Act 73" (the signing itself is HDSG/SDSG)
    if code in ("HFR", "SRAR", "HRECM", "SR", "SW&C"):
        return house, "REFERRED"
    if code in ("HCFR", "SCFR"):
        return house, "REPORTED"
    if code in ("HCUF", "SCUF"):
        return house, "Committee reported unfavorably"
    if code in ("HTR", "STR", "S2R"):
        return house, "PLACED ON FLOOR"
    if code in ("HPA", "SPA", "SRECP"):
        return house, f"PASSED {HOUSE[house].upper()}"
    if code in ("HTRL", "S3RLT"):
        return house, "FAILED"
    if code in ("HRECO", "SRECO"):
        return house, "RECONSIDERED"
    if code in ("HASAS", "SAHAS", "HCA", "SCRA"):
        return house, "CONCURRED"
    if code in ("HSG", "SSG"):
        return "G", "DELIVERED TO GOVERNOR"
    if code in ("HDSG", "SDSG"):
        return "G", "SIGNED"
    return house, desc


_CAPTIONS = {}


def _captions(session):
    """Caption -> [(bill, first author's member id)] for one session's bills."""
    if session not in _CAPTIONS:
        out = {}
        for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
            b = json.load(open(f))
            if kept(b):
                a = min(b.get("Authors") or [{}], key=lambda a: int(a.get("Sequence") or 0))
                out.setdefault(text(b.get("Caption")).lower(), []).append((f"{b['DocumentType']}{int(b['Number'])}", a.get("MemberId")))
        _CAPTIONS[session] = out
    return _CAPTIONS[session]


def earlier(session, b):
    """The same bill in the General Assembly before: the same caption, and the same first author or a caption of six
    words or more that only one bill has in each."""
    if session - 2 not in sessions():
        return set()
    k = text(b.get("Caption")).lower()
    who = min(b.get("Authors") or [{}], key=lambda a: int(a.get("Sequence") or 0)).get("MemberId")
    old = _captions(session - 2).get(k, [])
    same = [n for n, m in old if m and m == who]
    if same:
        return {(session - 2, same[0])}
    if len(old) == 1 and len(_captions(session).get(k, [])) == 1 and len(k.split()) >= 6:
        return {(session - 2, old[0][0])}
    return set()


_VETOES = {}
KINDS = {"HOUSE BILL": "HB", "SENATE BILL": "SB", "HOUSE RESOLUTION": "HR", "SENATE RESOLUTION": "SR"}


def veto_messages(year):
    """The governor's reasons for each veto of a year, from the year's "Veto Messages" PDF (states/ga/fetch.py's
    veto_messages(), data/ga/vetoes/<year>.txt): {"HB308": text}. Each "VETO n" section ends "... I VETO HOUSE BILL 308.";
    the signing statements after them are left out."""
    if year not in _VETOES:
        out = {}
        try:
            raw = open(os.path.join(P.DATA, "vetoes", f"{year}.txt"), encoding="utf-8").read()
        except OSError:
            raw = ""
        raw = re.split(r"(?m)^\s*SIGNING STATEMENTS?\b", raw)[0]
        for part in re.split(r"(?m)^\s*VETO \d+\s*$", raw)[1:]:
            lines = [ln for ln in part.split("\n") if not re.fullmatch(r"\s*Page \d+ of \d+\s*", ln)]
            body = "\n".join(lines)
            m = re.search(r"I VETO (HOUSE BILL|SENATE BILL|HOUSE RESOLUTION|SENATE RESOLUTION) (\d+)", body)
            if m:
                out[f"{KINDS[m.group(1)]}{m.group(2)}"] = L.cut(L.wrapped(lines))
        _VETOES[year] = out
    return _VETOES[year]


_SPECIAL_TEXTS = {}  # special session -> {bill: its "What it does"}


def load_session(session):
    """A General Assembly's bills, its special sessions' with them (states/special.py)."""
    more = specials(session)
    out = SP.together(_load_session, session, more, _PARTIES)
    if more:
        path = os.path.join(P.DATA, f"texts_{session}.json")
        texts = json.load(open(path))
        texts.update({SP.number(n, sp.k): t for sp in more for n, t in _SPECIAL_TEXTS[sp].items()})
        json.dump(texts, open(path, "w"), ensure_ascii=False)
    return out


def _load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    people = json.load(open(path))["people"] if os.path.exists(path) else {}
    seat_of = {str(p["id"]): sid for sid, p in people.items() if p.get("id")}
    members = {str(m.get("Id")): m for m in load(int(session), "members.json", [])}
    parties = _PARTIES.setdefault(session, {})
    # Surnames two members of a house share (member(): their names keep the district).
    same_last = collections.Counter(("S" if ((m.get("listing") or {}).get("District") or {}).get("Type") == "Senate" else "H",
                                     text(((m.get("listing") or {}).get("Name") or {}).get("Last")).upper().title())
                                    for m in load(int(session), "members.json", []))

    def person(a):
        """An author ({"MemberDescription": "Au, Michelle 50th", "MemberId": "4983"}) -> "Michelle Au"."""
        sid = seat_of.get(str(a.get("MemberId")))
        if sid:
            name = people[sid]["name"]
        else:
            d = re.sub(r"\s+\d+\w*$", "", text(a.get("MemberDescription")))
            last, _, first = d.partition(",")
            name = f"{first.strip()} {last.strip()}".strip()
        m = members.get(str(a.get("MemberId"))) or {}
        party = (m.get("Party") or "")[:1] or (people.get(sid, {}).get("party") or "")[:1]
        if party:
            parties[("S" if "Senate" in (a.get("Type") or "") else "H", name)] = party
        return name

    def member(m, h):
        """A voter -> seat id, or "H?Hutchinson" for a member who has since left ("H?Jones (47th)" where the roll call
        names two of them: 2023's "JONES, 47TH" and "JONES, 60TH" were one name, and a vote naming both lost one)."""
        sid = seat_of.get(str((m.get("Member") or {}).get("Id")))
        if sid:
            return sid
        name = text((m.get("Member") or {}).get("Name"))
        last = re.sub(r",.*$", "", name).title()
        if same_last.get((h, last), 0) > 1:
            last += f" ({re.sub(r'^.*,\s*', '', name).lower()})"
        return f"{h}?{last}"

    files = glob.glob(os.path.join(folder(session), "bills", "*.json"))
    fetched = datetime.fromtimestamp(max(os.path.getmtime(f) for f in files), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    texts, recs, index, longs = {}, [], {}, {}
    staff = staff_summaries(session)
    # Leads quoted from the texts of bills the Daily Report never summarized (states/ga/billtext.py, 2026-12-03).
    from states.ga import billtext
    from states import billtext_lead as BL
    leads = {} if SP.is_special(session) else billtext.entries(session)
    for f in sorted(files, key=lambda f: (os.path.basename(f)[0], int(re.sub(r"\D", "", os.path.basename(f)) or 0))):
        b = json.load(open(f))
        if not kept(b):
            continue
        amend = is_amendment(b)
        p = f"{b['DocumentType']}{int(b['Number'])}"
        origin = p[0]
        # "Effective Date" (code EFF, Id -2) isn't a step: it's the law's effective date, often a year or two ahead
        # (HB 90 of 2025-26: 2027-01-01), and as a history line it became the bill's last action, dated in the future.
        hist = sorted([h for h in b.get("StatusHistory") or [] if h.get("Code") != "EFF"], key=lambda h: (h.get("Date") or "", int(h.get("StatusListingId") or 0)))
        steps = [((h.get("Date") or "")[:10],) + decode(h) + (text(h.get("Description")),) for h in hist]
        comms = {c.get("Type"): c.get("Name") for c in b.get("Committees") or []}
        # Referrals don't name the committee: it's the bill's committee in that house.
        steps = [(d, h, f"REFERRED TO {comms[HOUSE[h]].upper()}" if t == "REFERRED" and comms.get(HOUSE.get(h)) else t, a)
                 for d, h, t, a in steps if not (t == "REFERRED" and not comms.get(HOUSE.get(h)) and a == "House Second Readers")]
        steps = [s for s in steps if s[2] != "REFERRED"]
        # "House Date Signed by Governor" (HDSG/SDSG) is the day the governor acted, a veto too: HB 1192 of 2025-26 has it
        # on 2026-05-12 beside "Signed Gov" "Veto V6" (2026-12-08: every veto of 2026 read "Signed" then "Vetoed", and the
        # row's latest action said "Signed"). On a veto's day it isn't a signature: left out.
        vetoed_days = {d for d, h, t, a in steps if t == "VETOED"}
        steps = [s for s in steps if not (s[2] == "SIGNED" and s[0] in vetoed_days)]
        if amend:
            # The governor's part is a formality for an amendment: keep the lines as written, not as the steps of a bill.
            steps = [(d, h, (f"Numbered {t}" if re.match(r"Act \d+", t) else f"{a} (the governor can't veto an amendment)"
                             if t in ("DELIVERED TO GOVERNOR", "SIGNED", "VETOED") else t), a) for d, h, t, a in steps]
        passed = set()
        for d, h, t, a in steps:
            if t.startswith("PASSED"):
                passed.add(h)
            elif t == "RECONSIDERED":
                passed.discard(h)
        texts_ = [s[2] for s in steps]
        act = None if amend else re.search(r"\d+", b.get("ActVetoNumber") or "") if any(re.match(r"Act \d+", t) for t in texts_) else None
        if "VETOED" in texts_:
            stage = 6
        elif "SIGNED" in texts_ or act:
            stage = 5
        elif "DELIVERED TO GOVERNOR" in texts_:
            stage = 4
        elif len(passed) == 2 and agreed(steps):
            stage = 3
        elif passed:
            stage = 2
        else:
            stage = None
        if stage is not None and stage >= 3:
            passed = {"S", "H"}
        where_h, place, committee = origin, "desk", None
        for d, h, t, a in steps:
            if t.startswith("REFERRED TO"):
                where_h, place, committee = (h if h in HOUSE else where_h), "committee", t[len("REFERRED TO "):]
            elif t in ("REPORTED", "PLACED ON FLOOR"):
                where_h, place, committee = (h if h in HOUSE else where_h), "floor", None
            elif t.startswith("PASSED"):
                place, committee = "desk", None
                where_h = "S" if h == "H" else "H"
        if stage is None:
            stage = 1 if place == "floor" else 0
        committee = comms.get(HOUSE[where_h]) if committee else None
        refs = [(h, comms.get(HOUSE[h])) for h in "HS" if comms.get(HOUSE[h]) and any(s[1] == h and s[2].startswith("REFERRED TO") for s in steps)]
        refs.sort(key=lambda r: r[0] != origin)
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        title = text(b.get("Caption"))
        if amend:
            title = "Constitutional amendment: " + re.sub(r"\s*-\s*CA\s*$", "", title).strip(" ;")
        local = b.get("LegislationType") == "LOC"
        topics = [v for k, v in P.COMMITTEE_TOPICS.items() if any(k.lower() in c.lower() for _, c in refs)]
        topics = list(dict.fromkeys((["const"] if amend else []) + (["local"] if local else []) + topics + [k for k in P.TOPIC_WORDS if P.TOPIC_WORDS[k].search(title)]))
        first = next((i for i, s in enumerate(steps) if s[2].startswith("REFERRED TO")), None)
        left = first is not None and any(t in ("REPORTED",) or t.startswith("PASSED") for _, _, t, _ in steps[first + 1:])
        fate = "passed" if left else "defeated" if any(s[2].startswith("Committee reported unfavorably") for s in steps) else "none"
        authors = sorted(b.get("Authors") or [], key=lambda a: int(a.get("Sequence") or 0))
        names = [person(a) for a in authors]
        sponsor = names[0] if names else "—"
        cos = names[1:]
        what = purpose(b.get("Summary"))
        lead = leads.get(p) if not local else None
        if lead and BL.problems(lead["statement"], f"{title} {what}"):
            lead = None  # (boilerplate, too long, or only the title's words again)
        summary = ""
        if staff.get(p):
            texts[p] = {"statement": staff[p], "label": "From the House Budget and Research Office's Daily Report."}
        elif lead:
            # The quote is "What it does"; the official title's clauses stay, as the summary (as Alaska's long title).
            texts[p] = lead
            summary = what
        elif what:
            texts[p] = {"statement": what, "label": "From the bill's official title."}
        if stage == 0 and committee:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage <= 1 and place == "floor":
            desc = f"On the {HOUSE[where_h]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {HOUSE[max(passed)] if passed else 'House'}", 3: "Passed both houses",
                    4: "On the governor's desk", 5: "Signed into law", 6: "Vetoed"}[stage]
        else:
            desc = steps[-1][3] if steps else "Introduced"
        lp = max(((s[0], s[1]) for s in steps if s[2].startswith("PASSED") and s[1] in passed), default=None)

        def dates(test, mode="last"):
            ds = sorted({s[0] for s in steps if test(s[1], s[2]) and s[0]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        # Floor votes on passage (and on agreeing to the other house's changes), member by member.
        days = {(s[1], s[0]) for s in steps if s[2].startswith("PASSED") or s[2] in ("CONCURRED", "FAILED")}
        votes = []
        for v in b.get("Votes") or []:
            h = "S" if v.get("Branch") == "Senate" else "H"
            d = (v.get("Date") or "")[:10]
            cap = re.sub(r"(?:ADOPTION OF )?CONSTITUTIONAL AMENDMENT", "", v.get("Caption") or "")  # an amendment's own passage
            if (h, d) not in days or re.search(r"AMENDMENT|MOTION|TABLE|RECONSIDER|PREVIOUS QUESTION|AGENDA", cap, re.I):
                continue
            full = load(session, os.path.join("votes", f"{v.get('VoteId')}.json"), {})
            # Roll calls list vacant seats as "VACANT, 68TH", counted in their "NotVoting" (HB 946 of 2025: NotVoting 7,
            # three of them empty seats): a seat, code "vacant" (tracker.html: "13 not voting, 3 seats empty").
            vacant = lambda m: text((m.get("Member") or {}).get("Name")).upper().startswith("VACANT")
            # (Each its own name: 2025's list them "VACANT" with no district, so they're numbered.)
            others = [m for m in full.get("Votes") or [] if m.get("MemberVoted") != "Yea"]
            names_ = [[f"{h}#vacant {i}" if vacant(m) else member(m, h), "vacant" if vacant(m) else "N" if m.get("MemberVoted") == "Nay" else "A"]
                      for i, m in enumerate(others, 1)]
            votes.append([h, "F", None, d, int(v.get("Yeas") or 0), int(v.get("Nays") or 0), names_])
        vday = dates(lambda h, t: t == "VETOED")
        vtext = veto_messages(int(vday[:4])).get(p) if stage == 6 and vday and not SP.is_special(session) else None
        # Passed both houses in different versions (2026-11-29, the shared "differ"): the last passage was "By Substitute"
        # or "As Amended" (or a house agreed to the other's changes "As Amended") and the other hasn't agreed, receded, or
        # adopted a conference report with it: "differ" is the house that changed it last; "conf", a conference since.
        differ, in_conf = None, False
        if stage == 2 and not amend and len(passed) == 2:
            differ, in_conf = differ_of(steps)
            differ = differ if differ in ("S", "H") else None
            in_conf = bool(differ) and in_conf
        action_dates = [s[0] for s in steps if s[0]]
        rec = {
            "nums": [p], "base": [p], "prev": set() if SP.is_special(session) else earlier(session, b),
            "title": title, "summary": summary, "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": "place" if local else P.narrow_kind(title),  # local legislation: one city or county
            # (A local bill's official title, "A BILL to be entitled an Act to ... of Carroll County ...": states/places.py
            # reads its first clause when the short title names no place. 2026-12-01.)
            **({"officialTitle": re.sub(r"\s+", " ", b.get("Summary") or "").strip()[:600]} if local else {}),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": local,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bGeneral Appropriations\b|\bSupplemental appropriations\b", title, re.I)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": HOUSE.get(differ or lp[1]) if stage == 2 and lp else None, "differ": differ, "conf": in_conf,
            "chapter": int(act.group(0)) if act and stage == 5 else None,
            "veto": None, "memo": "", "vetoMemo": {"year": int(vday[:4]), "signer": P.governor_on(vday), "text": vtext} if vtext else None,
            "simText": f"{title} {what}",
            "comm": committee if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(cos),
            "keyDates": [
                dates(lambda h, t: t == "REPORTED", "first"),
                dates(lambda h, t: t == "PASSED SENATE", "all"),
                dates(lambda h, t: t == "PASSED HOUSE", "all"),
                "",
                dates(lambda h, t: t == "DELIVERED TO GOVERNOR"),
                dates(lambda h, t: t == "SIGNED"),
                dates(lambda h, t: t == "VETOED"),
            ],
            "votes": votes, "firstComms": [(refs[0][0], refs[0][1], left)] if refs else [],
            "vers": [{"p": p, "sponsor": sponsor, "district": 0, "cosponsors": cos, "primes": 1, "cosp": len(cos),
                      "statusDesc": desc, "committee": committee if place == "committee" and stage in (0, 2) else None,
                      "actions": [[s[0], s[2]] for s in steps], "link": f"https://www.legis.ga.gov/legislation/{b['Id']}"}],
        }
        # The money step's documents (2026-12-03, states/ga/money.py): a retirement bill with a cost has the state
        # auditor's "Actuarial Investigation" among its documents (O.C.G.A. § 47-20-36; every retirement bill gets an
        # "Auditor's Certification", which isn't a cost); other bills, a "Fiscal Note" (§ 28-5-42; a "Local Government
        # Fiscal Note" is another office's and left out). {"act": 1, "note": the latest fiscal note's link}.
        docs = [(v.get("Description") or "", v.get("Url") or "") for v in b.get("Versions") or []]
        fiscal = {**({"act": 1} if any(re.search(r"Actuarial Investigation", d, re.I) for d, _ in docs) else {}),
                  **next(({"note": u} for d, u in docs if re.search(r"(?<!Government )Fiscal Note\b", d) and u), {})}
        if fiscal:
            rec["fiscal"] = fiscal
        index[p] = len(recs)
        recs.append(rec)
        if SP.is_special(session):
            continue
        longs[p] = b.get("Summary") or ""
        if comms.get("House"):
            _HOUSE_COMMS.setdefault(session, set()).add(comms["House"])
        if place == "committee" and stage in (0, 2) and where_h == "H" and committee:
            _IN_COMM.setdefault(session, {})[p] = committee
    if SP.is_special(session):
        _SPECIAL_TEXTS[session] = texts
        return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}
    _IN_COMM.setdefault(session, {})
    _HOUSE_COMMS.setdefault(session, set())
    _KEYS[session] = set(index)
    json.dump(texts, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    recs, index = twins(session, recs, index, longs)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical bills as one record (2026-12-02, as Mississippi's: states/twins.py's same_words()). Members file the same
# bill in both houses, each drafted by Legislative Counsel under its own LC number, and the record names no companion. A
# pair is one House and one Senate bill of one kind whose official titles ("A BILL to be entitled an Act to amend Code
# Section 40-2-85.1 ..., so as to ...": every Code section and what it does, as the bill now reads) are the same word for
# word and the only two of the General Assembly that are, introduced within 60 days of each other (HB 1416 of 2026 and SB 2
# of 2025, both "exclude tips from taxation", are the idea again a year later); never two the governor treated
# differently (HB 78 signed, SB 23 vetoed, 2025: the governor vetoed the duplicate).
def twins(session, recs, index, longs):
    return TW.same_words("ga", session, recs, index, longs)


def agreed(steps):
    """Both houses passed it: the same text, unless the second house changed it ("By Substitute", "As Amended") and the
    first hasn't agreed. Agreeing "As Amended" changes it again (the other house must agree in turn), disagreeing leads to
    a conference, and a conference report needs both houses (HB 196 of 2023-24 died in conference after "House Agreed
    Senate Amend or Sub As Amended")."""
    return differ_of(steps)[0] is None


def differ_of(steps):
    """(The house whose changes the other must still agree to, or None; whether a conference committee was asked for
    since the last passage): the shared "differ" and "conf" (2026-11-29). "?" when it's pending and no line says whose."""
    last = max(i for i, s in enumerate(steps) if s[2].startswith("PASSED"))
    pending = bool(re.search(r"Substitute|Amended", steps[last][3], re.I))
    changer = steps[last][1] if pending else None
    conference, conf = set(), False
    for d, h, t, a in steps[last + 1:]:
        if re.search(r"Agreed (?:House|Senate) Amend or Sub", a):
            pending = bool(re.search(r"As Amended", a))
            changer = h if pending else None
        elif re.search(r"Disagreed|Insisted|Conference Committee Appointed", a):
            pending = True
            if not changer and re.search(r"Disagreed", a):
                changer = {"S": "H", "H": "S"}.get(h)
            conf = conf or "Conference" in a
        elif re.search(r"Conference (?:Committee )?Report Lost", a):
            # A report one house rejects is dead: a later report needs both houses again (SB 13 of 2023-24: the House
            # adopted the first in 2023, the Senate rejected it, then adopted another that the House never took up).
            pending, conference, conf = True, set(), True
        elif re.search(r"Recede", a):
            pending = False  # it withdrew its own changes, so it agrees to the other house's version (HR 1022 of 2023-24)
        elif re.search(r"Conference (?:Committee )?Report Adopted", a):
            conference.add(h)
            conf = True
            if conference >= {"H", "S"}:
                pending = False
    return ((changer or "?") if pending else None), conf


def comm_key(name):
    """A House committee name for matching the Daily Report's schedule to the bills' committees: "WAYS AND MEANS (House)",
    "Ways & Means" and "PUBLIC SAFTEY AND HOMELAND SECURITY" (sic) come out alike (the typos are matched in house_meeting())."""
    c = re.sub(r"\((?:House|Upon Adjournment[^)]*)\)", " ", name, flags=re.I).lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", c)).strip()


def house_meeting(name, comms):
    """A schedule row's name -> (label, the bills' committee name or None, is a subcommittee or joint meeting).
    "WAYS AND MEANS (House)" -> ("House Ways & Means", "Ways & Means", False); "Ways and Means Subcommittee on Ad Valorem
    (House)" -> ("House Ways & Means Subcommittee on Ad Valorem", "Ways & Means", True)."""
    import difflib
    keys = {comm_key(c): c for c in comms}
    key = comm_key(name)
    sub = bool(re.search(r"\bsubcommittee|\bjoint\b", key))
    head = re.split(r" subcommittee\b", re.sub(r"^joint ", "", key))[0]
    m = re.match(r"(.+?) subcommittee of (.+)$", key)  # "Leverett Subcommittee of Judiciary Non-Civil"
    if m:
        head = m[2]
    comm = keys.get(head) or keys.get(difflib.get_close_matches(head, keys, n=1, cutoff=0.88)[0]
                                      if difflib.get_close_matches(head, keys, n=1, cutoff=0.88) else "")
    plain = re.sub(r"\s*\((?:House|Upon Adjournment[^)]*)\)", "", name, flags=re.I).strip()
    if comm and not sub:
        label = comm
    elif comm and not m and not plain.lower().startswith("joint"):
        label = comm + plain[len(re.split(r"(?i) subcommittee\b", plain)[0]):]
    else:
        label = plain.title() if plain.isupper() else plain
    return "House " + label, comm, sub


def agendas(session):
    """Upcoming House committee meetings, from the Daily Report (states/ga/daily.py; the schedule's own page is gated):
    a bill on a meeting's agenda PDF gets ["House Ways & Means", "2026-02-26T08:00:00"]; a full committee's meeting whose
    agenda names no bills (or that has none) is given to every bill now in that House committee as ["House Ways & Means",
    when, "meets"] (as Mississippi's House). Bills named that aren't records (other resolutions) are left out. The Senate
    publishes no schedule outside the gated API: none."""
    st = load(session, "daily.json", {})
    if not st.get("reports") and not st.get("senate"):
        return {}
    if session not in _IN_COMM:
        load_session(session)
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    keys = set(_KEYS.get(session) or ())
    out, seen = {}, set()
    # An agenda linked from both a subcommittee's row and its full committee's (Natural Resources' on 2026-02-26) is the
    # full committee's.
    full = {url for rep in st["reports"].values() for name, when, url in rep.get("meetings") or []
            if url and not house_meeting(name, _HOUSE_COMMS[session])[2]}
    for rep in st["reports"].values():
        for name, when, url in rep.get("meetings") or []:
            if when[:10] < today or (name, when) in seen:
                continue
            seen.add((name, when))
            label, comm, sub = house_meeting(name, _HOUSE_COMMS[session])
            bills = [b for b in ((st.get("agendas") or {}).get(url) or {}).get("bills", []) if b in keys] if url else []
            if bills and sub and url in full:
                continue
            if bills:
                for b in bills:
                    if [label, when] not in out.get(b, []):
                        out.setdefault(b, []).append([label, when])
            elif comm and not sub:
                for b, c in _IN_COMM[session].items():
                    if c == comm and not any(e[1] == when for e in out.get(b, [])):
                        out.setdefault(b, []).append([label, when, "meets"])
    # The floor (states/floorcal.py): each report's "Next on the Floor", the House Rules Calendar of the next legislative
    # day (rep["next"]), a vote set for that day.
    from states import floorcal
    since = floorcal.since(P.TIMEZONE)
    for rep in st["reports"].values():
        day = (rep.get("next") or [0, ""])[1]
        if day and day >= since:
            for b in rep.get("floor") or []:
                if b in keys:
                    floorcal.add(out, b, floorcal.entry("House", f"{day}T00:00:00"))
    # And the Senate's Rules Calendar for its day (daily.py's senate_calendars()), a vote set for that day.
    for cal in (st.get("senate") or {}).values():
        if (cal.get("date") or "") >= since:
            for b in cal.get("bills") or []:
                if b in keys:
                    floorcal.add(out, b, floorcal.entry("Senate", f"{cal['date']}T00:00:00"))
    for es in out.values():
        es.sort(key=lambda e: e[1])
    return out


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


def seats(session):
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    return {str(p["id"]): sid for sid, p in json.load(open(path))["people"].items()} if os.path.exists(path) else {}

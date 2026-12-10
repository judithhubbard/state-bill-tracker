"""South Dakota's bills (downloaded by states/sd/fetch.py from the Legislature's JSON API) in the shape build_data.py
reads. House and Senate bills of each year's session, its special sessions' with them (specials()), plus the joint resolutions that propose constitutional
amendments; other resolutions and commemorations are left out.

Each action has a numeric kind (ActionId), the committee that acted (ActionCommittee, with FullBody true for the whole
House or Senate), the committee it was sent to (AssignedCommittee), a result (P passed, F failed) and its vote's id.
"Do Pass" (20), "Do Pass Amended" (21) and "Do Pass" on the consent calendar (191) are a committee's report when a
committee acts and the house's passage when the whole house does. 67/68/131/69/70/102 are referrals; 167/168/185 skip
the committee; "Deferred to the 41st legislative day" (28) and "Tabled" (26) in committee kill a bill (there are only 40);
91 is concurring in the other house's amendments, 93 adopting a conference report; 7/8 the presiding officers' signatures
(both houses agreed), 10 delivered to the governor, 9 signed, 14 vetoed, 17 a veto override. Votes are member by member
(votes/<id>.json, by SessionMemberId). There are no summaries: the title is the act's own one-line description
("provide for prescribed burning of state-owned land ...").
"""
import glob, html, json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo

from states import letters as L
from states.sd import profile as P
from states.sd.contacts import seats
from states.undated import settle
from states import floorcal
from states import special as SP
from stages import FEDERAL_CONSTITUTION

HOUSE = {"S": "Senate", "H": "House"}
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
_PARTIES = {}
PASS = (20, 21, 191)
# A committee's motions against the bill (its action ids), in the page's words (tracker.html's voteDid(): {c} the committee).
AGAINST = {-1: "Deferred indefinitely", 26: "Tabled", 28: "Deferred to the 41st day|The session has 40 legislative days: this ends the bill.",
           29: "The {c} recommended it not pass", 30: "The {c} recommended it not pass"}
# The 2025 special session's actions carry no ActionId, only their words (2026-12-10): the same actions' ids (-1, the
# special session's own "Deferred Indefinitely", the 41st day's equal).
BY_WORDS = {"Do Pass": 20, "Do Pass Amended": 21, "Signed by the President": 7, "Signed by the Speaker": 8,
            "Delivered to the Governor": 10, "Signed by the Governor": 9, "Vetoed by the Governor": 14, "Deferred Indefinitely": -1}
REFER = (67, 68, 131, 69, 70, 102)
SKIP_COMMITTEE = (167, 168, 185)


def folder(session):
    return os.path.join(P.DATA, SP.code_of(session, str(int(session))))


def sessions():
    """The years with bills and members; this year's and next year's session (prefiled bills) from their first bill."""
    return sorted(int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
                  if len(glob.glob(os.path.join(f, "bills", "*.json"))) > (0 if int(os.path.basename(f)) >= CURRENT else 100)
                  and os.path.exists(os.path.join(f, "members.json")))


def text(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x or ""))).strip()


def comm_name(c):
    """"House Agriculture and Natural Resources", "Senate Committee on Appropriations" -> the committee's own name."""
    return re.sub(r"^(?:House|Senate|Joint) (?:Committee on )?", "", text((c or {}).get("FullName") or (c or {}).get("Name")))


def decode(a):
    """One action -> (house, shared wording, as written)."""
    ac = a.get("ActionCommittee") or {}
    h = ac.get("Body") if ac.get("Body") in HOUSE else "G"
    whole = bool(ac.get("FullBody"))
    k, r = a.get("ActionId"), a.get("Result")
    raw = text(a.get("StatusText"))
    assigned = a.get("AssignedCommittee")
    if k in REFER and assigned:
        h2 = assigned.get("Body") if assigned.get("Body") in HOUSE else h
        return h2, f"REFERRED TO {comm_name(assigned).upper()}", f"{raw} {text(assigned.get('FullName'))}"
    if k in SKIP_COMMITTEE:
        return h, "PLACED ON FLOOR", raw
    if k in PASS + (35, 36) and not whole:
        if r == "P":
            return h, "REPORTED", f"{text(ac.get('FullName'))}: {raw}"
        return h, f"{text(ac.get('FullName'))}: {raw} (failed)", f"{text(ac.get('FullName'))}: {raw} (failed)"
    if k in (28, 26, -1) and not whole and r == "P":
        return h, "KILLED IN COMMITTEE", f"{text(ac.get('FullName'))}: {raw}"
    if k == 203:
        return h, "PLACED ON FLOOR", raw
    if k in PASS and whole:
        line = f"{HOUSE.get(h, '')} {raw.lower()}" + ("" if r == "P" else " (failed)")
        return h, (f"PASSED {HOUSE[h].upper()}" if r == "P" else "FAILED"), line.strip()
    if k == 58 and whole and r == "P":
        return h, "RECONSIDERED", f"{HOUSE.get(h, '')} reconsidered its vote".strip()
    if k in (91, 93) and h not in HOUSE:  # the conference committee's own vote, not a house's
        return "G", f"Conference committee: {raw.lower()}", f"Conference committee: {raw.lower()}"
    if k == 91 and r == "P":
        return h, "CONCURRED", f"{HOUSE.get(h, '')} concurred in amendments".strip()
    if k == 93 and r == "P":
        return h, "CONFERENCE REPORT ADOPTED", f"{HOUSE.get(h, '')} adopted the conference committee report".strip()
    if k in (7, 8):
        return h, "ENROLLED", raw
    if k == 10:
        return "G", "DELIVERED TO GOVERNOR", raw
    if k == 9:
        return "G", "SIGNED", raw
    if k == 14:
        return "G", "VETOED", raw
    if k == 17:
        line = f"{HOUSE.get(h, '')} {'voted to override' if r == 'P' else 'failed to override'} the veto"
        return h, ("OVERRIDDEN" if r == "P" else line), line
    return h, raw, raw


def is_amendment(d):
    # (Not a resolution applying to Congress for an Article V convention: stages.FEDERAL_CONSTITUTION, 2026-11-28.)
    t = text(d.get("Title"))
    return d.get("BillType") in ("HJR", "SJR") and bool(re.search(r"amend(?:ment|ing)? .*constitution|constitutional amendment", t, re.I)) \
        and not FEDERAL_CONSTITUTION.search(t)


KIND_WORDS = {"HB": "House Bill", "SB": "Senate Bill", "HJR": "House Joint Resolution", "SJR": "Senate Joint Resolution"}
MONTH_DAY = re.compile(r"(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (\d{4})")


def veto_message(session, p, b):
    """The governor's veto letter, from the journal the "Vetoed by the Governor" action names (journals/<id>.html,
    fetch.py's veto_journals()) -> {year, signer, text} or None: the letter in that journal that returns this bill
    ("I respectfully return to you House Bill 1132 with my VETO"), from "Dear ..." to "Sincerely,"."""
    m = re.match(r"([A-Z]+)(\d+)$", p)
    bill = re.compile(rf"\b{KIND_WORDS.get(m.group(1), m.group(1))} {int(m.group(2))}\b", re.I)

    def names(y):  # the letter's first paragraphs name the bill and the veto ("I have VETOED House Bill 1138")
        return bill.search(y) and re.search(r"\bveto", y, re.I)
    for a in b.get("ActionLog") or []:
        if not (re.match(r"Vetoed by the Governor", a.get("StatusText") or "") and a.get("DocumentId")):
            continue
        try:
            page = open(os.path.join(folder(session), "journals", f"{a['DocumentId']}.html"), encoding="utf-8").read()
        except OSError:
            continue
        paras = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()
                 for x in re.findall(r"(?is)<p\b[^>]*>(.*?)</p>", page)]
        paras = [x for x in paras if x]
        for i, x in enumerate(paras):
            if not re.match(r"Dear\b", x) or not any(names(y) for y in paras[i + 1:i + 3]):
                continue
            body = []
            for y in paras[i + 1:]:
                if re.match(r"(?:Sincerely|Respectfully)\b", y):
                    break
                body.append(y)
            d = next((MONTH_DAY.search(y) for y in reversed(paras[max(0, i - 8):i]) if MONTH_DAY.search(y)), None)
            day = datetime.strptime(" ".join(d.groups()), "%B %d %Y").date().isoformat() if d else (a.get("ActionDate") or "")[:10]
            text_ = L.cut(body)
            if text_:
                return {"year": int(day[:4]), "signer": P.governor_on(day), "text": text_}
    return None


def chapters(session):
    """{"HB1001": 12}: each law's session-law chapter (fetch.py's sessionlaws.json, the API's SessionLaws list)."""
    try:
        laws = json.load(open(os.path.join(folder(session), "sessionlaws.json")))
    except (OSError, ValueError):
        return {}
    # (Its BillNumber is sometimes just "97": the key is the type and number, "SB97".)
    return {f'{x["BillType"]}{int(x["BillNumberOnly"])}': int(x["Chapter"]) for x in laws
            if x.get("BillType") and x.get("BillNumberOnly") and x.get("Chapter")}


def specials(session):
    """The year's special sessions downloaded (fetch.py's specials()): "2025s"."""
    out = []
    for f in glob.glob(os.path.join(P.DATA, f"{session}[a-z]", "special.json")):
        d = os.path.dirname(f)
        if glob.glob(os.path.join(d, "bills", "*.json")) and os.path.exists(os.path.join(d, "members.json")):
            out.append(SP.Special(session, json.load(open(f))["k"], os.path.basename(d)))
    return sorted(out, key=lambda s: s.k)


def load_session(session):
    """A year's bills, its special sessions' with them (states/special.py)."""
    return SP.together(_load_session, session, specials(session), _PARTIES)


def _load_session(session):
    """Read one year's bills and return (records, bill number -> record index, fetched time, delegation)."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    if not os.path.exists(path):
        paths = sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json")))
        path = paths[-1] if paths else ""
    contacts = json.load(open(path)) if path else {}
    chaps = chapters(session)
    people = contacts.get("people", {})
    members = json.load(open(os.path.join(folder(session), "members.json")))
    seat_of = seats(members)
    member = {m["SessionMemberId"]: m for m in members}
    # A House district can list three members with no dates (2025's 13 and 16: someone replaced mid-session), and the
    # third then shared a letter with a member still serving. Members who vote in the same roll call hold different seats.
    together = {}
    for f in glob.glob(os.path.join(folder(session), "votes", "*.json")):
        try:
            ids = {rc.get("SessionMemberId") for rc in json.load(open(f)).get("RollCalls") or []}
        except (OSError, ValueError):
            continue
        for i in ids:
            together.setdefault(i, set()).update(ids - {i})
    for seat in {s for s in seat_of.values() if s.startswith("H:")}:
        holders = sorted(i for i, s in seat_of.items() if s == seat)
        for i in holders[1:]:
            if any(j in together.get(i, ()) for j in holders if j != i and seat_of[j] == seat):
                other = seat[:-1] + ("b" if seat.endswith("a") else "a")
                if not any(j in together.get(i, ()) for j, s in seat_of.items() if s == other):
                    seat_of[i] = other
    parties = _PARTIES.setdefault(session, {})
    files = glob.glob(os.path.join(folder(session), "bills", "*.json"))
    fetched = datetime.fromtimestamp(max(os.path.getmtime(f) for f in files), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    recs, index = [], {}
    for f in sorted(files, key=lambda f: (os.path.basename(f)[0], int(re.sub(r"\D", "", os.path.basename(f)) or 0))):
        b = json.load(open(f))
        d, listing = b.get("detail") or {}, b.get("listing") or {}
        kind = d.get("BillType") or listing.get("BillType")
        amendment = is_amendment(d)
        if kind not in ("HB", "SB") and not amendment:
            continue
        p = f"{kind}{int(d.get('BillNumber') or listing.get('BillNumberOnly'))}"
        origin = p[0]
        other = "S" if origin == "H" else "H"
        for a in b.get("ActionLog") or []:
            if a.get("ActionId") is None:
                words = a.get("StatusText") or ""
                a["ActionId"] = 67 if re.match(r"First read in .* referred to$", words) else BY_WORDS.get(words)
        acts = sorted(b.get("ActionLog") or [], key=lambda a: ((a.get("ActionDate") or "")[:10], a.get("StatusSort") or 0))
        steps = [((a.get("ActionDate") or "")[:10],) + decode(a) for a in acts]
        texts_ = [s[2] for s in steps]
        passed = set()
        for _, h, t, _ in steps:  # in order: a reconsidered vote no longer counts (HB 1113 of 2026 then failed)
            if t.startswith("PASSED"):
                passed.add(h)
            elif t == "RECONSIDERED":
                passed.discard(h)
        if "OVERRIDDEN" in texts_:
            passed = {"S", "H"}
        # Agreement: the presiding officers' signatures, the first house concurring, or both houses adopting a conference
        # report (HB 1140 of 2024: the Senate adopted it, the House didn't).
        agreed = ("ENROLLED" in texts_ or "CONCURRED" in texts_
                  or {s[1] for s in steps if s[2] == "CONFERENCE REPORT ADOPTED"} >= {"S", "H"})
        overridden = {s[1] for s in steps if s[2] == "OVERRIDDEN"} >= {"S", "H"}
        if amendment:
            stage = 3 if len(passed) == 2 and agreed else None
        elif "SIGNED" in texts_ or overridden:
            stage = 5
        elif "VETOED" in texts_:
            stage = 6
        elif "DELIVERED TO GOVERNOR" in texts_:
            stage = 4
        elif len(passed) == 2 and agreed:
            stage = 3
        elif passed:
            stage = 2
        else:
            stage = None
        if stage is not None and stage >= 3:
            passed = {"S", "H"}
        where_h, place, comm = origin, "desk", None
        for _, h, t, _ in steps:
            if t.startswith("REFERRED TO"):
                where_h, place, comm = (h if h in HOUSE else where_h), "committee", t[len("REFERRED TO "):]
            elif t in ("REPORTED", "PLACED ON FLOOR"):
                where_h, place, comm = (h if h in HOUSE else where_h), "floor", None
            elif t.startswith("PASSED"):
                place, comm = "desk", None
                where_h = other if h == origin else origin
        if stage is None:
            stage = 1 if place == "floor" else 0
        # Passed both houses in different versions (2026-11-29, the shared "differ"): both passed it and they haven't
        # agreed (above), and either the first house took up the second's amendments ("Failed to concur, no committee
        # appointed", "Failed to concur, appoint Conference Committee") or the second amended it before passing it ("Motion
        # to amend" there, then its passage): "differ" is the second house; "conf", a conference committee appointed or
        # reported since.
        differ, in_conf = None, False
        if stage == 2 and not amendment and passed >= {"S", "H"}:
            pi = [i for i, s_ in enumerate(steps) if s_[2].startswith("PASSED")]
            first, last = pi[0], pi[-1]
            second = steps[last][1]
            later = steps[last + 1:]
            if second != steps[first][1] and (
                    any(re.search(r"concur|conference", s_[2], re.I) for s_ in later) or
                    any(s_[1] == second and s_[2] == "Motion to amend" for s_ in steps[first + 1:last])):
                differ = second
                in_conf = any(re.search(r"conference committee|CONFERENCE REPORT", s_[2], re.I)
                              and not re.search(r"no committee appointed", s_[2]) for s_ in later)
        proper = lambda c: re.sub(r"\b(And|Of|The|On|For|To|In)\b", lambda m: m.group(1).lower(), c.title())
        comm = proper(comm) if comm else None
        refs = [(s[1] if s[1] in HOUSE else origin, proper(s[2][len("REFERRED TO "):])) for s in steps if s[2].startswith("REFERRED TO")]
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        raw_title = text(d.get("Title") or listing.get("Title"))
        title = re.sub(r",? and (?:to )?declare an emergency\.?$|\.$", "", raw_title)
        title = title[:1].upper() + title[1:]
        long_title = f"An Act to {raw_title}"
        keywords = [k.get("Keyword") for k in d.get("Keywords") or []]
        topics = list(dict.fromkeys((["const"] if amendment else []) +
                                    [P.KEYWORD_TOPICS[k] for k in keywords if k in P.KEYWORD_TOPICS] +
                                    [v for k, v in P.COMMITTEE_TOPICS.items() if any(c.lower().startswith(k.lower()) for _, c in refs)] +
                                    [k for k in P.TOPIC_WORDS if P.TOPIC_WORDS[k].search(title)]))
        left = any(t == "REPORTED" or t.startswith("PASSED") for _, _, t, _ in steps)
        # (A bill its committee killed and the house then recalled from it, Rule 7-7 (HB 1004 of 2026), left the committee
        # without its approval: the committee's fate is "held".)
        first_out = next((i for i, t in enumerate(texts_) if t == "REPORTED" or t.startswith("PASSED")), None)
        if first_out is not None and "KILLED IN COMMITTEE" in texts_[:first_out]:
            left = False
        fate = ("passed" if left else "held" if "KILLED IN COMMITTEE" in texts_
                else "defeated" if any(t.endswith("(failed)") for t in texts_) else "none")
        # Prime sponsors ("P") first, the bill's own house's before the other's (the API lists a House bill's Senate prime
        # first about half the time: HB 1052 of 2025, Senator Lapka before Representative Lems), then co-sponsors. Every
        # prime counts as one ("primes"), so the sponsors' party badge (build_data.py's sponsor_class()) reads both houses'.
        names, primes = [], 0
        for s in sorted(d.get("BillSponsor") or [], key=lambda s: (s.get("SponsorType") != "P", s.get("MemberType") != origin)):
            m = member.get(s.get("SessionMemberId")) or {}
            mm = s.get("Member") or {}
            full = re.sub(r"\s+", " ", f"{mm.get('FirstName') or m.get('FirstName') or ''} {mm.get('LastName') or m.get('LastName') or ''}").strip()
            if s.get("Politics") in ("D", "R"):
                parties[(s.get("MemberType"), full)] = s["Politics"]
            if full and full not in names:
                names.append(full)
                primes += s.get("SponsorType") == "P"
        if not names:  # a committee bill: "The Chair of the Committee on Judiciary at the request of the Chief Justice"
            c = text(d.get("BillCommitteeSponsor"))
            m = re.match(r"The Chair of the (?:Committee on )?(.+?)(?: at the request of (.+))?$", c)
            # ("The Chair of the House Committee on Appropriations": "House Appropriations Committee", not "House
            # Committee on Appropriations Committee".)
            g = re.sub(r"\bCommittee on ", "", m.group(1)) if m else ""
            names = [f"{g} Committee" if m and not g.endswith("Committee") else g if m else (c or "—")]
        sponsor, cos = names[0], names[1:]
        if stage == 0:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage == 1:
            desc = f"On the {HOUSE[where_h]} floor"
        else:
            desc = {2: f"Passed the {HOUSE[origin] if origin in passed else HOUSE[other]}", 3: "Passed both houses",
                    4: "On the governor's desk", 5: "Became law", 6: "Vetoed"}[stage]

        def dates(test, mode="last"):
            ds = sorted({s[0] for s in steps if test(s[1], s[2]) and s[0]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        votes = []
        for a in acts:
            v = a.get("Vote") or {}
            ac = a.get("ActionCommittee") or {}
            h = ac.get("Body")
            k, won = a.get("ActionId"), {"P": True, "F": False}.get(a.get("Result"))
            if not v.get("VoteId") or h not in HOUSE or k in (37, 84, 82, 5, 141, 61, 306, 307, 77):
                continue  # amendments, deferrals, recalls, taking from the table and other procedural motions aren't shown
            whole = bool(ac.get("FullBody"))
            # A committee's vote on a motion against the bill ("Deferred to the 41st legislative day", "Tabled", "Do Not
            # Pass"): its yeas are against the bill. Until 2026-11-23 the 7-2 vote that killed HB 1001 of 2024 in the
            # Senate Appropriations Committee read "Approved by" (571 votes in 2024-26); then its tally was turned round to
            # read "Voted down ... 2-7", which the record never says. Since 2026-12-06 the tally is the record's and the
            # vote says what it did (vote[7] "H", vote[8] its words: AGAINST, tracker.html's voteDid()), as does a
            # report without a recommendation (HB 1176 of 2026, 5-4, once "Approved by"). One that failed decided nothing
            # and isn't shown.
            against = k in AGAINST and not whole
            if against and won is False:
                continue
            try:
                rolls = json.load(open(os.path.join(folder(session), "votes", f"{v['VoteId']}.json"))).get("RollCalls") or []
            except (OSError, ValueError):
                rolls = []
            names_ = []
            for rc in rolls:
                how = (rc.get("Vote1") or "").lower()
                yea, nay = how.startswith("yea"), how.startswith("nay")
                if yea:
                    continue
                sid = seat_of.get(rc.get("SessionMemberId")) or f"{h}?{rc.get('UniqueName') or rc.get('LastName')}"
                names_.append([sid, "N" if nay else "A"])
            yes, no = int(v.get("Yeas") or 0), int(v.get("Nays") or 0)
            vote = [h, "F" if whole else "C", None if whole else proper(comm_name(ac)), (a.get("ActionDate") or "")[:10], yes, no, names_]
            # The result where the tally alone says otherwise (vote[7], tracker.html's decodeVotes()): a "Do Pass" with more
            # yeas than nays fails short of a majority of the committee's members ("Do Pass (failed)"); "Reconsidered".
            if (against or k in (35, 36)) and not whole:
                vote += ["H", AGAINST.get(k, "Sent on without a recommendation")]
            elif k == 164 and won is not None:
                vote += ["P" if won else "F", ("Pulled from committee onto the calendar" if won else "Motion to pull it from committee "
                         "onto the calendar failed") + "|A third of the members can bring a bill out of a committee that "
                         "hasn't acted on it (Joint Rule 6F-6)."]
            elif k == 58 and won is not None:
                vote.append("RP" if won else "RF")
            elif k in PASS and won is not None and won != (yes > no):
                vote.append("P" if won else "F")
            votes.append(vote)
        action_dates = [s[0] for s in steps if s[0]]
        rec = {
            "nums": [p], "base": [p], "prev": set() if SP.is_special(session) else earlier(session, d, p),
            "title": title, "summary": long_title, "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"general appropriations act", raw_title, re.I)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": (HOUSE[differ] if differ else HOUSE[origin] if origin in passed else HOUSE[other]) if stage == 2 else None,
            "differ": differ, "conf": in_conf,
            "chapter": chaps.get(p) if stage == 5 else None, "veto": None, "memo": "",
            "vetoMemo": veto_message(session, p, b) if stage == 6 else None,
            "simText": f"{title} {' '.join(keywords)}",
            "comm": comm if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(cos),
            "keyDates": [
                dates(lambda h, t: t == "REPORTED", "first"),
                dates(lambda h, t: t == "PASSED SENATE", "all"),
                dates(lambda h, t: t == "PASSED HOUSE", "all"),
                "",
                dates(lambda h, t: t == "DELIVERED TO GOVERNOR"),
                dates(lambda h, t: t in ("SIGNED", "OVERRIDDEN")),
                dates(lambda h, t: t == "VETOED"),
            ],
            "votes": votes, "firstComms": [(refs[0][0], refs[0][1], left)] if refs else [],
            "vers": [{"p": p, "sponsor": sponsor, "district": 0, "cosponsors": cos, "primes": max(1, primes), "cosp": len(cos),
                      "statusDesc": desc, "committee": comm if place == "committee" and stage in (0, 2) else None,
                      "actions": [[s[0], s[2] if s[2].isupper() else s[3]] for s in steps],
                      "link": f"https://sdlegislature.gov/Session/Bill/{d.get('BillId') or listing.get('BillId')}"}],
        }
        index[p] = len(recs)
        recs.append(rec)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


_TITLES = {}


def _titles(session):
    """An earlier year's bills that didn't become law, by title: [(number, prime sponsor's member id)]."""
    if session not in _TITLES:
        out = {}
        for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
            b = json.load(open(f))
            d = b.get("detail") or {}
            if any(a.get("ActionId") == 9 for a in b.get("ActionLog") or []):
                continue  # a law isn't tried again
            sp = next((s.get("Member", {}).get("UniqueName") for s in d.get("BillSponsor") or [] if s.get("SponsorType") == "P"), "")
            key = re.sub(r"\W+", " ", text(d.get("Title")).lower()).strip()
            out.setdefault(key, []).append((f"{d.get('BillType')}{d.get('BillNumber')}", sp))
        _TITLES[session] = out
    return _TITLES[session]


def earlier(session, d, p):
    """The same bill in the two years before: the same title, with the same prime sponsor, or a title only one bill has in
    each year."""
    out = set()
    k = re.sub(r"\W+", " ", text(d.get("Title")).lower()).strip()
    who = next((s.get("Member", {}).get("UniqueName") for s in d.get("BillSponsor") or [] if s.get("SponsorType") == "P"), "")
    if len(k.split()) < 4:
        return out
    for y in (session - 1, session - 2):
        if y not in sessions():
            continue
        old = _titles(y).get(k, [])
        same = [n for n, sp in old if sp and sp == who]
        if same:
            out.add((y, same[0]))
        elif len(old) == 1:
            out.add((y, old[0][0]))
    return out


def agendas(session):
    """Bills on upcoming committee agendas, from agendas.json (states/sd/fetch.py's agendas(): each committee's agenda
    documents): {"HB1055": [["House Judiciary", "2027-01-16T10:00:00"]]}. Only meetings today or later. The House's
    and Senate's own calendars come in the same file as floor days: ["House floor", when, "floor"] (states/floorcal.py),
    bills listed for second reading, South Dakota's passage vote."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    try:
        data = json.load(open(os.path.join(folder(session), "agendas.json")))
    except (OSError, ValueError):
        return {}
    since = lambda m: floorcal.since(P.TIMEZONE) if m[2:3] == ["floor"] else today
    out = {k: sorted((m for m in v if m[1][:10] >= since(m)), key=lambda m: m[:2]) for k, v in data.items()}
    return {k: v for k, v in out.items() if v}


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


def videos(session):
    """SDPB's sound recordings of the meetings that took a bill up ("Audio" in its history), from audio.json
    (states/sd/fetch.py's recordings(): the AudioLink each committee's meeting documents carry): bill ->
    [["2026-02-05", "House Agriculture and Natural Resources", "https://sdpb.sd.gov/sdpbpodcast/2026/hag16.mp3", "audio"],
    ["2026-02-09", "House floor", ".../hou18.mp3", "audio"], ...]. A committee's meeting is the one whose time is the
    committee's action's own (a report, a deferral, tabling: the API dates each action at its meeting's start, the
    same MeetingDate), else that committee's only recording that day; a floor day's is the whole day's session, linked
    only on a day the house voted on the bill (a result, not a reading or referral)."""
    try:
        heard = json.load(open(os.path.join(folder(session), "audio.json")))
    except (OSError, ValueError):
        return {}
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {}
    for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
        try:
            b = json.load(open(f))
        except (OSError, ValueError):
            continue
        d, listing = b.get("detail") or {}, b.get("listing") or {}
        kind = d.get("BillType") or listing.get("BillType")
        if kind not in ("HB", "SB") and not is_amendment(d):
            continue
        key = f"{kind}{int(d.get('BillNumber') or listing.get('BillNumberOnly'))}"
        got = []
        for a in b.get("ActionLog") or []:
            ac = a.get("ActionCommittee") or {}
            when = a.get("ActionDate") or ""
            full = text(ac.get("FullName"))
            if a.get("Result") not in ("P", "F") or a.get("ActionId") in REFER + SKIP_COMMITTEE + (72,) \
                    or not full or not when[:10] < today or a.get("ConferenceCommittee"):
                continue
            recs = heard.get(full) or []
            same = [u for t, u in recs if t == when] or (lambda day: day if len(day) == 1 else [])(
                [u for t, u in recs if t[:10] == when[:10]])
            if not same:
                continue
            if ac.get("FullBody"):
                if ac.get("Body") not in HOUSE:
                    continue
                name = f"{HOUSE[ac['Body']]} floor"
            else:
                name = re.sub(r"\s+", " ", re.sub(r"\bCommittee on ", "", full)).strip()
            e = [when[:10], name, same[0], "audio"]
            if e not in got:
                got.append(e)
        if got:
            out[key] = sorted(got)
    return out

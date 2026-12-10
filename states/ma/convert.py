"""Massachusetts's bills (downloaded by states/ma/fetch.py from the Legislature's API) in the shape build_data.py reads.
House and Senate bills of each two-year General Court.

A committee often rewrites a bill under a new number ("Accompanied a new draft, see H4321"), sometimes several bills
into one ("Accompanied H4321"): such a bill is an earlier version of the one it led to, followed through any chain, so
the record carries every number and takes its stage from the last. A study order ("Accompanied a study order") ends a
bill in committee. Each branch first passes a bill "to be engrossed"; both then enact it, and the Senate lays it before
the governor. Votes: the tallies are in the history lines ("154 YEAS to 3 NAYS"); the Senate's members' votes come from
the roll calls the lines cite ("see Roll Call #215"); the House's from the House Journal's yearly file of its roll calls
(states/ma/house_votes.py), which the lines cite too ("See YEA and NAY No. 117"). Committees' votes by member come from
the API's CommitteeRecommendations (since 2025; committee_votes()).

Constitutional amendments the Legislature proposes are "Proposal for a legislative amendment to the Constitution"
documents (other resolutions and orders are left out). They go to a joint committee, then to the joint session of both
houses (the constitutional convention), never to the governor. Approved there by a majority of all members ("Amendment
agreed to"), one is taken up by the next General Court as a new document ("Proposal taken from the files of the
preceding General Court", "See H 86 of the 2019"); approved again ("Amendment again agreed to"), it goes to the voters
(Amendments, Art. 48, The Initiative, part IV).
"""
import glob, json, os, re
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from states.ma import profile as P
from states.ma import house_votes as HV
from states.undated import settle
from states.twins import of_bill

HOUSE = {"S": "Senate", "H": "House"}
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)


def folder(session):
    return os.path.join(P.DATA, str(session))


def sessions():
    return sorted(int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
                  if os.path.exists(os.path.join(f, "documents.json")) and glob.glob(os.path.join(f, "bills", "*.json")))


PROPOSAL = re.compile(r"Proposal for a legislative amendment to the (?:Massachusetts )?Constitution\b", re.I)


def amendment_title(t):
    """ "Proposal for a legislative amendment to the Constitution relative to voting rights" -> "Constitutional amendment:
    voting rights"; "... to cap the state income tax" -> "Constitutional amendment to cap the state income tax"."""
    rest = re.sub(r"^Proposal for a legislative amendment to the (?:Massachusetts )?Constitution,?\s*", "", text(t), flags=re.I).rstrip(".")
    m = re.match(r"(?:relative to|regarding|concerning)\s+(?:the\s+)?(.+)", rest, re.I)
    if m:
        return f"Constitutional amendment: {m.group(1)}"
    return f"Constitutional amendment {rest}" if rest else "Constitutional amendment"


def text(x):
    return re.sub(r"\s+", " ", x or "").strip()


def load(session, name, default):
    try:
        return json.load(open(os.path.join(folder(session), name)))
    except (OSError, ValueError):
        return default


def titled(t):
    t = re.sub(r"^An Act\s+(?:relative to|relating to|concerning|regarding|to|establishing|providing for)?\s*", "", text(t), flags=re.I)
    return t[:1].upper() + t[1:]


_KNOWN = set()  # committee names, from lines that end with one (names have commas: "Steering, Policy and Scheduling")


def clean_comm(c):
    c = re.sub(r"\s+with the amendment pending$|^the\s+", "", c.strip(), flags=re.I)
    return re.sub(r"^(?:House |Senate )?Bills in the Thi?r?d Reading$", "Bills in the Third Reading", c, flags=re.I)


def committee_in(t):
    m = re.search(r"committee on (.+)", t, re.I)
    if not m:
        return None
    rest = m.group(1)
    best = max((k for k in _KNOWN if rest.lower().startswith(k.lower())), key=len, default=None)
    return clean_comm(best or re.split(r",| with the| and referred| -", rest)[0])


def decode(line, branch):
    """One history line -> [(house, shared wording)] (a report that sends a bill on is a report and a referral)."""
    t = text(line)
    h = {"House": "H", "Senate": "S"}.get(branch, "")
    out = []
    if re.search(r"Accompanied a study order", t, re.I):
        return [(h, "SENT TO STUDY")]
    if re.search(r"reported favorably|^Reported\b|Committee recommended (?:bill )?ought to pass", t, re.I):
        out.append((h, "REPORTED"))
    if re.search(r"(?:referred|Discharged) to the committee on", t, re.I):
        last = [m.start() for m in re.finditer(r"committee on", t, re.I)][-1]
        c = committee_in(t[last:])
        # The Committee on Bills in the Third Reading checks a bill's wording just before the floor vote.
        out.append((h, "PLACED ON FLOOR" if c == "Bills in the Third Reading" else f"REFERRED TO {c.upper()}"))
    if out:
        return out
    if re.search(r"passed to be engrossed|conference report accepted", t, re.I) and not re.search(r"reconsider", t, re.I):
        return [(h, f"PASSED {HOUSE.get(h, 'HOUSE').upper()}")]
    if re.search(r"placed in the Orders of the Day|ordered to a third reading", t, re.I):
        return [(h, "PLACED ON FLOOR")]
    # "NON-concurred in the Senate amendment" is a refusal (then a conference committee), and "concurred ... with a
    # further amendment" is a new change the other branch must agree to: neither ends the disagreement (both are kept
    # as written, and agreed() reads them).
    if (re.search(r"concurred\b.*\b(?:Senate|House)\b.*\bamendment", t, re.I) and not re.search(r"NON-?concurred", t, re.I)
            and not re.search(r"with an?(?: still)? further\s+amendment", t, re.I)):
        return [(h, "CONCURRED")]
    if re.search(r"laid before (?:t?he )?Governor", t, re.I):
        return [(h, "DELIVERED TO GOVERNOR")]
    if re.match(r"Enacted\b", t, re.I):
        return [(h, "ENACTED")]
    if re.match(r"Signed \(in part\)", t, re.I):
        return [("G", "SIGNED"), ("G", "Signed with item vetoes")]
    if re.match(r"Signed by the|Chapter \d+ of the Acts of \d+|Became law without", t, re.I):
        return [("G", "SIGNED")]
    if re.match(r"Governor returned", t, re.I):
        return [("G", "RETURNED")]
    if re.match(r"Vetoed by the Governor", t, re.I):
        return [("G", "VETOED")]
    return [(h or "G", t)]


def agreed(own):
    """Both branches passed it: did they pass the same text? The second branch's passage counts unless it amended
    the bill, when the first has to concur. A concurrence "with a further amendment" goes back to the other branch, and
    one that refuses ("NON-concurred in the Senate amendment") leads to a conference committee, whose report both
    branches must accept (H5576 of 2025-26: each branch passed its own text, then a conference; S2619 the same)."""
    conf = [i for i, s in enumerate(own) if re.match(r"(?:House |Senate )?Committee o[nf] conference\b(?!.*\b(?:report|membership)\b)", s[3], re.I)]
    if conf:
        took = {s[1] for s in own[conf[-1]:] if re.search(r"conference report accepted", s[3], re.I) and not re.search(r"reconsider", s[3], re.I)}
        return took >= {"S", "H"}
    # The last word on the other branch's amendment: a plain concurrence, or a refusal or a further amendment.
    word = [s for s in own if s[2] == "CONCURRED" or re.search(r"NON-?concurred in the (?:Senate|House)|concurred\b.*\bwith an?(?: still)? further\s+amendment", s[3], re.I)]
    if word and word[-1][2] != "CONCURRED":
        return False
    passes = [i for i, s in enumerate(own) if s[2].startswith("PASSED")]
    first_h = own[passes[0]][1]
    second = max(i for i in passes if own[i][1] != first_h)
    # What the second branch did since the bill reached it (or since its own earlier passage, when a reconsidered
    # passage was taken again: H4009 of 2025-26, whose amendment was then rejected). Read only these lines: a
    # committee's recommendation isn't an amendment until the branch adopts it, and a changed title alone isn't one
    # either (about 300 bills went straight to enactment after "Read third (title changed) and passed").
    start = max(i for i in passes if i < second)
    amended = any(s[1] == own[second][1] and AMENDED.search(s[3]) and not re.search(r"rejected|withdrawn", s[3], re.I)
                  for s in own[start + 1:second + 1])
    return not amended or any(s[2] == "CONCURRED" for s in own[second:])


# A branch adopting an amendment: "Amended (Creem) by striking out ...", "Read second, amended (as recommended by the
# committee on House Ways and Means)", "Consolidated amendment A adopted", "New text substituted, see H4963".
AMENDED = re.compile(r"^Amended\b|, amended\b|\bamended \(as recommended|amendment\b.*\badopted\b|New text substituted"
                     r"|passed to be engrossed,? with an? amendment", re.I)


def tally(t):
    m = re.search(r"(\d+) YEAS to (\d+) NAYS", t, re.I) or re.search(r"Yeas (\d+) to Nays (\d+)", t, re.I)
    return (int(m.group(1)), int(m.group(2))) if m else None


# Which way a committee vote's question points. Members answer "Favorable" to the question, which is usually the
# recommendation to report the bill out ("Ought to pass", "Should H.600 be reported favorably to the House?", "Report as
# Redrafted"), but can be the opposite ("Study", "Put bill into Study", "Should the Committee be authorized to adversely
# report ...", "Ought Not to pass"). Such a vote is turned around, so "Yes" is always for the bill going forward.
AGAINST_Q = re.compile(r"\bstudy\b|advers|ought not|unfavorabl|\bnot (?:to )?pass", re.I)
FOR_Q = re.compile(r"favorabl|ought to pass|redraft|new draft|\breport|amended|affirmative|\bpass\b|\bpoll\b|orders of the day", re.I)
VOTE_ACTIONS = {"Favorable", "Favorable with Amendment", "Redraft", "Place in OD", "Adverse", "Study", "Accompanied"}


def committee_votes(session, details):
    """The committees' votes by member (states/ma/fetch.py's committee_votes(): data/ma/<session>/committee_votes.json),
    as bill -> [(day, house, committee, yes, no, [[member code, code], ...])]: one vote for each branch's members of a
    joint committee (the joint rules count each branch's members apart), turned so that "Yes" is for the bill going
    forward. Votes whose question can't be read either way are left out. Codes: N against, B reserved the right (to
    dissent later), A no vote recorded."""
    raw = load(session, "committee_votes.json", {})
    names = load(session, "committee_names.json", {})
    branch = {m["MemberCode"]: "S" if m.get("Branch") == "Senate" else "H" for m in details}
    out, seen = defaultdict(list), set()
    for got in raw.values():
        for v in got.get("v") or []:
            name = " ".join((names.get(v.get("c")) or "").split())
            if not name or not v.get("d") or v.get("a") not in VOTE_ACTIONS:
                continue
            q = v.get("q") or ""
            if AGAINST_Q.search(q):
                flip = True
            elif FOR_Q.search(q):
                flip = False
            else:  # a question that names only the bill or the committee: the recommendation says which way
                if v["a"] in ("Adverse", "Study", "Accompanied"):
                    continue
                flip = False
            per = defaultdict(lambda: {"F": [], "A": [], "R": [], "N": []})
            for g in v.get("g") or []:
                for k, codes in g.items():
                    for c in codes:
                        per[branch.get(c) or (name.startswith("Senate") and "S") or (name.startswith("House") and "H") or "?"][k].append(c)
            for h, g in per.items():
                if h not in HOUSE:
                    continue
                yes, no = (g["A"], g["F"]) if flip else (g["F"], g["A"])
                # The same member twice in one vote (or on both sides) means the record can't be read: left out.
                listed = yes + no + g["R"] + g["N"]
                if len(set(listed)) != len(listed) or not (yes or no):
                    continue
                key = (v["b"], h, v["c"], v["d"], tuple(sorted(yes)), tuple(sorted(no)))
                if key in seen:  # the same vote under an earlier draft's number and the new draft's
                    continue
                seen.add(key)
                out[v["b"]].append((v["d"], h, name, len(yes), len(no), [[c, "N"] for c in no] + [[c, "B"] for c in g["R"]] + [[c, "A"] for c in g["N"]]))
    return out


_TITLES = {}


class _OnDisk:
    """sessions(), looked up once: earlier() asks for every bill, and each call lists every bill file of every session
    (9,000 a court: minutes a build on a synced folder)."""
    got = None

    def __contains__(self, s):
        if self.got is None:
            self.got = set(sessions())
        return s in self.got


_ON_DISK = _OnDisk()


def key(title):
    return " ".join(re.findall(r"[a-z0-9]+", titled(title).lower()))


def _titles(session):
    """Normalized title -> [(bill, sponsor)] for one session's bills (refiled bills keep their titles)."""
    if session not in _TITLES:
        out = defaultdict(list)
        for d in load(session, "documents.json", []):
            if re.match(r"(?:An Act|Resolve)\b", text(d.get("Title")), re.I) or PROPOSAL.match(text(d.get("Title"))):
                out[key(d["Title"])].append((d["BillNumber"], text((d.get("PrimarySponsor") or {}).get("Name"))))
        _TITLES[session] = out
    return _TITLES[session]


def earlier(session, title, sponsor):
    """The same bill in the General Court before: the same title, and the same lead sponsor, or a title of six words or
    more that only one bill has in each session."""
    k = key(title)
    if session - 2 not in _ON_DISK or len(k.split()) < 3:
        return set()
    mine, theirs = _titles(session).get(k, []), _titles(session - 2).get(k, [])
    same = [b for b, who in theirs if who and who == sponsor]
    if same:
        return {(session - 2, same[0])}
    if len(theirs) == 1 and len(mine) == 1 and len(k.split()) >= 6:
        return {(session - 2, theirs[0][0])}
    return set()


def load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    # Bills and resolves (both become law), and the Legislature's proposed constitutional amendments; not orders, study
    # orders, reports or other resolutions.
    docs = {d["BillNumber"]: d for d in load(session, "documents.json", [])
            if (re.match(r"(?:An Act|Resolve)\b", text(d.get("Title")), re.I) or PROPOSAL.match(text(d.get("Title"))))
            and re.match(r"[HS]\d+$", d.get("BillNumber") or "")}
    hist, read_day = {}, {}
    for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
        hist[os.path.basename(f)[:-5]] = sorted(json.load(open(f)), key=lambda a: (a.get("Date") or "")[:10])
        read_day[os.path.basename(f)[:-5]] = datetime.fromtimestamp(os.path.getmtime(f), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    for acts in hist.values():
        for a in acts:
            m = re.match(r"Referred to the committee on (.+?)(?:, acting concurrently)?$", text(a.get("Action")), re.I)
            if m:
                _KNOWN.add(clean_comm(m.group(1)))
    # The session laws: every act and resolve with the bill it came from (some histories stop before the signing).
    court = P.court_of(session)
    laws = {}
    for f in glob.glob(os.path.join(P.DATA, "*", "laws_*.json")):
        # A few acts' ApprovedDate is in the future (2026-11-30 for H4716, H4721, H5685 and S3097 in a file read in
        # November 2026): the Status's own date ("Approved by the Governor, October 27, 2026") when it gives one, else
        # no later than the day the file was read.
        read_on = datetime.fromtimestamp(os.path.getmtime(f), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
        for x in json.load(open(f)):
            o = x.get("OriginBill")
            if isinstance(o, dict) and o.get("GeneralCourtNumber") == court and x.get("ApprovedDate"):
                when = datetime.strptime(x["ApprovedDate"], "%b %d %Y").strftime("%Y-%m-%d")
                if when > read_on:
                    m = re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})", x.get("Status") or "")
                    try:
                        said = datetime.strptime(m.group(1), "%B %d, %Y").strftime("%Y-%m-%d") if m else ""
                    except ValueError:
                        said = ""
                    when = said if said and said <= read_on else read_on
                laws[o["BillNumber"]] = (int(x["ChapterNumber"]), when)
    # A chapter's bill is kept whatever its title says: the document list's titles of H4649 ("An authorizing the city of
    # Somerville ...", chapter 106 of 2024), H5077 ("making appropriations for the fiscal year 2024 ...", chapter 248) and
    # H5601 of 2025-26 ("relative to the department of public works in the town of Barre", chapter 271 of 2026) lack
    # "An Act", and the filter above left three laws off the site (2026-12-03, docs/data-traps.md).
    for d in load(session, "documents.json", []):
        if d.get("BillNumber") in laws and d["BillNumber"] not in docs and re.match(r"[HS]\d+$", d["BillNumber"]):
            docs[d["BillNumber"]] = d
    rollcalls = load(session, "senate_rollcalls.json", {})
    seat_of = seats(session)
    stamp = max((os.path.getmtime(f) for f in glob.glob(os.path.join(folder(session), "bills", "*.json"))), default=0)
    fetched = datetime.fromtimestamp(stamp, ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    # Which bill each one led to: "Accompanied a new draft, see H4321" or "Accompanied H4321" (not study orders).
    # A conference committee's report is a new bill ("Reported, in part, by H4040"), which takes over. The governor's
    # amendments to a law's sections come back as bills of their own ("see H4051 for section 15"): parts of the law.
    led_to, parts = {}, {}
    for b, acts in hist.items():
        for a in acts:
            t = text(a.get("Action"))
            m = (re.match(r"Accompanied (?:a new draft, see |the new draft, see )?([HS]\d+)\b", t)
                 or re.match(r"Reported,? (?:in part,? )?by ([HS]\d+)\b", t))
            if m and "study order" not in t and m.group(1) in docs and m.group(1) != b:
                led_to[b] = m.group(1)
            m = re.search(r"returned with recommendations? of amendments?, see ([HS]\d+)", t)
            if m and m.group(1) in docs:
                parts[m.group(1)] = b
    def final(b, seen=()):
        return final(led_to[b], seen + (b,)) if b in led_to and led_to[b] not in seen else b
    group = defaultdict(list)
    for b in docs:
        if b in hist and b not in parts:
            group[final(b)].append(b)
    for b, law in parts.items():
        if final(law) in group and b not in group[final(law)]:
            group[final(law)].append(b)

    details = load(session, "member_details.json", [])
    member_names = {m["MemberCode"]: m["Name"] for m in details}

    def member(code, h="S"):
        return seat_of.get(code) or f"{h}?{member_names.get(code, code)}"

    # The House's roll calls by member (states/ma/house_votes.py), each name matched to a member of the session.
    house_calls = load(session, "house_rollcalls.json", {}).get("calls") or {}
    house_member = HV.matcher([m for m in details if m.get("Branch") == "House"])
    cvotes = committee_votes(session, details)

    recs, index = [], {}
    for p in sorted(group, key=lambda b: (b[0], int(b[1:]))):
        nums = [p] + sorted((b for b in group[p] if b != p), key=lambda b: (b[0], int(b[1:])))
        d = docs[p]
        origin = p[0]
        law = next((laws[b] for b in nums if b in laws), None)
        steps = []
        for b in reversed(nums):  # the earlier drafts' steps first, then the bill's own
            for a in hist.get(b, []):
                for h, t in decode(a.get("Action"), a.get("Branch")):
                    when = (a.get("Date") or "")[:10]
                    if t in ("SIGNED", "Signed with item vetoes") and b in laws:
                        # The governor's line on the session laws' day, the Act's own "Approved ... March 25, 2026": the
                        # history's line is the clerk's entry, a day or more off (H2258 of 2025-26, chapter 47, says
                        # March 16 at 15:17 where chapters 44-46 say March 25 at 15:17; H1024's chapter 62 of November
                        # 18 says the 19th; S23's chapter 63 is dated before its enactment). 2026-12-08, docs/data-traps.md.
                        when = laws[b][1]
                    elif when > read_day.get(b, when):
                        # A date after the history was read: "Signed by the Governor, Chapter 264 of the Acts of 2026"
                        # on 2026-11-30 for H4716 (and H4721, H5685, S3097), read in November; the session laws say
                        # October 30. The law's date for a signing, else the day the history was read.
                        when = law[1] if t == "SIGNED" and law and law[1] <= read_day[b] else read_day[b]
                    steps.append((when, h, t, text(a.get("Action")), b))
        steps.sort(key=lambda s: s[0])
        own = [s for s in steps if s[4] == p]
        texts = [s[2] for s in own]
        passed = {s[1] for s in own if s[2].startswith("PASSED")}
        last_sent = max((i for i, t in enumerate(texts) if t == "DELIVERED TO GOVERNOR"), default=-1)
        if "SIGNED" in texts or law:
            stage = 5
        elif "VETOED" in texts:
            stage = 6
        elif last_sent >= 0 and "RETURNED" not in texts[last_sent:]:
            stage = 4
        elif "ENACTED" in texts or last_sent >= 0 or (len(passed) == 2 and agreed(own)):
            stage = 3
        elif passed:
            stage = 2
        else:
            stage = None
        amendment = bool(PROPOSAL.match(text(d.get("Title"))))
        approved = sorted({s[0] for s in own if s[0] and re.match(r"Amendment (?:again )?agreed to\b", s[3], re.I)})
        if amendment:
            # Approved by the joint session of both houses is as far as the Legislature takes it (stage 3).
            stage = 3 if approved else None
        if stage is not None and stage >= 3:
            passed = {"S", "H"}
        where_h, place, committee = origin, "desk", None
        for dd, h, t, a, _ in own:
            if t.startswith("REFERRED TO"):
                where_h, place, committee = (h or where_h), "committee", t[len("REFERRED TO "):]
            elif t in ("PLACED ON FLOOR",):
                where_h, place, committee = (h or where_h), "floor", None
            elif t.startswith("PASSED"):
                place, committee = "desk", None
                where_h = "S" if h == "H" else "H"
            elif t == "SENT TO STUDY":
                place = "committee"
        if amendment and stage is None and any(re.search(r"(?:Called for consideration in|Placed on the calendar for) the joint session|^Read\b|third reading", s[3], re.I)
                                               for s in own):
            where_h, place, committee = origin, "floor", None  # before the joint session
        if stage is None:
            stage = 1 if place == "floor" else 0
        refs = [(s[1] or origin, s[2][len("REFERRED TO "):]) for s in steps if s[2].startswith("REFERRED TO")]
        proper = lambda c: re.sub(r"\b(And|Of|The|On|For|To|In)\b", lambda m: m.group(1).lower(), c.title())
        committee = proper(committee) if committee else None
        comm_list = sorted({f"{h} · {proper(c)}" for h, c in refs})
        title = amendment_title(d.get("Title")) if amendment else titled(d.get("Title"))
        topics = [P.COMMITTEE_TOPICS[w] for w in P.COMMITTEE_TOPICS if any(w.lower() in c.lower() for _, c in refs)]
        topics = list(dict.fromkeys(topics + [k for k, v in P.TOPICS.items() if k in P.TOPIC_WORDS and P.TOPIC_WORDS[k].search(title)]))
        # Constitutional amendments are the proposals, tagged here and only here.
        topics = (["const"] if amendment else []) + [t for t in topics if t != "const"]
        first = next((i for i, s in enumerate(steps) if s[2].startswith("REFERRED TO")), None)
        first_comms = []
        if first is not None:
            later = [s[2] for s in steps[first + 1:]]
            left = any(t in ("REPORTED", "PLACED ON FLOOR") or t.startswith("PASSED") for t in later) or len(nums) > 1
            first_comms.append((steps[first][1] or origin, proper(steps[first][2][len("REFERRED TO "):]), left))
        fate = ("held" if any(s[2] == "SENT TO STUDY" for s in steps) and stage <= 1 and len(nums) == 1 else
                "passed" if first_comms and first_comms[0][2] else "none")
        sponsor = text((d.get("PrimarySponsor") or {}).get("Name")) or "—"
        cos = [text(c.get("Name")) for c in d.get("Cosponsors") or [] if text(c.get("Name")) != sponsor]
        if stage == 0 and committee:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage <= 1 and place == "floor":
            desc = f"On the {HOUSE[where_h]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {HOUSE[max(s for s in passed)] if passed else 'House'}", 3: "Passed both houses",
                    4: "On the governor's desk", 5: "Signed into law", 6: "Vetoed"}[stage]
        else:
            desc = own[-1][3] if own else "Filed"
        if stage == 2 and len(passed) == 2:
            # Each branch passed its own version: the two have to agree (a concurrence, or a conference report both accept).
            conf = any(re.match(r"(?:House |Senate )?Committee o[nf] conference\b(?!.*\b(?:report|membership)\b)", s[3], re.I) for s in own)
            desc = "In conference: each house passed its own version" if conf else "Passed each house in a different version"
        if amendment and stage == 3:
            desc = "Approved by the joint session of both houses"
        elif amendment and stage == 1:
            desc = "Before the joint session of both houses"
        elif amendment and any(re.search(r"(?:reported adversely|ought not to pass).*placed on file", s[3], re.I) for s in own):
            desc = "Reported adversely by the committee and placed on file"
        last_pass = max(((s[0], s[1]) for s in own if s[2].startswith("PASSED")), default=None)
        passed_in = HOUSE.get(last_pass[1]) if stage == 2 and last_pass else None
        # Passed both houses in different versions (2026-11-29, the shared "differ"): agreed() said no, so the second
        # branch's amendment (or a concurrence "with a further amendment") waits on the other's concurrence, or on a
        # conference report both accept: "differ" is the branch that changed it last (before any conference); "conf",
        # a "Committee of conference" since.
        differ, in_conf = None, False
        if stage == 2 and not amendment and len(passed) == 2:
            cf = next((i for i, s in enumerate(own) if re.match(r"(?:House |Senate )?Committee o[nf] conference\b(?!.*\b(?:report|membership)\b)", s[3], re.I)), len(own))
            changes = [s for s in own[:cf] if s[2].startswith("PASSED") or re.search(r"concurred\b.*\bwith an?(?: still)? further\s+amendment", s[3], re.I)]
            if changes and changes[-1][1] in ("S", "H"):
                differ, in_conf = changes[-1][1], cf < len(own)
                passed_in = HOUSE[differ]
                # (The other branch refused the changes since: "House NON-concurred in the Senate amendment". It has voted;
                # what follows is a conference committee (or the changing branch receding), not its vote. H5346 of
                # 2025-26: the House refused the Senate's amendment on Nov 30, 2026, and the page still said the House
                # would vote on it next; 2026-12-06.)
                last = own.index(changes[-1])
                if any(re.search(r"\bNON-?concurred\b", x[3], re.I) for x in own[last + 1:]):
                    in_conf = True

        def dates(test, mode="last"):
            ds = sorted({s[0] for s in own if test(s[1], s[2], s[3]) and s[0]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        votes = []
        for dd, h, t, a, b in own:
            v = tally(a)
            if not v or h not in HOUSE or re.match(r"Item", a) or not re.search(r"engrossed|Enacted|concurred|accepted|passed over veto|adopted", a, re.I):
                continue
            # A vote on one of the bill's floor amendments ("Amendment #26 (Lewis) adopted -see Roll Call #51 (Yeas 33 to
            # Nays 5)", "Consolidated amendment A adopted - 158 YEAS") isn't one on the bill; it read "Senate vote, 33-5",
            # and a legislator's "voted yes" on the bill (2026-12-10). A rewrite of the whole bill adopted stays out too.
            if re.search(r"\bamendments?\b.*\badopted\b", a, re.I) and not re.search(r"engrossed|Enacted|concurred|accepted|passed over veto", a, re.I):
                continue
            rc = re.search(r"Roll Call #(\d+)", a)
            names = []
            if h == "S" and rc and rc.group(1) in rollcalls:
                r = rollcalls[rc.group(1)]
                names = [[member(c), "N"] for c in r.get("Nays") or []] + [[member(c), "A"] for c in r.get("Absent") or []]
            # "(See YEA and NAY No. 117)", "(See YEA and NAY, No. 127)", "(See YEA and NAY in Supplement, No. 25)".
            yn = re.search(r"YEA and NAY\b[^()]{0,20}?No\.?\s*(\d+)", a, re.I)
            if h == "H" and yn and yn.group(1) in house_calls:
                # The same roll call: on the line's day, with its tally or on this bill. The roll call's own totals win
                # where the line's differ (H5151 of 2025-26's "121 YEAS" for the roll call's 129; S3106's 139 for 149).
                r = house_calls[yn.group(1)]
                if not r.get("bad") and r["date"] == dd and ((r["yeas"], r["nays"]) == v or r["bill"] in nums):
                    v = (r["yeas"], r["nays"])
                    code = {"N": "N", "X": "A", "P": "B"}  # not voting, present: "P" answers neither yea nor nay
                    names = [[member(c, "H") if c else f"H?{n}", code[x]] for n, x in r["votes"] if x in code
                             for c in [house_member(n)]]
            votes.append([h, "F", None, dd, v[0], v[1], names])
        # The committees' votes on this bill and its earlier drafts (a vote is filed under the bill it was taken on); an
        # earlier draft's says whose it is (vote[9], states/twins.py's of_bill(): "H4010: Approved by the Senate Committee
        # on Ways and Means", H4227 of 2025-26's new draft; 2026-12-08).
        for b in nums:
            for dd, h, name, yes, no, names in cvotes.get(b, []):
                v = [h, "C", name, dd, yes, no, [[member(c, h), x] for c, x in names]]
                votes.append(v if b == p else of_bill(v, b))
        chap = law[0] if law else next((re.search(r"Chapter (\d+)", s[3]).group(1) for s in own if s[2] == "SIGNED" and re.search(r"Chapter (\d+)", s[3])), None)
        action_dates = [s[0] for s in steps if s[0]]
        vers = [{"p": b, "sponsor": text((docs[b].get("PrimarySponsor") or {}).get("Name")) or "—", "district": 0,
                 "cosponsors": cos if b == p else [], "primes": 1, "cosp": len(cos) if b == p else 0,
                 "statusDesc": desc if b == p else f"Rewritten as {p}",
                 "committee": committee if b == p and place == "committee" and stage in (0, 2) else None,
                 "actions": [[s[0], s[2]] for s in steps if s[4] == b]} for b in nums]
        prev = earlier(session, d.get("Title") if amendment else title, sponsor)
        # A proposal the last General Court approved, taken up again: "See H 86 of the 2019".
        for s in own:
            m = re.search(r"\bSee ([HS])\.? ?(\d+) of the (\d{4})", s[3])
            if amendment and m:
                prev.add((int(m.group(3)), m.group(1) + m.group(2)))
        rec = {
            "nums": nums, "base": nums, "prev": prev,
            "title": title, "summary": "", "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bappropriations?\b|\bbudget\b", title, re.I)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": passed_in, "differ": differ, "conf": in_conf, "chapter": int(chap) if chap and stage == 5 else None,
            "veto": None, "memo": "", "vetoMemo": None,
            "simText": title,
            "comm": committee if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(cos),
            "keyDates": [
                dates(lambda h, t, a: t in ("REPORTED", "PLACED ON FLOOR"), "first"),
                ";".join(approved) if amendment else dates(lambda h, t, a: t == "PASSED SENATE", "all"),
                ";".join(approved) if amendment else dates(lambda h, t, a: t == "PASSED HOUSE", "all"),
                "",
                dates(lambda h, t, a: t == "DELIVERED TO GOVERNOR"),
                law[1] if law else dates(lambda h, t, a: t == "SIGNED"),
                dates(lambda h, t, a: t == "VETOED"),
            ],
            "votes": votes, "firstComms": first_comms, "vers": vers,
        }
        for b in nums:
            index[b] = len(recs)
        recs.append(rec)
    recs, index = twins(session, recs, index, docs)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical bills as one record (2026-12-02, the owner: as Wisconsin's and Illinois's, states/twins.py's
# same_words()). Members often file the same bill in both branches (a representative and a senator, each with their own
# co-sponsors), and the API names no companion (no field; the docket's "similar matters" aren't in it). When a joint
# committee reports one of the two, the other usually "Accompanied" it and is already part of its record above (as are
# the committees' new drafts, which are redrafts, not twins); what's left are pairs still apart, mostly both sent to
# study or still in committee. A pair is one House and one Senate bill whose titles are the same (spacing, case and
# punctuation aside) and the only two documents of the court that are, introduced within 60 days of each other
# (TW.same_words()), and (`same`) whose texts as filed are the same in full, punctuation, case and spacing aside: the
# hashes of their whole texts that states/ma/billtext.py keeps beside their sections (leads.json's "full", from the
# document record's DocumentText) are equal, or, for bills read before it kept them, the kept sections are the same and
# show the whole text (`whole()`). The kept sections are cut short (a bill's first 40 sections, a few paragraphs of each,
# 1,000 characters a paragraph) and leave out each amending or inserting section's instruction ("Section 20 of chapter 90
# ... is hereby amended by striking out ..."), so a pair is never joined on them alone otherwise: such a pair waits until
# billtext.py has read both bills again for their hashes (the possible twins, after every unread bill), then joins on its
# own. A same-title pair whose texts differ by a word or a number is left apart (in 2025-26, 358 of the 911 same-title
# pairs; about half differ in a few words, H2664 / S1736 "a" and "int", the others in substance: H527 / S431 "shall" for
# "may"), and so is a bill whose text isn't read yet (the download reads the current court's first, then the last
# one's). Then choose()'s rules: never two that reached the governor with different results, nor two laws whose words
# differ.
def _body(sections):
    words = re.findall(r"[a-z0-9]+", " ".join(p for s in sections for p in (s.get("paras") or []) + (s.get("added") or [])).lower())
    return " ".join(words) if len(words) >= 20 else None


def whole(sections):
    """Whether billtext.py's kept sections are the whole text: fewer than 40 sections (compact()'s limit), none with an
    instruction (an amending, inserting or repealing section's instruction isn't kept: only sections with none, "new"
    None, keep all their words), fewer paragraphs than compact() keeps and each shorter than its 1,000 characters."""
    return len(sections) < 40 and all(
        s.get("new") is None and not s.get("repeal") and not s.get("added") and len(s.get("paras") or []) < (16 if k < 4 else 6)
        and all(len(p) < 1000 for p in s.get("paras") or []) for k, s in enumerate(sections))


def same_text(x, y):
    """Two bills' leads.json entries: their texts the same in full (see above)."""
    if x.get("full") and y.get("full"):
        return x["full"] == y["full"]
    b = _body(x.get("sections") or [])
    return bool(b) and b == _body(y.get("sections") or []) and whole(x.get("sections") or []) and whole(y.get("sections") or [])


def twins(session, recs, index, docs):
    from states import twins as TW
    leads = load(session, "leads.json", {})
    body = {b: _body(v.get("sections") or []) for b, v in leads.items()}
    norm = lambda t: re.sub(r"[^a-z0-9]", "", text(t).lower())
    count = defaultdict(int)
    for d in docs.values():
        count[norm(d.get("Title"))] += 1
    texts = {r["nums"][0]: docs[r["nums"][0]].get("Title") for r in recs if len(r["nums"]) == 1
             and count[norm(docs[r["nums"][0]].get("Title"))] == 2 and body.get(r["nums"][0])}
    return TW.same_words("ma", session, recs, index, texts, check=lambda h, s: same_text(leads[h], leads[s]))


def videos(session):
    """Recordings of past hearings: the hearings fetch.py's hearing_videos() found a recording on (data/ma/hearings.json's
    "v", from 2026-12-03 on), linked to the hearing's own page, which plays it: bill -> [["2026-05-11", "Joint Aging and
    Independence", "https://malegislature.gov/Events/Hearings/Detail/5686"], ...]."""
    try:
        have = json.load(open(os.path.join(P.DATA, "hearings.json"))).get("hearings") or {}
    except (OSError, ValueError):
        return {}
    today = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    out = {}
    for k, v in have.items():
        day = (v.get("d") or "")[:10]
        if not v.get("v") or not v.get("gc") or 1637 + 2 * int(v["gc"]) != session or not day or day >= today:
            continue
        for b in v.get("b") or []:
            e = [day, v["n"], f"https://malegislature.gov/Events/Hearings/Detail/{k}"]
            if e not in out.setdefault(b, []):
                out[b].append(e)
    return {k: sorted(v) for k, v in out.items() if v}


def agendas(session):
    """The saved agendas' meetings from today on (local time): a meeting already held drops out at the next build, not
    only when the next download rewrites the file."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    out = {}
    for k, meets in _agendas_file(session).items():
        keep = [e for e in meets if (e[1] or "")[:10] >= today]
        if keep:
            out[k] = keep
    return out


def _agendas_file(session):
    """Bills on upcoming committee hearings (states/ma/fetch.py's hearings(): data/ma/<session>/agendas.json)."""
    return load(session, "agendas.json", {})


_PARTIES = {}


def parties(session, recs):
    """Party for each sponsor, from the members' records (states/ma/contacts.py)."""
    out = {}
    for m in load(session, "member_details.json", []):
        h = "S" if m.get("Branch") == "Senate" else "H"
        if (m.get("Party") or "")[:1] in ("D", "R"):
            out[(h, m["Name"])] = m["Party"][:1]
    return out


def seats(session):
    """Member code -> seat id ("S:7", "H:24"), from data/ma/contacts_<session>.json (states/ma/contacts.py)."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    if not os.path.exists(path):
        return {}
    return {p["id"]: sid for sid, p in json.load(open(path))["people"].items() if p.get("id")}

"""Wisconsin's bills (downloaded by states/wi/fetch.py from docs.legis.wisconsin.gov) in the shape build_data.py reads.
Assembly and Senate bills of each two-year session, and the joint resolutions proposing constitutional amendments
(AJR/SJR whose relating clause ends "(first consideration)" or "(second consideration)"); other resolutions are left out;
special sessions' bills are shown with the biennium's (specials()). An amendment must pass two successive Legislatures by a majority of each house, then go to the
voters (Wisconsin Constitution, Art. XII, Sec. 1); it never goes to the governor. A joint resolution is "adopted" in the
first house ("Read a third time and adopted, Ayes 54, Noes 44") and "concurred in" by the second.

Each bill's history line has its date, house and action: "Read first time and referred to committee on X", "Report
passage recommended by committee on X, Ayes 4, Noes 2", "Placed on calendar 2-13-2024", "Read a third time and passed,
Ayes 53, Noes 45" (the first house), "Read a third time and concurred in" (the second), "Assembly Amendment 1 concurred
in" (the first house agreeing to the second's change), "Report correctly enrolled", "Presented to the Governor on
3-21-2024", "Report approved by the Governor on 3-29-2024. 2023 Wisconsin Act 123" or "... with partial veto", "Report
vetoed by the Governor". Bills still pending in the spring of the second year "Failed to pass pursuant to Senate Joint
Resolution 1". "What it does" is the Legislative Reference Bureau's analysis. Floor votes are member by member.
"""
import glob, json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo

from states import letters as L
from states.wi import profile as P
from states.undated import settle
from states.named_day import named_day
from states.lead_first import lead_first, does

# The LRB's sentences about the bill ("This bill ...", "Under the substitute amendment, ..."); "the act" in an analysis
# is an earlier law ("2011 Wisconsin Act 10").
LRB_DOES = does("bill", "resolution", "joint resolution", "substitute amendment", "proposed constitutional amendment",
                "constitutional amendment", "proposal")
from states import floorcal
from states import special as SP

HOUSE = {"S": "Senate", "A": "Assembly"}
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
_PARTIES = {}


def folder(session):
    return os.path.join(P.DATA, f"{session}-{session.code}" if SP.is_special(session) else str(session))


def specials(session):
    """The biennium's special sessions downloaded (fetch.py's specials(): "2025-my6")."""
    out = []
    for f in glob.glob(os.path.join(P.DATA, f"{session}-*", "special.json")):
        m = json.load(open(f))
        if glob.glob(os.path.join(os.path.dirname(f), "bills", "*.json")):
            out.append(SP.Special(session, m["k"], m["code"]))
    return sorted(out, key=lambda s: s.k)


def sessions():
    """Past sessions with their bills; the current (or a next) session from its first bill."""
    return sorted(int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
                  if len(glob.glob(os.path.join(f, "bills", "*.json"))) > (0 if int(os.path.basename(f)) >= CURRENT else 1000))


def text(x):
    return re.sub(r"\s+", " ", x or "").strip()


def load(session, name, default):
    try:
        return json.load(open(os.path.join(folder(session), name)))
    except (OSError, ValueError):
        return default


def committee(a):
    m = re.search(r"\b(?:joint )?(?:survey )?committee on (.+?)(?:,\s*Ayes.*|\s+pursuant.*)?$", a, re.I)
    return re.sub(r"^(?:Assembly|Senate)\s+", "", m.group(1)).strip() if m else None


def decode(h):
    """One history line -> (house, shared wording)."""
    a, house = text(h.get("action")), {"Assembly": "A", "Senate": "S"}.get(h.get("house"), "")
    low = a.lower()
    if re.search(r"referred to (?:joint )?committee on", low) and not low.startswith("report"):
        return house, f"REFERRED TO {committee(a).upper()}" if committee(a) else a
    if re.match(r"report (?:passage|concurrence|introduction)(?: as amended)? recommended", low):
        return house, "REPORTED"
    if re.match(r"report (?:rejection|nonconcurrence|indefinite postponement) recommended", low):
        return house, "Committee recommended it fail"
    if re.match(r"placed on calendar|available for scheduling|read a second time", low):
        return house, "PLACED ON FLOOR"
    if re.match(r"read a third time and (?:passed|concurred in|adopted)|(?:concurred in as amended|adopted|passed), ayes", low):
        return house, f"PASSED {HOUSE.get(house, 'ASSEMBLY').upper()}"
    # (Not "Assembly Substitute Amendment 1 nonconcurred in", a refusal: SB 179 of 2025-26 read as concurred.)
    if re.match(r"(?:assembly|senate) (?:substitute )?amendment .*(?<!non)concurred in", low):
        return house, "CONCURRED"
    if re.match(r"report correctly enrolled", low):
        return house, "ENROLLED"
    if re.match(r"presented to the governor", low):
        return "G", "DELIVERED TO GOVERNOR"
    if re.match(r"report approved by the governor", low):
        return "G", "SIGNED"
    if re.match(r"report vetoed by the governor", low):
        return "G", "VETOED"
    if re.search(r"failed to (?:pass|adopt|concur in) pursuant to", low):
        return house, "Died at the end of the session"
    if re.match(r"(?:failed|refused) to (?:pass|adopt|concur)|indefinitely postponed", low):
        return house, "FAILED" if "ayes" in low else a
    return house or "G", a


def tally(a):
    m = re.search(r"Ayes (\d+), Noes (\d+)", a)
    return (int(m.group(1)), int(m.group(2))) if m else None


CONSIDERATION = re.compile(r"\s*\((first|second) consideration\)", re.I)


def is_amendment(b):
    return bool(re.match(r"[AS]JR\d+$", b.get("number") or "")) and bool(CONSIDERATION.search(text(b.get("relating"))))


_RELATING = {}


def _amendments(session):
    """Relating clause without "(first consideration)" -> [(number, stage reached)] for a session's amendments."""
    if session not in _RELATING:
        out = {}
        for f in glob.glob(os.path.join(folder(session), "bills", "?JR*.json")):
            b = json.load(open(f))
            if is_amendment(b):
                out.setdefault(CONSIDERATION.sub("", text(b.get("relating"))).lower().rstrip(". "), []).append(b["number"])
        _RELATING[session] = out
    return _RELATING[session]


_BILLS = {}


def _bills(session):
    """Relating clause -> [(bill, first author's name)] for a session's bills."""
    if session not in _BILLS:
        out = {}
        for f in glob.glob(os.path.join(folder(session), "bills", "[AS]B*.json")):
            b = json.load(open(f))
            a = (b.get("authors") or [{}])[0]
            out.setdefault(text(b.get("relating")).lower().rstrip(". "), []).append((b["number"], text(a.get("name")).lower()))
        _BILLS[session] = out
    return _BILLS[session]


def earlier(session, b):
    """The same measure in the Legislature before. A second-consideration amendment: the joint resolution with the same
    relating clause. A bill: the same relating clause and the same first author, or a clause of six words or more that only
    one bill has in each session."""
    if is_amendment(b):
        old = _amendments(session - 2).get(CONSIDERATION.sub("", text(b.get("relating"))).lower().rstrip(". "), [])
        return {(session - 2, old[0])} if len(old) == 1 else set()
    if not os.path.isdir(os.path.join(folder(session - 2), "bills")):
        return set()
    k = text(b.get("relating")).lower().rstrip(". ")
    who = text((b.get("authors") or [{}])[0].get("name")).lower()  # by name: member ids change each session
    old = _bills(session - 2).get(k, [])
    same = [n for n, a in old if a and a == who]
    if same:
        return {(session - 2, same[0])}
    if len(old) == 1 and len(_bills(session).get(k, [])) == 1 and len(k.split()) >= 6:
        return {(session - 2, old[0][0])}
    return set()


def members_index(session):
    """Roll-call names -> seat ids: Assembly "ALLEN" / "JACOBSON, B"; Senate names in capitals cut to 14 characters."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    people = json.load(open(path))["people"] if os.path.exists(path) else {}
    out = {}
    for sid, p in people.items():
        h = sid[0]
        last = p["name"].split()[-1].upper() if not re.search(r"\b(Jr|Sr|II|III)\.?$", p["name"]) else p["name"].split()[-2].rstrip(",").upper()
        first = p["name"][:1].upper()
        two = " ".join(re.sub(r",?\s+(?:Jr|Sr|II|III)\.?$", "", p["name"]).split()[-2:]).upper()  # "MOORE OMOKUNDE"
        for k in {(h, last), (h, last[:14]), (h, two), (h, two[:14])}:  # (the same key when the name is short)
            out.setdefault(k, set()).add(sid)
        out[(h, f"{last}, {first}")] = {sid}
    return {k: next(iter(v)) for k, v in out.items() if len(v) == 1}


BILL_NAME = {"AB": "Assembly Bill", "SB": "Senate Bill", "AJR": "Assembly Joint Resolution", "SJR": "Senate Joint Resolution"}
TITLE_HOUSE = {"Senator": "S", "Representative": "A"}


def names(s):
    """'Representative Gustafson; Representatives VanderMeer, Spiros and Tusler.' -> [{"title", "name"}, ...] (as
    fetch.py's names())."""
    out = []
    for part in s.rstrip(". ").split(";"):
        m = re.match(r"(Senators?|Representatives?)\s+(.*)", part.strip())
        if m:
            out += [{"title": re.sub(r"s$", "", m.group(1)), "name": n.strip()}
                    for n in re.split(r",\s*|\s+and\s+", m.group(2)) if n.strip()]
    return out


def motions(paras):
    """A committee record's motions with their votes, read from its paragraphs: [(meeting day, {"motion", "ayes",
    "noes", ...})]. A motion is "Moved by Representative X, seconded by ... that ..." or, at an executive session held by
    paper ballot (most of the Senate's), "Moved that Senate Bill 124 be recommended for passage as amended." (fetch.py's
    parse_rocp() read only the first kind before 2026-11-22, so this reads the paragraphs it saves.)"""
    out, day, mo = [], "", None
    for p in paras:
        m = re.match(r"([A-Z][a-z]+ \d{1,2}, \d{4})\s+\S", p)
        if m:
            try:
                day = datetime.strptime(m.group(1), "%B %d, %Y").date().isoformat()
            except ValueError:
                day = ""
            mo = None
            continue
        if p.startswith("Moved "):
            mo = {"motion": p}
            out.append((day, mo))
            continue
        m = re.match(r"(Ayes|Noes|Absent|Excused|Not Voting):\s*\((\d+)\)\s*(.*)", p)
        if m and mo is not None:
            mo[m.group(1).lower()] = names(m.group(3))
            continue
        if mo is not None and re.match(r"[A-Z][A-Z0-9 ,.'()-]{3,}.*\bAyes \d+", p):
            mo = None
    return [(d, x) for d, x in out if d]


def veto_message(session, p):
    """The governor's veto message (vetoes/<AB1>.txt, fetch.py's pdftotext -layout of the two-column letter) ->
    {year, signer, text}, or None (none saved, or a scan with no text). The letter from "To the Honorable Members of the
    Assembly:" to "Respectfully submitted"; a long one (a budget's partial vetoes) cut after its first paragraphs."""
    try:
        raw = open(os.path.join(folder(session), "vetoes", f"{p}.txt"), encoding="utf-8").read()
    except OSError:
        return None
    if not raw.strip():
        return scanned_message(session, p)
    lines = [x for page in raw.split("\f") for x in L.columns(page)]
    start = next((i for i, (_, t) in enumerate(lines) if re.match(r"To the Honorable Members of the", t)), None)
    if start is None:
        return None
    end = next((i for i, (_, t) in enumerate(lines) if i > start and re.match(r"Respectfully submitted", t)), len(lines))
    day = next((t for _, t in lines[:start + 1] if re.fullmatch(r"[A-Z][a-z]+ \d{1,2}, \d{4}", t)), "")
    try:
        iso = datetime.strptime(day, "%B %d, %Y").date().isoformat()
    except ValueError:
        iso = f"{session + 1}-01-01"
    # (Page headers of a long message: "GOVERNOR'S VETO MESSAGE", page numbers.)
    body = [(i, t) for i, t in lines[start + 1:end]
            if not re.fullmatch(r"GOVERNOR.S (?:PARTIAL )?VETO MESSAGE|-?\s*\d+\s*-?", t)]
    text_ = L.cut(L.paragraphs(body, blanks=False))
    return {"year": int(iso[:4]), "signer": P.governor_on(iso), "text": text_} if text_ else None


def scanned_message(session, p):
    """A veto message that's a scan (an empty vetoes/<SB145>.txt), read by OCR into vetoes/<SB145>.json (fetch.py,
    states/letters.py's scanned()) -> {year, signer, text, ocr, url}: the letter from "To the Honorable Members of the
    ..." to "Respectfully submitted", or None."""
    try:
        with open(os.path.join(folder(session), "vetoes", f"{p}.json"), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        return None
    raw = got.get("raw") or ""
    day = re.search(r"\b(January|February|March|April|May|June|July|August|September|October|November|December) (\d{1,2}), (\d{4})", raw)
    try:
        iso = datetime.strptime(" ".join(day.groups()), "%B %d %Y").date().isoformat() if day else f"{session + 1}-01-01"
    except ValueError:
        iso = f"{session + 1}-01-01"
    # (Page headings of a long message: "GOVERNOR'S PARTIAL VETO MESSAGE", page numbers.)
    raw = re.sub(r"(?m)^\s*GOVERNOR.S (?:PARTIAL )?VETO MESSAGE\s*$", "", raw)
    # (OCR runs the salutation into the first sentence, and the closing into the last paragraph: SB 145 of 2023.)
    raw = re.sub(r"(?im)^(To the Honorable Members of the [^\n]{0,80}:)[ \t]*\n", r"\1\n\n", raw)
    raw = re.sub(r"(?im)\n(Respectfully submitted)", r"\n\n\1", raw)
    raw = re.sub(r"\bI\](?= [a-z])", "I", raw)
    paras = L.ocr_letter(raw, P.governor_on(iso), end=r"^Respectfully submitted")
    text_ = L.cut(paras)
    if len(text_) < 150:
        return None
    return {"year": int(iso[:4]), "signer": P.governor_on(iso), "text": text_, "ocr": bool(got.get("ocr")), "url": got["url"]}


def committee_votes(session, b, seat, comm_names):
    """Committee votes member by member, from the Records of Committee Proceedings fetch.py saves (rocp/<id>.json):
    each motion on the bill itself ("... that Assembly Bill 1 be recommended for passage as amended"; amendments and
    budget papers left out), passed or failed ("WITHOUT RECOMMENDATION, Ayes 4, Noes 12"). A joint committee's vote
    (Finance) is one vote a house, each with its own members' ayes and noes."""
    m = re.match(r"([A-Z]+)(\d+)$", b["number"])
    own = re.compile(rf"\bthat {BILL_NAME[m.group(1)]} {int(m.group(2))} be recommended for", re.I)
    out = []
    for path in b.get("rocps") or []:
        r = load(session, os.path.join("rocp", path.rsplit("/", 1)[-1] + ".json"), None)
        if not r:
            continue
        head = next((x for x in r.get("paragraphs", [])[:4] if re.match(r"(?:Joint )?(?:Survey )?Committee\b", x)), "")
        name = re.sub(r"^(?:Joint )?(?:Survey )?Committee (?:on )?", "", head).strip()
        # The committee's name now (the record's address: ".../senate/utilities_technology_and_tourism/1917326"), else as
        # the record's heading gives it ("Utilities and Tourism", the name it had then).
        keys = [re.sub(r"[^a-z]", "", x.lower().replace("and", "")) for x in (path.rstrip("/").split("/")[-2], name)]
        name = next((comm_names[k] for k in keys if k in comm_names), name)
        for day, mo in motions(r.get("paragraphs") or []):
            if "ayes" not in mo or not own.search(mo.get("motion", "")):
                continue
            per = {}
            for key, code in (("ayes", "Y"), ("noes", "N"), ("absent", "A"), ("excused", "E"), ("not voting", "A")):
                for who in mo.get(key) or []:
                    h = TITLE_HOUSE.get(who.get("title"))
                    if not h:
                        continue
                    n = who["name"]
                    i = re.match(r"([A-Z])\. (.+)$", n)
                    k = f"{i.group(2).upper()}, {i.group(1)}" if i else n.upper()
                    sid = seat.get((h, k)) or seat.get((h, k[:14])) or f"{h}?{n}"
                    per.setdefault(h, []).append((sid, code))
            # A motion to recommend it that failed: the committee didn't recommend it, and the bill goes on all the same
            # ("Report concurrence by Committee on Universities ..., Ayes 2, Noes 3", then "Available for scheduling": AB 486
            # of 2025, whose "Voted down in the ... Committee · 2-3" sat beside a road showing it through committee).
            # (A joint committee's motion fails or carries as a whole, not house by house.)
            allm = [c for marks in per.values() for _, c in marks]
            failed = re.search(r"be recommended for (?:passage|concurrence)", mo.get("motion", ""), re.I) and allm.count("Y") <= allm.count("N")
            for h, marks in sorted(per.items()):
                y, n = sum(1 for _, c in marks if c == "Y"), sum(1 for _, c in marks if c == "N")
                out.append([h, "C", name or None, day, y, n, [[sid, c] for sid, c in marks if c != "Y"]]
                           + (["F", "The {c} voted not to recommend it"] if failed
                              else ["P"] if y <= n and allm.count("Y") > allm.count("N") else []))
    return out


def load_session(session):
    """A biennium's bills, its special sessions' with them (states/special.py); texts_<session>.json holds both's."""
    out = SP.together(_load_session, session, specials(session), _PARTIES)
    json.dump({SP.number(p, k) if k else p: t for k, texts in TEXTS[int(session)] for p, t in texts.items()},
              open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    return out


TEXTS = {}  # biennium -> [(a session's place, 0 the regular one, its "What it does")], as _load_session() reads them


def _load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    people = json.load(open(path))["people"] if os.path.exists(path) else {}
    by_id = {str(p.get("id")): (sid, p) for sid, p in people.items() if p.get("id")}
    seat = members_index(session)
    members = {str(m.get("id")): m for m in load(int(session), "members.json", [])}
    contacts = json.load(open(path)) if os.path.exists(path) else {}
    comm_names = {re.sub(r"[^a-z]", "", c["name"].lower().replace("and", "")): c["name"]
                  for part in ("senateCommittees", "assemblyCommittees") for c in (contacts.get(part) or {}).values() if c.get("name")}
    parties = _PARTIES.setdefault(session, {})

    def person(a, h):
        hit = by_id.get(str(a.get("id")))
        m = members.get(str(a.get("id"))) or {}
        name = hit[1]["name"] if hit else m.get("fullName") or text(a.get("name"))
        party = (m.get("party") or (hit[1].get("party") if hit else "") or "")[:1]
        if party:
            parties[(h, name)] = party
        return name

    files = glob.glob(os.path.join(folder(session), "bills", "*.json"))
    clauses = {}
    fetched = datetime.fromtimestamp(max(os.path.getmtime(f) for f in files), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    texts, recs, index = {}, [], {}
    for f in sorted(files, key=lambda f: (os.path.basename(f)[0], int(re.sub(r"\D", "", os.path.basename(f)) or 0))):
        b = json.load(open(f))
        p = b["number"]
        amend = is_amendment(b)
        if p[:2] not in ("AB", "SB") and not amend:
            continue
        origin = p[0]
        steps = [(h.get("date") or "",) + decode(h) + (text(h.get("action")), h) for h in b.get("history") or []]
        # The governor's day, not the journal's (2026-12-06): "Report approved by the Governor on 12-9-2025" is a line
        # dated 12-10-2025 (AB 271 of 2025-26; 148 of 343 governor lines of 2025-26 named another day).
        steps = [(named_day(s[3], s[0]) if s[1] == "G" and s[2] in ("DELIVERED TO GOVERNOR", "SIGNED", "VETOED") else s[0],) + s[1:]
                 for s in steps]
        # By day, the page's order kept within a day (2026-12-01): a few pages list a line a day or more after a later
        # one ("Public hearing held" 5-2-2023 after a coauthor added 6-8-2023, AB 11 of 2023-24; Senate lines
        # "Report without recommendation" 3-27-2025 before "Placed on calendar" 3-26, SB 46 of 2025-26).
        day = ""
        for i, s in enumerate(steps):
            day = s[0] or day
            steps[i] = (day, i) + s
        steps = [s[2:] for s in sorted(steps)]
        # "Report approved by the Governor with partial veto": a law with parts vetoed (the page's partlyVetoed()).
        partial = any(re.search(r"partial veto", s[3], re.I) for s in steps)
        if partial:
            steps.append(("", "G", "Signed with item vetoes", "", {}))
        passed = set()
        for s in steps:
            if s[2].startswith("PASSED"):
                passed.add(s[1])
        texts_ = [s[2] for s in steps]
        act = next((re.search(r"Wisconsin Act (\d+)", s[3]).group(1) for s in steps if re.search(r"Wisconsin Act \d+", s[3])), None)
        if amend:
            # Passed both houses: the second house concurred in the same text, or the first agreed to its changes.
            last = max((i for i, s in enumerate(steps) if s[2].startswith("PASSED") and s[1] != origin), default=None)
            agreed = last is not None and (not re.search(r"as amended", steps[last][3], re.I)
                                           or any(s[2] == "CONCURRED" and s[1] == origin for s in steps[last + 1:]))
            stage = 3 if "ENROLLED" in texts_ or (len(passed) == 2 and agreed) else 2 if passed else None
        elif "VETOED" in texts_:
            stage = 6
        elif "SIGNED" in texts_:
            stage = 5
        elif "DELIVERED TO GOVERNOR" in texts_:
            stage = 4
        elif "ENROLLED" in texts_:
            stage = 3
        elif passed:
            stage = 2
        else:
            stage = None
        if stage is not None and stage >= 3:
            passed = {"S", "A"}
        where_h, place, comm = origin, "desk", None
        for d, h, t, a, _ in steps:
            if t.startswith("REFERRED TO"):
                where_h, place, comm = (h if h in HOUSE else where_h), "committee", t[len("REFERRED TO "):]
            elif t in ("REPORTED", "PLACED ON FLOOR"):
                where_h, place, comm = (h if h in HOUSE else where_h), "floor", None
            elif t.startswith("PASSED"):
                place, comm = "desk", None
                where_h = "S" if h == "A" else "A"
        if stage is None:
            stage = 1 if place == "floor" else 0
        # Passed both houses in different versions (2026-11-29, the shared "differ"): the second house concurred in it as
        # amended (the first house's "Received from Assembly amended and concurred in as amended, Assembly Amendment 1
        # adopted") and the first hasn't concurred in those amendments ("Assembly Amendment 1 concurred in", then
        # enrollment: stage 3; "nonconcurred in" when it refused): "differ" is that house; "conf", a committee of
        # conference since (rare in Wisconsin).
        differ, in_conf = None, False
        if stage == 2 and not amend and passed >= {"S", "A"}:
            # (Or its own passage line says so when the first house's message line is missing: "Read a third time and
            # concurred in as amended", SB 134 of 2023-24.)
            second = [s_ for s_ in steps if s_[2].startswith("PASSED") and s_[1] != origin]
            if second and re.search(r"concurred in as amended", second[-1][3], re.I):
                differ = second[-1][1]
            for d_, h_, t_, a_, _ in steps:
                m = re.match(r"Received from (Assembly|Senate) amended and concurred in as amended", a_)
                if m:
                    differ, in_conf = m.group(1)[0], False
                elif differ and t_ == "CONCURRED" and h_ != differ:
                    differ = None
                elif differ and re.search(r"committee of conference|conference committee", a_, re.I):
                    in_conf = True
        proper = lambda c: re.sub(r"\b(And|Of|The|On|For|To|In)\b", lambda m: m.group(1).lower(), c.title()).replace("Ai", "AI")
        comm = proper(comm) if comm else None
        refs = [(s[1] if s[1] in HOUSE else origin, proper(s[2][len("REFERRED TO "):])) for s in steps if s[2].startswith("REFERRED TO")]
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        relating = re.sub(r"\s*\((?:FE|FE\))\)?$", "", text(b.get("relating"))).rstrip(". ")  # "(FE)": has a fiscal estimate
        title = relating[:1].upper() + relating[1:] if relating else text(b.get("title"))
        if amend:
            title = "Constitutional amendment: " + relating  # keeps "(first consideration)": page's amendmentFinal reads it
        topics = list(dict.fromkeys((["const"] if amend else []) + [v for k, v in P.COMMITTEE_TOPICS.items() if any(k.lower() in c.lower() for _, c in refs)] +
                                    [k for k in P.TOPIC_WORDS if P.TOPIC_WORDS[k].search(title)]))
        first = next((i for i, s in enumerate(steps) if s[2].startswith("REFERRED TO")), None)
        left = first is not None and any(t in ("REPORTED",) or t.startswith("PASSED") for _, _, t, _, _ in steps[first + 1:])
        fate = "passed" if left else "defeated" if "Committee recommended it fail" in texts_ else "none"
        names = [person(a, origin) for a in b.get("authors") or []]
        other = "S" if origin == "A" else "A"
        cos = names[1:] + [person(a, other) for a in b.get("cosponsors") or []]
        sponsor = names[0] if names else (re.sub(r"^Introduced by\s+", "", text(b.get("by"))).split(",")[0] or "—")
        analysis = [t for kind, t in b.get("analysis") or [] if kind == "text" and text(t)]
        if analysis:
            # What the bill does first: a third of the analyses open with current law ("Under current law, ... This bill
            # ..."); the background follows, word for word (states/lead_first.py).
            texts[p] = {"statement": "\n".join(lead_first([text(t) for t in analysis[:6]], LRB_DOES)),
                        "label": "From the Legislative Reference Bureau's analysis."}
        if stage == 0 and comm:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage <= 1 and place == "floor":
            desc = f"On the {HOUSE[where_h]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {HOUSE[origin] if origin in passed else HOUSE[other]}", 3: "Passed both houses",
                    4: "On the governor's desk", 5: "Signed into law", 6: "Vetoed"}[stage]
        else:
            desc = steps[-1][3] if steps else "Introduced"

        def dates(test, mode="last"):
            ds = sorted({s[0] for s in steps if test(s[1], s[2]) and s[0]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        votes = []
        for d, h, t, a, raw in steps:
            if h not in HOUSE or not (t.startswith("PASSED") or t in ("CONCURRED", "FAILED")) or not tally(a):
                continue
            names_, totals = [], None
            for vid in raw.get("votes") or []:
                v = load(session, os.path.join("votes", f"{vid}.json"), {})
                if v.get("totals"):
                    t = v["totals"]
                    totals = (t.get("Y", t.get("yes", 0)), t.get("N", t.get("no", 0)))
                for m in v.get("members") or []:
                    if m.get("vote") == "Y":
                        continue
                    n = text(m.get("name")).upper()
                    names_.append([seat.get((h, n)) or seat.get((h, n[:14])) or f"{h}?{n.title()}", "N" if m.get("vote") == "N" else "A"])
            # The roll call's own totals over the history line's (SB 541 of 2023: "Noes 8", nine noes by name).
            votes.append([h, "F", None, d] + list(totals or tally(a)) + [names_])
        votes = sorted(committee_votes(session, b, seat, comm_names) + votes, key=lambda v: v[3])
        vmemo = veto_message(session, p) if stage == 6 or (stage == 5 and partial) else None
        if vmemo and stage == 5:
            vmemo["kind"] = "line-item"  # signed with parts vetoed (the page's "signed it but vetoed some items")
        action_dates = [s[0] for s in steps if s[0]]
        rec = {
            "nums": [p], "base": [p], "prev": set() if SP.is_special(session) else earlier(session, b),
            "title": title, "summary": "", "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"state finances and appropriations", title, re.I)),
            "passedS": "S" in passed, "passedA": "A" in passed, "program": None,
            "stage": stage, "passedIn": HOUSE[differ] if differ else HOUSE[origin] if stage == 2 and origin in passed else HOUSE[other] if stage == 2 else None,
            "differ": differ, "conf": in_conf,
            "chapter": int(act) if act and stage == 5 else None,
            "veto": None, "memo": "", "vetoMemo": vmemo,
            "simText": f"{title} {' '.join(analysis[:2])}",
            "comm": comm if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(cos),
            "keyDates": [
                dates(lambda h, t: t == "REPORTED", "first"),
                dates(lambda h, t: t == "PASSED SENATE", "all"),
                dates(lambda h, t: t == "PASSED ASSEMBLY", "all"),
                "",
                dates(lambda h, t: t == "DELIVERED TO GOVERNOR"),
                dates(lambda h, t: t == "SIGNED"),
                dates(lambda h, t: t == "VETOED"),
            ],
            "votes": votes, "firstComms": [(refs[0][0], refs[0][1], left)] if refs else [],
            "vers": [{"p": p, "sponsor": sponsor, "district": 0, "cosponsors": cos, "primes": 1, "cosp": len(cos),
                      "statusDesc": desc, "committee": comm if place == "committee" and stage in (0, 2) else None,
                      "actions": [[s[0], s[2]] for s in steps],
                      **({"link": f"https://docs.legis.wisconsin.gov/{session}/proposals/{session.code}/{p.lower()}"} if SP.is_special(session) else {})}],
        }
        index[p] = len(recs)
        recs.append(rec)
        clauses[p] = {"relating": relating, "seeAlso": see_also(b, SP.code_of(session, "")), "title": text(b.get("title")), "analysis": " ".join(analysis)}
    recs, index = twins(session, recs, index, clauses)
    if SP.is_special(session):
        TEXTS.setdefault(int(session), []).append((session.k, texts))
    else:
        TEXTS[int(session)] = [(0, texts)]
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}



# ---- Identical bills as one record (2026-12-01, the owner: as Kansas's and South Carolina's, states/twins.py's
# same_words()). Nearly every Wisconsin bill is filed in both houses: the Legislative Reference Bureau drafts the
# companion beside it, and each bill's page names it under "See also" (fetch.py's seeAlso: "2025 Senate Bill 18"; one
# link on 93-95% of bills, the companion only, never another bill on the subject: of four bills "relating to: payday
# loans" in 2023-24, AB 261 names SB 259 and AB 883 names SB 832). A pair is one Assembly and one Senate bill of one kind
# whose relating clauses (the official title's "Relating to: ...", "(FE)" aside) are the same word for word and the only
# two that are, introduced within 60 days of each other (TW.same_words()), and
# - whose pages name each other under "See also" (every such pair in 2023-26 does),
# - whose whole official titles, with the statutes they change, are the same (AB 452 / SB 437 of 2023-24, two drafts of
#   a child sexual abuse prevention bill, change different paragraphs of 118.019), and
# - whose LRB analyses, as introduced, are the same word for word (quotes, spacing, the bill's own number and the fiscal
#   estimate note aside; Legislative Council bills have none). Companion drafts can differ in a word that matters: SB
#   1027 / AB 1049 of 2025-26, 60 days and 90; SB 268 / AB 273 of 2023-24, one also raising cigarette penalties; SB 522 /
#   AB 519 of 2025-26, "permits" and "requires". About 1% of the named pairs differ so and stay apart.
# Then the same for a clause three or four bills share, when the pages name each other and the rest holds (AB 261 /
# SB 259 above), and choose()'s rules: never two that reached the governor with different results, nor two laws whose
# words differ.
def see_also(b, part=""):
    """The bill's "See also" links -> {"SB18", ...} (this session's proposals; part: a special session's, "my6")."""
    out = set()
    for x in b.get("seeAlso") or []:
        m = re.search(r"/proposals/" + (f"{part}/" if part else "") + r"([a-z]+\d+)$", x.get("href") or "")
        if m:
            out.add(m.group(1).upper())
    return out


FISCAL_NOTE = re.compile(r"For further information see the (?:state(?: and local)?|local) fiscal estimate, which will be "
                         r"printed as an appendix to this bill\.", re.I)


def _flat(t, *own):
    """Words only, for comparing two texts: the bill's own numbers ("AB153,2,59" in an analysis) and the fiscal estimate
    note left out."""
    t = FISCAL_NOTE.sub("", t or "").lower()
    for p in own:
        t = re.sub(rf"\b{p.lower()}\b", "#", t)
    return re.sub(r"[^a-z0-9#]", "", t.replace("(fe)", ""))


def twins(session, recs, index, raw):
    from datetime import date
    from states import twins as TW
    words = TW.words_of(recs, index)  # (each bill's own, before any pair is joined)

    def same(h, s):
        a, b = raw[h], raw[s]
        return (s in a["seeAlso"] and h in b["seeAlso"] and _flat(a["title"]) == _flat(b["title"])
                and _flat(a["analysis"], h) == _flat(b["analysis"], s))
    recs, index = TW.same_words("wi", session, recs, index, {p: x["relating"] for p, x in raw.items()},
                                check=same, lower="A")
    # (A clause more bills share: the pair the pages name, still introduced within 60 days.)
    kind = lambda p: re.sub(r"\d+", "", p)[1:]
    day = lambda p: date.fromisoformat(recs[index[p]]["first"][:10])
    single = lambda p: len(recs[index[p]]["nums"]) == 1
    shared = {}
    for p, x in raw.items():
        shared[_flat(x["relating"])] = shared.get(_flat(x["relating"]), 0) + 1
    cands, refused = set(), 0
    for p, x in raw.items():
        for q in x["seeAlso"]:
            if (p[0] == "A" and q[:1] == "S" and q in raw and p in raw[q]["seeAlso"] and shared.get(_flat(x["relating"]), 0) > 2
                    and _flat(x["relating"]) == _flat(raw[q]["relating"]) and kind(p) == kind(q)
                    and single(p) and single(q) and abs((day(p) - day(q)).days) <= TW.SAME_DAYS):
                if same(p, q):
                    cands.add((p, q))
                else:
                    refused += 1
    info = {r["nums"][0]: (r["stage"], (bool(r["passedS"]) + bool(r["passedA"]), bool(r.get("conf")), bool(r.get("differ")),
                                        len(r["vers"][0]["actions"]))) for r in recs}
    pairs = TW.choose(sorted(cands), info, TW.words_of(recs, index))
    st = TW.STATS.setdefault(("wi", session), {})
    st["shared clause"], st["shared clause, refused"] = len(pairs), refused
    if len(cands) > len(pairs):
        st["shared clause, apart"] = len(cands) - len(pairs)
    if pairs:
        recs, index = TW.merged(recs, pairs)
    # (Pairs whose titles and analyses share almost no words: a sign a link or a record is wrong.)
    unlike = [f"{r['nums'][0]}/{r['nums'][1]}" for r in recs if len(r["nums"]) == 2
              and TW.alike(words[r["nums"][0]], words[r["nums"][1]]) < TW.UNLIKE_LOOK]
    if unlike:
        st["unlike"] = f"{len(unlike)}, e.g. {', '.join(unlike[:4])}"
    return recs, index



def agendas(session):
    """Bills on upcoming committee meetings (states/wi/fetch.py's agendas(), from the committee schedule): bill ->
    [["Senate Judiciary and Public Safety", "2027-02-03T10:00:00"], ...], meetings from today on; and floor calendars
    (floor_days())."""
    try:
        got = json.load(open(os.path.join(P.DATA, str(session), "agendas.json")))
    except (OSError, ValueError):
        got = {}
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {k: [e for e in v if e[1][:10] >= today] for k, v in got.items()}
    out = {k: v for k, v in out.items() if v}
    for bill, e in floor_days(session):
        floorcal.add(out, bill, e)
    return out


def floor_days(session):
    """Floor calendars (states/floorcal.py), from the bills' own histories: "Placed on calendar 2-13-2024" (by the
    Committee on Rules, or under Senate Rule 18(1) / Joint Rule 82) names the day the house takes the bill up, posted a
    day to a week ahead, in the house the line is filed under. A bill on the day's calendar can still be laid over or
    sent back to Rules: "listed". Days from today on; bills and the amendments the site keeps only."""
    since = floorcal.since(P.TIMEZONE)
    out = []
    for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
        try:
            b = json.load(open(f))
        except (OSError, ValueError):
            continue
        p = b.get("number") or ""
        if p[:2] not in ("AB", "SB") and not is_amendment(b):
            continue
        for h in b.get("history") or []:
            m = re.match(r"placed on calendar (\d{1,2})-(\d{1,2})-(\d{4})", text(h.get("action")), re.I)
            house = {"Assembly": "A", "Senate": "S"}.get(h.get("house"))
            if not m or not house:
                continue
            day = f"{m[3]}-{int(m[1]):02d}-{int(m[2]):02d}"
            if day >= since:
                out.append((p, floorcal.entry(HOUSE[house], f"{day}T00:00:00", listed=True)))
    return out


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}

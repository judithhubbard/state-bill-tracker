"""Utah's bills (downloaded by states/ut/fetch.py from the Legislature's developer API) in the shape build_data.py reads.
House and Senate bills of each year's general session, plus the joint resolutions that propose constitutional
amendments ("Proposal to Amend Utah Constitution"); other resolutions are left out.

Since 2025 each action carries a code ("HPASS3" House passed 3rd reading), its time, who has the bill next (owner: "House
Transportation Committee") and its vote (id and "71-0-4": yes, no, absent). 2024's records are older and thinner (a date,
the wording and a location), so its actions get their codes from the same wording in 2025-26 and their votes from each
bill's status page (status/<HB0001>.json). A new bill goes first to its house's Rules Committee, which sends it to a
standing committee (HTOSTAND) or, later, decides which bills reach the floor (a reported bill often goes back to Rules,
and in the Senate the 2nd Reading Calendar goes "to Rules"). A committee's favorable, substitute, amendment or consent
calendar recommendation reports it; "Held", "Tabled" and "Motion to Recommend Failed" don't. "Signed by Speaker/President,
sent for enrolling" means both houses passed the same text; "to Governor"; "Governor Signed", "Became Law w/o Governor
Signature", "Governor Vetoed", "Governor Line Item Veto". Joint resolutions go to the Lieutenant Governor for the ballot.
"Filed" (bills not passed) and "strike enacting clause" end a bill. Members' votes are in votes.json (states/ut/fetch.py
reads le.utah.gov's vote pages, so recent ones may still be missing; the tallies are always there), and floor votes since
2026-12-06 in journalvotes.json (states/ut/journals.py, from the House and Senate Journals).
"""
import glob, html, json, os, re
from datetime import datetime
from zoneinfo import ZoneInfo

from states.ut import profile as P
from states.ut import vetoes as V
from states.undated import settle
from states import lead_first as LF
from states import special as SP

HOUSE = {"S": "Senate", "H": "House"}
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
_PARTIES = {}
_VETOES = {}


def veto_memo(session, p, stage, day):
    """The governor's letter on a veto or line-item veto (states/ut/vetoes.py), or None: a whole veto's on the vetoed
    bill and on a law passed over it, a line-item veto's on the signed law."""
    if session not in _VETOES:
        _VETOES[session] = {} if SP.is_special(session) else V.messages(session)
    m = _VETOES[session].get(p)
    if not m or not day or (m["kind"] == "absolute" and stage not in (5, 6)) or (m["kind"] == "line-item" and stage != 5):
        return None
    out = {"year": int(day[:4]), "signer": P.governor_on(day), "text": m["text"]}
    if m["kind"] == "line-item":
        out["kind"] = "line-item"
    if m["ocr"]:
        out.update(ocr=True, url=m["url"])
    return out

REFER = {"HTOSTAND", "STOSTAND", "HLIFTCAL", "HCAMOVE"}
TO_RULES = {"HREAD1", "SREAD1", "S2NDTORUL", "H3RDTORUL", "S3RDTORUL", "HCARUL", "SCARUL", "HRETRULFIS", "HCRRUL", "SCRRUL",
            "SRETRUL", "HCRRULSUB", "SCRRULSUB", "SCRRULAMD", "HCRRULAMD", "HCRRULSUBA", "SCRRULSUBA", "H2NDTORUL"}
REPORTED = {"HCAFAV", "HCASUB", "HCAAMD", "HCACONCAL", "SCAFAV", "SCASUB", "SCAAMD", "SCACONCAL"}
COMMITTEE_NO = {"HCAFAVFAIL", "SCAFAVFAIL"}
HELD = {"HCAHELD", "SCAHELD", "HCATBL", "SCATBL", "HCANOCNSDR", "SCANOCNSDR"}
FLOOR = {"SON2ND", "SREAD2", "SREAD3", "HREAD2", "HREAD3", "SREAD23SP", "SRUL2ND", "HRUL3RD", "HLIFTRUL", "SLIFTRUL",
         "SON3TBL", "HMOVE3RD", "SMOVE2ND", "SMOVE3RD", "HPLACETC", "SPLACETC", "HCC", "HREAD2SP"}
PASSED = {"HPASS3": "H", "SPASS3": "S", "SPASS23SP": "S"}
FINAL = {"HCOMFINALP": "H", "SCOMFINALP": "S"}  # passing the conference committee's version
# A law the governor let stand without signing ("Became Law w/o Governor Signature"), in the words the page reads as that.
NOSIGN = "BECAME LAW WITHOUT THE GOVERNOR'S SIGNATURE"
VOTED = REPORTED | COMMITTEE_NO | HELD | set(PASSED) | set(FINAL) | {"HFAIL", "SFAIL", "HCONCUR", "SCONCUR", "HCOMREPADP",
                                                                     "SCOMREPADP", "SPASS2", "HRECONCUR", "SRECONCUR"}


def vote_did(code, h, tally):
    """[result, what the vote did] where the count alone misleads (tracker.html's voteDid()), else []. A committee's vote
    to hold or table the bill carried but didn't approve it ("H"). A floor vote recorded 0-0 (all members "absent") is a
    voice vote: HB 123 of 2026's "House/ refuse to concur with Senate amendment 0-0-75" read "House floor: 0-0"."""
    other = HOUSE["S" if h == "H" else "H"]
    words = {"HELD": "Held", "TBL": "Tabled"}
    if code in HELD and code[3:] in words:
        return ["H", words[code[3:]]]
    did = {"RECONCUR": f"Refused to agree to the {other}'s changes", "CONCUR": f"Agreed to the {other}'s changes",
           "COMREPADP": "Adopted the conference committee's report",
           "COMFINALP": "Passed the conference committee's version"}.get(code[1:], "")
    if tuple(tally[:2]) == (0, 0) and code[1:3] != "CA":
        return ["VP", did or "Voice vote"]
    return ["", did] if did else []


def folder(session):
    return os.path.join(P.DATA, SP.code_of(session, str(session)))


def specials(session):
    """The year's special sessions with bills here (fetch.py's special_sessions()), by the Legislature's own numbers: the
    65th's of 2024 are its third and fourth, "2024S3" and "2024S4", with bills from HB 3001 and SB 4001."""
    codes = sorted(os.path.basename(f) for f in glob.glob(os.path.join(P.DATA, f"{int(session)}S[1-9]"))
                   if glob.glob(os.path.join(f, "bills", "*.json")))
    return [SP.Special(session, int(c[-1]), c) for c in codes]


_TEXTS = {}  # session (a special session too) -> its bills' "What it does"


def load_session(session):
    """A year's bills, its special sessions' with them (states/special.py), and their "What it does" in one file."""
    out = SP.together(_load_session, session, specials(session), _PARTIES)
    texts = dict(_TEXTS[session])
    for sp in specials(session):
        texts.update({SP.number(p, sp.k): x for p, x in _TEXTS[sp].items()})
    json.dump(texts, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    return out


def sessions():
    # This year's and next year's sessions show from their first numbered bill (December's, before the session); an
    # older year once it's mostly there.
    return sorted(int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
                  if len(glob.glob(os.path.join(f, "bills", "*.json"))) > (0 if int(os.path.basename(f)) >= CURRENT else 500))


def text(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x or ""))).strip()


def comm_name(full):
    """"House Transportation Committee" -> "Transportation"; "Senate Rules Committee" -> "Rules"."""
    return re.sub(r"^(?:House|Senate) | Committee$", "", full or "").strip()


_CODES = {}


def codes():
    """Each action's wording -> its code, learned from the years whose records carry codes."""
    if not _CODES:
        for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4, "bills", "*.json")):
            for a in json.load(open(f)).get("actionHistoryList") or []:
                if a.get("actionCode"):
                    _CODES.setdefault(wording(a.get("description")), a["actionCode"])
    return _CODES


def wording(d):
    """"House Comm - Substitute Recommendation from # 0 to # 3" -> "House Comm - Substitute Recommendation"."""
    return re.sub(r"\s*(?:from )?#.*$", "", text(d))


def stamp(d):
    """"2026-01-19 11:07:38.010" or "2/18/2025 3:38 PM" (both appear) -> "YYYY-MM-DD HH:MM"."""
    d = (d or "").strip()
    m = re.match(r"(\d+)/(\d+)/(\d{4})(?:\s+(\d+):(\d+)(?::\d+)?\s*([AP]M)?)?", d)
    if m:
        hh = int(m.group(4) or 0)
        if m.group(6):
            hh = hh % 12 + (12 if m.group(6) == "PM" else 0)
        return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d} {hh:02d}:{m.group(5) or '00'}"
    return d[:16]


def actions(b, session):
    """[(time "YYYY-MM-DD HH:MM", code, wording, owner, vote key, (yes, no, absent) or None)] in order."""
    out = []
    if b.get("actionHistoryList") is not None:
        for a in b["actionHistoryList"]:
            # (The special session of June 2024 has the newer layout without its codes: from the wording, as 2024's are.)
            code, vid = a.get("actionCode") or codes().get(wording(a.get("description")), ""), a.get("voteID") or ""
            committee = code[1:3] == "CA"
            key = (("C" if committee else (a.get("voteHouse") or code[:1])) + vid) if vid else ""
            m = re.match(r"(\d+)-(\d+)-(\d+)$", a.get("voteStr") or "")
            out.append((stamp(a.get("actionDate")), code, text(a.get("description")), text(a.get("owner")), key,
                        tuple(map(int, m.groups())) if m else None))
        return out
    try:  # 2024: the status page's table (times and votes), else the API's dated actions
        rows = json.load(open(os.path.join(folder(session), "status", f"{b.get('bill')}.json")))
    except (OSError, ValueError):
        rows = [{"date": a.get("date"), "action": a.get("action"), "location": a.get("location")} for a in b.get("actionhistory") or []]
    for r in rows:
        d = r.get("date") or ""
        m = re.match(r"(\d+)/(\d+)/(\d{4})(?:\s*\((\d+):(\d+):\d+ ([AP]M)\))?", d)
        if m:
            hh = (int(m.group(4)) % 12 + (12 if m.group(6) == "PM" else 0)) if m.group(4) else 0
            ts = f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d} {hh:02d}:{m.group(5) or '00'}"
        else:
            ts = d[:10]
        link = r.get("voteLink") or ""
        v = re.search(r"voteid=(\d+)", link)
        key = ("C" + v.group(1) if "mtgvotes" in link else (re.search(r"house=([HS])", link).group(1) + v.group(1))) if v and re.search(r"mtgvotes|house=[HS]", link) else ""
        t = re.match(r"(\d+) (\d+) (\d+)$", r.get("vote") or "")
        out.append((ts, codes().get(wording(r.get("action")), ""), text(r.get("action")), text(r.get("location")), key,
                    tuple(map(int, t.groups())) if t else None))
    return out


def is_amendment(title, num):
    return num[:3] in ("HJR", "SJR") and bool(re.search(r"amend (?:the )?Utah Constitution|Constitutional Amendment", title, re.I))


def what_it_does(b):
    """The General Description, then the Highlighted Provisions' bullets ("This bill:<hr><ltbullet>defines terms; ...")."""
    general = text(b.get("generalProvisions") or b.get("generalprovisions"))
    hi = b.get("highlightedProvisions") or b.get("hilightedprovisions") or ""
    bullets = [re.sub(r"[;,]?\s*(?:\band|\bor)?\s*[;,.]?\s*$", "", text(x)) for x in re.split(r"<ltbullet>", hi)[1:]]
    bullets = [x[:1].upper() + x[1:] + ("" if x.endswith(".") else ".") for x in bullets if x]
    # (A bullet that says the General Description again is left out: HB 396 of 2025's one bullet, HB 11 of 2026's first.)
    return "\n".join([general] + LF.drop_repeats(bullets, general)[:8]) if general else ""


def chapters(session):
    """{"HB0001": 1}: each law's Laws of Utah chapter, from the passed-bills page fetch.py keeps (passedbills.html)."""
    try:
        t = open(os.path.join(folder(session), "passedbills.html"), encoding="utf-8", errors="replace").read()
    except OSError:
        return {}
    row = r'static/([A-Z]+\d{4})\.html">[^<]*</A></TD>(?:\s*<TD>[^<]*</TD>){6}\s*<TD>0*(\d+)</TD>'
    return {n: int(c) for n, c in re.findall(row, t)}


def _load_session(session):
    """Read one year's bills and return (records, bill number -> record index, fetched time, delegation)."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    if not os.path.exists(path):
        paths = sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json")))
        path = paths[-1] if paths else ""
    contacts = json.load(open(path)) if path else {}
    people = contacts.get("people", {})
    by_id = {p["id"]: (sid, p) for sid, p in people.items()}
    chaps = chapters(session)
    # Committee vote pages give "Peterson, K." (no district): (house, last name, first initial) -> seat.
    initials = {}
    for sid, p in people.items():
        last, _, first = (p.get("dataName") or "").partition(", ")
        for given in dict.fromkeys(w[:1] for w in first.split() if w[:1].isalpha()):  # "R. Neil" is "Walter, N." too
            initials.setdefault((sid[0], last, given), []).append(sid)
    names = sponsor_names()
    try:
        votes_seen = json.load(open(os.path.join(folder(session), "votes.json")))
    except (OSError, ValueError):
        votes_seen = {}
    # Floor roll calls from the House and Senate Journals (states/ut/journals.py, since 2026-12-06: the vote pages fetch.py
    # read them from are disallowed by robots.txt since 2026-11-23), in the same shape and under the same keys ("H875");
    # a vote page saved before wins.
    try:
        votes_seen = {**json.load(open(os.path.join(folder(session), "journalvotes.json"))), **votes_seen}
    except (OSError, ValueError):
        pass
    parties = _PARTIES.setdefault(session, {})
    files = glob.glob(os.path.join(folder(session), "bills", "*.json"))
    fetched = datetime.fromtimestamp(max(os.path.getmtime(f) for f in files), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    texts, recs, index = {}, [], {}
    for f in sorted(files, key=lambda f: (os.path.basename(f)[0], int(re.sub(r"\D", "", os.path.basename(f)) or 0))):
        b = json.load(open(f))
        num = b.get("billNumber") or b.get("bill") or os.path.basename(f)[:-5]
        kind = re.match(r"[A-Z]+", num).group(0)
        title = text(b.get("shortTitle") or b.get("shorttitle"))
        amendment = is_amendment(title, num)
        if kind not in ("HB", "SB") and not amendment:
            continue
        p = f"{kind}{int(re.sub(r'\D', '', num))}"
        origin = p[0]
        other = "S" if origin == "H" else "H"
        acts = actions(b, session)
        steps = []  # (date, house, shared wording, as written, code)
        for ts, code, desc, owner, key, tally in acts:
            h = code[:1] if code[:1] in HOUSE else ("H" if desc.startswith("House") else "S" if desc.startswith("Senate") else "G")
            if code in REFER:
                t = f"REFERRED TO {comm_name(owner).upper()}"
            elif code in TO_RULES and "Rules" in owner:
                t = "REFERRED TO RULES"
            elif code in REPORTED:
                t = "REPORTED"
            elif code in COMMITTEE_NO:
                t = "Committee voted it down"
            elif code in HELD:
                t = "HELD"
            elif code in FLOOR:
                t = "PLACED ON FLOOR"
            elif code in PASSED:
                t, h = f"PASSED {HOUSE[PASSED[code]].upper()}", PASSED[code]
            elif code in FINAL:
                t, h = "CONFERENCE PASSED", FINAL[code]
            elif code in ("HFAIL", "SFAIL"):
                t = "FAILED"
            elif code in ("HMOTREC", "SMOTREC", "HMOTRECP") and (code == "HMOTRECP" or not tally or tally[0] > tally[1]
                                                                   or tally[:2] == (0, 0)):  # 0-0: a voice vote
                t = "RECONSIDERED"
            elif code in ("HRECALL", "SRECALL"):
                t = "RECALLED"  # taken back after the presiding officers signed it (SB 254 of 2025)
            elif code in ("HCONCUR", "SCONCUR"):
                t = "CONCURRED"
            elif code in ("HSIGN", "SSIGN"):
                t = "ENROLLED"
            elif code in ("HTOGOV", "STOGOV"):
                t, h = "DELIVERED TO GOVERNOR", "G"
            elif code in ("HTOLTGOV", "STOLTGOV"):
                t, h = "To the Lieutenant Governor", "G"
            elif code == "GSIGN":
                t, h = "SIGNED", "G"
            elif code == "GNOSIGN":
                # (Until 2026-11-23 "SIGNED", so the page said "Signed into law": HB 86's kind, six laws in 2024-26.)
                t, h = NOSIGN, "G"
            elif code == "GOVLVETO":
                t, h = "Signed with item vetoes", "G"
            elif code == "GVETO":
                t, h = "VETOED", "G"
            elif code in ("HFILED", "SFILED", "HECS", "SECS"):
                t = "DIED"
            else:
                t = desc
            steps.append((ts[:10], h, t, desc, code, key, tally, owner))
        # A committee's "Substitute Recommendation" or "Amendment Recommendation" is its vote to change the bill; when a
        # later action that day by the same committee is "Motion to Recommend Failed", "Held" or "Tabled", the committee
        # didn't report it (HB 86 of 2025: substituted 7-0, then the motion to recommend failed 2-5; it read "Approved by
        # committee and sent to the floor" that day, and HB 109 of 2024, which died there, too).
        for i, st_ in enumerate(steps):
            if st_[2] == "REPORTED" and st_[4] in ("HCASUB", "HCAAMD", "SCASUB", "SCAAMD") and any(
                    x[0] == st_[0] and x[7] == st_[7] and (x[4] in COMMITTEE_NO or x[4] in HELD) for x in steps[i + 1:]):
                steps[i] = (*st_[:2], "Committee amended it", *st_[3:])
        passed = set()
        for _, h, t, _, _, _, _, _ in steps:  # in order: a reconsidered passage no longer counts
            if t.startswith("PASSED") or t == "CONFERENCE PASSED":
                passed.add(h)
            elif t == "RECONSIDERED":
                passed.discard(h)
        texts_ = [s[2] for s in steps]
        if "RECALLED" in texts_:  # signatures before a recall don't count
            last = len(texts_) - 1 - texts_[::-1].index("RECALLED")
            texts_ = [t for i, t in enumerate(texts_) if not (i < last and t == "ENROLLED")]
        line_veto = "Signed with item vetoes" in texts_
        if amendment:
            stage = 3 if len(passed) == 2 and ("ENROLLED" in texts_ or "To the Lieutenant Governor" in texts_) else None
        elif "SIGNED" in texts_ or NOSIGN in texts_ or line_veto:
            stage = 5
        elif "VETOED" in texts_:
            stage = 6
        elif "DELIVERED TO GOVERNOR" in texts_:
            stage = 4
        elif "ENROLLED" in texts_:
            stage = 3
        elif passed:
            stage = 2
        else:
            stage = None
        if stage is not None and stage >= 3:
            passed = {"S", "H"}
        where_h, place, comm = origin, "desk", None
        for _, h, t, _, _, _, _, _ in steps:
            if t.startswith("REFERRED TO"):
                where_h, place, comm = (h if h in HOUSE else where_h), "committee", t[len("REFERRED TO "):]
            elif t in ("REPORTED", "PLACED ON FLOOR"):
                where_h, place, comm = (h if h in HOUSE else where_h), "floor", None
            elif t.startswith("PASSED"):
                place, comm = "desk", None
                where_h = other if h == origin else origin
        if stage is None:
            stage = 1 if place == "floor" else 0
        # Passed both houses in different versions (2026-11-29, the shared "differ"): after both passages a house has the
        # other's changes on its concurrence calendar ("House/ placed on Concurrence Calendar", after "Senate/ to House with
        # amendments") and hasn't concurred ("CONCURRED", then the presiding officers sign it: stage 3), or one house alone
        # adopted a conference committee's report (SB 213 of 2026): "differ" is the house whose changes or report it is;
        # "conf", a refusal to concur or recede, a conference committee or its report since.
        differ, in_conf = None, False
        if stage == 2 and not amendment and passed >= {"S", "H"}:
            last = max(i for i, s_ in enumerate(steps) if s_[2].startswith("PASSED") or s_[2] == "CONFERENCE PASSED")
            first = min(i for i, s_ in enumerate(steps) if s_[2].startswith("PASSED"))
            ccr = set()
            # (A session that ended first: the second house substituted or amended it before passing it, SB 186 of 2025.)
            second = steps[last][1]
            if second != steps[first][1] and any(
                    s_[1] == second and re.match(r"(?:House|Senate)/ (?:substituted|floor amendment$|comm rpt/ (?:amended|substituted))", s_[3])
                    for s_ in steps[first + 1:last]):
                differ = second
            for s_ in steps[first + 1:]:
                if re.search(r"placed on Concurrence Calendar", s_[3]) and s_[1] in HOUSE:
                    differ = "S" if s_[1] == "H" else "H"
                elif s_[2] == "CONCURRED":
                    differ, in_conf = None, False
                elif s_[2] == "CONFERENCE PASSED":
                    ccr.add(s_[1])
                    differ, in_conf = (s_[1], True) if s_[1] in HOUSE else (differ, in_conf)
                elif differ and re.search(r"Conference Comm|refuse(?:d)? to (?:concur|recede)", s_[3]):
                    in_conf = True
            if ccr >= {"S", "H"}:
                differ, in_conf = None, False
        proper = lambda c: re.sub(r"\b(And|Of|The|On|For|To|In)\b", lambda m: m.group(1).lower(), c.title())
        comm = proper(comm) if comm else None
        refs = [(s[1] if s[1] in HOUSE else origin, proper(s[2][len("REFERRED TO "):])) for s in steps if s[2].startswith("REFERRED TO")]
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        # (The version in force: the list also has substitutes filed and not adopted, sometimes last.)
        vers_ = b.get("billVersionList") or [{}]
        ver = next((v for v in vers_ if v.get("activeVersion")), vers_[-1])
        subjects = [s.get("description") for s in ver.get("subjectList") or []] or list(b.get("subjects") or [])
        long_title = what_it_does(b)
        topics = list(dict.fromkeys((["const"] if amendment else []) +
                                    [P.SUBJECT_TOPICS[s] for s in subjects if s in P.SUBJECT_TOPICS] +
                                    [v for k, v in P.COMMITTEE_TOPICS.items() if any(c.startswith(k) for _, c in refs)] +
                                    [k for k in P.TOPIC_WORDS if P.TOPIC_WORDS[k].search(title)]))
        # A bill's first real committee (Rules only routes bills): approved, held, voted down or never acted on.
        first = next((r for r in refs if r[1] != "Rules"), None)
        after = texts_[texts_.index(f"REFERRED TO {first[1].upper()}"):] if first and f"REFERRED TO {first[1].upper()}" in texts_ else []
        left = "REPORTED" in after or any(t.startswith("PASSED") for t in texts_)
        fate = ("passed" if left else "defeated" if "Committee voted it down" in after else "held" if "HELD" in after else "none")
        # (The floor sponsor carries the bill in the other house: a floor sponsor, not a co-sponsor (2026-12-25: members'
        # pages listed senators as a House member's "co-sponsors in the House"; Idaho's "floor" field, sponsor_extra()).
        fl_id = b.get("floorSponsor") or b.get("floorsponsor")
        sponsors = [b.get("primeSponsor") or b.get("sponsor"), fl_id]
        sponsors += [c.get("id") if isinstance(c, dict) else c for c in ver.get("coSponsorList") or []]
        names_, floor = [], []
        for i in dict.fromkeys(x for x in sponsors if x):
            sid, person = by_id.get(i, (None, None))
            name = person["name"] if person else names.get(i, i)
            if person and person.get("party"):
                parties[(sid[0], name)] = person["party"][:1]
            if i == fl_id and i != sponsors[0]:
                floor.append((sid[0] if sid else ("S" if p.startswith("H") else "H"), name))
                continue
            if name not in names_:
                names_.append(name)
        sponsor, cos = (names_[0] if names_ else "—"), names_[1:]
        what = long_title
        if what:
            texts[p] = {"statement": what, "label": "From the bill's General Description and Highlighted Provisions, written by the Office of Legislative Research and General Counsel."}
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
        for d, h, t, desc_, code, key, tally, owner in steps:
            if code not in VOTED or not tally:
                continue
            committee = code[1:3] == "CA"
            vh = code[:1] if code[:1] in HOUSE else h
            roll = votes_seen.get(key) or {}
            names_v = []
            # A committee's vote to hold or table the bill is against it: the page says what it did, "Held by the ...
            # Committee · 11-0" (HB 79 of 2024), from the vote's result "H" and its words (vote[8]); its tally was once
            # turned round to read "Voted down ... 0-11", which the record never says.
            for kind_, mark in (("nays", "N"), ("absent", "A")):
                for name, district in roll.get(kind_) or []:
                    sid = f"{vh}:{int(district)}" if str(district).isdigit() else None
                    if not sid:
                        last, _, first = name.partition(", ")
                        hits = initials.get((vh, last, first[:1]), [])
                        sid = hits[0] if len(hits) == 1 else f"{vh}?{name}"
                    names_v.append([sid, mark])
            yes, no = tally[0], tally[1]
            if roll.get("ok") and (roll.get("yeas") or roll.get("nays")):  # the vote page's own list wins (SB 141 of 2026: 6-0 vs 5-1)
                yes, no = len(roll.get("yeas") or []), len(roll.get("nays") or [])
            votes.append([vh, "C" if committee else "F", proper(comm_name(owner_of_vote(steps, code, owner))) if committee else None,
                          d, yes, no, names_v] + vote_did(code, vh, tally))
        # A committee voting on a substitute, then amendments, then the bill, the same day: only the last vote shows.
        last_of = {(v[0], v[2], v[3]): i for i, v in enumerate(votes) if v[1] == "C"}
        votes = [v for i, v in enumerate(votes) if v[1] != "C" or last_of[(v[0], v[2], v[3])] == i]
        action_dates = [s[0] for s in steps if s[0]]
        num_padded = f"{kind}{int(re.sub(r'\D', '', num)):04d}"
        rec = {
            "nums": [p], "base": [p], "prev": set() if SP.is_special(session) else earlier(session, title, sponsors[0] if sponsors else ""),
            "title": title, "summary": text(b.get("generalProvisions") or b.get("generalprovisions")), "act": "", "lawCode": "",
            "law": None, "laws": [], "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bbudget\b|appropriations? act", title, re.I)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": (HOUSE[differ] if differ else HOUSE[origin] if origin in passed else HOUSE[other]) if stage == 2 else None,
            "differ": differ, "conf": in_conf,
            "chapter": chaps.get(num_padded) if stage == 5 else None, "veto": None, "memo": "",
            "vetoMemo": veto_memo(session, p, stage, dates(lambda h, t: t == "VETOED")
                                  or dates(lambda h, t: t in ("SIGNED", NOSIGN, "Signed with item vetoes"))),
            "simText": f"{title} {' '.join(subjects)}",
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
                dates(lambda h, t: t in ("SIGNED", NOSIGN, "Signed with item vetoes")),
                dates(lambda h, t: t == "VETOED"),
            ],
            "votes": votes, "firstComms": [(first[0], first[1], left)] if first else [],
            "vers": [{"p": p, "sponsor": sponsor, "district": 0, "cosponsors": cos, "primes": 1, "cosp": len(cos), "floor": floor,
                      "statusDesc": desc, "committee": comm if place == "committee" and stage in (0, 2) else None,
                      "actions": [[s[0], s[2] if s[2].isupper() or s[2].startswith("Committee") else s[3]] for s in steps],
                      "link": f"https://le.utah.gov/~{SP.code_of(session, session)}/bills/static/{num_padded}.html"}],
            # Held as a "fiscal note bill" in the other house (Joint Rule JR4-4-101: a fiscal note showing $20,000 or more
            # to the General Fund, Income Tax Fund or Uniform School Fund; the House sends the Senate's to its Rules
            # Committee, "House/ return to Rules due to fiscal impact", HRETRULFIS; the Senate tables the House's on third
            # reading, "Senate/ placed on 3rd Reading Calendar table", SON3TBL): [house, day] (states/ut/money.py).
            **({"fiscalHold": hold} if (hold := next(([s[4][0], s[0]] for s in steps if s[4] in ("HRETRULFIS", "SON3TBL")), None)) else {}),
        }
        index[p] = len(recs)
        recs.append(rec)
    _TEXTS[session] = texts
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


def owner_of_vote(steps, code, owner):
    """A committee vote's committee: the step's owner is the committee for the recommendation codes."""
    return owner


_NAMES = {}


def sponsor_names():
    """Legislator id -> name, from every year's bills ("Rep. Whyte, Stephen L." -> "Stephen L. Whyte") and the member list,
    for members no longer serving."""
    if not _NAMES:
        for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4, "bills", "*.json")):
            b = json.load(open(f))
            for k in ("primeSponsor", "floorSponsor"):
                i, n = b.get(k), b.get(k + "Name") or ""
                m = re.match(r"(?:Rep|Sen)\. ([^,]+), (.+)$", n)
                if i and m:
                    _NAMES.setdefault(i, f"{m.group(2)} {m.group(1)}")
    return _NAMES


_TITLES = {}


def _titles(session):
    if session not in _TITLES:
        out = {}
        for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
            b = json.load(open(f))
            if (b.get("lastAction") or b.get("lastaction") or "").startswith(("Governor Signed", "Became Law", "Governor Line")):
                continue  # a law isn't tried again
            num = b.get("billNumber") or b.get("bill") or ""
            out.setdefault(text(b.get("shortTitle") or b.get("shorttitle")).lower(), []).append(
                (f"{re.match(r'[A-Z]+', num).group(0)}{int(re.sub(r'D', '', re.sub(r'[^0-9]', '', num)))}", b.get("primeSponsor") or b.get("sponsor")))
        _TITLES[session] = out
    return _TITLES[session]


def earlier(session, title, who):
    """The same bill in the two years before: the same short title with the same sponsor, or a title only one bill had."""
    out = set()
    k = title.lower()
    if len(k.split()) < 3:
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
    """Bills on upcoming committee agendas: {"SB112": [["Senate Revenue and Taxation", "2027-01-28T14:00:00"]]}.
    Two official sources, merged: agendas.json (states/ut/fetch.py's agendas(), from the API's meeting calendar and
    each meeting's agenda items) and each bill's own agendaList (the API's record of every agenda it was put on, kept
    with the bill). Only meetings today or later."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {}

    def add(key, name, when, room=""):
        if when[:10] >= today and not any(e[:2] == [name, when] for e in out.setdefault(key, [])):
            out[key].append([name, when] + ([{"room": room}] if room else []))

    try:
        for key, meets in json.load(open(os.path.join(folder(session), "agendas.json"))).items():
            for name, when in meets:
                add(key, name, when)
    except (OSError, ValueError):
        pass
    for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
        try:
            b = json.load(open(f))
        except (OSError, ValueError):
            continue
        num = b.get("billNumber") or os.path.basename(f)[:-5]
        m = re.match(r"([A-Z]+)0*(\d+)", num)
        for a in (b.get("agendaList") or []) if m else []:
            t = re.match(r"(\d{4}-\d\d-\d\d)[ T](\d{1,2}):(\d\d)", a.get("mtgDate") or "")
            name = re.sub(r"(?: Standing)? Committee$", "", (a.get("committeeName") or "").strip())
            if t and name:
                name = name if re.match(r"(House|Senate) ", name) else f"Joint {name}"
                # (Its room, "450 State Capitol", for calendar files.)
                add(f"{m.group(1)}{int(m.group(2))}", name, f"{t.group(1)}T{int(t.group(2)):02d}:{t.group(3)}:00",
                    re.sub(r"\s+", " ", a.get("mtgPlace") or "").strip())
    return {k: sorted(v, key=lambda x: x[1]) for k, v in out.items() if v}


def floor_days(bills):
    """A reader of a floor debate's day (floorDebateList[]'s sessionDate and dayOfSession) -> "YYYY-MM-DD" or None.
    The API writes sessionDate month first in some bills' files and day first in others, in the same session (2025:
    "2/27/2025" and "27/2/2025" for the same day 37; 2026: month first only). Read month first, "27/2/2025" became
    2025-27-02, which the page showed as Mar 2, 2027, and "7/3/2025" became Jul 3 (docs/data-traps.md, 2026-12-06). A
    floor day's number (dayOfSession) names one date, so each number's date is taken from the entries only one reading
    fits (a day over 12, or the same both ways); an entry either reading fits takes its number's date, else the reading
    that fits the nearest numbered day's date (2026's day 15, "2/3/2026" in every file: day 14 was 2/2)."""
    import collections, datetime as _dt
    def readings(s):
        m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})$", s or "")
        out = set()
        for mo, dd in ((m.group(1), m.group(2)), (m.group(2), m.group(1))) if m else ():
            try:
                out.add(_dt.date(int(m.group(3)), int(mo), int(dd)).isoformat())
            except ValueError:
                pass
        return out
    seen = collections.defaultdict(collections.Counter)
    for b in bills:
        for a in b.get("floorDebateList") or []:
            r = readings(a.get("sessionDate"))
            if len(r) == 1:
                seen[str(a.get("dayOfSession") or "")][r.pop()] += 1
    known = {int(n): c.most_common(1)[0][0] for n, c in seen.items() if n.isdigit()}

    def day(a):
        r = readings(a.get("sessionDate"))
        n = str(a.get("dayOfSession") or "")
        k = known.get(int(n)) if n.isdigit() else None
        if k in r:
            return k
        if len(r) == 1:
            return r.pop()
        if not n.isdigit() or not r or not known:
            return None
        # (Its nearest numbered day with a date, and the reading nearest that date plus the days between: the days are
        # counted on the calendar, but for a holiday or two, and the two readings are a month or more apart.)
        x = min(known, key=lambda x: abs(x - int(n)))
        at = _dt.date.fromisoformat(known[x]) + _dt.timedelta(days=int(n) - x)
        off = sorted((abs((_dt.date.fromisoformat(d) - at).days), d) for d in r)
        return off[0][1] if off[0][0] <= 7 and (len(off) == 1 or off[1][0] > 14) else None
    return day


def videos(session):
    """Recordings of the bill's past committee meetings and floor debates, from the markers the API keeps with each bill
    (agendaList[].markerID, floorDebateList[].markerID: the links le.utah.gov's own bill page builds, js/rexBill.js):
    bill -> [["2026-01-28", "Senate Revenue and Taxation", "https://www.utleg.gov/event-streaming/committee/timeline/290655"],
    ["2026-01-26", "House floor", "https://www.utleg.gov/event-streaming/floor/marker/132991"], ...]. A committee's recording
    starts at the meeting's start, a floor debate's at the bill. (2026: 1,414 of 1,545 agenda items have a marker.)"""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {}
    files = []
    for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
        try:
            files.append((f, json.load(open(f))))
        except (OSError, ValueError):
            continue
    floor_day = floor_days(b for _, b in files)
    for f, b in files:
        num = b.get("billNumber") or os.path.basename(f)[:-5]
        m = re.match(r"([A-Z]+)0*(\d+)", num)
        # (Bills and constitutional amendments only, as load_session() keeps.)
        if not m or (m.group(1) not in ("HB", "SB") and not is_amendment(text(b.get("shortTitle") or b.get("shorttitle")), num)):
            continue
        got = []
        for a in b.get("agendaList") or []:
            t = re.match(r"\d{4}-\d\d-\d\d", a.get("mtgDate") or "")
            name = re.sub(r"(?: Standing)? Committee$", "", (a.get("committeeName") or "").strip())
            if t and name and str(a.get("markerID") or "").isdigit() and t.group(0) < today:
                name = name if re.match(r"(House|Senate) ", name) else f"Joint {name}"
                got.append([t.group(0), name, f"https://www.utleg.gov/event-streaming/committee/timeline/{a['markerID']}"])
        for a in b.get("floorDebateList") or []:
            h = {"H": "House", "S": "Senate"}.get(a.get("house"))
            day = floor_day(a)
            if day and h and str(a.get("markerID") or "").isdigit():
                if day < today:
                    got.append([day, f"{h} floor", f"https://www.utleg.gov/event-streaming/floor/marker/{a['markerID']}"])
        key = f"{m.group(1)}{int(m.group(2))}"
        for e in got:
            if e not in out.setdefault(key, []):
                out[key].append(e)
    return {k: sorted(v) for k, v in out.items() if v}


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}

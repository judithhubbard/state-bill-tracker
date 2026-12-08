"""New Jersey: reads the Legislature's bill database (data/nj/DB<session>_TEXT.zip) and its floor and
committee votes (data/nj/A<year>.zip, CA<session>-<session+1>.zip, ...), from states/nj/fetch.py, and
turns them into the bill records build_data.py works with.

Every state's convert.py has the same two functions: sessions() and load_session(session). This one
also has parties(), the sponsors' parties from each session's roster.

New Jersey writes its actions in codes ("INT 1RA REF ATR", "REP/ACA 2RA", "PA PBH"). They are turned
into the same wording New York's data uses ("INTRODUCED", "REFERRED TO ...", "PASSED ASSEMBLY"), so
the page's plain-language rules work for both. The codes are explained at njleg.state.nj.us/help.
"""
import csv, glob, io, json, os, re, zipfile
from collections import defaultdict

from datetime import datetime
from zoneinfo import ZoneInfo

from stages import rank
from . import profile as P
from states.undated import settle
from states import twins as TW

CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)

HOUSE = {"A": "Assembly", "S": "Senate"}


def sessions():
    """The sessions downloaded with a complete database (2022-23's text download has no MAINBILL)."""
    out = []
    for f in glob.glob(os.path.join(P.DATA, "DB*_TEXT.zip")):
        if "MAINBILL.TXT" in zipfile.ZipFile(f).namelist():
            out.append(int(re.search(r"DB(\d{4})", f).group(1)))
    return sorted(out)


def _rows(z, name):
    """A CSV table from a zip, with every value trimmed."""
    with z.open(name) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, encoding="cp1252", errors="replace")):
            yield {k: (v or "").strip() for k, v in r.items() if k}


def iso(d):
    """"1/13/2026 0:00:00" or "05/18/2026" -> "2026-01-13"."""
    m = re.match(r"(\d+)/(\d+)/(\d{4})", d or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def bill_refs(text):
    """Bill numbers in a note or list ("S3022 (1R)", "A274 S883", "ACR27 SCR114") -> ["S3022", "A274", "S883", ...]."""
    return re.findall(r"\b[AS](?:CR)?\d+\b", text or "")


# ---- Constitutional amendments: concurrent resolutions (ACR, SCR) that propose amending the State Constitution. Other
# concurrent resolutions (urging Congress, joint committees, joint rules, ratifying federal amendments) are left out. The
# files don't say which is which, so: the synopsis mentions the Constitution, or the subject list has CONSTITUTION, and it
# doesn't open with what other resolutions do ("Urges", "Memorializes", "Expresses Legislature's intent ...").
NOT_AMENDMENT = re.compile(r"^(?:Strongly )?(?:Urges|Memorializes|Claims|Post-ratifies|Ratifies|Rescinds|Expresses|Rejects|"
                           r"Applies|Condemns|Commemorates|Designates|Recognizes|Celebrates|Directs|Requests|Honors|Calls|"
                           r"Supports|Opposes|Encourages|Determines|Congratulates|Reconstitutes|Constitutes|Establishes|"
                           r"Creates|Commends|Approves|Disapproves|Invalidates|Finds|Objects|Petitions|Acknowledges|Affirms)\b", re.I)


def is_amendment(row, subject_keys):
    syn = row["Synopsis"]
    return (row["BillType"] in ("ACR", "SCR") and not NOT_AMENDMENT.match(syn)
            and ("CONSTITUTION" in subject_keys or bool(re.search(r"\bconstitution", syn, re.I)))
            and not re.search(r"(?:U\.\s?S\.|United States|federal) Constitution", syn, re.I))


def person(name):
    """"Dunn, Aura K." -> "Aura K. Dunn"; "Testa, Michael L., Jr." -> "Michael L. Testa Jr."."""
    parts = [p.strip() for p in name.split(",")]
    return " ".join([parts[1], parts[0]] + parts[2:]) if len(parts) > 1 else name


def name_key(last, first):
    return (re.sub(r"[^a-z]", "", last.lower()), re.sub(r"[^a-z]", "", (first.split() or [""])[0].lower()))


def seat_ids(z):
    """Each legislator in a session's roster -> a seat id: "S:12" for a senator, "A:12a" and "A:12b" for
    a district's two Assembly members (in order of last name). Keyed by (house, last, first)."""
    rows = sorted(_rows(z, "ROSTER.TXT"), key=lambda r: (r["House"], int(r["District"] or 0), r["LastName"], r["Firstname"]))
    out, n = {}, defaultdict(int)
    for r in rows:
        d = int(r["District"] or 0)
        if r["House"] == "S":
            sid = f"S:{d}"
        else:
            sid = f"A:{d}{'ab'[min(n[d], 1)]}"
            n[d] += 1
        out[(r["House"],) + name_key(r["LastName"], r["Firstname"])] = sid
    return out


def member_id(house, name, seats):
    """A voter's id: their seat when they're in the roster passed in, else "A?Name"."""
    last, _, first = name.partition(",")
    return seats.get((house,) + name_key(last, first.strip())) or f"{house}?{person(name)}"


# ---- Actions: the codes, in New York's wording.
FLOOR = re.compile(r"^2R[AS]$")


def decode(code, comment, comms, passed):
    """One coded action -> the steps it records, each worded as New York's data words it. `passed`
    is the set of houses this bill has passed so far (a second pass is "REPASSED")."""
    if "COPY ON DESK" in code:
        return ["OTHER HOUSE'S COPY ON DESK"]
    if code == "WITHDRAWN APP":
        return ["WITHDRAWN: ALREADY LAW"]
    cname = lambda c: comms.get(c, ("", c))[1].upper()
    words, out, i = code.split(), [], 0
    while i < len(words):
        w, nxt = words[i], words[i + 1] if i + 1 < len(words) else ""
        if w == "INT":
            out.append("INTRODUCED")
        elif re.fullmatch(r"1R[AS]G?|SWR|AWR", w):
            pass  # first reading comes with introduction (1RAG/1RSG: a bill back with the governor's changes, read again);
            # "without reference" with the second reading
        elif w == "ER":
            # (2026-12-01: these four were shown as raw codes) An emergency resolution: three-quarters of the house lets
            # the bill pass the day it reaches third reading (N.J. Const. Art. IV, Sec. IV, par. 6).
            out.append("EMERGENCY RESOLUTION ADOPTED: VOTED ON THE SAME DAY")
        elif w == "SUTC" and nxt == "REVIEWED":
            out.append("REVIEWED BY THE SALES AND USE TAX REVIEW COMMISSION")
            i += 1
        elif w == "PUBLIC" and nxt == "HEARING":
            out.append("PUBLIC HEARING HELD")
            i += 1
        elif w in ("REF", "TRANS", "RCM") and nxt:
            out.append({"REF": "REFERRED TO ", "TRANS": "COMMITTED TO ", "RCM": "RECOMMITTED TO "}[w] + cname(nxt))
            i += 1
        elif w == "NOT" and nxt.startswith("REP"):
            c = words[i + 2] if i + 2 < len(words) else ""
            out.append("NOT REPORTED" + (f" BY {cname(c)}" if c else ""))
            i += 2 if c else 1
        elif w.startswith("REP"):
            how = {"/ACA": " WITH COMMITTEE AMENDMENTS", "/SCA": " WITH COMMITTEE AMENDMENTS",
                   "/ACS": " AS A COMMITTEE SUBSTITUTE", "/SCS": " AS A COMMITTEE SUBSTITUTE"}.get(w[3:], "")
            if nxt == "REF" and i + 2 < len(words) and not how:
                out.append(f"REPORTED REFERRED TO {cname(words[i + 2])}")
                i += 2
            else:
                out.append("REPORTED" + how)
        elif FLOOR.match(w):
            out.append("ADVANCED TO THIRD READING")
        elif re.fullmatch(r"2R[AS]C", w):
            out.append("ON THE FLOOR TO AGREE TO THE OTHER HOUSE'S AMENDMENTS")
        elif re.fullmatch(r"2R[AS]G", w):
            out.append("ON THE FLOOR WITH THE GOVERNOR'S CHANGES")
        elif w in ("R/S", "R/A"):
            out.append(f"DELIVERED TO {HOUSE[w[2]].upper()}")
        elif w in ("PA", "PS"):
            h = w[1]
            out.append(("REPASSED " if h in passed else "PASSED ") + HOUSE[h].upper())
            passed.add(h)
        elif w == "PBH":
            out.append("PASSED BOTH HOUSES")
        elif w == "FILE":
            out.append("FILED WITH THE SECRETARY OF STATE")  # a concurrent resolution both houses passed
        elif w == "SUB" and nxt in ("FOR", "BY"):
            other = (bill_refs(comment) or ["another bill"])[0]
            out.append(f"SUBSTITUTED {nxt} {other}")
            i += 1
        elif w == "APP":
            m = re.search(r"c\.\s*(\d+)", comment or "")
            out.append(f"SIGNED CHAP.{m.group(1)}" if m else "SIGNED")
        elif w == "W/LIV":
            out.append("SOME SPENDING ITEMS VETOED")
        elif w == "AV":
            out.append("VETOED")
        elif w == "PV":
            out.append("POCKET VETOED")
        elif w == "CV":
            out.append("CONDITIONALLY VETOED")
        elif w in ("SA", "AA"):
            out.append(f"AMENDED ON THE {HOUSE[w[0]].upper()} FLOOR")
        elif w in ("SS", "AS", "FSS"):
            out.append("FLOOR SUBSTITUTE ADOPTED")
        elif w == "MOTION":
            out.append("MOTION" + (f": {comment.upper()}" if comment else ""))
        elif w == "W":
            out.append("WITHDRAWN FROM CONSIDERATION")
        elif w == "COMB/W":
            out.append(f"COMBINED WITH {(bill_refs(comment) or ['ANOTHER BILL'])[0]} AND WITHDRAWN")
        elif w in ("RCON/V", "RSND/V"):
            out.append("VOTE RECONSIDERED" if w == "RCON/V" else "VOTE RESCINDED")
        elif w == "CONCUR":
            out.append("AGREED TO THE OTHER HOUSE'S AMENDMENTS")
            i += nxt in ("AA", "SA")
        else:
            out.append(w)
        i += 1
    return out


def version_stage(steps, live, resolution=False):
    """How far one bill got, 0-6, from its coded steps in order: (house, token) pairs. A conditional
    veto sends the bill back to both houses; it is with the governor again once they re-pass it.
    Until then it counts as passed both houses in a session still under way (`live`), and as vetoed
    once the session is over, since it died with the veto. A concurrent resolution (a constitutional amendment) never goes
    to the governor: passed by both houses, it is filed with the Secretary of State (stage 3) and goes to the voters."""
    floor, passed, stage = set(), set(), 0
    for h, w in steps:
        if FLOOR.match(w) or re.fullmatch(r"2R[AS][CG]", w):
            floor.add(h)
        elif w in ("REF", "TRANS", "RCM"):
            # Sent (back) to a committee, often Budget or Appropriations after a first one: off the floor.
            floor.discard(h)
        elif w in ("PA", "PS"):
            passed.add(w[1])
        elif w == "PBH":
            stage = 4
        elif w == "APP":
            stage = 5
        elif w in ("AV", "PV"):
            stage = 6
        elif w == "CV":
            stage = 3 if live else 6
        elif w == "FILE" and resolution and len(passed) == 2:
            stage = 3
    if resolution:
        stage = min(stage, 3)
    if stage:
        return stage
    # Passed by both houses but not in the same text (the second house amended it, and the first hasn't
    # agreed to the changes): New Jersey records real passage of both houses as PBH, so this is still
    # one house's bill.
    return 2 if passed else 1 if floor else 0


def status_text(t):
    """A bill's last step as its status: "SUBSTITUTED BY S4307" -> "Substituted by S4307"."""
    if t.startswith("SIGNED"):
        return "Signed into law"
    t = t[:1] + t[1:].lower()
    return re.sub(r"\b([as])(\d+)\b", lambda m: m.group(1).upper() + m.group(2), re.sub(r"\b(senate|assembly)\b", lambda m: m.group(1).capitalize(), t))


# ---- Votes
FLOOR_VOTE = re.compile(r"PASSAGE|CONCUR|OVERRIDE|RECOMMENDATION")
VOTE_CODE = {"N": "N", "No": "N", "A": "B", "Abstain": "B", "": "A"}


def read_votes(session, comms, seats=None):
    """Every bill's floor and committee roll calls: bill -> [[house, "F"/"C", committee, date, yes, no,
    [[member, code], ...]], ...], listing only members who didn't vote yes. Members are "A?Name"."""
    calls = defaultdict(list)  # (bill, house, kind, committee, date, motion) -> [[name, vote], ...]
    action = {}  # a committee roll call's key -> what the committee did ("r/favorably", "Not rep./Aca", "r w/o rec. ACS")
    for house in "AS":
        for year in (session, session + 1):
            path = os.path.join(P.DATA, f"{house}{year}.zip")
            if not os.path.exists(path):
                continue
            z = zipfile.ZipFile(path)
            for name in z.namelist():
                for r in _rows(z, name):
                    if FLOOR_VOTE.search(r.get("Action", "")):
                        calls[(r["Bill"], house, "F", None, iso(r["Session_Date"]), r["Action"])].append(
                            [r["Full_Name"], r["Legislator_Vote"]])
        path = os.path.join(P.DATA, f"C{house}{session}-{session + 1}.zip")
        if os.path.exists(path):
            z = zipfile.ZipFile(path)
            for name in z.namelist():
                for r in _rows(z, name):
                    code = r["Committee_House"]
                    key = (r["Bill_Type"] + r["Bill_Number"], comms.get(code, (code[:1], ""))[0] or house, "C",
                           comms.get(code, ("", code))[1], iso(r["Agenda_Date"]), r["Agenda_Date"] + r["Agenda_Sequence"])
                    calls[key].append([r["Name"], r["LegislatorVote"]])
                    action[key] = (r.get("BillAction") or "").strip()
    out = defaultdict(list)
    for key, votes in calls.items():
        bill, house, kind, comm, date, _ = key
        # A committee that didn't report the bill ("Not rep./Aca": A 441 of 2024, 7-2, read "Approved by"), or reported it
        # without a recommendation: its yeas weren't an approval (vote[7] "H", vote[8] what it did: tracker.html's
        # voteDid()).
        did = (["H", "Held (not reported)|The committee voted but didn't release the bill."] if action.get(key, "").startswith("Not rep")
               else ["H", "Sent on without a recommendation"] if action.get(key, "").startswith("r w/o rec") else [])
        # The same motion twice in a day (a vote taken again) lists each member twice: split them.
        rolls = [[]]
        for name, vote in votes:
            if any(n == name for n, _ in rolls[-1]):
                rolls.append([])
            rolls[-1].append((name, vote))
        for roll in rolls:
            yes = sum(v in ("Y", "Yes") for _, v in roll)
            no = sum(v in ("N", "No") for _, v in roll)
            out[bill].append([house, kind, comm, date, yes, no,
                              [[member_id(house, n, seats or {}), VOTE_CODE.get(v, v)] for n, v in roll if v not in ("Y", "Yes")]] + did)
    return out


# ---- Committee agendas
def _main_bills(z):
    """The session's records from MAINBILL.TXT, by number: bills (A, S) and constitutional amendments (ACR, SCR)."""
    subj_keys = defaultdict(set)
    for r in _rows(z, "BILLSUBJ.TXT"):
        subj_keys[r["BillType"] + r["BillNumber"]].add(r["SubjectKey"])
    main = {}
    for r in _rows(z, "MAINBILL.TXT"):
        # A number held open for a bill not yet introduced (FirstPrime "OPEN", no synopsis, no date: 21 in 2026, A3988,
        # S364 ...): not a bill yet. Its history, if one comes, starts with its introduction, and the synopsis with it.
        if not r["Synopsis"].strip() and not r["IntroDate"].strip() and r["FirstPrime"].strip() in ("OPEN", ""):
            continue
        if r["CurrentStatus"] != "WAPP" and (r["BillType"] in ("A", "S") or is_amendment(r, subj_keys[r["BillType"] + r["BillNumber"]])):
            main[r["BillType"] + r["BillNumber"]] = r
    return main


def agendas(session):
    """Bills on committee agendas: bill -> [["Assembly Health", "2026-11-05T10:00:00"], ...], as New York's
    agendas file has them. Meetings that were canceled or aren't meeting are left out.
    Voting sessions' board lists (Type "Session", CommHouse "A" or "S") are the floor calendars: ["Senate floor", when,
    "floor"], each bill listed for a vote that day (posted 1-6 days ahead). Simple resolutions (AR, SR) aren't records."""
    z = zipfile.ZipFile(os.path.join(P.DATA, f"DB{session}_TEXT.zip"))
    comms = {r["Code"]: (r["House"], r["Description"]) for r in _rows(z, "COMMITTEE.TXT")}
    off = {(r["CommHouse"], r["Date"], r["Time"]) for r in _rows(z, "AGENDAS.TXT") if r["Status"] != "Scheduled"}
    # (A canceled voting session: its day, whatever time the board list gives.)
    off_days = {(r["CommHouse"], r["Date"]) for r in _rows(z, "AGENDAS.TXT") if r["Type"] == "Session" and r["Status"] != "Scheduled"}
    # Only the site's records: the voting sessions' boards also list joint and concurrent resolutions that aren't
    # constitutional amendments (AJR103, ACR144 of 2026), which the site leaves out.
    kept = set(_main_bills(z))
    # The committee aide's address for written testimony, as COMMITTEE.TXT's Phone column prints it ("(609)847-3865 or
    # e-mail: OLSAideAJU@njleg.org"; 52 of 57 committees in 2026): profile.js's testify "Email the committee" row.
    emails = {r["Code"]: m.group(0) for r in _rows(z, "COMMITTEE.TXT")
              for m in [re.search(r"[\w.+-]+@njleg\.org", r.get("Phone") or "", re.I)] if m}
    # Meetings whose online "Register to Testify" form is open (fetch.py's registrations(): [code, date parameter,
    # type]): the form's address goes on the meeting ({"reg"}), linked in place of the email (2026-12-03, the owner).
    try:
        with open(os.path.join(P.DATA, "registrations.json")) as f:
            regs = {(c, d): t for c, d, t in json.load(f)}
    except (OSError, ValueError):
        regs = {}
    out = defaultdict(list)
    for r in _rows(z, "BAGENDA.TXT"):
        floor = r["Type"] == "Session"
        house, name = (r["CommHouse"], "floor") if floor else comms.get(r["CommHouse"], ("", ""))
        if house not in HOUSE or (r["CommHouse"], r["Date"], r["Time"]) in off:
            continue
        if floor and ((r["CommHouse"], r["Date"]) in off_days or r["BillType"] in ("AR", "SR")):
            continue
        m = re.match(r"(\d+):(\d+) ([AP])M", r["Time"])
        hour = (int(m.group(1)) % 12 + (12 if m.group(3) == "P" else 0)) if m else 0
        entry = [f"{HOUSE[house]} {name}", f"{iso(r['Date'])}T{hour:02d}:{int(m.group(2)) if m else 0:02d}:00"] + (["floor"] if floor else [])
        extra, dp = {}, f"{entry[1][:10]}-{entry[1][11:]}"
        if not floor and emails.get(r["CommHouse"]):
            extra["email"] = emails[r["CommHouse"]]
        if not floor and (r["CommHouse"], dp) in regs:
            extra["reg"] = f"https://www.njleg.gov/live-proceedings/{dp}/{r['CommHouse']}/{regs[(r['CommHouse'], dp)]}/register-to-testify"
        if extra:
            entry.append(extra)
        bill = r["BillType"] + r["BillNumber"]
        if bill not in kept:
            continue
        if entry not in out[bill]:
            out[bill].append(entry)
    return dict(out)


def videos(session):
    """Recordings of past committee meetings (states/nj/videos.py, data/nj/videos_<session>.json: the media archive's
    meetings with video, matched to BAGENDA.TXT's by committee, day and time): bill -> [["2026-10-05", "Senate Budget and
    Appropriations", "https://www.njleg.gov/archived-media/2026/SBA-meeting-list/media-player?committee=SBA&agendaDate=
    2026-10-05-10:00:00&agendaType=M&av=V"], ...]; a meeting recorded in sound only (most of 2026's: 197 of 210) with
    "audio" after, its player's av=A. Voting sessions are left out."""
    try:
        have = json.load(open(os.path.join(P.DATA, f"videos_{session}.json")))
        z = zipfile.ZipFile(os.path.join(P.DATA, f"DB{session}_TEXT.zip"))
    except (OSError, ValueError, zipfile.BadZipFile):
        return {}
    rec = {(code, e[0]): e for code, es in have.items() if not code.startswith("_") for e in es
           if len(e) == 4 and e[2] in ("V", "A") and e[3] and e[1] == "M"}
    comms = {r["Code"]: (r["House"], r["Description"]) for r in _rows(z, "COMMITTEE.TXT")}
    kept = set(_main_bills(z))
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = defaultdict(list)
    for r in _rows(z, "BAGENDA.TXT"):
        house, name = comms.get(r["CommHouse"], ("", ""))
        m = re.match(r"(\d+):(\d+) ([AP])M", r["Time"])
        if r["Type"] == "Session" or house not in HOUSE or not m:
            continue
        day = iso(r["Date"])
        param = f"{day}-{int(m.group(1)) % 12 + (12 if m.group(3) == 'P' else 0):02d}:{m.group(2)}:00"
        e = rec.get((r["CommHouse"], param))
        bill = r["BillType"] + r["BillNumber"]
        if not e or day >= today or bill not in kept:
            continue
        url = (f"https://www.njleg.gov/archived-media/{day[:4]}/{r['CommHouse']}-meeting-list/media-player?committee="
               f"{r['CommHouse']}&agendaDate={param}&agendaType=M&av={e[2]}")
        x = [day, f"{HOUSE[house]} {name}", url] + (["audio"] if e[2] == "A" else [])
        if x not in out[bill]:
            out[bill].append(x)
    return {k: sorted(v) for k, v in out.items()}


# ---- Sponsors' parties, from each session's roster (filled by load_session).
_PARTIES = {}


def parties(session, recs):
    """Party ("D" or "R") for each sponsor as the records name them, keyed by (house, name)."""
    return _PARTIES.get(session, {})


def load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time,
    delegation sponsor names)."""
    path = os.path.join(P.DATA, f"DB{session}_TEXT.zip")
    z = zipfile.ZipFile(path)
    fetched = "{}-{:02d}-{:02d} {:02d}:{:02d}".format(*max(i.date_time for i in z.infolist())[:5])
    comms = {r["Code"]: (r["House"], r["Description"]) for r in _rows(z, "COMMITTEE.TXT")}
    subj_names = {r["SubjAbbrev"]: r["Description"] for r in _rows(z, "SUBJHEADINGS.TXT")}

    roster = {}
    for r in _rows(z, "ROSTER.TXT"):
        roster[(r["House"],) + name_key(r["LastName"], r["Firstname"])] = (int(r["District"] or 0), r["Party"])

    def seat(house, sponsor):
        last, _, first = sponsor.partition(",")
        return roster.get((house,) + name_key(last, first.strip()), (0, ""))

    main = _main_bills(z)
    hist = defaultdict(list)
    for r in _rows(z, "BILLHIST.TXT"):
        hist[r["BillType"] + r["BillNumber"]].append(r)
    for h in hist.values():
        h.sort(key=lambda r: int(r["Sequence"] or 0))
    spons = defaultdict(list)
    for r in _rows(z, "BILLSPON.TXT"):
        if r["Status"] != "W":
            spons[r["BillType"] + r["BillNumber"]].append(r)
    for s in spons.values():
        s.sort(key=lambda r: int(r["Sequence"] or 0))
    subjects = defaultdict(list)
    for r in _rows(z, "BILLSUBJ.TXT"):
        subjects[r["BillType"] + r["BillNumber"]].append(subj_names.get(r["SubjectKey"], r["SubjectKey"]))
    # The current session's voters are tied to their seats, so the page can show how each legislator
    # voted; earlier sessions' seats were held by others, so their voters keep their names.
    votes = read_votes(session, comms, seat_ids(z) if session == CURRENT else None)

    # A substitution as the file words it, by the bill that was replaced ("SUB BY A4046") and the one that took its
    # place ("SUB FOR S3303"), each naming the other in its Comment. Read again where the file slips (2026-12-08,
    # docs/data-traps.md):
    # - Both sides "SUB BY": A4046 of 2024 "SUB BY S3303 (2R)", then passed the Senate and became chapter 40, and S3303
    #   "SUB BY A4046"; also A4860 / S2160. A bill that passes that house after its "SUB BY" took the other's place.
    # - The other bill's number mistyped: S466 of 2018 "SUB FOR S2430" for A2430 (which says "SUB BY S466" that day),
    #   A4882 "SUB FOR A3474" for S3474. The bill named, an unrelated one, was joined to the record (S2430, with its
    #   identical A3311, to S466's). A number whose own substitution doesn't name the bill back, where exactly one
    #   bill's substitution that day does, is that bill's.
    def sub_rows(p):
        return [(i, h) for i, h in enumerate(hist.get(p, [])) if h["Action"].startswith(("SUB FOR", "SUB BY"))]
    day_of = lambda h: (h["DateAction"] or "").split()[0]
    named = defaultdict(set)  # (bill named, day) -> the bills whose substitution names it that day
    for p in main:
        for _, h in sub_rows(p):
            for q in bill_refs(h["Comment"])[:1]:
                named[(q, day_of(h))].add(p)
    fixed = {}
    for p in main:
        for i, h in sub_rows(p):
            h = dict(h)
            q = (bill_refs(h["Comment"]) or [""])[0]
            if q and p not in {b for _, x in sub_rows(q) for b in bill_refs(x["Comment"])[:1]}:
                back = named.get((p, day_of(h)), set()) - {p}
                if len(back) == 1:
                    h["Comment"] = re.sub(rf"\b{q}\b", next(iter(back)), h["Comment"], count=1)
            if h["Action"].startswith("SUB BY"):
                word = {"A": "PA", "S": "PS"}.get(h["House"])
                if any(word in x["Action"].split() for x in hist[p][i + 1:] if x["House"] == h["House"]):
                    h["Action"] = "SUB FOR" + h["Action"][6:]
            fixed[(p, i)] = h
    for (p, i), h in fixed.items():
        hist[p][i] = h

    # Union-find over identical bills and substitutions.
    parent = {p: p for p in main}

    def find(p):
        while parent[p] != p:
            parent[p] = parent[parent[p]]
            p = parent[p]
        return p

    def union(a, b):
        if a in parent and b in parent:
            parent[find(a)] = find(b)

    for p, m in main.items():
        for q in bill_refs(m["IdenticalBillNumber"]):
            union(p, q)
        for h in hist[p]:
            if h["Action"].startswith(("SUB FOR", "SUB BY")):
                for q in bill_refs(h["Comment"]):
                    union(p, q)
    groups = defaultdict(list)
    for p in main:
        groups[find(p)].append(p)

    # Each bill's history in New York's wording, and the coded steps behind it.
    vers = {}
    for p, m in main.items():
        passed, actions, steps = set(), [], []
        for h in hist[p]:
            d = iso(h["DateAction"])
            for w in h["Action"].split():
                steps.append((h["House"] if h["House"] in HOUSE else p[0], w, d))
            for text in decode(h["Action"], h["Comment"], comms, passed):
                actions.append([d, text])
        sp = spons[p]
        primes = [r["Sponsor"] for r in sp if r["Type"] == "P"]
        cos = [person(r["Sponsor"]) for r in sp if r["Type"] != "P"]
        status = m["CurrentStatus"]
        in_comm = status in comms and comms[status][0] in HOUSE
        if in_comm:
            desc = f"In {HOUSE[comms[status][0]]} committee"
        elif re.fullmatch(r"2R[AS]G", status):
            desc = f"Back on the {HOUSE[status[2]]} floor with the governor's changes"
        elif re.fullmatch(r"2R[AS]C", status):
            desc = f"On the {HOUSE[status[2]]} floor, to agree to the {HOUSE['S' if status[2] == 'A' else 'A']}'s changes"
        elif "CR" in p[:3] and status == "FSS":
            desc = "Passed both houses; filed with the Secretary of State"
        elif m["GovernorAction"].strip() in ("AV", "PV"):
            desc = "Vetoed" if m["GovernorAction"].strip() == "AV" else "Pocket vetoed"
        elif re.fullmatch(r"2R[AS]", status):
            desc = f"On the {HOUSE[status[2]]} floor"
        else:
            desc = status_text(next((t for _, t in reversed(actions)), "INTRODUCED"))
        vers[p] = {
            "p": p,
            "sponsor": person(primes[0]) if primes else "",
            "district": seat(p[0], primes[0])[0] if primes else 0,
            # Other prime sponsors come first, then co-sponsors.
            # The other prime sponsors come first among the co-sponsors; "primes" says how many there are.
            "cosponsors": [person(n) for n in primes[1:]] + cos,
            "primes": len(primes),
            "cosp": max(0, len(primes) - 1) + len(cos),
            "statusDesc": desc,
            "committee": comms[status][1] if in_comm else None,
            "actions": actions,
            "_steps": steps,
            "_stage": version_stage([(h, w) for h, w, _ in steps], session >= CURRENT, len(p) > 1 and p[1:3] == "CR"),
            "_sub": status == "SUB",
        }
    # The bill that took another's place, when its own history doesn't say so: S4347 of 2018 "SUB BY A6123" on 2020-01-13,
    # A6123's history silent (it passed the Senate that day, chapter 352). Its "SUBSTITUTED FOR S4347" goes before that
    # day's passage in the house of the substitution, so History words S4347's line from the lead's side ("Took the place
    # of the other house's version") instead of naming the record's own bill (2026-12-08, test/wording_check.js).
    for p, h in [(p, h) for p in main for h in hist[p] if h["Action"].startswith("SUB BY")]:
        for q in bill_refs(h["Comment"])[:1]:
            acts = vers.get(q, {}).get("actions")
            if acts is None or any(re.fullmatch(rf"SUBSTITUTED (?:FOR|BY) {p}", t) for _, t in acts):
                continue
            d, house = iso(h["DateAction"]), HOUSE.get(h["House"], "").upper()
            at = next((i for i, (x, t) in enumerate(acts) if x > d or (x == d and re.fullmatch(rf"(?:RE)?PASSED {house}", t))), len(acts))
            acts.insert(at, [d, f"SUBSTITUTED FOR {p}"])

    _PARTIES[session] = {(p[0], person(r["Sponsor"])): seat(p[0], r["Sponsor"])[1]
                         for p in main for r in spons[p] if seat(p[0], r["Sponsor"])[1] in ("D", "R")}

    vpath = os.path.join(P.DATA, f"vetoes_{session}.json")
    vetoes = json.load(open(vpath)) if os.path.exists(vpath) else {}

    def veto_memo(members, steps):
        """{year, signer, text, kind} for a bill with a veto message: the governor on the day of the veto."""
        m = next((vetoes[p] for p in members if p in vetoes), None)
        if not m:
            return None
        day = max((d for _, w, d in steps if w in ("AV", "CV", "PV", "W/LIV") and d), default="")
        return {"year": int(day[:4]) if day else session, "signer": P.governor_on(day) if day else "",
                "text": m["text"], "kind": m["kind"]}

    recs, index = [], {}
    for members in groups.values():
        live = sorted(members, key=lambda p: (-rank(vers[p]["_stage"]), vers[p]["_sub"],
                                              -len(vers[p]["actions"]), p))
        lead, lm = vers[live[0]], main[live[0]]
        steps = [(h, w, d) for p in live for h, w, d in vers[p]["_steps"]]
        stage = max((vers[p]["_stage"] for p in live), key=rank)
        passed = {w[1] for _, w, _ in steps if w in ("PA", "PS")}
        # Each version's own passages ("S", "A", "SA"): passed both houses only where one version did (the owner,
        # 2026-12-05). Identical bills whose Senate copy passed the Senate and Assembly copy the Assembly, neither
        # substituted in the other house, stay at passed one house, the lead's own ("stalledPair"; states/twins.py's
        # stalled()).
        passes = {p: "SA" if rank(vers[p]["_stage"]) >= rank(3) else "".join(h for h in "SA" if any(w == f"P{h}" for _, w, _ in vers[p]["_steps"]))
               for p in live}
        halt = passed >= {"S", "A"} and "SA" not in passes.values()
        if halt:
            passed = set(passes[live[0]])
        passed_in = None
        if stage == 2:
            last_pass = max((d, w) for _, w, d in steps if w in ("PA", "PS") and w[1] in passed)
            passed_in = HOUSE[last_pass[1][1]]
        # Passed both houses in different versions (2026-11-29, the shared "differ"): a version back on the first house's
        # floor to agree to the other house's changes (status 2RAC / 2RSC); "differ" is the house that changed it.
        agree_st = next((main[p]["CurrentStatus"] for p in live if re.fullmatch(r"2R[AS]C", main[p]["CurrentStatus"] or "")), None)
        differ = ("A" if agree_st[2] == "S" else "S") if stage == 2 and agree_st else None
        if differ:
            passed_in = HOUSE[differ]

        def dates(test, mode="last"):
            ds = sorted({d for h, w, d in steps if test(h, w) and d})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        chapter = next((int(main[p]["ChapterLaw"]) for p in live if main[p]["ChapterLaw"].isdigit()), None)
        comm_codes = [w2 for p in live for h in hist[p] for w1, w2 in zip(h["Action"].split(), h["Action"].split()[1:])
                      if w1 in ("REF", "TRANS", "RCM") and w2 in comms]
        comm_list = sorted({f"{comms[c][0]} · {comms[c][1]}" for c in comm_codes if comms[c][0] in HOUSE})
        comm_names = {comms[c][1] for c in comm_codes}
        subj = sorted({s for p in live for s in subjects[p]})
        title = re.sub(r"\*+$", "", lm["Synopsis"]).strip()

        topics = []
        for k, (label, cset, sre, _) in P.TOPICS.items():
            if comm_names & cset or any(sre.search(s) for s in subj) or (k in P.TOPIC_WORDS and P.TOPIC_WORDS[k].search(title)):
                topics.append(k)
        # Constitutional amendments are the concurrent resolutions, tagged here and only here (never a bill).
        resolution = live[0][1:3] == "CR"
        topics = (["const"] if resolution else []) + [t for t in topics if t != "const"]

        # Each version's first committee in its own house, and whether the bill got out of it.
        first_comms = []
        for p in live:
            own = [(i, w2) for i, h in enumerate(hist[p]) if h["House"] == p[0]
                   for w1, w2 in zip(h["Action"].split(), h["Action"].split()[1:]) if w1 == "REF" and w2 in comms]
            if own:
                i0, code = own[0]
                left = any(h["House"] == p[0] and re.search(r"\bREP|\b2R[AS]\b", h["Action"]) and not h["Action"].startswith("NOT")
                           for h in hist[p][i0 + 1:])
                first_comms.append((p[0], comms[code][1], left))
        main_topic = next((t for _, name, _ in first_comms for t in topics if name in P.TOPICS[t][1]), topics[0] if topics else "")

        acts = [a for p in live for a in vers[p]["actions"]]
        fate = ("passed" if any(t.startswith("REPORTED") for _, t in acts) else
                "defeated" if any(t.startswith("NOT REPORTED") for _, t in acts) else
                "amended" if any(t.startswith("AMENDED") for _, t in acts) else "none")
        # A committee often votes on both identical bills at one meeting: keep one of each.
        all_votes, seen = [], set()
        # (Each vote of a bill other than the lead says whose it is: vote[9], states/twins.py's of_bill().)
        for v in sorted((v if p == live[0] else TW.of_bill(v, p) for p in live for v in votes.get(p, [])), key=lambda v: v[3]):
            key = tuple(v[:6])
            if key not in seen:
                seen.add(key)
                all_votes.append(v)
        intro = min((iso(main[p]["IntroDate"]) for p in live if main[p]["IntroDate"]), default="")
        action_dates = [d for d, _ in acts if d]

        rec = {
            "nums": live,
            "base": members,
            # Earlier versions: last session's, and (OldBillNumber) the one before that.
            "prev": {(session - 2, q) for p in members for q in bill_refs(main[p]["LastSessionFullBillNumber"])}
                    | {(session - 4, q) for p in members for q in bill_refs(main[p]["OldBillNumber"])},
            "title": title,
            "summary": "",
            "act": "",
            "lawCode": "",
            "law": None,
            "laws": [],
            "comms": comm_list,
            "topics": topics,
            "places": [],
            "narrow": P.narrow_kind(title),
            "commFate": fate,
            "mainTopic": main_topic,
            "local": "local" in topics,
            "senDeleg": False,
            "asmDeleg": False,
            "budget": False,
            "passedS": "S" in passed,
            "passedA": "A" in passed,
            "program": None,
            "stage": stage,
            "passedIn": passed_in,
            "differ": differ,
            "chapter": chapter if stage == 5 else None,
            "veto": None,
            "memo": "",
            # The governor's veto message (states/nj/vetoes.py), absolute or conditional.
            "vetoMemo": veto_memo(members, steps),
            "comm": lead["committee"] if stage == 0 else None,
            # A few bills carry no dates at all; they count from the session's start.
            "first": min(filter(None, [intro] + action_dates), default=f"{session}-01-01"),
            "last": max(action_dates, default=intro or f"{session}-01-01"),
            "cosp": max(vers[p]["cosp"] for p in live),
            # Key dates: on the floor, passed the Senate, passed the Assembly, died (not recorded),
            # sent to the governor (the day it passed both houses), signed, vetoed (not conditionally).
            "keyDates": [
                dates(lambda h, w: bool(FLOOR.match(w)), "first"),
                dates(lambda h, w: w == "PS", "all"),
                dates(lambda h, w: w == "PA", "all"),
                "",
                dates(lambda h, w: w == "PBH"),
                dates(lambda h, w: w == "APP"),
                # A conditional veto isn't the end of a bill while the Legislature can still accept the changes, so then it
                # shows only in the list of actions; once the session is over and the bill died with it (stage 6), its day
                # is the veto's (2026-12-01: 47 conditional vetoes of 2018-25 had no veto day; BILLHIST's CV line and
                # MAINBILL's GovernorDateOfAction agree on every one). A veto followed by the governor's approval belongs
                # to another bill in the record (A4006 of 2020-21, vetoed, and A4975, its new version, signed): it isn't
                # this law's, so the law doesn't read as passed over a veto.
                "" if dates(lambda h, w: w == "APP") > dates(lambda h, w: w in ("AV", "PV"))
                else dates(lambda h, w: w in ("AV", "PV") or (stage == 6 and w == "CV")),
            ],
            "votes": all_votes,
            "firstComms": first_comms,
            "vers": [{**{k: v for k, v in vers[p].items() if not k.startswith("_")}, "passes": passes[p]} for p in live],
            # (Each copy's own facts for the panel, states/roadfacts.py's copy_facts(): its passages in its own house, its
            # committee report in the other ("REP" steps), no resets or other-house votes read here.)
            **({"stalledPair": [[q, q[0], sorted({d for h, w, d in vers[q]["_steps"] if w == f"P{q[0]}" and d}), "",
                                 next(([d, "REPORTED"] for h, w, d in vers[q]["_steps"] if h != q[0] and w.startswith("REP") and d
                                       and d > max((d2 for h2, w2, d2 in vers[q]["_steps"] if w2 == f"P{q[0]}" and d2), default="9")), 0), [], 0]
                                for q in live if passes[q]][:2]} if halt else {}),
        }
        for p in members:
            index[p] = len(recs)
        recs.append(rec)
    settle(recs, [], (path,))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}

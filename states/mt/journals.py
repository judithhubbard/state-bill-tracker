"""Members' floor votes for Montana's archive sessions (2023), read from the House and Senate Journals.

The archive (api.legmt.gov archive/v1) gives each floor vote's tally (yesVotes, noVotes, voteSeq "H1436") but not who
voted how. The Legislature's journals do: a PDF a legislative day for each house, with a text layer,
https://archive.legmt.gov/bills/2023/HJrnl/HJ0057.pdf (House, legislative day 57) and .../SJrnl/SJ0057.pdf (Senate).
archive.legmt.gov has no robots.txt (it answers with an HTML page); Montana's pace is kept anyway: one request at a time,
ten seconds apart (fetch.py's get_pdf()), a few minutes a run. Each journal's text (pdftotext -layout) is saved once,
journals/H057.txt (they never change); a day with no journal (404) is noted in journals/asked.json and not asked again.

A roll call in the journal:
    HB 2 - Representative Jones moved HB 2 do pass. Motion carried as follows:
    Yeas: Anderson, Barker, ..., Mr. Speaker.
    Total 68
    Nays: Abbott, ..., Zephyr.
    Total 32
    Voted absentee: Nicol, Aye; Fern, No.
    Excused: Fern, Nicol.
    Total 2
    Absent or not voting: None.
    Total 0
Second reading is in the Committee of the Whole ("... moved HB 2 do pass", "... moved HB 127 be concurred in"), third
reading a list ("HB 403 passed as follows:", "SB 21, concurred in as follows:", "SB 30, not concurred in as follows:").
Names are last names, with an initial for namesakes ("Smith F", "Hinkle C", "Regier K") and "Mr. Speaker" / "Mr.
President"; members who voted absentee are in the yeas or nays and also among the excused. Page headers ("STATE
INTERNET/BBS COPY 3 / HOUSE JOURNAL / FIFTY-SEVENTH LEGISLATIVE DAY - March 22, 2023") can fall inside a list, and a
name can be split across lines ("Smith\\nT", "Sheldon-\\nGalloway").

`read()` turns a journal's text into roll calls, each with its bill and whether it is the bill's own question (second
reading's "do pass" / "be concurred in", third reading, concurring in the other house's amendments, conference reports,
the governor's amendments) or another motion (amendments, "do not pass", indefinite postponement, cloture, procedural
motions: left out, as the current system's are). `index()` keeps the bill's own roll calls whose groups each number their
"Total N" (or, when only the excused or absent are off, whose names cover every seat once), with names resolved to
members (`resolver()`: the house's members by last name and initial, "Mr. Speaker" and "Mr. President" by position);
the converter (convert.py's `journal_votes()`) ties each to the archive's floor vote with the same house, day, bill, yeas
and nays, and the members to seats; a name not tied to a member stays "H?Smith". `districts()` reads members' districts
the archive's list lacks from the journals themselves (the first day's roll by district; "vacant due to the resignation
of Doug Flament").
"""
import json, os, re, time
from collections import Counter, defaultdict

BASE = "https://archive.legmt.gov/bills/{year}/{h}Jrnl/{h}J{day:04d}.pdf"
DAYS = 90  # the Constitution's limit on a regular session's legislative days
HOUSES = ("H", "S")
SEATS = {"H": 100, "S": 50}


def _load(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _save(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)
    os.replace(tmp, path)


def todo(folder):
    """[(house, day)] not yet saved or known missing, in order."""
    out = os.path.join(folder, "journals")
    asked = _load(os.path.join(out, "asked.json"), {}) or {}
    return [(h, d) for d in range(1, DAYS + 1) for h in HOUSES
            if not os.path.exists(os.path.join(out, f"{h}{d:03d}.txt")) and f"{h}{d:03d}" not in asked]


def fetch(year, folder, get_pdf, pdf_text, minutes):
    """Save each journal's text for at most `minutes`; returns how many are still to read. A 404 (no journal that day:
    the session ended before day 90) is noted and not asked again; a failed request is asked on the next run."""
    out = os.path.join(folder, "journals")
    os.makedirs(out, exist_ok=True)
    asked_path = os.path.join(out, "asked.json")
    asked = _load(asked_path, {}) or {}
    stop_at = time.time() + minutes * 60
    left = todo(folder)
    got = 0
    for h, d in list(left):
        if time.time() > stop_at:
            break
        key = f"{h}{d:03d}"
        body = get_pdf(BASE.format(year=year, h=h, day=d), missing=True)
        if body is None:
            break  # the time limit, or a failure: try again next run
        left.remove((h, d))
        if body == b"":
            asked[key] = "404"
            _save(asked, asked_path)
            continue
        txt = pdf_text(body) if body.startswith(b"%PDF") else ""
        if not txt.strip():
            asked[key] = "no text"
            _save(asked, asked_path)
            continue
        with open(os.path.join(out, key + ".txt"), "w") as f:
            f.write(txt)
        got += 1
    print(f"{year}: journals: {got} read now, {len(left)} still to read", flush=True)
    return len(left)


# ---------------------------------------------------------------- reading

MONTHS = {m: i for i, m in enumerate(("January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"), 1)}
PAGE_BREAK = re.compile(r"^\s*(?:STATE INTERNET/BBS COPY\s+)?\d+\s*$|^\s*(?:HOUSE|SENATE) JOURNAL\s*$|"
                        r"^\s*[A-Z-]+(?: [A-Z-]+)* LEGISLATIVE DAY - [A-Z][a-z]+ \d{1,2}, \d{4}\s*$")
# A group's names, its period and its total; "Nays: None." can come without its "Total 0" (HB 106 of 2023, House,
# January 10) and "Excused: Stewart Peregoy" without its period (HB 183, January 20).
GROUP = r"(?P<{0}>[^:]*?)\.?(?:\s*Total (?P<{0}_n>\d+))?"
# (HB 52 of 2023, House, January 12: "Nays: Hawk, Kerr-Carpenter. Total 2" then a stray "Nays: None. Total 0".)
EMPTY = r"(?:\s*(?:Yeas|Nays): None\.\s*Total 0)*"
# ("Voted absentee None." without its colon: HB 115 of 2023, House, January 30.) The last group ends at its total, or
# at its period when it has none.
ROLL = re.compile(r"Yeas: " + GROUP.format("y") + r"\s*Nays: " + GROUP.format("n") + EMPTY +
                  r"\s*Voted absentee:? (?P<abs>[^:]*?)\.?(?:\s*Total \d+)?\s*Excused: " + GROUP.format("x") +
                  r"\s*Absent or not voting: (?P<a>[^:]*?)(?:\.?\s*Total (?P<a_n>\d+)|\.)", re.S)
BILL = r"(?P<bill>[HS][BJ]) (?P<num>\d+)"


def flat(txt):
    """(the journal's date, its text without page headers, lines joined, paragraphs kept apart by a blank line)."""
    m = re.search(r"\b(" + "|".join(MONTHS) + r") (\d{1,2}), (\d{4})\b", txt)
    day = f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}" if m else None
    out = ""
    for l in txt.replace("\f", "\n").split("\n"):
        if PAGE_BREAK.match(l):
            continue
        l = l.strip()
        if re.match(BILL + r"\b", l) and out and not out.endswith("\n"):
            out += "\n\n"  # a line opening with a bill's number starts a paragraph ("... manner:" / "HB 59 passed as follows:")
        if not l:
            if out and not out.endswith("\n\n"):
                out += "\n\n" if not out.endswith("\n") else "\n"
            continue
        if re.search(r"[A-Za-z]-\n*$", out[-6:]):
            out = out.rstrip("\n") + l  # "Sheldon-" / "Galloway", across a page break too ("Seekins-" ... "Crowe")
        else:
            out += (" " if out and not out.endswith("\n") else "") + l
    out = re.sub(r"\bMr\.\s+(Speaker|President)\b", r"Mr_\1", out)
    return day, out


def names(group):
    g = re.sub(r"\s+", " ", group or "").strip()
    if not g or g == "None":
        return []
    return [x.strip() for x in g.split(",") if x.strip()]


OTHER = re.compile(r"\bbe amended\b|amendment (?:not )?adopted|indefinitely postpone|\bdo not\b|\bnot be\b|reconsider|"
                   r"suspend|re-?referred|\brefer|\bplaced?\b|\btaken? from\b|segregat|\btabled?\b|committee of the whole report|"
                   r"rise and report|previous question|special order|appointed|dissolved|be returned|recall|withdraw|"
                   r"\bmotion to\b|\bbe printed\b|\blay\b|\blaid\b|cloture|\bbe not\b|passed for the day|point of order|\bappeal|adjourn", re.I)


def motion_of(before):
    """(bill, kind, the motion's paragraph) from the text before a roll call: kind "own" (the bill's own question:
    second reading's do pass / be concurred in, third reading, concurring in the other house's amendments, conference
    reports, the governor's amendments), "other" (amendments, indefinite postponement, "do not" motions, procedural
    motions), or None when no bill is named."""
    paras = [re.sub(r"\s+", " ", p).strip() for p in before.split("\n\n") if p.strip()]
    # The last paragraph opening with a bill's number ("HB 2 - Representative Tuss moved HB 2, second reading copy, be
    # amended with HB2-O001.", "HB 403 passed as follows:"), with what follows it ("Amendment not adopted as follows:").
    at = next((i for i in range(len(paras) - 1, -1, -1) if re.match(BILL + r"\b", paras[i])), None)
    if at is None or len(paras) - at > 3:
        return None, None, " ".join(paras[-2:])
    para = " ".join(paras[at:])
    m = re.match(BILL, para)
    bill = f"{m.group('bill')}{int(m.group('num'))}"
    # "HB 301 - Thereupon, the Senate reverted to the original motion of Senator Usher which failed": the bill's own.
    tail = re.split(r" ?[-\u2013] ", para, 1)[-1]
    return bill, ("other" if OTHER.search(tail) and not re.search(r"reverted to the original motion", tail) else "own"), para


# The journal's sections: a roll call under SECOND READING OF BILLS is a second-reading vote, under THIRD READING a
# third-reading one; others (conference committees, special orders, motions, messages from the governor) say neither.
SECTION = re.compile(r"(?:^|\n)(SECOND|THIRD) READING(?: OF BILLS)?\b|(?:^|\n)(?:FREE CONFERENCE COMMITTEE|CONFERENCE COMMITTEE|"
                     r"SPECIAL ORDERS OF THE DAY|MOTIONS|MESSAGES FROM THE GOVERNOR|UNFINISHED BUSINESS|ANNOUNCEMENTS)\b")


def read(txt):
    """A journal's roll calls: [{"day", "bill", "kind", "reading" ("2nd", "3rd" or None, from the section), "motion",
    "y", "n", "absentee", "x", "a", "totals"}], names as the journal writes them ("Smith F", "Mr_Speaker")."""
    day, t = flat(txt)
    heads = [(h.start(), "2nd" if h.group(1) == "SECOND" else "3rd" if h.group(1) == "THIRD" else None)
             for h in SECTION.finditer(t)]
    out, last = [], 0
    for m in ROLL.finditer(t):
        before = t[last:m.start()]
        last = m.end()
        reading = ([r for at, r in heads if at < m.start()] or [None])[-1]
        bill, kind, para = motion_of(before)
        if not bill and out and out[-1]["bill"] and re.match(r"Thereupon, the (?:House|Senate) reverted to the original motion", para):
            bill, kind = out[-1]["bill"], "own"  # (SB 54 of 2023, Senate, January 23: after an amendment's roll call)
        out.append({"day": day, "bill": bill, "kind": kind, "reading": reading, "motion": para[-300:],
                    "y": names(m.group("y")), "n": names(m.group("n")), "absentee": re.sub(r"\s+", " ", m.group("abs")).strip(),
                    "x": names(m.group("x")), "a": names(m.group("a")),
                    "totals": {g: (int(m.group(g + "_n")) if m.group(g + "_n") else None) for g in ("y", "n", "x", "a")}})
    return out


def districts(folder):
    """Members' districts as the journals give them: the first legislative day's roll ("House District 41 Paul Green",
    "Senate District 1 - Mike Cuffe") and the seats of members who resigned ("... the term for House District 29, vacant
    due to the resignation of Doug Flament."): {"H": {name: district}, "S": {...}}. The archive's member list has no
    district for a few members (Paul Green, Mallerie Stromswold and Doug Flament of the House in 2023)."""
    out = {"H": {}, "S": {}}
    path = os.path.join(folder, "journals")
    for f in sorted(os.listdir(path)) if os.path.isdir(path) else []:
        m = re.fullmatch(r"([HS])(\d{3})\.txt", f)
        if not m:
            continue
        h = m.group(1)
        with open(os.path.join(path, f)) as fh:
            txt = fh.read()
        if m.group(2) == "001":
            for x in re.finditer(r"^\s*(?:House|Senate) District (\d+)(?: -)? (.+?)\s*$", txt, re.M):
                out[h].setdefault(_norm(x.group(2)), int(x.group(1)))
        for x in re.finditer(r"(?:House|Senate) District (\d+), vacant due to the resignation of ([A-Z][^.,]+?)\.",
                             re.sub(r"\s+", " ", txt)):
            out[h].setdefault(_norm(x.group(2)), int(x.group(1)))
    return out


def district_of(roll, h, name):
    """A member's district from the first day's roll: the same name, else the only one with that last name."""
    r = roll.get(h) or {}
    n = _norm(name)
    if n in r:
        return r[n]
    last = n.split()[-1]
    ds = [d for k, d in r.items() if k.split()[-1] == last]
    return ds[0] if len(ds) == 1 else None


# ---------------------------------------------------------------- matching

def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[-_]", " ", re.sub(r"['.]", "", s.lower()))).strip()


def resolver(members, h):
    """A function: a journal's name in house h ("Smith F", "Stewart Peregoy", "Mr_Speaker") -> the member's id, or None.
    members: the converter's {id: {"name", "house", "position", ...}} (the archive's member list)."""
    # The house's members, then members the list gives no house (no standing committees: Gayle Lammers in 2023).
    pools = [{i: m for i, m in members.items() if m.get("house") == h},
             {i: m for i, m in members.items() if not m.get("house")}]
    cache = {}

    def match(mine, j):
        if j in ("Mr_Speaker", "Mr_President"):
            want = "Speaker" if j == "Mr_Speaker" else "President"
            return [i for i, m in mine.items() if (m.get("position") or "") == want]
        toks = _norm(j).split()
        initial = toks[-1] if len(toks) > 1 and len(toks[-1]) == 1 else None
        last = " ".join(toks[:-1] if initial else toks)
        ok = lambda m: not initial or _norm(m["name"]).startswith(initial)
        # The whole last name first ("Galloway" is Steven Galloway, not Lola Sheldon-Galloway), then its end.
        return [i for i, m in mine.items() if _norm(m["name"]).split(" ", 1)[-1] == last and ok(m)] or \
            [i for i, m in mine.items() if (" " + _norm(m["name"])).endswith(" " + last) and ok(m)]

    def find(j):
        if j in cache:
            return cache[j]
        ids = match(pools[0], j) or match(pools[1], j)
        cache[j] = ids[0] if len(ids) == 1 else None
        return cache[j]
    return find


def absentees(text):
    """"Fern, Aye; Keenan, Nicol, No" -> {"Fern": "Y", "Keenan": "N", "Nicol": "N"}; None if unreadable."""
    out = {}
    if not text or text == "None":
        return out
    for part in text.split(";"):
        bits = [b.strip() for b in part.split(",") if b.strip()]
        if len(bits) < 2 or bits[-1] not in ("Aye", "No"):
            return None
        for b in bits[:-1]:
            out[b] = "Y" if bits[-1] == "Aye" else "N"
    return out


def _check(r, seats=None):
    """Why a roll call's names can't be kept, or None: every group must number its "Total N", each name appear once
    among the yeas, nays and those not voting, and each absentee voter be in the group of the vote they cast."""
    voted = r["y"] + r["n"]
    off = [g for g in ("y", "n", "x", "a") if len(r[g]) != (r["totals"][g] if r["totals"][g] is not None else -1 if r[g] else 0)]
    if off:
        # Kept when only the excused or absent are off and every seat is named once (HB 224 of 2023, House, January 30:
        # 100 yeas, then "Excused: None. Total 2"), as elsewhere on the site.
        named = voted + not_voting(r)
        if "y" in off or "n" in off or not seats or len(named) != seats or len(set(named)) != seats:
            return f"{off[0]} count"
    if len(set(voted + not_voting(r))) != len(voted + not_voting(r)):
        return "named twice"
    return None


def not_voting(r):
    """The excused who didn't vote absentee, and the absent."""
    return [x for x in r["x"] if x not in r["y"] and x not in r["n"]] + r["a"]


STATS = Counter()


def index(folder, members):
    """{bill: {(house, day, yeas, nays): [(reading, [[member id or "H?Name", "N"/"A"], ...]), ...]}}: each saved journal's roll calls
    on a bill's own question whose names add up, in the journal's order (so two votes with one tally on one day are
    given out in order). Names not tied to a member stay "H?Smith"."""
    out = defaultdict(lambda: defaultdict(list))
    STATS.clear()
    path = os.path.join(folder, "journals")
    for f in sorted(os.listdir(path)) if os.path.isdir(path) else []:
        m = re.fullmatch(r"([HS])(\d{3})\.txt", f)
        if not m:
            continue
        h = m.group(1)
        find = resolver(members, h)
        with open(os.path.join(path, f)) as fh:
            txt = fh.read()
        calls = read(txt)
        STATS["roll calls not read"] += txt.count("Yeas:") - len(calls)
        for r in calls:
            STATS["roll calls"] += 1
            if r["kind"] != "own":
                STATS["other motions" if r["bill"] else "no bill named"] += 1
                continue
            why = _check(r, SEATS[h])
            if why:
                STATS[f"dropped: {why}"] += 1
                continue
            ab = absentees(r["absentee"])
            if ab is None or any(x not in (r["y"] if how == "Y" else r["n"]) for x, how in ab.items()):
                # The "Voted absentee" line only notes how the excused voted; the groups are the record (HB 96 of 2023,
                # House, January 24: "Smith F, Windy Boy, No." with Smith F among the 97 yeas, which number their total
                # and the archive's tally; HB 334, February 13: "Stewart Perego").
                STATS["absentee line disagrees with the groups (kept)"] += 1
            listed = [[find(x) or f"{h}?{x.replace('_', ' ')}", "N"] for x in r["n"]] + \
                     [[find(x) or f"{h}?{x.replace('_', ' ')}", "A"] for x in not_voting(r)]
            unknown = [x for x in r["y"] + r["n"] + r["x"] + r["a"] if not find(x)]
            if unknown:
                STATS["names not tied to a member"] += len(unknown)
                STATS.update(f"unknown {h} {x}" for x in unknown)
            out[r["bill"]][(h, r["day"], len(r["y"]), len(r["n"]))].append((r["reading"], listed))
            STATS["kept"] += 1
    return out

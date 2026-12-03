"""Washington's bills (downloaded by states/wa/fetch.py from the Legislature's web services) in the shape build_data.py
reads. Each bill is one record under its number ("HB1003"); substitutes ("SHB 1003", "E2SSB 5001") are versions of it.

The history lines are plain English and kept as written, except the steps the site's rules use, which are put in the
shared wording ("REFERRED TO HOUSING", "REPORTED", "PASSED HOUSE", "SIGNED"...). The lines don't say which house acted:
committee steps carry the committee's acronym ("HSG - Majority; do pass."), floor votes match a roll call (which names
its house), and otherwise the bill is in its house of origin until it passes, then in the other one. A bill a committee
approves goes to that house's Rules Committee, which decides which bills reach the floor (shown as in the Rules
Committee, like Texas's Calendars); "X file" is Rules' list of bills it won't move.

Joint resolutions ("HJR4200", "SJR8201") propose constitutional amendments: they pass each house by two-thirds, the
Speaker and President sign them, and they're filed with the Secretary of State for the voters, never the governor.
"""
import glob, html, json, os, re
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from states.wa import profile as P, vetoes as V
from states.undated import settle
from states import twins as TW
from states import floorcal

HOUSE = {"S": "Senate", "H": "House"}
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
VOTE_CODE = {"Nay": "N", "Absent": "A", "Excused": "E"}


def folder(session):
    return os.path.join(P.DATA, str(session))


def sessions():
    return sorted(int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
                  if glob.glob(os.path.join(f, "bills", "*.json")))


def text(x):
    return re.sub(r"\s+", " ", html.unescape(x or "")).strip()


def committees(session):
    """Committee name and acronym -> (house, name), from that biennium's committee list."""
    try:
        rows = json.load(open(os.path.join(folder(session), "committees.json")))
    except (OSError, ValueError):
        rows = []
    out = {}
    for c in rows:
        h = "S" if c.get("Agency") == "Senate" else "H"
        name = text(c.get("Name"))
        out[name.lower()] = (h, name)
        if c.get("Acronym"):
            out[c["Acronym"].upper()] = (h, name)
    return out


def members(session):
    """Member id -> {name, last, house, district, party}, from that biennium's member list."""
    try:
        rows = json.load(open(os.path.join(folder(session), "sponsors.json")))
    except (OSError, ValueError):
        rows = []
    return {m["Id"]: {"name": text(f"{m.get('FirstName', '')} {m.get('LastName', '')}"), "last": text(m.get("LastName")),
                      "house": "S" if m.get("Agency") == "Senate" else "H", "district": int(m.get("District") or 0),
                      "party": (m.get("Party") or "")[:1]} for m in rows}


PASS = re.compile(r"^(?:Third reading, passed|Passed final passage)(?: as recommended by conference committee)?; yeas, (\d+); nays, (\d+)", re.I)
FAILED = re.compile(r"^(?:Third reading, failed|Failed to pass)", re.I)
# At the end of a biennium's first session, a bill that passed its first house but not the second goes back to the first
# house's Rules Committee for third reading: its passage is undone, and that house has to pass it again (like New York's
# January reset). HB 1001-type bills still in their first house are "reintroduced and retained in present status".
RETURNED = re.compile(r"^By resolution, returned to (House|Senate) Rules Committee for third reading", re.I)
REFER = re.compile(r"^(?:First reading, )?(?:referred|And refer|Referred) to (.+?)\.?$", re.I)
REPORT = re.compile(r"^(?:([A-Z&]{2,6}) - )?Majority;.*\bdo pass\b", re.I)


def comm_name(name):
    """A committee name as a history line writes it, without "the", a subcommittee's prefix or the introduction note."""
    name = re.sub(r"^(?:the )?", "", re.sub(r"\s*\(Not Officially read.*$", "", name.strip()))
    return re.sub(r"^.* Subcommittee to ", "", name)


def where_to(name, comms):
    """A committee name in a history line -> (house, name), or None. Subcommittees count as their committee."""
    name = comm_name(name)
    return comms.get(name.lower()) or comms.get(name.lower().replace(" and ", " & "))


def report_signatures(session, comms):
    """Bill -> its committee reports' signatures, from data/wa/<session>/signatures.json (states/wa/texts.py: each
    committee's own report names who signed each recommendation): [{"house", "committee", "acted", "groups"}], one per
    committee action (a committee's section is repeated in later reports; the latest report's copy is kept)."""
    try:
        cache = json.load(open(os.path.join(folder(session), "signatures.json")))
    except (OSError, ValueError):
        return {}
    best = {}
    for name, doc in sorted(cache.items(), key=lambda x: x[1].get("date") or ""):
        for s in doc.get("sections") or []:
            if not s.get("acted"):
                continue  # (no "Committee Activity" line gave the action's day)
            hit = comms.get(s["committee"].lower())
            proper = hit[1] if hit and hit[0] == s["house"] else s["committee"].title().replace(" And ", " and ")
            best[(doc["bill"], s["house"], proper, s["acted"])] = dict(s, committee=proper)
    out = {}
    for (bill, *_), s in sorted(best.items()):
        out.setdefault(bill, []).append(s)
    return out


def steps_of(bill, d, comms):
    origin = "H" if bill.startswith("H") else "S"
    other = {"H": "S", "S": "H"}
    rolls = [{"date": (r.get("VoteDate") or "")[:10], "house": "S" if r.get("Agency") == "Senate" else "H",
              "yeas": int((r.get("YeaVotes") or {}).get("Count") or 0)} for r in d.get("rollCalls", [])]
    vote_house = {(r["date"], r["yeas"]): r["house"] for r in rolls}
    house, out = origin, []
    # The history repeats lines (once per version) and isn't in date order: by date, each line once, in the file's order
    # within a day.
    seen, hist = set(), []
    for h in d["history"]:
        k = ((h.get("ActionDate") or "")[:10], text(h.get("HistoryLine")))
        if k not in seen:
            seen.add(k)
            hist.append(h)
    hist.sort(key=lambda h: (h.get("ActionDate") or "")[:10])
    # A few histories stop early (HB 2134 of 2023-24, the transportation budget, ends in committee though ESHB 2134
    # became law): a version's current status that's newer than the history is added, and a status "C 310 L 24"
    # (chapter 310, 2024 Laws) means it became law.
    last = max(((h.get("ActionDate") or "")[:10] for h in hist), default="")
    for v in d.get("versions") or []:
        cs = v.get("CurrentStatus") or {}
        if isinstance(cs, dict) and (cs.get("ActionDate") or "")[:10] > last:
            m = re.match(r"C (\d+) L (\d\d)$", cs.get("Status") or "")
            if m:
                if cs.get("PartialVeto") == "true":
                    hist.append({"ActionDate": cs["ActionDate"], "HistoryLine": "Governor partially vetoed."})
                # A veto after the session goes to the next session, which can override it: SB 5017 and SB 5810 of
                # 2021-22, vetoed March 31, 2022, are chapters 4 and 3 of 2023 Laws, and their history (this biennium's)
                # never says so. A chapter on a vetoed bill means the veto was overridden.
                elif cs.get("Veto") == "true" and any(re.match(r"Governor vetoed", text(h.get("HistoryLine"))) for h in hist):
                    hist.append({"ActionDate": cs["ActionDate"],
                                 "HistoryLine": f"Veto overridden in the 20{m.group(2)} session."})
                hist.append({"ActionDate": cs["ActionDate"], "HistoryLine": f"Chapter {m.group(1)}, 20{m.group(2)} Laws."})
            elif cs.get("HistoryLine"):
                hist.append({"ActionDate": cs["ActionDate"], "HistoryLine": cs["HistoryLine"]})
            last = (cs.get("ActionDate") or "")[:10]
    for h in hist:
        day, line = (h.get("ActionDate") or "")[:10], text(h.get("HistoryLine"))
        if not line:
            continue
        t = line
        m = PASS.match(line)
        if m:
            house = vote_house.get((day, int(m.group(1))), house)
            t = f"PASSED {HOUSE[house].upper()}"
            out.append((day, house, t, line))
            # After passing its first house a bill goes to the other one; a later passage (concurrence, conference)
            # leaves it with the house that voted.
            if house == origin and not any(x[2] == f"PASSED {HOUSE[other[origin]].upper()}" for x in out):
                house = other[origin]
            continue
        conc = re.match(r"^(House|Senate) (concurred|receded|refuses|adopted|insists|grants|appoints)", line)
        if conc:
            house = "H" if conc.group(1) == "House" else "S"
        # "Rules Committee relieved of further consideration.  On motion, referred to Ways & Means." sends the bill back
        # to a committee, not to the floor (SB 5659 of 2025-26, on the 2026 session's first day).
        r = REFER.match(re.sub(r"^Rules Committee relieved of further consideration[.;]\s*(?:On motion, )?(?=referred to )", "",
                               line, flags=re.I))
        if r:
            hit = where_to(r.group(1), comms)
            if re.match(r"Rules\b", r.group(1)):
                t = "REFERRED TO RULES"
            elif hit:
                house = hit[0]
                t = f"REFERRED TO {hit[1].upper()}"
            else:
                # A committee the biennium's list doesn't name (renamed or merged since: 2023's "Community Safety, Justice,
                # & Reentry", 2025's "Business, Financial Services & Trade") is still a referral, in the bill's house.
                t = f"REFERRED TO {comm_name(r.group(1)).upper()}"
        elif RETURNED.match(line):
            house = "H" if RETURNED.match(line).group(1).lower() == "house" else "S"
            t = "REFERRED TO RULES"
        # Not the end-of-session "Returned to House Rules 3.": bookkeeping for every bill left on the floor calendar.
        elif re.match(r"^Passed to Rules Committee for (?:second|third) reading|^(?:By resolution, )?[Rr]eturned to (?:(?:House|Senate) )?Rules Committee|"
                      r'^(?:House|Senate) Rules "X" file', line):
            t = "REFERRED TO RULES"
        elif REPORT.match(line):
            acr = REPORT.match(line).group(1)
            if acr and acr.upper() in comms:
                house = comms[acr.upper()][0]
            t = "REPORTED"
        elif re.match(r"^(?:Rules Committee relieved of further consideration\.\s+)?Placed on (?:second|third) reading", line, re.I) or \
                re.match(r"^Rules Committee relieved of further consideration", line):
            t = "PLACED ON FLOOR"
        elif FAILED.match(line):
            t = "FAILED"
        elif line.startswith("Delivered to Governor"):
            t = "DELIVERED TO GOVERNOR"
        # "Governor partially vetoed." stays as written (the chapter line marks it law), so the veto shows.
        elif re.match(r"^Governor signed|^Chapter \d+, \d+ Laws|^Without Governor's signature|^Became law", line):
            t = "SIGNED"
        elif re.match(r"^Governor vetoed", line):
            t = "VETOED"
        elif re.match(r"^(?:Speaker|President) signed", line):
            t = "ENROLLED"
        out.append((day, house, t, line))
    return out


def both_agreed(origin, rolls):
    """Whether the two houses passed the same text, from the passage roll calls: the second house's passage without
    amendments, the first house's final passage after agreeing to the other's amendments, or a conference report
    both houses passed. "Final Passage as Amended by the House" alone leaves the Senate's agreement to come."""
    passes = sorted((r for r in rolls if re.search(r"final passage", r["motion"], re.I)), key=lambda r: r["date"])
    if len({r["house"] for r in passes}) < 2:
        return False
    last = passes[-1]
    # The first house passing it again on third reading (a bill restarted in the second year) is starting over.
    if last["house"] == origin and re.search(r"reading", last["motion"], re.I):
        return False
    if re.search(r"conference", last["motion"], re.I):
        return len({r["house"] for r in passes if re.search(r"conference", r["motion"], re.I)}) == 2
    if re.search(r"as amended by the", last["motion"], re.I):
        return False
    return True


def is_reset(day, line, session):
    """An end-of-session return in the biennium's first year (in the second the bill simply dies)."""
    return bool(RETURNED.match(line)) and day[:4] == str(session)


def since_reset(steps, session):
    """The steps after the first year's end-of-session return: passages before it no longer count."""
    i = max((i for i, (dd, _, _, a) in enumerate(steps) if is_reset(dd, a, session)), default=-1)
    return steps[i + 1:]


def stage_of(steps, live, agreed=False, session=0):
    texts = [t for _, _, t, _ in steps]
    if "SIGNED" in texts:
        return 5
    if "VETOED" in texts:
        return 6
    if "DELIVERED TO GOVERNOR" in texts:
        return 4
    passed = {h for _, h, t, _ in since_reset(steps, session) if t.startswith("PASSED")}
    # Passed both houses: the Speaker and President signed it, or the roll calls show both passed the same text.
    if "ENROLLED" in texts or (len(passed) == 2 and agreed):
        return 3
    if passed:
        return 2
    return 1 if where(steps)[1] == "floor" else 0


def where(steps):
    """(house, "committee"/"floor"/"desk", committee) the bill is in now."""
    house, place, comm = None, "desk", None
    for _, h, t, _ in steps:
        house = house or h
        if t.startswith("REFERRED TO"):
            house, place, comm = h, "committee", "Rules" if t == "REFERRED TO RULES" else None
            if comm is None:
                comm = t[len("REFERRED TO "):]
        elif t == "PLACED ON FLOOR":
            house, place, comm = h, "floor", None
        elif t.startswith("PASSED"):
            place, comm = "desk", None
    return house, place, comm


# ---- The same bill in earlier bienniums. Bills come back under new numbers and the data doesn't link them, so: an
# earlier bill with the same short description ("Mail-in ballot watermarks") whose description and title share at least
# 60% of their words (40% with the same prime sponsor). Up to two bienniums back.
_EARLIER = {}
_SKIP = {"the", "and", "act", "relating", "concerning", "that", "with", "for", "under", "section", "this", "providing"}


# ---- Companions as one record (2026-11-30, as Virginia's: states/twins.py). Members file the same bill in both houses;
# each version's "Companions" names the other house's ({"BillId": "SB 5303", "Status": "Ssubst for"}: where the companion
# stands, here that the Senate bill took this one's place), always both ways: 203 pairs of 2021-22, 501 of 2023-24, 578
# of 2025-26 (most bills name none). The one that passes usually replaces the other on the second house's floor, so most
# pairs are a law and a bill that stopped in committee.
def companions(d):
    """The numbers a bill's versions name as its companion in the same biennium ("SB 5303" -> "SB5303")."""
    out = set()
    for v in d.get("versions") or []:
        c = v.get("Companions") or {}
        c = c.get("Companion") if isinstance(c, dict) else None
        for x in (c if isinstance(c, list) else [c] if c else []):
            m = re.match(r"\s*[A-Z0-9]*?([HS][BJ]R?)\s*(\d+)\s*$", x.get("BillId") or "")
            if m and x.get("Biennium", "") in ("", v.get("Biennium", "")):
                out.add(m.group(1) + m.group(2))
    return out


def read_bill(f):
    """A bill's file without an initiative of the same number. The web service answers a number with every measure that
    has it, so bills/HB2081.json of 2023-24 holds Initiative 2081 ("HI 2081", "SI 2081": parental rights, passed by the
    Legislature in March 2024, Chapter 4) beside HB 2081 (home equity sharing, which died in Rules): the record showed the
    initiative's title and law as the House bill's (HB 2081, 2109, 2111, 2113, 2117, 2124 of 2023-24; found 2026-11-30
    by pairing HB 2081 with its companion SB 5968, whose words it didn't share). Initiatives aren't bills: left out."""
    d = json.load(open(f))
    bill = lambda x: not re.match(r"[HS]I\b", x.get("BillId") or "")
    for k in ("versions", "history", "rollCalls"):
        d[k] = [x for x in d.get(k) or [] if bill(x)]
    return d


def _session(session):
    if session not in _EARLIER:
        out = {}
        for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
            d = read_bill(f)
            top = (d.get("versions") or [{}])[-1]
            short = text(top.get("ShortDescription")).upper()
            if not short:
                continue
            words = set(re.findall(r"[a-z0-9]{3,}", f"{text(top.get('LongDescription'))} {text(top.get('LegalTitle'))}".lower())) - _SKIP
            prime = next((x.get("Id") for x in d.get("sponsors") or [] if x.get("Type") == "Primary"), top.get("PrimeSponsorID"))
            out[os.path.basename(f)[:-5]] = (short, words, prime)
        _EARLIER[session] = out
    return _EARLIER[session]


def earlier(session, bill):
    out = set()
    me = _session(session).get(bill)
    if not me or len(me[1]) < 5:
        return out
    for y in (session - 2, session - 4):
        if not os.path.isdir(folder(y)):
            continue
        best = None
        for other, (short, words, prime) in _session(y).items():
            if short != me[0]:
                continue
            j = len(me[1] & words) / max(1, len(me[1] | words))
            if j >= 0.6 or (j >= 0.4 and prime and prime == me[2]):
                if not best or j > best[0]:
                    best = (j, other)
        if best:
            out.add((y, best[1]))
    return out


_VETOES = {}


def veto_memo(session, p, stage, steps):
    """The governor's letter (states/wa/vetoes.py, from the governor's veto archive), in the biennium's two years: a
    whole veto's on the vetoed bill (and a law passed over it), a partial veto's on the law (kind "line-item")."""
    if stage not in (5, 6):
        return None
    for year in (session, session + 1):
        if year not in _VETOES:
            _VETOES[year] = V.messages(year)
        m = _VETOES[year].get(p)
        if not m or (m["kind"] == "line-item") != (stage == 5 and not any(t == "VETOED" for _, _, t, _ in steps)):
            continue
        day = next((d for d, _, t, a in steps if t == "VETOED" or a.startswith("Governor partially vetoed")), "") or f"{year}-12-31"
        out = {"year": int(day[:4]), "signer": P.governor_on(day), "text": m["text"]}
        if m["kind"] == "line-item":
            out["kind"] = "line-item"
        if m.get("ocr"):  # a scanned letter (SB 5693 of 2022): the page says so and links it
            out.update(ocr=True, url=m["url"])
        return out
    return None


def load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    live = session >= CURRENT
    comms = committees(session)
    # Committee names as written ("REFERRED TO HOUSING" -> "Housing").
    proper = {n.upper(): n for _, n in comms.values()}
    who = members(session)
    files = sorted(glob.glob(os.path.join(folder(session), "bills", "*.json")))
    stamp = max((os.path.getmtime(f) for f in files), default=0)
    fetched = datetime.fromtimestamp(stamp, ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    seat_of = seats(session)

    def member(mid, name):
        return seat_of.get(mid) or f"{who.get(mid, {}).get('house', '?')}?{name}"

    signed = report_signatures(session, comms)
    # A report's signer ("Wilson, C.", "Ortiz-Self") -> "S:9|C. Wilson": the seat of the house's member with that last
    # name (and initial), "S|C. Wilson" for a member with no seat in that house now (a past biennium; one who left, or
    # moved to the other house: Alvarado and Hunt, representatives in 2025, senators since), else "S?Name". The member
    # list is the biennium's (one record per house a member sat in); members it no longer names (Caldier, who left the
    # House in 2025) are looked up in the other bienniums' lists.
    by_last = {}
    for k, s in enumerate([session] + sorted({x for x in sessions() if x != session}, key=lambda x: abs(x - session))):
        try:
            rows = json.load(open(os.path.join(folder(s), "sponsors.json")))
        except (OSError, ValueError):
            continue
        found = {}
        for m in rows:
            h, last, first = "S" if m.get("Agency") == "Senate" else "H", text(m.get("LastName")).lower(), text(m.get("FirstName"))[:1].lower()
            for key in ((h, last), (h, last, first)):
                if k == 0 or key not in by_last:
                    found.setdefault(key, set()).add(m.get("Id") if k == 0 else None)
        for key, ids in found.items():
            by_last.setdefault(key, set()).update(ids)

    def signer(h, x):
        m = re.match(r"(.+?), ([A-Z])\.$", x)
        key = (h, m.group(1).lower(), m.group(2).lower()) if m else (h, x.lower())
        shown = f"{m.group(2)}. {m.group(1)}" if m else x
        ids = by_last.get(key, set())
        if len(ids) != 1:
            return f"{h}?{shown}"
        seat = seat_of.get(next(iter(ids)))
        return f"{seat}|{shown}" if seat and seat[0] == h else f"{h}|{shown}"

    recs, index, links = [], {}, {}
    for f in sorted(files, key=lambda f: (os.path.basename(f)[:2], int(re.sub(r"\D", "", os.path.basename(f)) or 0))):
        p = os.path.basename(f)[:-5]
        d = read_bill(f)
        vers = d.get("versions") or []
        links[p] = companions(d)
        if not vers:
            continue
        top = vers[-1]
        origin, other = p[0], ("S" if p[0] == "H" else "H")
        amendment = p[1:3] == "JR"  # a joint resolution proposing a constitutional amendment
        steps = steps_of(p, d, comms)
        rolls = [{"house": "S" if r.get("Agency") == "Senate" else "H", "date": (r.get("VoteDate") or "")[:10],
                  "motion": r.get("Motion") or ""} for r in d.get("rollCalls", [])]
        stage = stage_of(steps, live, both_agreed(origin, rolls), session)
        if amendment:
            stage = min(stage, 3)  # goes to the voters, not the governor
        texts = [t for _, _, t, _ in steps]
        passed = {h for _, h, t, _ in since_reset(steps, session) if t.startswith("PASSED")}
        if stage >= 3:
            passed = {"S", "H"}
        last_pass = max(((dd, h) for dd, h, t, _ in since_reset(steps, session) if t.startswith("PASSED")), default=None)
        # The end-of-session return that undid a passage (the page's "reset"; keyDates[3], as New York's).
        reset = max((dd for i, (dd, _, _, a) in enumerate(steps) if is_reset(dd, a, session)
                     and any(t.startswith("PASSED") for _, _, t, _ in steps[:i])), default="")
        passed_in = HOUSE[last_pass[1]] if stage == 2 and last_pass else None
        # Passed both houses in different versions (2026-12-03, the shared "differ"): both houses passed it (since any
        # first-year return) and the passage roll calls don't show the same text (`both_agreed()`: the second house
        # amended it and the first hasn't passed it again; "House refuses to concur in Senate amendments", "Senate refuses
        # to recede and insists on its position": HB 1923 of 2025-26). "differ" is the house that passed it last (whose
        # changes the other must agree to); "conf", conferees or a conference committee named since.
        differ = last_pass[1] if stage == 2 and not amendment and passed >= {"S", "H"} and last_pass else None
        in_conf = bool(differ) and any(re.search(r"conference|conferees", a, re.I) and dd >= last_pass[0]
                                       for dd, _, _, a in since_reset(steps, session))
        now_house, place, committee = where(steps)
        now_house = now_house or origin
        committee = proper.get(committee, committee.title() if committee and committee != "Rules" else committee)
        refs = [(h, proper.get(t[len("REFERRED TO "):], t[len("REFERRED TO "):].title())) for _, h, t, _ in steps
                if t.startswith("REFERRED TO") and t != "REFERRED TO RULES"]
        comm_names = {c for _, c in refs}
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        title = text(top.get("ShortDescription")) or text(top.get("LongDescription"))
        about = text(top.get("LongDescription"))
        topics = [k for k, (label, cset, _, _) in P.TOPICS.items()
                  if comm_names & cset or (k in P.TOPIC_WORDS and P.TOPIC_WORDS[k].search(title + " " + about))]
        if amendment:
            topics.insert(0, "const")
            title = "Constitutional amendment: " + title[:1].upper() + title[1:]  # "Investment/LTSS accounts" 
        own = [c for h, c in refs if h == origin]
        first_comms = []
        if own:
            i0 = next(i for i, (_, h, t, _) in enumerate(steps) if h == origin and t.startswith("REFERRED TO") and t != "REFERRED TO RULES")
            left = any(h == origin and (t == "REPORTED" or t.startswith("PASSED")) for _, h, t, _ in steps[i0 + 1:])
            first_comms.append((origin, own[0], left))
        raw = [a for _, _, _, a in steps]
        fate = ("passed" if "REPORTED" in texts else
                "held" if own and any(re.search(r'Rules "X" file', a) for a in raw) else "none")
        spons = d.get("sponsors") or []
        prime = next((s for s in spons if s.get("Type") == "Primary"), spons[0] if spons else None)
        names = [(s.get("Agency"), who.get(s.get("Id"), {}).get("name") or text(f"{s.get('FirstName', '')} {s.get('LastName', '')}"))
                 for s in spons]
        sponsor = names[spons.index(prime)][1] if prime else (text(top.get("Sponsor")).strip("()") or "—")
        cos = [n for s, (_, n) in zip(spons, names) if s is not prime]
        for s in spons:
            m = who.get(s.get("Id"))
            if m and m["party"] in ("D", "R"):
                _PARTIES.setdefault(session, {})[("S" if s.get("Agency") == "Senate" else "H", m["name"])] = m["party"]
        if stage == 0 and committee:
            desc = f"In {HOUSE[now_house]} committee"
        elif stage <= 1 and place == "floor":
            desc = f"On the {HOUSE[now_house]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {passed_in}", 3: "Passed both houses", 4: "On the governor's desk",
                    5: "Signed into law", 6: "Vetoed"}[stage]
        else:
            desc = raw[-1] if raw else "Filed"

        def dates(test, mode="last"):
            ds = sorted({dd for dd, h, t, a in steps if test(h, t, a) and dd})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        votes = []
        for r in d.get("rollCalls", []):
            # Passage votes only; amendment votes ("12  Braun  Pg 3 Ln 4") aren't the bill's.
            if not re.search(r"final passage", r.get("Motion") or "", re.I):
                continue
            h = "S" if r.get("Agency") == "Senate" else "H"
            vs = (r.get("Votes") or {}).get("Vote") or []
            vs = vs if isinstance(vs, list) else [vs]
            roll = [(v.get("MemberId"), v.get("Name"), v.get("VOte") or v.get("Vote")) for v in vs]
            votes.append([h, "F", None, (r.get("VoteDate") or "")[:10],
                          int((r.get("YeaVotes") or {}).get("Count") or 0), int((r.get("NayVotes") or {}).get("Count") or 0),
                          [[member(mid, nm), VOTE_CODE[v]] for mid, nm, v in roll if v in VOTE_CODE]])
        # The committees' reports, with who signed each recommendation (kind "R": signatures, not votes; never counted
        # as votes). [house, "R", committee, day, signed for passing, signed "do not pass", [[signer, wording], ...]].
        for s in signed.get(p, []):
            votes.append([s["house"], "R", s["committee"], s["acted"],
                          sum(len(ns) for w, ns in s["groups"] if w.startswith("do pass")),
                          sum(len(ns) for w, ns in s["groups"] if w == "do not pass"),
                          [[signer(s["house"], x), w] for w, ns in s["groups"] for x in ns]])
        votes.sort(key=lambda v: v[3])
        action_dates = [dd for dd, _, _, _ in steps if dd]
        chap = next((re.match(r"Chapter (\d+)", a).group(1) for a in raw if re.match(r"Chapter \d+, \d+ Laws", a)), None)
        prime_m = who.get(prime.get("Id")) if prime else None
        ver = {"p": p, "sponsor": sponsor, "district": (prime_m or {}).get("district") or 0,
               "cosponsors": cos, "primes": 1, "cosp": len(cos), "statusDesc": desc,
               "committee": committee if place == "committee" and stage in (0, 2) else None,
               "actions": [[dd, t] for dd, _, t, _ in steps]}
        rec = {
            "nums": [p], "base": [p], "prev": earlier(session, p),
            "title": title, "summary": "", "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bbudget\b|appropriations", title, re.I)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": passed_in, "differ": differ, "conf": in_conf,
            "chapter": int(chap) if chap and stage == 5 else None,
            "veto": None, "memo": "", "vetoMemo": veto_memo(session, p, stage, steps),
            "simText": f"{title}. {about}. {text(top.get('LegalTitle'))}",
            "comm": committee if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(cos),
            # Key dates: on the floor, passed the Senate, passed the House, the end-of-session return that undid a
            # passage, sent to the governor, signed, vetoed.
            "keyDates": [
                dates(lambda h, t, a: h == origin and t in ("REPORTED", "PLACED ON FLOOR"), "first"),
                dates(lambda h, t, a: t == "PASSED SENATE", "all"),
                dates(lambda h, t, a: t == "PASSED HOUSE", "all"),
                reset,
                dates(lambda h, t, a: t == "DELIVERED TO GOVERNOR"),
                dates(lambda h, t, a: t == "SIGNED"),
                dates(lambda h, t, a: t == "VETOED"),
            ],
            "votes": votes, "firstComms": first_comms, "vers": [ver],
        }
        index[p] = len(recs)
        recs.append(rec)
    recs, index = TW.pair_up("wa", session, links, recs, index)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


def agendas(session):
    """Bills on upcoming committee agendas (states/wa/fetch.py): bill -> [["House Housing", "2026-01-20T08:00:00"], ...],
    and floor calendars (fetch.py's floor_calendars(), states/floorcal.py): the House Floor Calendar and the Senate Flash
    Calendar list the bills that can come up that day, "listed" (House bills wait on it for weeks)."""
    try:
        out = json.load(open(os.path.join(folder(session), "agendas.json")))
    except (OSError, ValueError):
        out = {}
    try:
        cals = json.load(open(os.path.join(folder(session), "floor.json")))
    except (OSError, ValueError):
        cals = {}
    since = floorcal.since(P.TIMEZONE)
    for c in cals.values():
        if c["day"] >= since:
            for b in c["bills"]:
                floorcal.add(out, b, floorcal.entry(c["house"], f"{c['day']}T00:00:00", listed=True))
    return out


_PARTIES = {}


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


def seats(session):
    """Member id -> seat id ("S:21", "H:21a"), from data/wa/contacts_<session>.json (states/wa/contacts.py)."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    if not os.path.exists(path):
        return {}
    return {p["id"]: sid for sid, p in json.load(open(path))["people"].items() if p.get("id")}

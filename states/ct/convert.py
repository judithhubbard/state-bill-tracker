"""Connecticut's bills (downloaded by states/ct/fetch.py from the General Assembly's FTP server) in the shape
build_data.py reads. One session a year, with the year's special sessions' bills (specials()); House and Senate bills only.

The history lines are kept as written except the steps the site's rules use. Committees are joint (both houses'
members), so a referral belongs to the house the bill is in; floor steps name their house ("HOUSE PASSED", "SEN.
PASSED, HO. AMEND. SCH.", "FAV. RPT., TAB. FOR CAL., SEN."). A Public Act number comes when a bill passes both houses,
before the governor acts (HB 7004 of 2025 got one and was vetoed), so it marks passing both houses, not a law; only
"SIGNED BY GOVERNOR" does. The files have no votes; floor roll calls come from the journals (states/ct/journals.py),
committee votes from the committees' tally sheets (states/ct/tally.py).

Constitutional amendments are House and Senate joint resolutions (HJ, SJ) "proposing an amendment to the State
Constitution"; other resolutions (nominations, claims, ratifying federal amendments) are left out. They never go to the
governor. Adopted by three-fourths of each house's members, one goes to the voters at the next general election; adopted
by a majority but less ("HOUSE ADOPTED, BUT NOT BY THE NECESSARY 3/4THS"), it has to be adopted again by the Legislature
elected next, then goes to the voters (Constitution of Connecticut, Art. XII).
"""
import csv, glob, io, json, os, re
from collections import Counter
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from states.ct import profile as P
from states.ct import vetoes as V
from states import special as SP
from states.undated import settle

HOUSE = {"S": "Senate", "H": "House"}
CURRENT = datetime.now(ZoneInfo(P.TIMEZONE)).year
TODAY = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")


def folder(session):
    return os.path.join(P.DATA, str(session))


def sessions():
    return sorted(int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
                  if os.path.exists(os.path.join(f, "bill_info.csv")))


def rows(session, name):
    path = os.path.join(folder(session), f"{name}.csv")
    if not os.path.exists(path):
        return []
    raw = open(path, "rb").read()
    # Mostly UTF-8, but a few Windows-1252 bytes (0x96, a dash, in 2026's bill_info): decode as one or the other.
    try:
        body = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        body = raw.decode("cp1252", "replace")
    # 2023 and before (the archive's flat files) write dates "1/23/2023"; later years "2024-02-29 00:00:00".
    return [{k.strip(): _iso((v or "").strip()) for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(body))]


def _iso(v):
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})((?: .*)?)", v)
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}{m.group(4)}" if m else v


def titled(t):
    """ "AN ACT CONCERNING ABSENTEE VOTING FOR ALL ..." -> "Absentee voting for all ..." """
    t = re.sub(r"^AN ACT\s+(?:CONCERNING|REGARDING|RELATING TO|ESTABLISHING|IMPLEMENTING|MAKING|ADOPTING|PROHIBITING|REQUIRING|AUTHORIZING)?\s*", "", t.strip(), flags=re.I)
    t = t.rstrip(".").lower()
    t = re.sub(r"\b(connecticut|hartford|new haven|bridgeport|stamford|waterbury|norwalk|danbury|uconn|covid|dss|dcf|dmv)\b",
               lambda m: m.group(1).upper() if len(m.group(1)) <= 4 else m.group(1).title(), t)
    return t[:1].upper() + t[1:]


AMENDMENT = re.compile(r"^RESOLUTION (?:(?:PROPOSING|APPROVING) (?:AN? )?(?:AMENDMENTS? TO THE (?:STATE )?CONSTITUTION|(?:STATE )?CONSTITUTIONAL AMENDMENTS?)"
                       r"|AMENDING THE (?:STATE )?CONSTITUTION)\b", re.I)


_SPECIALS = {}


def specials(session):
    """A special session's bills are in the year's own files under another session number (bill_info's sess_num: 2025's
    regular session is 185, November 2025's special session 189, its HB 8001-8004): {"HB08001": its place in the year, 1}."""
    if session not in _SPECIALS:
        nums = {r["bill_num"]: int(r["sess_num"]) for r in rows(session, "bill_info") if (r.get("sess_num") or "").isdigit()}
        count = Counter(nums.values())
        regular = max(count, key=count.get) if count else 0
        places = {n: k for k, n in enumerate(sorted(n for n in count if n > regular), 1)}
        _SPECIALS[session] = {b: places[n] for b, n in nums.items() if n in places and b[:2] in ("HB", "SB", "HJ", "SJ")}
    return _SPECIALS[session]


def number(session, raw):
    """"HB05001" -> "HB5001"; a special session's, "HB08001" of 2025 -> "HBXA8001" (states/special.py)."""
    p, k = raw[:2] + str(int(raw[2:])), specials(session).get(raw)
    return SP.number(p, k) if k else p


def is_amendment(num, title):
    """A joint resolution proposing an amendment to the State Constitution (not the federal one)."""
    return num[:2] in ("HJ", "SJ") and bool(AMENDMENT.match(title.strip())) and not re.search(r"UNITED STATES", title, re.I)


def amendment_subject(title):
    """ "RESOLUTION PROPOSING A STATE CONSTITUTIONAL AMENDMENT CONCERNING ENVIRONMENTAL RIGHTS." -> "environmental rights";
    "... CONSTITUTION TO MAKE REFERENCES ... GENDER-NEUTRAL." -> "to make references ... gender-neutral"."""
    t = re.sub(r"^RESOLUTION (?:PROPOSING|APPROVING|AMENDING) (?:AN? |THE )?(?:AMENDMENTS? TO THE )?(?:STATE )?(?:CONSTITUTION(?:AL AMENDMENTS?)?(?: OF THE STATE)?)\s*",
               "", title.strip(), flags=re.I)
    t = re.sub(r"^(?:CONCERNING|REGARDING|RELATING TO|RELATIVE TO)\s+(?:THE\s+)?", "", t, flags=re.I).rstrip(".").lower()
    return re.sub(r"\b(connecticut|yale)\b", lambda m: m.group(1).title(), t)


def amendment_title(title):
    sub = amendment_subject(title)
    if not sub:
        return "Constitutional amendment"
    return f"Constitutional amendment {sub}" if sub.startswith(("to ", "requiring ", "prohibiting ", "increasing ", "modifying ")) else f"Constitutional amendment: {sub}"


# A joint resolution's adoption by one house ("ADOPTED, HOUSE", "ADOPTED SEN. AS AMENDED BY HO.", "HOUSE ADOPTED, BUT NOT
# BY THE NECESSARY 3/4THS"), not a house adopting an amendment schedule ("HOUSE ADOPTED HOUSE AMEND. SCH.").
ADOPTED = re.compile(r"^(?:(?:RE-)?ADOPTED,?\s+(HOUSE|HO\.|SENATE|SEN\.)|RULES SUSPENDED, ADOPTED (HOUSE|SEN)|(HOUSE|SEN\.|SENATE) ADOPTED, (?:BUT NOT|R/S))")


def committees(session):
    """Committee code -> name. 2023 and before have no committee file: the nearest later year's list (the codes are
    the same; every referral in 2022 and 2023 names one of them)."""
    have = [y for y in sessions_any("committee") if y >= session] or sessions_any("committee")[-1:]
    src = min(have, key=lambda y: abs(y - session)) if have else session
    return {r["comm_code"]: re.sub(r"\s+Committee$", "", re.sub(r"^(?:Joint )?Committee on\s+", "", r["comm_name"]))
            for r in rows(src, "committee")}


def sessions_any(name):
    return sorted(int(os.path.basename(os.path.dirname(f))) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4, f"{name}.csv")))


def legislators(session):
    """Introducer code ("006", "S06") -> (house, full name, district, party letter)."""
    out = {}
    for r in rows(session, "LegislatorDatabase"):
        h = r.get("office code")
        d = r.get("dist", "")
        if h not in ("H", "S") or not d.isdigit():
            continue
        name = " ".join(x for x in (r.get("commonly used name") or r.get("first name"), r.get("last name"), r.get("suffix")) if x and x.strip())
        code = d if h == "H" else f"S{int(d):02d}"
        out[code] = (h, name, int(d), (r.get("party") or "")[:1])
    # 2023 and before: the archive's spreadsheet (fetch.py saves it as LegislatorData.csv), keyed by the introducer
    # file's own codes ("1", "115A" for a member who replaced another mid-session, "S01").
    for r in rows(session, "LegislatorData"):
        h = {"House": "H", "Senate": "S"}.get(r.get("chamber"))
        d = r.get("dist_num", "")
        if not h or not d.isdigit() or not r.get("dist_code"):
            continue
        name = " ".join(x for x in (r.get("common_name") or r.get("fname"), r.get("lname"), r.get("suffix")) if x and x.strip())
        out[r["dist_code"]] = (h, name, int(d), (r.get("party") or "")[:1])
    return out


def decode(line, q1, origin, house, comms):
    """One history line -> (house, shared wording)."""
    up = line.upper()
    names = comms
    if up.startswith("REF. TO JOINT COMM. ON") and q1:
        return house, f"REFERRED TO {names.get(q1, q1).upper()}"
    m = re.match(r"(?:REF\. BY|CHG\. REF\.,|FAV\. CHG\. OF REF\.,?)\s*(HOUSE|SEN\.)\s+TO\s+COMM", up)
    if m and q1:
        return ("H" if m.group(1) == "HOUSE" else "S"), f"REFERRED TO {names.get(q1, q1).upper()}"
    if re.match(r"JOINT FAVORABLE(?! CHANGE)", up) and "CHANGE OF REFERENCE" not in up:
        return house, "REPORTED"
    if re.match(r"(?:FAV\. RPT\., )?TAB(?:LED|\.) FOR (?:HOUSE )?CAL", up):
        return ("S" if "SEN" in up else "H"), "PLACED ON FLOOR"
    m = ADOPTED.match(up)
    if m:
        h = "H" if (m.group(1) or m.group(2) or m.group(3)).startswith("H") else "S"
        return h, f"PASSED {HOUSE[h].upper()}"
    if re.match(r"(HOUSE|SENATE|SEN\.) PASSED\b", up):
        return ("H" if up.startswith("HOUSE") else "S"), f"PASSED {'HOUSE' if up.startswith('HOUSE') else 'SENATE'}"
    if re.match(r"(?:TRANSMITTED BY SECRETARY OF THE STATE TO GOVERNOR|RULES SUSPENDED, TRANSMITTED TO THE GOVERNOR|IMMEDIATE TRANSMITTAL TO THE GOV)", up):
        return "G", "DELIVERED TO GOVERNOR"
    if re.match(r"SIGNED BY GOVERNOR|BECAME LAW WITHOUT", up):
        return "G", "SIGNED"
    if re.match(r"VETOED BY GOVERNOR", up):
        return "G", "VETOED"
    if re.match(r"(?:VETO OVERRIDDEN|PASSED OVER VETO|OVERRODE)", up):
        return house, "OVERRIDDEN"
    m = re.match(r"VETO OVERRULED, (HOUSE|SENATE)", up)
    if m:  # (one house's: a law once both have, below; HB 5261 of 2016, "VETO SUSTAINED, SENATE" after the House's)
        return m.group(1)[0], "OVERRULED"
    if re.match(r"(PUBLIC|SPECIAL) ACT$", up):
        return "G", "ACT NUMBER"
    # A proposed bill drafted into a committee's bill: the bill is in the next column ("INCORPORATED IN", "SB00376"), named
    # here so the page can say where it went (states/part_of.py).
    m = re.match(r"([HS]B)0*(\d+)$", (q1 or "").strip().upper())
    if up.strip() == "INCORPORATED IN" and m:
        return house, f"Incorporated into {m.group(1)} {m.group(2)}"
    # Kept as written, in sentence case, so "REFERRED TO OLR, OFA" (the research and fiscal offices) can't pass for
    # the shared "REFERRED TO <committee>".
    return house, line[:1].upper() + line[1:].lower() if line.isupper() else line


# ---- The same bill in earlier years. Bills come back under new numbers each year and the files don't link them, so: an
# earlier bill with the same title whose statement of purpose shares at least 60% of its words (40% with the same
# introducer). Up to two years back. Committees' routine bills ("the legislative commissioners' recommendations for
# technical revisions") and budget bills don't match.
_EARLIER = {}
_SKIP = {"the", "and", "that", "with", "for", "under", "this", "certain", "concerning", "provide", "require"}


def _session(session):
    if session not in _EARLIER:
        intro = {}
        for r in rows(session, "introducer"):
            if r.get("intro_type") == "I":
                intro.setdefault(r.get("bill_num"), r.get("intro_code", "").strip())
        out = {}
        for r in rows(session, "bill_info"):
            num = r.get("bill_num", "")
            if num in specials(session):
                continue
            if is_amendment(num, r.get("bill_title", "")):
                # Amendments have no statement of purpose: matched with amendments by the words of what they'd change.
                words = set(re.findall(r"[a-z0-9]{3,}", amendment_subject(r.get("bill_title", "")))) - _SKIP
                out[num[:2] + str(int(num[2:]))] = ("AMENDMENT", words, intro.get(num))
                continue
            title = titled(r.get("bill_title", ""))
            if num[:2] not in ("HB", "SB") or re.search(r"technical revisions|appropriations|budget|bonds of the state", title, re.I):
                continue
            words = set(re.findall(r"[a-z0-9]{3,}", (r.get("stmt_purp") or "").lower())) - _SKIP
            out[num[:2] + str(int(num[2:]))] = (title.upper(), words, intro.get(num))
        _EARLIER[session] = out
    return _EARLIER[session]


def earlier(session, bill):
    out = set()
    me = _session(session).get(bill)
    if not me or len(me[1]) < (1 if me[0] == "AMENDMENT" else 5):
        return out
    for y in (session - 1, session - 2):
        if not os.path.exists(os.path.join(folder(y), "bill_info.csv")):
            continue
        best = None
        for other, (title, words, who) in _session(y).items():
            if title != me[0]:
                continue
            j = len(me[1] & words) / max(1, len(me[1] | words))
            if j >= 0.6 or (j >= 0.4 and who and who == me[2]):
                if not best or j > best[0]:
                    best = (j, other)
        if best:
            out.add((y, best[1]))
    return out


def load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    live = session >= CURRENT
    comms = committees(session)
    legs = legislators(session)
    info = {r["bill_num"]: r for r in rows(session, "bill_info")
            if r.get("bill_num", "")[:2] in ("HB", "SB") or is_amendment(r.get("bill_num", ""), r.get("bill_title", ""))}
    hist = {}
    for r in rows(session, "bill_history"):
        if r.get("bill_num", "") in info:
            hist.setdefault(r["bill_num"], []).append(r)
    intro = {}
    for r in rows(session, "introducer"):
        intro.setdefault(r.get("bill_num"), []).append(r)
    stamp = os.path.getmtime(os.path.join(folder(session), "bill_info.csv"))
    fetched = datetime.fromtimestamp(stamp, ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    from states.ct import journals, tally
    cvotes = tally.votes(session)
    rolls, floors = journals.roll_calls(session), journals.floor_steps(session)
    _DROPPED[session] = []
    recs, index = [], {}
    for raw_num, b in sorted(info.items(), key=lambda kv: (kv[0][:2], int(re.sub(r"\D", "", kv[0]) or 0))):
        p = raw_num[:2] + str(int(raw_num[2:]))  # "HB05001" -> "HB5001"
        origin = p[0]
        lines = sorted(hist.get(raw_num, []), key=lambda r: (r.get("act_date", ""), int(r.get("sort_order") or 0)))
        house, steps, act_no = origin, [], None
        for r in lines:
            day = (r.get("act_date") or "")[:10]
            line = r.get("act_desc", "")
            h, t = decode(line, r.get("qual1", ""), origin, house, comms)
            if t == "ACT NUMBER":
                act_no = r.get("qual1") or act_no
                t = line
            # A public hearing's line is dated the day it was posted; its own day is the next column, "0218" (2026-12-06:
            # SB 192 of 2026's "PUBLIC HEARING" of Feb 13 is the hearing of Feb 18; 881 of 2026's 980 are a later day,
            # 51 an earlier one). Hearings are news (the owner), shown with one day, the hearing's (the owner,
            # 2026-12-07): a hearing held is dated its own day, "Public hearing · Mar 5, 2026"; one still to come keeps
            # the day it was posted and names its day, "Public hearing set for Mar 5".
            m = re.fullmatch(r"(\d\d)(\d\d)", (r.get("qual1") or "").strip())
            if line.strip().upper() == "PUBLIC HEARING" and m:
                try:
                    held = datetime(int(day[:4] or session), int(m.group(1)), int(m.group(2)))
                    if f"{held:%Y-%m-%d}" <= TODAY:
                        day, t = f"{held:%Y-%m-%d}", "Public hearing"
                    else:
                        t = f"Public hearing set for {held:%b} {held.day}"
                except ValueError:
                    pass
            if h in HOUSE:
                house = h
            if t.startswith("PASSED"):
                house = "S" if h == "H" else "H"  # it goes to the other house next
            steps.append((day, h, t, line))
        steps.sort(key=lambda s: s[0])   # (a hearing dated its own day, above, can come after later lines; same-day order kept)
        texts = [t for _, _, t, _ in steps]
        if {h for _, h, t, _ in steps if t == "OVERRULED"} == {"H", "S"}:
            texts.append("OVERRIDDEN")
        # A passage the house then reconsidered (HB 5125 of 2026: "SEN. ADOPTED HO. AMEND. SCH. A", "SENATE PASSED", then
        # "SENATE RECONSIDERED" and "MATTER PASS RETAINED", never passed again) is undone until it passes again.
        passed = set()
        for _, h, t, a in steps:
            if t.startswith("PASSED"):
                passed.add(h)
            elif re.match(r"(SENATE|HOUSE) RECONSIDERED\b", a.upper()):
                passed.discard(a.upper()[0])
        amendment = is_amendment(raw_num, b.get("bill_title", ""))
        if amendment:
            # Never to the governor. Both houses adopted it, in the same text: the second house's last adoption wasn't
            # as amended by its own amendments, or the first house adopted it again after that.
            stage = None
            if len(passed) == 2:
                ps = [(i, h, a) for i, (_, h, t, a) in enumerate(steps) if t.startswith("PASSED")]
                last_i, last_h, last_a = ps[-1]
                other_before = any(h != last_h for _, h, _ in ps)
                own = "HO" if last_h == "H" else "SEN"
                self_amended = re.search(r"AS AMENDED BY " + own, last_a.upper())
                stage = 2 if self_amended and other_before else 3
            elif passed:
                stage = 2
        elif "SIGNED" in texts or "OVERRIDDEN" in texts:
            stage = 5
        elif "VETOED" in texts:
            stage = 6
        elif "DELIVERED TO GOVERNOR" in texts:
            stage = 4
        elif act_no:
            stage = 3  # the act number comes when both houses have passed the same text (not "disagreeing action")
        elif passed:
            stage = 2
        else:
            stage = None
        if stage is not None and stage >= 3:
            passed = {"S", "H"}
        # Where it is now.
        where_h, place, committee = origin, "desk", None
        for _, h, t, _ in steps:
            if t.startswith("REFERRED TO"):
                where_h, place, committee = (h if h in HOUSE else where_h), "committee", t[len("REFERRED TO "):]
            elif t in ("REPORTED", "PLACED ON FLOOR"):
                where_h, place, committee = (h if h in HOUSE else where_h), "floor", None
            elif t.startswith("PASSED"):
                place, committee = "desk", None
                where_h = "S" if h == "H" else "H"
        if stage is None:
            stage = 1 if place == "floor" else 0
        proper = {v.upper(): v for v in comms.values()}
        committee = proper.get(committee, committee.title() if committee else None)
        last_pass = max(((dd, h) for dd, h, t, _ in steps if t.startswith("PASSED") and h in passed), default=None)
        passed_in = HOUSE[last_pass[1]] if stage == 2 and last_pass else None
        # Passed both houses in different versions (2026-11-29, the shared "differ"): the house that passed it last, after
        # the other, adopted an amendment schedule of its own ("HOUSE ADOPTED HOUSE AMEND. SCH. A" and "HOUSE PASSED, HOUSE
        # AMEND. SCH. A" on a Senate bill, SB 432 of 2024; "SEN. ADOPTED HO. AMEND. SCH. A" is agreeing to the other's), so
        # the first must pass it again in concurrence (then comes the Public Act number, stage 3; "DISAGREEING ACTION, TABLED
        # FOR CAL., SEN." when it hasn't): "differ" is that house; "conf", a conference committee named since (rare here).
        differ, in_conf = None, False
        if stage == 2 and not amendment and passed >= {"S", "H"}:
            ps = [(i, h, a) for i, (_, h, t, a) in enumerate(steps) if t.startswith("PASSED")]
            last_i, last_h, last_a = ps[-1]
            own = r"(?:HOUSE|HO\.)" if last_h == "H" else r"(?:SEN\.|SENATE)"
            before = [i for i, h, _ in ps if h != last_h]
            if before and any(re.match(rf"{own} (?:ADOPTED|PASSED,)\s+{own} AMEND", a.upper()) or
                              re.search(rf"AS AMENDED BY {own}", a.upper()) for _, _, _, a in steps[before[-1] + 1:last_i + 1]):
                differ = last_h
                passed_in = HOUSE[differ]
                in_conf = any(re.search(r"CONFERENCE", a.upper()) for _, _, _, a in steps[last_i + 1:])
        refs = [(h if h in HOUSE else origin, proper.get(t[len("REFERRED TO "):], t[len("REFERRED TO "):].title()))
                for _, h, t, _ in steps if t.startswith("REFERRED TO")]
        comm_names = {c for _, c in refs}
        comm_codes = {k for k, v in comms.items() if v in comm_names}
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        title = amendment_title(b.get("bill_title", "")) if amendment else titled(b.get("bill_title", ""))
        about = b.get("stmt_purp", "")
        topics = [k for k, (label, cset, _, _) in P.TOPICS.items()
                  if comm_codes & cset or (k in P.TOPIC_WORDS and P.TOPIC_WORDS[k].search(title + " " + about))]
        # Constitutional amendments are the joint resolutions, tagged here and only here.
        topics = (["const"] if amendment else []) + [t for t in topics if t != "const"]
        own = [c for h, c in refs if h == origin]
        first_comms = []
        if own:
            k0 = next(i for i, (_, h, t, _) in enumerate(steps) if t.startswith("REFERRED TO"))
            left = any(t in ("REPORTED", "PLACED ON FLOOR") or t.startswith("PASSED") for _, h, t, _ in steps[k0 + 1:])
            first_comms.append((origin, own[0], left))
        fate = "passed" if "REPORTED" in texts or "PLACED ON FLOOR" in texts else "none"
        people = sorted(intro.get(raw_num, []), key=lambda r: (r.get("intro_type") != "I", int(r.get("sort_order") or 0)))
        names = []
        for r in people:
            code = r.get("intro_code", "").strip()
            if code in legs:
                names.append(legs[code][1])
                if legs[code][3] in ("D", "R"):
                    _PARTIES.setdefault(session, {})[(legs[code][0], legs[code][1])] = legs[code][3]
            elif code in comms:
                names.append(f"{comms[code]} Committee")
        sponsor = names[0] if names else "—"
        prime = next((legs[r.get("intro_code", "").strip()] for r in people if r.get("intro_code", "").strip() in legs), None)
        if stage == 0 and committee:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage <= 1 and place == "floor":
            desc = f"On the {HOUSE[where_h]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {passed_in}", 3: "Passed both houses", 4: "On the governor's desk",
                    5: "Signed into law", 6: "Vetoed"}[stage]
        else:
            desc = steps[-1][3] if steps else "Introduced"

        def dates(test, mode="last"):
            ds = sorted({dd for dd, h, t, a in steps if test(h, t, a) and dd})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        # Floor roll calls from the journals (states/ct/journals.py), each tied to a floor vote the history names in that
        # house on that day or the next (a vote after midnight is in the journal of the day the session began). One the
        # history doesn't name is left out (_DROPPED: a slip in the journal's bill number would put it on another bill).
        # A vote the journal's sentence files under another number is taken from its heading's bill only when that
        # number's own history has no floor vote then (journals.roll_calls()).
        def named(bill, h, day):
            nxt = (datetime.fromisoformat(day) + timedelta(days=1)).date().isoformat()
            return bool(floors.get(bill, set()) & {(h, day), (h, nxt)})

        votes = []
        for h, day, ok, yes, no, listed, alt in rolls.get(p, []):
            if not named(p, h, day):
                if not alt:
                    _DROPPED[session].append((p, h, day))
                continue
            if alt and named(alt, h, day):
                continue
            votes.append([h, "F", None, day, yes, no, listed or []])
        # Committee votes from the tally sheets (states/ct/tally.py): one roll call of the joint committee's House and
        # Senate members together (profile.js's jointVotes), under the house that sent the bill to that committee.
        for code, day, yes, no, listed, result in cvotes.get(p, []):
            at = [h for dd, h, t, _ in steps if t == f"REFERRED TO {comms[code].upper()}" and dd <= day and h in HOUSE]
            votes.append([at[-1] if at else origin, "C", comms[code], day, yes, no, listed] + ([result] if result else []))
        votes.sort(key=lambda v: v[3])
        # The history dates "Joint Favorable" a few days after the vote at times (GAE's of March 20, 2026: the 23rd): the
        # step's day on the page is the vote's, so the two make one line (the action list keeps the history's).
        floor_day = dates(lambda h, t, a: t in ("REPORTED", "PLACED ON FLOOR"), "first")
        if floor_day:
            near = [v[3] for v in votes if v[1] == "C" and not v[7:] and -6 <= (
                datetime.fromisoformat(v[3]) - datetime.fromisoformat(floor_day)).days <= 2]
            floor_day = near[0] if near else floor_day
        action_dates = [dd for dd, _, _, _ in steps if dd]
        chapter =re.sub(r"\D", "", (act_no or "").split("-")[-1]) if act_no else ""
        ver = {"p": p, "sponsor": sponsor, "district": prime[2] if prime and prime[1] == sponsor else 0,
               "cosponsors": names[1:], "primes": 1, "cosp": len(names[1:]), "statusDesc": desc,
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
            "chapter": int(chapter) if chapter and stage == 5 else None,
            "veto": None, "memo": "", "vetoMemo": veto_memo(session, p, stage, dates(lambda h, t, a: t == "VETOED")
                                                            or dates(lambda h, t, a: t == "SIGNED")),
            "simText": f"{title}. {about}",
            "comm": committee if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(names[1:]),
            "keyDates": [
                floor_day,
                dates(lambda h, t, a: t == "PASSED SENATE", "all"),
                dates(lambda h, t, a: t == "PASSED HOUSE", "all"),
                "",
                dates(lambda h, t, a: t == "DELIVERED TO GOVERNOR"),
                dates(lambda h, t, a: t == "SIGNED"),
                dates(lambda h, t, a: t == "VETOED"),
            ],
            "votes": votes, "firstComms": first_comms, "vers": [ver],
        }
        k = specials(session).get(raw_num)
        if k:
            ver["link"] = f"https://www.cga.ct.gov/asp/cgabillstatus/cgabillstatus.asp?selBillType=Bill&which_year={session}&bill_num={p[2:]}"
            SP.mark([rec], k)
        index[rec["nums"][0]] = len(recs)
        recs.append(rec)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


def testimony_codes(session):
    """Agenda committee name ("Joint Judiciary", as fetch.py's agendas() writes it) -> the committee's code ("JUD"): its
    written testimony form, www.cga.ct.gov/aspx/CGATestimonySub/CGAtestimonysubmission.aspx?comm_code=JUD (profile.js's
    testify; read from GitHub 2026-12-03). (Some codes carry a trailing space in committee.csv: "BA ".)"""
    return {f"Joint {name}": code.strip() for code, name in committees(session).items() if code.strip()}


def agendas(session):
    """Bills on upcoming committee agendas (meetings and public hearings), from agendas.json (states/ct/fetch.py's
    agendas(): the Schedule of Events and each agenda's PDF): {"SB89": [["Joint Judiciary", "2027-03-23T10:00:00"]]}.
    Only meetings today or later."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    try:
        data = json.load(open(os.path.join(folder(session), "agendas.json")))
    except (OSError, ValueError):
        return {}
    out = {k: sorted(m for m in v if m[1][:10] >= today) for k, v in data.items()}
    return {k: v for k, v in out.items() if v}


_PARTIES = {}
_DROPPED = {}
_VETOES = {}


def veto_memo(session, p, stage, day):
    """The governor's letter on a veto or line-item veto (states/ct/vetoes.py, from his Bill Notifications), or None.
    A whole veto's shows on the vetoed bill and on a law passed over it; a line-item veto's on the signed law."""
    if session not in _VETOES:
        _VETOES[session] = V.messages(session)
    m = _VETOES[session].get(p)
    if not m or not day or (m["kind"] == "absolute" and stage not in (5, 6)) or (m["kind"] == "line-item" and stage != 5):
        return None
    out = {"year": int(day[:4]), "signer": P.governor_on(day), "text": m["text"]}
    if m["kind"] == "line-item":
        out["kind"] = "line-item"
    if m["ocr"]:
        out.update(ocr=True, url=m["url"])
    return out


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}

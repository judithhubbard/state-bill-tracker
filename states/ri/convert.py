"""Rhode Island's bills from LegiScan's files (downloaded by legiscan.py into data/ri/legiscan/<session_id>/; the General
Assembly's bill status site, status.rilegislature.gov, asks automated readers not to), in the shape build_data.py reads. The shared
reading is states/legiscan_convert.py; this file says what's particular to Rhode Island.

- What's shown: House and Senate bills of each year's regular ("January") session, and the joint resolutions proposing
  amendments to the Rhode Island Constitution ("JOINT RESOLUTION TO APPROVE AND PUBLISH AND SUBMIT TO THE ELECTORS A
  PROPOSITION OF AMENDMENT TO THE CONSTITUTION -- ..."). Other resolutions are left out, including joint resolutions
  that go to the governor and have the force of law (appropriations to named organizations, study commissions).
- Companions: most bills are introduced in both houses with the same text, a House bill and a Senate bill. Unlike
  Tennessee's, both versions keep moving: each passes its own house and then the other house ("in concurrence"), and
  each goes to the governor and becomes its own public law (so the official count of laws counts most new laws twice).
  LegiScan has no link between them (no "sasts"); a House and a Senate bill with exactly the same description (the
  heading and summary), when no other bill shares it, are shown as one record here, its stage the furthest either got.
  Each number keeps its own history and votes.
- History lines: "Introduced, referred to House Finance", "Referred to Senate Judiciary" (the second house),
  "Committee transferred to House Corporations", "Scheduled for hearing and/or consideration (03/04/2025)",
  "Committee recommended measure be held for further study" (how most bills end: a committee hears a bill and holds it;
  it can still be taken up again, as New York's "held for consideration"), "Committee recommends passage [of Sub A] [in
  concurrence]", "Committee recommended indefinite postponement" (voted down), "Placed on House Calendar (03/18/2025)",
  "House read and passed", "Senate passed Sub A", "Senate passed Sub A as amended". "In concurrence" means the house is
  agreeing to the version the other house already passed: the second house passing the bill unchanged ("Senate passed
  in concurrence"), or the first house accepting the second house's substitute ("House passed Sub A in concurrence").
  A second house's passage without it changed the bill, which goes back to the first house. Then "Transmitted to
  Governor", "Signed by Governor", "Effective without Governor's signature" (a law), "Vetoed by Governor". Some lines'
  chamber field names the wrong house ("Senate passed as amended in concurrence" filed under the House): a house named
  in the text decides.
- Law numbers (2026-12-18): LegiScan's records have none. The Law Revision Office's lists (states/ri/laws.py) give each
  public law's chapter and each local act's number, with the enactment day: a line "Chapter 297 of the Public Laws of
  2025" (or "Local Act 30 of 2025") is added to the bill's history on that day (`law_lines()`), so a law LegiScan's copy
  doesn't show yet becomes one, and its day is the law's where no signing line says. A pair's record carries both
  chapters ("chapter", "chapter2") and "twinLaws" (states/twins.py's meaning): `finish()`.
- Votes: floor roll calls ("Passage", "Passage In Concurrence", "Passage As Amended") and committee votes ("Senate
  Committee on Judiciary: Passage of Sub A"). Senate committees also vote to hold bills ("Be held for further study") or
  postpone them indefinitely; those votes aren't shown (the page lists committee votes as votes to approve). The history
  lines have no tallies, so each floor roll call goes to that day's passage in the bill it's filed under
  (`votes_by_version`).
- "What it does": the General Assembly's one-line description of the bill, which LegiScan carries as the bill's title.
"""
import os, re, sys

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import legiscan_convert as L
from states.ri import profile as P

HOUSE = L.HOUSE
AMENDMENT = re.compile(r"AMENDMENT TO THE CONSTITUTION", re.I)
SMALL = set("a an and as at by for from in into of on or the to with".split())


def comm(c):
    """"House Municipal Government & Housing" -> "Municipal Government and Housing"; "Senate Artificial Intelligence &
    Emerging Technol" -> "Artificial Intelligence and Emerging Technology"."""
    c = L.text(c)
    c = re.sub(r"^(?:the )?(?:House|Senate)\s+", "", c)
    c = re.sub(r"^Committee on\s+", "", c)
    c = re.sub(r"\s*\(.*$", "", c)
    c = re.sub(r",?\s*&\s*", " and ", c).replace("Internet and", "Internet, and")
    c = re.sub(r"Emerging Tech\w*$", "Emerging Technology", c)
    c = re.sub(r"\s+Committee$", "", c)
    return re.sub(r"\s+", " ", c).strip(" .,")


def house_named(a, h):
    m = re.match(r"(?:Introduced, referred to |Referred to |Committee transferred to |Placed on (?:the )?)?(House|Senate)\b", a)
    return {"House": "H", "Senate": "S"}[m.group(1)] if m else h


def decode(a, h, b, kind):
    """One history line -> [(house, kind, text shown, extra)]."""
    m = LAW_LINE.match(a)
    if m:  # (law_lines()'s, from the Law Revision Office's lists)
        return [("G", "chapter", a, {"num": int(m.group(2)) if m.group(1) == "Chapter" else f"LA{m.group(2)}"})]
    h = house_named(a, h)
    low = a.lower()
    origin = (b.get("bill_number") or "H")[0]
    if re.match(r"signed by governor", low):
        return [("G", "signed", "Signed by the governor", {})]
    if re.match(r"effective without governor'?s signature", low):
        return [("G", "nosign", "Became law without the governor's signature", {})]
    if re.match(r"vetoed by governor", low):
        return [("G", "veto", "Vetoed by the governor", {})]
    # Overrides (none in LegiScan's copies of 2023-26; Open States' lines for H 7183 / S 2260 of 2026, 2026-12-01):
    # "Governor's veto overridden by House", the other house's "Senate sustains the action of the House" (decode_line(): only
    # after an override), then "Effective Notwithstanding Governor's veto" (the law: the two overrides make it stage 5).
    m = re.match(r"governor'?s veto overridden by (?:the )?(house|senate)\b", low)
    if m:
        return [({"house": "H", "senate": "S"}[m.group(1)], "override", f"Veto overridden by the {m.group(1).capitalize()}", {})]
    if re.match(r"effective notwithstanding (?:the )?governor'?s veto", low):
        return [("G", None, "Became law over the governor's veto", {})]
    if re.search(r"veto", low) and re.search(r"overrid|overrode", low) and not re.search(r"fail|not ", low):
        return [(h, "override", a, {})]
    if re.match(r"transmitted to governor", low):
        return [(h, "sent", "DELIVERED TO GOVERNOR", {})]
    # Referrals (also to a second committee, and a bill sent back to committee from the floor).
    m = re.match(r"(?:Introduced, referred to|Referred to|Committee transferred to|(?:House|Senate) voted to recommit to)\s+(?:House|Senate)\s+(.+)$", a)
    if m:
        c = comm(m.group(1))
        return [(h, "refer", f"REFERRED TO {c.upper()}", {"comm": c})]
    if re.match(r"committee recommend(?:ed|s) (?:measure|substitute \w+|as amended)[^.]*be held for further study", low):
        return [(h, "held", a, {})]
    if re.match(r"committee recommended indefinite postponement|committee recommends no passage|defeated in committee", low):
        return [(h, "commfail", a, {})]
    if re.match(r"committee recommends passage", low):
        return [(h, "report", "REPORTED", {})]
    if re.match(r"recommended for immediate consideration", low) or \
            re.match(r"placed on (?:the )?(?:house|senate) (?:consent )?calendar", low):
        return [(h, "floor", a, {})]
    m = re.match(r"(House|Senate) (?:read and passed|passed\b.*)$", a)
    if m:
        h = {"House": "H", "Senate": "S"}[m.group(1)]
        other = HOUSE["S" if h == "H" else "H"]
        if "in concurrence" in low:
            # The first house agreeing to the second house's version, or the second house passing the first's unchanged.
            if h == origin:
                return [(h, "concur", f"Agreed to the {other}'s version ({a[len(m.group(1)) + 1:]})", {"amended": False})]
            return [(h, "pass", f"PASSED {HOUSE[h].upper()}", {"amended": False})]
        out = [(h, "pass", f"PASSED {HOUSE[h].upper()}", {"amended": h != origin})]
        if h != origin:
            sub = re.search(r"\bSub [A-Z]\b", a)
            out.append((h, None, f"Changed by the {HOUSE[h]}{f' ({sub.group(0)})' if sub else ''}: back to the {other} to agree", {}))
        return out
    if re.match(r"(?:house|senate) voted to reconsider$", low):
        return [(h, "reconsider", a, {})]
    if re.match(r"withdrawn at sponsor'?s request", low):
        return [(h, "withdrawn", "Withdrawn at the sponsor's request", {})]
    return [(h, None, a, {})]


LAW_LINE = re.compile(r"(Chapter|Local Act) (\d+) of (?:the Public Laws of )?(\d{4})$")
LAWS = {}  # session -> ({bill number: [the list's entries]}, [entries held back]): states/ri/laws.py's applied()


def law_lines(session, bs):
    """Each law's line from the Law Revision Office's lists (states/ri/laws.py), on its enactment day: "Chapter 297 of the
    Public Laws of 2025", "Local Act 30 of 2025", added to the bill's history unless already there. Kept in LAWS for the
    record's numbers (finish()) and test/data_check.py's count."""
    from states.ri import laws as RL
    gov = {L.number(b.get("bill_number") or ""): any(RL.GOVERNOR.search(L.text(a.get("action"))) for a in b.get("history") or [])
           for b in bs}
    use, held = RL.applied(session, gov)
    LAWS[session] = (use, held)
    for b in bs:
        for e in use.get(L.number(b.get("bill_number") or "")) or []:
            line = (f"Chapter {e['num']} of the Public Laws of {session}" if e["kind"] == "public"
                    else f"Local Act {e['num']} of {session}")
            hist = list(b.get("history") or [])
            if e["date"] and not any(L.text(a.get("action")) == line for a in hist):
                b["history"] = hist + [{"date": e["date"], "action": line, "chamber": "", "chamber_id": 0, "importance": 0,
                                        "lawrevision": True}]


def finish(session, recs, index):
    """Each law's chapter numbers: a pair of identical House and Senate bills that both became law is two chapters in Rhode
    Island's own count ("chapter", "chapter2"; "twinLaws": 1), as states/twins.py's pairs; a pair both vetoed is two
    vetoes ("twinVetoes"). A local act's number isn't shown (the page's "Chapter" would be wrong for it)."""
    if L.SP.is_special(session):
        return
    use = (LAWS.get(session) or ({}, []))[0]
    for r in recs:
        if len(r["nums"]) == 2:
            descs = [v["statusDesc"] for v in r["vers"]]
            r["twinLaws"] = int(r["stage"] == 5 and descs.count("Became law") == 2)
            if r["stage"] == 6 and descs.count("Vetoed") == 2:
                r["twinVetoes"] = 1
        if r["stage"] != 5:
            continue
        chs = sorted(e["num"] for n in r["nums"] for e in use.get(n) or [] if e["kind"] == "public")
        if chs:
            r["chapter"] = chs[0]
            if len(chs) > 1:
                r["chapter2"] = chs[1]


def law_list(session, recs):
    """For test/data_check.py's check_law_list(): {"rows": the year's chapters and local acts (states/ri/laws.py's read()),
    "use": {bill number: its entries}, "held": rows held back}, or None when the year's lists haven't been read."""
    from states.ri import laws as RL
    rows = RL.read().get(session)
    if not rows:
        return None
    use, held = LAWS.get(session) or ({}, [])
    return {"rows": rows, "use": use, "held": held}


def parts(b):
    """(heading, plain description): "COMMERCIAL LAW -- GENERAL REGULATORY PROVISIONS -- RIGHT TO ... - Requires
    manufacturers ..." Local acts outside the General Laws are written the other way round (LegiScan's description is
    the plain one, its title the heading); a joint resolution's title is "JOINT RESOLUTION ... (Proposes ...)"."""
    d, t = L.text(b.get("description")), L.text(b.get("title"))
    if b.get("bill_type") == "JR":
        m = re.match(r"(.*?)\s*\((.+?)\)?$", t)
        return (m.group(1), m.group(2)) if m else (t, "")
    m = re.match(r"([^a-z]+?) - (.+)$", d)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    if not re.search(r"[a-z]", t):
        return t, d
    return "", d or t


def nice_heading(h):
    """"COMMERCIAL LAW -- RIGHT TO CONSUMER ACCESS" -> "Commercial Law -- Right to Consumer Access"."""
    words = h.split(" ")
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        if i and lw in SMALL:
            out.append(lw)
        elif re.search(r"\d", w) or len(w) <= 1:
            out.append(w)
        else:
            out.append(re.sub(r"[A-Za-z]+", lambda m: m.group(0).capitalize(), lw, count=1) if w.isupper() else w)
    return " ".join(out)


def short_title(text):
    first = re.split(r";\s+", text)[0].strip().rstrip(".")
    if len(first) > 220:
        first = first[:220].rsplit(" ", 1)[0] + "…"
    return first[:1].upper() + first[1:]


GENERAL_LAWS = set(P.TITLE_TOPICS) | {"STATUTES AND STATUTORY CONSTRUCTION", "SOLEMNIZATION OF MARRIAGES", "HOLIDAYS AND DAYS OF SPECIAL OBSERVANCE",
                                       "LIBRARIES", "CAPITAL DEVELOPMENT PROGRAM", "THE CAPITAL DEVELOPMENT PROGRAM", "PROBATE PRACTICE AND PROCEDURE",
                                       "PUBLIC PROPERTY AND WORKS", "FIDUCIARIES", "MILITARY AFFAIRS"}
TOWN_RX = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in P.TOWN_NAMES) + r")\b", re.I)


def place_act(heading, plain):
    """A local act: for one city, town or district (bonds, charters, fire and water districts)."""
    segs = [s.strip() for s in re.split(r"\s+--?\s+", heading) if s.strip()]
    top = segs[0] if segs else ""
    if top and top not in GENERAL_LAWS and not top.startswith("MAKING") and \
            re.search(r"\b(?:TOWN|CITY|DISTRICT|CHARTER|LAND TRUST|SCHOOL|COMMISSION)\b|16-7-44", f"{heading} {plain.upper()}") and \
            (TOWN_RX.search(f"{heading} {plain}") or re.search(r"\bDISTRICT\b", heading)):
        return True
    # "TOWNS AND CITIES -- TOWN OF WARREN ..." or "-- BRISTOL COUNTY WATER AUTHORITY": a general-laws heading naming one place.
    return any(re.match(r"(?:(?:THE )?(?:TOWN|CITY) OF )?(?:" + "|".join(re.escape(t.upper()) for t in P.TOWN_NAMES) + r")\b", s) for s in segs[1:])


def same_text(b, whole=False):
    """What companions share: the General Assembly's summary (the heading's wording can differ between the two: H 5087
    "WATER AND NAVIGATION -- ...", S 60 "WATERS AND NAVIGATION -- ..." of 2023), else (or with whole) the whole
    description."""
    plain = "" if whole else parts(b)[1]
    t = plain if len(plain.split()) >= 4 else L.text(b.get("description"))
    return re.sub(r"\W+", " ", t.lower()).strip()


_EXPLAINED = None


class RhodeIsland(L.Rules):
    data_dir = P.DATA
    openstates = True  # Open States adds the lines LegiScan lacks (states/openstates_actions.py)
    timezone = P.TIMEZONE
    lower = "H"
    gates = set()
    votes_by_version = True

    def session_folders(self):
        """{session: folder}: LegiScan's (data/ri/legiscan/) or, with profile.py's SOURCE = "openstates", Open States'
        (data/ri/openstates/<year>/, states/ri/openstates_source.py)."""
        if P.legiscan_on():
            return L.folders(P.DATA)
        from states.ri import openstates_source as OS
        out = dict(OS.folders())
        out.update({s: f for s, f in L.folders(P.DATA).items() if s in P.LEGISCAN_KEPT})
        return dict(sorted(out.items()))

    def specials(self, session):
        """LegiScan's special sessions, only while its copy is the source (Open States' aren't downloaded yet)."""
        return super().specials(session) if P.legiscan_on() or session in P.LEGISCAN_KEPT else []

    def bills(self, session, folder):
        # (Open States' lines are merged only into LegiScan's records.)
        from states.ri import openstates_source as OS
        self.openstates = P.legiscan_on() or not os.path.normpath(folder).startswith(os.path.normpath(OS.BASE) + os.sep)
        bs = super().bills(session, folder)
        if not L.SP.is_special(session):
            law_lines(session, bs)
        return bs

    def veto_memo(self, session, rec):
        """The governor's letter, copied by hand into states/ri/vetoes_by_hand.json (states/letters.py's by_hand()): the
        letters are only on files.constantcontact.com, which robots.txt bars (notes/vetoes-by-hand.md)."""
        from states import letters as _letters
        return _letters.by_hand_one(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vetoes_by_hand.json"),
                                    session, rec, P.governor_on)

    def include(self, b):
        n = b.get("bill_number") or ""
        # (A resolution LegiScan types as a bill: 2023's H 6510 and S 1120, "Concurrent Resolution Relating To Approval
        # For A Submerged Land Lease ...", shown as laws until the Law Revision Office's list, which hasn't them, showed
        # it, 2026-12-18. Resolutions are left out like the others.)
        if b.get("bill_type") == "B" and re.match(r"[HS]\d+$", n) and not re.match(
                r"\s*(?:concurrent\s+|joint\s+)?resolution\b", L.text(b.get("title") or b.get("description") or ""), re.I):
            return "bill"
        if b.get("bill_type") == "JR" and AMENDMENT.search(L.text(b.get("title"))) and not re.search(r"UNITED STATES", L.text(b.get("title")), re.I):
            return "amendment"
        return None

    def decode(self, action, chamber, b, kind):
        return decode(action, chamber, b, kind)

    def decode_line(self, i, action, chamber, b, kind):
        """"Senate sustains the action of the House" after the House overrode a veto: the Senate's override too."""
        m = re.match(r"(House|Senate) sustains the action of the (House|Senate)$", action)
        if m and any(re.search(r"veto overridden", L.text(a.get("action")), re.I) for a in (b.get("history") or [])[:i]):
            return [({"House": "H", "Senate": "S"}[m.group(1)], "override", f"Veto overridden by the {m.group(1)}", {})]
        return decode(action, chamber, b, kind)

    def history_meetings(self, b):
        # "Meeting postponed (06/12/2025)", "Committee postponed at request of sponsor (05/15/2025)", "Withdrawn at
        # sponsor's request (04/09/2025)": LegiScan's calendar keeps those hearings (442 of 2024-26's). Unless a later
        # line schedules the bill for that day again.
        off = {}
        for x in b.get("history") or []:
            m = re.match(r"(Meeting postponed|Committee postponed at request of sponsor|Withdrawn at sponsor's request|"
                         r"Scheduled for [a-z /]+?) \((\d\d)/(\d\d)/(\d{4})\)", L.text(x.get("action")))
            if m:
                off[f"{m.group(4)}-{m.group(2)}-{m.group(3)}"] = not m.group(1).startswith("Scheduled")
        return [], [(None, d) for d, gone in off.items() if gone], {}

    def committee_vote(self, desc):
        m = re.match(r"(House|Senate) Committee on (.+?):\s*(.*)$", desc or "")
        if not m:
            return None
        if not re.match(r"Passage", m.group(3)):
            return None  # a vote to hold or postpone: not shown (floor_vote leaves committee votes out)
        return comm(m.group(2))

    def floor_vote(self, desc):
        return not re.search(r"Amendment|Article|Committee", desc or "")

    def group(self, by_num):
        # (By the summary, then, among bills whose summary three or more share, by the whole description.)
        out, done = [], set()
        for whole in (False, True):
            same = {}
            for n, b in by_num.items():
                if n not in done:
                    same.setdefault(same_text(b, whole), []).append(n)
            for ns in same.values():
                if len(ns) == 2 and {x[0] for x in ns} == {"H", "S"} and len(same_text(by_num[ns[0]], whole).split()) >= 4:
                    out.append(sorted(ns))
                    done.update(ns)
        out += [[n] for n in by_num if n not in done]
        return out

    def title(self, b):
        heading, plain = parts(b)
        if b.get("bill_type") == "JR":
            m = re.search(r"CONSTITUTION(?: OF THE STATE)?\s*[-–]*\s*(?:OF\s+)?(.+)$", heading)
            what = m.group(1).strip(" -–").lower() if m else plain
            what = re.sub(r"\brhode island\b", "Rhode Island", what)
            return "Constitutional amendment: " + (what or short_title(plain))
        return short_title(plain) if plain else nice_heading(heading)

    def summary(self, b):
        heading, plain = parts(b)
        return nice_heading(heading) if heading else ""

    def what(self, b):
        # The Legislative Council's explanation of the bill as introduced, where states/ri/texts.py has read it
        # (2026-11-30), else LegiScan's one-line description.
        global _EXPLAINED
        if _EXPLAINED is None:
            # (Read here, not through states/ri/texts.py: that downloader's imports reach legiscan.py, which the build
            # doesn't otherwise read, test/cache_key_check.py.)
            _EXPLAINED = L.read_json(os.path.join(P.DATA, "texts_raw.json"), {}) or {}
        year = str((b.get("session") or {}).get("year_start") or "")
        num = L.number(b.get("bill_number") or "")
        # (Keyed by the regular session's numbers: a special session's bill has none of its own there.)
        text = "" if L.special_bill(b) else (_EXPLAINED.get(year) or {}).get(num) or ""
        if len(text.split()) >= 6:
            return text, "From the Legislative Council's explanation of the bill as introduced."
        heading, plain = parts(b)
        if len(plain.split()) < 6:
            return None
        return plain[:1].upper() + plain[1:], "From the General Assembly's description of the bill."

    def topics(self, b, comms, title):
        heading, plain = parts(b)
        top = re.split(r"\s+--?\s+", heading)[0].strip() if heading else ""
        out = [P.COMMITTEE_TOPICS[c] for c in comms if c in P.COMMITTEE_TOPICS]
        if top in P.TITLE_TOPICS:
            out.insert(0, P.TITLE_TOPICS[top])
        if self.narrow(b, title) == "place":
            out.append("local")
        return out + [k for k, rx in P.TOPIC_WORDS.items() if rx.search(f"{title} {heading}")]

    def narrow(self, b, title):
        heading, plain = parts(b)
        if re.match(r"SOLEMNIZATION OF MARRIAGE", heading) or re.search(r"\bjoin\b.{0,120}\bin marriage\b|\bsolemnize\b.{0,80}\bmarriage\b", plain, re.I):
            return "person"
        if re.search(r"FORFEITURE OR REVOCATION OF THE CHARTER|\bINCORPORATE THE\b(?!.*\bDISTRICT\b)", heading.upper()):
            return "org"  # a lodge's, club's or company's charter restored
        if b.get("bill_type") == "B" and place_act(heading, plain):
            return "place"
        return P.narrow_kind(f"{title} {heading}")

    def link(self, b):
        return b.get("url") or ""

    def seat(self, session, pid, house, name):
        return _seats(int(session)).get(str(pid))  # (a special session's: its year's seats)

    def earlier_key(self, b, kind):
        heading, plain = parts(b)
        d = plain.lower()
        return d if len(d.split()) >= 8 else None


RULES = RhodeIsland()
_SEATS, _LOADED = {}, {}


def _seats(session):
    """people_id -> seat for the members holding a seat now (contacts_<session>.json, built by contacts.py), in the
    current session, or an earlier one's own file when it was written in its time (L.own_contacts()); otherwise its
    voters keep their names (seats then may have been others')."""
    if session not in _SEATS:
        out = {}
        c = L.own_contacts(P.DATA, session, session == max(sessions() or [session]), getattr(P, "YEARS", 2))
        if c:
            out = {str(p["id"]): sid for sid, p in (c.get("people") or {}).items() if p.get("id")}
        _SEATS[session] = out
    return _SEATS[session]


def sessions():
    return list(RULES.session_folders())


def load_session(session):
    """(records, number -> record index, fetched time, delegation), with earlier years' versions linked."""
    if session not in _LOADED:
        recs, index, fetched = L.load_all(RULES, session, finish)
        older = {s: load_session(s)[0] for s in sessions() if session - 2 <= s < session}
        L.link_earlier(RULES, session, recs, older)
        _LOADED[session] = (recs, index, fetched)
    recs, index, fetched = _LOADED[session]
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


def agendas(session):
    """Bills on upcoming committee meetings, from LegiScan's calendar of each bill (legiscan_convert.agendas()), and the
    floor calendars the histories name (floor_read())."""
    out = L.agendas(RULES, session)
    # Each committee's testimony address, from its own page (states/committee_emails.py; 2026-12-03, the owner).
    from states import committee_emails
    committee_emails.match("ri", out)
    from states import floorcal
    since, cut = floorcal.since(P.TIMEZONE), floorcal.replay()
    for bill, lines in L.floor_lines(RULES, session, floor_read).items():
        floorcal.named(out, bill, lines, since, cut)
    return out


# Floor calendars (states/floorcal.py): the histories name the day, 1-6 days ahead (mostly 2 or 4): "Placed on House
# Calendar (03/17/2026)", "Placed on the Senate Consent Calendar (...)". Votes set for that day (95-100% voted on it), the
# house from the line's words (one 2025-26 line is filed under the other chamber), unless a later line in that house takes
# the bill off (re-referred, withdrawn, held). Measured: states/ri/NOTES.md.
FLOOR_DAY = re.compile(r"Placed on (?:the )?(House|Senate) (?:Consent )?Calendar \((\d{1,2})/(\d{1,2})/(\d{4})\)", re.I)
FLOOR_OFF = re.compile(r"(?:Re-?)?referred|Withdrawn|Held |Recommitted|Committee recommend|Scheduled for", re.I)


def floor_read(a, chamber):
    m = FLOOR_DAY.match(a)
    if m:
        try:
            from datetime import date
            return m[1].capitalize(), date(int(m[4]), int(m[2]), int(m[3])).isoformat(), False
        except ValueError:
            return None
    house = {"H": "House", "S": "Senate"}.get(chamber)
    return (house, "", bool(FLOOR_OFF.match(a))) if house else None


def parties(session, recs):
    return RULES.parties_.get(session, {})


if __name__ == "__main__":
    for s in sessions():
        recs = load_session(s)[0]
        print(s, len(recs), "records;", RULES.checks.get(s))

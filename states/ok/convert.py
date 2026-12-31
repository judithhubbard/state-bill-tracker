"""Oklahoma's bills from LegiScan's files (downloaded by legiscan.py into data/ok/legiscan/<session_id>/; the
Legislature's own site, oklegislature.gov, asks automated readers not to), in the shape build_data.py reads. The shared
reading is states/legiscan_convert.py; this file says what's particular to Oklahoma.

- Sessions: each Legislature runs two years from an odd year (the 60th is 2025-26), meeting each year from the first
  Monday in February to the last Friday in May at the latest; bills carry over from the first year to the second with
  the same numbers. LegiScan files each year as a session of its own, but the even year's ("2026 Regular Session")
  holds every bill of the Legislature, both years', so `session_folders()` reads that folder as the session starting the
  odd year before (the odd year's folder, a subset, is left alone; while only it exists, it's used).
- What's shown: House and Senate Bills, and the joint resolutions that propose amendments to the Oklahoma Constitution
  ("Constitutional amendment; ...", "Oklahoma Constitution; ... ballot title; filing."). Other joint resolutions
  (approving or disapproving agencies' rules, which do go to the governor; applications to Congress for a convention;
  statutory referendums) and other resolutions are left out.
- History lines: "Second Reading referred to Judiciary and Public Safety Oversight" then "Referred to Civil Judiciary"
  (since 2025 a House bill goes to a policy committee working under an oversight committee: the policy committee is
  where it is, and its "Policy recommendation to the Judiciary and Public Safety Oversight committee; Do Pass Civil
  Judiciary" sends it to the oversight committee, whose "CR; Do Pass ... Committee" reports it; the Appropriations and
  Budget Committee works the same way through its subcommittees: "Recommendation to the full committee; Do Pass ...
  Subcommittee"). A referral the bill was then withdrawn from ("Second Reading referred to Rules", "Withdrawn from Rules
  Committee", "Referred to ...": most House bills of 2025-26 were parked in Rules at first) or that's followed directly
  by another (the oversight committee, then its policy committee) isn't where the bill went. Senate: "Second Reading
  referred to Judiciary Committee then to Appropriations Committee", "Reported Do Pass as amended Judiciary committee;
  CR filed", "Placed on General Order", "Measure passed: Ayes: 38 Nays: 5" (House: "Third Reading, Measure passed: ...").
  "Measure passed and Emergency failed" passes the bill without its emergency clause. A house's second vote on a bill it
  already passed (the House's "Fourth Reading", the Senate's "Measure passed" after "HAs adopted" or "CCR adopted") is
  its agreement to the other house's changes or to the conference report. "Motion to reconsider adopted" and "Third
  Reading, advancement rescinded" undo the house's passage, but only when the vote just before was the passage (not the
  emergency clause or a special election). "Referred for enrollment" and "Enrolled, signed, to ..." mean passed both
  houses. Then "Sent to Governor", "Approved by Governor 05/05/2025", "Becomes law without Governor's signature",
  "Vetoed 05/22/2025", "Pocket veto 06/15/2025" (after the session the governor has 15 days: a bill not signed doesn't
  become law), "Veto overridden: Ayes: 91 Nays: 1" in each house, "Line item vetoed" (appropriations; the rest is law).
- Laws: LegiScan's data has no chapter numbers (Oklahoma numbers them "Chapter 1, O.S.L. 2025" in the session laws):
  they come from the Secretary of State's file of enrolled measures (states/ok/sos.py, `settle_lines()`, 2026-12-18),
  with the governor's action where LegiScan's and Open States' copies have none.
- House roll calls: the House's own files (states/ok/house_votes.py, former.okhouse.gov) give the names on the House's
  floor and committee votes and add those LegiScan lacks (`house_roll_calls()`, 2026-12-18).
- Constitutional amendments pass a majority of each house's members and go to the voters ("Filed with Secretary of
  State"), never the governor.
- "What it does": the House or Senate staff's bill summary of the latest whole version (laws and vetoed bills since
  2026-11-22, every other bill with one since 2026-12-02),
  LegiScan's copy (read by legiscan.py's `read_supplements()`, kept by states/ok/summaries.py in data/ok/summaries.json).
  LegiScan's description for Oklahoma is the official title, and the Legislature's own copies are on oklegislature.gov,
  which asks automated readers not to read it.
- Shell bills: each year leaders file hundreds of placeholders whose whole title is a subject and a named act with an
  effective date ("Schools; Education Reform Act of 2026; effective date."), kept to be rewritten late in the session.
  Those never moved past a committee are marked `shell`, as Illinois's are.
"""
import glob, html, json, os, re, sys
from collections import defaultdict
from datetime import date

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import legiscan_convert as L
from states.ok import profile as P
from states.ok import summaries as S
from states.ok import sos as SOS
from states.named_day import named_day

HOUSE = L.HOUSE
# "Constitutional amendment; ...", "Oklahoma Constitution; ...", "Joint resolution; Oklahoma Constitution; ...",
# "Constitution; Vote of the People; ...". Not "Joint Resolution; Article V United States Constitution; Congress; term
# limits; application" (an application to Congress) or "calling a Constitutional Convention".
AMENDMENT = re.compile(r"^(?:Joint resolution;\s*)?(?:Constitutional amendment|(?:the )?Oklahoma Constitution|Constitution)\b"
                       r"|\bconstitutional amendment\b"
                       # (The journals' long title, states/ok/official_source.py: "A Joint Resolution directing the Secretary
                       # of State to refer to the people for their approval or rejection a proposed new Section 5 to Article
                       # XIII-A of the Constitution of the State of Oklahoma; ...".)
                       r"|\brefer to the people for their approval or rejection\b.{0,250}?\b(?:Constitution of the State of Oklahoma|Oklahoma Constitution)", re.I)
# (2026-12-02: nor "Oklahoma Constitution; Article V Constitutional Conventions; procedures; filing.", HJR 1017 of 2023,
# procedures for Oklahoma's delegates to a convention under Article V of the U.S. Constitution: it went to the governor
# and was filed with the Secretary of State, never on a ballot, and was shown as an amendment going to the voters.)
NOT_AMENDMENT = re.compile(r"United States Constitution|calling a Constitutional Convention|convention of the states|Article V Constitutional Convention", re.I)
# (Not whether it went to the governor: SJR 23 of 2024, State Question 834, was "Sent to Governor" and "Returned by
# Governor (for correction)" on its way to the ballot.)
SHELL = re.compile(r"^[^;]+;\s*[^;]*\bAct of 20\d\d\b[^;]*(?:[;.]\s*(?:effective date|noncodification|codification|emergency)\.?)*\s*$", re.I)
STOCK = re.compile(r"^(?:providing (?:for )?(?:an )?)?(?:effective dates?|emergency|declaring an emergency|(?:providing for )?(?:non)?codification|"
                   r"distribution|directing distribution|ballot title|filing|directing filing|providing ballot title)\.?$", re.I)
PASS = re.compile(r"^(?:(Third|Fourth) Reading, )?Measure(?: and Emergency)? passed\b", re.I)
FAIL = re.compile(r"^(?:(?:Third|Fourth) Reading, )?Measure failed\b", re.I)
VOTE_LINE = re.compile(r"(?:passed|failed)(?:, to \w+)?: Ayes", re.I)
UNDO_PASS = re.compile(r"^(?:Third Reading(?:,| and)? (?:advancement )?rescinded|Third Reading rescinded|Motion to Rescind vote on Third Reading|"
                       r"Motion to reconsider(?: vote)? adopted)", re.I)
UNDO_REPASS = re.compile(r"^(?:Fourth Reading\b.*rescinded|Motion to reconsider(?: vote)? adopted|Motion to Rescind)", re.I)


def comm(c):
    """A committee's name as the history or a roll call writes it -> one spelling, or None for a step that isn't a
    committee (the pension actuary's review). "Judiciary Committee then to Appropriations Committee" -> "Judiciary";
    "Appr/Sub-Health and Human Services" -> "Appropriations Subcommittee on Health and Human Services"; "Health & Human
    Services" -> "Health and Human Services"."""
    c = L.text(c)
    if re.search(r"actuar", c, re.I):
        return None
    c = re.split(r"\s+(?:Committee\s+)?then to\s+", c, flags=re.I)[0]
    c = re.sub(r"^(?:the )?(?:Senate|House)\s+", "", c)
    m = re.match(r"Appr/Sub-\s*(.+)$", c)
    if m:
        c = "Appropriations Subcommittee on " + m.group(1)
    c = re.sub(r"\s+[Cc]ommittee$", "", c).strip(" .,;")
    c = c.replace("&", " and ")
    c = re.sub(r"^Committee on Appropriations and Budget$", "Joint Committee on Appropriations and Budget", c)
    c = re.sub(r"^Veteran and Military", "Veterans and Military", c)
    c = re.sub(r"\s+", " ", c).strip()
    return c or None


def parent(sub):
    """The committee a House policy committee or subcommittee reports to, from the history's own words."""
    if sub.startswith("Appropriations and Budget"):
        return "Appropriations and Budget"
    return None


MODS = re.compile(r"^[,;]?\s*(?:as amended by committee substitute|amended by committee substitute|as amended|amended|"
                  r"strike the title|strike the enacting clause|and)\s*", re.I)


def after_mods(rest):
    rest = rest.strip()
    while True:
        new = MODS.sub("", rest, count=1)
        if new == rest:
            return rest.strip(" ,;")
        rest = new


_REASONS, _INDEX = {}, None
# The letter's formal opening, kept off the reasons: "Pursuant to the authority vested in me by Section 11 of Article VI
# of the Oklahoma Constitution, I have vetoed Enrolled House Bill 1796." (HB 1796 of 2023's index item).
OPENING = re.compile(r"^Pursuant to the authority vested in me[^.]*?\bI (?:have )?vetoed (?:Enrolled )?(?:House|Senate) Bill \d+\.?\s*", re.I)


def index_reasons():
    """{year: {"HB3186": the governor's reasons}} from the governor's vetoes index (data/ok/vetoes_index.html): items
    titled "59th legis. 2R House Bill:3186" (the 59th Legislature's second regular session: 2023 + 1 = 2024), "(overridden)"
    after some. Special sessions' bills ("1S ... House Bill:1005x") and items with no text (line-item vetoes, and
    2026's, which are only links) are left out."""
    global _INDEX
    if _INDEX is None:
        _INDEX = {}
        try:
            page = open(os.path.join(P.DATA, "vetoes_index.html"), encoding="utf-8", errors="replace").read()
        except OSError:
            page = ""
        for item in page.split('<div class="cmp-accordion__item"')[1:]:
            t = re.search(r'cmp-accordion__title">([^<]*)<', item)
            m = t and re.match(r"(\d+)(?:st|nd|rd|th) legis\. (\d)R (House|Senate) Bill:\s*0*(\d+)\b(?!x)", html.unescape(t.group(1)))
            if not m:
                continue
            year = 1907 + 2 * (int(m.group(1)) - 1) + int(m.group(2)) - 1
            paras = []
            for block in re.findall(r'(?s)class="cmp-text">(.*?)</div>', item):
                x = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</p>", "\n", block)))
                paras += [re.sub(r"\s+", " ", p).strip() for p in x.split("\n") if p.strip()]
            text_ = OPENING.sub("", "\n".join(p for p in paras if not re.search(r"Veto Message$", p)))
            k = ("HB" if m.group(3) == "House" else "SB") + m.group(4)
            if len(text_) > 40:
                _INDEX.setdefault(year, {}).setdefault(k, text_)
    return _INDEX


def veto_reasons(year):
    """{"HB3660": the governor's reasons} from the year's veto page, else the vetoes index, or {} (none saved)."""
    if year not in _REASONS:
        out = dict(index_reasons().get(year, {}))
        try:
            page = open(os.path.join(P.DATA, f"vetoes_{year}.html"), encoding="utf-8", errors="replace").read()
        except OSError:
            page = ""
        yearly = {}  # the yearly page wins over the index
        for block in re.findall(r'(?s)class="cmp-text">(.*?)</div>', page):
            x = re.sub(r"<[^>]+>", "", html.unescape(re.sub(r"<br\s*/?>|</p>", "\n", block)))
            for m in re.finditer(r"(House|Senate) (?:Bill|Joint Resolution) 0*(\d+) Veto Message\s*\n(.*?)"
                                 r"(?=(?:House|Senate) (?:Bill|Joint Resolution) \d+ Veto Message|\Z)", x, re.S):
                k = ("HB" if m.group(1) == "House" else "SB") + m.group(2)
                text_ = "\n".join(re.sub(r"\s+", " ", t).strip() for t in m.group(3).split("\n") if t.strip())
                if text_ and k not in yearly:
                    yearly[k] = text_
        out.update(yearly)
        _REASONS[year] = out
    return _REASONS[year]


def gov_kind(a):
    """The governor's action a history line records ("signed", "nosign", "veto", "pocket"), as decode() reads it."""
    low = a.lower()
    if re.match(r"approved by governor", low):
        return "signed"
    if re.match(r"becomes law without governor", low):
        return "nosign"
    if re.match(r"pocket veto", low):
        return "pocket"
    if re.match(r"vetoed\b", low):
        return "veto"
    return None


class Oklahoma(L.Rules):
    data_dir = P.DATA
    openstates = True  # Open States adds the lines LegiScan lacks (states/openstates_actions.py)
    tally_votes = True
    committee_max = 40  # House Appropriations and Budget, the largest, is under 40; the Senate has 48 members
    timezone = P.TIMEZONE
    lower = "H"
    gates = set()   # Floor votes are scheduled by each house's majority floor leader, not a committee.
    comm_vote_days = 4  # a committee's report ("CR filed") is entered the day after its vote, or after a weekend

    def __init__(self):
        super().__init__()
        self._pos = {}
        self.raw_titles = {}
        self._summaries = None
        self.sos_notes = {}  # session -> [(number, what the Secretary of State's file changed or disputes)]

    legislature_years = 2  # (a Legislature's special sessions, both years', are read with its odd year's key)

    def session_folders(self):
        """{first (odd) year of the Legislature: folder}: the even year's LegiScan session holds the whole Legislature,
        once it has at least as many bills as the odd year's (before then it's the second year's prefiled bills). With
        profile.py's SOURCE = "openstates", Open States' (data/ok/openstates/<odd year>/, states/ok/openstates_source.py)
        but for the Legislatures kept on LegiScan's copy (LEGISCAN_KEPT)."""
        out = self.legiscan_folders()
        if P.legiscan_on():
            return out
        from states.ok import openstates_source as OS
        out = {s: f for s, f in out.items() if s in P.LEGISCAN_KEPT}
        out.update({s: f for s, f in OS.folders().items() if s not in P.LEGISCAN_KEPT})
        return dict(sorted(out.items()))

    def specials(self, session):
        """The special sessions: LegiScan's or Open States' own sessions (special_folders())."""
        return super().specials(session)  # (from special_folders(): each source's)

    def bills(self, session, folder):
        # (Open States' lines are merged only into LegiScan's records.)
        from states.ok import openstates_source as OS
        self.openstates = P.legiscan_on() or not os.path.normpath(folder).startswith(os.path.normpath(OS.BASE) + os.sep)
        if os.path.normpath(folder).startswith(os.path.join(os.path.normpath(OS.BASE), "special") + os.sep):
            return L.bills(folder)  # (an extraordinary session's own folder: no inline blocks to pick out)
        return super().bills(session, folder)

    def special_folders(self):
        """LegiScan's special sessions, or with Open States' files the source, LegiScan's for the sessions kept on its
        copy (LEGISCAN_KEPT) and Open States' (data/ok/openstates/special/) for the others."""
        if P.legiscan_on():
            return super().special_folders()
        from states import openstates_tables as OT
        from states.ok import openstates_source as OS
        last_kept = max(P.LEGISCAN_KEPT, default=0) + P.YEARS - 1
        return [x for x in super().special_folders() if int(x[0].get("year_start") or 0) <= last_kept] + \
            [x for x in OT.special_folders(OS.BASE) if int(x[0].get("year_start") or 0) > last_kept]

    def legiscan_folders(self):
        out = {}
        size = lambda f: len(glob.glob(os.path.join(f, "bill", "*.json")))
        for year, folder in L.folders(self.data_dir).items():
            odd = P.session_of(year)
            if odd not in out or (year > odd and size(folder) >= size(out[odd])):  # the even year's folder wins
                out[odd] = folder
        return dict(sorted(out.items()))

    def veto_memo(self, session, rec):
        """The governor's reasons as his yearly veto page gives them (states/ok/vetoes.py: data/ok/vetoes_<year>.html;
        each "House Bill 3660 Veto Message" heading followed by a paragraph or two), for the year of the veto."""
        day = rec["keyDates"][6] or ""
        text_ = veto_reasons(int(day[:4])).get(rec["nums"][0]) if day else None
        return {"year": int(day[:4]), "signer": P.governor_on(day), "text": text_} if text_ else None

    def settle_lines(self, b, kind):
        """The Secretary of State's record of the enrolled bill (states/ok/sos.py), after LegiScan's and Open States'
        lines: its chapter ("Filed with the Secretary of State as Chapter 160, O.S.L. 2025", on the day the office got
        it), and the governor's action where neither copy has one, each marked "(the Secretary of State's record)". A
        veto the record shows overridden gets the override lines it lacks. Where the copies already give the governor's
        action and the record says otherwise, nothing changes; each such bill is kept in `self.sos_notes` for the check
        (convert.py's official_counts())."""
        num = L.number(b.get("bill_number") or "")
        xs = SOS.entries_for(b, num)
        if not xs:
            return
        hist = b.setdefault("history", [])
        said = {k for a in hist for k in [gov_kind(L.text(a.get("action")))] if k}
        over = {a.get("chamber") for a in hist if re.match(r"veto overridden", L.text(a.get("action")), re.I)}
        ks = {SOS.kind(x) for x in xs}
        law = next((x for x in xs if SOS.chapter(x)), None)
        filed = max((SOS.day(x.get("LEG_DATE_FILED")) for x in xs), default="")
        sent = max((a.get("date") or "" for a in hist if re.match(r"sent to governor", L.text(a.get("action")), re.I)), default="")
        gov_day = max((named_day(L.text(a.get("action")), (a.get("date") or "")[:10]) for a in hist
                       if gov_kind(L.text(a.get("action")))), default="")
        note = lambda what: self.sos_notes.setdefault(P.session_of(int((b.get("session") or {}).get("year_start") or 0)), []).append((num, what))
        add = []
        SAYS = " (the Secretary of State's record)"

        def line(day, action, chamber=""):
            add.append({"date": day or filed or gov_day or sent, "action": action + SAYS, "chamber": chamber,
                        "chamber_id": 0, "importance": 0, "sos": True})

        if kind == "bill" and not said & {"signed", "nosign", "veto", "pocket"} and ks & {"signed", "liv", "nosign", "veto", "pocket", "override"}:
            # The governor's action that neither copy has.
            x = next(x for x in xs if SOS.kind(x) in ("signed", "liv", "nosign", "veto", "pocket", "override"))
            k = SOS.kind(x)
            if k in ("signed", "liv"):
                d = SOS.day(x.get("LEG_DATE_SIGNED"))
                d = d if d and (not sent or d >= sent[:10]) else filed
                line(d, f"Approved by Governor {d[5:7]}/{d[8:]}/{d[:4]}" if d else "Approved by Governor")
                if k == "liv":
                    line(d, "Line item vetoed")
            elif k == "nosign":
                line(filed, "Becomes law without Governor's signature")
            elif k == "pocket":
                line(filed, "Pocket veto")
            else:
                d = SOS.veto_day(x) or filed
                line(d, f"Vetoed {d[5:7]}/{d[8:]}/{d[:4]}" if d else "Vetoed")
            note(f"governor's action added: {k}")
            said |= {"veto"} if k in ("veto", "override") else {k}
        if kind == "bill" and "override" in ks and law and "veto" in said and not {"S", "H"} <= over:
            for h in sorted({"S", "H"} - over):
                line(filed, "Veto overridden", h)
            note(f"override added in {'+'.join(sorted({'S', 'H'} - over))}")
        # Disagreements left as LegiScan has them (the module's docstring: the file's "LWOS" on laws signed).
        if "signed" in said and ks == {"nosign"}:
            note("the file says without signature; LegiScan's line says approved (kept)")
        if "nosign" in said and ks <= {"signed"}:
            note("the file says signed; LegiScan's line says without signature (kept)")
        if said & {"signed", "nosign"} and not law and ks & {"veto", "pocket"}:
            note("LOOK: a law here; the file says vetoed with no chapter")
        if law and kind == "bill":
            d = max(filed, gov_day)
            add.append({"date": d, "action": f"Filed with the Secretary of State as Chapter {SOS.chapter(law)}, O.S.L. {law['LEGIS_YEAR']}",
                        "chamber": "", "chamber_id": 0, "importance": 0, "sos": True})
        if add:
            b["history"] = hist + add
            self._pos.pop(b.get("bill_id"), None)

    def include(self, b):
        n = b.get("bill_number") or ""
        m = re.match(r"([A-Z]+)0*(\d+)X*$", n)  # (a special session's "HB1010XX", if LegiScan writes it so)
        if not m:
            return None
        if m.group(1) in ("HB", "SB"):
            return "bill"
        t = L.text(b.get("title"))
        if m.group(1) in ("HJR", "SJR") and AMENDMENT.search(t) and not NOT_AMENDMENT.search(t):
            return "amendment"
        return None

    def _at(self, b, a):
        """Where this line is in the bill's history (decode() is called once per line, in order)."""
        hist = b.get("history") or []
        key = b.get("bill_id")
        i = self._pos.get(key, 0)
        if i >= len(hist) or L.text(hist[i].get("action")) != a:
            i = next((j for j, x in enumerate(hist) if L.text(x.get("action")) == a), 0)
        self._pos[key] = i + 1
        return i

    def decode(self, a, h, b, kind):
        hist = b.get("history") or []
        i = self._at(b, a)
        prev, nxt = hist[:i], hist[i + 1:]
        origin = L.number(b.get("bill_number") or "X")[0]
        low = a.lower()
        R = lambda c: (h, "refer", f"REFERRED TO {c.upper()}", {"comm": c})

        # The governor.
        if re.match(r"approved by governor", low):
            return [("G", "signed", "Signed by the governor", {})]
        if re.match(r"becomes law without governor", low):
            return [("G", "nosign", "Became law without the governor's signature", {})]
        if re.match(r"pocket veto", low):
            return [("G", "veto", "Pocket veto: the governor didn't sign it within 15 days after the session ended", {})]
        if re.match(r"vetoed\b", low):
            return [("G", "veto", "Vetoed by the governor", {})]
        if re.match(r"veto overridden", low):
            return [(h, "override", a, {})]
        if re.match(r"sent to governor", low):
            return [(h, "sent", "DELIVERED TO GOVERNOR", {})]
        if re.match(r"returned by governor", low):
            return [("G", "unsent", a, {})]
        m = re.match(r"Filed with the Secretary of State as Chapter (\d+)", a)  # (settle_lines(): states/ok/sos.py)
        if m:
            return [("G", "chapter", a, {"num": int(m.group(1))})]
        if re.match(r"(?:referred for enrollment|enrolled\b)", low):
            # Unless it was recalled from enrollment and not enrolled again (HB 4248 of 2026: the House's vote agreeing
            # to the Senate's changes was rescinded).
            for x in nxt:
                t = L.text(x.get("action")).lower()
                if re.match(r"(?:referred for enrollment|enrolled\b)", t):
                    break
                if re.match(r"recalled from enrollment", t):
                    return [(h, None, a, {})]
            return [(h, "enrolled", "Passed both houses: referred for enrollment" if low.startswith("referred for enrollment") else a, {})]

        # Referrals.
        m = re.match(r"(?:Second Reading )?(?:re-?)?referred to (.+)$", a, re.I) or re.match(r"Withdrawn from Calendar; referred to (.+)$", a)
        if m and not re.match(r"(?:referred for|.*\b(?:engrossment|enrollment))", low):
            c = comm(m.group(1))
            if not c:
                return [(h, None, a, {})]
            # Superseded: the next step in this house is another referral (the bill was withdrawn from this committee,
            # or this is the oversight committee over the policy committee named next).
            for x in nxt:
                if x.get("chamber") != h:
                    continue
                t = L.text(x.get("action"))
                if re.match(r"(?:Withdrawn from .*Committee|Withdrawn from .*committee)", t) and not re.search(r"Calendar", t):
                    return [(h, None, a, {})]
                if re.match(r"(?:Second Reading )?referred to ", t, re.I) and comm(re.sub(r"^(?:Second Reading )?referred to ", "", t, flags=re.I)):
                    return [(h, None, a, {})]
                if re.match(r"(?:CR;|JCR;|Reported|Policy recommendation|Recommendation|Failed|General Order|Placed on|Direct to|"
                            r"(?:Third|Fourth) Reading|Measure)", t, re.I):
                    break
            return [R(c)]
        if re.match(r"(?:Second Reading, )?direct to (?:Joint )?Calendar", a, re.I):
            return [(h, "floor", a, {})]

        # Committee reports.
        m = re.match(r"Policy recommendation to the (.+?) committee; Do Pass(.*)$", a, re.I)
        if m:
            sub, to = comm(after_mods(m.group(2))), comm(m.group(1))
            return [(h, "report", f"Approved by the {sub} Committee", {"comm": sub}), R(to)]
        m = re.match(r"Recommendation to the full committee; Do Pass(.*)$", a, re.I)
        if m:
            sub = comm(after_mods(m.group(1)))
            out = [(h, "report", f"Approved by the {sub}", {"comm": sub})]
            return out + ([R(parent(sub))] if parent(sub) else [])
        m = re.match(r"J?CR; Do Pass(.*)$", a, re.I)
        if m:
            c = comm(after_mods(m.group(1)))
            return [(h, "report", f"REPORTED by the {c} Committee", {"comm": c})]
        m = re.match(r"Reported Do Pass(.*?)\s+committee; J?CR filed", a, re.I)
        if m:
            c = comm(after_mods(m.group(1)))
            return [(h, "report", f"REPORTED by the {c} Committee", {"comm": c})]
        if re.match(r"(?:Failed in Committee|(?:J?CR; )?Do not pass|Reported Do Not Pass)", a, re.I):
            return [(h, "commfail", a, {})]

        # The floor.
        if re.match(r"(?:Placed on General Order|General Order(?:,|$)|Advanced to Third Reading|Considered$)", a):
            return [(h, "floor", a, {})]
        if UNDO_PASS.match(a):
            last = next((L.text(x.get("action")) for x in reversed(prev) if x.get("chamber") == h and VOTE_LINE.search(L.text(x.get("action")))), "")
            return [(h, "reconsider" if PASS.match(last) else None, a, {})]
        m = PASS.match(a)
        if m:
            # Has this house already passed it (and not undone that)? Then this vote agrees to the other house's
            # changes, or to the conference report.
            standing, since = False, []
            for x in prev:
                t = L.text(x.get("action"))
                if x.get("chamber") == h and PASS.match(t):
                    standing, since = True, []
                elif x.get("chamber") == h and UNDO_PASS.match(t):
                    last = next((L.text(y.get("action")) for y in reversed(prev[:prev.index(x)]) if y.get("chamber") == h and VOTE_LINE.search(L.text(y.get("action")))), "")
                    if PASS.match(last):
                        standing = False
                else:
                    since.append(x)
            if m.group(1) == "Fourth" or standing:
                # Undone later (and not passed again): "Fourth Reading and signing rescinded".
                for x in nxt:
                    t = L.text(x.get("action"))
                    if x.get("chamber") == h and PASS.match(t):
                        break
                    if x.get("chamber") == h and UNDO_REPASS.match(t):
                        return [(h, None, a, {})]
                ccr = any(re.search(r"\bCCR adopted", L.text(x.get("action"))) and x.get("chamber") == h for x in since)
                return [(h, "ccr" if ccr else "concur", ("Agreed to the conference report and passed it again" if ccr else
                                                         "Agreed to the other house's changes and passed it again") + f" ({a})", {})]
            return [(h, "pass", f"PASSED {HOUSE[h].upper()}" + (" (emergency clause failed)" if re.search(r"Emergency failed", a, re.I) else ""),
                     {"amended": h != origin})]
        if FAIL.match(a):
            return [(h, "fail", a, {})]
        if re.match(r"Withdrawn by author|Withdrawn\.?$", a):
            return [(h, "withdrawn", "Withdrawn by the author", {})]
        return [(h, None, a, {})]

    def committee_vote(self, desc):
        """"House: Civil Judiciary Committee: DO PASS AS AMENDED BY CS", "Senate: Health & Human Services: DO PASS"
        (2023-24's Senate votes don't say "Committee"). A few name no committee ("Senate:  Committee: DO PASS"): left out."""
        m = re.match(r"(?:House|Senate):\s*([^:]*):\s*DO (?:NOT )?PASS", desc or "", re.I)
        if not m or L.text(m.group(1)) in ("", "Committee"):
            return None
        return comm(m.group(1))

    def floor_vote(self, desc):
        return bool(re.match(r"(?:House|Senate):\s*(?:THIRD READING|FOURTH READING|VETO OVERRIDE)", desc or "", re.I))

    def title(self, b):
        raw = L.text(b.get("title"))
        self.raw_titles[L.number(b.get("bill_number") or "")] = raw
        t = re.sub(r"\.\s+(?=(?:Effective date|Emergency)\b)", "; ", raw)
        parts = [p.strip() for p in re.split(r";\s*", t.rstrip(". ")) if p.strip()]
        keep = [p for p in parts if not STOCK.match(p)] or parts[:1]
        if self.include(b) == "amendment":
            keep = [p for p in keep if not re.match(r"^(?:Joint resolution|Constitutional amendment|(?:the )?Oklahoma Constitution|Constitution|Vote of the people)\.?$", p, re.I)]
            what = "; ".join(keep) or t
            return "Constitutional amendment: " + what[:1].upper() + what[1:]
        out = "; ".join(keep)
        if len(out) > 240:
            out = out[:240].rsplit(" ", 1)[0] + "…"
        return out[:1].upper() + out[1:]

    def summary(self, b):
        return ""

    def what(self, b):
        """The staff's bill summary of the bill's latest whole version read so far (states/ok/summaries.py): laws and
        vetoed bills since 2026-11-22, every other bill since 2026-12-02."""
        if self._summaries is None:
            self._summaries = S.read()
        return S.what(b, self._summaries)

    def topics(self, b, comms, title):
        subject = L.text(b.get("title")).split(";")[0].strip().rstrip(".").lower()
        return ([P.SUBJECT_TOPICS[subject]] if subject in P.SUBJECT_TOPICS else []) + \
            [P.COMMITTEE_TOPICS[c] for c in comms if c in P.COMMITTEE_TOPICS] + \
            [k for k, rx in P.TOPIC_WORDS.items() if rx.search(L.text(b.get("title")))]

    def narrow(self, b, title):
        return P.narrow_kind(L.text(b.get("title")))

    def link(self, b):
        return (b.get("state_link") or b.get("url") or "").replace("http://", "https://")

    def seat(self, session, pid, house, name):
        return _seats(int(session)).get(str(pid))  # (a special session's: its Legislature's seats)

    def earlier_key(self, b, kind):
        t = L.text(b.get("title"))
        if SHELL.match(t):
            return None
        parts = [p.strip().lower() for p in re.split(r"[;.]\s*", t) if p.strip() and not STOCK.match(p.strip())]
        # Without the subject that opens every title ("Motor vehicles; ..."), which would make unrelated bills look alike.
        key = re.sub(r"\b20\d\d\b", "", "; ".join(parts[1:])).strip()
        return key if len(key.split()) >= 4 else None


RULES = Oklahoma()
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
    """(records, number -> record index, fetched time, delegation), with earlier sessions' versions linked."""
    if session not in _LOADED:
        def finish(s, recs, index):
            # (Per session, before the next is read: raw_titles is keyed by number.)
            for r in recs:
                raw = RULES.raw_titles.get(r["nums"][0], "")
                r["shell"] = bool(SHELL.match(raw)) and r["stage"] <= 1
            if not L.SP.is_special(s):
                house_roll_calls(s, recs)
                senate_roll_calls(s, recs)
        recs, index, fetched = L.load_all(RULES, session, finish)
        older = {s: load_session(s)[0] for s in sessions() if session - 4 <= s < session}
        L.link_earlier(RULES, session, recs, older)
        _LOADED[session] = (recs, index, fetched)
    recs, index, fetched = _LOADED[session]
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


def agendas(session):
    """Bills on upcoming committee meetings, from LegiScan's calendar of each bill (legiscan_convert.agendas()), and the
    Senate's floor agenda (states/ok/floor.py, data/ok/floor.json: {day: [[section, [bills]]]}): every measure on it is a
    vote set for that day (on May 14, 2026's, 42 of 47 had a Senate step that day; the rest weren't records). The House's
    agenda (former.okhouse.gov/FloorAgenda/) isn't read: a long list (10% taken up the day listed). The House's committee
    meetings from its own data service (house_meetings()). states/ok/NOTES.md."""
    out = L.agendas(RULES, session)
    house_meetings(out, session)
    from states import floorcal
    since = floorcal.since(P.TIMEZONE)
    try:
        cal = json.load(open(os.path.join(P.DATA, "floor.json")))
    except (OSError, ValueError):
        cal = {}
    keys = {RULES.number(b) for b in L.bills(RULES.session_folders().get(session))} if cal and RULES.session_folders().get(session) else set()
    for day, sections in cal.items():
        if day.startswith("_") or day < since or int(day[:4]) not in (session, session + 1):  # (the biennium's own days)
            continue
        for _, bills in sections:
            for b in bills:
                if b in keys:
                    floorcal.add(out, b, floorcal.entry("Senate", f"{day}T00:00:00"))
    return out


def house_meetings(out, session, today=None, meetings=None):
    """The House's committee meetings (states/ok/house_agendas.py, data/ok/house_agendas.json) on LegiScan's calendar
    entries (out: bill -> [[committee, "YYYY-MM-DDTHH:MM:00"], ...]), today's and later: a cancelled meeting takes LegiScan's
    entries for it off (that committee, day and time; any time if the committee has no other meeting that day); a meeting
    sets its bills' entries to the House's time and adds the bills LegiScan lacks. A bill LegiScan has on a meeting whose
    agenda doesn't list it stays: on 2026's, 8 of 23 such bills had the committee's report within 3 days (HB 1782 on the
    March 3 Appropriations and Budget meeting). The committee's name as LegiScan's ("House A&B Finance Subcommittee",
    "House Joint Appropriations and Budget")."""
    from states import floorcal
    if meetings is None:
        try:
            meetings = json.load(open(os.path.join(P.DATA, "house_agendas.json")))
        except (OSError, ValueError):
            return
    today = today or date.today().isoformat()
    folder = RULES.session_folders().get(session)
    keys = {RULES.shown_number(session, b) for b in L.bills(folder) if RULES.include(b)} if folder else set()
    mine = [m for m in meetings if m["start"][:10] >= today and int(m["start"][:4]) in (session, session + 1)]
    for m in mine:
        m["name"] = RULES.agenda_name(L.hearing_name(f"House {m['title']} Hearing") or f"House {m['title']}")
    held = {(m["name"], m["start"][:10]) for m in mine if not m["cancelled"]}
    listed = defaultdict(set)  # (committee, day) -> the bills its meetings' agendas list
    for m in mine:
        if not m["cancelled"] and m["bills"]:
            listed[(m["name"], m["start"][:10])] |= set(m["bills"])
    for b in list(out):
        kept = []
        for e in out[b]:
            k = (e[0], e[1][:10])
            gone = any(m["cancelled"] and (m["name"], m["start"][:10]) == k and
                       (k not in held or f"{m['start']}:00" == e[1]) for m in mine)
            if not gone and b not in listed.get(k, ()):  # (an agenda's bills are set below, at the House's time)
                kept.append(e)
        out[b] = kept
    for m in mine:
        if m["cancelled"]:
            continue
        for b in m["bills"]:
            if b in keys:
                floorcal.add(out, b, [m["name"], f"{m['start']}:00"])
    for b in list(out):
        if out[b]:
            out[b].sort(key=lambda e: e[1])
        else:
            del out[b]


def parties(session, recs):
    return RULES.parties_.get(session, {})


# The House's own floor questions on a bill (states/ok/house_votes.py's files): the passage votes LegiScan's floor_vote()
# keeps. Not the emergency clause, amendments, motions to reconsider or to suspend the rules.
BILL_QUESTION = re.compile(r"^(?:THIRD READING|FOURTH READING|VETO OVERRIDE)\b", re.I)
HOUSE_DIFFS = []  # (session, bill, kind, day, names that differ) for the report
HOUSE_CHECK = {}  # session -> counts of what house_roll_calls() did (official_counts() prints them)
SENATE_DIFFS = []  # the same for senate_roll_calls()
SENATE_CHECK = {}


def _norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


_LATEST = {}


def latest_voters(S, ch="H"):
    """The people ids in the session's ten newest roll calls of one house (LegiScan's vote files, by id)."""
    if (S.folder, ch) not in _LATEST:
        got, n = set(), 0
        ids = sorted((int(os.path.basename(f)[:-5]) for f in glob.glob(os.path.join(S.folder, "vote", "*.json"))
                      if os.path.basename(f)[:-5].isdigit()), reverse=True)
        for rid in ids:
            rc = S.roll_call(rid) or {}
            if rc.get("chamber") == ch:
                got |= {m.get("people_id") for m in rc.get("votes") or []}
                n += 1
                if n >= 10:
                    break
        _LATEST[(S.folder, ch)] = got
    return _LATEST[(S.folder, ch)]


def house_names(session, S, files):
    """{name as the House writes it ("West (J)", "Caldwell (C)", "Crosswhite Hader", "Mr. Speaker"): seat or "H?Name"
    (Session.member())}, from LegiScan's people of the session: the last name, and the first name's (or nickname's)
    opening letters in the parentheses. "Mr. Speaker" is the House member LegiScan lists whom no floor roll call names
    (every member but the Speaker is named in each, yea, nay or excused)."""
    house = {pid: p for pid, p in S.people.items() if L.person_house(p) == "H"}
    by_last = defaultdict(list)
    for pid, p in house.items():
        by_last[_norm(p.get("last_name"))].append(pid)
    seen, out = set(), {}
    for kind, _, p in files:
        for name in p["names"]:
            if name in out:
                continue
            m = re.match(r"(.+?)\s*\(([^)]+)\)$", name)
            last, first = (m.group(1), m.group(2)) if m else (name, "")
            c = by_last.get(_norm(last), [])
            if first:
                c = [pid for pid in c if any(_norm(house[pid].get(k)).startswith(_norm(first)) for k in ("nickname", "first_name", "middle_name"))]
            elif len(c) > 1:
                # A last name two members shared, written bare once one left ("Lowe" for Dick Lowe after Jason Lowe's
                # last vote in 2025): the one still voting in LegiScan's newest House roll calls.
                c = [pid for pid in c if pid in latest_voters(S)] or c
            if len(c) == 1:
                out[name] = c[0]
                if kind == "F":
                    seen.add(c[0])
    never = [pid for pid in house if pid not in seen]
    if len(never) > 1:  # (a member who left before any vote: the Speaker is the one still voting)
        never = [pid for pid in never if pid in latest_voters(S)]
    if len(never) == 1:
        out["Mr. Speaker"] = never[0]
    return {name: S.member(pid, "H") for name, pid in out.items()}


def senate_names(session, S, files):
    """{name as the Senate Journal writes it ("Alvord", "McIntosh"): seat}, from LegiScan's people of the session by
    last name; of two with one last name, the one still voting in LegiScan's newest Senate roll calls."""
    senate = {pid: p for pid, p in S.people.items() if L.person_house(p) == "S"}
    by_last = defaultdict(list)
    for pid, p in senate.items():
        by_last[_norm(p.get("last_name"))].append(pid)
    out = {}
    for _, _, p in files:
        for name in p["names"]:
            if name in out:
                continue
            # (Two senators of one last name are "Thompson (Roger)" or "Thompson (R)" and "Thompson (Kristen)", 2023, as
            # the House writes its own; and a misspelling once, "Halls" for Senator Hall: a trailing "s" no senator has.)
            m = re.match(r"(.+?)\s*\(([^)]+)\)$", name)
            last, first = (m.group(1), m.group(2)) if m else (name, "")
            c = by_last.get(_norm(last), [])
            if not c and _norm(last).endswith("s"):
                c = by_last.get(_norm(last)[:-1], [])
            if first:
                c = [pid for pid in c if any(_norm(senate[pid].get(k)).startswith(_norm(first)) for k in ("nickname", "first_name", "middle_name"))]
            elif len(c) > 1:
                c = [pid for pid in c if pid in latest_voters(S, "S")] or c
            if len(c) == 1:
                out[name] = S.member(c[0], "S")
    return out


def house_roll_calls(session, recs):
    """The House's own roll calls (states/ok/house_votes.py, former.okhouse.gov; 2026-12-18) on the records' votes:
    - a House vote LegiScan has (floor: the same day and a tally within 3; committee: within comm_vote_days of the
      House's file, the nearest) takes the House's names and tally;
    - a House floor vote on the bill's passage (third or fourth reading, veto override) LegiScan lacks is added, when
      the record has a step that day; a committee vote LegiScan lacks is added;
    - a LegiScan House vote with no House file stays as it is, and is counted: once a Legislature's committee votes are
      all read (its index read through and every file saved), those are the committee votes to look at (none of 88
      in the sample of 2026-12-18 was off, so none is dropped).
    Names the House writes that match no LegiScan member stay as written ("H?Name"). Counts in HOUSE_CHECK."""
    from states.ok import house_votes as HV
    leg = P.legislature(session)
    files = [f for f in HV.votes(leg) if f[0] == "C" or re.search(r"Regular", f[2].get("session") or "")]
    if not files:
        return
    d = HV.load(leg)
    complete = all(d["walked"].get(f"comm{y}") for y in HV.years_of(leg) if y <= date.today().year) and \
        not [k for k in d["listed"] if k not in d["comm"] and k not in d["missing"]]
    chamber_roll_calls(session, recs, "H", files, complete)


def senate_roll_calls(session, recs):
    """The Senate's floor roll calls and committee votes from the Senate Journal (states/ok/senate_journal.py; 2026-12-30),
    on the records' votes as house_roll_calls() puts the House's: a Senate vote LegiScan has (floor: the same day and a
    tally within 3, any question; committee: the report within comm_vote_days of LegiScan's vote, the nearest) takes the
    Journal's names and tally (the Journal's own count after a Rule 8-31B correction, which LegiScan's copy misses); a
    passage vote, or a committee report, LegiScan lacks is added. Checked on 2026's 54 journals: 590 of 615 floor votes
    and 709 of 718 committee reports matched LegiScan's tally, the committee votes' names all the same. Counts in
    SENATE_CHECK."""
    from states.ok import senate_journal as SJ
    files = []
    for y in (session, session + 1):
        for day, d in sorted(SJ.votes(y).items()):
            dd = f"{day[:4]}-{day[4:6]}-{day[6:]}"
            for i, v in enumerate(d.get("floor") or []):
                if not v.get("bill"):
                    continue
                ns = {n: "Y" for n in v["aye"]}
                ns.update({n: "N" for n in v["nay"]})
                ns.update({n: "E" for n in v["excused"] + v["other"]})
                res = v.get("result") or ""
                files.append(("F", f"{day}-{i}", {"bill": v["bill"], "date": dd, "names": ns, "motion": v.get("motion") or "",
                                                  "yea": v["counts"].get("aye", len(v["aye"])), "nay": v["counts"].get("nay", len(v["nay"])),
                                                  "result": "FAILED" if re.search(r"fail|lost|not", res) else "PASSED" if res else ""}))
            for i, r in enumerate(d.get("comm") or []):
                if not r["aye"] and not r["nay"]:
                    continue  # (a report printed without its roll call, 2023's: no vote to add or to take names from)
                ns = {n: "Y" for n in r["aye"]}
                ns.update({n: "N" for n in r["nay"]})
                files.append(("C", f"{day}-c{i}", {"bill": r["bill"], "date": dd, "names": ns, "motion": r["motion"],
                                                   "yea": len(r["aye"]), "nay": len(r["nay"]), "result": "PASSED",
                                                   "committee": r["committee"]}))
    if files:
        chamber_roll_calls(session, recs, "S", files, False)


def chamber_roll_calls(session, recs, ch, files, complete):
    """house_roll_calls() and senate_roll_calls(): one house's own roll calls, files [(kind "F" or "C", key, {bill, date,
    yea, nay, names {name: "Y", "N", "E" or "C"}, motion, result, committee})], on the records' votes. complete: every
    committee vote of the house is read (LegiScan's with none to match are then counted apart)."""
    S = L.Session(RULES, session)
    names = house_names(session, S, files) if ch == "H" else senate_names(session, S, files)
    by_bill = defaultdict(list)
    for kind, key, p in files:
        by_bill[p["bill"]].append((kind, key, p))
    check = defaultdict(int)
    unknown = set()
    DIFFS = HOUSE_DIFFS if ch == "H" else SENATE_DIFFS
    who = "House" if ch == "H" else "Senate"

    def encode(p, kind, comm_name):
        ns = []
        for name, how in p["names"].items():
            if how in ("N", "E", "C"):
                seat = names.get(name)
                if not seat:
                    unknown.add(name)
                    seat = f"{ch}?{name}"
                ns.append([seat, "N" if how == "N" else "A"])
        v = [ch, kind, comm_name, p["date"], p["yea"], p["nay"], ns]
        won = True if re.match(r"PASSED|ADOPTED|CARRIED", p["result"]) else False if re.search(r"FAIL|LOST", p["result"]) else None
        did = L.committee_did(p["motion"]) if kind == "C" else []
        if did:
            v += did
        elif won is not None and won != (p["yea"] > p["nay"]):
            v.append("P" if won else "F")
        return v

    from datetime import date as _d
    days = lambda a, b: abs((_d.fromisoformat(a) - _d.fromisoformat(b)).days) if a and b else 99
    for r in recs:
        mine = [f for n in r["nums"] for f in by_bill.get(n, [])]
        if not mine:
            continue
        votes = r.get("votes") or []
        used = set()
        out = []
        acts = defaultdict(list)
        for v in r.get("vers") or []:
            for a in v.get("actions") or []:
                acts[str(a[0])[:10]].append(str(a[1]))
        for v in votes:
            if v[0] != ch or v[1] not in ("F", "C"):
                out.append(v)
                continue
            if v[1] == "F":
                # The same day and a tally within 3; or, for a vote that is the history line's tally alone, the same
                # tally a day off (HB 1576 of 2025: LegiScan's line "Veto overridden: Ayes: 76 Nays: 12" is dated
                # 05-30, the House's roll call 05-29).
                c = [(abs(p["yea"] - v[4]) + abs(p["nay"] - v[5]), key) for kind, key, p in mine
                     if kind == "F" and key not in used and (ch == "S" or BILL_QUESTION.match(p["motion"])) and
                     (p["date"] == v[3] or (not v[6] and (p["yea"], p["nay"]) == (v[4], v[5]) and days(p["date"], v[3]) <= 1))]
                c = [x for x in c if x[0] <= 3]
            else:
                # (The Senate's: the same committee where both name one, unless the tally is the same: a bill heard by two
                # committees a few days apart, HB 2516 of 2025, Appropriations 19-4 and Education 5-3. The House files'
                # names are their headers', not compared with LegiScan's yet.)
                c = [(days(p["date"], v[3]) * 10 + abs(p["yea"] - v[4]) + abs(p["nay"] - v[5]), key) for kind, key, p in mine
                     if kind == "C" and key not in used and days(p["date"], v[3]) <= RULES.comm_vote_days and
                     (ch == "H" or not v[2] or not p.get("committee") or comm(p["committee"]) == v[2] or
                      (p["yea"], p["nay"]) == (v[4], v[5]))]
            if not c:
                check[f"LegiScan {v[1]} votes with no {who} file" + (" (all read)" if v[1] == "C" and complete else "")] += 1
                out.append(v)
                continue
            key = min(c)[1]
            used.add(key)
            p = next(p for kind, k, p in mine if k == key)
            new = encode(p, v[1], v[2] if v[1] == "C" else None)
            new[3] = v[3]  # (the record's day, which its step has)
            if len(v) > 9 and len(new) <= 9:  # (a companion's vote keeps its mark: twins.of_bill())
                new = new + [None] * (9 - len(new)) + v[9:]
            same_tally = (v[4], v[5]) == (new[4], new[5])
            same_names = sorted(map(tuple, v[6])) == sorted(map(tuple, new[6]))
            # (A vote LegiScan has no roll call of is the history line's tally alone, no names: tally_votes.)
            tally_only = v[1] == "F" and not v[6] and v[4] + v[5] < 100
            check[f"{v[1]} matched"] += 1
            check[f"{v[1]} same tally"] += same_tally
            if tally_only:
                check["F names added to a tally-only vote"] += 1
            else:
                check[f"{v[1]} same names"] += same_names and same_tally
                if not same_names and len(DIFFS) < 40:
                    DIFFS.append((session, r["nums"][0], v[1], v[3], v[4:6], new[4:6], sorted(set(map(tuple, v[6])) ^ set(map(tuple, new[6])))))
            out.append(new)
        for kind, key, p in mine:
            if key in used:
                continue
            if kind == "F":
                if not BILL_QUESTION.match(p["motion"]):
                    continue
                # (Only with a House line that day that gives this tally, or the House's passage: a day with only the
                # Senate's lines isn't enough.)
                tl = re.compile(rf"Ayes:?\s*{p['yea']}\W+Nays:?\s*{p['nay']}\b")
                if not any(tl.search(t) or (t == f"PASSED {who.upper()}" and p["motion"].startswith("THIRD")) for t in acts.get(p["date"], [])):
                    check[f"{who} floor files with no step that day"] += 1
                    continue
                out.append(encode(p, "F", None))
                check["F added"] += 1
                DIFFS.append((session, r["nums"][0], "F added", p["date"], p["motion"], p["yea"], p["nay"]))
            else:
                cname = comm(p.get("committee") or "") or None
                out.append(encode(p, "C", cname))
                check["C added"] += 1
                DIFFS.append((session, r["nums"][0], "C added", p["date"], cname, p["yea"], p["nay"]))
        out.sort(key=lambda v: v[3] or "")
        r["votes"] = out
        from states import vote_result
        vote_result.mark(r, "ok")
    check["names not matched to a member"] = len(unknown)
    if unknown:
        check["e.g. " + ", ".join(sorted(unknown)[:5])] = 1
    (HOUSE_CHECK if ch == "H" else SENATE_CHECK)[session] = dict(check)


def roll_call_counts(session):
    """official_counts()'s lines on the houses' own roll calls (house_roll_calls(), senate_roll_calls())."""
    out = []
    hc = HOUSE_CHECK.get(session)
    if hc:
        # (The House's own roll calls, states/ok/house_votes.py: how many LegiScan's agree with, what was added or dropped,
        # and names no member of LegiScan's matches, which then show as written.)
        out.append(("LOOK", f"{session}: the House's own roll calls: " + ", ".join(f"{k} {v}" for k, v in hc.items())))
        if hc.get("names not matched to a member", 0) > 3:
            out.append(("FAIL", f"{session}: {hc['names not matched to a member']} names in the House's roll calls match no member (house_names())"))
    elif session < date.today().year:
        out.append(("LOOK", f"{session}: no House roll calls of its own saved (data/ok/house_votes/{P.legislature(session)}.json.gz)"))
    sc = SENATE_CHECK.get(session)
    if sc:
        # (The Senate Journal's roll calls and committee reports, states/ok/senate_journal.py.)
        out.append(("LOOK", f"{session}: the Senate Journal's roll calls: " + ", ".join(f"{k} {v}" for k, v in sc.items())))
        if sc.get("names not matched to a member", 0) > 3:
            out.append(("FAIL", f"{session}: {sc['names not matched to a member']} names in the Senate Journal match no member (senate_names())"))
    return out


def official_counts(session, recs):
    """test/data_check.py's check against the Secretary of State's file (states/ok/sos.py; 2026-12-18): [(level, line)].
    Laws and vetoes standing (the regular sessions' bills) against the file's; FAIL when they differ by more than 2 for
    a Legislature whose second year has ended, else LOOK. And what the file changed or disputes (settle_lines())."""
    out = roll_call_counts(session)
    if not SOS.index():
        return [("LOOK", f"{session}: no copy of the Secretary of State's legislation list (data/ok/sos/legislation.json)")] + out
    theirs = SOS.counts(session)
    bills = [r for r in recs if r.get("_kind") == "bill" and not r.get("xs")]
    laws = sum(1 for r in bills if r["stage"] == 5)
    vetoes = sum(1 for r in bills if r["stage"] == 6)
    chap = sum(1 for r in bills if r["stage"] == 5 and r.get("chapter"))
    done = date.today().year > session + 1
    off = abs(laws - theirs["laws"]) + abs(vetoes - theirs["vetoes"])
    out = [("FAIL" if done and off > 2 else "LOOK",
            f"{session}: laws {laws} (with a chapter {chap}) and vetoes standing {vetoes}; the Secretary of State's file: "
            f"{theirs['laws']} laws ({theirs['overrides']} over a veto) and {theirs['vetoes']} vetoes ({theirs['pocket']} pocket)")] + out
    notes = RULES.sos_notes.get(session) or []
    if notes:
        out.append(("LOOK", f"{session}: the Secretary of State's file changed or disputes {len(notes)} records: "
                            + "; ".join(f"{n} {w}" for n, w in notes[:8])))
    return out


if __name__ == "__main__":
    for s in sessions():
        recs = load_session(s)[0]
        print(s, len(recs), "records;", RULES.checks.get(s))

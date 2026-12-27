"""Reading LegiScan's downloaded files (legiscan.py) into the record shape build_data.py reads, for the states whose
legislatures' websites turn automated readers away: Tennessee, Oklahoma, Maine, Rhode Island and Vermont. Never calls
LegiScan's API: only data/<st>/legiscan/<session_id>/ (bill/<number>.json, vote/<roll_call_id>.json,
people/<people_id>.json, meta.json; see legiscan.py's docstring). LegiScan's data is CC BY 4.0: every page built from it
credits LegiScan in "About this data" (each state's how.html) and links each bill to its LegiScan page.

A state's convert.py subclasses `Rules`, saying what's particular to it (which bills to show, how its history lines read,
its committees, titles, topics, links), and passes it to `load_session()`. What's shared:

- Sessions: each regular session's folder, keyed by its first year (`year_start`): a two-year session (Tennessee's General
  Assembly) is "2025", as for California and Washington. Special sessions (2026-12-14; docs/features.md, "Special
  sessions") are read with the regular session whose years they fall in (`load_all()`, `Rules.specials()`): LegiScan's own
  special sessions (Oklahoma's "2024 3rd Special Session", data/<st>/legiscan/<session_id>/ with "special": 1 in its
  meta.json), and blocks of numbers inside a regular session's files (`Rules.inline_from`: Tennessee's extraordinary
  sessions, bills 6001, 7001 ...); each record is marked "xs" and numbered "HBXA1" by states/special.py.
- Steps: the state's `decode()` turns each history line into steps of one shared vocabulary (KINDS below), each with the
  house where it happened. Stages, the committee a bill is in, its first committee's fate and its key dates are worked
  out from the steps, never from LegiScan's `status` or `progress` (summaries: Tennessee's vetoes are "Enrolled" there).
  `check()` compares the two and is printed by `python3 states/<st>/convert.py`.
- Companions: `Rules.group()` can put bills together as one record (Tennessee files every bill twice, a House and a
  Senate number with the same text: LegiScan's `sasts` "Crossfiled"). Steps from all of them are read in date order,
  each house's state kept apart: a House bill passed and received in the Senate is "in the Senate committee" while its
  Senate companion is there.
- Passed both houses: enrolled (`enrolled`), or both houses passed it and the second didn't amend it, or the first agreed
  to the second's changes (`concur` after the last passage), or both houses adopted a conference report. A passage the
  house reconsidered (`reconsider` right after it) doesn't count until it passes again.
- Laws: signed, law without signature, a veto overridden by both houses, or a chapter number without a veto that stood.
  Constitutional amendments stop at stage 3 (they go to the voters).
- Votes: roll calls member by member (vote/<id>.json), tied to a history step: a floor vote has the date and house of a
  passage, concurrence, conference report or override and the same tally (LegiScan attaches some roll calls to the wrong
  bill: Tennessee's SB 5 of 2025 carries another bill's House votes); a committee vote, the date and house of a committee
  step. Noes are "N", not voting or absent "A"; members by seat ("S:12") when `Rules.seat()` knows them, else "S?Name".
"""
import glob, html, json, os, re
from datetime import date
from collections import defaultdict
from states.undated import settle
from states.named_day import named_day
from states import twins as TW
from states import special as SP

# The shared step vocabulary a state's decode() returns: (house, kind, text, extra).
#   refer (extra: comm), report (a committee approved it; extra comm), subreport (a subcommittee did), held (set aside
#   without a vote), commfail (voted down in committee), floor (placed on a floor calendar), pass (extra amended=True when
#   the house amended it), fail (failed on the floor), reconsider, concur (agreed to the other house's changes), ccr
#   (a conference report adopted by this house), enrolled, sent (to the governor), signed, nosign (law without signature),
#   veto, override (this house overrode the veto), chapter (extra num, private=True for a private/local act), withdrawn,
#   recall, unsent (the governor gave it back before acting: Tennessee's SB 1758 of 2026), replaced (this number gave way to
#   its companion, which carries on), None (kept as written; changes nothing).
KINDS = {"refer", "report", "subreport", "held", "commfail", "floor", "pass", "fail", "reconsider", "concur", "ccr",
         "enrolled", "sent", "signed", "nosign", "veto", "override", "chapter", "withdrawn", "recall", "unsent", "replaced", None,
         "second"}  # (ordered to a third reading: Vermont's second-reading vote; changes nothing, but can carry a roll call)
HOUSE = {"S": "Senate", "H": "House"}
CREDIT = "LegiScan"
CREDIT_URL = "https://legiscan.com/"


def text(x):
    # (Maine's lines double "the": "ACCEPTANCE of the The Majority Ought to Pass Report", 2026-11-22.)
    return re.sub(r"\b([Tt]he) The\b", r"\1", re.sub(r"\s+", " ", html.unescape(x or "")).strip())


def read_json(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def of_its_time(contacts, session, years=2):
    """Whether a contacts_<session>.json names that session's own members: written ("fetched") no later than the session's
    last year. One written afterwards (Tennessee's, Maine's and the District's 2023 files, made in November 2026) lists
    the members of its writing, whose seats then may not be theirs."""
    f = str((contacts or {}).get("fetched") or "")[:4]
    return f.isdigit() and int(f) <= session + years - 1


def own_contacts(data_dir, session, newest, years=2):
    """The contacts file that ties a session's voters to seats: the newest session's always; an earlier one's own file
    when it is of its time (of_its_time()), else {} and its voters keep their names. (Until 2026-12-18 only the newest
    session's: when LegiScan listed 2027's prefiled bills, Tennessee's, Oklahoma's and Maine's 2025-26 votes, still the
    main page's, lost their seats; test/data_check.py's check_sitting_names() found it.)"""
    c = read_json(os.path.join(data_dir, f"contacts_{session}.json"), {}) or {}
    return c if newest or of_its_time(c, session, years) else {}


def folders(data_dir, base=None):
    """{first year: folder} for each regular session downloaded with at least 100 bills, or with any bills when it
    starts this year or later (the next Legislature's prefiled bills, a session's first weeks). base: the folder of the
    sessions when it isn't data_dir/legiscan (a fallback copy in the LegiScan job's own folder, data/legiscan/<st>/)."""
    out = {}
    from datetime import date
    this_year = date.today().year
    for f in glob.glob(os.path.join(base or os.path.join(data_dir, "legiscan"), "*", "meta.json")):
        meta = read_json(f, {}) or {}
        s = meta.get("session") or {}
        folder = os.path.dirname(f)
        least = 1 if int(s.get("year_start") or 0) >= this_year else 100
        if s.get("special") or len(glob.glob(os.path.join(folder, "bill", "*.json"))) < least:
            continue
        out[int(s["year_start"])] = folder
    return dict(sorted(out.items()))


def shape(action):
    """A history line's wording without its numbers ("Passed H., Ayes 90, Nays 2" -> "passed h., ayes #, nays #")."""
    return re.sub(r"\d+", "#", text(action).lower())


# A clerk's test entry, not a bill (Rhode Island's H 9999 of 2023-25, "Test Test Test", "Test Bill", "JUST A TEST", and
# H 6534 of 2025, "TEST 2222222", all in LegiScan's copy; found 2026-12-02): left out everywhere.
_TEST = re.compile(r"\s*(?:just a )?test(?:\s+(?:test|bill|[A-Z]{1,4} ?\d+|\d+))*\s*", re.I)


def test_bill(b):
    return bool(_TEST.fullmatch(text(b.get("title")) or "")) and bool(_TEST.fullmatch(text(b.get("description")) or ""))


def bills(folder):
    """The folder's bills, each brought up to date from the last master list where the full copy is older (legiscan.py
    reads the master list every run, but each bill's full record only within a daily allowance or with Sunday's
    dataset): meta.json's "ml" for the bill holds the master list's status, status date, last action and its date. When
    its change_hash differs from the saved copy's and its last action is newer than (or on the day of, and not among)
    the saved history's lines, that action is added as a history line, so stages don't wait for the full record. The
    master list doesn't say which house acted: the house that most often writes the same wording (numbers aside) in this
    session's histories, else the bill's current house. A bill whose saved copy is current is read as it is."""
    out = []
    for f in sorted(glob.glob(os.path.join(folder, "bill", "*.json"))):
        b = (read_json(f) or {}).get("bill")
        if b and not test_bill(b):
            out.append(b)
    ml = {k: v["ml"] for k, v in ((read_json(os.path.join(folder, "meta.json"), {}) or {}).get("bills") or {}).items()
          if isinstance(v, dict) and v.get("ml")}
    stale = [b for b in out if (ml.get(str(b.get("bill_id"))) or {}).get("change_hash") not in (None, b.get("change_hash"))]
    if stale:
        houses = defaultdict(lambda: defaultdict(int))
        for b in out:
            for a in b.get("history") or []:
                houses[shape(a.get("action"))][a.get("chamber") or ""] += 1
        for b in stale:
            m = ml[str(b["bill_id"])]
            day, act = (m.get("last_action_date") or "")[:10], text(m.get("last_action"))
            hist = list(b.get("history") or [])
            latest = max(((a.get("date") or "")[:10] for a in hist), default="")
            if day and act and day >= latest and not any((a.get("date") or "")[:10] == day and text(a.get("action")) == act
                                                         for a in hist):
                seen = houses.get(shape(act))
                ch = max(seen, key=seen.get) if seen else (b.get("current_body") or "")
                hist.append({"date": day, "action": act, "chamber": ch, "chamber_id": 0, "importance": 0, "masterlist": True})
                b["history"] = hist
            if m.get("status") is not None:
                b["status"], b["status_date"] = m["status"], m.get("status_date") or b.get("status_date")
    # Lines dated after today haven't happened: Oklahoma gives each prefiled bill its "First Reading" (and "Authored by")
    # on the day the session opens (HB 1001 of 2027, filed in November 2026: "2027-02-01 First Reading"). They show
    # from that day; until then the bill has no history and settle() dates it.
    today = date.today().isoformat()
    for b in out:
        if any((a.get("date") or "")[:10] > today for a in b.get("history") or []):
            b["history"] = [a for a in b["history"] if (a.get("date") or "")[:10] <= today]
    return out


def people(folder):
    """people_id -> LegiScan's person record (everyone who served in the session, those who left included)."""
    out = {}
    for f in glob.glob(os.path.join(folder, "people", "*.json")):
        p = (read_json(f) or {}).get("person")
        if p:
            out[p["people_id"]] = p
    return out


def person_house(p, default=None):
    """A person's house from the district ("SD-028", "HD-075"): LegiScan's `role` is sometimes stale (Tennessee's Joseph
    Hensley, a senator since 2013, is "Rep" in 2023-24's people)."""
    d = (p.get("district") or "").upper()
    return "S" if d.startswith("SD") else "H" if d.startswith("HD") else default or {"Sen": "S", "Rep": "H"}.get(p.get("role"))


def district_of(p):
    m = re.search(r"(\d+)\s*([A-Z]?)$", p.get("district") or "")
    return int(m.group(1)) if m else 0


def number(bill_number):
    """"HB0005" -> "HB5", "SJR0001" -> "SJR1". Oklahoma writes its special sessions' bills "HB 1010XX" (the second special
    session): if LegiScan's copy keeps the X's, they go ("HB1010"; the record's own number says the session: "HBXB1010")."""
    m = re.match(r"([A-Z]+)0*(\d+)X*$", bill_number)
    return f"{m.group(1)}{m.group(2)}" if m else bill_number


def special_folders(data_dir):
    """[(LegiScan's session record, folder)] for each special session downloaded with any bills (legiscan.py keeps them
    for Tennessee, Oklahoma, Maine and Rhode Island since 2026-12-14)."""
    out = []
    for f in glob.glob(os.path.join(data_dir, "legiscan", "*", "meta.json")):
        s = (read_json(f, {}) or {}).get("session") or {}
        folder = os.path.dirname(f)
        if int(s.get("special") or 0) and glob.glob(os.path.join(folder, "bill", "*.json")):
            out.append((s, folder))
    return out


def first_day(bs):
    """The earliest history day among bills (a special session's place in order)."""
    return min(((a.get("date") or "")[:10] for b in bs for a in b.get("history") or [] if a.get("date")), default="9999")


def special_bill(b):
    """A bill from one of LegiScan's own special sessions (its record's session says so): a state's files keyed by the
    regular session's numbers (Rhode Island's explanations, Maine's laws.json) have nothing for it."""
    return bool(int((b.get("session") or {}).get("special") or 0))


def fetched(folder, tz):
    """When the newest bill in the folder was read (meta.json), as "YYYY-MM-DD HH:MM" in the state's time zone tz (its
    profile's TIMEZONE, as every other state's stamp and build_data.py's last_checked(); it was UTC until 2026-11-23,
    which put the pages' "updated" time hours ahead)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    meta = read_json(os.path.join(folder, "meta.json"), {}) or {}
    # (the master list, read every run, keeps every bill's stage current: legiscan.py and bills())
    t = max([b.get("fetched") or 0 for b in (meta.get("bills") or {}).values()] + [meta.get("masterlist_time") or 0])
    if not t:
        return (meta.get("dataset_date") or "") + " 00:00"
    return datetime.fromtimestamp(t, ZoneInfo(tz)).strftime("%Y-%m-%d %H:%M")


class Rules:
    """What a state's convert.py says about its own data. Override what differs."""
    data_dir = ""          # data/<st>
    timezone = None        # the state's profile TIMEZONE (each state sets it: fetched())
    lower = "H"
    gates = set()          # committees that schedule floor votes (a report sending a bill there sends it to the floor)
    # True: a floor roll call the tally can't place goes to the next untied floor step of that day and house in the
    # history of the bill it's filed under (Rhode Island's history lines carry no tallies, and companions in one record
    # often pass the same house the same day).
    votes_by_version = False
    # Days after a committee roll call that the history's committee step can be dated (Oklahoma's committee report is
    # entered the next day, or after a weekend: "CR filed"). 0: the same day only.
    comm_vote_days = 0

    # True: a floor vote with no roll call of its own is kept by the tally its history line gives, with no names
    # (Oklahoma's "Measure passed: Ayes: 35 Nays: 6", about 200 of 6,100 in 2023-26).
    tally_votes = False
    # The most members a committee of the state can have: a "committee" vote counting more is a floor's or another bill's
    # (Oklahoma's four of 2023-02-07, "Committee On Judiciary: DO PASS", 47-0). None: not checked.
    committee_max = None

    # True: lines LegiScan's copy lacks or has late are added from Open States' bulk files (states/openstates_actions.py:
    # Tennessee, Oklahoma, Maine, Rhode Island, 2026-12-14).
    openstates = False
    # A bill with cosponsors and no primary sponsor: True shows the first cosponsor as its sponsor; False shows no sponsor
    # ("—") and keeps them all cosponsors (Maine from Open States' files, whose 2023-24 copy lacks 84 bills' sponsors,
    # 2026-12-17).
    lead_from_cosponsors = True

    def __init__(self):
        self.parties_ = {}   # session -> {(house, name): "D"/"R"}
        self.checks = {}     # session -> LegiScan's status against the stages here

    def veto_memo(self, session, rec):
        """The governor's veto message for a vetoed record ({year, signer, text}), from a source of the state's own
        (LegiScan carries none), or None."""
        return None

    def include(self, b):
        """"bill", "amendment" (a constitutional amendment), or None to leave it out."""
        return "bill" if b.get("bill_type") == "B" else None

    def prepare(self, b, kind):
        """A hook run on each included bill before its history is read: a state can add lines its own official source
        settles and LegiScan's record lacks (Maine's bill pages: `page_lines()` in states/me/convert.py)."""

    def settle_lines(self, b, kind):
        """A hook run on each included bill after Open States' lines are added: a state adds what an official record of
        the outcome settles that both copies lack (Oklahoma's Secretary of State's file: each law's chapter, and the
        governor's action where neither has it; states/ok/sos.py, 2026-12-18)."""

    def decode(self, action, chamber, b, kind):
        """One history line -> [(house, kind, text, extra)]; house "" where the line names none. extra may carry
        "tally": (yes, no) when the line's tally isn't written "Ayes N, Nays N" (tally_of), and "date" when the line's
        own wording dates the event better than the journal day it's filed under (Vermont's "Signed by Governor on June 13,
        2024", filed under May 10)."""
        return [(chamber, None, action, {})]

    # Step kinds besides pass, fail, concur, ccr and override that a floor roll call can be tied to (Vermont: "second").
    vote_kinds = ()
    # Whether the steps since the later passage of an amended version show the houses still apart (the shared "differ",
    # work_out()); None: the amended passage is enough.
    differs = None

    def decode_line(self, i, action, chamber, b, kind):
        """decode() with the line's index in b["history"], for states whose lines need their neighbors (Vermont's House
        writes a roll call's result on its own line next to the question). Default: decode()."""
        return self.decode(action, chamber, b, kind)

    def forget(self, b):
        """Drop what decode_line() kept of bill b's history, which has changed (Maine reads a bill's lines all at once)."""

    def committee_vote(self, desc):
        """A roll call's description -> the committee's name if it's a committee vote, else None (a floor vote)."""
        return None

    def floor_vote(self, desc):
        """Whether a floor roll call can be a vote on the bill itself (not on an amendment or a motion)."""
        return not re.search(r"amend", desc or "", re.I)

    def keeps_vote(self, step, steps, tally):
        """Whether the floor roll call tied to this step is a vote on the bill (Maine leaves out a vote between two
        committee reports that were both for it)."""
        return True

    def group(self, bills_by_number):
        """Lists of bill numbers shown as one record. Default: each alone."""
        return [[n] for n in bills_by_number]

    def title(self, b):
        return text(b.get("title"))

    def summary(self, b):
        return text(b.get("description"))

    def what(self, b):
        """("What it does" text, "From the ....") or None."""
        return None

    def topics(self, b, comms, title):
        return []

    def narrow(self, b, title):
        return ""

    def link(self, b):
        return b.get("state_link") or b.get("url") or ""

    def seat(self, session, people_id, house, name):
        """A member's seat id for votes ("S:12"), or None."""
        return None

    def comm_name(self, name):
        return name

    def earlier_key(self, b, kind):
        """The text that finds the same bill in an earlier session (None: never linked)."""
        return None

    def hearing_committee(self, b, entry):
        """The committee (with its house) holding a calendar entry whose description doesn't name one (`agendas()`), or
        None to leave it out."""
        return None

    def history_meetings(self, b):
        """What the bill's own history says of its committee meetings (`agendas()`), as (standing, dropped, named):
        - standing: meetings it's set for that nothing later undid, [(committee with its house, "YYYY-MM-DD")], past ones
          too: Tennessee's "Placed on s/c cal Cities & Counties Subcommittee for 3/18/2026" (LegiScan's calendar lacks
          its House hearings);
        - dropped: meetings the calendar may still list that the history says it was taken off, [(committee, day)],
          committee None for any that day: Tennessee's "Taken off notice ...", "Meeting Canceled", Rhode Island's
          "Meeting postponed (04/22/2025)";
        - named: {day: {committees}}, every meeting the history ever set it for: a calendar entry that day naming another
          committee is left out (LegiScan labels about one in seven of Tennessee's 2025-26 hearings with the wrong
          committee, "Senate Revenue Subcommittee of Finance, Ways & Means" for bills the history places before State and
          Local Government).
        Names go through `agenda_name()`. Default: nothing."""
        return [], [], {}

    def agenda_name(self, name):
        """A meeting's committee as the page shows it, the same for both sources (`agendas()`). Default: as given."""
        return name

    def number(self, b):
        """The record's number for a bill: its first letter must be the house where it started (the page reads the house
        from it). Default: LegiScan's number, "HB0005" -> "HB5". Maine's LDs carry no house: "LD1328" -> "HLD1328"."""
        return number(b["bill_number"])

    def bills(self, session, folder):
        """The session's bill records. Default: LegiScan's (`bills()`), an inline special session's block apart from the
        regular session's (inline_from). Vermont's take their histories from the Legislature's own API where it has them,
        and add the bills LegiScan's copy doesn't have yet."""
        bs = bills(folder)
        if not self.inline_from:
            return bs
        code = SP.code_of(session, "")
        return [b for b in bs if (f"b{self.block(b)}" == code if code.startswith("b") else not self.block(b))]

    def session_folders(self):
        """{session: folder} this state's sessions are read from. Default: each regular session's folder by its first
        year (`folders()`). Oklahoma's LegiScan sessions are one year each, but the even year's folder holds the whole
        two-year Legislature (bills carry over), so it keys that folder by the odd year."""
        return folders(self.data_dir)

    def special_folders(self):
        """[(session record, folder)] of the special sessions this state's are read from. Default: LegiScan's
        (`special_folders()`); with Open States' files the source, theirs for the sessions not kept on LegiScan's copy
        (Tennessee's and Oklahoma's convert.py)."""
        return special_folders(self.data_dir)

    # Special sessions (2026-12-14). legislature_years: how many years a regular session key covers at least (Oklahoma's
    # key is the Legislature's odd year, its folder sometimes only that year's); a special session falls in the session
    # whose key is the latest not after its first year, and within its years.
    legislature_years = 1
    # Bills numbered from this up inside a regular session's files are special sessions', one block of a thousand each
    # (Tennessee: 6001, 7001 ...), or None.
    inline_from = None

    def block(self, b):
        """The thousand a bill's number falls in, if it's an inline special session's (inline_from), else 0."""
        m = re.match(r"[A-Z]+0*(\d+)", b.get("bill_number") or "")
        return int(m.group(1)) // 1000 if self.inline_from and m and int(m.group(1)) >= self.inline_from else 0

    def folder_of(self, session):
        """The folder a session (or special session) is read from."""
        if SP.is_special(session):
            f = {str(s.get("session_id")): f for s, f in self.special_folders()}.get(session.code)
            if f:
                return f
            return os.path.join(self.data_dir, "legiscan", session.code) if session.code.isdigit() else \
                self.session_folders()[int(session)]
        return self.session_folders()[session]

    def specials(self, session):
        """The special sessions read with a regular session, in order (k = 1, 2 ... within the session, as Oklahoma's own
        numbering runs through the Legislature: "2024 Third Special Session"; Tennessee's through the General Assembly):
        [SP.Special(session, k, code)], code a LegiScan session id or, for an inline block, "b7" (Tennessee's 7001 ...)."""
        if SP.is_special(session):
            return []
        cache = self.__dict__.setdefault("_specials", {})
        if session in cache:
            return cache[session]
        keys = sorted(self.session_folders())
        if session not in keys:
            return []
        later = [k for k in keys if k > session]
        meta = (read_json(os.path.join(self.session_folders()[session], "meta.json"), {}) or {}).get("session") or {}
        end = later[0] - 1 if later else max(int(meta.get("year_end") or session), session + self.legislature_years - 1)
        found = []
        for s, folder in self.special_folders():
            if session <= int(s.get("year_start") or 0) <= end:
                found.append((first_day(bills(folder)), int(s.get("year_start") or 0), str(s["session_id"])))
        if self.inline_from:
            blocks = defaultdict(list)
            for b in bills(self.session_folders()[session]):
                if self.block(b):
                    blocks[self.block(b)].append(b)
            for k, bs in blocks.items():
                if any(self.include(b) for b in bs):
                    found.append((first_day(bs), 0, f"b{k}"))
        cache[session] = [SP.Special(session, k, code) for k, (_, _, code) in enumerate(sorted(found), 1)]
        return cache[session]

    def shown_number(self, session, b):
        """The number a bill's record has: an inline special session's renumbered ("HB7001" -> "HBXB7001")."""
        n = self.number(b)
        k = self.block(b)
        if k:
            sp = next((x for x in self.specials(session) if x.code == f"b{k}"), None)
            return SP.number(n, sp.k) if sp else n
        return n


def later_days(iso, n):
    """iso and the n days after it, as "YYYY-MM-DD" (just iso when n is 0)."""
    if not n or len(iso) != 10:
        return [iso]
    from datetime import date, timedelta
    d = date.fromisoformat(iso)
    return [(d + timedelta(days=k)).isoformat() for k in range(n + 1)]


def sort_steps(steps):
    """By day, keeping each version's own order within a day (the file's order)."""
    return sorted(steps, key=lambda s: s["date"])


def rank(stage):
    return {None: -1, 0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 6: 5, 5: 6}[stage]


def pair_facts(n, steps):
    """One copy of a stalled pair, for the panel (states/roadfacts.py's copy_facts(): [number, own house, days it passed
    its own house, its reset (none here), its report out of the other house's committee, its floor votes there: the
    other house's failed passages]), from the copy's own steps."""
    h = "S" if n[0] == "S" else "H"
    days = sorted({s["date"] for s in steps if s["kind"] == "pass" and s["house"] == h and s["date"]})
    rep = next(([s["date"], s["text"]] for s in steps if s["kind"] == "report" and s["house"] in HOUSE and s["house"] != h
                and days and s["date"] > days[-1]), 0)
    votes = [[s["date"], None, None, "F"] for s in steps if s["kind"] == "fail" and s["house"] in HOUSE and s["house"] != h]
    ref = next(([s["date"], s["text"]] for s in steps if s["kind"] == "refer" and s["house"] in HOUSE and s["house"] != h
                and days and s["date"] > days[-1]), 0)
    return [n, "S" if h == "S" else "A", days, "", rep, votes, ref]


def work_out(steps, origin, kind, differs=None):
    """The stage and where it is from one record's steps (all versions, in date order). Returns a dict."""
    passed = {}   # house -> date of its standing passage (any version)
    # Per version: its standing passages, whether the later one amended it, whether the first house then agreed. Both
    # houses passing different versions (a House bill and its Senate companion, each in its own house) isn't both.
    vpass, vamended, vconcur = defaultdict(dict), {}, {}
    ccr = set()
    enrolled = sent = signed = nosign = vetoed = False
    overrides, chapters = set(), []
    place = {"S": ("desk", None), "H": ("desk", None)}
    now = origin
    last_vote = {}  # house -> kind of its last floor step (for a reconsideration)
    last_pass = {}  # house -> its last passage step
    for s in steps:
        h, k = s["house"], s["kind"]
        if k == "refer" and h in HOUSE:
            place[h] = ("committee", s["comm"])
        elif k in ("report", "floor") and h in HOUSE:
            if place[h][0] != "floor" or k == "floor":
                place[h] = ("floor", None)
        elif k == "recall" and h in HOUSE:
            place[h] = ("desk", None)
        elif k == "pass" and h in HOUSE:
            last_pass[h] = s
            passed[h] = s["date"]
            vpass[s["ver"]][h] = s["date"]
            vamended[s["ver"]], vconcur[s["ver"]] = bool(s["extra"].get("amended")), False
            place[h] = ("desk", None)
            now = "S" if h == "H" else "H"
        elif k == "reconsider" and h in HOUSE and last_vote.get(h) == "pass":
            # (The passage undone is no passage day either: Maine's SD 771 of 2025-26, engrossed by the Senate on
            # 2025-05-14, reconsidered and failed on 05-20, 2026-12-09.)
            if last_pass.get(h):
                last_pass[h]["undone"] = True
            passed.pop(h, None)
            for v in vpass.values():
                v.pop(h, None)
            place[h] = ("floor", None)
            now = h
        elif k == "concur":
            vconcur[s["ver"]] = True
        elif k == "ccr" and h in HOUSE:
            ccr.add(h)
        elif k == "enrolled":
            enrolled = True
        elif k == "sent":
            sent = True
        elif k == "unsent":
            sent = False
        elif k == "signed":
            signed = True
        elif k == "nosign":
            nosign = True
        elif k == "veto":
            vetoed = True
        elif k == "override" and h in HOUSE:
            overrides.add(h)
        elif k == "chapter":
            chapters.append(s["extra"])
        if h in HOUSE and k in ("pass", "fail", "concur", "ccr", "reconsider", "floor"):
            last_vote[h] = k
    both = enrolled or ccr >= {"S", "H"} or any(len(p) == 2 and (not vamended.get(v) or vconcur.get(v)) for v, p in vpass.items())
    overridden = overrides >= {"S", "H"}
    if kind == "amendment":
        stage = 3 if both else 2 if passed else None
    elif signed or nosign or (vetoed and overridden) or (chapters and not vetoed):
        stage = 5
    elif vetoed:
        stage = 6
    elif sent:
        stage = 4
    elif both:
        stage = 3
    elif passed:
        stage = 2
    else:
        stage = None
    where, comm = place[now]
    if stage is None:
        stage = 1 if where == "floor" else 0
    # Passed both houses in different versions (2026-11-29, the shared "differ"): one version both houses passed, the
    # later passage amended it, and no concurrence (or conference report adopted by both) since: "differ" is the house
    # that passed it later; "conf", a conference committee named since that passage. A state can ask for more
    # (`differs`: Maine's "in NON-CONCURRENCE").
    differ, conf = None, False
    if stage == 2 and kind != "amendment" and len(passed) == 2:
        for v, p in vpass.items():
            if len(p) == 2 and vamended.get(v) and not vconcur.get(v):
                # (The later passage in the file's order: both can fall on one day, Rhode Island's H 7099 of 2024.)
                h2 = next((s["house"] for s in reversed(steps) if s["kind"] == "pass" and s["ver"] == v and s["house"] in p), max(p, key=lambda h: p[h]))
                after = [s for s in steps if s["date"] >= p[h2]]
                if differs is None or differs(after):
                    # (A concurrence "with proposal of amendment" or "with further amendment" is the other house's change:
                    # Vermont's H 81 of 2023-24.)
                    # (Vermont's "House message: ..." lines are filed in the other house: the message names who acted.)
                    actor = lambda s: ({"House": "H", "Senate": "S"}[m.group(1)] if (m := re.match(r"(House|Senate) [Mm]essage:", s.get("written") or ""))
                                       else s["house"])
                    further = [actor(s) for s in after if actor(s) in HOUSE and s["kind"] != "concur" and re.search(
                        r"\bconcurred?\b.*\bwith (?:a |further )?(?:proposals? of |further )?amendment", s.get("written") or s["text"], re.I)
                        and not re.search(r"\bnot concurred|refused", s.get("written") or s["text"], re.I)]
                    differ = further[-1] if further else h2
                    conf = any(re.search(r"\bconference\b|\bconferees?\b", f"{s['text']} {s.get('written') or ''}", re.I) for s in after)
    return {"stage": stage, "passed": set(passed) | ({"S", "H"} if stage >= 3 else set()), "now": now, "place": where,
            # (Each version's standing passages: passed both houses only where one version did, convert()'s stalledPair.)
            "vpass": {v: set(p) for v, p in vpass.items()},
            "comm": comm, "overridden": overridden and vetoed, "differ": differ, "conf": conf,
            "chapter": next((c for c in chapters if not c.get("companion")), chapters[0] if chapters else None)}


def tally_of(t):
    m = re.search(r"Ayes[,:]?\s*\(?(\d+)\)?,?\s*Nay\w*:?\s*\(?(\d+)", t or "", re.I)
    return (int(m.group(1)), int(m.group(2))) if m else None


class Session:
    """One session's files, read once."""

    def __init__(self, rules, session):
        self.R, self.session = rules, session
        self.folder = rules.folder_of(session)
        self.people = people(self.folder)
        self._votes = {}

    def roll_call(self, rid):
        if rid not in self._votes:
            self._votes[rid] = (read_json(os.path.join(self.folder, "vote", f"{rid}.json")) or {}).get("roll_call")
        return self._votes[rid]

    def member(self, pid, house):
        p = self.people.get(pid) or {}
        name = text(p.get("name")) or str(pid)
        return self.R.seat(self.session, pid, house, name) or f"{house}?{name}"

    def votes(self, bs, steps, lead=None):
        """Roll calls tied to the record's steps, as [house, "F"/"C", committee, date, yes, no, [[seat, code]]]; a roll call
        of a bill other than the record's lead (its companion) says whose it is (vote[9], states/twins.py's of_bill())."""
        R = self.R
        floor_steps = [s for s in steps if s["house"] in HOUSE and s["kind"] in ("pass", "fail", "concur", "ccr", "override") + tuple(R.vote_kinds)]
        floor_steps_all = steps
        comm_days = {(s["house"], s["date"]) for s in steps if s["house"] in HOUSE and s["kind"] in
                     ("report", "subreport", "commfail", "refer", "held", None)}
        calls, seen, src = [], set(), {}
        for b in bs:
            for v in b.get("votes") or []:
                rid = v.get("roll_call_id")
                if rid in seen:
                    continue
                seen.add(rid)
                r = self.roll_call(rid) or v
                calls.append(r)
                src[rid] = R.number(b) if b.get("bill_number") else ""
        out, used = [], set()
        for r in sorted(calls, key=lambda r: (r.get("date") or "", r.get("roll_call_id") or 0)):
            h, d, desc = r.get("chamber"), r.get("date") or "", text(r.get("desc"))
            if h not in HOUSE:
                continue
            comm = R.committee_vote(desc)
            if comm:
                if not any((h, day) in comm_days for day in later_days(d, R.comm_vote_days)):
                    continue  # no committee step that day: not this bill's vote
                if R.committee_max and int(r.get("yea") or 0) + int(r.get("nay") or 0) > R.committee_max:
                    continue
                kind = "C"
            else:
                if not R.floor_vote(desc):
                    continue
                same = [s for s in floor_steps if s["house"] == h and s["date"] == d and id(s) not in used]
                tl = (int(r.get("yea") or 0), int(r.get("nay") or 0))
                # The history's tally is the journal's and can differ from the roll call by a vote or two (Tennessee's
                # "Passed H., as am., Ayes 60, Nays 30" for a roll call of 60-29): the nearest within 5, and the roll
                # call's own totals are kept. A line without a tally takes the day's only floor roll call.
                near = sorted((abs(s["tally"][0] - tl[0]) + abs(s["tally"][1] - tl[1]), i) for i, s in enumerate(same) if s["tally"])
                hit = same[near[0][1]] if near and near[0][0] <= 5 else \
                    next((s for s in same if not s["tally"] and not any(c is not r and c.get("chamber") == h and c.get("date") == d
                                                                    and R.floor_vote(text(c.get("desc"))) for c in calls)), None)
                if not hit and R.votes_by_version:
                    # When the bill has more such roll calls that day than passages left, the earlier ones were on
                    # floor amendments (Rhode Island labels some of those "Passage" too): the last goes to the passage.
                    ver = src.get(r.get("roll_call_id"))
                    mine = [s for s in same if s["ver"] == ver and not s["tally"]]
                    later = sum(1 for c in calls if c is not r and src.get(c.get("roll_call_id")) == ver and c.get("chamber") == h
                                and c.get("date") == d and (c.get("roll_call_id") or 0) > (r.get("roll_call_id") or 0)
                                and not R.committee_vote(text(c.get("desc"))) and R.floor_vote(text(c.get("desc"))))
                    hit = mine[0] if mine and later < len(mine) else None
                if not hit or not R.keeps_vote(hit, floor_steps_all, tl):
                    continue  # a vote on an amendment or a motion, or another bill's
                used.add(id(hit))
                kind = "F"
            key = (h, kind, comm, d, r.get("yea"), r.get("nay"))
            if key in used:
                continue  # the same vote recorded twice
            used.add(key)
            names = [[self.member(m["people_id"], h), "N" if m.get("vote_text") == "Nay" else "A"]
                     for m in r.get("votes") or [] if m.get("vote_text") != "Yea"]
            vote = [h, kind, comm, d, int(r.get("yea") or 0), int(r.get("nay") or 0), names]
            # The roll call's own result where the tally alone says otherwise (vote[7], tracker.html's decodeVotes()): a
            # committee needs a majority of its members, so Tennessee's Senate Judiciary Committee's 4-3 on SB 1044 of
            # 2023 failed ("Failed in Senate Judiciary Committee") and read "Approved by"; a vote to reconsider isn't one
            # on the bill.
            won = {1: True, 0: False}.get(r.get("passed"))
            did = committee_did(desc) if kind == "C" else []
            if did:
                vote += did
            # (Maine's "Reconsideration - Veto" is the override vote, not a vote to reconsider: HLD 2135 of 2023-24.)
            elif won is not None and re.search(r"reconsider", desc, re.I) and not re.search(r"\bveto\b", desc, re.I):
                vote.append("RP" if won else "RF")
            elif won is not None and won != (vote[4] > vote[5]):
                vote.append("P" if won else "F")
            own = src.get(r.get("roll_call_id")) or ""
            out.append(TW.of_bill(vote, own) if lead and own and own != lead else vote)
        # A vote on the bill that LegiScan has no roll call of, or whose roll call is another question's (Oklahoma's HB 3076 of
        # 2024, passed 59-19: LegiScan's "THIRD READING" is the emergency clause's 35-43): the history line's own tally,
        # with no names (tracker.html's voteOf() then names no one). Without it a bill voted down, reconsidered and passed
        # (HB 2141 of 2023) showed only the vote it lost. 2026-12-10.
        if R.tally_votes:
            for s in floor_steps:
                if s["tally"] and s["kind"] not in R.vote_kinds and id(s) not in used and sum(s["tally"]):
                    y, n = s["tally"]
                    if any(v[0] == s["house"] and v[1] == "F" and v[3] == s["date"] and (v[4], v[5]) == (y, n) for v in out):
                        continue
                    vote = [s["house"], "F", None, s["date"], y, n, []]
                    if (s["kind"] == "fail") == (y > n):
                        vote.append("F" if s["kind"] == "fail" else "P")
                    out.append(TW.of_bill(vote, s["ver"]) if lead and s["ver"] != lead else vote)
            out.sort(key=lambda v: v[3] or "")
        return out


def committee_did(desc):
    """A committee roll call whose yeas weren't for the bill, by its motion: [result, what it did] (build_data.py's
    enc_votes(): "H" a motion that carried and held the bill; tracker.html's voteDid()), "F" for one the record says
    failed whatever the count, else []. Tennessee's "Def. to Summer Study in Finance, Ways, and Means Subcommittee" (SB 2 of
    2025, 10-3) and Oklahoma's "DO NOT PASS" (SB 675 of 2025, 7-0) read "Approved by" on the page."""
    m = (desc or "").rsplit(":", 1)[-1].strip()  # ("House: Public Safety Committee: DO NOT PASS")
    if re.search(r"summer study", m, re.I):
        return ["H", "Sent to summer study|Set aside to be studied between sessions."]
    if re.match(r"Action Def(?:\.|erred)\b", m, re.I):
        return ["H", "Put off to a later meeting"]
    if re.match(r"DO NOT PASS", m, re.I):
        return ["H", "The {c} recommended it not pass"]
    if re.match(r"Failed\b", m, re.I):
        return ["F"]
    return []


def load_session(R, session):
    """(records, number -> record index, fetched time, delegation) for build_data.py, plus R.checks[session] (LegiScan's
    own status against the stages worked out here)."""
    S = Session(R, session)
    by_num = {}
    kinds = {}
    os_lines = os_bills = 0
    st = os.path.basename(os.path.normpath(R.data_dir))
    special = SP.is_special(session)
    if R.openstates and not special:
        from states import openstates_actions as OSA
        OSA.AHEAD.pop((st, session), None)
    for b in R.bills(session, S.folder):
        k = R.include(b)
        if k:
            R.prepare(b, k)
            if R.openstates and not special:  # (Open States' files are the regular sessions')
                # Open States' lines LegiScan's copy lacks or has late (states/openstates_actions.py), 2026-12-14.
                from states import openstates_actions as OSA
                got = OSA.merge(R, st, session, b, k, number(b["bill_number"]))
                os_lines, os_bills = os_lines + got, os_bills + bool(got)
            R.settle_lines(b, k)
            n = R.number(b)
            by_num[n], kinds[n] = b, k
    parties = {}
    for p in S.people.values():
        if p.get("party") in ("D", "R"):
            parties[(person_house(p), text(p.get("name")))] = p["party"]
    R.parties_[session] = parties
    texts, recs, index = {}, [], {}
    check = defaultdict(int)
    for group in R.group(by_num):
        bs = [by_num[n] for n in group]
        kind = "amendment" if any(kinds[n] == "amendment" for n in group) else "bill"
        vers_steps = {}
        for b in bs:
            n = R.number(b)
            st = []
            for i, a in enumerate(b.get("history") or []):
                written = text(a.get("action"))
                ch = a.get("chamber") if a.get("chamber") in HOUSE else ""
                for h, k, t, extra in R.decode_line(i, written, ch, b, kind):
                    if h not in HOUSE:
                        h = "G" if k in ("signed", "nosign", "veto", "chapter", "sent") else (ch or "G")
                    day = extra.get("date") or (a.get("date") or "")[:10]
                    # The governor's day the line names, not the day it was entered (2026-12-06): Oklahoma's "Approved by
                    # Governor 05/07/2026" is a line dated 2026-05-11 (HB 2035 of 2026; 443 of 1,016 lines of 2025-26).
                    if k in ("sent", "signed", "nosign", "veto") and not extra.get("date"):
                        day = named_day(written, day)
                    st.append({"date": day, "house": h, "kind": k, "text": t, "written": written,
                               "comm": R.comm_name(extra.get("comm")) if extra.get("comm") else None, "extra": extra,
                               "tally": extra.get("tally") or tally_of(written), "ver": n})
            vers_steps[n] = sort_steps(st)
        # Each version alone (to pick the lead), then all together.
        alone = {n: work_out(vers_steps[n], n[0], kind) for n in vers_steps}
        order = sorted(vers_steps, key=lambda n: (-rank(alone[n]["stage"]), -len(vers_steps[n]), n))
        steps = sort_steps([s for n in order for s in vers_steps[n]])
        lead_n = order[0]
        lead = by_num[lead_n]
        origin = lead_n[0]
        w = work_out(steps, origin, kind, R.differs)
        stage, passed = w["stage"], w["passed"]
        # Each version's own passages ("S", "A", "SA"): passed both houses only where one version did (the owner,
        # 2026-12-05). A House bill passed by the House and its Senate companion by the Senate, neither taken up by the
        # other house, stays at passed one house, the lead's own ("stalledPair"; states/twins.py's stalled()).
        passes = {n: "SA" if rank(alone[n]["stage"]) >= rank(3) else "".join(x for h, x in (("S", "S"), ("H", "A")) if h in alone[n]["passed"])
                  for n in order}
        halt = stage < 3 and "SA" not in passes.values() and {x for p in passes.values() for x in p} == {"S", "A"}
        if halt:
            passed = set(alone[lead_n]["passed"])
        other = "S" if origin == "H" else "H"
        # LegiScan's own status (1 introduced, 2 engrossed, 3 enrolled, 4 passed, 5 vetoed, 6 failed) for the check.
        st_max = max(int(b.get("status") or 0) for b in bs)
        if kind == "bill":
            check["laws"] += stage == 5
            check["vetoes"] += stage == 6
            check["legiscan passed"] += st_max == 4
            check["legiscan vetoed"] += st_max == 5
            check["law here, not passed in LegiScan"] += stage == 5 and st_max != 4
            check["passed in LegiScan, not a law here"] += st_max == 4 and stage != 5
            check["vetoed in LegiScan, not here"] += st_max == 5 and stage != 6
        refs = [(s["house"], s["comm"]) for s in steps if s["kind"] == "refer" and s["house"] in HOUSE]
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        title = R.title(lead)
        summary = R.summary(lead)
        topics = list(dict.fromkeys((["const"] if kind == "amendment" else []) +
                                    [t for t in R.topics(lead, [c for _, c in refs], title) if t != "const"]))
        # The first committee in the bill's own house, and whether the bill got out of it.
        first = next(((h, c, i) for i, s in enumerate(steps) for h, c in [(s["house"], s["comm"])]
                      if s["kind"] == "refer" and h == origin), None)
        if first:
            after = steps[first[2] + 1:]
            # (On a record of companions, a report by the other house's committee isn't this committee's: Tennessee's
            # SB 239 / HB 308 of 2025, reported by a Senate committee and voted down in the House's, 7-13.)
            left = any(s["kind"] == "pass" or (s["kind"] == "report" and (len(group) == 1 or s["house"] == origin)) for s in after) or stage >= 2
            fate = ("passed" if left else "defeated" if any(s["kind"] == "commfail" for s in after)
                    else "held" if any(s["kind"] == "held" for s in after) else "none")
        else:
            left, fate = stage >= 2, "passed" if stage >= 2 else "none"
        vers = []
        for n in order:
            b = by_num[n]
            sp = sorted(b.get("sponsors") or [], key=lambda s: (int(s.get("sponsor_order") or 99)))
            primes = [s for s in sp if int(s.get("sponsor_type_id") or 0) in (0, 1)]
            cos = [s for s in sp if s not in primes]
            names = [text(s.get("name")) for s in primes + cos]
            names = list(dict.fromkeys(x for x in names if x))
            if not primes and names and not R.lead_from_cosponsors:
                names = ["—"] + names  # (no sponsor named: the cosponsors stay cosponsors)
            for s in sp:
                if s.get("party") in ("D", "R"):
                    parties[(person_house(s, n[0]), text(s.get("name")))] = s["party"]
            a = alone[n]
            vs = a["stage"]
            if any(s["kind"] == "replaced" for s in vers_steps[n]) and vs < 3:
                desc = f"Replaced by {' / '.join(x for x in order if x != n)}"
            elif vs == 0:
                desc = f"In {HOUSE[a['now']]} committee"
            elif vs == 1:
                desc = f"On the {HOUSE[a['now']]} floor"
            else:
                desc = {2: f"Passed the {HOUSE[n[0]] if n[0] in a['passed'] else HOUSE['S' if n[0] == 'H' else 'H']}",
                        3: "Passed both houses", 4: "On the governor's desk", 5: "Became law", 6: "Vetoed"}[vs]
            vers.append({"p": n, "sponsor": names[0] if names else "—",
                         "district": district_of(primes[0]) if primes else 0,
                         "cosponsors": names[1:], "primes": max(1, len(primes)), "cosp": max(0, len(names) - 1),
                         "statusDesc": desc,
                         "committee": a["comm"] if a["place"] == "committee" and vs in (0, 2) else None,
                         "actions": [[s["date"], s["text"]] for s in vers_steps[n]],
                         "link": R.link(b), "passes": passes[n]})
        what = R.what(lead)
        if what:
            texts[lead_n] = {"statement": what[0], "label": what[1]}

        def dates(test, mode="last"):
            ds = sorted({s["date"] for s in steps if test(s) and s["date"]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        action_dates = [s["date"] for s in steps if s["date"]]
        ch = w["chapter"]
        rec = {
            "nums": order, "base": order, "prev": set(),
            "title": title, "summary": summary, "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": R.narrow(lead, title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bgeneral appropriations\b|\bbudget\b", title, re.I)),
            "shell": False,
            "passedS": "S" in passed, "passedA": R.lower in passed, "program": None,
            "stage": stage,
            "passedIn": HOUSE[w["differ"] or max(passed, key=lambda h: dates(lambda s: s["kind"] == "pass" and s["house"] == h) or "")] if stage == 2 and passed else None,
            "differ": w["differ"], "conf": w["conf"], **({"stalledPair": [pair_facts(n, vers_steps[n]) for n in order if passes[n]][:2]} if halt else {}),
            "chapter": int(ch["num"]) if ch and stage == 5 and str(ch.get("num", "")).isdigit() else None,
            "veto": None, "memo": "", "vetoMemo": None,
            "simText": f"{title} {summary} {what[0][:600] if what else ''}",
            "comm": w["comm"] if stage == 0 and w["place"] == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": max(v["cosp"] for v in vers),
            "keyDates": [
                # Approved and sent toward the floor: placed on a floor calendar, or a committee report that doesn't send
                # it on to another committee (a gate like Tennessee's Calendar Committee counts as the floor's).
                min(filter(None, [dates(lambda s: s["kind"] == "floor", "first")] +
                           [s["date"] for i, s in enumerate(steps) if s["kind"] == "report" and not any(
                               t["kind"] == "refer" and t["date"] == s["date"] and t["house"] == s["house"] and t["comm"] not in R.gates
                               for t in steps[i + 1:i + 3])]), default=""),
                dates(lambda s: s["kind"] == "pass" and s["house"] == "S" and not s.get("undone"), "all"),
                dates(lambda s: s["kind"] == "pass" and s["house"] == R.lower and not s.get("undone"), "all"),
                "",
                dates(lambda s: s["kind"] == "sent") if stage >= 4 and kind == "bill" else "",
                # The governor's action, else the last override vote (Oklahoma's 51 laws over a veto in 2025-26 had
                # no date at all: "Became law over the governor's veto · ", 2026-12-06), else the chapter.
                dates(lambda s: s["kind"] in ("signed", "nosign")) or (
                    (dates(lambda s: s["kind"] == "override") or dates(lambda s: s["kind"] == "chapter")) if stage == 5 else ""),
                dates(lambda s: s["kind"] == "veto"),
            ],
            "votes": S.votes(bs, steps, order[0]),
            "firstComms": [(first[0], first[1], left)] if first else [],
            "vers": vers,
            "_key": R.earlier_key(lead, kind), "_kind": kind,
        }
        if kind == "amendment":
            rec["keyDates"][4] = rec["keyDates"][5] = rec["keyDates"][6] = ""
        # (A law passed over the veto keeps the governor's reasons too, as build_data.py's veto_note() shows them: Rhode
        # Island's H 7183 / S 2260 of 2026, 2026-12-14.)
        # (Not for a special session's bill: the states' letters are found by the regular session's numbers.)
        if (stage == 6 or (stage == 5 and w["overridden"])) and not special:
            rec["vetoMemo"] = R.veto_memo(session, rec)
        for n in group:
            index[n] = len(recs)
        recs.append(rec)
    if R.openstates:
        check["bills with Open States lines"], check["Open States lines added"] = os_bills, os_lines
    R.checks[session] = dict(check)
    os.makedirs(R.data_dir, exist_ok=True)
    if special:
        R.__dict__.setdefault("texts_", {})[session] = texts  # (load_all() adds them to the regular session's file)
    else:
        json.dump(texts, open(os.path.join(R.data_dir, f"texts_{session}.json"), "w"), ensure_ascii=False)
    settle(recs, S.folder)  # bills with no history yet: never dated in the future (states/undated.py)
    # (A vote the record says failed with more yeas than nays, short of what the question needs: states/vote_result.py.)
    from states import vote_result
    for r in recs:
        vote_result.mark(r, os.path.basename(os.path.normpath(R.data_dir)))
    return recs, index, fetched(S.folder, R.timezone)


def load_all(R, session, finish=None):
    """load_session() for a regular session and each of its special sessions (`R.specials()`), their records renumbered
    and marked "xs" (states/special.py's together(); docs/features.md, "Special sessions"): (records, number -> index,
    fetched time). finish(session, records, index), if given, runs on each one's records before the next is read (what a
    state adds from its own state kept per bill number: Oklahoma's shell titles). Their "What it does" texts go into the
    regular session's texts file under the special numbers."""
    def one(s):
        out = load_session(R, s)
        if finish:
            finish(s, out[0], out[1])
        return out
    sps = R.specials(session)
    out = SP.together(one, session, sps, R.parties_)
    if sps:
        path = os.path.join(R.data_dir, f"texts_{session}.json")
        texts = read_json(path, {}) or {}
        for sp in sps:
            texts.update({SP.number(n, sp.k): t for n, t in (R.__dict__.get("texts_") or {}).pop(sp, {}).items()})
        json.dump(texts, open(path, "w"), ensure_ascii=False)
    return out


def link_earlier(R, session, recs, older):
    """Fill each record's "prev" from the sessions before (older: {session: records}): the same key (Rules.earlier_key)
    with the same prime sponsor, or a key only one record has in each session. Laws aren't linked as earlier tries
    (yearly bills share titles)."""
    def table(rs):
        out = defaultdict(list)
        for r in rs:
            if r.get("_key") and not r.get("xs"):  # (special sessions' bills aren't linked: states/special.py)
                out[r["_key"]].append(r)
        return out
    mine = table(recs)
    for s, rs in older.items():
        theirs = table([r for r in rs if r["stage"] != 5])
        for k, here in mine.items():
            there = theirs.get(k)
            if not there:
                continue
            for r in here:
                who = {v["sponsor"] for v in r["vers"]}
                same = [o for o in there if who & {v["sponsor"] for v in o["vers"]}]
                top = max(o["stage"] for o in there)
                furthest = [o for o in there if o["stage"] == top]
                if same:
                    r["prev"].add((s, same[0]["nums"][0]))
                elif len(here) == 1 and (len(there) == 1 or (top >= 2 and len(furthest) == 1)):
                    r["prev"].add((s, furthest[0]["nums"][0]))  # (two tries at an amendment: the one that passed)
        # Reworded since: a record by the same prime sponsor whose key shares at least 60% of its words.
        by_sponsor = defaultdict(list)
        for o in rs:
            if o["stage"] != 5 and o.get("_key") and not o.get("xs"):
                for v in o["vers"]:
                    by_sponsor[v["sponsor"]].append(o)
        for r in recs:
            if r["prev"] or not r.get("_key") or r.get("xs"):
                continue
            mine_w = words(r["_key"])
            best = max(((len(mine_w & words(o["_key"])) / max(1, min(len(mine_w), len(words(o["_key"])))), o["nums"][0])
                        for v in r["vers"] for o in by_sponsor.get(v["sponsor"], []) +
                        # (an amendment tried again by other sponsors: any amendment of that session)
                        ([o for o in rs if o.get("_kind") == "amendment" and o.get("_key") and not o.get("xs")] if r.get("_kind") == "amendment" else [])),
                       default=(0, None))
            if best[0] >= 0.6 and len(mine_w) >= 6:
                r["prev"].add((s, best[1]))


STOP = set("a an and the of to in for on or by with as from that this is be are its any which who under certain "
           "amends tca title chapter section part sections resolution propose proposes proposing amendment article "
           "constitution tennessee relative".split())


def words(t):
    return {w for w in re.findall(r"[a-z]{3,}", (t or "").lower()) if w not in STOP}


# ---- Committee agendas ----

REVISED = re.compile(r"\s*\b(?:(\d+)(?:ST|ND|RD|TH)\s+)?REVISED\b\s*", re.I)


def hearing_name(desc):
    """A LegiScan calendar entry's description as the committee's name with its house, or None for what isn't a committee
    meeting: "Senate Finance, Ways And Means Hearing" -> "Senate Finance, Ways and Means"; Oklahoma's "Senate Education 2ND
    REVISED Hearing" -> "Senate Education"; Vermont's "House Committee on Health Care Hearing" -> "House Health Care";
    Rhode Island's "Senate Judiciary Consideration" -> "Senate Judiciary". Maine's are just "Hearing" (None here)."""
    d = REVISED.sub(" ", text(desc))
    d = re.sub(r"\s+(?:Hearing|Consideration|Meeting|Markup|Executive Session)$", "", d.strip(), flags=re.I).strip()
    m = re.match(r"(House|Senate|Joint)\s+(?:(?:House|Senate)\s+)?(Joint\s+)?(?:Committee on\s+(?:the\s+)?)?(.+)$", d)
    if not m or re.search(r"\b(?:Legislative Session|Floor|Session (?:AM|PM))\b", d, re.I):
        return None
    # (Oklahoma's "House Joint Committee on Appropriations and Budget" -> "House Joint Appropriations and Budget")
    return f"{m.group(1)} {m.group(2) or ''}{m.group(3)}".replace(" And ", " and ").replace(" Of ", " of ").replace(" On ", " on ")


def revision(desc):
    """0 for an agenda as first posted, 1 for "REVISED", 2 for "2ND REVISED" ..."""
    m = REVISED.search(text(desc))
    return (int(m.group(1)) if m.group(1) else 1) if m else 0


def floor_lines(R, session, read):
    """{bill: [(line's day, house, floor day or "" or (day, listed), off, text)]} for states/floorcal.py's named(), from
    the saved histories: read(action, chamber) -> (house's name, floor, off) or None for a line of no house. Only bills
    with a line naming a floor day."""
    folder = R.session_folders().get(session)
    out = {}
    for b in bills(folder) if folder else []:
        if not R.include(b):
            continue
        rows = []
        for x in b.get("history") or []:
            a, day = text(x.get("action")), (x.get("date") or "")[:10]
            got = read(a, x.get("chamber") or "") if day else None
            if got:
                rows.append((day, got[0], got[1], got[2], a))
        if any(r[2] for r in rows):
            out[R.shown_number(session, b)] = rows
    return out


def agendas(R, session, today=None):
    """Bills on upcoming committee meetings, from each bill's LegiScan `calendar` (its hearings: date, time, location and
    description, read with the bill by getBill; no queries of their own): bill -> [["Senate Judiciary",
    "2027-02-03T13:30:00"], ...], today's and later meetings only. The committee's name comes from the description
    (`hearing_name()`), else `R.hearing_committee(b, entry)` (Maine's say only "Hearing": the committee the bill was last
    referred to by then). Where a committee's agenda was revised (Oklahoma's "2ND REVISED"), only the latest revision's
    entry for that day is kept. LegiScan's calendar has no cancellations: a meeting dropped from the committee's notice
    disappears from the bill's calendar when the bill is next read.
    Then the meetings the history names (`R.history_meetings(b)`: Tennessee's "Placed on cal. ... for 3/18/2026"), where
    the calendar has none for that committee and day; they take the time another bill's calendar gives that meeting, else
    none ("T00:00:00", shown as the day alone). Both sources' names go through `R.agenda_name()`. Calendar entries the
    history says the bill was taken off, or that name another committee than the history's for that day, are left out."""
    from datetime import date
    today = today or date.today().isoformat()
    folder = R.session_folders().get(session)
    out = {}
    if not folder:
        return out
    found, times = [], {}
    for b in bills(folder):
        if not R.include(b):
            continue
        best = {}
        for x in b.get("calendar") or []:
            day = (x.get("date") or "")[:10]
            if len(day) != 10 or day < today:
                continue
            name = hearing_name(x.get("description")) or R.hearing_committee(b, x)
            if not name:
                continue
            name = R.agenda_name(name)
            t = x.get("time") or "00:00"
            t = t if re.match(r"\d\d:\d\d$", t) else "00:00"
            k = (name, day)
            rank = (revision(x.get("description")), t)
            if k not in best or rank > best[k][0]:
                best[k] = (rank, [name, f"{day}T{t}:00"])
        standing, dropped, named = R.history_meetings(b)
        named = {d: {R.agenda_name(n) for n in ns} for d, ns in named.items()}
        for k in list(best):
            if named.get(k[1]) and k[0] not in named[k[1]]:
                del best[k]
        for name, day in dropped:
            # (None: every committee's meeting that day)
            for k in [k for k in best if k[1] == day and (name is None or k[0] == R.agenda_name(name))]:
                del best[k]
        for k, (_, e) in best.items():
            if not e[1].endswith("T00:00:00"):
                times.setdefault(k, e[1])
        heard = [(R.agenda_name(name), day) for name, day in standing if len(day) == 10 and day >= today]
        found.append((R.shown_number(session, b), best, heard))
    for num, best, heard in found:
        for k in heard:
            if k not in best:
                best[k] = (None, [k[0], times.get(k, f"{k[1]}T00:00:00")])
        if best:
            out[num] = sorted((v[1] for v in best.values()), key=lambda e: e[1])
    return out

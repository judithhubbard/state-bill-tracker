"""Virginia: reads the Legislative Information System's data files for each session (data/va/<year><n>/,
from states/va/fetch.py; <n> is 1 for the regular session) and turns them into the bill records
build_data.py works with.

Every state's convert.py has the same functions: sessions(), load_session(session), agendas(session) and
parties(session, recs).

Virginia's history lines are plain English already ("Referred to Committee on Labor and Commerce",
"Read third time and passed House (64-Y 34-N 0-A)"). The steps the site's rules depend on (referrals,
committee reports, passage, the governor's actions) are put in the wording New York's data uses; the rest
are kept as written. Each bill passes both houses under its own number (HB1 goes to the Senate as HB1).

Constitutional amendments are joint resolutions (HJ, SJ) whose description starts "Constitutional amendment"; other
joint resolutions (commendations, studies, confirmations) are left out. They never go to the governor: one passes both
houses in two sessions with a House of Delegates election between ("first reference", "second reference"), then goes to
the voters (Constitution of Virginia, Art. XII, sec. 1). The bill that puts the question on the ballot is an ordinary
bill, signed by the governor.
"""
import csv, glob, io, json, math, os, re
from collections import Counter, defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from . import profile as P
from states import special as SP, special_texts as ST
from states.undated import settle
from states.twins import choose, merged as _merged

from states.seated import own_time
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
HOUSE = {"H": "House", "S": "Senate"}


def folder(session):
    return os.path.join(P.DATA, SP.code_of(session, f"{session}1"))


# What LIS's files of a special session lack, copied here (2026-12-10; NOTES.md, "Special sessions"): its 2023 one whole
# (the legacy LIS's page on its one bill), six of 2024's bills.
EXTRA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "specials")


def specials(session):
    """The year's special sessions (a folder "20262", the 2026 Special Session I's LIS files, or one in EXTRA)."""
    out = []
    for n in range(2, 10):
        sp = SP.Special(session, n - 1, f"{session}{n}")
        if any(code in (os.listdir(d) if os.path.isdir(d) else ()) for d, code in ((P.DATA, sp.code), (EXTRA, sp.code))):
            out.append(sp)
    return out


def sessions():
    """The regular sessions downloaded (a folder with BILLS.CSV)."""
    return sorted(int(os.path.basename(f)[:4]) for f in glob.glob(os.path.join(P.DATA, "????1")) if os.path.exists(os.path.join(f, "BILLS.CSV")))


def rows(session, name):
    path = os.path.join(folder(session), name)
    if SP.is_special(session):
        # (A bill carried over from the regular session keeps its number, and the regular list has its whole record: the
        # budget, HB 30 of 2026, passed in Special Session I. Only the special session's own, HB 4001 or 6001 up.)
        key = {"BILLS.CSV": "Bill_id", "HISTORY.CSV": "Bill_id", "Sponsors.csv": "BILL_NUMBER", "Summaries.csv": "SUM_BILNO"}.get(name)
        seen = set()
        for p in (path, os.path.join(EXTRA, session.code, name)):
            got = list(_file_rows(p))
            new = [r for r in got if not key or r.get(key) not in seen]
            seen |= {r.get(key) for r in got}
            yield from (r for r in new if not key or len(re.sub(r"\D", "", r.get(key) or "")) >= 4 and not re.match(r"[A-Z]+0", r[key]))
        return
    yield from _file_rows(path)


def _file_rows(path):
    if not os.path.exists(path):
        return
    # Windows text, except 2023's Summaries.csv (legacy LIS), which is UTF-8 ("criteria\u2014holding" read as
    # Windows text gives "criteriaâ€”holding"): UTF-8 when the whole file decodes as UTF-8.
    data = open(path, "rb").read()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    for r in csv.DictReader(io.StringIO(text, newline=""), skipinitialspace=True):
        yield {(k or "").strip(): (v or "").strip() for k, v in r.items() if k}


def iso(d):
    """"3/14/2026", (the 2023 files) "02/15/23" or (the 2024 files) "2024-03-02T00:00:00" -> "2026-03-14"."""
    m = re.match(r"(\d+)/(\d+)/(\d{4}|\d\d)\b", d or "")
    if m:
        y = m.group(3) if len(m.group(3)) == 4 else f"20{m.group(3)}"
        return f"{y}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)", d or "")
    return m.group(0) if m else ""


def is_amendment(r):
    """A joint resolution proposing a constitutional amendment (BILLS.CSV row)."""
    return r["Bill_id"][:2] in ("HJ", "SJ") and bool(re.match(r"Constitutional amendment\b", r["Bill_description"], re.I))


def amendment_title(desc, summary):
    """ "Constitutional amendment (second reference); marriage between two adult persons; repeal ..." ->
    "Constitutional amendment, second passage: marriage between two adult persons; repeal ...". Which passage it is comes
    from the description, else the Legislative Services summary."""
    m = re.search(r"\((first|second)\s+reference\)", desc, re.I) or re.search(r"\((first|second)\s+reference\)", summary or "", re.I)
    rest = re.sub(r"\s*\((?:first|second)\s+reference\)", "", desc, flags=re.I)
    rest = re.sub(r"^Constitutional amendment[;:,.]?\s*", "", rest, flags=re.I).strip().rstrip(".")
    head = f"Constitutional amendment, {m.group(1).lower()} passage" if m else "Constitutional amendment"
    return f"{head}: {rest}" if rest else head


def mid(member):
    """A member id as the member and sponsor files write it: "H309" (2023's BILLS.CSV) -> "H0309"."""
    m = re.match(r"([HS])(\d+)$", (member or "").strip())
    return f"{m.group(1)}{m.group(2).zfill(4)}" if m else (member or "").strip()


SUFFIX = r"(?:Jr|Sr|II|III|IV)\.?"


def member_name(name):
    """A member's name as the site shows it: "Adams, Dawn M." (2023's Members.csv) -> "Dawn M. Adams", "Bloxom,
    Robert S., Jr." -> "Robert S. Bloxom, Jr." ("Robert S. Bloxom, Jr.", the later files' form, stays); and without the
    sponsor file's notes ("Nadarius Clark-Resigned 3/17", "Ronnie R. Campbell (deceased)", "Jen Kiggans - to resign 12/31")."""
    name = re.sub(r"\s+", " ", name or "").strip()
    name = re.sub(r"\s*(?:\(deceased\)|-\s*(?:Resigned|to resign)\b.*)$", "", name, flags=re.I).strip()
    parts = [x.strip() for x in name.split(",")]
    if len(parts) > 1 and not re.fullmatch(SUFFIX, parts[1]):
        return " ".join([parts[1], parts[0]]) + "".join(f", {x}" for x in parts[2:])
    return name


def num(bill):
    """"HB0001" or "HB1" -> "HB1"."""
    m = re.match(r"([A-Z]+)0*(\d+)", bill or "")
    return f"{m.group(1)}{m.group(2)}" if m else bill


TALLY = r"(?: \([^)]*\))*$"


def decode(desc, comms):
    """One history line in the site's shared wording (only the steps its rules use)."""
    d = desc.strip()
    m = re.match(r"(?:Referred|Rereferred|Re-referred) to (?:Committee (?:on|for) )?(.+?)" + TALLY, d)
    if m:
        return f"REFERRED TO {m.group(1).upper()}"
    m = re.match(r"Reported from (.+?) and (?:re)?referred to (?:Committee (?:on|for) )?(.+?)" + TALLY, d)
    if m:
        return f"REPORTED REFERRED TO {m.group(2).upper()}"
    if re.match(r"Reported from ", d):
        return "REPORTED"
    m = re.match(r"(?:Read third time and )?passed (House|Senate)\b", d, re.I)
    if m and not re.match(r"Passed by\b", d, re.I):
        return f"PASSED {m.group(1).upper()}"
    # A joint resolution's passage ("Agreed to by House (64-Y 34-N 0-A)"; bills' lines never start this way).
    m = re.match(r"(?:Read third time and )?agreed to by (House|Senate)\b", d, re.I)
    if m:
        return f"PASSED {m.group(1).upper()}"
    if re.match(r"(?:Enrolled Bill )?[Cc]ommunicated to Governor", d):
        return "DELIVERED TO GOVERNOR"
    # Signed, or enacted once the Legislature accepted the governor's amendments (LIS writes "Enacted", not "Approved by
    # Governor": about 60 laws a year). Until 2026-11-23 both were "SIGNED CHAP.", which the page words "Signed into law".
    m = re.match(r"(Approved by Governor-Chapter|Enacted, Chapter) (\d+)", d)
    if m:
        return f"{'SIGNED' if m.group(1).startswith('Approved') else 'ENACTED'} CHAP.{m.group(2)}"
    if re.match(r"Vetoed by Governor", d):
        return "VETOED"
    if re.match(r"Stricken (?:at|by) (?:the )?request of (?:the )?Patron", d, re.I):
        return "ENACTING CLAUSE STRICKEN"
    return re.sub(r"\s+", " ", d)


# BILLS.CSV's latest actions, read when HISTORY.CSV stops short of them (2026-12-02): LIS stopped updating HISTORY.CSV in
# the summer of 2026 (newest lines: 2026, June 29; 2027, March 11) while BILLS.CSV stayed current, so the 207 bills
# continued to 2027 that the House's committees left in committee on 2026-11-17 ("Left in Committee Rules") still showed
# as continued, and 2027's prefiled
# bills since September had no history at all. Each of a bill's last House, Senate, conference and governor's actions dated
# after its history's last line becomes a line (in its house), decided as history lines are. "Continued from last session"
# isn't one: it's BILLS.CSV's marker for a carried-over bill, never in the history (dated in the summer after the session);
# nor "Floor offered" (paperwork: HB 20 of 2026, a law, "Floor offered" on 2026-11-02).
LAST_ACTIONS = (("Last_house_action", "Last_house_action_date", "H"), ("Last_senate_action", "Last_senate_action_date", "S"),
                ("Last_conference_action", "Last_conference_action_date", ""),
                ("Last_governor_action", "Last_governor_action_date", ""))
NEWER = defaultdict(Counter)  # session -> {kind of line: bills it was added to}, for the checks and the notes
DIED_BEFORE = {}  # session -> carried-over bills left out because they died before it opened (_load_session())


def newer_lines(b, last):
    """[(day, house, text)]: b's BILLS.CSV last actions dated after last (its history's newest day), oldest first."""
    out = []
    for col, day, house in LAST_ACTIONS:
        text, d = re.sub(r"\s+", " ", b.get(col) or "").strip(), iso(b.get(day))
        if text and d and d > last and not re.match(r"Continued from last session$|(?:Floor|Committee) offered$", text, re.I):
            out.append((d, house, text))
    return sorted(out, key=lambda x: x[0])


def source_checks(loaded):
    """For test/data_check.py: the bills given BILLS.CSV's newer last actions (newer_lines()), by kind of line (LOOK: while
    HISTORY.CSV lags, these are the only lines its bills get; once LIS updates it again, the counts fall to about 0)."""
    out = []
    for s in sorted(loaded):
        if NEWER.get(s):
            kinds = ", ".join(f"{n}× {k}" for k, n in NEWER[s].most_common(6))
            out.append(("LOOK", f"{s}: {sum(NEWER[s].values())} lines from BILLS.CSV newer than HISTORY.CSV's last ({kinds})"))
    return out


def resolution_stage(b, acts):
    """How far a constitutional amendment got, 0-3: it never goes to the governor. Passed both houses once it's enrolled
    (the same text agreed by both); the file's Approved flag and chapter number don't mean a governor's signature here."""
    texts = [t for _, h, t, _ in acts]
    passed = {h for _, h, t, _ in acts if t.startswith("PASSED")}
    failed = any(re.search(r"conference report.*\(failed\)|^Failed\b", t, re.I) for t in texts[-6:])
    if any(re.match(r"Enrolled\b|Bill text as passed (?:House and Senate|Senate and House)|Signed by (?:Speaker|President)|Assigned Chapter", x)
           for _, _, _, x in acts) or (len(passed) == 2 and b["Passed"] == "Y" and not failed):
        return 3
    if passed:
        return 2
    return 1 if on_floor(acts) else 0


def stage_of(b, acts, live):
    """How far a bill got, 0-6, from BILLS.CSV's flags and its history."""
    if is_amendment(b):
        return resolution_stage(b, acts)
    texts = [t for _, h, t, _ in acts]
    # The file's Approved and Vetoed flags are sometimes both set, or (2025) neither: the history decides,
    # and a signature after a veto (a vetoed bill can come back amended) wins.
    if any(t.startswith(("SIGNED", "ENACTED")) for t in texts) or (b["Approved"] == "Y" and b["Chapter_id"]):
        return 5
    if b["Vetoed"] == "Y" or "VETOED" in texts:
        return 6
    # Sent back with the governor's amendments: the Legislature votes on them at the reconvened session.
    gov = [i for i, t in enumerate(texts) if re.search(r"Governor's (recommendation|amendment)", t, re.I)]
    if gov and not any(t == "DELIVERED TO GOVERNOR" for t in texts[gov[-1] + 1:]):
        return 3  # amendments aren't a veto: a bill whose amendments failed died having passed both houses
    if "DELIVERED TO GOVERNOR" in texts:
        return 4
    # The file marks a bill "Passed" when each house passed it, even if the two never agreed on one text
    # ("Different conference report agreed to by each chamber (failed)"): that bill died between the houses.
    failed = any(re.search(r"conference report.*\(failed\)|^Failed\b", t, re.I) for t in texts[-6:])
    if b["Passed"] == "Y" and not failed:
        return 3
    if b["Passed_house"] == "Y" or b["Passed_senate"] == "Y":
        return 2
    return 1 if on_floor(acts) else 0


def on_floor(acts):
    """Out of committee and waiting for a floor vote in its current house."""
    where = None
    for _, h, t, _ in acts:
        if t.startswith("REFERRED TO"):
            where = "comm"
        elif t == "REPORTED" or re.match(r"(Read (first|second) time|Engrossed)", t):
            where = "floor"
        elif t.startswith("REPORTED REFERRED TO"):
            where = "comm"
        elif t.startswith("PASSED"):
            where = "comm"  # now in the other house, which refers it to a committee
    return where == "floor"


def read_votes(session, members):
    """Roll calls by id: id -> [[member id, vote], ...] (Y, N, X = not voting, A = abstain)."""
    out = {}
    path = os.path.join(folder(session), "VOTE.CSV")
    if not os.path.exists(path):
        return out
    with open(path, encoding="cp1252", errors="replace", newline="") as f:
        for r in csv.reader(f):
            if len(r) > 2:
                out[r[0].strip()] = [(r[i].strip(), r[i + 1].strip()) for i in range(1, len(r) - 1, 2) if r[i].strip()]
    return out


VOTE_CODE = {"N": "N", "A": "B", "X": "A"}  # the page's codes: N no, B abstain, A absent or not voting
def held_vote(text):
    """A committee's vote that kept the bill rather than sending it on: the yeas are for continuing it or passing it by,
    not for the bill (HB 11 of 2026, "Continued to next session in Education and Health (15-Y 0-N)", read as "Approved by"
    on the page). [result, what it did] (build_data.py's enc_votes(): "H", a motion that carried and held the bill), else
    []."""
    if re.match(r"Continued to", text):
        return ["H", "Continued to next year"]
    if re.match(r"Passed by indefinitely", text):
        return ["H", "Set aside (passed by indefinitely)"]
    return []


VOICE_COMM = re.compile(r"(?:Reported from|Failed to report|Passed by indefinitely|Continued to)\b")


VOTES = re.compile(r"^(Reported from|Failed to report|Passed by indefinitely|Continued to|(?:Read third time and )?[Pp]assed (House|Senate)|"
                   r"(?:House|Senate) (?:concurred|rejected|agreed|sustained|overrode)|Passed (House|Senate)|(?:Read third time and )?[Aa]greed to by (House|Senate))")


# ---- The same bill in earlier years. Virginia's numbers start over each year and its files don't link a bill
# to an earlier one, so: a bill continued from last year (same number, "Continued from last session"), or an
# earlier bill with the same subject heading ("Minimum wage; ...") whose Legislative Services summary shares at
# least 60% of its words (40% when the same legislator carries it), or is as close by rarity-weighted words
# (cosine 0.66, or 0.55 with the same legislator). Checked by hand on samples, 2026-10-29: about 95% of links are
# the same bill; some reworked bills are missed. Up to two years back.
_EARLIER = {}
_SKIP = {"bill", "this", "that", "with", "from", "which", "shall", "such", "provides", "requires", "under", "certain"}


def _heading(title):
    return re.sub(r"[^a-z ]", "", title.split(";")[0].lower()).strip()


def _words(text):
    return set(re.findall(r"[a-z0-9]{3,}", text.lower())) - _SKIP


_IDF = {}


def _idf():
    """How rare each word is across every year's summaries: "menopause" counts for more than "insurer"."""
    if not _IDF:
        docs = []
        for y in sessions():
            path = os.path.join(P.DATA, f"texts_{y}.json")
            if os.path.exists(path):
                # (Not the special sessions', "HBXA6001", which a conversion adds to the file.)
                docs += [set(re.findall(r"[a-z0-9]{3,}", t["statement"].lower())) for k, t in json.load(open(path)).items()
                         if not re.match(r"[A-Z]+X[A-I]\d", k)]
        df = defaultdict(int)
        for d in docs:
            for w in d:
                df[w] += 1
        _IDF.update({w: math.log(len(docs) / n) for w, n in df.items()})
        _IDF[""] = math.log(max(2, len(docs)))
    return _IDF


def _vector(text):
    """A summary as rarity-weighted word counts, scaled to length 1."""
    idf, tf = _idf(), defaultdict(int)
    for w in re.findall(r"[a-z0-9]{3,}", text.lower()):
        tf[w] += 1
    v = {w: (1 + math.log(c)) * idf.get(w, idf[""]) for w, c in tf.items()}
    n = math.sqrt(sum(x * x for x in v.values())) or 1
    return {w: x / n for w, x in v.items()}


def _year(session):
    """Bill -> (heading, summary words, chief patron id, weighted summary), for matching. A constitutional amendment's
    heading is "" and it's matched only with amendments: their descriptions all start "Constitutional amendment" and
    name the passage ("first reference"), which isn't part of what it does."""
    if session not in _EARLIER:
        path = os.path.join(P.DATA, f"texts_{session}.json")
        texts = json.load(open(path)) if os.path.exists(path) else {}
        out = {}
        for r in rows(session, "BILLS.CSV"):
            if r["Bill_id"][:2] in ("HB", "SB"):
                text = texts.get(num(r["Bill_id"]), {}).get("statement") or r["Bill_description"]
                out[num(r["Bill_id"])] = (_heading(r["Bill_description"]), _words(text), mid(r["Patron_id"]), _vector(text))
            elif is_amendment(r):
                text = texts.get(num(r["Bill_id"]), {}).get("statement") or r["Bill_description"]
                text = re.sub(r"\((?:first|second)\s+reference\)|\b(?:first|second)\s+reference\b", " ", text, flags=re.I)
                out[num(r["Bill_id"])] = ("", _words(text), mid(r["Patron_id"]), _vector(text))
        _EARLIER[session] = out
    return _EARLIER[session]


def earlier(session, bill, continued):
    """{(year, bill), ...}: this bill in the two years before."""
    out = {(session - 1, bill)} if continued else set()
    me = _year(session).get(bill)
    if not me:
        return out
    for y in (session - 1, session - 2):
        if not os.path.exists(os.path.join(folder(y), "BILLS.CSV")):
            continue
        best = None
        for other, (head, words, patron, vec) in _year(y).items():
            # Claims ("Relief; ...") name different people, and the yearly drug-schedule bill adds different
            # substances each year: neither is the same bill coming back. Amendments (heading "") match amendments.
            if head != me[0] or (not head and (other[1] != "J" or bill[1] != "J")) or head in ("relief", "drug control act"):
                continue
            same = bool(patron) and patron == me[2]
            j = len(me[1] & words) / max(1, len(me[1] | words))
            cos = sum(x * vec.get(w, 0) for w, x in me[3].items())
            if j >= 0.6 or (j >= 0.4 and same) or cos >= 0.66 or (cos >= 0.55 and same):
                if not best or j > best[0]:
                    best = (j, other)
        if best:
            out.add((y, best[1]))
    return out


def veto_memos(session, recs):
    """The governor's reasons for each veto (states/va/vetoes.py: data/va/vetoes_<session>.json, from the Division of
    Legislative Services' "Governor's Amendments and Vetoes" and the legacy LIS's veto explanations), on any record with
    a veto (one overridden too); a merged twin takes the first of its numbers that has one."""
    try:
        texts = json.load(open(os.path.join(P.DATA, f"vetoes_{session}.json"), encoding="utf-8")).get("bills", {})
    except (OSError, ValueError):
        return
    for r in recs:
        day = r["keyDates"][6]
        text_ = next((texts[n]["text"] for n in r["nums"] if n in texts), None)
        if day and text_:
            r["vetoMemo"] = {"year": int(day[:4]), "signer": P.governor_on(day), "text": text_}


def load_session(session):
    """A year's bills, its special sessions' with them (states/special.py)."""
    return ST.together(_load_session, session, specials(session), _PARTIES, P.DATA)


def _load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    live = session >= CURRENT
    comms = {r["COM_COMNO"]: (r["CHAMBER"], r["COM_NAME"]) for r in rows(session, "Committees.csv")}
    names = {r["MBR_MBRNO"]: member_name(r["MBR_NAME"]) for r in rows(session, "Members.csv")}
    bills = {num(r["Bill_id"]): r for r in rows(session, "BILLS.CSV") if r["Bill_id"][:2] in ("HB", "SB") or is_amendment(r)}
    # A bill carried over from last year that died before this session opened is left out: last year's record has the
    # whole story (its BILLS.CSV gives the same last action). 2026-12-30, the owner asked whether HB 591 ("Data centers;
    # policy of the Commonwealth") was really prefiled: 2027's file listed the 443 bills 2026's committees had continued,
    # every one "Left in" its committee on 2026-11-17 (Failed "Y"), beside 118 bills prefiled for 2027.
    if not SP.is_special(session):
        opens = f"{int(session)}-01-01"
        def died_before(r):
            if (r.get("Carried_over") or "").upper() != "Y" or (r.get("Failed") or "").upper() != "Y":
                return False
            days = [iso(r.get(day)) for col, day, _ in LAST_ACTIONS
                    if (r.get(col) or "").strip() and not re.match(r"Continued from last session$", (r.get(col) or "").strip(), re.I)]
            days = [d for d in days if d]
            return bool(days) and max(days) < opens
        gone = [p for p, r in bills.items() if died_before(r)]
        for p in gone:
            del bills[p]
        DIED_BEFORE[session] = len(gone)
    summaries = {}
    for r in rows(session, "Summaries.csv"):
        if num(r["SUM_BILNO"])[1:2] == "J":
            summaries.setdefault(num(r["SUM_BILNO"]), r["SUMMARY_TEXT"])
    hist = defaultdict(list)
    for r in rows(session, "HISTORY.CSV"):
        b = num(r["Bill_id"])
        if b in bills:
            hist[b].append(r)
    spons = defaultdict(list)
    for r in rows(session, "Sponsors.csv"):
        spons[num(r["BILL_NUMBER"])].append(r)
    calls = read_votes(session, names)
    at = os.path.join(folder(session), "BILLS.CSV")
    fetched = "" if SP.is_special(session) else datetime.fromtimestamp(os.path.getmtime(at), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    # The current session's members are tied to their seats ("S:34", "H:71"), so the page can show how each
    # legislator voted and which bills they sponsor; earlier sessions' members keep their names.
    seat_of, party_of = seats(session) if int(session) == CURRENT or own_time(P.DATA, session, 1) else ({}, {})
    # Parties for the other sessions too (2026-11-26: 2023-25 and 2027 showed none): LIS member ids ("H0386") are the same
    # in every session, so a member's party comes from the newest contacts file that has them; then from the other
    # sessions' own lists (states/va/parties.json: members who have left, from Open States' public-domain people data).
    if int(session) != CURRENT:
        party_of = {**old_parties(), **newest_parties(), **party_of}

    def member(mid):
        return seat_of.get(mid) or f"{mid[:1]}?{names.get(mid, mid)}"

    recs, index = [], {}
    NEWER[session] = Counter()
    for p, b in sorted(bills.items(), key=lambda kv: (kv[0][:2], int(re.sub(r"\D", "", kv[0]) or 0))):
        acts, votes = [], []
        for h in hist[p]:
            desc = h["History_description"]
            house = desc[:1] if desc[:2] in ("H ", "S ") else ""
            # 2023's file marks the governor's lines "G " (later files leave them unmarked).
            text = desc[2:] if house or desc[:2] == "G " else desc.strip()
            d = iso(h["History_date"])
            t = decode(text, comms)
            # A passage the house undid ("Reconsideration of passage agreed to by Senate"); it's usually voted on again.
            m = re.match(r"Reconsideration of (?:(?:House|Senate) )?passage agreed to by (House|Senate)", text)
            if m:
                k = next((k for k in range(len(acts) - 1, -1, -1) if acts[k][2] == f"PASSED {m.group(1).upper()}"), None)
                if k is not None:
                    acts[k] = acts[k][:2] + (acts[k][3], acts[k][3])
            acts.append((d, house, t, text))
            ref = h["History_refid"]
            if ref in calls and VOTES.match(text):
                roll = calls[ref]
                # Committee votes are "H01V0038" ("H01C0038" for 2023's file's lines from 2022).
                cm = re.match(r"([HS]\d+)[VC]", ref)
                # Vote records write Senate committees "S2"; the committee list writes "S02".
                code = cm and cm.group(1)[0] + cm.group(1)[1:].zfill(2)
                comm = comms.get(code, ("", ""))[1] if cm else None
                vhouse = cm.group(1)[0] if cm else ("S" if ref.startswith("S") else "H")
                votes.append([vhouse, "C" if cm else "F", comm, d,
                              sum(v == "Y" for _, v in roll), sum(v == "N" for _, v in roll),
                              [[member(m), VOTE_CODE.get(v, v)] for m, v in roll if v != "Y"]] + held_vote(text))
                # (A roll call with no one on it is a voice vote: 2024's "Continued to 2025 in Rules" read "0-0". "VH"
                # held it, "VP" carried: tracker.html's voteVoice().)
                if not votes[-1][4] and not votes[-1][5]:
                    votes[-1][7:8] = ["V" + (votes[-1][7] if len(votes[-1]) > 7 else "P")]
                    votes[-1][6] = []  # (its members are listed "V", voice: no roll call to show)
            elif house in ("H", "S") and "(Voice Vote)" in text and VOICE_COMM.match(text):
                # A committee's action by voice vote, which has no roll call (HB 11 of 2026: "H Continued to next session
                # in Health and Human Services (Voice Vote)", in no vote and so not in History): a voice vote ("VH" held
                # it, "VP" reported it).
                m = re.search(r" (?:in|from) (.+?)(?: with \S.*?| and rereferred\b.*?)?\s*\(Voice Vote\)", text)
                if m:
                    held = held_vote(text)
                    votes.append([house, "C", re.sub(r"\s+", " ", m.group(1)).strip(), d, 0, 0, [],
                                  "V" + (held[0] if held else "P")] + held[1:])
        # (BILLS.CSV's newer actions, when the history stops before them: newer_lines().)
        for d, house, text in newer_lines(b, max((a[0] for a in acts), default="")):
            acts.append((d, house, decode(text, comms), text))
            NEWER[session][re.sub(r"\s*\(.*|\s+\d.*", "", text)[:40]] += 1
        stage = stage_of(b, acts, live)
        texts = [t for _, _, t, _ in acts]
        passed = {h for _, h, t, _ in acts if t.startswith("PASSED")}
        if stage >= 3:
            passed = {"S", "H"}  # it passed both houses, even where the history words a vote differently
        passed_in = None
        if stage == 2:
            last = max(((d, h) for d, h, t, _ in acts if t.startswith("PASSED")), default=None)
            passed_in = HOUSE[last[1]] if last else HOUSE["S" if b["Passed_senate"] == "Y" else "H"]
        # Passed both houses in different versions (2026-11-29, the shared "differ"), from this bill's own history (never
        # its twin's: the joined record keeps the lead's): the second house passed it "with substitute" / "with amendments"
        # (or engrossed its own substitute or amendments before passing it), and the first hasn't agreed ("Senate substitute
        # agreed to by House": BILLS.CSV's Passed, stage 3); a refusal ("Senate substitute rejected by House") or an
        # insistence ("Senate insisted on substitute") keeps it apart, a house that receded ends it. "differ" is the house
        # whose substitute or amendments they are; "conf", a conference committee requested, appointed or reported since.
        differ, in_conf = None, False
        if stage == 2 and not is_amendment(b) and passed >= {"S", "H"}:
            pi = [i for i, a in enumerate(acts) if a[2].startswith("PASSED")]
            first = pi[0]
            for i, (d_, h_, t_, x_) in enumerate(acts[first + 1:], first + 1):
                m = re.match(r"(House|Senate) (?:substitute|amendments?)\b.*?\b(agreed to|rejected) by (?:House|Senate)", x_, re.I)
                m2 = re.match(r"(House|Senate) insisted on", x_, re.I)
                if t_.startswith("PASSED") and h_ != acts[first][1] and (
                        re.search(r"with (?:substitute|amendment)", x_, re.I) or
                        any(re.match(rf"Engrossed by {HOUSE[h_]}", y[3]) or
                            re.match(rf"(?:committee |floor )?(?:substitute|amendments?) .*agreed to", y[3], re.I) and y[1] == h_
                            for y in acts[first + 1:i])):
                    differ, in_conf = h_, False
                elif m:  # (each line in turn: "Senate amendments #1 and #2 agreed to by House", then "#3 rejected", HB 107 of 2024)
                    differ = None if m.group(2).lower() == "agreed to" else m.group(1)[0].upper()
                elif m2:
                    differ = m2.group(1)[0].upper()
                elif differ and re.match(r"(?:House|Senate) receded", x_, re.I):
                    differ = None
                elif differ and re.search(r"conference|conferees", x_, re.I):
                    in_conf = True
            if differ:
                passed_in = HOUSE[differ]

        # Where it is now: the committee it was last sent to in the house it's in.
        now_house = ("S" if p.startswith("H") else "H") if passed and stage == 2 else p[0]
        cid = b["Last_senate_committee_id"] if now_house == "S" else b["Last_house_committee_id"]
        committee = comms.get(cid, ("", ""))[1] or None
        in_comm = stage == 0
        refs = [(h, t[len("REFERRED TO "):]) for _, h, t, _ in acts if t.startswith("REFERRED TO")] + \
               [(h, t[len("REPORTED REFERRED TO "):]) for _, h, t, _ in acts if t.startswith("REPORTED REFERRED TO")]
        by_upper = {name.upper(): (ch, name) for ch, name in comms.values()}
        comm_list = sorted({f"{h or by_upper.get(c, ('', ''))[0]} · {by_upper.get(c, ('', c.title()))[1]}" for h, c in refs if h or c in by_upper})
        comm_names = {by_upper.get(c, ("", c.title()))[1] for _, c in refs}
        amendment = is_amendment(b)
        title = amendment_title(b["Bill_description"].strip(), summaries.get(p)) if amendment else b["Bill_description"].strip()

        topics = [k for k, (label, cset, _, _) in P.TOPICS.items()
                  if comm_names & cset or (k in P.TOPIC_WORDS and P.TOPIC_WORDS[k].search(title))]
        # Constitutional amendments are the joint resolutions, tagged here and only here (the bill that puts one on the
        # ballot is a bill, which the governor signs).
        topics = (["const"] if amendment else []) + [t for t in topics if t != "const"]
        own = [by_upper.get(c, ("", c.title()))[1] for h, c in refs if h == p[0]]
        first_comms = []
        if own:
            i0 = next(i for i, (_, h, t, _) in enumerate(acts) if h == p[0] and "REFERRED TO" in t)
            left = any(h == p[0] and (t == "REPORTED" or t.startswith("REPORTED REFERRED")) for _, h, t, _ in acts[i0 + 1:])
            first_comms.append((p[0], own[0], left))
        main_topic = next((t for _, name, _ in first_comms for t in topics if name in P.TOPICS[t][1]), topics[0] if topics else "")
        raw = [x for _, _, _, x in acts]
        fate = ("passed" if any(t.startswith("REPORTED") for t in texts) else
                "defeated" if any(re.match(r"Failed to report \(defeated\)", x) for x in raw) else
                "held" if any(re.match(r"Passed by indefinitely", x) for x in raw) else "none")

        sp = spons[p]
        chief = [names.get(r["MEMBER_ID"], member_name(r["MEMBER_NAME"])) for r in sp if "Chief Patron" in r["PATRON_TYPE"]]
        chief_co = [member_name(r["MEMBER_NAME"]) for r in sp if "Chief Co-Patron" in r["PATRON_TYPE"]]
        co = [member_name(r["MEMBER_NAME"]) for r in sp if re.search(r"\bCo-Patron\b", r["PATRON_TYPE"]) and "Chief" not in r["PATRON_TYPE"]]
        sponsor = chief[0].strip() if chief else names.get(mid(b["Patron_id"]), b["Patron_name"])
        if stage == 0 and committee:
            desc = f"In {HOUSE[now_house]} committee"
        elif stage == 1:
            desc = f"On the {HOUSE[now_house]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {passed_in}", 3: "Passed both houses", 4: "On the governor's desk",
                    5: "Signed into law", 6: "Vetoed"}[stage]
        else:
            desc = (lambda t: t[:1].upper() + t[1:].lower() if t.isupper() else t)(next((t for t in reversed(texts)), "Introduced"))

        def dates(test, mode="last"):
            ds = sorted({d for d, h, t, x in acts if test(h, t, x) and d})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        chap = re.match(r"CHAP0*(\d+)", b["Chapter_id"] or "")
        if not chap:
            # (2025's BILLS.CSV has no Approved flag or Chapter_id on any bill: 0 of 721 laws had a chapter. The history
            # says it: "Approved by Governor-Chapter 366", read as "SIGNED CHAP.366".)
            chap = next((m for m in (re.search(r"(?:SIGNED|ENACTED) CHAP\.(\d+)", t) for t in texts) if m), None)
        intro = iso(b["Introduction_date"])
        action_dates = [d for d, _, _, _ in acts if d]
        chief_id = next((r["MEMBER_ID"] for r in sp if "Chief Patron" in r["PATRON_TYPE"]), mid(b["Patron_id"]))
        for r in sp:
            if r["MEMBER_ID"] in party_of:
                _PARTIES.setdefault(session, {})[(r["MEMBER_ID"][0], member_name(r["MEMBER_NAME"]))] = party_of[r["MEMBER_ID"]]
        _PARTIES.setdefault(session, {})[(p[0], sponsor)] = party_of.get(chief_id, "")
        vers = {"p": p, "sponsor": sponsor, "district": int(seat_of.get(chief_id, "X:0")[2:]),
                "cosponsors": chief_co + co, "primes": 1 + len(chief_co), "cosp": len(chief_co) + len(co),
                # The committee it's in: in its own house, or (passed one house) the other house's.
                "statusDesc": desc, "committee": committee if stage == 0 or (stage == 2 and not on_floor(acts)) else None,
                "actions": [[d, t] for d, _, t, _ in acts]}
        rec = {
            "nums": [p], "base": [p],
            "prev": set() if SP.is_special(session) else earlier(session, p, any(re.match(r"Continued from (last|\d{4}) session", x) for _, _, _, x in acts)),
            "title": title, "summary": "", "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": main_topic, "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.match(r"Budget Bill", title)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": passed_in, "differ": differ, "conf": in_conf,
            "chapter": int(chap.group(1)) if chap and stage == 5 and not amendment else None,
            "veto": None, "memo": "", "vetoMemo": None,
            "comm": committee if stage == 0 else None,
            "first": min(filter(None, [intro] + action_dates), default=f"{session}-01-01"),
            "last": max(action_dates, default=intro or f"{session}-01-01"),
            "cosp": vers["cosp"],
            # Key dates: on the floor, passed the Senate, passed the House, died (not recorded), sent to the
            # governor, signed, vetoed.
            "keyDates": [
                dates(lambda h, t, x: t == "REPORTED" or bool(re.match(r"Read first time", x)), "first"),
                dates(lambda h, t, x: t == "PASSED SENATE", "all"),
                dates(lambda h, t, x: t == "PASSED HOUSE", "all"),
                "",
                dates(lambda h, t, x: t == "DELIVERED TO GOVERNOR"),
                # (A law whose history has no approval or "Enacted" line, the governor's recommendations adopted and
                # then only "Acts of Assembly Chapter text (CHAP1111)": HB 329 of 2026, 2026-11-28: the chapter's day.)
                dates(lambda h, t, x: t.startswith(("SIGNED", "ENACTED")))
                or (dates(lambda h, t, x: x.startswith("Acts of Assembly Chapter text"), "first") if stage == 5 else ""),
                dates(lambda h, t, x: t == "VETOED"),
            ],
            "votes": votes, "firstComms": first_comms, "vers": [vers],
        }
        index[p] = len(recs)
        recs.append(rec)
    if SP.is_special(session):
        for r in recs:
            r["vers"][0]["link"] = f"https://lis.virginia.gov/bill-details/{session.code}/{r['nums'][0]}"
        from states.va import texts as _texts
        ST.keep(session, _texts.read(session))
    recs, index = twins(session, bills, recs, index)
    if SP.is_special(session):
        return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}
    veto_memos(session, recs)
    # Letters with no allowed source (the May vetoes of 2025), copied by hand into states/va/vetoes_by_hand.json
    # (states/letters.py's by_hand(); notes/vetoes-by-hand.md). A hand copy wins over the sources above.
    from states import letters as _letters
    _letters.by_hand(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vetoes_by_hand.json"), session, recs,
                     P.governor_on)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical House and Senate bills as one record (2026-11-26, the owner: HB 965 and SB 322 of 2026, the National
# Popular Vote Compact, showed as two rows everywhere; counting each pair once, and saying so, the owner's choice).
# Virginia's members file the same bill in both houses and often pass both, each with its own chapter. LIS's files have no
# companion field; a pair is one House and one Senate bill (or joint resolution) of the session that
#   - a summary says are the same ("This bill is identical to SB 388.", in the summaries of bills as passed), or
#   - have the same short description (spacing and punctuation aside), the only two that do besides bills incorporated
#     into another, with summaries sharing at least TWIN_WORDS of their words,
# and whose outcomes don't disagree (both reached the governor with different results: not paired). New Jersey's
# identical bills and New York's same-as bills are one record too, so the states count alike. Virginia's own totals count
# chapters: a pair that both became law is one law here and two chapters there; its record's "twinLaws" says so, and
# the Statistics tab and /compare/ say how many (build_data.py's outcomes(), "pairedLaws"). Each bill keeps its own
# history, votes and sponsors (the record's versions); the one that got further leads, else the House bill. The light
# history (2017-22: titles, summaries, outcomes) is paired by the same rule (light_twins(), called by load_light()).
# Choosing and merging are shared with the other states that pair bills (states/twins.py, 2026-11-29: TX, MD, FL, AL).
TWIN_WORDS = 0.8
IDENTICAL = re.compile(r"\b(?:is|are) identical to ((?:(?:,|and|\s)*(?:HB|SB|HJ|SJ) ?\d+)+)")
INCORPORATED = re.compile(r"\bwas incorporated into\b")


def _twords(t):
    return set(re.findall(r"[a-z]{3,}", (t or "").lower()))


def _alike(a, b):
    """How alike two summaries are: shared words, or (2021's light-history summaries run words together: "Reinstatesthe
    estate tax") shared runs of six letters, spacing aside. 0 when either is missing."""
    wa, wb = _twords(a), _twords(b)
    if not wa or not wb:
        return 0
    grams = lambda t: (lambda x: {x[i:i + 6] for i in range(len(x) - 5)})(re.sub(r"[^a-z]", "", t.lower()))
    ga, gb = grams(a), grams(b)
    return max(len(wa & wb) / len(wa | wb), len(ga & gb) / max(1, len(ga | gb)))


def pair_up(cands):
    """[(lead, other)] from {number: (short description, summary, stage, steps, incorporated into another)}."""
    pairs = []
    for p, (_, summ, _, _, _) in cands.items():
        for m in IDENTICAL.finditer(summ):
            for q in re.findall(r"(?:HB|SB|HJ|SJ) ?\d+", m.group(1)):
                q = q.replace(" ", "")
                if q in cands and q[0] != p[0] and q[1] == p[1]:
                    pairs.append((p, q))
    by = defaultdict(list)
    for p, (desc, _, _, _, gone) in cands.items():
        if not gone:
            by[(p[1], re.sub(r"[^a-z0-9]", "", desc.lower()))].append(p)
    for (_, desc), ps in by.items():
        hs, ss = [p for p in ps if p[0] == "H"], [p for p in ps if p[0] == "S"]
        if len(hs) != 1 or len(ss) != 1 or not desc:
            continue
        if _alike(cands[hs[0]][1], cands[ss[0]][1]) >= TWIN_WORDS:
            pairs.append((hs[0], ss[0]))
    # (states/twins.py's choose(): one pair per bill, never two outcomes from the governor, the further bill leading.)
    return choose(sorted({tuple(sorted(c)) for c in pairs}), {p: (c[2], c[3]) for p, c in cands.items()})


def twins(session, bills, recs, index):
    """The records and index with each pair as one record, under both numbers."""
    try:
        if SP.is_special(session):
            from states.va import texts as _texts
            texts = _texts.read(session)
        else:
            texts = json.load(open(os.path.join(P.DATA, f"texts_{session}.json")))
    except (OSError, ValueError):
        return recs, index
    cands = {}
    for p, b in bills.items():
        if p in index:
            r = recs[index[p]]
            acts = r["vers"][0]["actions"]
            cands[p] = (b["Bill_description"], (texts.get(p) or {}).get("statement") or "", r["stage"], len(acts),
                        any(t.startswith("Incorporated by") for _, t in acts))
    pairs = pair_up(cands)
    return _merged(recs, pairs) if pairs else (recs, index)


def light_twins(session, recs):
    """The light history's records (build_data.py's load_light()) with the same pairs as one record."""
    cands = {r["nums"][0]: (r["title"] or "", r.get("summary") or "", r["stage"], 0, bool(INCORPORATED.search(r.get("summary") or "")))
             for r in recs if len(r["nums"]) == 1}
    pairs = pair_up(cands)
    return _merged(recs, pairs)[0] if pairs else recs


def testimony_codes(session):
    """Committee name as agendas() writes it ("House General Laws") -> code ("H11"): the House's comment form's address,
    hodspeak.house.virginia.gov/committees/<code>/bill_feedback (profile.js's testify)."""
    return {f"{HOUSE[r['CHAMBER']]} {r['COM_NAME'].strip()}": r["COM_COMNO"].strip() for r in rows(session, "Committees.csv") or [] if r["CHAMBER"] in HOUSE}


def agendas(session):
    """Bills on committee agendas (DOCKET.CSV): bill -> [["House Labor and Commerce", "2026-01-20T00:00:00"], ...]."""
    comms = {r["COM_COMNO"]: (r["CHAMBER"], r["COM_NAME"]) for r in rows(session, "Committees.csv")}
    out = defaultdict(list)
    for r in rows(session, "DOCKET.CSV"):
        house, name = comms.get(r["Com_no"], ("", ""))
        if house not in HOUSE:
            continue
        entry = [f"{HOUSE[house]} {name}", f"{iso(r['Doc_date'])}T00:00:00"]
        b = num(r["Bill_no"])
        if entry not in out[b]:
            out[b].append(entry)
    likely_votes(session, out)
    return dict(out)


# Likely floor votes (states/floorcal.py's likely()). Virginia's floor calendars aren't in the LIS files, but a bill is
# read three times on separate days and the passage vote ("Read third time and passed House") follows the second reading
# ("Read second time and engrossed"; the Senate's "Constitutional reading dispensed (on 2nd reading)") on the next day
# the house meets, a weekday. Replaying 2024-26 evening by evening (6,234 second readings that were a bill's latest step
# in its house): the vote came the next weekday 92.2% of the time, the bill was "Passed by for the day" then 6.5% (a new
# prediction, from that line), later 0.8%, never 0.4%. So a bill read the second time, or put off, gets the next weekday,
# until a third reading, a passage, or any step but those in BETWEEN appears.
SECOND = re.compile(r"Read second time|Constitutional reading dispensed\b.*\(on 2nd reading\)", re.I)
PUT_OFF = re.compile(r"Passed by for the day\b", re.I)
BETWEEN = re.compile(r"Engross|amendment|substitute|Rules suspended|Impact statement|Placed on Calendar|printed|reading waived|"
                     r"Moved from Uncontested Calendar|Emergency clause|Floor Offered|Passed by temporarily|Pending question|"
                     r"Motion to recommit to committee rejected", re.I)


def likely_votes(session, out):
    """Add each bill's likely floor vote to out ({bill: [entries]})."""
    from states import floorcal
    since, cut = floorcal.since(P.TIMEZONE), floorcal.replay()
    hist = defaultdict(list)
    for r in rows(session, "HISTORY.CSV"):
        d, day = r["History_description"], iso(r["History_date"])
        # (A session's file also has the lines of bills continued from the last one, dated then: left out.)
        if day and day[:4] >= str(session) and d[1:2] == " " and d[:1] in HOUSE and not (cut and day >= cut):
            hist[num(r["Bill_id"])].append((day, d[:1], d[2:].strip()))
    for b, acts in hist.items():
        i = max((k for k, a in enumerate(acts) if SECOND.search(a[2])), default=None)
        if i is None or not re.match(r"(HB|SB)\d", b):
            continue
        house, after = acts[i][1], acts[i + 1:]
        # (A step on a later day decides; History.csv lists each bill's lines in order.)
        if all(h == house and (PUT_OFF.search(t) or BETWEEN.search(t)) for _, h, t in after):
            floorcal.likely(out, b, HOUSE[house], max([acts[i][0]] + [d for d, _, t in after if PUT_OFF.search(t)]), since)


# ---- Sponsors' parties, from the current legislators (filled by load_session).
_PARTIES = {}


def parties(session, recs):
    """Party ("D" or "R") for each sponsor as the records name them, keyed by (house, name)."""
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


def newest_parties():
    """Member id -> party letter from every contacts file, the newest winning."""
    out = {}
    for path in sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json"))):
        try:
            for p in json.load(open(path))["people"].values():
                mid = p.get("id") or ""
                if mid and (p.get("party") or "")[:1] in ("D", "R", "I"):
                    out[mid[0] + mid[1:].zfill(4)] = p["party"][:1]
        except (OSError, ValueError, KeyError):
            pass
    return out


def old_parties():
    """Member id -> party letter for members no contacts file has (states/va/parties.json)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parties.json")
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


def seats(session):
    """Member id (as the data files write it, "H0386", "S0100") -> seat id, and -> party letter, from
    data/va/contacts_<session>.json (states/va/contacts.py). The Senate's site writes "S100" for "S0100"."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    if not os.path.exists(path):
        return {}, {}
    seat_of, party_of = {}, {}
    for sid, p in json.load(open(path))["people"].items():
        mid = p.get("id") or ""
        if mid:
            mid = mid[0] + mid[1:].zfill(4)
            seat_of[mid] = sid
            party_of[mid] = (p.get("party") or "")[:1]
    return seat_of, party_of

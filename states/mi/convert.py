"""Michigan's bills (downloaded by states/mi/fetch.py: each bill's status file from the Legislature's document server) in
the shape build_data.py reads. House and Senate bills of each two-year Legislature, and the joint resolutions proposing
amendments to the state constitution (lettered: "HJR A" is HJRA); other resolutions are left out. An amendment needs
two-thirds of the members of each house and goes to the voters at the next general election (Michigan Constitution,
Art. XII, Sec. 1), never to the governor; its floor votes read "adopted by 2/3 vote Roll Call #..." or "not adopted".

The server writes the files in two formats: older ones repeat <historyitems>, <sponsors> and <categories> for each
item, newer ones wrap <HistoryItem>, <Sponsor> and <Category> elements in one of each (`kids()`).

Each status file has the digest title ("Labor: hours and wages; minimum hourly wage rate; modify."), sponsors in order
with member codes, tie-barred bills, subject categories, the public act number, and the history: each line with the
chamber whose journal records it. The House writes its lines in lower case, the Senate in capitals. A House committee
reports a bill "with recommendation" and it's "referred to second reading"; a Senate committee reports it "favorably"
to the Committee of the Whole. A passage is "passed; given immediate effect Roll Call #4 Yeas 63 Nays 41 ...". The
other house's line noting a passage ("PASSED BY HOUSE WITH IMMEDIATE EFFECT") isn't a vote. "Ordered enrolled" means
both houses passed the same text; then "presented to the Governor", "approved by the Governor", "assigned PA 12'25".
Summaries ("What it does") are the Fiscal Agencies' analyses (states/mi/texts.py).

Votes: each passage, concurrence, defeat and conference report's history line names its roll call ("Roll Call #241";
House lines add the tally, many Senate lines don't). The members' votes come from that day's journal
(states/mi/journals.py), tied by house, year, roll call number and day, and only when the journal's tally is the line's
and its names come to its counts (`VoteTies.floor()`); else the line's tally alone. The Senate's roll calls name the
yeas, nays, excused and those not voting; the House's only yeas and nays, so the others are the day's opening roll less
those named, excused or not voting as the history line's counts say (when it gives both, the opening roll's
"excused"). Names are surnames ("Carter, B.", "St. Germaine"), tied to today's members (contacts_<current>.json) of that
house who sponsored a bill that session ("H?Name" otherwise: former members). Committee votes: the journals' committee
reports with "To Report Out: Yeas: ... Nays: ..." (or "To Refer"), when that day's attendance report for the committee
(present, absent, excused) holds every voter, and the bill's history has a line that day ("reported ...", a referral):
[house, "C", committee, meeting day, yeas, nays, [[seat, "N"/"B" (pass or present, not voting)/"A"/"E"]]].
"""
import functools, glob, json, os, re, sys
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

from fetch_contacts import name_key
from states.mi import journals as J
from states.mi import profile as P
from states.undated import settle
from states.named_day import named_day

HOUSE = {"S": "Senate", "H": "House"}
# A house's own passage: only these two count. A line in one house's journal noting the other's passage ("PASSED BY
# HOUSE WITH IMMEDIATE EFFECT" in the Senate's, when the bill arrives) starts with "PASSED" too, and was read as the
# Senate's passage (192 House bills of 2023-24 and 472 of 2025-26 showed "Passed the Senate"; HB 4001 of 2025).
PASSAGES = ("PASSED HOUSE", "PASSED SENATE")
from states.seated import own_time
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
_PARTIES = {}
# The bills' subject categories -> topics (by the category's first words).
CATEGORY_TOPICS = {"Environmental": "env", "Energy": "env", "Natural resources": "ag", "Agriculture": "ag", "Animals": "ag",
                   "Local government": "local", "Cities": "local", "Counties": "local", "Townships": "local", "Villages": "local",
                   "Taxation": "tax", "Property tax": "tax", "Income tax": "tax", "Sales tax": "tax", "Use tax": "tax",
                   "Corporate income tax": "tax", "Crimes": "safety", "Criminal procedure": "safety", "Corrections": "safety",
                   "Courts": "safety", "Law enforcement": "safety", "Weapons": "safety", "Juveniles": "safety",
                   "Children": "human", "Family law": "human", "Social services": "human", "Veterans": "human",
                   "Senior citizens": "human", "Health": "health", "Health facilities": "health", "Mental health": "health",
                   "Medical marihuana": "health", "Occupations": "biz", "Education": "edu", "School aid": "edu",
                   "Higher education": "edu", "Transportation": "transp", "Vehicles": "transp", "Traffic control": "transp",
                   "Highways": "transp", "Labor": "labor", "Retirement": "labor", "Civil service": "labor", "Housing": "housing",
                   "Land use": "housing", "Property": "housing", "Elections": "gov", "State": "gov", "Records": "gov",
                   "Insurance": "biz", "Financial institutions": "biz", "Commercial code": "biz", "Consumer protection": "biz",
                   "Economic development": "biz", "Liquor": "biz", "Gaming": "biz", "Businesses": "biz",
                   "Public utilities": "env", "Water supply": "env", "Drains": "env", "Individual income tax": "tax",
                   "Civil procedure": "safety", "Civil rights": "safety", "Torts": "safety", "Probate": "safety",
                   "Controlled substances": "safety", "Employment security": "labor", "Worker's compensation": "labor",
                   "Public employees": "labor", "Trade": "biz", "Marihuana": "biz", "Tobacco": "biz", "Food": "biz",
                   "Construction": "biz", "Communications": "biz", "Consumer credit": "biz", "Industrial Hemp": "ag",
                   "Recreation": "ag", "Watercraft": "ag", "Legislature": "gov", "Campaign finance": "gov",
                   "Administrative procedure": "gov", "Military affairs": "human", "Disabilities": "human",
                   "Aeronautics": "transp"}


def kids(r, inner, outer):
    """Repeated elements in either format: <outer><Inner>...</Inner>...</outer> or <outer>...</outer> repeated."""
    return list(r.iter(inner)) or r.findall(outer)


def is_amendment(r):
    """A joint resolution amending the state constitution (not one ratifying a federal amendment: HJR T of 2024)."""
    amends = text(r.findtext("amends"))
    return (r.findtext("prefix") in ("HJR", "SJR") and bool(re.search(r"\bstate constitution\b", amends, re.I))
            and not re.match(r"Ratifies", amends))


def kept(r):
    return r.findtext("prefix") in ("HB", "SB") or is_amendment(r)


def number(r):
    """"HB4001", "HJRA" (joint resolutions are lettered: A ... Z, AA ...)."""
    i = text(r.findtext("identifier"))
    return f"{r.findtext('prefix')}{int(i) if i.isdigit() else i}"


def order(f):
    """Files in number order: house, then bills by number, then joint resolutions by letter (Z before AA)."""
    m = re.match(r"\d{4}-([HS])(B|JR)-(\w+)\.xml$", os.path.basename(f))
    i = m.group(3)
    return (m.group(1), m.group(2) != "B", int(i) if i.isdigit() else 0, len(i), i)


def session_dir(session):
    return os.path.join(P.DATA, f"{session}-{session + 1}")


@functools.lru_cache(maxsize=None)
def sessions():
    # A session of this year or later counts from its first bills; an older one once it has more than 1,000.
    return sorted(int(os.path.basename(f)[:4]) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4 + "-" + "[0-9]" * 4))
                  if len(glob.glob(os.path.join(f, "*", "*.xml")))
                  > (0 if int(os.path.basename(f)[:4]) >= datetime.now().year else 1000))


def text(x):
    return re.sub(r"\s+", " ", x or "").strip()


def titled(digest):
    """"Labor: hours and wages; minimum hourly wage rate; modify." -> ("Minimum hourly wage rate; modify", "Labor")."""
    t = text(digest).rstrip(".")
    subject, _, rest = t.partition("; ")
    rest = rest or subject
    if len(rest.split()) < 2:
        rest = t  # a one-word remainder says nothing: HB 4906 of 2023, "Sales tax: exemptions; Test", a law
    return rest[:1].upper() + rest[1:], subject.split(":")[0]


def decode(item):
    """One history line -> (house, shared wording)."""
    a = text(item.findtext("historyaction"))
    h = {"house": "H", "senate": "S"}.get((item.findtext("journal/chamber") or "").lower(), "")
    low = a.lower()
    if re.match(r"(passed|adopted) by (house|senate)", low) or re.search(r"\b(passed|adopted) by (house|senate) with", low):
        return h, a  # the other house's passage, noted on arrival
    if re.match(r"not adopted\b", low) and "roll call" in low:
        return h, "FAILED"  # a joint resolution short of two-thirds
    if re.match(r"adopted\b", low) and "roll call" in low:
        return h, f"PASSED {HOUSE.get(h, 'HOUSE').upper()}"  # a joint resolution: "adopted by 2/3 vote Roll Call #12"
    m = re.search(r"referred to committee on (.+?)(?: with substitute.*)?$", a, re.I)
    if m and "committee of the whole" not in low:
        return h, f"REFERRED TO {m.group(1).strip().upper()}"
    if re.match(r"reported (with recommendation|favorably)", low):
        return h, "REPORTED"
    if re.match(r"referred to (second reading|committee of the whole)|placed on (third reading|order of third reading|order of general orders|immediate passage)|reported by committee of the whole", low):
        return h, "PLACED ON FLOOR"
    if re.match(r"passed\b", low) and "roll call" in low:
        return h, f"PASSED {HOUSE.get(h, 'HOUSE').upper()}"
    if re.search(r"failed to pass|^defeated", low) and "roll call" in low:
        return h, "FAILED"
    if re.search(r"vote on (?:passage|adoption) reconsidered|vote reconsidered", low):
        return h, "RECONSIDERED"
    if re.search(r"concurred in", low) and "roll call" in low:
        return h, "CONCURRED"
    if re.search(r"conference report adopted|adopted conference report", low):
        # The house that adopted it, when the line names it: "conference report adopted by Senate" is in the House's
        # journal, "HOUSE ADOPTED CONFERENCE REPORT" in the Senate's.
        m = re.match(r"(house|senate) adopted", low) or re.search(r"adopted by (house|senate)", low)
        return ({"house": "H", "senate": "S"}[m.group(1)] if m else h), "CONFERENCE ADOPTED"
    if re.search(r"ordered enrolled", low):
        return h, "ENROLLED"
    # A house asking for a passed bill back (SB 6 of 2023: "House requests return", "ENROLLMENT VACATED"): its passage
    # and the enrollment are undone until it passes again.
    if re.search(r"(house|senate) requests return", low):
        return ("H" if low.startswith("house") else "S"), "RETURN REQUESTED"
    if re.search(r"enrollment vacated", low):
        return h, "ENROLLMENT VACATED"
    if re.match(r"presented to the governor", low):
        return "G", "DELIVERED TO GOVERNOR"
    if re.match(r"approved by (the )?governor", low):
        return "G", "SIGNED"
    # A bill the governor didn't sign after the Legislature adjourned for good is vetoed ("pocket veto 1/22/2025", HB 5190
    # of 2023-24).
    if re.match(r"vetoed by (the )?governor|veto|pocket veto", low):
        return "G", "VETOED"
    return h or "G", a


def tally(a):
    m = re.search(r"Yeas (\d+) Nays (\d+)", a, re.I)
    return (int(m.group(1)), int(m.group(2))) if m else None


ROLL_NO = re.compile(r"Roll Call #\s*(\d+)", re.I)
COUNTS = re.compile(r"Yeas (\d+) Nays (\d+) Excused (\d+) Not Voting (\d+)", re.I)
VOTE_STATS = {}
VOTE_ODD = {}  # roll calls whose journal names another bill last: (bill, day, house, roll call, the journal's bill)  # per session: how many roll calls were tied to the journals, for checks() and the notes


def surname(n):
    """A roll call's or committee list's name -> (last word folded, first initial or ""): "Carter, B." -> ("carter",
    "b"), "Brenda Carter" -> ("carter", "b"), "St. Germaine" -> ("germaine", ""), "O’Neal" -> ("oneal", "")."""
    n = re.sub(r"\s+", " ", n or "").strip(" .")
    m = re.fullmatch(r"(.+?), ([A-Z])\.?(?: ?[A-Z]\.)?", n)
    if m:
        last, init = m.group(1), m.group(2).lower()
    else:
        words = n.split(" ")
        # "Brenda Carter", "Jaime Greene" (committee lists) give a first name; "St. Germaine", "McDonald Rivet",
        # "Van Woerkom" are surnames.
        if len(words) > 1 and not re.match(r"(St|Van|Vander|De|La|Le|Mc|Mac)\.?$", words[0]) and words[0] not in ("McDonald",):
            last, init = words[-1], words[0][0].lower()
        else:
            last, init = n, ""
    w = last.replace("’", "'").split(" ")[-1]
    return re.sub(r"[^a-z-]", "", w.lower()), init


class VoteTies:
    """Ties a session's roll calls (states/mi/journals.py) to its bills' history lines and the names to seats."""

    def __init__(self, session, people, served):
        self.session = session
        self.parsed = J.parse(P.DATA, f"{session}-{session + 1}")
        self.served = served
        self.people = {}  # (house, last) -> [(seat, name_key)]
        for sid, p in people.items():
            self.people.setdefault((sid[0], name_key(p["name"]).split(" ")[-1]), []).append((sid, name_key(p["name"])))
        self.current = session == CURRENT or own_time(P.DATA, session)
        self.stats = Counter()
        self.by_bill = {}
        for v in self.parsed["committee"]:
            self.by_bill.setdefault(v["bill"], []).append(v)
        self.cache = {}
        self.odd = []

    def seat(self, h, name):
        """A name in house h -> its member's seat ("H:12"), or "H?Name" when no sitting member who served this session
        has that surname (and initial)."""
        k = (h, name)
        if k in self.cache:
            return self.cache[k]
        last, init = surname(name)
        hits = [(sid, key) for sid, key in self.people.get((h, last), []) if not init or key[:1] == init]
        if not hits and "-" in last:  # "Myers-Phillips" in the journals, Tonya Myers Phillips in the member list
            hits = [(sid, key) for sid, key in self.people.get((h, last.split("-")[-1]), []) if not init or key[:1] == init]
        out = f"{h}?{name}"
        if len(hits) == 1 and (self.current or hits[0][1] in self.served.get(h, ())):
            out = hits[0][0]
        self.cache[k] = out
        return out

    def floor(self, num, d, h, a):
        """A floor vote's history line -> [house, "F", None, day, yeas, nays, [[seat, code], ...]]: names when its roll call
        is in the journal of that day and its names come to the line's tally; the tally alone otherwise (None when
        there's no tally anywhere)."""
        t = tally(a)
        m = ROLL_NO.search(a)
        rc = self.parsed["rolls"].get((h, d[:4], int(m.group(1)))) if m else None
        if rc and rc["day"] != d:
            self.stats["roll call on another day"] += 1
            rc = None
        if rc is None:
            self.stats["no journal roll call" if m else "no roll call number"] += 1
            return [h, "F", None, d] + list(t) + [[]] if t else None
        y, n = rc["counts"]["Y"], rc["counts"].get("N", 0)
        if t and t != (y, n):
            self.stats["tally differs"] += 1
            return [h, "F", None, d] + list(t) + [[]]
        if rc["bill"] and rc["bill"] != num:
            # The journal read another bill just before this roll call ("House Bill No. 4090, entitled ..."): the
            # history's roll call number points at another bill's vote, so the tally stays as the history has it,
            # without names (none in the copies read on 2026-11-22; a line split as "Senate / Bill No. 716" was read
            # as the bill before it until BILL allowed line breaks).
            self.stats["journal reads another bill"] += 1
            self.odd.append((num, d, h, rc["no"], rc["bill"]))
            return [h, "F", None, d, y, n, []]
        if rc["bad"]:
            self.stats["names don't add up"] += 1
            return [h, "F", None, d, y, n, []]
        g = rc["groups"]
        listed = [[x, "N"] for x in g.get("N", [])]
        if "E" in g or "A" in g:  # the Senate names those excused and not voting
            listed += [[x, "E"] for x in g.get("E", [])] + [[x, "A"] for x in g.get("A", [])]
        else:  # the House names only yeas and nays: the others are the day's roll less those named
            roll = self.parsed["rosters"].get((h, d)) or {}
            named = set(g.get("Y", [])) | set(g.get("N", []))
            rest = [x for x in roll if x not in named]
            c = COUNTS.search(a)
            if not roll or len(named) != y + n or (c and len(rest) != int(c.group(3)) + int(c.group(4))) \
                    or (not c and len(roll) != len(named) + len(rest)):
                self.stats["House roster doesn't fit"] += 1
                return [h, "F", None, d, y, n, []]
            ex = int(c.group(3)) if c else None
            for x in rest:
                code = "A" if ex == 0 else "E" if c and int(c.group(4)) == 0 else ("E" if roll[x] == "excused" else "A")
                listed.append([x, code])
        self.stats["named"] += 1
        return [h, "F", None, d, y, n, [[self.seat(h, x), code] for x, code in listed]]

    def committee(self, rec):
        """Committee votes on the bill from the journals' committee reports, with the committee's attendance that day:
        [house, "C", committee, day, yeas, nays, [[seat, code], ...]] (nays "N", passes "B", absent "A", excused "E")."""
        out = []
        acts = rec["vers"][0]["actions"]
        for v in self.by_bill.get(rec["nums"][0], []):
            if not v["attend"]:
                self.stats["committee vote without attendance"] += 1
                continue
            if not any(dd == v["journal"] and (t == "REPORTED" or t.startswith("REFERRED TO")) for dd, t in acts):
                self.stats["committee vote with no history line"] += 1
                continue
            a = v["attend"]
            listed = [[x, "N"] for x in v["nays"]] + [[x, "B"] for x in v["pass"]]
            voted = set(v["yeas"]) | set(v["nays"]) | set(v["pass"])
            listed += [[x, "E"] for x in a["excused"]] + [[x, "A"] for x in a["absent"] if x not in a["excused"]]
            listed += [[x, "B"] for x in a["present"] if x not in voted]
            out.append([v["house"], "C", v["committee"], v["day"], len(v["yeas"]), len(v["nays"]),
                        [[self.seat(v["house"], x), code] for x, code in listed]])
            self.stats["committee votes"] += 1
        return out


def day_of(h, today):
    """A history line's day. historydate is the day of the journal that prints the line, so a line written between
    session days carries the next session day's date, still to come: on 2026-12-04, 26 bills of 2025-26 had "bill
    electronically reproduced 12/03/2026" dated 2026-12-15. Such a line takes the day it names, if any ("REPORTED
    FAVORABLY WITHOUT AMENDMENT 12/9/2026", a day of one digit); steps_of() dates the ones after it."""
    d = (h.findtext("historydate") or "")[:10]
    if d > today:
        m = re.search(r"\b(\d\d?)/(\d\d?)/(\d{4})\b", h.findtext("historyaction") or "")
        named = f"{m[3]}-{int(m[1]):02d}-{int(m[2]):02d}" if m else ""
        if named and named <= today:
            return named
    return d


def steps_of(items, today):
    """The history's lines as (day, house, shared wording, line). A line still to come that names no day ("REFERRED TO
    COMMITTEE OF THE WHOLE", after a report that does: HB 5510 of 2025-26, 2026-12-10) takes the day of the line before
    it, which it follows in the file, when that line's own day was still to come too; otherwise today."""
    steps, last = [], None
    for h in items:
        raw, d = (h.findtext("historydate") or "")[:10], day_of(h, today)
        if raw > today:
            d = d if d <= today else last or today
            last = d
        steps.append((d,) + decode(h) + (text(h.findtext("historyaction")),))
    return steps


def load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    people = json.load(open(path))["people"] if os.path.exists(path) else {}
    by_name = {(sid[0], p["key"]): (sid, p) for sid, p in people.items()}
    parties = _PARTIES.setdefault(session, {})
    from fetch_contacts import name_key

    def person(name, sid=""):
        """"Sen. Jeff Irwin" -> "Jeff Irwin" (the contacts file's spelling where it's a sitting member). Older files
        write bare names; their sponsor ids ("S012A", "H078A") give the house."""
        n = text(name)
        h = sid[:1] if sid[:1] in ("S", "H") else "S" if re.search(r"\bSen\b", n) else "H"
        m = re.match(r"([^,]+), (?:Sen|Rep)\.?\s+(.+)", n)  # "Roth, Rep. John R."
        bare = f"{m.group(2)} {m.group(1)}" if m else re.sub(r"^(Sen|Rep)\.?\s+", "", n)
        last = name_key(bare).split()[-1:]
        hit = by_name.get((h, name_key(bare))) or next(iter([v for (hh, k), v in by_name.items() if hh == h and k.split()[-1:] == last][:1]
                                                             if sum(1 for (hh, k) in by_name if hh == h and k.split()[-1:] == last) == 1 else []), None)
        full = hit[1]["name"] if hit else bare
        if hit and hit[1].get("party"):
            parties[(h, full)] = hit[1]["party"][:1]
        served.setdefault(h, set()).add(name_key(full))
        return full

    files = sorted(glob.glob(os.path.join(session_dir(session), "*", "*.xml")))
    served = {}
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    fetched = datetime.fromtimestamp(max(os.path.getmtime(f) for f in files), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    recs, index, meta = [], {}, {}
    for f in sorted(files, key=order):
        r = ET.parse(f).getroot()
        if not kept(r):
            continue
        amend = is_amendment(r)
        p = number(r)
        if p in index:
            # The same bill under two years' names: 2025-SB-0764.xml and 2026-SB-0764.xml (introduced January 14, 2026;
            # both on the server, the 2025 one stale). The file named for the year it was introduced is the one.
            intro = re.search(r"(\d{4})", text(r.findtext("introduced_date")))
            if not intro or not os.path.basename(f).startswith(intro.group(1)):
                continue
            i = index.pop(p)
            recs[i] = None
            meta.pop(p, None)
        origin = p[0]
        items = sorted(kids(r, "HistoryItem", "historyitems"), key=lambda h: ((h.findtext("historydate") or "")[:10], int(h.findtext("sequence") or 0)))
        steps = steps_of(items, today)
        # The governor's day, not the journal's (2026-12-06): "APPROVED BY GOVERNOR 11/18/2025 11:40 AM" and "PRESENTED
        # TO GOVERNOR 11/17/2025" are lines dated 2025-12-02 (SB 596 of 2025-26). Then by day, the file's order kept.
        steps = [(named_day(s[3], s[0]) if s[1] == "G" and s[2] in ("DELIVERED TO GOVERNOR", "SIGNED", "VETOED") else s[0],) + s[1:]
                 for s in steps]
        steps = [s[1] for s in sorted(enumerate(steps), key=lambda x: (x[1][0], x[0]))]
        passed, asked = set(), None
        for i, (d, h, t, a) in enumerate(steps):
            if t in PASSAGES:
                passed.add(h)
            elif t == "RECONSIDERED":
                passed.discard(h)
            elif t == "RETURN REQUESTED":
                asked = h
            elif t == "ENROLLMENT VACATED" and asked:
                passed.discard(asked)
                steps[:i] = [s if s[2] != "ENROLLED" else (s[0], s[1], "Ordered enrolled (later vacated)", s[3]) for s in steps[:i]]
        texts_ = [s[2] for s in steps]
        pa = "" if amend else text(r.findtext("publicact/panumber"))
        if amend:
            # Never the governor's: passed both houses once the second house adopted the same text (or the first
            # concurred in its changes), "ordered enrolled" or "filed with the Secretary of State".
            last = max((i for i, s in enumerate(steps) if s[2] in PASSAGES and s[1] != origin), default=None)
            agreed = last is not None and (not re.search(r"substitute|amend", steps[last][3], re.I)
                                           or any(s[2] == "CONCURRED" and s[1] == origin for s in steps[last + 1:]))
            filed = any(re.search(r"secretary of state", s[3], re.I) for s in steps)
            stage = 3 if "ENROLLED" in texts_ or filed or (len(passed) == 2 and agreed) else 2 if passed else None
            steps = [(d, h, a if t in ("DELIVERED TO GOVERNOR", "SIGNED", "VETOED") else t, a) for d, h, t, a in steps]
        elif "VETOED" in texts_:
            stage = 6
        elif "SIGNED" in texts_ or pa:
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
            passed = {"S", "H"}
        where_h, place, committee = origin, "desk", None
        for d, h, t, a in steps:
            if t.startswith("REFERRED TO"):
                where_h, place, committee = (h if h in HOUSE else where_h), "committee", t[len("REFERRED TO "):]
            elif t in ("REPORTED", "PLACED ON FLOOR"):
                where_h, place, committee = (h if h in HOUSE else where_h), "floor", None
            elif t in PASSAGES:
                place, committee = "desk", None
                where_h = "S" if h == "H" else "H"
        if stage is None:
            stage = 1 if place == "floor" else 0
        proper = lambda c: re.sub(r"\b(And|Of|The|On|For|To|In)\b", lambda m: m.group(1).lower(), c.title())
        committee = proper(committee) if committee else None
        refs = [(s[1] if s[1] in HOUSE else origin, proper(s[2][len("REFERRED TO "):])) for s in steps if s[2].startswith("REFERRED TO")]
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        title, subject = titled(r.findtext("digesttitle"))
        if amend:
            title = "Constitutional amendment: " + title[:1].lower() + title[1:]
        cats = [text(c.findtext("maincategory")) for c in kids(r, "Category", "categories")]
        topics = list(dict.fromkeys((["const"] if amend else []) + [v for c in cats for k, v in CATEGORY_TOPICS.items() if c.startswith(k)]))
        topics = list(dict.fromkeys(topics + [k for k in P.TOPIC_WORDS if P.TOPIC_WORDS[k].search(title)]))
        first = next((i for i, s in enumerate(steps) if s[2].startswith("REFERRED TO")), None)
        left = first is not None and any(t in ("REPORTED",) or t in PASSAGES for _, _, t, _ in steps[first + 1:])
        fate = "passed" if left else "none"
        sps = sorted(kids(r, "Sponsor", "sponsors"), key=lambda s: int(s.findtext("sequence") or 0))
        names = [person(text(s.findtext("name")), text(s.findtext("sponsorid"))) for s in sps]
        sponsor = names[0] if names else (person(text(r.findtext("introduced_by"))) if r.findtext("introduced_by") else "—")
        cos = names[1:]
        if stage == 0 and committee:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage <= 1 and place == "floor":
            desc = f"On the {HOUSE[where_h]} floor"
        elif stage >= 2:
            desc = {2: f"Passed the {HOUSE[max(passed)] if passed else 'House'}", 3: "Passed both houses",
                    4: "On the governor's desk", 5: "Signed into law", 6: "Vetoed"}[stage]
        else:
            desc = steps[-1][3] if steps else "Introduced"
        lp = max(((s[0], s[1]) for s in steps if s[2] in PASSAGES and s[1] in passed), default=None)

        def dates(test, mode="last"):
            ds = sorted({s[0] for s in steps if test(s[1], s[2]) and s[0]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        # Floor votes: each passage, concurrence, defeat or conference report's roll call, by name from the journals
        # (rolls_of(), after every bill is read: the members who served come from the session's sponsors).
        votes = [(d, h, a) for d, h, t, a in steps
                 if h in HOUSE and (t in PASSAGES or t in ("CONCURRED", "FAILED", "CONFERENCE ADOPTED"))
                 and (tally(a) or ROLL_NO.search(a))
                 # (Not a passage line with another vote's count: SB 761 of 2023's "PASSED ROLL CALL # 222 YEAS 0 NAYS 38" is
                 # June's vote on the House's substitute. 2026-12-10.)
                 and not (t in PASSAGES and tally(a) and tally(a)[0] < tally(a)[1])]
        action_dates = [s[0] for s in steps if s[0]]
        # Passed both houses in different versions (2026-12-03, the shared "differ"): both houses passed it and it isn't
        # enrolled, so the second house changed it ("returned from Senate with substitute (S-1)") and the first hasn't
        # concurred ("Senate substitute (S-1) nonconcurred in", HB 4244 of 2023, or not yet voted): "differ" is the house
        # that passed it last, or that adopted a conference report only it has; "conf", conferees or a conference since.
        differ, in_conf = None, False
        if stage == 2 and not amend and passed >= {"S", "H"}:
            li = max(i for i, s in enumerate(steps) if s[2] in PASSAGES and s[1] in passed)
            differ = steps[li][1]
            for d, h, t, a in steps[li + 1:]:
                # "HOUSE SUBSTITUTE (H-1) CONCURRED IN AS SUBSTITUTED (S-1)": the first house agreed with a substitute of
                # its own, so now the other must agree to that (SB 127 of 2023).
                if h in HOUSE and (t == "CONFERENCE ADOPTED" or re.search(r"concurred in as (?:substituted|amended)", a, re.I)):
                    differ = h
                if re.search(r"conferees|conference", a, re.I):
                    in_conf = True
        rec = {
            "nums": [p], "base": [p], "prev": earlier(session, r.findtext("digesttitle"), sponsor),
            "title": title, "summary": "", "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"\bappropriations?\b", title, re.I)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "passedIn": HOUSE.get(lp[1]) if stage == 2 and lp else None, "differ": differ, "conf": in_conf,
            "chapter": int(re.match(r"\d+", pa).group(0)) if pa and re.match(r"\d+", pa) and stage == 5 else None,
            "veto": None, "memo": "", "vetoMemo": veto_memo(session, p, stage),
            "simText": f"{title} {subject} {text(r.findtext('amends'))}",
            "comm": committee if stage == 0 and place == "committee" else None,
            "first": min(action_dates, default=f"{session}-01-01"),
            "last": max(action_dates, default=f"{session}-01-01"),
            "cosp": len(cos),
            "keyDates": [
                dates(lambda h, t: t == "REPORTED", "first"),
                dates(lambda h, t: t == "PASSED SENATE", "all"),
                dates(lambda h, t: t == "PASSED HOUSE", "all"),
                "",
                dates(lambda h, t: t == "DELIVERED TO GOVERNOR"),
                dates(lambda h, t: t == "SIGNED"),
                dates(lambda h, t: t == "VETOED"),
            ],
            "votes": votes, "firstComms": [(refs[0][0], refs[0][1], left)] if refs else [],
            "vers": [{"p": p, "sponsor": sponsor, "district": 0, "cosponsors": cos, "primes": 1, "cosp": len(cos),
                      "statusDesc": desc, "committee": committee if place == "committee" and stage in (0, 2) else None,
                      # (A pocket veto says so, as Alabama's does: the bill panel then says why there's no letter.)
                      "actions": [[s[0], "VETOED (a pocket veto: not signed after the Legislature adjourned for good)"
                                   if s[2] == "VETOED" and re.match(r"pocket veto", s[3], re.I) else s[2]] for s in steps],
                      "link": f"https://www.legislature.mi.gov/Bills/Bill?ObjectName={r.findtext('objectname')}"}],
        }
        index[p] = len(recs)
        recs.append(rec)
        meta[p] = {"digest": re.sub(r"[^a-z0-9]", "", text(r.findtext("digesttitle")).lower()),
                   "ties": {f"{t.findtext('prefix')}{int(t.findtext('identifier'))}" for t in r.iter("TieBar")
                            if (t.findtext("identifier") or "").isdigit()},
                   "changed": text(r.findtext("version")) not in ("", "As Introduced")
                   or any(re.search(r"\bsubstitute\b", a, re.I) for _, _, _, a in steps),
                   "amended": any(re.search(r"substitute \(|\bamended\b|amendments?(?:\(s\))? adopted", a, re.I) for _, _, _, a in steps),
                   "both": stage >= 3, "budget": subject == "Appropriations"}
    if None in recs:  # (a stale copy replaced above)
        recs = [r for r in recs if r is not None]
        index = {n: i for i, r in enumerate(recs) for n in r["nums"]}
    # The members who served this session (as sponsors), so a roll call's surname is tied only to a sitting member who
    # was there then.
    # (Seats are today's: a past session's names are tied to today's members who served then.)
    now = os.path.join(P.DATA, f"contacts_{session if own_time(P.DATA, session) else CURRENT}.json")
    vt = VoteTies(session, json.load(open(now))["people"] if os.path.exists(now) else people, served)
    for rec in recs:
        rec["votes"] = [v for d, h, a in rec["votes"] if (v := vt.floor(rec["nums"][0], d, h, a))] + vt.committee(rec)
    VOTE_STATS[session] = vt.stats
    VOTE_ODD[session] = vt.odd
    recs, index = twins(session, recs, index, meta)  # (after the votes: they're tied by each bill's own number)
    settle(recs, session_dir(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical House and Senate bills as one record (2026-12-02, as Massachusetts's: states/twins.py's same_words()).
# Members often introduce the same bill in both houses, and the status files name no companion (their <tiebars> are
# the opposite: bills tied so that neither takes effect without the other). A pair is one House and one Senate bill whose
# texts as introduced are the same in full (billtext.py's "full": a hash of the whole text after its heading, the bills it
# names, its tie-bars, counted as one word), the only two of the session that are, introduced within 60 days of each
# other, and (`check`) not tie-barred to each other; their digest titles the same now, or neither changed since it was
# introduced (no substitute, not passed: a bill rewritten in committee or on the floor is another bill by then); never
# two that both passed both houses when either was amended on the way (SB 32 and HB 4176 of 2023, PA 44 and PA 43: by
# then two laws); then choose()'s rules. Appropriations bills never: each house's budget bill for a department is often introduced in the
# same words (a placeholder, "$100.00") and becomes that house's own budget.
def twins(session, recs, index, meta):
    from states import twins as TW
    from states.mi import billtext
    leads = billtext.load(session)
    words = TW.words_of(recs, index)
    texts = {p: (None if m["budget"] else (leads.get(p) or {}).get("full")) for p, m in meta.items()}

    def check(h, s):
        a, b = meta[h], meta[s]
        if s in a["ties"] or h in b["ties"]:
            return False
        if a["both"] and b["both"] and (a["amended"] or b["amended"]):
            return False  # (two that passed both houses, one amended on the way: two laws by then, PA 43 and 44 of 2023)
        return a["digest"] == b["digest"] or not (a["changed"] or b["changed"])
    recs, index = TW.same_words("mi", session, recs, index, texts, check=check)
    st = TW.STATS.setdefault(("mi", session), {})
    st["hashed"] = sum(1 for p in meta if (leads.get(p) or {}).get("full"))
    unlike = [f"{r['nums'][0]}/{r['nums'][1]}" for r in recs if len(r["nums"]) == 2
              and TW.alike(words[r["nums"][0]], words[r["nums"][1]]) < TW.UNLIKE_LOOK]
    if unlike:
        st["unlike"] = f"{len(unlike)}, e.g. {', '.join(unlike[:4])}"
    return recs, index


_DIGESTS = {}


_VETOES = {}


def veto_memo(session, p, stage):
    """The governor's letter (journals.py's veto_messages(), from the journals): a whole veto's on the vetoed bill (and a
    law passed over it), a line-item veto's on the signed budget; None otherwise."""
    if session not in _VETOES:
        _VETOES[session] = J.veto_messages(P.DATA, f"{session}-{session + 1}")
    m = _VETOES[session].get(p)
    if not m or (m["kind"] == "absolute" and stage not in (5, 6)) or (m["kind"] == "line-item" and stage != 5):
        return None
    from states import letters as L
    text_ = L.cut(m["paras"])
    if not text_:
        return None
    out = {"year": int(m["day"][:4]), "signer": P.governor_on(m["day"]), "text": text_}
    if m["kind"] == "line-item":
        out["kind"] = "line-item"
    return out


def _digests(session):
    if session not in _DIGESTS:
        out = {}
        for f in glob.glob(os.path.join(session_dir(session), "*", "*.xml")):
            r = ET.parse(f).getroot()
            if kept(r):
                sp = min(kids(r, "Sponsor", "sponsors"), key=lambda s: int(s.findtext("sequence") or 0), default=None)
                out.setdefault(text(r.findtext("digesttitle")).lower(), []).append(
                    (number(r), re.sub(r"^(Sen|Rep)\.?\s+", "", text(sp.findtext("name"))) if sp is not None else ""))
        _DIGESTS[session] = out
    return _DIGESTS[session]


def earlier(session, digest, sponsor):
    """The same bill in the Legislature before: the same digest title, and the same first sponsor or a title only one bill
    has in each."""
    if session - 2 not in sessions():
        return set()
    k = text(digest).lower()
    old = _digests(session - 2).get(k, [])
    same = [n for n, s in old if s and s.split()[-1:] == sponsor.split()[-1:]]
    if same:
        return {(session - 2, same[0])}
    if len(old) == 1 and len(_digests(session).get(k, [])) == 1 and len(k.split()) >= 6:
        return {(session - 2, old[0][0])}
    return set()


def _amendment_file(session, bill):
    """Whether "HJRA" is a joint resolution the records keep (its file, <house>/<year>-HJR-A.xml, amends the state
    constitution)."""
    for f in glob.glob(os.path.join(session_dir(session), "*", f"*-{bill[:3]}-{bill[3:]}.xml")):
        try:
            return kept(ET.parse(f).getroot())
        except (OSError, ET.ParseError):
            return False
    return False


def agendas(session):
    """Bills on upcoming committee meetings (fetch.py's agendas.json, from the Legislature's meeting pages), today or later."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    try:
        got = json.load(open(os.path.join(session_dir(session), "agendas.json")))
    except (OSError, ValueError):
        return {}
    out = {}
    for bill, meets in got.items():
        if "JR" in bill and not _amendment_file(session, bill):
            continue  # (a joint resolution that isn't a record: not amending the state constitution)
        keep = [m for m in meets if m[1][:10] >= today]
        if keep:
            out[bill] = keep
    return out


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


if __name__ == "__main__":
    # How each session's roll calls were tied to the journals (python3 -m states.mi.convert).
    for s in sessions():
        load_session(s)
        print(s, dict(VOTE_STATS.get(s, {})), VOTE_ODD.get(s, [])[:10])


def _vname(name):
    """A committee's name for matching the House's video groups: "House Appropriations Subcommittee on Human Services",
    "Appropriations - Human Services" -> "appropriations human services"."""
    n = re.sub(r"^house\s+|\bsubcommittee on\b|\bcommittee\b|\band\b|[^a-z ]", " ", name.lower())
    return " ".join(n.split())


def videos(session):
    """The House's recordings (states/mi/videos.py: its Video Archive, videos.json) of the floor sessions and committee
    meetings that took a bill up: bill -> [["2026-02-26", "House Agriculture", "https://www.house.mi.gov/
    VideoArchivePlayer?video=HAGRI-022626.mp4"], ["2026-03-04", "House floor", ...Session-030426.mp4]].
    Floor: a day the House history has a roll call on the bill, when the archive has one "Session" recording that day
    (a day in parts, "Session-091526-2.mp4", can't say which has the bill). Committees: a past House meeting whose agenda
    listed the bill (met.json, kept from fetch.py's agendas() since 2026-12-03), when the archive has one recording of a
    committee of that name that day."""
    try:
        got = json.load(open(os.path.join(P.DATA, "videos.json")))
    except (OSError, ValueError):
        return {}
    rec = {}
    for d, group, name in got.get("files") or []:
        rec.setdefault((d, "floor" if group == "Session" else _vname(group)), []).append(
            f"https://www.house.mi.gov/VideoArchivePlayer?video={name}")
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {}

    def add(bill, d, label, key):
        urls = rec.get((d, key)) or []
        if d < today and len(urls) == 1 and [d, label, urls[0]] not in out.setdefault(bill, []):
            out[bill].append([d, label, urls[0]])
    for f in glob.glob(os.path.join(session_dir(session), "house", "*.xml")) + glob.glob(os.path.join(session_dir(session), "senate", "*.xml")):
        try:
            r = ET.parse(f).getroot()
        except (OSError, ET.ParseError):
            continue
        if not kept(r):
            continue
        for it in r.iter():
            a = it.findtext("historyaction")
            if a and "roll call" in a.lower() and (it.findtext("journal/chamber") or "").lower() == "house":
                add(number(r), (it.findtext("historydate") or "")[:10], "House floor", "floor")
    try:
        met = json.load(open(os.path.join(session_dir(session), "met.json")))
    except (OSError, ValueError):
        met = {}
    for bill, meets in met.items():
        for name, when in meets:
            add(bill, when[:10], name, _vname(name))
    return {k: sorted(v) for k, v in out.items() if v}

"""Missouri's bills (downloaded by states/mo/fetch.py from the House's XML exports and the Senate's website) in the shape
build_data.py reads. A page a year: the General Assembly meets once a year in a regular session (early January to mid-May;
the governor acts by mid-July; the veto session is in September) and bills die when it ends. House and Senate bills (HB,
SB) and joint resolutions (HJR, SJR), which in Missouri propose constitutional amendments: passed by a majority of each
house's members, they go to the voters, never the governor (tagged "const"). Concurrent and simple resolutions and
left out; extraordinary sessions' bills are shown, marked (states/special.py).

The two houses publish separately:
- House bills: data/mo/<year>/house/bills/<HB2>.xml, the House's export, with every action in both houses ("Referred:
  Emerging Issues(H)", "HCS Reported Do Pass (H)" with the committee's tally, "Perfected (H)", "Third Read and Passed (H)"
  with the floor tally, "Reported to the Senate and First Read (S)", "Third Read and Passed (S)", "House Adopts (H)",
  "Truly Agreed To and Finally Passed", "Delivered to Governor", "Approved by Governor (G)", "Vetoed in Part by Governor
  (G)"), sponsors and co-sponsors with their districts (senators are 200 + their district), the House's subject index.
  Each year's folder also holds the previous year's appropriation bills under their old numbers with nothing but the
  governor's spending restrictions ("Message Received from the Governor, pursuant to Article IV, Section 27", dated
  before the session): those files are skipped, and the restriction lines are kept as written but never read as vetoes.
- Senate bills: data/mo/<year>/senate/bills/<SB1>.html (sponsor, current version, committee, status, the Senate's bill
  summary) and actions/<SB1>.html, the "All Actions" list, newest first, both houses ("S Third Read and Passed", "H Third
  Read and Passed", "Truly Agreed To and Finally Passed", "Signed by Governor"), no tallies; the House's tallies on Senate
  bills come from its SenateActList.xml when the bill is there.
"Truly Agreed To and Finally Passed" means passed both houses (after the second house passed it unchanged, the first
agreed to its changes and passed it again, or both adopted a conference report and passed the conference substitute).
A bill combined into another ("HCS for HBs 594 and 508"; a House file's SubstitutedBy, the Senate's "Bill Combined")
ends there, with a line saying so. No bill was vetoed outright in 2024-2026 (the appropriation bills had items vetoed:
"Vetoed in Part by Governor"; a law with items vetoed is a law). "Governor took no action, sent to Secretary of
State/Article III, Sec. 31" is law without signature.

Votes: floor tallies come from the House's exports; the Senate's roll calls member by member from the Senate Journal's
text (journals/senate/DAY56.txt.gz: "On motion of Senator Trent, SS No. 2 for HCS for HBs 594 and 508 was read the 3rd
time and passed by the following vote: YEAS—Senators Bean Beck ..."), matched to the passage by day and bill number.
The House's roll calls member by member from the House Journal's text (journals/house/jrn024.txt.gz, `house_rolls()`),
matched by day, bill and the export's tally (since 2026-11-22; the journals were downloaded before that but not read, so
House floor votes showed tallies only). Committee tallies (House committees only) come from the exports, with members'
names from the House Journal's committee reports ("Ayes (6): Casteel, ... Noes (1): Kimble / Absent (3): ...",
`house_committee_reports()`) matched by bill, day and tally (2026-11-22). Senate committees' votes come only from their
"Bill Votes" reports (senate/committee_votes/<voteId>.txt, `senate_vote_report()`: a grid of YES, NO, ABSENT, ABSTAIN and
PRESENT), tied to the history's "Voted Do Pass S <committee>" line (else the report line) of that bill and committee.
"""
import gzip, html as H_, json, os, re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from datetime import datetime, date
from zoneinfo import ZoneInfo

from states.mo import profile as P
from states.undated import settle
from states import twins as TW
from states.lead_first import repeats
from states import floorcal
from states import special as SP

HOUSE = {"S": "Senate", "H": "House"}
OTHER = {"S": "H", "H": "S"}
SEATS = {"S": 34, "H": 163}
KIND = re.compile(r"^(HB|HJR|SB|SJR)(\d+)$")
_CACHE, _PARTIES = {}, {}
STATS = Counter()  # how many Senate passages matched a journal roll call, for the summary


def folder(session):
    return os.path.join(P.DATA, f"{session}-s{session.k}" if SP.is_special(session) else str(session))


def specials(session):
    """The year's extraordinary sessions downloaded (fetch.py's specials(): data/mo/2025-s1/)."""
    return [SP.Special(session, k, f"S{k}") for k in range(1, 10)
            if os.path.isdir(os.path.join(P.DATA, f"{session}-s{k}", "house", "bills"))
            or os.path.isdir(os.path.join(P.DATA, f"{session}-s{k}", "senate", "bills"))]


def sessions():
    out = []
    for f in sorted(os.listdir(P.DATA)) if os.path.isdir(P.DATA) else []:
        if re.fullmatch(r"\d{4}", f) and os.path.exists(os.path.join(P.DATA, f, "house", "BillList.xml")) \
                and os.path.exists(os.path.join(P.DATA, f, "senate", "list.json")):
            out.append(int(f))
    return out


def text(fragment):
    return re.sub(r"\s+", " ", H_.unescape(re.sub(r"<[^>]+>", " ", fragment or ""))).strip()


def mdy(d):
    """"04/23/2025" -> "2025-04-23"."""
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", d.strip())
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def num_text(p):
    m = KIND.match(p)
    return f"{m.group(1)} {m.group(2)}" if m else p


def source_checks(loaded):
    """For test/data_check.py: every roll call on a bill's own question in the House's export (a passage, the
    House agreeing to the Senate's changes, "Truly Agreed To and Finally Passed") is one of the record's floor votes
    that day. HB 1696 of 2026's "House Adopts" (no tally) then "Truly Agreed To and Finally Passed" (139-3) was in no
    vote, History or line (2026-12-06)."""
    out = []
    own = re.compile(r"third read and passed|truly agreed|house adopts|house concurs|passed over veto|adopts conference", re.I)
    for s, recs in sorted(loaded.items()):
        lost, n = [], 0
        for r in recs:
            # (The export's "Truly Agreed To and Finally Passed" carries the roll call of whichever house voted last.)
            days = {v[3] for v in r["votes"] if v[1] == "F"}
            for x in r["vers"]:
                if not x["p"].startswith("HB"):
                    continue
                b = house_bill(s, x["p"])
                for d, _, desc, _, tally in (b or {}).get("actions") or []:
                    if tally and own.search(desc) and "(S)" not in desc:
                        n += 1
                        if d not in days:
                            lost.append(f"{x['p']} {d} {desc} {tally[0]}-{tally[1]}")
        if lost:
            out.append(("FAIL" if len(lost) > 0.005 * max(1, n) else "LOOK",
                        f"{s}: {len(lost)} of {n} roll calls on House bills in no floor vote of the record, e.g. {lost[:3]}"))
    return out


# ---- Reading the House's exports ----

def house_bill(session, key):
    """A House bill's export -> {key, title, short, subjects, sponsors [(name, house, district, type)], actions [(date,
    seq, description, comments, (yes, no, present) or None)], current, parent} or None."""
    path = os.path.join(folder(session), "house", "bills", f"{key}.xml")
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return None
    bi = root.find("BillInformation")
    if bi is None:
        return None
    g = lambda e, t: (e.findtext(t) or "").strip()
    sponsors = []
    for sp in bi.findall("Sponsor"):
        d = int(re.sub(r"\D", "", g(sp, "District")) or 0)
        h = "S" if d > 200 else "H"
        sponsors.append((g(sp, "FullName"), h, d - 200 if d > 200 else d, g(sp, "SponsorType")))
    actions = []
    for a in bi.findall("Action"):
        rc = a.find("RollCall")
        tally = None
        if rc is not None:
            tally = tuple(int(g(rc, t) or 0) for t in ("TotalYes", "TotalNo", "TotalPresent"))
        actions.append((g(a, "PubDate")[:10], int(g(a, "ActivitySequence") or 0), re.sub(r"\s+", " ", g(a, "Description")),
                        re.sub(r"\s+", " ", g(a, "Comments")), tally))
    actions.sort(key=lambda x: (x[0], x[1]))
    t = bi.find("Title")
    return {"key": key, "title": g(t, "LongTitle") if t is not None else "", "short": g(t, "ShortTitle") if t is not None else "",
            "subjects": [g(s, "SubjectName") for s in bi.findall("SubjectIndex")], "sponsors": sponsors,
            "actions": actions, "current": g(bi, "CurrentBillString"),
            "parent": (bi.find("SubstitutedBy").findtext("ParentBillString") or "").strip() if bi.find("SubstitutedBy") is not None else ""}


def senate_acts(session):
    """The House's actions on Senate bills: SB1 -> {actions, subjects} (SenateActList.xml)."""
    key = (session, "sacts")
    if key not in _CACHE:
        out = {}
        try:
            root = ET.parse(os.path.join(folder(session), "house", "SenateActList.xml")).getroot()
        except (OSError, ET.ParseError):
            root = None
        for bi in root.iter("BillInformation") if root is not None else []:
            k = (bi.findtext("BillNumber") or "").strip()
            acts = []
            for a in bi.findall("Action"):
                rc = a.find("RollCall")
                tally = tuple(int((rc.findtext(t) or "0").strip() or 0) for t in ("TotalYes", "TotalNo", "TotalPresent")) if rc is not None else None
                acts.append(((a.findtext("PubDate") or "")[:10], re.sub(r"\s+", " ", a.findtext("Description") or "").strip(), tally))
            out[k] = {"actions": acts, "subjects": [(s.findtext("SubjectName") or "").strip() for s in bi.iter("SubjectIndex")]}
        _CACHE[key] = out
    return _CACHE[key]


# ---- Reading the Senate's pages ----

def senate_list(session):
    key = (session, "slist")
    if key not in _CACHE:
        try:
            raw = json.load(open(os.path.join(folder(session), "senate", "list.json"), encoding="utf-8"))
        except (OSError, ValueError):
            raw = []
        _CACHE[key] = {f"{r['billPrefix']}{r['billSuffix']}": r for r in raw
                       if r.get("session", "R") == (f"E{session.k}" if SP.is_special(session) else "R")}
    return _CACHE[key]


def senate_bill(session, key):
    """A Senate bill's page and actions -> {key, title, sponsors, actions [(date, line, journal)], status, summary,
    committee, current} or None."""
    row = senate_list(session).get(key)
    try:
        page = open(os.path.join(folder(session), "senate", "bills", f"{key}.html"), encoding="utf-8").read()
        acts = open(os.path.join(folder(session), "senate", "actions", f"{key}.html"), encoding="utf-8").read()
    except OSError:
        return None

    def field(label):
        m = re.search(rf'detail-grid__label[^>]*>\s*{label}\s*</span>(.*?)</div>\s*</div>', page, re.S)
        return text(m.group(1)) if m else ""
    actions = []
    for d, a, j in re.findall(r'<td class="col--date"[^>]*>(.*?)</td>\s*<td class="col--action"[^>]*>(.*?)</td>\s*<td>(.*?)</td>', acts, re.S):
        actions.append((mdy(text(d)), text(a), text(j)))
    actions.reverse()  # newest first on the page
    # Keep the page's order within a day (reversed), and sort by day.
    actions = [x for _, x in sorted(enumerate(actions), key=lambda e: (e[1][0], e[0]))]
    summary = ""
    m = re.search(r"CURRENT BILL SUMMARY.*?text-content--preformatted[^>]*>(.*?)</div>", page, re.S)
    if m:
        summary = m.group(1)
    title = text(re.search(r'main-header-description[^>]*>(.*?)</div>', page, re.S).group(1)) if 'main-header-description' in page else ""
    sponsors = []
    if row:
        sponsors.append((f"{row.get('sponsorFirstName') or ''} {row.get('sponsorLastName') or ''}".strip(), "S",
                         int(row.get("districtNumber") or 0), "Sponsor"))
    return {"key": key, "title": (row or {}).get("briefDescription") or title, "short": "", "sponsors": sponsors,
            "actions": actions, "status": field("Current Status"), "summary": summary_text(summary),
            "committee": field("Committee"), "current": field("Title"),
            "handler": f"{(row or {}).get('handlerFirstName') or ''} {(row or {}).get('handlerLastName') or ''}".strip()}


def summary_text(s):
    """The Senate's bill summary (preformatted text: one paragraph or heading a line) as paragraphs: the version line
    ("SS/SB 1 - This act ...") kept, cross-references ("These provisions are identical to ...") and the analyst's name
    (the last line, in capitals) dropped, headings in capitals turned into sentence case."""
    if not s:
        return ""
    lines = [re.sub(r"\s+", " ", x).strip() for x in re.split(r"\r?\n", H_.unescape(re.sub(r"<[^>]+>", " ", s)))]
    lines = [x for x in lines if x]
    if lines and re.fullmatch(r"[A-Z][A-Z .'\-]+", lines[-1]) and len(lines[-1].split()) <= 4:
        lines = lines[:-1]  # the analyst's name
    out = []
    for p in lines:
        if re.match(r"(?:These|This|The) (?:provisions?|act) (?:is|are) (?:identical|similar|substantially similar)", p):
            continue
        if p.isupper() and len(p) > 3:
            p = p[:1] + p[1:].lower()
            p = re.sub(r"\b(missouri|kansas city|st\. louis|saint louis|mo healthnet)\b", lambda m: m.group(1).title(), p)
            p = p.rstrip(" :") + ":"
        out.append(p)
    return "\n\n".join(out)


# ---- Members ----

def _house_member_files(session):
    """The year's member files as they are: district -> {name, party, ...} (house/members/<001>.xml)."""
    key = (session, "hmf")
    if key not in _CACHE:
        out = {}
        d = os.path.join(folder(session), "house", "members")
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            try:
                ri = ET.parse(os.path.join(d, f)).getroot().find(".//RepresentativeInfo")
            except (OSError, ET.ParseError):
                continue
            if ri is None:
                continue
            g = lambda t: (ri.findtext(t) or "").strip()
            first, last = g("FirstName"), g("LastName")
            if not last or not g("DistrictNum").isdigit():
                continue
            out[int(g("DistrictNum"))] = {
                "name": f"{first} {last}".strip(), "first": first, "last": last, "party": g("Party"),
                "phone": g("PhoneNumber"), "email": g("EmailAddress"), "office": g("CapitolAddress"),
                "photo": g("PhotoLink"), "post": g("LeadershipPosition"),
                "counties": [(c.text or "").strip() for c in ri.iter("CountyName")],
                "committees": [((c.findtext("CommitteeName") or "").strip(), (c.findtext("CommitteePosition") or "").strip())
                               for c in ri.iter("Committee")]}
        _CACHE[key] = out
    return _CACHE[key]


def house_members(session):
    """The year's representatives: district -> {name, party, phone, email, office, ...}. Next year's prefiled bills use
    this year's members until next year's files are downloaded. The House drops the Capitol phone, email and office from
    a year's member files once the next year's are up (2026's by 2026-12-02, once 2027's prefiling had begun: every
    representative of 2026 then had no phone or email). In the year in office and the next, a member whose file has none
    takes them from the same member's file (same district and last name: "Jamie" in 2025, "Jamie Ray" Gragg in 2026)
    of the nearest other year that has them, the next year's first. Past years keep their files as they are (a member who has left no longer has that phone)."""
    session = int(session)  # (an extraordinary session's are its year's)
    key = (session, "hm")
    if key not in _CACHE:
        out = {d: dict(m) for d, m in _house_member_files(session).items()}
        before = _house_member_files(session - 1) if session - 1 in sessions() else {}
        if len(out) < 0.9 * len(before):
            # (Next year's files not yet downloaded, or only some of them, 20 seconds apart: the rest from this year's.)
            out = {**{d: dict(m) for d, m in before.items()}, **out}
        others = sorted((y for y in sessions() if y != session), key=lambda y: (abs(y - session), y < session)) \
            if session >= datetime.now(ZoneInfo(P.TIMEZONE)).year else []
        for d, m in out.items():
            if m["phone"] or m["email"]:
                continue
            for y in others:
                o = _house_member_files(y).get(d)
                if o and (o["phone"] or o["email"]) and norm(o["last"]) == norm(m["last"]):
                    m.update(phone=o["phone"], email=o["email"], office=m["office"] or o["office"])
                    STATS["house members' contacts from another year"] += 1
                    break
        _CACHE[key] = out
    return _CACHE[key]


def senators_now():
    if "sn" not in _CACHE:
        try:
            _CACHE["sn"] = json.load(open(os.path.join(P.DATA, "members", "senate.json"), encoding="utf-8")).get("members") or []
        except (OSError, ValueError):
            _CACHE["sn"] = []
    return _CACHE["sn"]


def norm(s):
    return re.sub(r"[^a-z]", "", (s or "").replace("’", "'").lower())


def senate_roster(session):
    """The year's senators: district -> name, from the Senate's bill list (each sponsor with district), the House's
    conferee entries (district 200 + n) and, for senators still serving, the current list."""
    session = int(session)
    key = (session, "sr")
    if key not in _CACHE:
        out = {}
        for r in senate_list(session).values():
            d = int(r.get("districtNumber") or 0)
            if d and r.get("sponsorLastName"):
                out.setdefault(d, re.sub(r"\s*\(\d+\)$", "", f"{r.get('sponsorFirstName') or ''} {r['sponsorLastName']}".strip()))
        hb = os.path.join(folder(session), "house", "bills")
        for f in sorted(os.listdir(hb)) if os.path.isdir(hb) else []:
            s = open(os.path.join(hb, f), encoding="utf-8").read()
            for name, d in re.findall(r"<SponsorType>SenateConferee</SponsorType><FullName>(.*?)</FullName><District>(\d+)</District>", s):
                out.setdefault(int(d) - 200, H_.unescape(name))
        for m in senators_now():
            d = int(m.get("district") or 0)
            if d in out and norm(out[d].split()[-1]) == norm(m["name"].split()[-1]):
                out[d] = m["name"]
            elif session == max(sessions() or [session]) and d:
                out[d] = m["name"]
        _CACHE[key] = out
    return _CACHE[key]


def last_name(name):
    n = re.sub(r",?\s+(?:Jr|Sr|II|III|IV)\.?$", "", (name or "").strip())
    return n.split()[-1] if n.split() else n


def senate_seat(session, written):
    """A journal's name ("Brown (16)", "O'Laughlin") -> "S:16", else "S?Name"."""
    return senate_seats(session, written)[0]


def senate_seats(session, written):
    """A journal's name -> [seat]; two names the layout ran together with one space ("Bernskoetter Brattin") -> both."""
    one = _seat(session, written)
    if "?" in one and len(written.split()) == 2 and "(" not in written:
        two = [_seat(session, x) for x in written.split()]
        if not any("?" in x for x in two):
            return two
    return [one]


def _seat(session, written):
    m = re.match(r"(.+?)\s*\((\d+)\)$", written.strip())
    if m:
        return f"S:{int(m.group(2))}"
    hits = [d for d, n in senate_roster(session).items() if norm(last_name(n)) == norm(written)
            or norm(n).endswith(norm(written)) and len(norm(written)) > 3]
    return f"S:{hits[0]}" if len(set(hits)) == 1 else f"S?{written.strip()}"


# ---- Senate Journal roll calls ----

DAY = re.compile(r"\b(?:DAY|Day)\s*[-–—]\s*(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+([A-Za-z]+ \d{1,2}, \d{4})")
REF = re.compile(r"\b(SJRs?|HJRs?|SBs?|HBs?)\s+((?:\d+)(?:(?:,\s*(?:and\s+)?|\s+and\s+|\s*&\s*)\d+)*)")
# ("Excused from voting—Senator Roberts—1": a senator excused from one vote, as the House's PRESENT; before 2026-12-03 the
# line was read into "Absent with leave", its words as names: "None", "Excused from voting", "Senator Roberts".)
GROUPS = [("Y", r"YEAS—"), ("N", r"NAYS—"), ("A", r"Absent—"), ("E", r"Absent with leave—"), ("P", r"Excused from voting—"),
          ("V", r"Vacancies—")]


def _names(chunk):
    lines = []
    for ln in chunk.split("\n"):
        if re.search(r"Day\s*[-–—]|Journal of the Senate|^\s*\d+\s*$", ln):
            continue
        lines.append(ln)
    t = "\n".join(lines).strip()
    t = re.sub(r"^Senators?\s*", "", t).strip(" —")
    t = re.sub(r"—\s*(?:None|\d+)\s*$", "", t.strip()).strip(" —")
    if not t or t == "None":
        return []
    t = re.sub(r"\((\d+)(?:st|nd|rd|th)? Dist\.?\)", r"(\1)", t)
    t = re.sub(r"\)\s+", ")  ", t)  # "Brown (26) Carter": two names
    return [n.strip(" —") for n in re.split(r"\s{2,}|\n|—", t) if n.strip(" —") and not n.strip().isdigit()]


def senate_rolls(session):
    """Every roll call in the year's Senate Journal: [{date, kind, bills {"SB1", ...}, Y, N, A, E}]. kind: "pass" (read
    the 3rd time and passed), "ccr" (a conference report adopted), "concur" (the House's version adopted), "override",
    else "other"."""
    key = (session, "rolls")
    if key in _CACHE:
        return _CACHE[key]
    out = []
    d = os.path.join(folder(session), "journals", "senate")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            s = gzip.open(os.path.join(d, f), "rt", encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        s = s.replace("’", "'").replace("\f", "\n")
        m = DAY.search(s[:3000])
        if not m:
            continue
        try:
            day = datetime.strptime(m.group(1).title(), "%B %d, %Y").date().isoformat()
        except ValueError:
            continue
        starts = [x.start() for x in re.finditer(r"YEAS—Senator", s)]
        prev_end = 0
        for i, st in enumerate(starts):
            end = starts[i + 1] if i + 1 < len(starts) else len(s)
            block = s[st:end]
            stop = re.search(r"\n\s*(?:Vacancies—[^\n]*)", block)
            block = block[:stop.end()] if stop else block[:3000]
            window = s[prev_end:st]
            prev_end = st + len(block)
            lead = re.sub(r"\s+", " ", window[-600:])
            sentence = lead.split(". ")[-1] if ". " in lead[-400:] else lead[-400:]
            if re.search(r"3rd time and (?:finally )?passed", lead[-300:]):
                kind = "pass"
            elif re.search(r"conference committee report be adopted", lead[-300:]):
                kind = "ccr"
            elif re.search(r"(?:override|notwithstanding the objections)", lead[-300:], re.I):
                kind = "override"
            elif re.search(r"moved that HCS.{0,80}be adopted|moved that HA \d", lead[-300:]):
                kind = "concur"
            else:
                kind = "other"
            refs = list(REF.finditer(window))
            bills = set()
            if refs:
                r = refs[-1]
                typ = re.sub(r"s$", "", r.group(1))
                bills = {f"{typ}{n}" for n in re.findall(r"\d+", r.group(2))}
            pos = {}
            for code, lab in GROUPS:
                mm = re.search(lab, block)
                pos[code] = mm.start() if mm else None
            groups, printed = {}, {}
            order = sorted((p, c) for c, p in pos.items() if p is not None)
            for j, (p, c) in enumerate(order):
                nxt = order[j + 1][0] if j + 1 < len(order) else len(block)
                lab = dict(GROUPS)[c]
                chunk = block[p + len(lab):nxt]
                groups[c] = _names(chunk) if c != "V" else []
                pm = re.search(r"—\s*(\d+)\s*$", chunk.strip())
                printed[c] = int(pm.group(1)) if pm else 0
            tallies = re.findall(r"—(\d+)\s*\n", block)
            out.append({"date": day, "kind": kind, "bills": bills, "first": sorted(bills)[0] if bills else "",
                        "Y": groups.get("Y", []), "N": groups.get("N", []), "A": groups.get("A", []), "E": groups.get("E", []),
                        "P": groups.get("P", []), "printed": printed})
    _CACHE[key] = out
    return out


def find_roll(session, key, day, used, kinds=("pass",)):
    """The journal's roll call on that day for that bill (a passage, or a conference report adopted)."""
    for i, r in enumerate(senate_rolls(session)):
        if i in used or r["date"] != day or key not in r["bills"] or r["kind"] not in kinds:
            continue
        used.add(i)
        return r
    return None


# ---- House Journal roll calls ----
# (journals/house/jrn024.txt.gz: "On motion of Representative Black, HCS HBs 2637 & 3155 was read the third time and passed
# by the following vote: AYES: 102" then the names in columns, "Jones 12" where two share a surname, "Mr. Speaker";
# then "NOES: 045", "PRESENT: 002", "ABSENT WITH LEAVE: 009", "VACANCIES: 005".)

H_DAY = re.compile(r"\b[A-Z-]+ DAY, (?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY), ([A-Z]+ \d{1,2}, \d{4})")
H_GROUPS = [("Y", "AYES"), ("N", "NOES"), ("P", "PRESENT"), ("E", "ABSENT WITH LEAVE"), ("A", "ABSENT"), ("V", "VACANCIES")]
H_LABEL = re.compile(r"^(AYES|NOES|PRESENT|ABSENT WITH LEAVE|ABSENT|VACANCIES): *(\d+)\s*$", re.M)


def house_roster(session):
    """The year's representatives: district -> (name, surname, post), from the member files, else the bills' sponsors and
    co-sponsors (FullName with District; past years' exports have no member files)."""
    session = int(session)
    key = (session, "hr")
    if key not in _CACHE:
        out = {d: (m["name"], m["last"], m.get("post") or "") for d, m in house_members(session).items()} if \
            os.path.isdir(os.path.join(folder(session), "house", "members")) else {}
        hb = os.path.join(folder(session), "house", "bills")
        for f in sorted(os.listdir(hb)) if os.path.isdir(hb) else []:
            s = open(os.path.join(hb, f), encoding="utf-8").read()
            for typ, name, d in re.findall(r"<SponsorType>([^<]*)</SponsorType><FullName>(.*?)</FullName><District>(\d+)</District>", s):
                if "Senate" not in typ and 0 < int(d) < 200 and int(d) not in out:
                    name = H_.unescape(name).strip()
                    out[int(d)] = (name, last_name(name), "")
        _CACHE[key] = out
    return _CACHE[key]


def house_seat(session, written):
    """A House Journal name ("Brown", "Jones 12", "Walsh Moore", "Mr. Speaker") -> "H:12", else "H?Name"."""
    written = written.strip()
    m = re.match(r"(.+?)\s+(\d{1,3})$", written)
    if m:
        return f"H:{int(m.group(2))}"
    roster = house_roster(session)
    if written == "Mr. Speaker" or written == "Madam Speaker":
        hits = [d for d, (_, _, post) in roster.items() if post == "Speaker of the House"]
    else:
        # The surname, or a two-word surname's whole ("Fountain Henderson", "Van Schoiack").
        hits = [d for d, (name, last, _) in roster.items() if norm(written) in (norm(last), norm(" ".join(name.split()[-2:])))]
    return f"H:{hits[0]}" if len(hits) == 1 else f"H?{written}"


def _house_names(chunk):
    out = []
    for ln in chunk.split("\n"):
        if re.search(r"Journal of the House|Day\s*[–—-]\s*\w+day,|^\s*\d+\s*$", ln) or not ln.strip():
            continue
        out += [n.strip() for n in re.split(r"\s{2,}", ln.strip()) if n.strip() and not n.strip().isdigit()]
    return out


def house_rolls(session):
    """Every roll call in the year's House Journal: [{date, bills, kind, Y, N, P, A, E, printed}], kind as in
    senate_rolls()."""
    key = (session, "hrolls")
    if key in _CACHE:
        return _CACHE[key]
    out = []
    d = os.path.join(folder(session), "journals", "house")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            s = gzip.open(os.path.join(d, f), "rt", encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        s = s.replace("’", "'").replace("\f", "\n")
        m = H_DAY.search(s[:5000])
        if not m:
            continue
        try:
            day = datetime.strptime(m.group(1).title(), "%B %d, %Y").date().isoformat()
        except ValueError:
            continue
        labels = list(H_LABEL.finditer(s))
        prev_end = 0
        i = 0
        while i < len(labels):
            if labels[i].group(1) != "AYES":
                i += 1
                continue
            j = i + 1
            while j < len(labels) and labels[j].group(1) != "AYES":
                j += 1
            group, printed = {}, {}
            for k in range(i, j):
                lab = labels[k]
                code = dict((b, a) for a, b in H_GROUPS)[lab.group(1)]
                end = labels[k + 1].start() if k + 1 < j else lab.end()
                group[code] = _house_names(s[lab.end():end]) if code != "V" else []
                printed[code] = int(lab.group(2))
            window = s[prev_end:labels[i].start()]
            prev_end = labels[j - 1].end()
            lead = re.sub(r"\s+", " ", window[-700:])
            if re.search(r"third time and (?:finally )?passed|truly agreed to and finally passed", lead[-400:], re.I):
                kind = "pass"
            elif re.search(r"conference committee report", lead[-400:], re.I):
                kind = "ccr"
            elif re.search(r"override|notwithstanding the objections", lead[-400:], re.I):
                kind = "override"
            elif re.search(r"\bconcur\b|adopt S[A-Z]*S\b|adopt SA\b", lead[-400:], re.I):
                kind = "concur"
            else:
                kind = "other"
            refs = list(REF.finditer(window))
            bills = set()
            if refs:
                r = refs[-1]
                bills = {f"{re.sub(r's$', '', r.group(1))}{n}" for n in re.findall(r"\d+", r.group(2))}
            # Names that add up to the printed totals, or the roll call isn't used.
            ok = all(len(group.get(c, [])) == printed.get(c, 0) for c in "YNPEA" if c in printed)
            out.append({"date": day, "kind": kind, "bills": bills, "ok": ok, "printed": printed,
                        **{c: group.get(c, []) for c in "YNPAE"}})
            i = j
    _CACHE[key] = out
    return out


C_REPORT = re.compile(r"Mr\.\s+Speaker:\s+Your\s+((?:Special\s+|Joint\s+|Interim\s+)?Committee\s+on\s+[^,]+?),\s+to\s+which\s+(?:was|were)\s+"
                      r"(?:referred|recommitted|re-referred)\s+([^:]+?),\s+begs\s+leave\s+to\s+report\s+([^:]+?)\s+by\s+the\s+"
                      r"following\s+vote:", re.S)
C_GROUP = re.compile(r"\b(Ayes|Noes|Present|Absent with leave|Absent|Vacancies)\s*\((\d+)\)(?::\s*)?")
C_CODES = {"Ayes": "Y", "Noes": "N", "Present": "P", "Absent with leave": "E", "Absent": "A", "Vacancies": "V"}


def _comm_names(chunk):
    """"Casteel, Mansur, Smith (46), Van Schoiack and Woods" -> ["Casteel", "Mansur", "Smith 46", "Van Schoiack", "Woods"]."""
    chunk = re.sub(r"\s+", " ", chunk).strip().rstrip(".")
    out = []
    for n in re.split(r",\s*|\s+and\s+", chunk):
        n = re.sub(r"\s*\((\d{1,3})\)$", r" \1", n.strip())
        if n:
            out.append(n)
    return out


def house_committee_reports(session):
    """Every committee report with its vote in the year's House Journal (2026-11-22): "Mr. Speaker: Your Committee on
    Commerce, to which was referred HB 1664, HB 1610, HB 1645 and HB 2182, begs leave to report it has examined the same
    and recommends that it Do Pass with House Committee Substitute by the following vote: / Ayes (6): Casteel, ... /
    Noes (1): Kimble / Absent (3): Butz, Gragg and Peters" -> [{date, committee, bills, printed, ok, Y, N, P, A, E}];
    "ok" when every group's names add up to its printed count."""
    key = (session, "creports")
    if key in _CACHE:
        return _CACHE[key]
    out = []
    d = os.path.join(folder(session), "journals", "house")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            s = gzip.open(os.path.join(d, f), "rt", encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        s = s.replace("’", "'").replace("\f", "\n")
        m = H_DAY.search(s[:5000])
        if not m:
            continue
        try:
            day = datetime.strptime(m.group(1).title(), "%B %d, %Y").date().isoformat()
        except ValueError:
            continue
        # Page headers ("976 Journal of the House", "Twenty-seventh Day–Wednesday, February 25, 2026 977") out.
        s = "\n".join(ln for ln in s.split("\n") if not re.search(r"Journal of the House\s*$|^\s*\d+\s+Journal of the House|"
                                                                  r"Day\s*[–—-]\s*\w+day,\s+\w+ \d+, \d{4}\s+\d*\s*$", ln))
        reps = list(C_REPORT.finditer(s))
        for i, r in enumerate(reps):
            end = reps[i + 1].start() if i + 1 < len(reps) else len(s)
            body = s[r.end():end]
            # The groups run to the first line that isn't one or a continuation (the next committee's heading, a section).
            # (Or a note under them, "*The following ex officio member was present: Perkins": read as part of the last
            # name, "Pouche *The following ...", until 2026-12-03.)
            stop = re.search(r"\n\s*\n\s*\n|\n\s*(?:Committee on|Special Committee|Joint Committee)[^\n]*reporting|"
                             r"\s*\*?The following ex officio|"
                             r"\n\s{3,}[A-Z][A-Z ,'&-]{6,}\n", body)
            body = body[:stop.start()] if stop else body[:3000]
            groups = list(C_GROUP.finditer(body))
            if not groups or groups[0].group(1) != "Ayes" or body[:groups[0].start()].strip():
                continue
            names, printed = {}, {}
            for k, g in enumerate(groups):
                code = C_CODES[g.group(1)]
                chunk = body[g.end():groups[k + 1].start() if k + 1 < len(groups) else len(body)]
                names[code] = _comm_names(chunk) if code != "V" else []
                printed[code] = int(g.group(2))
            bills = set()
            for ref in REF.finditer(r.group(2)):
                bills |= {f"{re.sub(r's$', '', ref.group(1))}{n}" for n in re.findall(r"\d+", ref.group(2))}
            ok = all(len(names.get(c, [])) == printed[c] for c in printed if c != "V")
            out.append({"date": day, "committee": re.sub(r"\s+", " ", r.group(1)), "bills": bills, "printed": printed,
                        "ok": ok, "fail": bool(re.search(r"Do Not Pass", r.group(3), re.I)),
                        **{c: names.get(c, []) for c in "YNPAE"}})
    _CACHE[key] = out
    return out


def find_committee_report(session, key, day, used, tally, committee):
    """The House Journal's report of that committee on that bill within three days, with the export's tally (ayes, noes,
    present) and names that add up; a report already used isn't used again."""
    best = None
    for i, r in enumerate(house_committee_reports(session)):
        if ("C", i) in used or not r["ok"] or key not in r["bills"]:
            continue
        try:
            gap = abs((date.fromisoformat(r["date"]) - date.fromisoformat(day)).days)
        except ValueError:
            continue
        if gap > 3 or tally is None or (r["printed"].get("Y", 0), r["printed"].get("N", 0)) != tuple(tally[:2]):
            continue
        if len(tally) > 2 and r["printed"].get("P", 0) != tally[2]:
            continue
        same = norm(committee or "") and norm(committee or "") in norm(r["committee"])
        rank = (not same, gap)
        if best is None or rank < best[0]:
            best = (rank, i, r)
    if best:
        used.add(("C", best[1]))
        return best[2]
    return None


def committee_listed(session, r):
    """A House committee report's members who didn't vote yes, as [[seat, code]] (present ones "B": abstained)."""
    return [[house_seat(session, n), {"P": "B"}.get(c, c)] for c in ("N", "P", "E", "A") for n in r[c]]


S_COLS = (("YES", "Y"), ("NO", "N"), ("ABSENT", "A"), ("ABSTAIN", "B"), ("PRESENT", "B"))


def senate_vote_report(text):
    """One Senate committee "Bill Votes" report (fetch.py's senate/committee_votes/<voteId>.txt) -> {committee, bill, date,
    motion, Y, N, A, B (names)} from its first grid (the vote to pass the bill out; a second grid is the consent
    vote), or None when the grid can't be read: every member's row must have exactly one X, under a column's heading."""
    lines = (text or "").replace("\f", "\n").split("\n")
    nonblank = [ln for ln in lines if ln.strip()]
    if not nonblank:
        return None
    committee = nonblank[0].strip()
    t = "\n".join(lines)
    b = re.search(r"BILL NO:\s+(SB|HB|SJR|HJR)\s+(\d+)", t)
    d = re.search(r"\(Executive Session\)\s+(\d{1,2})/(\d{1,2})/(\d{4})", t)
    if not b or not d:
        return None
    head = next((i for i, ln in enumerate(lines) if re.match(r"\s*NAME\s+YES\s+NO\s+ABSENT\s+ABSTAIN\s+PRESENT\s*$", ln)), None)
    if head is None:
        return None
    motion = " ".join(ln.strip() for ln in lines[t[:d.end()].count("\n") + 1:head] if ln.strip())
    cols = [(m.start() + len(m.group(0)) / 2, code) for name, code in S_COLS
            for m in [re.search(rf"\b{name}\b", lines[head])]]
    out = {"committee": committee, "bill": b.group(1) + b.group(2), "date": f"{d.group(3)}-{int(d.group(1)):02d}-{int(d.group(2)):02d}",
           "motion": motion, "Y": [], "N": [], "A": [], "B": []}
    for ln in lines[head + 1:]:
        if not ln.strip():
            continue
        m = re.match(r"\s*(\S.*?)(\s{2,}.*)?$", ln)
        rest = m.group(2) or ""
        xs = [m.start(2) + x.start() for x in re.finditer(r"\bX\b", rest)] if m.group(2) else []
        if not xs:
            break  # the grid ends (a label for the next grid, the comments)
        if len(xs) != 1 or re.sub(r"\bX\b", "", rest).strip():
            return None
        code = min(cols, key=lambda c: abs(c[0] - xs[0]))[1]
        out[code].append(m.group(1).strip())
    if not out["Y"] and not out["N"]:
        return None
    return out


def senate_committee_votes(session):
    """Every Senate committee vote report read for the year, by bill: {"SB869": [report, ...]}."""
    session = int(session)  # (an extraordinary session's reports are among its year's)
    key = (session, "scvotes")
    if key not in _CACHE:
        out = defaultdict(list)
        d = os.path.join(folder(session), "senate", "committee_votes")
        for f in sorted(os.listdir(d), key=lambda x: int(re.sub(r"\D", "", x) or 0)) if os.path.isdir(d) else []:
            try:
                r = senate_vote_report(open(os.path.join(d, f), encoding="utf-8", errors="replace").read())
            except OSError:
                continue
            if r:
                r["id"] = f
                out[r["bill"]].append(r)
        _CACHE[key] = dict(out)
    return _CACHE[key]


def find_house_roll(session, key, day, used, tally):
    """The House Journal's roll call that day on that bill with the House export's tally (ayes, noes), names whole."""
    for i, r in enumerate(house_rolls(session)):
        if ("H", i) in used or r["date"] != day or key not in r["bills"] or r["kind"] == "other" or not r["ok"]:
            continue
        if tally and (r["printed"].get("Y"), r["printed"].get("N")) != (tally[0], tally[1]):
            continue
        used.add(("H", i))
        return r
    return None


# ---- Wording ----

def comm_name(c):
    """"Commerce, Consumer Protection, Energy & the Environment Committee" -> "Commerce, Consumer Protection, Energy and the
    Environment"; "Rules, Joint Rules, Resolutions & Ethics" -> "Rules, Joint Rules, Resolutions and Ethics"."""
    c = re.sub(r"\s+", " ", (c or "").strip())
    c = re.sub(r"\s*\((?:H|S)\)$", "", c)
    c = re.sub(r"\s+Committee$", "", c)
    c = re.sub(r"\s*\((?:[A-Z][\w'’ .-]*)\)$", "", c)
    c = re.sub(r"\s+w/SCS$", "", c)
    c = c.replace(" & ", " and ")
    return c.strip(" .-")


GATE_COMMS = re.compile(r"^(?:Rules - |Rules, Joint Rules|Fiscal Review$|Fiscal Oversight$)")


def title_of(desc, const):
    t = re.sub(r"\s+", " ", desc or "").strip().rstrip(".")
    if const:
        t = re.sub(r"^Proposes (?:a )?constitutional amendments? (?:relating to |to |that |establishing |modifying )?", "", t, flags=re.I)
        t = re.sub(r"^Amends the Constitution to ", "", t, flags=re.I)
        return f"Constitutional amendment: {t[:1].lower() + t[1:] if t[:2] != t[:2].upper() else t}"
    return t[:1].upper() + t[1:]


def sentence_case(s):
    s = (s or "").strip()
    return s[:1] + s[1:].lower() if s.isupper() else s


# ---- One bill's steps, from either source ----

class Walk:
    """Follows a bill through both houses, collecting steps (date, house or "G", wording, kind) and what they decide."""

    def __init__(self, session, key):
        self.session, self.key = session, key
        self.origin = "H" if key.startswith("H") else "S"
        self.where = self.origin
        self.place = "desk"
        self.comm = {"S": None, "H": None}
        self.first_comm = {"S": None, "H": None}
        self.refs = []
        self.steps = []
        self.passed, self.changed = set(), set()
        self.reported = set()
        self.voted, self.pending = set(), {}
        self.tafp = self.sent = self.law = self.vetoed = self.items = self.nosign = self.to_sos = self.overridden = False
        self.combined = ""
        self.withdrawn = False
        self.fvotes, self.cvotes = [], []
        self.used = set()

    def add(self, d, h, wording, kind):
        self.steps.append((d, h, wording, kind))

    def floor_vote(self, d, h, tally, roll=None):
        if h == "H" and tally:
            hr = find_house_roll(self.session, self.key, d, self.used, tally)
            STATS["house votes"] += 1
            if hr:
                STATS["house matched"] += 1
                seats = {c: [house_seat(self.session, n) for n in hr[c]] for c in "YNPAE"}
                STATS["house names"] += sum(len(v) for v in seats.values())
                STATS["house unmatched names"] += sum(1 for v in seats.values() for m in v if "?" in m)
                self.fvotes.append([h, "F", None, d, len(seats["Y"]), len(seats["N"]),
                                    [[m, "A" if c == "P" else c] for c in ("N", "P", "E", "A") for m in seats[c]]])
                return
        if roll:
            seats = {c: [x for n in roll.get(c, []) for x in senate_seats(self.session, n)] for c in "YNAEP"}
            listed = [[m, "A" if c == "P" else c] for c in ("N", "P", "A", "E") for m in seats[c]]
            STATS["names"] += sum(len(v) for v in seats.values())
            STATS["unmatched names"] += sum(1 for v in seats.values() for m in v if "?" in m)
            self.fvotes.append([h, "F", None, d, len(seats["Y"]), len(seats["N"]), listed])
        elif tally:
            self.fvotes.append([h, "F", None, d, tally[0], tally[1], []])

    def referral(self, d, h, c, how="ref"):
        c = comm_name(c)
        self.where = h
        self.comm[h] = c
        self.place = "committee"
        self.refs.append((h, c))
        self.pending.pop(h, None)
        if not GATE_COMMS.match(c) and self.first_comm[h] is None:
            self.first_comm[h] = c
        if how == "ref":
            self.add(d, h, f"REFERRED TO {c.upper()}", "ref")
        else:
            self.add(d, h, f"Sent back to committee: the {c} Committee", "recommitted")

    def vote_do_pass(self, d, h, sub=False, consent=False):
        """A committee's vote to report the bill ("Voted Do Pass (H)", "SCS Voted Do Pass S Education Committee"): a
        step of its own on the vote's day, and a committee approval (commFate, firstComms), whether or not the report
        follows ("Reported Do Pass", days later, or never: about 160 Senate and 50-250 House votes a year weren't
        reported, and until 2026-12-02 their bills showed no committee action at all). The bill stays in committee until
        it's reported. A report that follows adds its tally to this line (report())."""
        c = self.comm.get(h)
        self.voted.add(h)
        self.add(d, h, self.do_pass_line(c, sub, consent), "voted")
        self.pending[h] = (len(self.steps) - 1, c, d)

    @staticmethod
    def do_pass_line(c, sub, consent, tally=None):
        what = " (with a committee substitute)" if sub else ""
        to = " for the consent calendar" if consent else ""
        return f"The {c + ' ' if c else ''}Committee voted do pass{what}{to}" + (f", {tally[0]}-{tally[1]}" if tally else "")

    def report(self, d, h, sub, consent, tally=None):
        c = self.comm.get(h)
        self.reported.add(h)
        self.place = "floor"
        pend = self.pending.pop(h, None)
        vday = d
        self.add(d, h, "REPORTED", "reported")
        if pend and pend[1] == c:
            # The vote's own line (vote_do_pass()) takes the report's tally; the vote is dated the day it was taken.
            i, _, vday = pend
            self.steps[i] = self.steps[i][:2] + (self.do_pass_line(c, sub, consent, tally),) + self.steps[i][3:]
        else:
            self.add(d, h, self.do_pass_line(c, sub, consent, tally), "report")
        if tally and c:
            self.cvotes.append([h, "C", c, vday, tally[0], tally[1], self.committee_roll(d, h, tally, c)])
        elif h == "S" and not tally:
            self.senate_committee_vote(d, c)
        self.comm[h] = None

    def commfail(self, d, h, tally=None):
        c = self.comm.get(h)
        self.add(d, h, f"The {c + ' ' if c else ''}Committee voted it down" + (f", {tally[0]}-{tally[1]}" if tally else ""), "commfail")
        if tally and c:
            self.cvotes.append([h, "C", c, d, tally[0], tally[1], self.committee_roll(d, h, tally, c)])
        elif h == "S" and not tally:
            self.senate_committee_vote(d, c, failed=True)

    def senate_committee_vote(self, d, c, failed=False):
        """A Senate committee's vote on the bill, member by member, from its "Bill Votes" report (the Senate's histories
        and the House's exports give no tallies for them): the latest report of this committee on this bill from the two
        weeks up to the history's line, not used before. Added as a kind "C" vote on the report's own day, yeas left out."""
        best = None
        for r in senate_committee_votes(self.session).get(self.key, []):
            if ("SC", r["id"]) in self.used or (c and norm(c) != norm(comm_name(r["committee"]))):
                continue
            try:
                gap = (date.fromisoformat(d) - date.fromisoformat(r["date"])).days
            except ValueError:
                continue
            if 0 <= gap <= 14 and (len(r["Y"]) > len(r["N"])) != failed and (best is None or r["date"] > best["date"]):
                best = r
        STATS["senate committee lookups"] += 1
        if not best:
            return
        self.used.add(("SC", best["id"]))
        STATS["senate committee matched"] += 1
        listed = [[senate_seat(self.session, n), code] for code in ("N", "A", "B") for n in best[code]]
        STATS["senate committee unmatched names"] += sum("?" in m for m, _ in listed)
        self.cvotes.append(["S", "C", c or comm_name(best["committee"]), best["date"], len(best["Y"]), len(best["N"]), listed])

    def committee_roll(self, d, h, tally, c):
        """The House committee's vote by member from the House Journal's report, when one matches (else [])."""
        if h != "H":
            return []
        STATS["house committee votes"] += 1
        r = find_committee_report(self.session, self.key, d, self.used, tally, c)
        if not r:
            return []
        STATS["house committee matched"] += 1
        listed = committee_listed(self.session, r)
        STATS["house committee unmatched names"] += sum("?" in m for m, _ in listed)
        return listed

    def passage(self, d, h, tally=None, amended=False, conference=False):
        self.where = h
        roll = find_roll(self.session, self.key, d, self.used, ("pass",)) if h == "S" else None
        if h == "S":
            STATS["senate passages"] += 1
            STATS["matched"] += bool(roll)
        if roll:
            tally = tuple(sum(len(senate_seats(self.session, n)) for n in roll[c]) for c in "YN") + (0,)
        y_n = f", {tally[0]}-{tally[1]}" if tally else ""
        if h in self.passed and (h == self.origin and OTHER[h] in self.passed or conference):
            self.add(d, h, f"The {HOUSE[h]} passed it again{y_n}" + (" (as the conference committee proposed)" if conference
                                                                     else " (with the other house's changes)"), "final")
        else:
            self.passed.add(h)
            if h != self.origin and amended:
                self.changed.add(h)
            self.add(d, h, f"PASSED {HOUSE[h].upper()}", "pass")
            if tally:
                self.add(d, h, f"The {HOUSE[h]} vote: {tally[0]}-{tally[1]}" + (" (as amended)" if amended else ""), "tally")
        self.floor_vote(d, h, tally, roll)
        if h == self.origin:
            self.place = "desk"

    def defeat(self, d, h, tally=None):
        self.add(d, h, f"The {HOUSE[h]} voted it down" + (f", {tally[0]}-{tally[1]}" if tally else ""), "defeat")
        if tally:
            self.fvotes.append([h, "F", None, d, tally[0], tally[1], []])

    def reconsider(self, d, h):
        prior = [s for s in self.steps if s[1] == h and s[3] in ("pass", "defeat", "final")]
        if prior and prior[-1][3] in ("pass",):
            self.passed.discard(h)
            self.changed.discard(h)
        self.add(d, h, f"The {HOUSE[h]} voted to reconsider its vote", "reconsider")

    def received(self, d, h, wording=None):
        self.where = h
        self.place = "desk"
        self.add(d, h, wording or f"Received in the {HOUSE[h]}", "received")

    def tafp_step(self, d, tally=None):
        self.tafp = True
        self.add(d, self.where, "Truly agreed to and finally passed: passed both houses", "tafp")

    def governor(self, d, line):
        l = line.lower()
        if l.startswith("delivered to governor"):
            if not self.const:
                self.sent = True
            self.add(d, "G", "DELIVERED TO GOVERNOR", "sent")
        elif re.match(r"(?:approved|signed) by governor", l):
            self.law = True
            self.add(d, "G", "Signed by the governor", "signed")
        elif l.startswith("vetoed in part"):
            self.law = self.items = True
            self.add(d, "G", "Signed by the governor, with items vetoed (a line-item veto)", "itemveto")
        elif re.match(r"vetoed(?: by governor)?\b", l):
            self.vetoed = True
            self.add(d, "G", "VETOED", "vetoed")
        elif "governor took no action" in l:
            self.law = self.nosign = True
            self.add(d, "G", "Became law without the governor's signature", "nosign")
        elif l.startswith("letter of approval"):
            self.add(d, "G", "The governor sent a letter of approval", "other")
        elif l.startswith("delivered to secretary of state"):
            self.to_sos = True
            if self.const:
                self.add(d, "G", "Sent to the Secretary of State, for the voters", "sos")
            else:
                self.add(d, "G", "Delivered to the Secretary of State", "sosroutine")
        elif "article iv, section 27" in l:
            self.add(d, "G", "The governor restricted spending under it (Article IV, Section 27)", "other")
        else:
            self.add(d, "G", line, "other")

    @property
    def const(self):
        return "JR" in self.key


SUB = re.compile(r"^(?:(?:H|S)CS(?:#\d+)?|HS|SS(?:#\d+)?)\s+", re.I)


def walk_house_xml(w, actions):
    """The House export's actions (both houses) -> steps."""
    for d, seq, t, comments, tally in actions:
        tag = re.search(r"\((H|S|G)\)\s*$", t)
        h = tag.group(1) if tag else w.where
        base = re.sub(r"\s*\((?:H|S|G)\)\s*$", "", t).strip()
        bl = base.lower()
        if h == "G" or re.match(r"(?:delivered to governor|message received from the governor|letter of approval|governor took no action)", bl):
            w.governor(d, base)
            continue
        if re.match(r"prefiled", bl):
            w.add(d, "H", "Prefiled", "prefile")
            continue
        if re.match(r"(?:introduced and )?read first time", bl):
            if h == w.origin and not any(s[3] == "intro" for s in w.steps):
                w.where = h
                w.add(d, h, f"Introduced in the {HOUSE[h]}", "intro")
            elif h != w.where:
                w.received(d, h)
            continue
        m = re.match(r"reported to the (senate|house) and first read", bl)
        if m:
            if not (w.steps and w.steps[-1][3] == "received" and w.steps[-1][1] == m.group(1)[0].upper()):
                w.received(d, m.group(1)[0].upper())
            continue
        if re.match(r"delivered to the senate", bl):
            if not any(s[3] == "received" and s[1] == "S" for s in w.steps[-6:]):
                w.received(d, "S")
            continue
        if re.match(r"reported to the house with", bl):
            w.received(d, "H", f"Returned to the House with the Senate's changes ({comments})" if comments else
                       "Returned to the House with the Senate's changes")
            continue
        m = re.match(r"(?:second read and referred|referred|re-referred to committee|re-committed to committee|committed to):\s*(.+)$", base, re.I)
        if m:
            w.referral(d, h, m.group(1), "ref" if re.match(r"(?:second read|referred)", bl) else "back")
            continue
        if re.match(r"(?:voted to )?return(?:ed)? to (?:the )?committee of origin", bl):
            c = w.first_comm.get(h)
            if c:
                w.referral(d, h, c, "back")
            continue
        if re.match(r"(?:public hearing (?:completed|held|continued))", bl):
            w.add(d, h, f"Public hearing held{' by the ' + w.comm[h] + ' Committee' if w.comm.get(h) else ''}", "hearing")
            continue
        if re.match(r"public hearing scheduled|executive session|house message|senate message|taken up|title of bill|laid over"
                    r"|action postponed|read second time|signed by (?:house speaker|president pro tem)|bill reconsidered$|see comments"
                    r"|placed on informal calendar|motion adopted|motion to adopt withdrawn|conferee removed", bl) and not re.match(r"taken up for third", bl):
            if bl.startswith("signed by"):
                w.add(d, h, "Signed by the Speaker" if "speaker" in bl else "Signed by the President Pro Tem", "enrolled")
            elif re.match(r"placed on informal calendar", bl):
                w.add(d, h, "Placed on the informal calendar" + (f" ({comments})" if comments else ""), "calendar")
            elif re.match(r"bill reconsidered", bl):
                w.reconsider(d, h)
            continue
        if re.match(r"taken up for third", bl):
            continue
        m = re.match(r"((?:(?:H|S)CS(?:#\d+)?|HS) )?voted do pass(.*)$", base, re.I)
        if m:
            g2 = (m.group(2) or "").lower()
            w.vote_do_pass(d, h, bool(m.group(1)), "consent" in g2 and "not consent" not in g2)
            continue
        if re.search(r"voted do pass", bl):
            continue
        m = re.match(r"((?:(?:H|S)CS(?:#\d+)?|HS) )?reported do pass(.*)$", base, re.I)
        if m:
            w.report(d, h, bool(m.group(1)), "consent" in (m.group(2) or "").lower() and "not consent" not in (m.group(2) or "").lower(), tally)
            continue
        if re.search(r"reported do not pass|voted do not pass|motion to do pass failed", bl):
            w.commfail(d, h, tally)
            continue
        if re.match(r"placed (?:back )?on (?:the )?(?:informal|formal)? ?.*calendar|dropped from calendar|objection filed", bl):
            w.place = "floor" if w.place != "committee" else w.place
            w.add(d, h, base[:1] + base[1:].lower() if base.isupper() else base, "calendar")
            continue
        m = re.match(r"((?:(?:H|S)CS(?:#\d+)?|HS|SS(?:#\d+)?)) (adopted|offered|withdrawn|defeated)", base, re.I)
        if m:
            if m.group(2).lower() == "adopted" and h != w.origin:
                w.changed.add(h)
            w.add(d, h, f"{m.group(1)} {m.group(2).lower()}" + (f" ({comments})" if comments else ""), "amend")
            continue
        if re.match(r"perfection defeated", bl):
            w.defeat(d, h, tally)
            continue
        if re.match(r"(?:re-)?perfected", bl):
            w.place = "floor"
            w.add(d, h, "Perfected" + (" with amendments" if "amend" in bl else " by consent" if "consent" in bl else "")
                  + " (approved on the first floor vote; a final vote follows)", "perfected")
            continue
        if re.match(r"third read and passed", bl):
            w.passage(d, h, tally, amended="amend" in bl)
            continue
        if re.match(r"third read and defeated", bl):
            w.defeat(d, h, tally)
            continue
        if re.match(r"motion to reconsider adopted", bl):
            w.reconsider(d, h)
            continue
        if re.match(r"house adopts conference committee report|senate adopts conference committee report", bl):
            hh = "H" if bl.startswith("house") else "S"
            w.add(d, hh, f"The {HOUSE[hh]} adopted the conference committee's report" + (f", {tally[0]}-{tally[1]}" if tally else ""), "ccr")
            roll = find_roll(w.session, w.key, d, w.used, ("ccr",)) if hh == "S" else None
            continue
        if re.match(r"house adopts$|house concurs|senate concurs", bl):
            hh = "H" if bl.startswith("house") else "S"
            w.add(d, hh, f"The {HOUSE[hh]} agreed to the {HOUSE[OTHER[hh]]}'s changes" + (f" ({comments})" if comments else ""), "concur")
            if tally:
                w.passage(d, hh, tally)
            continue
        if re.match(r"house refuses to adopt|senate refuses|house refuses|senate grants|house grants", bl):
            hh = "S" if bl.startswith("senate") else "H"
            if re.match(r"house refuses to adopt", bl):
                words = "refused to adopt the Senate's changes and asked for a conference"
            elif re.match(r"senate refuses to recede", bl):
                words = "refused to drop its changes and agreed to a conference"
            elif "refuses" in bl:
                words = "refused the other house's position"
            else:
                words = "agreed to a conference"
            w.add(d, hh, f"The {HOUSE[hh]} {words}", "noconcur" if "refuses to adopt" in bl else "conf")
            continue
        if re.search(r"conference committee|conferees", bl):
            if re.search(r"appointed", bl):
                w.add(d, h, f"{HOUSE[h]} conferees appointed", "conf")
            elif re.search(r"exceed", bl):
                w.add(d, h, f"The {HOUSE[h]}'s conferees allowed to go beyond the differences", "conf")
            # distributing and submitting the report aren't news
            continue
        if re.match(r"truly agreed to and finally passed", bl):
            # The final vote: in the house that passed it last (its tally repeats the passage or concurrence vote).
            last = [s for s in w.steps if s[3] in ("pass", "final", "concur", "ccr") and s[0] == d]
            if tally and not last:
                w.passage(d, w.where, tally, conference=any(s[3] == "ccr" for s in w.steps))
            elif tally and any(s[3] == "ccr" for s in last) and not any(s[3] in ("pass", "final") for s in last):
                w.passage(d, last[-1][1], tally, conference=True)
            # (A "House Adopts" with no tally of its own, the roll call on this line, unless that house voted again since:
            # HB 1696 of 2026's 139-3 was in no vote, History or line, the Senate's passage that morning counted as one.)
            elif tally and (conc := [s for s in last if s[3] == "concur"]) and \
                    not any(s[3] in ("pass", "final", "ccr") and s[1] == conc[-1][1] for s in last[last.index(conc[-1]):]):
                w.passage(d, conc[-1][1], tally)
                if w.fvotes and w.fvotes[-1][0] == conc[-1][1] and w.fvotes[-1][3] == d and len(w.fvotes[-1]) == 7:
                    w.fvotes[-1] += ["", f"Agreed to the {HOUSE[OTHER[conc[-1][1]]]}'s changes"]  # (tracker.html's voteDid())
            w.tafp_step(d, tally)
            continue
        if re.search(r"failed to pass over veto", bl):
            w.add(d, h, f"The {HOUSE[h]} voted on overriding the veto: it failed" + (f", {tally[0]}-{tally[1]}" if tally else ""), "overridefail")
            continue
        if re.search(r"passed over veto|veto overridden", bl):
            w.add(d, h, f"The {HOUSE[h]} voted to override the veto" + (f", {tally[0]}-{tally[1]}" if tally else ""), "overridevote")
            if sum(1 for s in w.steps if s[3] == "overridevote") >= 2:
                w.overridden = True
            continue
        if re.match(r"withdrawn", bl):
            w.withdrawn = True
            w.add(d, h, "Withdrawn by its sponsor", "withdrawn")
            continue
        if re.match(r"emergency clause", bl):
            w.add(d, h, base + (f", {tally[0]}-{tally[1]}" if tally else ""), "other")
            continue
        w.add(d, h, base + (f" ({comments})" if comments and len(comments) < 80 else ""), "other")


def house_of(line, default):
    m = re.search(r"(?:^|\s)(S|H)(?=\s|$)", line)
    return m.group(1) if m else default


def walk_senate_page(w, actions, house_tallies):
    """The Senate page's actions (both houses, no tallies) -> steps. house_tallies: the House's floor tallies for the
    bill by day, from its SenateActList."""
    for d, t, journal in actions:
        tl = t.lower()
        h = house_of(t, w.where)
        if re.match(r"(?:delivered to governor|signed by governor|letter of approval|governor took no action|delivered to secretary of state|vetoed)", tl):
            w.governor(d, t)
            continue
        if tl == "prefiled":
            w.add(d, "S", "Prefiled", "prefile")
            continue
        if re.match(r"s first read", tl):
            w.where = "S"
            w.add(d, "S", "Introduced in the Senate", "intro")
            continue
        if re.match(r"h first read", tl):
            w.received(d, "H")
            continue
        if re.match(r"(?:h|s) second read$", tl):
            continue
        m = re.match(r"(?:second read and referred|(?:hcs(?:#\d+)? )?referred|re-referred|committed to) (S|H) (.+)$", t, re.I)
        if m:
            w.referral(d, m.group(1).upper(), m.group(2), "back" if re.match(r"re-|committed", tl) else "ref")
            continue
        m = re.match(r"returned to (?:the )?committee of origin(?: - (?:H |S )?(.+))?", t, re.I)
        if m or re.match(r"voted to return to (?:the )?committee of origin", tl):
            c = (m.group(1) if m and m.group(1) else None) or w.first_comm.get(h)
            if c and not re.match(r"\(", c):
                w.referral(d, h, c, "back")
            continue
        if re.match(r"hearing conducted", tl):
            w.add(d, h, f"Public hearing held{' by the ' + w.comm[h] + ' Committee' if w.comm.get(h) else ''}", "hearing")
            continue
        if re.match(r"hearing (?:cancelled|scheduled)|executive session|(?:h|s) distributes|.*\bdistributes cc|informal calendar|formal calendar"
                    r"|reported truly|reported duly enrolled|in conference$|message received|requests to recede|h calendar|updated fiscal note"
                    r"|s bills with h amendments|h informal calendar", tl):
            if re.search(r"calendar", tl) and w.place != "committee":
                w.place = "floor"
            if re.match(r"updated fiscal note", tl):
                w.place = "floor"
                w.comm[h] = None
            continue
        if re.match(r"bill placed on (?:h )?(?:informal|formal) calendar|bill placed on h formal", tl):
            w.place = "floor" if w.place != "committee" else w.place
            w.add(d, h, "Placed on the informal calendar" if "informal" in tl else "Placed on the calendar", "calendar")
            continue
        if re.match(r"(?:(?:h|s)cs(?:#\d+)? )?voted do pass", tl):
            m = re.match(r"(?:(?:h|s)cs(?:#\d+)? )?voted do pass (S|H) (.+?)(?: \([\w.]+\))?$", t, re.I)
            hh = m.group(1).upper() if m else h
            w.vote_do_pass(d, hh, bool(re.match(r"(?:h|s)cs", tl)), "consent" in tl)
            if hh == "S":
                # The committee's own vote, member by member, from its "Bill Votes" report (the report line follows).
                w.senate_committee_vote(d, comm_name(m.group(2)) if m else w.comm.get("S"))
            continue
        m = re.match(r"(SCS )?reported from (S|H) (.+?)(?: w/SCS)?(?: - Consent)?$", t, re.I)
        if m:
            w.report(d, m.group(2).upper(), "w/SCS" in t or bool(m.group(1)), "consent" in tl)
            continue
        m = re.match(r"((?:hcs|hs)(?:#\d+)? )?reported do pass(?:-placed on .*consent calendar)?(?: - consent)? (S|H) (.+?)(?: - Consent)?$", t, re.I)
        if m:
            tally = house_tallies.get((d, "report"))
            w.report(d, m.group(2).upper(), bool(m.group(1)), "consent" in tl, tally)
            continue
        if re.match(r"reported do pass", tl):
            w.report(d, h, False, "consent" in tl)
            continue
        if re.match(r"motion to pass bill as consent taken by .* - consent vote adopted", tl):
            mm = re.search(r"taken by (S|H) ", t)
            w.report(d, mm.group(1) if mm else h, False, True)
            continue
        if re.match(r"voted do not pass|motion to vote bill (?:do pass|as consent) failed", tl):
            mm = re.search(r"\b(S|H) ", t[10:])
            w.commfail(d, mm.group(1) if mm else h)
            continue
        if re.match(r"(?:re-)?perfected", tl):
            w.place = "floor"
            w.add(d, "S" if w.where == "S" else w.where, "Perfected" + (" with amendments" if "amended" in tl else "")
                  + " (approved on the first floor vote; a final vote follows)", "perfected")
            continue
        m = re.match(r"(ccs )?(S|H) third read and passed(.*)$", t, re.I)
        if m:
            hh = m.group(2).upper()
            tally = house_tallies.get((d, "pass")) if hh == "H" else None
            if m.group(1):
                w.passage(d, hh, tally, conference=True)
            else:
                w.passage(d, hh, tally, amended="as amended" in tl or hh in w.changed)
            continue
        if re.match(r"defeated on (?:h )?third reading", tl):
            w.defeat(d, "H" if " h " in f" {tl} " else w.where)
            continue
        if re.match(r"motion to reconsider (?:h |s )?third reading vote", tl):
            mm = re.search(r"\b(S|H) adopted", t)
            if mm or "adopted" in tl:
                w.reconsider(d, mm.group(1) if mm else w.where)
            continue
        m = re.match(r"(hcs|hs|scs|ss)(?:#\d+)?(?: for (?:hcs|scs))?,?(?: as amended,?)? (H|S) adopted", t, re.I)
        if m:
            hh = m.group(2).upper()
            if hh != w.origin:
                w.changed.add(hh)
            w.add(d, hh, f"{t.split(' ' + hh + ' adopted')[0]} adopted", "amend")
            continue
        m = re.match(r"(?:HA|SA) \d+.*? (H|S) (?:offered & )?adopted", t)
        if m:
            if m.group(1) != w.origin:
                w.changed.add(m.group(1))
            continue  # amendments aren't news
        m = re.match(r"(S|H) concurs in (.+)$", t)
        if m:
            hh = m.group(1)
            w.add(d, hh, f"The {HOUSE[hh]} agreed to the {HOUSE[OTHER[hh]]}'s changes", "concur")
            roll = find_roll(w.session, w.key, d, w.used, ("concur", "pass"))
            continue
        m = re.match(r"(S|H) (refuses|recedes|requests|grants|dissolves)(.*)$", t, re.I)
        if m:
            hh = m.group(1).upper()
            words = {"refuses": "refused to agree to the other house's changes" if "concur" in tl else "refused to drop its changes",
                     "recedes": "dropped its changes (receded)", "requests": "asked the other house to recede or meet in conference",
                     "grants": "agreed to a conference", "dissolves": "dissolved the conference committee"}[m.group(2).lower()]
            if m.group(2).lower() == "recedes" and hh != w.origin:
                w.changed.discard(hh)
            w.add(d, hh, f"The {HOUSE[hh]} {words}", "noconcur" if m.group(2).lower() == "refuses" else "conf")
            continue
        if re.match(r"(?:senate|house) conferees (?:re-)?appointed", tl):
            hh = "S" if tl.startswith("senate") else "H"
            w.add(d, hh, f"{HOUSE[hh]} conferees appointed", "conf")
            continue
        m = re.match(r"(S|H) adopt(?:s|ed) CCR", t)
        if m:
            hh = m.group(1)
            w.add(d, hh, f"The {HOUSE[hh]} adopted the conference committee's report", "ccr")
            if hh == "S":
                find_roll(w.session, w.key, d, w.used, ("ccr",))
            continue
        if re.match(r"truly agreed to and finally passed", tl):
            w.tafp_step(d)
            continue
        if re.match(r"signed by (?:senate president pro tem|house speaker)", tl):
            w.add(d, "S" if "senate" in tl else "H", "Signed by the President Pro Tem" if "senate" in tl else "Signed by the Speaker", "enrolled")
            continue
        m = re.match(r"bill combined (?:\()?w/\s*\(?(.+?)\)?\)?(?:\s+[A-Z][\w ,]+Committee)?$", t, re.I)
        if m:
            nums = re.findall(r"\d+", m.group(1))
            typ = "SJR" if "SJR" in m.group(1) else "SB"
            lead = f"{typ}{nums[0]}" if nums else ""
            if lead and lead != w.key:
                w.combined = lead
                w.add(d, h, f"Combined into {num_text(lead)} ({m.group(1).strip('() ')})", "combined")
            else:
                w.add(d, h, f"Combined with other bills ({m.group(1).strip('() ')})", "other")
            continue
        if re.match(r"bill withdrawn", tl):
            w.withdrawn = True
            w.add(d, "S", "Withdrawn by its sponsor", "withdrawn")
            continue
        if re.search(r"\boffered\b|laid on the table|\bwithdrawn\b|point of order|motion to lay|motion to reconsider|\bdefeated\b|removed s consent"
                     r"|conferees allowed|substitute motion|motion to concur|motion to allow|consent vote reconsidered|committee vote reconsidered"
                     r"|laid over|executive session action postponed|taken up", tl):
            if re.search(r"motion to reconsider (?:the )?committee vote|committee vote reconsidered", tl):
                pass
            continue
        w.add(d, h, t, "other")


# ---- One bill ----

def record(session, b, src):
    p = b["key"]
    w = Walk(session, p)
    const = w.const
    if src == "house":
        walk_house_xml(w, b["actions"])
        if b.get("parent") and b["parent"] != p:
            w.combined = b["parent"]
            last = w.steps[-1][0] if w.steps else f"{session}-01-01"
            w.add(last, "H", f"Combined into {num_text(b['parent'])}, which went on in its place", "combined")
    else:
        ht = {}
        for d, t, tally in (senate_acts(session).get(p) or {}).get("actions") or []:
            if not tally:
                continue
            tl = t.lower()
            if re.match(r"third read and passed.*\(h\)", tl) or re.match(r"house adopts", tl):
                ht[(d, "pass")] = tally
            elif re.search(r"reported do pass", tl):
                ht[(d, "report")] = tally
        walk_senate_page(w, b["actions"], ht)

    origin, other = w.origin, OTHER[w.origin]
    steps = w.steps
    passed = set(w.passed)
    both = w.tafp or w.sent or w.law or w.vetoed or (const and w.to_sos)
    law = w.law and not const and (not w.vetoed or w.overridden or w.items)
    if const:
        stage = 3 if both else 2 if passed else None
    elif law:
        stage = 5
    elif w.vetoed:
        stage = 6
    elif w.sent:
        stage = 4
    elif both:
        stage = 3
    elif passed:
        stage = 2
    else:
        stage = None
    if stage is not None and stage >= 3:
        passed = {"S", "H"}
    if stage is None:
        stage = 1 if w.place == "floor" else 0
    # Passed both houses in different versions (2026-11-29, the shared "differ"): the second house adopted its own
    # substitute or amendments ("HCS, as amended, adopted", "SS adopted", "HA 1 ... adopted": `w.changed`) and passed it,
    # and it isn't truly agreed to and finally passed (the first house concurring and passing it again, or both adopting a
    # conference report: stage 3); a house that receded is no longer the one changing it. "differ" is that house; "conf",
    # a conference asked for, granted or appointed since its passage ("S refuses to concur", "H refuses to recede",
    # conferees, a report).
    differ, in_conf = None, False
    if stage == 2 and not const and passed >= {"S", "H"} and len(w.changed) == 1:
        differ = next(iter(w.changed))
        lastp = max(i for i, s_ in enumerate(steps) if s_[1] == differ and s_[3] == "pass")
        in_conf = any(s_[3] in ("noconcur", "conf", "ccr") and "recede" not in s_[2] or "conferees" in s_[2]
                      for s_ in steps[lastp + 1:])

    title = title_of(b["title"] or sentence_case(b.get("short")), const)
    topics = ["const"] if const else []
    for h_, c in w.refs:
        tp = P.COMMITTEE_TOPICS.get(c)
        if tp and tp not in topics:
            topics.append(tp)
    for s in (b.get("subjects") or [])[:6]:
        for tp in P.SUBJECT_TOPICS.get(s.upper(), []):
            if tp not in topics:
                topics.append(tp)
    if not topics or topics == ["const"]:
        topics += [k for k, rx in P.TOPIC_WORDS.items() if rx.search(f"{title} {(b.get('summary') or '')[:300]}") and k not in topics]
    topics = list(dict.fromkeys(t for t in topics if t != "const" or const))

    # Sponsors: the sponsor first, then co-sponsors (House bills).
    spons = [x for x in b["sponsors"] if x[3] == "Sponsor"]
    cosp = [x for x in b["sponsors"] if x[3] == "Co-Sponsor"]
    sponsor, district = (spons[0][0], spons[0][2]) if spons else ("—", 0)
    cos = [x[0] for x in cosp if x[0] != sponsor]
    parties = _PARTIES.setdefault(session, {})
    hm = house_members(session)
    for name, h_, dd, _ in spons[:1] + cosp:
        party = None
        if h_ == "H" and dd in hm and norm(last_name(hm[dd]["name"])) == norm(last_name(name)):
            party = hm[dd]["party"]
        elif h_ == "S":
            m = next((x for x in senators_now() if int(x.get("district") or 0) == dd and norm(last_name(x["name"])) == norm(last_name(name))), None)
            party = m["party"] if m else None
        if party:
            parties[(h_, name)] = "R" if "Republican" in party else "D" if "Democrat" in party else None

    cur = w.where if w.where in ("S", "H") else origin
    if w.combined and stage < 2:
        dsc = f"Combined into {num_text(w.combined)}"
    elif w.withdrawn and stage == 0:
        dsc = "Withdrawn"
    elif stage == 0:
        dsc = f"In {HOUSE[cur]} committee" if w.place == "committee" else "Introduced"
    elif stage == 1:
        dsc = f"On the {HOUSE[cur]} floor"
    else:
        dsc = {2: f"Passed the {HOUSE[origin] if origin in passed else HOUSE[other]}", 3: "Passed both houses",
               4: "On the governor's desk", 5: "Became law", 6: "Vetoed"}[stage]
        if const and stage == 3:
            dsc = "Passed both houses: goes to the voters"
    comm_now = w.comm.get(cur) if w.place == "committee" and stage in (0, 2) else None

    def dates(test, mode="last"):
        ds = sorted({s[0] for s in steps if test(s) and s[0]})
        return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

    action_dates = [s[0] for s in steps if s[0]]
    what = None
    if b.get("summary"):
        st, version = b["summary"], ""
        mv = re.match(r"([A-Z#\d/&, ]*?(?:SBs?|SJRs?|HBs?|HJRs?) [\d, &and]+?)\s*-\s*(?=This|The|Under|Currently|[A-Z])", st)
        if mv:
            version, st = mv.group(1).strip(), st[mv.end():]
        # Lead with what the bill does when the summary opens with current law ("Currently, ... This act ...").
        paras = st.split("\n\n")
        if paras and re.match(r"(?:Currently|Current law|Under current law|Under existing law|Existing law)", paras[0]):
            sents = re.split(r"(?<=[.)])\s+(?=[A-Z])", paras[0])
            does = [x for x in sents if re.match(r"This (?:act|joint resolution)", x)]
            if does:
                paras[0] = " ".join(does + [x for x in sents if x not in does])
            st = "\n\n".join(paras)
        what = {"statement": st, "label": "From the Missouri Senate's summary of the bill's current version"
                + (f" ({version.replace('/', ' ')})." if version else ".")}
    first_ref = w.first_comm.get(origin)
    link = f"https://house.mo.gov/Bill.aspx?bill={p}&year={session}&code={SP.code_of(session, 'R')}" if src == "house" else \
        (senate_list(session).get(p) or {}).get("mainBillUrl") or "https://www.senate.mo.gov/BillTracking/Bills/BillList"
    rec = {
        "nums": [p], "base": [p], "prev": earlier(session, b),
        # The short description ("Gender transition procedures") is the summary line only when it says something the
        # title doesn't ("Missouri national guard" for 'Establishes the "Defend the Guard Act"').
        "title": title, "summary": "" if repeats(sentence_case(b.get("short")), title) else sentence_case(b.get("short")),
        "act": "", "lawCode": "", "law": None, "laws": [],
        "comms": sorted({f"{h_} · {c}" for h_, c in w.refs}), "topics": topics, "places": [],
        "narrow": P.narrow_kind(title),
        "commFate": "passed" if w.reported or w.voted or passed else "none", "mainTopic": topics[0] if topics else "",
        "local": "local" in topics, "senDeleg": False, "asmDeleg": False,
        "budget": bool(re.search(r"\bappropriat", f"{b['title']} {b.get('short')}", re.I)) and not const,
        "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
        "stage": stage, "passedIn": (HOUSE[differ] if differ else HOUSE[origin] if origin in passed else HOUSE[other]) if stage == 2 else None,
        "differ": differ, "conf": in_conf,
        "chapter": None,
        "veto": None, "memo": "", "vetoMemo": None,
        "simText": f"{title} {b['title']} {(b.get('summary') or '')[:600]}",
        "comm": comm_now if stage == 0 else None,
        "first": min(action_dates, default=f"{session}-01-01"),
        "last": max(action_dates, default=f"{session}-01-01"),
        "cosp": len(cos),
        "keyDates": [
            dates(lambda s: s[3] == "reported", "first"),
            dates(lambda s: s[2] == "PASSED SENATE", "all"),
            dates(lambda s: s[2] == "PASSED HOUSE", "all"),
            "",
            dates(lambda s: s[3] == "sent") if stage >= 4 else "",
            dates(lambda s: s[3] in ("signed", "itemveto", "nosign", "overridelaw")) if stage == 5 else "",
            dates(lambda s: s[3] == "vetoed"),
        ],
        "votes": w.fvotes + w.cvotes, "firstComms": [(origin, first_ref, bool(origin in w.reported or origin in w.voted) or origin in passed)] if first_ref else [],
        "vers": [{"p": p, "sponsor": sponsor, "district": district or 0, "cosponsors": cos,
                  "primes": 1, "cosp": len(cos), "statusDesc": dsc, "committee": comm_now,
                  "actions": [[s[0], s[2]] for s in steps], "link": link}],
    }
    if stage == 5 and not rec["keyDates"][5]:
        rec["keyDates"][5] = rec["last"]
    return rec, what


def stub(b):
    """A previous year's appropriation bill filed under this year with only the governor's spending restrictions."""
    return b["actions"] and all(re.match(r"Message Received from the Governor", a[2]) for a in b["actions"])


def bills(session):
    """[(key, source, parsed bill)] for the year: House bills and joint resolutions, then the Senate's."""
    key = (session, "bills")
    if key in _CACHE:
        return _CACHE[key]
    out = []
    hb = os.path.join(folder(session), "house", "bills")
    for f in os.listdir(hb) if os.path.isdir(hb) else []:
        k = f[:-4]
        if not KIND.match(k):
            continue
        b = house_bill(session, k)
        if not b or not b["actions"] or stub(b):
            continue
        out.append((k, "house", b))
    for k in senate_list(session):
        if not KIND.match(k):
            continue
        b = senate_bill(session, k)
        if not b or not b["actions"]:
            continue
        out.append((k, "senate", b))
    order = {"HB": 0, "HJR": 1, "SB": 2, "SJR": 3}
    out.sort(key=lambda x: (order[KIND.match(x[0]).group(1)], int(KIND.match(x[0]).group(2))))
    _CACHE[key] = out
    return out


_WHATS = {}


def load_session(session):
    """A year's bills, its extraordinary sessions' with them (states/special.py)."""
    out = SP.together(_load_session, session, specials(session), _PARTIES)
    whats = dict(_WHATS[session])
    for sp in specials(session):
        whats.update((SP.number(k, sp.k), v) for k, v in _WHATS[sp].items())
    try:
        json.dump(whats, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    except OSError:
        pass
    return out


def _load_session(session):
    """Read one year's bills and return (records, bill number -> record index, fetched time, delegation)."""
    recs, index, whats = [], {}, {}
    for k, src, b in bills(session):
        rec, what = record(session, b, src)
        index[k] = len(recs)
        recs.append(rec)
        if what:
            whats[k] = what
    _WHATS[session] = whats
    paths = [os.path.join(folder(session), "state", n) for n in ("house.json", "senate.json")] + [os.path.join(P.DATA, "last_checked")]
    times = [os.path.getmtime(x) for x in paths if os.path.exists(x)]
    fetched = datetime.fromtimestamp(max(times), ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M") if times else ""
    if not SP.is_special(session):
        recs, index = twins(session, recs, index)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical House and Senate bills as one record (2026-11-30, as Virginia's: states/twins.py). The Senate's bill
# summary ends with what the act matches: "This act is identical to HB 1075 (2025)." (also earlier years' bills, and
# "similar", "substantially similar", "These provisions are identical to ..." for parts: none of those pair). A Senate
# bill whose current summary says the whole act is identical to one House bill of the same year, named by no other
# Senate bill, is one record with it (72 of 2024, 82 of 2025, 101 of 2026: one-way, the House's summaries don't say;
# most both died: Missouri passes few bills). The House bill's summary often words it differently ("Modifies provisions
# relating to cosmetology" and "Includes 'Class EA - esthetics and manicuring' ..."): the Senate's statement decides.
IDENTICAL = re.compile(r"\b(?:This|The) act is identical to (HB|HJR) (\d+) \((\d{4})\)(?=[.,;]|\s*$)")


def twins(session, recs, index):
    """The records and index with each Senate bill and the House bill its summary calls identical as one record."""
    links = {}
    for r in recs:
        p = r["nums"][0]
        if not p.startswith("S"):
            continue
        try:
            page = open(os.path.join(folder(session), "senate", "bills", f"{p}.html"), encoding="utf-8").read()
        except OSError:
            continue
        m = re.search(r"CURRENT BILL SUMMARY.*?text-content--preformatted[^>]*>(.*?)</div>", page, re.S)
        found = {k + n for k, n, y in IDENTICAL.findall(H_.unescape(m.group(1))) if y == str(session)} if m else set()
        if found:
            links[p] = found
    return TW.pair_up("mo", session, links, recs, index, mutual=False)


# ---- Earlier years ----

_KEYS = {}


def _key(b):
    """The description and the sponsor's surname, for descriptions specific enough (five words or more)."""
    t = re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", (b.get("title") or "").lower())).strip()
    sp = [x for x in b["sponsors"] if x[3] == "Sponsor"]
    if len(t.split()) < 5 or re.search(r"\bappropriat", t) or not sp:
        return ""
    return f"{b['key'][0]}|{t}|{norm(last_name(sp[0][0]))}"


def _keys(session):
    if session not in _KEYS:
        out = defaultdict(list)
        for k, src, b in bills(session):
            acts = " ".join(a[2] if src == "house" else a[1] for a in b["actions"])
            if re.search(r"Approved by Governor|Signed by Governor|Vetoed in Part|Governor took no action", acts):
                continue  # a law isn't tried again
            kk = _key(b)
            if kk:
                out[kk].append(k)
        _KEYS[session] = out
    return _KEYS[session]


def earlier(session, b):
    """The same bill in the two years before: the same description and sponsor, one bill with them in each year. Never
    appropriations, nor a bill that became law."""
    out = set()
    kk = _key(b)
    if not kk:
        return out
    for y in (session - 1, session - 2):
        if y not in sessions():
            continue
        old, mine = _keys(y).get(kk, []), _keys(session).get(kk, [])
        if len(old) == 1 and len(mine) <= 1:
            out.add((y, old[0]))
            break
    return out


def parties(session, recs):
    if session not in _PARTIES:
        load_session(session)
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


def agendas(session):
    """The saved agendas' meetings from today on (local time): a meeting already held drops out at the next build, not
    only when the next download rewrites the file."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    out = {}
    for k, meets in _agendas_file(session).items():
        keep = [e for e in meets if (e[1] or "")[:10] >= today]
        if keep:
            out[k] = keep
    for k, e in house_calendar(session):
        floorcal.add(out, k, e)
    for k, day, _ in senate_calendar(session, floorcal.since(P.TIMEZONE)):
        floorcal.add(out, k, floorcal.entry("Senate", f"{day}T00:00:00", listed=True))
    return out


# ---- House floor calendars, from the House Journals already downloaded (states/floorcal.py) ----
MONTHS = {m: i for i, m in enumerate(["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY", "AUGUST", "SEPTEMBER",
                                      "OCTOBER", "NOVEMBER", "DECEMBER"], 1)}
CAL_HEAD = re.compile(r"^\s*HOUSE CALENDAR\s*\n\s*[A-Z-]+ DAY, [A-Z]+DAY, ([A-Z]+) (\d{1,2}), (\d{4})", re.M)
CAL_BILL = re.compile(r"\b([HS])(B|JR)s?\s+(\d+(?:\s*(?:,|&)\s*\d+)*)")


def house_calendar(session):
    """Each House Journal ends with the HOUSE CALENDAR for the next day ("FORTY-FIRST DAY, WEDNESDAY, MARCH 25, 2026"):
    sections of bills by order of business. Bills under "... FOR THIRD READING" (passage; "- CONSENT" too), "... WITH
    SENATE AMENDMENTS" (the House agreeing to the Senate's changes) and conference reports can come up that day, but
    bills often wait there for days: "listed". Perfection (amending, before third reading), second reading, the
    informal calendar and resolutions aren't set votes. The journal is downloaded once a bill's action points to it,
    usually the day it's printed, so the calendar arrives about a day ahead. Days from today on."""
    since = floorcal.since(P.TIMEZONE)
    d = os.path.join(folder(session), "journals", "house")
    out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            s = gzip.open(os.path.join(d, f), "rt", encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        s = s.replace("\f", "\n").replace("’", "'")
        m = CAL_HEAD.search(s)
        if not m or m[1] not in MONTHS:
            continue
        day = f"{m[3]}-{MONTHS[m[1]]:02d}-{int(m[2]):02d}"
        if day < since:
            continue
        keep = False
        for ln in s[m.end():].split("\n"):
            t = ln.strip()
            if not t or re.search(r"Journal of the House|Day\s*[–—-]\s*\w+day,|intentionally left blank", t):
                continue
            b = CAL_BILL.search(t.split(" - ")[0])
            if not b and re.fullmatch(r"[A-Z][A-Z ,'&#()0-9-]+", t):  # a section's heading
                keep = (bool(re.search(r"THIRD READING|SENATE AMENDMENTS|CONFERENCE COMMITTEE REPORT", t)) and "INFORMAL" not in t
                        and "CONCURRENT RESOLUTIONS" not in t)
                continue
            # (A committee substitute for several bills, "HCS HBs 2120 & 1698": the first, whose record carries its steps.)
            if keep and b:
                n = re.match(r"\d+", b[3])[0]
                out.append((f"{b[1]}{'JR' if b[2] == 'JR' else 'B'}{int(n)}", floorcal.entry("House", f"{day}T00:00:00", listed=True)))
    return out


# ---- Senate floor calendars, from the Senate Journals already downloaded ----
SCAL_HEAD = re.compile(r"^\s*SENATE CALENDAR\s*\n(?:\s*_+\s*\n)?\s*[A-Z-]+ DAY\W+[A-Z]+DAY, ([A-Z]+) (\d{1,2}), (\d{4})", re.M)
# Sections of the formal calendar that are a vote on passage of the Senate's own bills, or on the House's changes to them;
# the same headings under the INFORMAL CALENDAR (bills laid over) aren't, until a section of its own begins again. House
# bills on third reading wait for weeks (7% voted the day listed in 2026): left out.
SCAL_KEEP = re.compile(r"THIRD READING OF SENATE BILLS|SENATE BILLS WITH HOUSE AMENDMENTS")
SCAL_TOP = re.compile(r"FORMAL CALENDAR|INFORMAL CALENDAR|SENATE BILLS WITH HOUSE AMENDMENTS|BILLS IN CONFERENCE|RESOLUTIONS|"
                      r"MISCELLANEOUS|ACTIONS PURSUANT")


def senate_calendar(session, since=""):
    """Each Senate Journal ends with the SENATE CALENDAR for the next day ("FORTY-THIRD DAY—WEDNESDAY, APRIL 1, 2026"), in
    two columns ("SB 1658-Nurrenbern     SB 1686-McCreery", "SS for SCS for SB 878-...", "SBs 1066 & 1088-..."). Bills under
    the formal calendar's THIRD READING OF SENATE BILLS and under SENATE BILLS WITH HOUSE AMENDMENTS can come up that day,
    but often wait: "listed" (2026: 38% and 45% that day). House bills on third reading (7%), perfection, second reading
    and the informal calendar aren't used. [(bill, day, section)], days from `since` on. Measured: states/mo/NOTES.md."""
    d = os.path.join(folder(session), "journals", "senate")
    out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            s = gzip.open(os.path.join(d, f), "rt", encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        s = s.replace("\f", "\n").replace("’", "'")
        m = SCAL_HEAD.search(s)
        if not m or m[1] not in MONTHS:
            continue
        day = f"{m[3]}-{MONTHS[m[1]]:02d}-{int(m[2]):02d}"
        if day < since:
            continue
        keep, informal = None, False
        for ln in s[m.end():].split("\n"):
            t = ln.strip()
            if not t or re.search(r"Journal of the Senate|intentionally left blank", t):
                continue
            if re.fullmatch(r"[A-Z][A-Z ,'&#()0-9-]+", t) and not CAL_BILL.search(t):  # a section's heading
                if SCAL_TOP.match(t):
                    informal = t.startswith("INFORMAL")
                keep = None if informal or not SCAL_KEEP.match(t) else t
                continue
            if keep:
                # Each column's entry: the bill named last before its sponsor ("SS for SCS for SB 878-Fitzwater"; a joint
                # committee substitute for several bills, "SBs 1066 & 1088": the first).
                for entry in re.split(r"\s{3,}", t):
                    b = None
                    for b in CAL_BILL.finditer(entry.split("-")[0]):
                        pass
                    if b:
                        n = re.match(r"\d+", b[3])[0]
                        out.append((f"{b[1]}{'JR' if b[2] == 'JR' else 'B'}{int(n)}", day, keep))
    return out


def _agendas_file(session):
    """Bills on upcoming committee hearings (states/mo/fetch.py's agendas(): data/mo/<year>/agendas.json)."""
    try:
        return json.load(open(os.path.join(folder(session), "agendas.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


if __name__ == "__main__":
    import sys
    for s in ([int(sys.argv[1])] if len(sys.argv) > 1 else sessions()):
        STATS.clear()
        recs = load_session(s)[0]
        st = Counter(r["stage"] for r in recs)
        laws = [r["nums"][0] for r in recs if r["stage"] == 5]
        print(s, len(recs), dict(sorted(st.items())), "laws", len(laws), "(HB", sum(1 for x in laws if x.startswith("H")),
              "SB", sum(1 for x in laws if x.startswith("S")), ") items vetoed",
              sum(1 for r in recs if any("line-item" in a[1] for a in r["vers"][0]["actions"])),
              "without signature", sum(1 for r in recs if any("without the governor" in a[1] for a in r["vers"][0]["actions"])),
              "amendments to the voters", [r["nums"][0] for r in recs if "const" in r["topics"] and r["stage"] == 3],
              dict(STATS))

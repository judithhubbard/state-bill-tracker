"""Alabama's fallback source (the owner's choice, 2026-12-16; on while profile.py's SOURCE is "openstates"): Open States'
copy of Alabama's bills, downloaded by states/al/openstates.py into data/al/<year>/openstates/<HB1>.json, turned into
the shape states/al/convert.py reads from ALISON (bills.json, history.json, votes.json, texts.json), as
legiscan_source.py does for LegiScan's copy (the second fallback). Finished years (data/al/<year>/state.json
"finished": 2023-26) always come from the official copy; Open States' only for a year without one (2027 on).

What each Open States field becomes:
- identifier "HB 1" -> instrumentNbr (House and Senate bills only); title -> shortTitle; subject -> subject;
  sponsorships (primary first) -> the record's sponsor and co-sponsors with each one's district and party.
- actions [{date, organization, description, order}] -> history lines {calendarDate, body, matter, committee}: the
  description is ALISON's own wording, with " (Committee)" added on committee steps ("Read for the Second Time and
  placed on the Calendar (Education Policy)"), taken off here into the line's committee as ALISON has it. Open States
  lists a bill's actions newest first; ALISON's order within a day is the reverse of it. An Act number in a line
  becomes actNbr (Open States' copy usually has none); else the Act number the law's enacted fiscal note names
  (states/al/acts.py, data/al/<year>/acts.json: about half of the laws).
- votes: each roll call, member by member (yes Y, no N, abstain A, not voting P, as ALISON's), tied to a voting line of
  the same day and house as legiscan_source.py does: by its "Roll Call N" where the line has one, else by kind.
- versions (Introduced, Engrossed, Enrolled) -> the PDF links; related bills marked "companion" -> the companion.
- texts: fetch.py's texts.json for the year when states/al/openstates.py has read the introduced PDFs (synopsis,
  byline, title), else nothing.

What it lacks: the act summary of laws, the Act number of laws without an enacted fiscal note, the committee on "Reported Out of Committee" lines (Open
States adds none there: the bill's last referral stands in), hearings (agendas), and the BIR roll calls not on a line.

Checking it: `python3 states/al/openstates_source.py --compare 2026` builds 2026 from both copies (after
`python3 states/al/openstates.py --year 2026`) and lists every bill whose stage, passage, votes or sponsor differ.
"""
import glob, gzip, json, os, re, sys, zlib
from datetime import datetime
from zoneinfo import ZoneInfo

if __name__ == "__main__":
    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

from states.al import profile as P
from states.al import legiscan_source as LSRC   # (the shared line and roll call readers)

FORCE = set()     # years read from Open States' copy whatever the switch says (the --compare check)
_CACHE = {}
HOUSE = {"lower": "House", "upper": "Senate"}
VOTE = {"yes": "Y", "no": "N", "abstain": "A", "not voting": "P"}
TEXT_FIELD = {"introduced": "introducedFileUrl", "engrossed": "engrossedFileUrl", "enrolled": "enrolledFileUrl",
              "reenrolled": "reenrolledFileUrl"}
COMMITTEE_AT_END = re.compile(r"^(.*\S)\s+\(([A-Za-z][A-Za-z ,&'.\-/]*)\)$")
REFERRED = re.compile(r"referred to the (House|Senate) (?:Committee on|committee on) (.+)$", re.I)


def _text(x):
    return re.sub(r"[ \t]+", " ", str(x or "")).strip()


def available():
    """{year: folder} for the years with Open States records saved."""
    out = {}
    for d in glob.glob(os.path.join(P.DATA, "*", "openstates")):
        y = os.path.basename(os.path.dirname(d))
        if re.fullmatch(r"\d{4}", y) and glob.glob(os.path.join(d, "*.json")):
            out[int(y)] = os.path.dirname(d)
    return dict(sorted(out.items()))


def uses(year):
    """Whether the year is read from Open States' copy: the switch on (or the check's FORCE), records saved, and no
    finished official copy."""
    if year in FORCE:
        return year in available()
    if P.SOURCE == "alison":
        # (The Legislature's API first; Open States' whole copy only for a year the API has never given: 2026-12-21.)
        return year in available() and not LSRC.official_finished(year) and \
            not os.path.exists(os.path.join(P.DATA, str(year), "bills.json"))
    return P.SOURCE == "openstates" and year in available() and not LSRC.official_finished(year)


def years():
    return [y for y in available() if uses(y)]


def fetched(year):
    """When the year was last read (states/al/openstates.py's "read"), in Alabama's time."""
    st = LSRC.LC.read_json(os.path.join(P.DATA, str(year), "openstates.json"), {}) or {}
    try:
        t = datetime.strptime(st.get("read") or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=ZoneInfo("UTC"))
    except ValueError:
        return ""
    return t.astimezone(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")


def records(year):
    folder = os.path.join(P.DATA, str(year), "openstates")
    out = []
    for f in sorted(glob.glob(os.path.join(folder, "*.json"))):
        b = LSRC.LC.read_json(f, None)
        if b and re.fullmatch(r"[HS]B\d+", re.sub(r"\s+", "", b.get("identifier") or "")):
            out.append(b)
    return out


def _district(person):
    d = ((person or {}).get("current_role") or {}).get("district")
    return int(d) if str(d or "").isdigit() else None


SUFFIX = {"jr", "jr.", "sr", "sr.", "ii", "iii", "iv"}


def _surname(full):
    words = [w for w in re.sub(r"\([^)]*\)", " ", full).split() if w.lower() not in SUFFIX]
    return words[-1].lower() if words else ""


def _roster(recs):
    """{"H"/"S": {full name: district}} from the year's roll calls (every member who voted) and lead sponsors."""
    out = {"H": {}, "S": {}}
    for b in recs:
        for v in b.get("votes") or []:
            h = {"lower": "H", "upper": "S"}.get((v.get("organization") or {}).get("classification") or "")
            for m in v.get("votes") or [] if h else []:
                p = m.get("voter") or {}
                name = _text(m.get("voter_name") or p.get("name"))
                if name:
                    out[h].setdefault(name, _district(p))
        for s in b.get("sponsorships") or []:  # (members who left before a roll call: Cynthia Almond, 2026)
            p = s.get("person") or {}
            h = {"lower": "H", "upper": "S"}.get((p.get("current_role") or {}).get("org_classification") or "")
            name = _text(s.get("name"))
            if h and name and not any(_surname(f) == _surname(name) and f.split()[0] == name.split()[0] for f in out[h]):
                out[h].setdefault(name, _district(p))
    return out


def _texts_raw(folder):
    try:
        with gzip.open(os.path.join(folder, "texts_raw.json.gz"), "rt", encoding="utf-8") as f:
            return (json.load(f) or {}).get("texts") or {}
    except (OSError, ValueError):
        return {}


BY_LINE = re.compile(r"\bBy ((?:Representatives?|Senators?)\b.{0,3000}?)\s(?:\d+\s+)?(?:RFD|First Read)")


def cosponsors(text, roster, lead):
    """The cosponsors the bill's own cover names, "By Representatives Moore (M), Tillman, Givan, Sellers, Datcher": Open
    States' copy of Alabama has lead sponsors only (2026-12-17: 379 of 1,046 bills of 2026 have cosponsors in ALISON).
    Last names (an initial in parentheses where two members share one) matched within the chamber the line names;
    a name that matches no member, or more than one, is left out. [(house, full name, district)]"""
    m = BY_LINE.search(text or "")
    if not m:
        return []
    out = []
    for part in re.split(r"\b(?=Representatives?\b|Senators?\b)", m.group(1)):
        w = re.match(r"(Representative|Senator)s?\s+(.*)", part.strip(), re.S)
        if not w:
            continue
        h = "H" if w.group(1) == "Representative" else "S"
        body = re.sub(r"(?<![\w(])\d+(?![\w)])", " ", w.group(2))  # (the page's line numbers)
        body = re.sub(r"\((?:Constitutional\s+Amendment|N\s*&\s*P)\)", " ", body)
        for name in re.split(r",|\band\b", body):
            name = " ".join(name.split())
            g = re.fullmatch(r"([A-Za-z'\-. ]+?)\s*(?:\(([A-Z])\))?", name)
            if not g:
                continue
            last, initial = g.group(1).lower(), g.group(2)
            hits = [f for f in roster[h] if _surname(f) == last.split()[-1] and
                    (not initial or f.split()[0][:1].upper() == initial)]
            if len(hits) == 1:
                out.append((h, hits[0], roster[h][hits[0]]))
    return out[1:] if out and out[0][1] and _surname(out[0][1]) == _surname(lead or "") else out


def load(year):
    """{"bills.json", "history.json", "votes.json", "texts.json"} in ALISON's shape, plus "seats" {(house, name):
    district} and "folder", from Open States' copy of the year."""
    if year in _CACHE:
        return _CACHE[year]
    folder = os.path.join(P.DATA, str(year))
    seats, bills, lines, votes = {}, [], [], {}
    from states.al import acts as ACTS
    act_nbrs = ACTS.numbers(year)  # from the laws' enacted fiscal notes (states/al/acts.py)
    recs = list(records(year))
    roster, raw = _roster(recs), _texts_raw(folder)
    for b in recs:
        num = re.sub(r"\s+", "", b["identifier"])
        origin = num[0]
        acts = sorted(b.get("actions") or [], key=lambda a: ((a.get("date") or "")[:10], -int(a.get("order") or 0)))
        mine, act, comms = [], None, []
        for i, a in enumerate(acts):
            t = _text(a.get("description"))
            if not t:
                continue
            body = HOUSE.get(((a.get("organization") or {}).get("classification") or ""), "House" if origin == "H" else "Senate")
            committee = None
            m = COMMITTEE_AT_END.match(t)
            if m and not re.search(r"N ?& ?P|Constitutional Amendment", m.group(2)):
                t, committee = m.group(1), m.group(2)
            r = REFERRED.search(t)
            if r:
                comms.append(f"{_text(r.group(2))} ({r.group(1).title()})")
            elif committee:
                comms.append(f"{committee} ({body})")
            m = LSRC.ACT.search(t)
            if m:
                act = m.group(1)
            mine.append({"id": f"{b['id']}-{i}", "instrumentNbr": num, "calendarDate": (a.get("date") or "")[:10],
                         "body": body, "matter": t, "committee": committee, "amdSub": None, "voteType": None,
                         "voteTitle": None, "rollCallNbr": None, "yeas": None, "nays": None})
        _tie_votes(b, mine, votes, seats)
        lines += mine
        links = {}
        for v in b.get("versions") or []:
            field = TEXT_FIELD.get(_text(v.get("note")).lower())
            url = next((l.get("url") for l in v.get("links") or [] if l.get("url")), None)
            if field and url:
                links[field] = url
        same = [re.sub(r"\s+", "", r.get("identifier") or "") for r in b.get("related_bills") or []
                if (r.get("relation_type") or "") == "companion"]
        same = [s for s in same if re.fullmatch(r"[HS]B\d+", s) and s[0] != origin]
        sponsors = []
        for s in sorted(b.get("sponsorships") or [], key=lambda s: not s.get("primary")):
            name = _text(s.get("name"))
            if not name or any(x["name"] == name for x in sponsors):
                continue
            p = s.get("person") or {}
            role = p.get("current_role") or {}
            house = {"lower": "H", "upper": "S"}.get(role.get("org_classification") or "", origin)
            sponsors.append({"name": name, "house": house, "district": _district(p), "party": _text(p.get("party"))})
            if _district(p):
                seats[(house, name)] = _district(p)
        doc = raw.get(num) if isinstance(raw.get(num), dict) else {}
        for h, name, district in cosponsors(doc.get("INTRODUCED") or next(iter(doc.values()), ""),
                                            roster, sponsors[0]["name"] if sponsors else ""):
            if not any(x["name"] == name or (_surname(x["name"]) == _surname(name) and x["district"] == district and
                                             x["house"] == h) for x in sponsors):
                sponsors.append({"name": name, "house": h, "district": district, "party": ""})
        last = max((l["calendarDate"] for l in mine if l["calendarDate"]), default="")
        status = next((l["matter"] for l in reversed(mine) if l["calendarDate"] == last), "") if last else ""
        bills.append({
            "id": str(b.get("id")), "sessionYear": year, "instrumentNbr": num, "instrumentType": "B",
            "body": "House" if origin == "H" else "Senate",
            "sponsor": sponsors[0]["name"].split()[-1] if sponsors else "", "sponsorId": None, "cosponsorIds": "",
            "_sponsors": sponsors, "subject": "; ".join(_text(s) for s in b.get("subject") or [] if _text(s)),
            "shortTitle": _text(b.get("title")), "allCommittees": ", ".join(dict.fromkeys(comms)),
            "currentStatus": status if status.startswith("Pending Committee Action") else "",
            "lastAction": status, "lastActionDate": last, "actNbr": act or act_nbrs.get(num), "actSummary": None,
            "companionInstrumentNbr": same[0] if len(same) == 1 else None,
            **{f: None for f in TEXT_FIELD.values()}, **links,
            "_url": b.get("openstates_url"),
        })
    texts = LSRC.LC.read_json(os.path.join(folder, "texts.json"), {}) or {}
    out = {"bills.json": {"bills": bills}, "history.json": {"lines": lines}, "votes.json": votes, "texts.json": texts,
           "seats": seats, "folder": folder}
    _CACHE[year] = out
    return out


def _tie_votes(b, lines, votes, seats):
    """Tie each of the bill's roll calls to a voting line of the same day and house (legiscan_source.py's rules), giving
    the line its number and tally, and votes.json its members' votes."""
    cands = []
    for l in lines:
        k = LSRC._kind(l["matter"], False)
        n = LSRC._roll_no(l["matter"])
        if k in LSRC.VOTING or n:
            cands.append([l, k, n, False])
    order = []
    for v in b.get("votes") or []:
        desc = _text(v.get("motion_text"))
        order.append((LSRC._desc_kind(desc, False) == "other", (v.get("start_date") or "")[:10], desc, v))
    for _, _, _, v in sorted(order, key=lambda x: x[:3]):
        day = (v.get("start_date") or "")[:10]
        house = HOUSE.get((v.get("organization") or {}).get("classification") or "")
        if not house:
            continue
        desc = _text(v.get("motion_text"))
        n_desc, k_desc = LSRC._roll_no(desc), LSRC._desc_kind(desc, False)
        day_lines = [c for c in cands if c[0]["calendarDate"] == day and c[0]["body"] == house]
        here = [c for c in day_lines if not c[3]]
        numbered = any(c[2] for c in day_lines)
        if n_desc and numbered:
            pick = next((c for c in here if c[2] == n_desc), None)
        elif k_desc == "none":
            pick = None
        else:
            # (an unnumbered roll call whose words are a line's own words goes to that line first: "Third Reading in
            # House of Origin", the vote ALISON prints on that line)
            # (but a day's passage line still without a roll call takes an unnumbered third reading first: Open States
            # names the vote "Third Reading in House of Origin" where ALISON's line is "Motion to Read a Third Time and
            # Pass - Adopted Roll Call 963", SB371 of 2026)
            pick = (next((c for c in here if c[1] == "pass"), None) if k_desc == "bir" else None) \
                or next((c for c in here if c[0]["matter"] == desc and not c[2]), None) \
                or next((c for c in here if c[1] == k_desc and not c[2]), None) \
                or next((c for c in here if c[1] == k_desc), None) \
                or (next((c for c in here if c[1] in LSRC.VOTING and not c[2]), None) if k_desc == "other" else None)
        if not pick:
            continue
        pick[3] = True
        l = pick[0]
        counts = {c.get("option"): int(c.get("value") or 0) for c in v.get("counts") or []}
        n = pick[2] or n_desc or 900000 + zlib.crc32((v.get("id") or desc).encode()) % 99999
        l["rollCallNbr"], l["yeas"], l["nays"] = n, counts.get("yes", 0), counts.get("no", 0)
        h = house[0]
        members = []
        for m in v.get("votes") or []:
            code = VOTE.get(m.get("option"))
            name = _text(m.get("voter_name") or (m.get("voter") or {}).get("name"))
            if code and name:
                members.append({"memberName": name, "vote": code})
                d = _district(m.get("voter"))
                if d:
                    seats.setdefault((h, name), d)
        votes[f"{h}{n}"] = {"yeas": counts.get("yes", 0), "nays": counts.get("no", 0),
                            "abstains": counts.get("abstain", 0), "passes": counts.get("not voting", 0),
                            "votes": members}


def official_votes(year, lines, birs, have=None):
    """Member votes for the Legislature's own roll calls (2026-12-21: alaleg.gov's REST API gives each voting line its
    roll call number, "R 223", but no tally or members): each of Open States' roll calls of the year put on the official
    roll call it is, {"H223": {"yeas", "nays", "abstains", "passes", "votes": [{"memberName", "vote"}]}}, as fetch.py's
    votes.json. have: the roll calls already on file, never replaced. Returns (votes, counts).

    The join: a roll call whose description names its number ("Motion to Adopt - Adopted Roll Call 224") goes to that
    number in its house; one without ("Third Reading in House of Origin", Open States' name for a BIR's vote) goes to an
    official voting line of the same day and house not yet taken, first the one with the same words, then the same kind
    (convert.kind_of(): passage, concurrence, conference report, BIR), then the only one left that day."""
    have = dict(have or {})
    slots = {}   # (house letter, number) -> (day, kind, words, bill)
    for l in list(lines) + list(birs):
        n, h = l.get("rollCallNbr"), (l.get("body") or "")[:1]
        if n and h in ("H", "S"):
            words = _text(l.get("matter"))
            k = "bir" if l.get("birTitle") else LSRC._kind(words, False)
            slots.setdefault((h, int(n)), (l.get("calendarDate") or "", k, words, l.get("instrumentNbr") or ""))
    taken, got, unmatched, kept = set(), {}, 0, 0
    pending = []
    for b in records(year):
        for v in b.get("votes") or []:
            house = HOUSE.get((v.get("organization") or {}).get("classification") or "")
            if not house:
                continue
            desc, day = _text(v.get("motion_text")), (v.get("start_date") or "")[:10]
            n = LSRC._roll_no(desc)
            pending.append((n is None, house[0], day, desc, n, re.sub(r"\s+", "", b.get("identifier") or ""), v))
    for unnumbered, h, day, desc, n, num, v in sorted(pending, key=lambda x: x[:4]):
        if n is not None:
            key = (h, n) if (h, n) in slots else None
        else:
            free = [k for k, s in slots.items() if k[0] == h and s[0] == day and s[3] == num and k not in taken]
            kind = LSRC._desc_kind(desc, False)
            key = next((k for k in free if slots[k][2] == desc), None) \
                or next((k for k in free if slots[k][1] == kind), None) \
                or (free[0] if len(free) == 1 else None)
        if not key or key in taken:
            unmatched += 1
            continue
        taken.add(key)
        name = f"{key[0]}{key[1]}"
        if name in have:
            kept += 1
            continue
        counts = {c.get("option"): int(c.get("value") or 0) for c in v.get("counts") or []}
        members = []
        for m in v.get("votes") or []:
            code, who = VOTE.get(m.get("option")), _text(m.get("voter_name") or (m.get("voter") or {}).get("name"))
            if code and who:
                members.append({"memberName": who, "vote": code})
        got[name] = {"yeas": counts.get("yes", 0), "nays": counts.get("no", 0), "abstains": counts.get("abstain", 0),
                     "passes": counts.get("not voting", 0), "votes": members, "from": "openstates"}
    have.update(got)
    return have, {"roll calls": len(slots), "added": len(got), "already on file": kept, "not matched": unmatched,
                  "official roll calls without members": sum(1 for k in slots if f"{k[0]}{k[1]}" not in have)}


def people(year):
    """[{"house", "name", "district", "party", "first", "last"}]: every member Open States' roll calls of the year name,
    with district and party ("D", "R"), for members with no record here (convert.sponsor_resolver())."""
    out = {}
    for b in records(year):
        for v in b.get("votes") or []:
            h = {"lower": "H", "upper": "S"}.get((v.get("organization") or {}).get("classification") or "")
            for m in v.get("votes") or [] if h else []:
                p = m.get("voter") or {}
                name = _text(m.get("voter_name") or p.get("name"))
                if name and (h, name) not in out and _district(p):
                    party = {"Democratic": "D", "Republican": "R"}.get(_text(p.get("party")), _text(p.get("party")))
                    words = [w for w in name.split() if w.lower() not in SUFFIX]
                    out[(h, name)] = {"house": h, "name": name, "district": _district(p), "party": party,
                                      "first": words[0] if words else "", "last": words[-1] if words else "",
                                      "id": None, "active": True}
    return list(out.values())


def vote_years():
    """The years read from the Legislature whose members' votes are Open States' (votes.json's "from")."""
    out = []
    for d in sorted(glob.glob(os.path.join(P.DATA, "[0-9]" * 4))):
        y = int(os.path.basename(d))
        if uses(y):
            continue
        v = LSRC.LC.read_json(os.path.join(d, "votes.json"), {}) or {}
        if any(isinstance(x, dict) and x.get("from") == "openstates" for x in v.values()):
            out.append(y)
    return out


def seats(year):
    """{(house, full name): district} from Open States' roll calls and sponsors of the year: the members a roll call or
    sponsor names who have no member record here (those elected in 2026, as convert.seat_of() needs them)."""
    out = {}
    for h, names in _roster(list(records(year))).items():
        for name, d in names.items():
            if d:
                out[(h, name)] = d
    return out


def calendar(year, today=None):
    """No hearings in Open States' copy of Alabama."""
    return {}


def compare(year, show=40):
    """The year built from the official copy and from Open States': every bill whose stage, passage, Act number, floor
    votes or sponsor differ. Returns the number of bills that differ."""
    from states.al import convert as C

    def build(force):
        FORCE.discard(year)
        if force:
            FORCE.add(year)
        for k in [k for k in C._CACHE if isinstance(k, tuple) and k[0] == year]:
            del C._CACHE[k]
        C._PARTIES.pop(year, None)
        recs, index, fetched_at, _ = C.load_session(year)
        return {n: recs[i] for n, i in index.items()}, fetched_at

    official, _ = build(False)
    ours, when = build(True)
    FORCE.discard(year)
    for k in [k for k in C._CACHE if isinstance(k, tuple) and k[0] == year]:
        del C._CACHE[k]
    print(f"{year}: official copy {len(official)} bill numbers, Open States' copy {len(ours)} (read {when})")
    diffs, kinds = [], {}
    for n in sorted(set(official) | set(ours), key=lambda n: (n[0], int(n[2:]))):
        a, b = official.get(n), ours.get(n)
        if not a or not b:
            diffs.append((n, "only in " + ("Open States' copy" if b else "the official copy")))
            continue
        why = []
        for f in ("stage", "passedS", "passedA", "chapter", "differ"):
            if a.get(f) != b.get(f):
                why.append(f"{f} {a.get(f)} -> {b.get(f)}")
        va = [(v[0], v[3], v[4], v[5]) for v in a.get("votes") or []]
        vb = [(v[0], v[3], v[4], v[5]) for v in b.get("votes") or []]
        if va != vb:
            why.append(f"floor votes {len(va)} -> {len(vb)}" + ("" if len(va) != len(vb) else " (tallies or days differ)"))
        ma = sum(len(v[6]) for v in a.get("votes") or [])
        mb = sum(len(v[6]) for v in b.get("votes") or [])
        if ma != mb:
            why.append(f"members' no/abstain votes {ma} -> {mb}")
        if a["vers"][0]["sponsor"] != b["vers"][0]["sponsor"]:
            why.append(f"sponsor {a['vers'][0]['sponsor']!r} -> {b['vers'][0]['sponsor']!r}")
        for w in why:
            kinds[w.split(" ")[0]] = kinds.get(w.split(" ")[0], 0) + 1
        if why:
            diffs.append((n, "; ".join(why)))
    stages = lambda recs: {s: sum(1 for r in {id(r): r for r in recs.values()}.values() if r["stage"] == s) for s in range(7)}
    print("  stages (official):   ", stages(official))
    print("  stages (Open States):", stages(ours))
    print(f"  {len(diffs)} bill numbers differ; by field: {kinds}" + (":" if diffs else ""))
    for n, why in diffs[:show]:
        print(f"    {n}: {why}")
    if len(diffs) > show:
        print(f"    ... and {len(diffs) - show} more")
    return len(diffs)


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) >= 2 and args[0] == "--compare" and args[1].isdigit():
        if int(args[1]) not in available():
            sys.exit(f"No Open States copy of {args[1]} (python3 states/al/openstates.py --year {args[1]}).")
        from states.al import openstates_source as M
        M.compare(int(args[1]), show=int(args[2]) if len(args) > 2 else 40)
    else:
        sys.exit("Usage: python3 states/al/openstates_source.py --compare YEAR [SHOW]")

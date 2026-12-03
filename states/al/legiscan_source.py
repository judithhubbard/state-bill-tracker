"""Alabama's fallback source (prepared 2026-12-03, OFF until the owner switches it on: profile.py's SOURCE = "legiscan"):
LegiScan's copy of Alabama's bills, downloaded only on GitHub by legiscan.py in the LegiScan job into
data/legiscan/al/<session_id>/ (the dataset's layout: bill/, vote/, people/, meta.json), turned into the shape
states/al/convert.py reads from ALISON (bills.json, history.json, votes.json, texts.json), so one converter serves both,
as states/dc/lims_source.py does the other way round.

Why: the Legislature's GraphQL API moved to alaleg.gov on 2026-12-02 and refuses programs (403; access asked 2026-12-02,
states/al/NOTES.md). 2023-26 are finished and fully read, so they always come from the official copy
(data/al/<year>/state.json "finished"); LegiScan's copy is used only for a year without a finished official copy
(2027 on), and only while the switch is on.

What each LegiScan field becomes:
- bill_number "HB1" -> instrumentNbr (House and Senate bills only; LegiScan also has the resolutions, never read in full:
  legiscan.py's WANT_BILL); title -> shortTitle; description -> the official title ("Relating to ...", texts.json's
  "title", the record's summary); subjects -> subject ("; "-joined); the committees named in its referrals ->
  allCommittees (a local legislation committee marks a local bill, as ALISON's); "Same As" in sasts ->
  companionInstrumentNbr (paired by convert.twins() only when both bills name each other).
- history [{date, action, chamber}] -> history lines {calendarDate, body, matter}, the action as LegiScan copied it from
  ALISON. convert.py reads ALISON's current wording, 2023's and the wording before 2023 (it tells them apart by the
  session's lines), so whichever LegiScan copies is read. An Act number in a line ("Assigned Act No. 2027-12.", "Act
  2027-12") becomes actNbr; in the current wording that line is read as "Enacted".
- votes: each roll call is tied to a voting line of the same day and house (a passage, concurrence, conference report,
  budget isolation resolution or executive amendment): one whose own "Roll Call N" matches the roll call's, else one of
  the same kind (convert.kind_of() of the roll call's description), else the first left. The line gets the roll call's
  tally; votes.json gets each member's vote (Yea Y, Nay N, NV "A" as ALISON's abstentions; absent members aren't listed,
  as in ALISON's) when legiscan.py read the roll call (getRollCall), keyed by the line's own number, else 900000 + the
  LegiScan roll call id.
- sponsors (sponsor_order) -> the record's sponsor and co-sponsors by name, with each one's district and party from
  LegiScan ("HD-013": `seats()`, used by convert.seat_of() for the roll calls' names too).
- texts [{type, date, state_link}] -> introducedFileUrl / engrossedFileUrl / enrolledFileUrl (the Legislature's PDFs).
- calendar (hearings) -> committee agendas (`calendar()`), as the other LegiScan states' (legiscan_convert.agendas()).

What LegiScan's copy lacks (states/al/NOTES.md, "LegiScan as a fallback"): the synopsis and the act's summary ("What it
does"), the byline ("(N & P)" local notices, "(Constitutional Amendment)"), the committee named on "Reported Out of
Committee" lines (the bill's last referral stands in), the companion field where LegiScan has no "Same As", and roll
calls not read with getRollCall (their tallies stay, without the members).

Checking it: `python3 states/al/legiscan_source.py --compare 2026` builds 2026 from both copies (once legiscan.py has
saved LegiScan's 2026 dataset, one query) and lists every bill whose stage, passage, Act number, votes or sponsor
differ: run it on the first copy before trusting 2027.
"""
import glob, json, os, re, sys

if __name__ == "__main__":
    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

from states.al import profile as P
from states import legiscan_convert as LC

ROOT = os.path.join(os.path.dirname(P.DATA), "legiscan", "al")
FORCE = set()     # years read from LegiScan's copy whatever the switch says (the --compare check)
_CACHE = {}
HOUSE = {"H": "House", "S": "Senate"}
ACT = re.compile(r"\bAct(?: No\.?)?\s*(\d{4}-\d{1,4})\b", re.I)
OLDER = "Read for the first time and referred to the House of Representatives committee on"
VOTE = {1: "Y", 2: "N", 3: "A"}   # LegiScan's vote_id: 1 Yea, 2 Nay, 3 NV (not voting), 4 Absent (left out)
VOTING = {"pass", "concur", "ccr", "execconcur", "bir"}
TEXT_FIELD = {"introduced": "introducedFileUrl", "engrossed": "engrossedFileUrl", "enrolled": "enrolledFileUrl",
              "reenrolled": "reenrolledFileUrl"}


def available():
    """{year: folder} for LegiScan's regular sessions saved with at least one bill."""
    out = {}
    for f in glob.glob(os.path.join(ROOT, "*", "meta.json")):
        s = (LC.read_json(f, {}) or {}).get("session") or {}
        folder = os.path.dirname(f)
        if s.get("year_start") and not int(s.get("special") or 0) and glob.glob(os.path.join(folder, "bill", "*.json")):
            out[int(s["year_start"])] = folder
    return dict(sorted(out.items()))


def official_finished(year):
    """Whether the Legislature's own copy of the year is finished and fully read (fetch.py's state.json)."""
    return bool((LC.read_json(os.path.join(P.DATA, str(year), "state.json"), {}) or {}).get("finished"))


def uses(year):
    """Whether the year is read from LegiScan's copy: the switch on (or the check's FORCE), a LegiScan copy saved, and
    no finished official copy."""
    if year in FORCE:
        return year in available()
    return P.legiscan_on() and year in available() and not official_finished(year)


def years():
    return [y for y in available() if uses(y)]


def fetched(year):
    folder = available().get(year)
    return LC.fetched(folder, P.TIMEZONE) if folder else ""


def _text(x):
    return re.sub(r"\s+", " ", str(x or "")).strip()


def _kind(t, older):
    from states.al import convert as C
    if older:
        t = C.older_wording(t, {}) or ""
    return C.kind_of(t)[0]


def _desc_kind(desc, older):
    """What a roll call's description says it was on: a kind convert.kind_of() gives a line ("pass", "concur", "ccr",
    "execconcur", "bir"), "none" for a vote that isn't on the bill (an amendment, a motion, a local certification), or
    "other" when it can't be told."""
    k = _kind(desc, older)
    if k in VOTING:
        return k
    if k not in ("other", "skip"):
        return "none"  # (a step that isn't a vote on the bill: a conference asked for or acceded to, a referral ...)
    if re.search(r"Budget Isolation|\bBIR\b|Third Reading in ", desc, re.I):
        return "bir"
    if re.search(r"Amendment|Substitute|motion to (?:Adopt|Table)|Local ?Certification|Reconsider|Cloture|Previous Question|"
                 r"Carr(?:y|ied) Over|Indefinitely Postpone|Sine Die|Special Order", desc, re.I):
        return "none"
    if re.search(r"Conference", desc, re.I):
        return "ccr"
    if re.search(r"Concur", desc, re.I):
        return "concur"
    if re.search(r"\bPass", desc, re.I):
        return "pass"
    return "other"


def _roll_no(t):
    m = re.search(r"Roll Call (\d+)", t or "", re.I) or re.search(r"\bRC#?\s*(\d+)", t or "")
    return int(m.group(1)) if m else None


def load(year):
    """{"bills.json", "history.json", "votes.json", "texts.json"} in ALISON's shape, plus "seats" {(house, name):
    district} and "folder", from LegiScan's copy of the year."""
    if year in _CACHE:
        return _CACHE[year]
    folder = available()[year]
    raw = [b for b in LC.bills(folder) if re.fullmatch(r"[HS]B\d+", LC.number(b.get("bill_number") or ""))]
    people = LC.people(folder)
    seats = {}
    for p in people.values():
        h, d = LC.person_house(p), LC.district_of(p)
        if h and d and _text(p.get("name")):
            seats[(h, _text(p.get("name")))] = d
    older = any(_text(a.get("action")).startswith(OLDER) for b in raw for a in b.get("history") or [])
    bills, lines, votes, texts = [], [], {}, {}
    for b in raw:
        num = LC.number(b["bill_number"])
        origin = num[0]
        hist = sorted(enumerate(b.get("history") or []), key=lambda x: ((x[1].get("date") or "")[:10], x[0]))
        act = None
        mine = []
        has_enacted = any(re.match(r"Enacted\b", _text(a.get("action"))) for _, a in hist)
        for i, a in hist:
            t = _text(a.get("action"))
            if not t:
                continue
            m = ACT.search(t)
            if m:
                act = m.group(1)
                if not older and re.match(r"Assigned Act No", t):
                    if has_enacted:
                        continue
                    t = "Enacted"
            if not older and re.match(r"Enacted\b", t):
                t = "Enacted"
            ch = (a.get("chamber") or "").upper()[:1]
            mine.append({"id": f"{b['bill_id']}-{i}", "instrumentNbr": num, "calendarDate": (a.get("date") or "")[:10],
                         "body": HOUSE.get(ch, HOUSE[origin]), "matter": t, "committee": None, "amdSub": None,
                         "voteType": None, "voteTitle": None, "rollCallNbr": None, "yeas": None, "nays": None})
        _tie_votes(b, mine, votes, folder, older)
        lines += mine
        comms = []
        for r in b.get("referrals") or []:
            if _text(r.get("name")):
                comms.append(f"{_text(r['name'])} ({HOUSE.get((r.get('chamber') or '').upper()[:1], HOUSE[origin])})")
        if (b.get("committee") or {}).get("name"):
            c = b["committee"]
            comms.append(f"{_text(c['name'])} ({HOUSE.get((c.get('chamber') or '').upper()[:1], HOUSE[origin])})")
        links = {}
        for x in sorted(b.get("texts") or [], key=lambda x: x.get("date") or ""):
            field = TEXT_FIELD.get(_text(x.get("type")).lower())
            if field:
                links[field] = x.get("state_link") or x.get("url")
        same = [LC.number(s.get("sast_bill_number") or "") for s in b.get("sasts") or []
                if _text(s.get("type")).lower() == "same as"]
        same = [s for s in same if re.fullmatch(r"[HS]B\d+", s) and s[0] != origin]
        sponsors = []
        for s in sorted(b.get("sponsors") or [], key=lambda s: (int(s.get("sponsor_order") or 99))):
            p = people.get(s.get("people_id")) or s
            name = _text(p.get("name") or s.get("name"))
            if not name:
                continue
            sponsors.append({"name": name, "house": LC.person_house(p, origin), "district": LC.district_of(p),
                             "party": _text(p.get("party") or s.get("party"))})
        last = max((l["calendarDate"] for l in mine if l["calendarDate"]), default="")
        status = next((l["matter"] for l in reversed(mine) if l["calendarDate"] == last), "") if last else ""
        bills.append({
            "id": str(b["bill_id"]), "sessionYear": year, "instrumentNbr": num, "instrumentType": "B",
            "body": HOUSE[origin], "sponsor": sponsors[0]["name"].split()[-1] if sponsors else "", "sponsorId": None,
            "cosponsorIds": "", "_sponsors": sponsors,
            "subject": "; ".join(_text(s.get("subject_name")) for s in b.get("subjects") or [] if _text(s.get("subject_name"))),
            "shortTitle": _text(b.get("title")), "allCommittees": ", ".join(dict.fromkeys(comms)),
            "currentStatus": status if status.startswith("Pending Committee Action") else "",
            "lastAction": status, "lastActionDate": last, "actNbr": act, "actSummary": None,
            "companionInstrumentNbr": same[0] if len(same) == 1 else None,
            **{f: None for f in TEXT_FIELD.values()}, **links,
        })
        desc = _text(b.get("description"))
        texts[num] = {"title": desc, "byline": "", "synopsis": ""}
    out = {"bills.json": {"bills": bills}, "history.json": {"lines": lines}, "votes.json": votes, "texts.json": texts,
           "seats": seats, "folder": folder}
    _CACHE[year] = out
    return out


def _tie_votes(b, lines, votes, folder, older):
    """Tie each of the bill's roll calls to a voting line of the same day and house (see the module's note), giving the
    line its number and tally, and votes.json its members' votes where the roll call was read."""
    cands = []
    for l in lines:
        k = _kind(l["matter"], older)
        n = _roll_no(l["matter"])
        if k in VOTING or n:
            cands.append([l, k, n, False])
    # (roll calls whose description says what they were go first; those it doesn't take the voting lines left)
    order = [(_desc_kind(_text(v.get("desc")), older) == "other", (v.get("date") or "")[:10], int(v.get("roll_call_id") or 0), v)
             for v in b.get("votes") or []]
    for _, _, _, v in sorted(order, key=lambda x: x[:3]):
        day, h = (v.get("date") or "")[:10], (v.get("chamber") or "").upper()[:1]
        if h not in HOUSE:
            continue
        desc = _text(v.get("desc"))
        n_desc, k_desc = _roll_no(desc), _desc_kind(desc, older)
        day_lines = [c for c in cands if c[0]["calendarDate"] == day and c[0]["body"] == HOUSE[h]]
        here = [c for c in day_lines if not c[3]]
        numbered = any(c[2] for c in day_lines)
        if n_desc and numbered:
            # (the lines carry ALISON's numbers: only the line with this one; none is an amendment's or a motion's vote)
            pick = next((c for c in here if c[2] == n_desc), None)
        elif k_desc == "none":
            pick = None
        else:
            pick = next((c for c in here if c[1] == k_desc and not c[2]), None) \
                or next((c for c in here if c[1] == k_desc), None) \
                or (next((c for c in here if c[1] in VOTING and not c[2]), None) if k_desc == "other" else None)
        if not pick:
            continue
        pick[3] = True
        l = pick[0]
        n = pick[2] or n_desc or 900000 + int(v["roll_call_id"])
        l["rollCallNbr"], l["yeas"], l["nays"] = n, int(v.get("yea") or 0), int(v.get("nay") or 0)
        rc = (LC.read_json(os.path.join(folder, "vote", f"{v['roll_call_id']}.json")) or {}).get("roll_call")
        entry = {"yeas": int(v.get("yea") or 0), "nays": int(v.get("nay") or 0), "abstains": int(v.get("nv") or 0), "passes": 0}
        if rc and rc.get("votes"):
            people = _people(folder)
            entry["votes"] = [{"memberName": _text((people.get(m.get("people_id")) or {}).get("name")) or f"#{m.get('people_id')}",
                               "vote": VOTE[int(m.get("vote_id") or 0)]}
                              for m in rc["votes"] if int(m.get("vote_id") or 0) in VOTE]
        votes[f"{h}{n}"] = entry


_PEOPLE = {}


def _people(folder):
    if folder not in _PEOPLE:
        _PEOPLE[folder] = LC.people(folder)
    return _PEOPLE[folder]


def calendar(year, today=None):
    """Committee hearings from each bill's LegiScan calendar, today's and later: {"HB61": [["House Judiciary",
    "2027-03-10T13:30:00"]]} (the latest revision of a committee's notice for a day)."""
    from datetime import date
    today = today or date.today().isoformat()
    folder = available().get(year)
    out = {}
    for b in LC.bills(folder) if folder else []:
        num = LC.number(b.get("bill_number") or "")
        if not re.fullmatch(r"[HS]B\d+", num):
            continue
        best = {}
        for x in b.get("calendar") or []:
            day = (x.get("date") or "")[:10]
            name = LC.hearing_name(x.get("description"))
            if len(day) != 10 or day < today or not name:
                continue
            t = x.get("time") or "00:00"
            t = t if re.match(r"\d\d:\d\d$", t) else "00:00"
            rank = (LC.revision(x.get("description")), t)
            if (name, day) not in best or rank > best[(name, day)][0]:
                best[(name, day)] = (rank, [name, f"{day}T{t}:00"])
        if best:
            out[num] = sorted((v[1] for v in best.values()), key=lambda m: m[1])
    return out


def compare(year, show=40):
    """The year built from the official copy and from LegiScan's: every bill whose stage, passage, Act number, floor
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
    print(f"{year}: official copy {len(official)} bill numbers, LegiScan's copy {len(ours)} (read {when})")
    diffs = []
    for n in sorted(set(official) | set(ours), key=lambda n: (n[0], int(n[2:]))):
        a, b = official.get(n), ours.get(n)
        if not a or not b:
            diffs.append((n, "only in " + ("LegiScan's copy" if b else "the official copy")))
            continue
        why = []
        for f in ("stage", "passedS", "passedA", "chapter", "differ"):
            if a.get(f) != b.get(f):
                why.append(f"{f} {a.get(f)} -> {b.get(f)}")
        va, vb = [(v[0], v[3], v[4], v[5]) for v in a.get("votes") or []], [(v[0], v[3], v[4], v[5]) for v in b.get("votes") or []]
        if va != vb:
            why.append(f"floor votes {len(va)} -> {len(vb)}" + ("" if len(va) != len(vb) else " (tallies or days differ)"))
        ma = sum(len(v[6]) for v in a.get("votes") or [])
        mb = sum(len(v[6]) for v in b.get("votes") or [])
        if ma != mb:
            why.append(f"members' no/abstain votes {ma} -> {mb}")
        if a["vers"][0]["sponsor"] != b["vers"][0]["sponsor"]:
            why.append(f"sponsor {a['vers'][0]['sponsor']!r} -> {b['vers'][0]['sponsor']!r}")
        if why:
            diffs.append((n, "; ".join(why)))
    stages = lambda recs: {s: sum(1 for r in {id(r): r for r in recs.values()}.values() if r["stage"] == s) for s in range(7)}
    print("  stages (official):", stages(official))
    print("  stages (LegiScan):", stages(ours))
    print(f"  {len(diffs)} bill numbers differ" + (":" if diffs else ""))
    for n, why in diffs[:show]:
        print(f"    {n}: {why}")
    if len(diffs) > show:
        print(f"    ... and {len(diffs) - show} more")
    return len(diffs)


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) == 2 and args[0] == "--compare" and args[1].isdigit():
        if int(args[1]) not in available():  # (noqa: the same files either way)
            sys.exit(f"No LegiScan copy of {args[1]} in {ROOT} (legiscan.py saves it on GitHub once the switch is on).")
        # (through the package's module, the one convert.py imports: run as a script this file is a second copy)
        from states.al import legiscan_source as M
        M.compare(int(args[1]))
    else:
        sys.exit("Usage: python3 states/al/legiscan_source.py --compare YEAR")

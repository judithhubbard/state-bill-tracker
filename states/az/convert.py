"""Arizona's bills in the shape build_data.py reads, from the Legislature's own records (2026-12-18, the owner: Arizona
fully official; `source()`): apps.azleg.gov's (states/az/fetch_azleg.py, azleg_source.py), else the web service's
(fetch_service.py), else Open States' (states/az/fetch.py's API copies and 2023-24's bulk files, the source from
2026-10-31 until the official copies were whole; their record shape is the one azleg_source.py builds). House and Senate bills of each regular session (one a year), and the concurrent resolutions (HCR, SCR) that propose
constitutional amendments or refer a law to the voters ("enacting and ordering the submission to the people of a measure",
the record's `ballot`, as Colorado's referred bills; 2026-12-10): both go to the voters, not the governor. Other
resolutions and memorials are left out. Which resolutions are which comes from their official titles, read from azleg.gov by states/az/azleg.py into
data/az/azleg/resolutions.json (Open States has only the short titles); one not read yet is left out.

Open States classifies each action: "reading-1" (read and sent to committee), "committee-passage" and
"amendment-passage" (a committee's DP, DPA or DPA/SE, naming the committee), "passage" (a house passing it; the first
house passes it again, "final read", after agreeing to the other's amendments), "failure", "executive-receipt"
("Transmit to Governor"), "executive-signature", "executive-veto". Votes are member by member with Open States person
ids, which the contacts file also uses. "What it does" comes from the research staffs (books.py, summaries.py), else from the bill's own text (billtext.py).
"""
import glob, json, os, re, time, unicodedata
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from states.az import azleg_source as A, billtext, books, profile as P, summaries
from states.undated import settle
from states import letters as L

HOUSE = {"S": "Senate", "H": "House"}
ORG = {"upper": "S", "lower": "H", "executive": "G"}
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
_PARTIES = {}


def folder(session):
    return os.path.join(P.DATA, str(session))


# The source of each session's bills (2026-11-24): the Legislature's own apps.azleg.gov (states/az/fetch_azleg.py,
# azleg_source.py, the webmaster's permission) once that session's copy is whole, else Open States' files. AZ_SOURCE=
# openstates keeps Open States for every session; AZ_SOURCE=azleg uses apps.azleg.gov wherever any of it is read.
SOURCE = os.environ.get("AZ_SOURCE", "")


def source_checks(loaded):
    """For test/data_check.py: (level, message) lines about the apps.azleg.gov sessions. Action codes the reader doesn't
    know (LOOK), and, while Open States' copy of a session is still downloaded beside the official one (until it's dropped,
    after January 2027), the bills whose stage the two disagree on: a committee action that changes nothing in the bill
    list fetch_azleg.py watches would leave the official copy behind (LOOK: many are Open States' own errors, 4 of a
    49-bill sample of 2025, so the list is read, not counted).""" 
    global SOURCE
    out = []
    # Passed both houses in different versions, read from the actions, against the Legislature's final disposition
    # (settle_differ(), 2026-12-01): both should say the same.
    for s, bad in sorted(DISAGREE.items()):
        if bad:
            out.append(("LOOK", f"{s}: {len(bad)} bills whose stage or different-versions mark disagrees with apps.azleg.gov's "
                               f"final disposition: " + ", ".join(f"{n} {h} '{d}'" for n, h, d in bad[:6])))
    for s, n in sorted(UNMARKED.items()):
        if n:
            out.append(("LOOK", f"{s}: {n} roll calls list more names than their counts (empty seats) without telling which"
                                " names are the empty seats (shown as not voting)"))
    # A floor vote shown as passed short of the majority of members a bill needs (16 or 31): Open States' result "pass"
    # with the motion "failed to pass" (HCR 2038 of 2024, 15-14 in the Senate; 2026-12-11: lost()). A LOOK: Open States
    # also files a recorded motion as a "Passed" roll call (SB 1148 of 2025, 15-10 on March 17, beside its failed reading).
    need = {"S": 16, "H": 31}
    for s, recs in sorted(loaded.items()):
        short = [f"{r['nums'][0]} {v[0]} {v[3]} {v[4]}-{v[5]}" for r in recs for v in r["votes"]
                 if v[1] == "F" and not (len(v) > 7 and v[7]) and v[4] > v[5] and v[4] < need[v[0]]]
        if short:
            out.append(("LOOK", f"{s}: {len(short)} floor votes shown as passed with fewer yes votes than a majority of "
                                f"the house's members (a failed vote, or a motion?), e.g. {short[:4]}"))
    # Where each session's bills come from (2026-12-18: apps.azleg.gov, else the web service, else Open States' copy, the
    # last fallback): a session not on apps.azleg.gov says how far the official copies are.
    for s in sorted(loaded):
        src = source(s)
        if src == A.APPS:
            continue
        n = lambda root: len(glob.glob(os.path.join(A.folder(s, root), "bills", "*.json")))
        try:
            listed = len(json.load(open(os.path.join(A.folder(s, A.APPS), "list.json"))))
        except (OSError, ValueError):
            listed = "?"
        out.append(("LOOK", f"{s}: read from {'the web service' if src == A.SERVICE else 'Open States'}' copy; apps.azleg.gov's "
                            f"{'whole' if A.complete(s, A.APPS) else f'{n(A.APPS)} of {listed} bills read'}, the web "
                            f"service's {'whole' if A.complete(s, A.SERVICE) else f'{n(A.SERVICE)} built'}"))
    if A.UNKNOWN:
        out.append(("LOOK", "apps.azleg.gov action codes read only as their code: "
                    + ", ".join(f"{k} ({n})" for k, n in A.UNKNOWN.most_common(8))))
    for s, recs in loaded.items():
        if not azleg(s) or not glob.glob(os.path.join(folder(s), "bills", "*.json")):
            continue
        keep = SOURCE
        try:
            SOURCE = "openstates"
            theirs = {r["nums"][0]: r["stage"] for r in load_session(s)[0]}
        except Exception as e:
            out.append(("LOOK", f"{s}: Open States' copy couldn't be read to compare ({type(e).__name__}: {e})"))
            continue
        finally:
            SOURCE = keep
        ours = {r["nums"][0]: r["stage"] for r in recs}
        both = set(ours) & set(theirs)
        diff = sorted(n for n in both if ours[n] != theirs[n])
        if diff:
            out.append(("LOOK", f"{s}: {len(diff)} of {len(both)} bills at a different stage in Open States' copy (official "
                               f"first): " + ", ".join(f"{n} {ours[n]}/{theirs[n]}" for n in diff[:6])))
    return out


_SOURCES = {}


def source(session):
    """The folder a session's bills are read from (2026-12-18, the owner: Arizona fully official): apps.azleg.gov's copy
    (fetch_azleg.py, data/az/azleg_api/) once it's whole; else, or when apps.azleg.gov has stopped answering (its bill
    list not read for 2 days, 9 for a finished session, read weekly) while the web service still does, the web service's
    copy (fetch_service.py, data/az/legservice/) once that's whole; else None: Open States' files (data/az/<year>/bills,
    the bulk files' 2023-24 and the API's copies), the last fallback. AZ_SOURCE=openstates keeps Open States everywhere;
    AZ_SOURCE=azleg uses a partial apps.azleg.gov copy (AZ_BILLS=service: the service's) for testing."""
    if (session, SOURCE) in _SOURCES:
        return _SOURCES[(session, SOURCE)]
    out = None
    if SOURCE != "openstates":
        first = A.ROOT  # (apps.azleg.gov's, or the service's with AZ_BILLS=service)
        other = A.SERVICE if first == A.APPS else None
        mine = A.available(session, first) and (A.complete(session, first) or SOURCE == "azleg")
        theirs = other and A.complete(session, other)
        limit = (2 if session >= CURRENT else 9) * 86400
        stale = lambda root: time.time() - A.last_read(session, root) > limit
        if mine and theirs and stale(first) and not stale(other):
            out = other
        else:
            out = first if mine else other if theirs else None
    _SOURCES[(session, SOURCE)] = out
    return out


def azleg(session):
    """Whether a session is built from the Legislature's own records (apps.azleg.gov's or the web service's)."""
    return source(session) is not None


def chapters(session):
    """Bill number -> chapter, from apps.azleg.gov's bill list, for a session built from Open States (whose records have
    no chapters, 2026-11-30): fetch_azleg.py's chapters.json for the sessions before its FIRST, else the session's own
    list.json (a copy still filling in)."""
    folder_ = os.path.join(P.DATA, "azleg_api", str(session))
    try:
        return {k: int(v) for k, v in json.load(open(os.path.join(folder_, "chapters.json")))["chapters"].items()}
    except (OSError, ValueError, KeyError):
        pass
    try:
        return {x["Number"]: int(x["ChapterNumber"]) for x in json.load(open(os.path.join(folder_, "list.json")))
                if str(x.get("ChapterNumber") or "").strip().isdigit()}
    except (OSError, ValueError, KeyError):
        return {}


def dispositions(session):
    """Bill number -> the Legislature's final disposition ("Held awaiting Concurrence or Conference", "Held in House"), from
    apps.azleg.gov's bill list, for a session built from Open States (fetch_azleg.py's chapters.json, 2026-12-01)."""
    folder_ = os.path.join(P.DATA, "azleg_api", str(session))
    try:
        return json.load(open(os.path.join(folder_, "chapters.json")))["disposition"]
    except (OSError, ValueError, KeyError):
        pass
    # (Else the session's own list, read since 2026-12-18 for 2023-24 too: a copy still filling, Open States' records used.)
    try:
        return {x["Number"]: x["FinalDisposition"].strip() for x in json.load(open(os.path.join(folder_, "list.json")))
                if (x.get("FinalDisposition") or "").strip()}
    except (OSError, ValueError, KeyError):
        return {}


def disposition_kind(d, origin):
    """What a final disposition says about a bill both houses' records show passed: "differ" (the first house's agreement
    to the second's changes waits, or its final vote on them failed: "Held awaiting Concurrence or Conference", "Held
    awaiting House action on Senate amendments", "Failed in Senate on Final Reading"), "conf" (the same after a conference
    committee: "Held awaiting House Final Passage per Conference Report on Reconsideration"), "second" (the second house's
    passage doesn't stand: "Held in House" for a Senate bill, "Failed in House on Third Reading on Reconsideration", "Held
    awaiting Third Reading on Reconsideration", "Substituted House Bill on Third Reading"), or None."""
    o, t = HOUSE[origin], HOUSE["S" if origin == "H" else "H"]
    d = text(d)
    if re.search(r"Conference Committee|Conference Report", d, re.I):
        return "conf"
    if re.search(rf"Concurrence or Conference|action on {t} amendments|awaiting {o} Final (?:Passage|Reading)|"
                 rf"Failed in {o} on Final (?:Passage|Reading)", d, re.I):
        return "differ"
    if re.search(rf"^Held in {t}\b|^Failed in {t} on Third Reading|^Held awaiting (?:Committee of Whole|Third Reading)|"
                 rf"^Held in Committee of Whole|^Substituted", d, re.I):
        return "second"
    return None


# (session -> roll calls listing more names than their counts whose empty seats couldn't be told: empty_seats())
UNMARKED = defaultdict(int)
# (session -> [(bill, ours, the disposition)]) apps.azleg.gov's records whose differ/stage disagree with the Legislature's
# own final disposition: source_checks() lists them.
DISAGREE = defaultdict(list)


def settle_differ(rec, disp, origin, session, official):
    """Passed both houses in different versions, against the Legislature's final disposition (2026-12-01). An Open States
    session (2023-24: no concurrence, reconsideration or conference lines, and passages filed under the wrong house, HB 2006
    of 2024's three "PASSED SENATE" lines) takes the disposition's word; an apps.azleg.gov session, read from its own
    actions, is only compared (DISAGREE)."""
    if rec["stage"] not in (2, 3) or not (rec["passedS"] and rec["passedA"]):
        return
    kind = disposition_kind(disp or "", origin)
    other = "S" if origin == "H" else "H"
    amendment = "const" in rec["topics"] or rec["ballot"]  # (or a law referred to the voters: never differ)
    if kind in ("differ", "conf") and not amendment:
        want = (2, other, kind == "conf")
    elif kind == "second":
        want = (2, None, False)
    else:
        if official and rec["differ"]:
            DISAGREE[session].append((rec["nums"][0], (rec["stage"], rec["differ"], bool(rec["conf"])), disp))
        return
    have = (rec["stage"], rec["differ"], bool(rec["conf"]))
    if have == want and kind != "second":  # ("second": both passages shown, one too many)
        return
    if official:
        DISAGREE[session].append((rec["nums"][0], have, disp))
        return
    rec["stage"], rec["differ"], rec["conf"] = want
    if kind == "second":
        # Only the first house's passage stands: the bill is back before the second house.
        rec["passedS" if other == "S" else "passedA"] = False
        rec["keyDates"][1 if other == "S" else 2] = ""
        rec["passedIn"] = HOUSE[origin]
        rec["vers"][0]["statusDesc"] = f"Passed the {HOUSE[origin]}"
    else:
        rec["passedIn"] = HOUSE[other]
        rec["vers"][0]["statusDesc"] = f"Passed the {HOUSE[origin]}"


def records(session):
    """The session's bills, Open States-shaped, from whichever source it uses."""
    if azleg(session):
        return A.bills(session, source(session))
    out = []
    # Open States' records have no committee votes: apps.azleg.gov's committee roll calls for these sessions
    # (fetch_azleg.py's older_committee_votes(), 2026-12-02), by bill number.
    rolls = A.older_cvotes(session)
    for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
        with open(f, encoding="utf-8") as fh:
            b = json.load(fh)
        b["_cvotes"] = rolls.get(b.get("identifier", "").replace(" ", "")) or []
        out.append(b)
    return out


def sessions():
    # (A first copy still downloading is built too; build_site.sh skips the state while data/az/incomplete exists.)
    # This year's and next year's sessions show from their first bill (prefiled from mid-November); older ones once
    # they're mostly there.
    years = {int(os.path.basename(f)) for f in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))
             if len(glob.glob(os.path.join(f, "bills", "*.json"))) > (0 if int(os.path.basename(f)) >= CURRENT else 500)}
    years |= {int(os.path.basename(f)) for root in (A.APPS, A.SERVICE) for f in glob.glob(os.path.join(root, "[0-9]" * 4))
              if azleg(int(os.path.basename(f)))}
    return sorted(years)


def text(x):
    return re.sub(r"\s+", " ", x or "").strip()


def decode(a):
    """One Open States action -> (house, shared wording). (apps.azleg.gov's actions come with theirs decided.)"""
    if "_text" in a:
        return a["_house"], a["_text"]
    h = ORG.get((a.get("organization") or {}).get("classification"), "")
    kinds, desc = a.get("classification") or [], text(a.get("description"))
    comm = next((e.get("name") for e in a.get("related_entities") or [] if e.get("entity_type") == "organization"), None)
    if "executive-signature" in kinds or "became-law" in kinds:
        return "G", "SIGNED"
    if "executive-veto" in kinds:
        return "G", "VETOED"
    if desc.startswith("Transmit to Secretary of State"):
        return "G", "Transmitted to the Secretary of State, for the next general election ballot"
    if "executive-receipt" in kinds:
        return "G", "DELIVERED TO GOVERNOR"
    if "passage" in kinds and desc == "DP":
        return h, "Committee of the Whole: do pass"  # the step before the third-reading vote, not a passage
    if "passage" in kinds:
        return h, f"PASSED {HOUSE.get(h, 'HOUSE').upper()}"
    if "failure" in kinds:
        return h, "FAILED"
    if "committee-passage" in kinds or "amendment-passage" in kinds or "informal-passage" in kinds:
        return h, f"REPORTED|{comm or ''}|{desc}"  # some reports don't name their committee
    if "reading-1" in kinds:
        return h, "REFERRED"
    if "withdrawal" in kinds:
        return h, "Withdrawn"
    return h or "G", desc


def resolution_titles(session):
    """Resolution number -> {"title": official title, "kind": "amendment" | "measure" | "other"} (states/az/azleg.py)."""
    try:
        out = json.load(open(os.path.join(P.DATA, "azleg", "resolutions.json"))).get(str(session), {})
    except (OSError, ValueError):
        out = {}
    for (s, n), (kind, title) in P.RESOLUTION_FIX.items():
        if s == session:
            out[n] = {**out.get(n, {}), "kind": kind, "title": title}
    return out


def official_summary(title):
    """"A CONCURRENT RESOLUTION Proposing an amendment ...; Amending article IV ..." -> "Proposing an amendment ...; amending
    article IV ..."."""
    t = re.sub(r"^A concurrent resolution\s*", "", text(title), flags=re.I)
    t = re.sub(r"^exacting and ordering", "enacting and ordering", t, flags=re.I)  # (a drafting slip: HCR 2037 of 2025)
    t = re.sub(r"\bto the people a measure\b", "to the people of a measure", t, flags=re.I)  # (HCR 2059 of 2024)
    t = re.sub(r"; ([A-Z])(?=[a-z])", lambda m: "; " + m.group(1).lower(), t)
    # The texts' small capitals come through as "CONSTITUTION", "RELATING", even "CONSTituTION"; roman numerals stay.
    t = re.sub(r"\b[A-Za-z]\w*[A-Z]\w*\b", lambda m: m.group(0) if re.fullmatch(r"[IVXLC]+", m.group(0)) else m.group(0).lower(), t)
    t = re.sub(r"\bconstitution of arizona\b", "Constitution of Arizona", t, flags=re.I)
    t = re.sub(r"\barizona\b", "Arizona", t)
    return t[:1].upper() + t[1:]


_TITLES = {}


def _titles(session):
    """Short title -> [(bill, first sponsor)] for one session's bills and concurrent resolutions."""
    if session not in _TITLES:
        out = {}
        for b in records(session):
            if not re.match(r"[HS](?:B|CR)", b["identifier"]):
                continue
            sp = next((x.get("name") for x in b.get("sponsorships") or [] if x.get("primary")), "")
            out.setdefault(text(b.get("title")).lower(), []).append((b["identifier"].replace(" ", ""), sp))
        _TITLES[session] = out
    return _TITLES[session]


def earlier(session, b):
    """The same bill in the two sessions before: the same short title, and the same prime sponsor or a title only one
    bill has in each session (Arizona's short titles are specific: "groundwater; replenishment; reporting")."""
    out = set()
    k = text(b.get("title")).lower()
    # (Like with like: a resolution sending a law to the voters isn't the bill that had its short title.)
    kind = b["identifier"][1:3]
    mine = lambda y: [x for x in _titles(y).get(k, []) if x[0][1:3] == kind]
    who = next((x.get("name") for x in b.get("sponsorships") or [] if x.get("primary")), "")
    if len(k.split()) < 3 or re.match(r"appropriations?\b|general appropriations|technical correction", k):
        return out
    for y in (session - 1, session - 2):
        if y not in sessions():
            continue
        old = mine(y)
        same = [n for n, sp in old if sp and sp == who]
        if same:
            out.add((y, same[0]))
        elif len(old) == 1 and len(mine(session)) == 1:
            out.add((y, old[0][0]))
    return out


def _key(name):
    """"Denise “Mitzi” Epstein", "David Marshall, Sr.", "Andrés Cano", "Stephanie Stahl-Hamilton" -> "denise mitzi
    epstein", "david marshall", "andres cano", "stephanie stahl hamilton" (apps.azleg.gov writes the hyphen, Open States'
    people data doesn't: 2026-12-18)."""
    n = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    words = [w for w in re.sub(r"[^a-z\s]", " ", n.replace(".", "")).split() if w not in ("jr", "sr", "ii", "iii", "iv")]
    return " ".join(words)


# Roles missing from Open States' people data, checked against the 2023 roll calls: Flavio Bravo was a representative
# for District 26 until he was appointed to the Senate on May 8, 2023 (his file has only the Senate role).
ROLE_FIX = {"ocd-person/36cc8d88-e944-4889-b8ab-cf5610f3f03e": [{"house": "H", "district": 26, "start": "2023-01-09", "end": "2023-05-08"}]}


def roster(session):
    """For records without person ids (the 2023 bulk file): (houses, name, day) -> {"id", "name", "party", "district",
    "house"} or None, from Open States' people data (states/az/people.json, made by states/az/people.py). Candidates are
    the people who held a seat in one of the houses ("H", or "HS": the bill's house first) during the session. A name
    matches by its full form or one of the person's other names, else by first and last name, else by last name and first
    initial, else by last name alone when only one candidate has it; each looser test is tried only when no stricter one
    matched in any of the houses (Sen. Anna Hernandez co-sponsoring a House bill isn't Rep. Alma Hernández). Those seated
    on the day come first, then anyone seated that session (roll calls keep listing a member for a few days after a
    resignation or expulsion: Liz Harris, expelled April 12, 2023); so a seat that changed hands mid-session is told apart
    by the day."""
    try:
        everyone = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "people.json"), encoding="utf-8"))
    except (OSError, ValueError):
        none = lambda houses, name, day=None: None
        none.by_id = lambda pid, day=None: None
        none.seated = lambda pid, h, day: True
        return none
    # A role ending in a session's first two weeks is the term before it (the old terms end on the opening day: Mitzi
    # Epstein's House seat, Alma Hernández's old district).
    first, last = f"{session}-01-15", f"{session + P.YEARS - 1}-12-31"
    cands = defaultdict(list)  # house -> [(person, role, keys)]
    ids = defaultdict(list)  # person id -> [(person, role)]
    # Roles that ended in the three months before: a member named on that session's bills though Open States ends the
    # term on January 1 (Amish Shah, Jennifer Longdon, Leezah Sun on 2024's prefiled bills). Used only for full names.
    recent = defaultdict(list)
    for p in everyone:
        keys = [n.split() for n in {_key(n) for n in [p["name"]] + p.get("other_names", []) if "," not in n}]
        for r in p["roles"] + ROLE_FIX.get(p["id"], []):
            if (not r["start"] or r["start"] <= last) and (not r["end"] or r["end"] > first):
                cands[r["house"]].append((p, r, keys))
                ids[p["id"]].append((p, r))
            elif r["end"] and f"{session - 1}-10-01" <= r["end"] <= f"{session}-01-01":
                recent[r["house"]].append((p, r, keys))
    cache = {}

    def party_of(p, day):
        hit = [x for x in p.get("party") or [] if (not x["start"] or x["start"] <= day) and (not x["end"] or x["end"] > day)]
        return (hit or p.get("party") or [{"name": ""}])[-1]["name"]

    def resolve(houses, name, day=None):
        day = day or f"{session}-03-01"
        k = (houses, name, day)
        if k in cache:
            return cache[k]
        words = _key(name).split()
        tests = (lambda w: w == words,
                 lambda w: w[:1] == words[:1] and w[-1:] == words[-1:],
                 lambda w: w[-1:] == words[-1:] and w[0][:1] == words[0][:1],
                 lambda w: w[-1:] == words[-1:])
        hits = []
        for test in tests if words else ():
            # Each house's members seated that day, then that session; only then (full names only) recent ones.
            pools = [p_ for h in houses for p_ in (
                [c for c in cands.get(h, []) if (not c[1]["start"] or c[1]["start"] <= day) and (not c[1]["end"] or c[1]["end"] > day)],
                cands.get(h, []))]
            pools += [recent.get(h, []) for h in houses] if test in tests[:2] else []
            for pool in pools:
                hits = list({p["id"]: (p, r) for p, r, keys in pool if any(test(w) for w in keys)}.values())
                if hits:
                    break
            if hits:
                break
        out = None
        if len(hits) == 1:
            p, r = hits[0]
            out = {"id": p["id"], "name": p["name"], "party": party_of(p, day), "district": r["district"], "house": r["house"]}
        cache[k] = out
        return out

    def by_id(pid, day=None):
        """The same answer for a person id (the API's years): their seat that day, else their last one that session."""
        day = day or f"{session}-03-01"
        rs = sorted(ids.get(pid, []),
                    key=lambda x: ((not x[1]["start"] or x[1]["start"] <= day) and (not x[1]["end"] or x[1]["end"] > day), x[1]["end"] or "9999"))
        if not rs:
            return None
        p, r = rs[-1]
        return {"id": p["id"], "name": p["name"], "party": party_of(p, day), "district": r["district"], "house": r["house"]}
    resolve.by_id = by_id

    def seated(pid, h, day):
        """Whether the person held a seat in house h on that day (Open States' people data)."""
        return any(r["house"] == h and (not r["start"] or r["start"] <= day) and (not r["end"] or r["end"] > day)
                   for p in everyone if p["id"] == pid for r in p["roles"] + ROLE_FIX.get(pid, []))
    resolve.seated = seated
    return resolve


def lost(v):
    """An Open States roll call that failed: its result, or its motion when the two disagree (38 of 2024's: "failed to pass"
    with the result "pass", short of the 31 or 16 a bill needs or of two-thirds: HB 2091 of 2024, 15-13 in the Senate)."""
    return v.get("result") == "fail" or text(v.get("motion_text")).lower().startswith("fail")


def veto_message(session, p, stage, day):
    """The governor's veto letter (vetoes/<HB2091>.json: azleg.py's OCR of the scanned letter from www.azleg.gov's
    /govlettr/) -> the record's vetoMemo {year, signer, text, ocr, url}, or None. The reasons start after the salutation
    ("Dear Speaker Montenegro:") and end at "Sincerely,"."""
    try:
        with open(os.path.join(folder(session), "vetoes", f"{p}.json"), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        return None
    if stage != 6 or not got.get("raw"):
        return None
    day = day or f"{session}-06-30"
    gov = P.governor_on(day)
    # ("$B1001": OCR's S read as a dollar sign in a bill number.)
    text_ = L.cut([re.sub(r"\$B(?= ?\d)", "SB", t) for t in L.ocr_letter(got["raw"], gov)])
    if len(text_) < 100:
        return None
    return {"year": int(day[:4]), "signer": gov, "text": text_, "ocr": bool(got.get("ocr")), "url": got["url"]}


LABEL = {"House": "House Majority Research Staff", "Senate": "Senate Research Staff"}


def load_session(session):
    """Read one session's bills and return (records, bill number -> record index, fetched time, delegation)."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    if not os.path.exists(path):
        paths = sorted(glob.glob(os.path.join(P.DATA, "contacts_*.json")))
        path = paths[-1] if paths else ""
    people = json.load(open(path))["people"] if path else {}
    seat_of = {p["id"]: sid for sid, p in people.items() if p.get("id")}
    # A name the people data (states/az/people.json, Open States' of 2023-26) doesn't know, as the Legislature's records
    # write it, tied to today's member of that house with the same name (2026-12-18: the contacts come from the web
    # service, and a member first seated after people.json was made, the 58th Legislature's from January 2027, is found
    # only this way). Never a name the people data knows as someone not seated now.
    by_name = {}
    for sid, p in people.items():
        for n in (p.get("name"), p.get("dataName")):
            if n:
                by_name.setdefault((sid[0], _key(n)), sid)

    def seat_by_name(h, name):
        return by_name.get((h, _key(name)))
    parties = _PARTIES.setdefault(session, {})
    resolve = roster(session)

    def empty_seats(h, v, day):
        """A roll call's vacant seats, as the ids of its vote entries (2026-12-11). apps.azleg.gov's records mark them ("V",
        azleg_source.py's option "vacant"). Open States' list them as "other" under the seat's last member's name, outside
        the counts (HB 2096 of 2024, February 13: 29 yes, 28 no, 1 not voting, and three names "other": Lydia Hernandez,
        who didn't vote, and Leezah Sun's and Amish Shah's empty seats). So the names beyond the counts are the empty seats,
        known when exactly that many of the non-voters weren't seated that day; else (Open States' people data too vague
        to tell which: 10 roll calls of January 2024) none is marked."""
        listed = v.get("votes") or []
        marked = {id(x) for x in listed if x.get("option") == "vacant"}
        if marked:
            return marked
        extra = len(listed) - sum(c["value"] for c in v.get("counts") or [])
        if extra <= 0:
            return set()
        gone = set()
        UNMARKED[session] += 1  # (until found below)
        for x in listed:
            if x.get("option") in ("yes", "no"):
                continue
            pid = (x.get("voter") or {}).get("id") or (resolve(h, text(x.get("voter_name")), day) or {}).get("id")
            if pid and not resolve.seated(pid, h, day):
                gone.add(id(x))
        if len(gone) == extra:
            UNMARKED[session] -= 1
            return gone
        return set()

    def voter(h, x, day):
        """A roll-call name as a seat ("H:12a") when the voter holds one now, as the API's years do; else "H?Name"."""
        pid = (x.get("voter") or {}).get("id")
        name = text(x.get("voter_name"))
        if not pid:
            hit = resolve(h, name, day)
            if hit:
                pid, name = hit["id"], hit["name"]
            elif seat_by_name(h, name):
                return seat_by_name(h, name)
        return seat_of.get(pid) or f"{h}?{name}"
    bills_ = records(session)
    stamp = A.fetched_mtime(session, source(session)) if azleg(session) else \
        max((os.path.getmtime(f) for f in glob.glob(os.path.join(folder(session), "bills", "*.json"))), default=None)
    fetched = datetime.fromtimestamp(stamp, ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    recs, index = [], {}
    official = resolution_titles(session)
    listed = {} if azleg(session) else chapters(session)
    finals = {} if azleg(session) else dispositions(session)
    DISAGREE.pop(session, None)
    UNMARKED.pop(session, None)
    # "What it does": the research staffs' yearly Summary of Legislation (states/az/books.py), on every measure that
    # passed the Legislature.
    book = books.summaries(os.path.join(P.DATA, "azleg", "books"), session)
    # Else the latest House bill summary or Senate fact sheet (states/az/summaries.py), for bills that didn't pass.
    staff = summaries.texts(session)
    # Else, for bills no summary covers (mostly ones no committee heard), a lead quoted from the bill's text as
    # introduced (states/az/billtext.py, states/billtext_lead.py).
    leads = billtext.entries(session, {b["identifier"].replace(" ", ""): b.get("title") or "" for b in bills_})
    texts = {}
    for b in sorted(bills_, key=lambda b: (b["identifier"][0], int(re.sub(r"\D", "", b["identifier"]) or 0))):
        p = b["identifier"].replace(" ", "")
        amendment = p[:3] in ("HCR", "SCR") and (official.get(p) or {}).get("kind") == "amendment"
        # A law the Legislature sends to the voters (a statute, not an amendment): HCR 2060 of 2024, Proposition 314.
        measure = p[:3] in ("HCR", "SCR") and (official.get(p) or {}).get("kind") == "measure"
        if not amendment and not measure and (p[:2] not in ("HB", "SB") or "bill" not in (b.get("classification") or [])):
            continue
        origin = p[0]
        other = "S" if origin == "H" else "H"
        acts = sorted(b.get("actions") or [], key=lambda a: (a.get("date") or "", a.get("order") or 0))
        steps = [((a.get("date") or "")[:10],) + decode(a) + (text(a.get("description")),) for a in acts]
        # Open States' 2017-22 files name the whole "Arizona State Legislature" on every action (organization classification
        # "legislature", no house): steps go to the origin house until its first passage, then to the other (light history,
        # 2026-11-25: 2017 showed no bill past one house only).
        if steps and not any(h in HOUSE for _, h, _, _ in steps):
            cur, out, switch = origin, [], None
            for d, h, t, a in steps:
                if switch and d > switch:
                    cur = other
                out.append((d, h if h == "G" else cur, t, a))
                if t.startswith("PASSED") and switch is None:
                    switch = d
            steps = out
        # A referral names no committee: it's the committee that later reports it in that house, if any.
        reports = {}
        for d, h, t, a in steps:
            if t.startswith("REPORTED|") and t.split("|")[1]:
                reports.setdefault(h, t.split("|")[1])
            # (apps.azleg.gov names each committee a bill was assigned to, reported or not: the first one in a house.)
            elif t.startswith("REFERRED TO ") and a.startswith("Assigned to "):
                reports.setdefault(h, a[len("Assigned to "):])
        steps = [(d, h, f"REFERRED TO {reports[h].upper()}" if t == "REFERRED" and h in reports else "Referred to committee" if t == "REFERRED" else
                  "REPORTED" if t.startswith("REPORTED|") else t, a) for d, h, t, a in steps]
        # A third-reading vote that failed outranks a "PASSED" the same day in the same house: Open States also lists the
        # Committee of the Whole's earlier voice vote as a passage (HB 2044 of 2024: "FAILED" 18-40, then "PASSED" with no
        # tally); about a hundred failed bills a year showed as passed that house.
        failed_days = {(d, h) for d, h, t, a in steps if t == "FAILED"}
        # Open States' "PASSED" with no roll call is never a passage (2026-12-10): it's the Committee of the Whole's voice
        # vote, a motion to reconsider a third reading that failed (HB 2713 of 2024: failed 17-43 on March 4, "PASSED" on
        # March 18, the Legislature's "Held awaiting Third Reading on Reconsideration"), or the other house asking for the
        # bill back. In 2023-24 every law's passages have their roll call that day, and each of the 47 bills with such a
        # line and no roll call has a final disposition saying it didn't pass that house. And a vote that failed and then
        # passed the same day, reconsidered, did pass (HB 2378 of 2023, 28-31 and then 49-11).
        carried = {((v.get("start_date") or "")[:10], ORG.get((v.get("organization") or {}).get("classification")))
                   for v in b.get("votes") or [] if not lost(v) and any(c["value"] for c in v.get("counts") or [])}

        # A "PASSED" after a failed third reading the same day is the motion to reconsider it (2026-12-11, apps.azleg.gov's
        # "RECON_3RD PASSED" on HB 2044 and HB 2713 of 2024, and on HCR 2038 of 2024 between its 14-15 and 15-14 failures:
        # the Legislature's "Failed in Senate on Third Reading on Reconsideration").
        def passage(i, d, h, t):
            if not t.startswith("PASSED") or b.get("_azleg") or (d, h) in carried or (session < 2023 and (d, h) not in failed_days):
                return t
            # In a house that passed it before the other did, a vote is the final vote on the other's amendments (passages
            # with their roll call only: SB 1047 of 2024's House "PASSED" of February 26 is a motion).
            them = "S" if h == "H" else "H"
            mine = [j for j, s in enumerate(steps[:i]) if s[1] == h and s[2] == f"PASSED {HOUSE[h].upper()}" and (s[0], h) in carried]
            final = bool(mine) and any(s[1] == them and s[2] == f"PASSED {HOUSE[them].upper()}" and (s[0], them) in carried
                                       for s in steps[mine[0]:i])
            if any(s[0] == d and s[1] == h and s[2] == "FAILED" for s in steps[:i]):
                # (SB 1216 of 2024: "FINAL FAILED" 13-17, then "RECON_FNL PASSED", the final vote reconsidered.)
                return f"{HOUSE[h]} reconsidered the {'final vote' if final else 'third reading'}"
            # Before a failed final vote: the motion to concur in the other's amendments (HB 2022 and HB 2060 of 2024,
            # "CONCUR PASSED" and then "FINAL FAILED" 29-28).
            if (d, h) in failed_days and final:
                return f"{HOUSE[h]} concurred in the {HOUSE[them]}'s amendments"
            if (d, h) in failed_days or not any(s[1] == h and s[2] in ("FAILED", "PASSED SENATE", "PASSED HOUSE") for s in steps[:i]):
                return "Committee of the Whole: passed"
            return "A motion passed"
        steps = [(d, h, passage(i, d, h, t), a) for i, (d, h, t, a) in enumerate(steps)]
        passed, last, result = set(), {}, {}
        for i, (d, h, t, a) in enumerate(steps):
            if t.startswith("PASSED"):
                passed.add(h)
                last[h] = i
            if t.startswith("PASSED") or t == "FAILED":
                result[h] = t
            # (apps.azleg.gov's records, 2026-12-01) A third reading reconsidered, or a passed bill the house took back from
            # the other (azleg_source.py), no longer stands until it passes again (HB 2192 of 2026, SB 1175 of 2026: "Held
            # in Senate", "Held in House"); a final vote reconsidered has to be taken again (SB 1170 of 2026).
            if h in HOUSE and re.match(r"(?:House|Senate) reconsidered the third reading$|Returned to the (?:House|Senate) at its request$", t):
                passed.discard(h)
                last.pop(h, None)
                result.pop(h, None)
            elif h in HOUSE and re.match(r"(?:House|Senate) reconsidered the final vote$", t):
                result[h] = "RECONSIDERED"
        # A first house's passage the Legislature's own disposition says doesn't stand (2026-12-10): SB 1262 of 2024, "Held
        # awaiting Third Reading on Reconsideration"; HB 2096 of 2024, "Failed in House on Third Reading", 29-28.
        if passed == {origin} and re.match(rf"(?:Failed in {HOUSE[origin]} on Third Reading|Held awaiting Third Reading on Reconsideration)", text(finals.get(p))):
            steps = [(d, h, "A motion passed" if h == origin and x.startswith("PASSED") else x, a) for d, h, x, a in steps]
            passed, last, result = set(), {}, {}
        # Each house's last floor vote has to be a passage: a first house that fails the final vote on the other's
        # amendments (HB 2022 of 2024, 29-28 short of the 31 it needs) hasn't agreed, whatever it passed before.
        agreed = len(passed) == 2 and all(result.get(h, "").startswith("PASSED") for h in HOUSE)
        texts_ = [s[2] for s in steps]
        official_rec = bool(b.get("_azleg"))
        # The second house changed it: Open States' "DPA" lines (a committee's or the Committee of the Whole's); in
        # apps.azleg.gov's records the Committee of the Whole's (or an additional one's) "DPA", which adopts the amendments.
        # (2025-26: every bill whose first house then had to concur had one; a committee's DPA never without it.)
        amended_by_other = any(s[1] == other and (s[2] == "Committee of the Whole: do pass amended" if official_rec else re.match(r"DPA", s[3]))
                               for s in steps)
        # A conference committee (apps.azleg.gov's records; Open States' have none), named once the second house passed it
        # amended and the first refused to concur: passed both houses only when each house has passed it since, adopting
        # the report (the trap in CLAUDE.md: HB 2129 of 2025, conferees April 15, final votes May 7).
        conf_at = next((i for i, s in enumerate(steps) if s[1] in HOUSE and s[2].endswith(" conferees appointed")), None)
        conf_done = conf_at is not None and all(any(steps[j][1] == h and steps[j][2].startswith("PASSED") for j in range(conf_at, len(steps)))
                                                for h in HOUSE)
        both_versions = (conf_done if conf_at is not None else not amended_by_other or (origin in last and other in last and last[origin] > last[other]))
        if amendment or measure:
            # Never goes to the governor: passing both houses (and going to the Secretary of State) is as far as it gets.
            stage = 3 if agreed and both_versions else 2 if passed else None
        elif "VETOED" in texts_:
            stage = 6
        elif "SIGNED" in texts_:
            stage = 5
        elif "DELIVERED TO GOVERNOR" in texts_:
            stage = 4
        elif agreed and both_versions:
            stage = 3
        elif passed:
            stage = 2
        else:
            stage = None
        if stage is not None and stage >= 3:
            passed = {"S", "H"}
        where_h, place, comm = origin, "desk", None
        for d, h, t, a in steps:
            if t.startswith("REFERRED TO") or t == "Referred to committee":
                where_h, place, comm = (h if h in HOUSE else where_h), "committee", t[len("REFERRED TO "):] if t.startswith("REFERRED TO") else None
            elif t == "REPORTED" or t.startswith("Withdrawn from "):
                # (apps.azleg.gov's "W/D": the committee no longer has it; the next referral, if any, follows.)
                where_h, place, comm = (h if h in HOUSE else where_h), "floor", None
            elif t.startswith("PASSED"):
                place, comm = "desk", None
                where_h = other if h == origin else origin
            elif h in HOUSE and re.match(r"(?:House|Senate) reconsidered the third reading$|Returned to the (?:House|Senate) at its request$", t):
                where_h, place, comm = h, "floor", None
        if stage is None:
            stage = 1 if place == "floor" else 0
        # Passed both houses in different versions (2026-11-29, the shared "differ"): the second house amended it and the
        # first hasn't passed it again since (or its final vote on the changes failed, HB 2022 of 2024, or was reconsidered,
        # SB 1170 of 2026): "differ" is the second house; "conf", a conference committee named since whose report both
        # houses haven't yet adopted. (apps.azleg.gov's records, 2026-12-01; Open States' sessions are then settled from the
        # Legislature's final dispositions: settle_differ().)
        differ = other if stage == 2 and not amendment and not measure and len(passed) == 2 and amended_by_other else None
        in_conf = bool(differ) and conf_at is not None and not conf_done
        proper =lambda c: re.sub(r"\b(And|Of|The|On|For|To|In)\b", lambda m: m.group(1).lower(), c.title())
        comm = proper(comm) if comm else None
        refs = [(h, c) for h, c in reports.items() if h in HOUSE]
        refs.sort(key=lambda r: r[0] != origin)
        comm_list = sorted({f"{h} · {c}" for h, c in refs})
        title = P.TITLE_FIX.get((session, p)) or text(b.get("title"))
        title = title[:1].upper() + title[1:]
        if amendment and not re.search(r"constitution", title, re.I):
            title = f"Constitutional amendment: {title}"
        topics = list(dict.fromkeys((["const"] if amendment else []) +[v for k, v in P.COMMITTEE_TOPICS.items() if any(k.lower() in c.lower() for _, c in refs)] +
                                    [k for k in P.TOPIC_WORDS if P.TOPIC_WORDS[k].search(title)]))
        left = any(s[1] == origin and s[2] == "REPORTED" for s in steps) or origin in passed
        fate = "passed" if left else "none"
        spons = sorted(b.get("sponsorships") or [], key=lambda s: (not s.get("primary"), s.get("name") or ""))
        names, district = [], 0
        day0 = min((s[0] for s in steps if s[0]), default=None)
        for s in spons:
            person = s.get("person") or {}
            # The bulk file (2023), and some of the API's sponsorships (239 in 2024: members who had left), name sponsors
            # without ids: tie the name to who held a seat that session, in the bill's house first. With an id, the same
            # people data gives the session's district (and the party of a member the API no longer describes).
            hit = resolve.by_id(person.get("id"), day0) if person.get("id") else resolve(origin + other, text(s.get("name")), day0)
            if hit:
                role = {"org_classification": "upper" if hit["house"] == "S" else "lower"}
                person = dict(person, id=hit["id"], party=person.get("party") or hit["party"], current_role=role)
                district = district or (hit["district"] if not names else 0)
                if not seat_of.get(hit["id"]):
                    s = dict(s, name=hit["name"])
            sid = seat_of.get(person.get("id"))
            if not sid and not hit and not person.get("id"):
                sid = seat_by_name(origin, text(s.get("name"))) or seat_by_name(other, text(s.get("name")))
            name = people[sid]["name"] if sid else text(s.get("name"))
            party = (person.get("party") or "")[:1]
            role = ((person.get("current_role") or {}).get("org_classification") or "")
            if party:
                parties[("S" if role == "upper" else "H", name)] = party
            if name not in names:
                names.append(name)
        sponsor = names[0] if names else "—"
        cos = names[1:]
        if stage == 0:
            desc = f"In {HOUSE[where_h]} committee"
        elif stage == 1:
            desc = f"On the {HOUSE[where_h]} floor"
        else:
            desc = {2: f"Passed the {HOUSE[origin] if origin in passed else HOUSE[other]}", 3: "Passed both houses",
                    4: "On the governor's desk", 5: "Signed into law", 6: "Vetoed"}[stage]

        def dates(test, mode="last"):
            ds = sorted({s[0] for s in steps if test(s[1], s[2]) and s[0]})
            return {"first": ds[0], "last": ds[-1], "all": ";".join(ds)}[mode] if ds else ""

        votes = []
        for v in b.get("votes") or []:
            h = ORG.get((v.get("organization") or {}).get("classification"))
            if h not in HOUSE or "passage" not in (v.get("motion_classification") or []):
                continue
            counts = {c["option"]: c["value"] for c in v.get("counts") or []}
            if not any(counts.values()) or text(v.get("motion_text")).lower() == "do pass":
                continue  # the Committee of the Whole's unrecorded "do pass"
            day = (v.get("start_date") or "")[:10]
            empty = empty_seats(h, v, day)
            names_ = [[f"{h}#vacant {i + 1}", "vacant"] for i in range(len(empty))] + \
                [[voter(h, x, day), "N" if x.get("option") == "no" else "A"] for x in v.get("votes") or [] if x.get("option") != "yes" and id(x) not in empty]
            votes.append([h, "F", None, (v.get("start_date") or "")[:10], counts.get("yes", 0), counts.get("no", 0), names_]
                         # (Short of the 31 or 16 a bill needs, or of two-thirds: HB 2096 of 2024, 29-28; HCR 2038 of 2024,
                         # 15-14 in the Senate, which Open States marks "pass" with the motion "failed to pass".)
                         + (["F"] if lost(v) and counts.get("yes", 0) > counts.get("no", 0) else []))
        # Committee roll calls (apps.azleg.gov's records, 2026-12-02: azleg_source.py's _committee_votes()): each committee's
        # vote on the bill, with its result; members named when the roll call was read (a tally alone until then).
        for h, cname, day, yes, no, result, marks in b.get("_cvotes") or []:
            named = [[voter(h, {"voter_name": n}, day), code] for n, code in marks] if marks is not None else []
            votes.append([h, "C", cname, day, yes, no, named, result])
        votes.sort(key=lambda v: v[3])
        chapter = next((re.search(r"Chapter (\d+)", s[3]).group(1) for s in steps if re.search(r"Chapter \d+", s[3])), None) \
            or listed.get(p)
        action_dates = [s[0] for s in steps if s[0]]
        src = next((s.get("url") for s in b.get("sources") or [] if "azleg.gov" in (s.get("url") or "")), None)
        rec = {
            "nums": [p], "base": [p], "prev": earlier(session, b),
            "title": title, "summary": official_summary((official.get(p) or {}).get("title", "")) if amendment or measure else "", "act": "", "lawCode": "", "law": None, "laws": [],
            "comms": comm_list, "topics": topics, "places": [], "narrow": P.narrow_kind(title),
            "commFate": fate, "mainTopic": topics[0] if topics else "", "local": "local" in topics,
            "senDeleg": False, "asmDeleg": False, "budget": bool(re.search(r"general appropriations|\bbudget\b", title, re.I)),
            "passedS": "S" in passed, "passedA": "H" in passed, "program": None,
            "stage": stage, "ballot": measure, "passedIn": (HOUSE[differ] if differ else HOUSE[origin] if origin in passed else HOUSE[other]) if stage == 2 else None,
            "differ": differ, "conf": in_conf,
            "chapter": int(chapter) if chapter and stage == 5 else None,
            "veto": None, "memo": "",
            "vetoMemo": veto_message(session, p, stage, dates(lambda h, t: t == "VETOED")[:10]),
            "simText": title,
            "comm": comm if stage == 0 and place == "committee" else None,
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
            "vers": [{"p": p, "sponsor": sponsor, "district": district, "cosponsors": cos, "primes": 1, "cosp": len(cos),
                      "statusDesc": desc, "committee": comm if place == "committee" and stage in (0, 2) else None,
                      "actions": [[s[0], s[2]] for s in steps], "link": src or b.get("openstates_url")}],
        }
        settle_differ(rec, b.get("_disposition") if official_rec else finals.get(p), origin, session, official_rec)
        index[p] = len(recs)
        recs.append(rec)
        if p in book:
            texts[p] = {"statement": book[p][0], "label": f"From the {LABEL[book[p][1]]}'s Summary of Legislation."}
        elif p in staff:
            texts[p] = staff[p]
        elif p in leads:
            texts[p] = leads[p]
    json.dump(texts, open(os.path.join(P.DATA, f"texts_{session}.json"), "w"), ensure_ascii=False)
    recs, index = twins(session, recs, index)
    settle(recs, folder(session))  # bills with no history yet: never dated in the future (states/undated.py)
    return recs, index, fetched, {"SENATE": [], "ASSEMBLY": []}


# ---- Identical House and Senate bills as one record (2026-12-02, as Florida's substitutions: states/twins.py's pair_up()).
# Arizona's members often file the same bill in both houses, and the Legislature's record names the pair when one house
# passes the other's in place of its own: a house may substitute an identical bill of the other house for its own on
# third reading (the bill list's SubstBill and SubstBill2, the two numbers, on both bills; FinalDisposition "Substituted
# House Bill on Third Reading" on the one that stops). Only those pairs are joined: the record names them, so no text is
# compared (www.azleg.gov's texts are at its 120-second crawl delay, spent on agendas and summaries). A strike-everything
# amendment can't make two different bills a pair: they are the same bill when one is substituted for the other. The
# budget's feed bills, filed in both houses, are joined only where one was substituted. 2025-26 from the session's own
# list (fetch_azleg.py); 2023-24, Open States' copies, from the list's "subst" kept beside its chapters.
def substitutions(session):
    """Bill number -> the numbers the Legislature's bill list names as substituted for it, or it for them."""
    base = os.path.join(P.DATA, "azleg_api", str(session))
    try:
        got = json.load(open(os.path.join(base, "chapters.json"))).get("subst")
        if got is not None:
            return got
    except (OSError, ValueError):
        pass
    try:
        return {x["Number"]: sorted({x.get("SubstBill") or "", x.get("SubstBill2") or ""} - {"", x["Number"]})
                for x in json.load(open(os.path.join(base, "list.json")))}
    except (OSError, ValueError, KeyError):
        return {}


def twins(session, recs, index):
    """(A substitution whose two bills' titles share almost nothing is left apart: HB 2826 of 2023, the health boards'
    continuation, was substituted for SB 1075, the optometry board's alone, after a committee amended SB 1075 to match;
    the two proposals as filed weren't the same.)"""
    from states import twins as TW
    words = TW.words_of(recs, index)
    links = {p: [q for q in qs if q in index and TW.alike(words[p], words[q]) >= TW.UNLIKE]
             for p, qs in substitutions(session).items() if qs and p in index}
    return TW.pair_up("az", session, links, recs, index)


def agendas(session):
    """Bills on upcoming standing committee agendas (states/az/azleg.py's agendas(), from www.azleg.gov's agenda PDFs):
    bill -> [["House Education", "2026-02-17T14:00:00"], ...], meetings from today on."""
    try:
        got = json.load(open(os.path.join(folder(session), "agendas.json")))
    except (OSError, ValueError):
        return {}
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {k: [e for e in v if e[1][:10] >= today] for k, v in got.items()}
    return {k: v for k, v in out.items() if v}


def parties(session, recs):
    return {k: v for k, v in _PARTIES.get(session, {}).items() if v in ("D", "R")}


def _vname(name):
    """"House Health & Human Services" -> "house health and human services" (for matching the archive's names)."""
    return " ".join(re.sub(r"[^a-z ]", " ", name.lower().replace("&", " and ")).split())


def videos(session):
    """Recordings of the committee meetings whose agenda listed a bill (its History's "Video"): states/az/azleg.py's
    videos() keeps www.azleg.gov's archived meetings (day, "House Education", the Legislature's player
    /videoplayer/?eventID=...) and, from the agendas, past meetings and their bills (met.json, from 2026-12-03 on):
    bill -> [["2027-02-17", "House Education", "https://www.azleg.gov/videoplayer/?eventID=2027021012"]], only where
    the archive has one recording of that committee that day."""
    try:
        rows = json.load(open(os.path.join(P.DATA, "azleg", "videos.json"))).get("rows") or []
        met = json.load(open(os.path.join(folder(session), "met.json")))
    except (OSError, ValueError):
        return {}
    rec = {}
    for d, name, ev in rows:
        rec.setdefault((d, _vname(name)), []).append(f"https://www.azleg.gov/videoplayer/?eventID={ev}")
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    out = {}
    for bill, meets in met.items():
        for name, when in meets:
            urls = rec.get((when[:10], _vname(name))) or []
            if when[:10] < today and len(urls) == 1 and [when[:10], name, urls[0]] not in out.setdefault(bill, []):
                out[bill].append([when[:10], name, urls[0]])
    return {k: sorted(v) for k, v in out.items() if v}

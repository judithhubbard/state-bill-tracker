#!/usr/bin/env python3
"""Turn data/bills_<session>.json files (from fetch_bills.py) into tracker pages,
site/<session>.html: tracker.html with that session's bill data embedded in it.

Pairs Senate and Assembly versions of the same bill, works out how far each pair got,
tags each pair with topics based on committees and the laws it amends, and links each
bill to its versions in earlier and later sessions (the API's "previous versions").

Usage: python3 build_data.py            builds every session found in data/
       python3 build_data.py 2025       builds just that session's page (still reads
                                        the other sessions for bill histories)
       python3 build_data.py --github _site
                                        builds the GitHub Pages version into _site/:
                                        index.html for the current session, <year>.html
                                        for the others, linked to each other
       --state nj                       builds another state's pages (default: ny), using
                                        states/<state>/; its data is in the profile's DATA
                                        folder and its pages go in site/<state>/
"""
import base64, contextlib, glob, gzip, hashlib, importlib, inspect, json, os, re, sys
from fetch_contacts import committee_key, name_key, senate_url
from collections import Counter, defaultdict
from stages import STAGE_LABEL, rank, unsigned, has_signature

ARGS = sys.argv[1:]
STATE = "ny"
if "--state" in ARGS:
    i = ARGS.index("--state")
    STATE = ARGS[i + 1]
    del ARGS[i:i + 2]
# The state's settings and wording, as P.<name>.
P = importlib.import_module(f"states.{STATE}.profile")
# GOVERNORS can list a governor-elect, dated the day they take office: "the governor" is whoever holds office today
# (governors.py), never the list's last entry.
import governors
import next_session  # the 2027 pages' balance of power
import photos  # legislators' photos where the state's own files have none (data/<state>/photos.json)
P.GOV_SINCE = governors.in_office(P)[1]
governors.apply_leaders(P)  # chosen next leaders (LEADERS_NEXT), from their first day
# The governor's page's folder: /<st>/governor/ (Congress: /us/president/, states/legislatures.json's "executive").
GOV_SLUG = (json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", "legislatures.json")))["states"]
            .get(STATE, {}).get("executive") or "Governor").lower()
# Governors' (and the President's) photos, from Wikimedia Commons (tools/governor_photos.py, weekly): {state: {full name:
# {"src", "author", "license", ...}}}. The page shows the photo of whoever is in office on the build day.
GOV_PHOTOS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", "governor_photos.json")
GOV_PHOTOS = json.load(open(GOV_PHOTOS_PATH)).get(STATE, {}) if os.path.exists(GOV_PHOTOS_PATH) else {}


def gov_photo(name):
    """{"photo": thumbnail address, "photoBy": its credit} for the governor's card, or {} without one."""
    p = GOV_PHOTOS.get(name)
    if not p or not p.get("src", "").startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")):
        return {}
    lic = p.get("license") or ""
    by = "" if lic.lower() in ("public domain", "cc0") or not p.get("author") else p["author"]
    return {"photo": p["src"], "photoBy": "Photo: " + ", ".join(x for x in (by, lic, "via Wikimedia Commons") if x)}
# The code that reads the state's own data and turns it into bill records (C.load_session).
C = importlib.import_module(f"states.{STATE}.convert")
# The places a bill is only about, from its title, where the converter gives none (every state but New York, whose
# converter ties bills to its counties itself): states/places.py, with the state's counties from the Census Bureau as
# the places "Hide bills about other places" can name (P.COUNTIES; the visitor's town in "Find your legislators" is
# tied to its counties too: DATA.townCounties).
from states import places as PLACES
from states import lead_first as LF  # (drop_repeats(): bill_texts())
from states import referred as REFERRED  # (laws referred to the voters: compute())
from states import allcaps as ALLCAPS  # (titles in capitals shown in sentence case: caps_fix())
from states import special as SP_  # (the light files' special-session bills)
from states import names as NAMES  # (light files read with their names put right: load_light())
if STATE not in ("ny", "us", "dc") and PLACES.table(STATE)[0]:  # (New Jersey's own list, bare names, is for its towns.py)
    P.COUNTIES = PLACES.table(STATE)[0]

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "tracker.html")
SITE = os.path.join(HERE, "site", P.SITE_DIR)
# Published URL of each session's page, filled in after the first publish of each.
URLS_FILE = os.path.join(HERE, "artifact_urls.json")

# Results of the slow, pure steps (issue matching, similar bills ...), kept between builds and keyed by everything they're
# worked out from, so a build whose data or rules haven't changed reuses them: BUILD_CACHE/<state>/ (build_site.sh keeps it
# in $BUILT/cache, which publish.yml carries from run to run; locally .build-cache/). A missing or unreadable cache only
# makes the build slower. BUILD_CACHE=off works everything out and keeps nothing.
CACHE_DIR = None if os.environ.get("BUILD_CACHE") == "off" else \
    os.path.join(os.environ.get("BUILD_CACHE") or os.path.join(HERE, ".build-cache"), STATE)


def file_hash(*paths):
    h = hashlib.sha256()
    for p in paths:
        with open(p, "rb") as f:
            h.update(f.read())
        h.update(b"\0")
    return h.hexdigest()[:16]


def cached_json(name, version):
    """The saved results under name if they were made by this version of the code, else {}."""
    if not CACHE_DIR:
        return {}
    try:
        with gzip.open(os.path.join(CACHE_DIR, name + ".json.gz"), "rt", encoding="utf-8") as f:
            saved = json.load(f)
        return saved["m"] if saved.get("v") == version else {}
    except (OSError, ValueError, KeyError, EOFError):
        return {}


def save_cached_json(name, version, results):
    if not CACHE_DIR:
        return
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        tmp = os.path.join(CACHE_DIR, f"{name}.json.gz.{os.getpid()}")
        with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=3) as f:
            json.dump({"v": version, "m": results}, f, separators=(",", ":"), ensure_ascii=False)
        os.replace(tmp, os.path.join(CACHE_DIR, name + ".json.gz"))
    except OSError as e:
        print(f"   (cache {name} not saved: {e})")


# Sessions whose first copy is still downloading (data/<state>/incomplete_<session>: an older year added back to the
# window, states/window.py) are left out until it's finished.
SESSIONS = importlib.import_module("states.window").shown(P.DATA, C.sessions())
# Light history (states/LIGHT.md; the owner's decision, 2026-11-24): sessions older than the state's first full one, kept
# as each bill's outcome in data/<state>/light_<session>.json.gz. They count in the Statistics tab, Trends, the sessions
# table, /compare/ and the issue pages' earlier years (write_light_issues(): an issues file each, its bills linking to the
# legislature's own pages), but make no page, search entry or status file (they're never in SESSIONS). LIGHT: those
# sessions (and, by cycle, their cycles); LIGHT_PARTIES: each one's sponsors' parties, from the file's header.
LIGHT, LIGHT_PARTIES, LIGHT_LACKS = set(), {}, {}
# A clerk's test entry, not a bill ("Test HB9000", "Test Test Test", "JUST A TEST"): left out of the light records here
# and of LegiScan's full sessions in states/legiscan_convert.py's test_bill() (the same pattern; test/data_check.py checks).
TEST_TITLE = re.compile(r"\s*(?:just a )?test(?:\s+(?:test|bill|[A-Z]{1,4} ?\d+|\d+))*\s*", re.I)
LIGHT_FIELDS = {"summary": "", "stage": 0, "passedS": False, "passedA": False, "passedIn": "", "first": "", "last": "",
                "firstComms": [], "commFate": "none", "comms": [], "topics": [], "mainTopic": None, "chapter": None, "cosp": 0,
                "prev": [], "veto": 0, "votes": [], "laws": [], "places": [], "memo": None}


def light_plausible(path):
    """Whether a light session's outcomes can be right: in a two-house legislature, a session with laws has bills that
    passed one house only. Open States' older records read by states/openstates_records.py before its fix gave none
    (Texas 2019: 1,285 laws, no bill past one house, 2026-11-25), and such a session stays off the site until it's read
    again (with the sessions before it: the run back from the first full session stops there)."""
    try:
        bills = json.load(gzip.open(path, "rt", encoding="utf-8")).get("bills") or []
    except (OSError, ValueError):
        return False
    # A session with a sliver of the state's usual bills is a partial source file, not a short session (Virginia 2022 from
    # the legacy LIS: 49 bills, its BILLS.CSV 363 rows of about 2,800, 2026-11-30). Short and fiscal sessions run 10% or
    # more of the usual count (Oregon's 237 of 2,434, Arkansas's 188 of 970), so the line is 5% of the median.
    others = []
    for q in glob.glob(os.path.join(os.path.dirname(path), "light_*.json.gz")):
        if q != path:
            try:
                others.append(len(json.load(gzip.open(q, "rt", encoding="utf-8")).get("bills") or []))
            except (OSError, ValueError):
                pass
    if len(others) >= 2 and len(bills) < 0.05 * sorted(others)[len(others) // 2]:
        print(f"   light {os.path.basename(path)}: {len(bills)} bills against the usual {sorted(others)[len(others) // 2]}: left out (a partial file)")
        return False
    laws = sum(1 for r in bills if r.get("stage") == 5)
    one = sum(1 for r in bills if (r.get("stage") or 0) < 3 and (r.get("passedS") or r.get("passedA")))
    if STATE not in ("ne", "dc") and len(bills) > 300 and laws > 50 and not one:
        print(f"   light {os.path.basename(path)}: {laws} laws but no bill past one house only: left out until read again")
        return False
    # A finished session has nothing left on the governor's desk: many there means the records stop short of the
    # outcomes (Open States' Virginia 2018: 382 bills past both houses, 282 approvals recorded; 2026-11-25).
    waiting = sum(1 for r in bills if r.get("stage") in (3, 4) and "const" not in (r.get("topics") or []) and not r.get("ballot"))
    if laws > 50 and waiting > 0.15 * (laws + waiting):
        print(f"   light {os.path.basename(path)}: {waiting} bills past both houses with no outcome against {laws} laws: left out")
        return False
    return True


# Titles, summaries and "What it does" written in capitals, shown in sentence case (the owner, 2026-12-04;
# states/allcaps.py): every full session's records in compute(), the light records in load_light(). The fixer learns the
# state's names from its full sessions' mixed-case text (CAPS_FROM, set by compute()), so it's made once, when first
# needed.
CAPS_FROM, _CAPS = {}, []


def caps_fix(recs):
    """recs' text in capitals put in sentence case in place (the originals kept as titleCaps ...); titles changed."""
    if not any(ALLCAPS.needs_fix(r.get(k)) for r in recs for k in ("title", "summary", "what", "aka")):
        return 0
    _caps_ready(recs)
    return ALLCAPS.fix_records(_CAPS[0], recs)


def caps_text(text, r):
    """A text shown with record r ("What it does") with each paragraph in capitals put in sentence case."""
    if not ALLCAPS.is_caps(text, 6) and not any(ALLCAPS.is_caps(x) for x in text.split("\n")):
        return text
    _caps_ready([r])
    hints = ALLCAPS.hints_of(r)
    return "\n".join(_CAPS[0].fix(x, hints) for x in text.split("\n"))


def _caps_ready(recs):
    if not _CAPS:
        _CAPS.append(ALLCAPS.state_fixer(STATE, P, C, [r for s in sorted(CAPS_FROM) for r in CAPS_FROM[s][0]] or recs))


def light_hook():
    """The state's light-history hook (states/<st>/light.py), or None."""
    try:
        return importlib.import_module(f"states.{STATE}.light")
    except ImportError:
        return None


def load_light(skip=None):
    """{session: (records, number -> index, fetched, {})} for each light session before the first full one, back without a gap.
    With skip (the sessions that run gave), the others before the first full one, past a gap: the issue pages' earlier
    years read each year on its own, so a gap doesn't matter there (Colorado's light history ends with 2022 and its pages
    begin with 2024), while the statistics would pool the sessions as if they followed each other. Those aren't in LIGHT."""
    out = {}
    first = min(SESSIONS) if SESSIONS else None
    have = {int(m.group(1)): p for p in glob.glob(os.path.join(P.DATA, "light_*.json.gz"))
            if (m := re.search(r"light_(\d{4})\.json\.gz$", p))}
    # Only an unbroken run back from the first full session (one every YEARS): a gap (Wyoming's 2017-2023 still to
    # come) would pool far-apart sessions as if they followed each other.
    run, s = [], (first - YEARS if first else None)
    while s in have and light_plausible(have[s]):
        run.append(s)
        s -= YEARS
    if skip is not None:
        run = [x for x in have if first and x < first and x not in skip and light_plausible(have[x])]
    for s in sorted(run):
        path = have[s]
        # (Names written suffix first, Congress's "Jr. Donald S. Beyer", put right: states/names.py, as states/light.py reads it.)
        d = NAMES.fix_light(json.load(gzip.open(path, "rt", encoding="utf-8")))
        recs = []
        for r in d.get("bills") or []:
            if TEST_TITLE.fullmatch(r.get("title") or ""):
                continue  # a clerk's test entry ("Test HB9000": Oklahoma's HB 9000-9009 of 2019; docs/data-traps.md)
            r = {**LIGHT_FIELDS, **r}
            r["keyDates"] = (list(r.get("keyDates") or []) + [""] * 7)[:7]
            r["summary"] = r["summary"] or ""
            r["topics"] = r["topics"] or []
            r["firstComms"] = [tuple(x) for x in r["firstComms"] or []]
            r["vers"] = [{"cosponsors": [], "actions": [], "district": None, **v} for v in r.get("vers") or []]
            # (A state may redo what its light files hold as shown on the page: Alaska's titles, 2026-11-26.)
            if hasattr(C, "light_record"):
                r = C.light_record(r)
            if not r["topics"]:
                r["topics"] = light_topics(r)
            recs.append(r)
        recs = SP_.mark_light(STATE, s, recs)  # (special sessions' bills, out of the statistics: states/special.py)
        # (A state that makes identical bills one record pairs its light history the same way: Virginia's.)
        if hasattr(C, "light_twins"):
            recs = C.light_twins(s, recs)
        fixed = caps_fix(recs)
        if fixed:
            print(f"   light {s}: {fixed} titles in capitals shown in sentence case")
        out[s] = (recs, {n: i for i, r in enumerate(recs) for n in r["nums"]}, d.get("fetched", ""), {})
        if skip is None:
            LIGHT.add(s)
        LIGHT_LACKS[s] = sorted(d.get("lacks") or [])
        LIGHT_PARTIES[s] = {(h, n): p for h, n, p in d.get("parties") or [] if p in ("D", "R")}
    return out


# Committee name words -> topic, for older sessions' bills with no topic (2026-11-30: a third or more of IL, MA, CO, AR, AZ
# light bills had none, their committees renamed since or written differently, "The Judiciary"). Tried after the state's own
# COMMITTEE_TOPICS (matched inside the name, as Michigan's converter does) and before its title words. Committees that
# take every kind of bill (Rules, Ways and Means, Appropriations, Finance, Bills in the Third Reading) say nothing.
COMMITTEE_WORDS = [
    (r"judiciary|criminal|corrections|public safety|homeland|law enforcement|courts?\b", "safety"),
    (r"mental health|substance|public health|health|medicaid|hospital", "health"),
    (r"education|schools?\b|higher ed|universit|colleges?\b", "edu"),
    (r"housing", "housing"),
    (r"agricultur|farm|food|rural", "ag"),
    (r"environment|natural resources|energy|conservation|wildlife|fish|water|climate", "env"),
    (r"transportation|highways?|motor vehicles|aviation", "transp"),
    (r"labor|workforce|employment|unemployment", "labor"),
    (r"\btax|revenue|taxation", "tax"),
    (r"municipal|local government|counties|cities|urban affairs|regional government", "local"),
    (r"children|famil|human services|social services|seniors?\b|elder|aging|veterans|disabilit", "human"),
    (r"election|ethics|government operations|state administration|oversight|state affairs|state government|"
     r"administrative|redistricting|federal affairs|government transparency", "gov"),
    (r"commerce|business|consumer|insurance|banking|financial services|economic development|licens|utilities|"
     r"telecommunications|technology|tourism|gaming|alcohol|liquor", "biz"),
]
# (Added 2026-12-01, each read on a sample of the bills it gave a topic: "liquor" (Pennsylvania's Liquor Control, 30 of
# 30), "government transparency" (Texas's Government Transparency & Operation, 20 of 20). Read and left out: Maryland's
# Judicial Proceedings and Michigan's Law and Justice (civil law, corporations, open meetings: about half "safety"),
# West Virginia's Government Organization (boards, broadband, jobs: about 60% "gov").)


def light_topics(r):
    """Topics for an older-session bill its file gave none: from its committees (the state's own table matched inside
    the name, then COMMITTEE_WORDS), else the state's title words (P.TOPIC_WORDS) over its title and summary."""
    comms = [c for _, c, *_ in (r.get("firstComms") or [])] + [x.split(" · ", 1)[-1] for x in (r.get("comms") or [])]
    table = getattr(P, "COMMITTEE_TOPICS", None) or {}
    keys = sorted(table, key=len, reverse=True)
    out = []
    for c in comms:
        low = (c or "").lower()
        hit = next((table[k] for k in keys if k.lower() in low), None)
        if not hit:
            hit = next((t for rx, t in COMMITTEE_WORDS if re.search(rx, low)), None)
        if hit and hit in (getattr(P, "TOPICS", None) or {}) and hit not in out:
            out.append(hit)
    if out:
        return out[:2]
    words = getattr(P, "TOPIC_WORDS", None) or {}
    text = f"{r.get('title') or ''} {(r.get('summary') or '')[:300]}"
    return [k for k, rx in words.items() if k != "const" and rx.search(text)][:2]


REFILED = {}  # (session, record index) -> (session, record index): its newest version filed again (refiled_links())
REFILED_NAMED = {}  # the same keys -> whether the legislature's own record names the earlier bill (refiled.named_by())
REFILED_BY = {}  # the same keys -> who filed it again when not the old bill's lead sponsor ("Rep. McClain"), else ""


def refiled_links(loaded, hist, entry):
    """Filed again (2026-12-07, the owner's; refiled.py): each bill that died with its session and was introduced again in
    the next under a new number, from the links above (and the same sponsor's same title the converter didn't link:
    refiled.found(), added to the links both ways). Each such link is marked on both bills' entries with a sixth item, 1
    (the panel's "Filed again as HB 123 in 2027–28", the watchlist's "back this session" box), and REFILED keeps each
    old bill's newest version (a version that died and was filed again in turn is followed), the status rows' later
    version: Your bills' and the shared lists' "Filed again as ..." line."""
    import refiled as RF
    recs = {s: loaded[s][0] for s in SESSIONS}
    links = {s: {i: {k for k in hist[s][i] if isinstance(k[1], int) and k[0] > s} for i in list(hist[s])} for s in SESSIONS}
    hops, why = RF.one_hop(recs, links)
    # (On the old bill's entry, who filed it again when that's another member: "Rep. McClain", in place of the 1; the
    # owner, 2026-12-08.)
    for (s, i), (t, j) in hops.items():
        for (a, x), (b, y) in (((s, i), (t, j)), ((t, j), (s, i))):
            e = hist[a][x].setdefault((b, y), entry(b, y))
            e[5:] = [(b > a and RF.by_whom(recs[a][x], recs[b][y], TITLES)) or 1]
    REFILED.clear()
    REFILED.update(RF.chain(hops, recs))
    REFILED_BY.clear()
    REFILED_BY.update({k: RF.by_whom(recs[k[0]][k[1]], recs[v[0]][v[1]], TITLES) for k, v in REFILED.items()})
    # (For the emails, write_refiled(): whether every step of the way is the legislature's own record of it, named_by().)
    REFILED_NAMED.clear()
    for k, end in REFILED.items():
        at, named = k, True
        while at != end:
            named = named and RF.named_by(recs[at[0]][at[1]], at[0], recs[hops[at][0]][hops[at][1]], getattr(P, "PREV_NAMED", False))
            at = hops[at]
        REFILED_NAMED[k] = named
    by = Counter(s for s, _ in hops)
    if hops:
        print(f"   filed again: {', '.join(f'{s}: {n}' for s, n in sorted(by.items()))} (left out: {why['law']} laws, "
              f"{why['carried']} carried over, {why['several']} with several new versions, {why['unsure']} unsure; "
              f"{why['found']} found by sponsor and title)")


def link_light(loaded, hist, light):
    """Earlier versions in the light session just before the first full one, where the converter names none there (its
    links reach only sessions it reads): the bill by a prime sponsor of the same surname whose title shares the most words
    with this one's, at least three in four of the two titles' words together, and more than any other bill of theirs.
    Not stock titles ("Generally revise ... laws", appropriations) of four words or fewer, nor an earlier bill that became
    law or a budget bill (they come back every session as new bills). Shown as a version with no
    page, its outcome from the light file."""
    if not light or not SESSIONS:
        return
    first = min(SESSIONS)
    ls = max(light)
    if any(ps == ls for r in loaded[first][0] for ps, _ in r["prev"]):
        return
    stop = {"a", "an", "the", "of", "to", "and", "for", "in", "on", "act", "bill", "relating", "related", "laws", "law",
            "generally", "revise", "revising", "provide", "providing", "establish", "create", "certain"}
    words = lambda r: set(re.findall(r"[a-z0-9]+", r["title"].lower())) - stop
    stock = lambda r: len(r["title"].split()) <= 4 and re.match(r"(?i)(generally )?revise|(general )?appropriat", r["title"])
    who = lambda r: (name_key((r["vers"][0].get("sponsor") if r["vers"] else "") or "").split() or [""])[-1]
    by = defaultdict(list)
    # (As Montana's converter: never a bill that became law or a budget bill, which come back every session as new bills.)
    for j, r in enumerate(light[ls][0]):
        if not stock(r) and who(r) and r["stage"] != 5 and not r.get("budget"):
            by[who(r)].append((j, words(r)))
    linked = 0
    for i, r in enumerate(loaded[first][0]):
        w = words(r)
        if stock(r) or len(w) < 3 or not who(r):
            continue
        sc = sorted(((len(w & x) / len(w | x), j) for j, x in by.get(who(r), [])), reverse=True)
        if not sc or sc[0][0] < 0.75 or (len(sc) > 1 and sc[1][0] == sc[0][0]):
            continue
        o = light[ls][0][sc[0][1]]
        hist[first][i][(ls, "light")] = [ls, " / ".join(o["nums"]), o["stage"], o["chapter"] or 0, 0]
        linked += 1
    print(f"   light history: {linked} bills of {first} linked to their versions in {ls}")


# The lower house's letter ("A" for an Assembly, "H" for Virginia's House of Delegates) and members' titles.
LOW = getattr(P, "LOWER", "A")
TITLES = getattr(P, "TITLES", {"S": "Sen.", LOW: "Asm."})
# How many years a session runs (two in New York and New Jersey, one in Virginia).
YEARS = getattr(P, "YEARS", 2)


def span(s):
    """A session's years: the profile's session_years(s) where they differ (New York City's 2022-23, 2024-25, then
    2026-29, 2026-12-20), else YEARS (the longest, for the monthly tables)."""
    return P.session_years(s) if hasattr(P, "session_years") else YEARS


# The Timing chart's months (insights' month_counts()): a session's first month, its length in months (Chicago's terms,
# May to April, four years though they touch five calendar years), and the months kept after its end.
MONTH_START = getattr(P, "MONTH_START", 1)
MONTHS_AFTER = 6


def session_months(s):
    return P.session_months(s) if hasattr(P, "session_months") else 12 * span(s)
# The current session by the calendar (P.session_of), as the workflow works it out,
# or the newest one downloaded if that hasn't started yet. A later session in data/ is upcoming:
# its prefiled bills get their own page before it opens.
def _current():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    by_date = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
    return max([s for s in SESSIONS if s <= by_date] or SESSIONS)
CURRENT = _current() if SESSIONS else None
GITHUB = None
if "--github" in ARGS:
    i = ARGS.index("--github")
    GITHUB = os.path.abspath(ARGS[i + 1])
    del ARGS[i:i + 2]
ONLY = [int(a) for a in ARGS] or SESSIONS


def drop_sessions(gone):
    """Leave out sessions found empty (compute()'s `empty_new()`): the current session is then the newest left that has
    started, so the main page stays the earlier session's until the new one lists bills."""
    global CURRENT
    for s in gone:
        for lst in (SESSIONS, ONLY):
            if s in lst:
                lst.remove(s)
    CURRENT = _current() if SESSIONS else None


def empty_new(loaded):
    """A current or upcoming session with no bills yet (opening day, before the first bills are numbered; a folder a
    download made before the list had anything), while an earlier session has some: left out of the build, so the site
    keeps the earlier session as its main page instead of an empty one (2026-12-01; states/window.py's `opening()` keeps
    the download from holding the state back meanwhile)."""
    have = [s for s in SESSIONS if loaded[s][0]]
    return [s for s in SESSIONS if CURRENT is not None and s >= CURRENT and not loaded[s][0] and any(h < s for h in have)]


_CALENDAR = os.path.join(P.DATA, "session_calendar.json")
SESSION_END = json.load(open(_CALENDAR))["end"] if os.path.exists(_CALENDAR) else {}


_OFFICE_PLACES = None


def office_counties(phones):
    """A legislator's phones ([office town, number]) with the counties each office's town is in, as a third field
    ([town, number, [county, ...]]), so the page can give the visitor the office nearest them (2026-12-04, the owner:
    Sen. Webb's Ithaca office for a Tompkins County visitor, not her first-listed Binghamton one). Towns from the state's
    places list (New York's P.PLACE_COUNTIES) or its towns list ([name, county, ...]); a town not found keeps two fields."""
    global _OFFICE_PLACES
    if not phones:
        return phones
    if _OFFICE_PLACES is None:
        _OFFICE_PLACES = {}
        if getattr(P, "PLACE_COUNTIES", None):
            _OFFICE_PLACES = {k.lower(): list(v) for k, v in P.PLACE_COUNTIES.items()}
        elif os.path.exists(getattr(P, "TOWNS_PATH", "") or ""):
            try:
                for t in json.load(open(P.TOWNS_PATH)):
                    if isinstance(t, list) and len(t) > 1 and isinstance(t[1], str) and t[1]:
                        _OFFICE_PLACES.setdefault(str(t[0]).lower(), []).append(t[1])
            except (OSError, ValueError):
                pass
    out = []
    for ph in phones:
        town = re.sub(r"\s*\(.*?\)|\b(?:district|satellite|main|legislative)?\s*office\b", "", str(ph[0]), flags=re.I).strip(" ,-").lower()
        cs = _OFFICE_PLACES.get(town)
        out.append([ph[0], ph[1], cs] if cs and len(ph) == 2 else list(ph))
    return out


def town_counties():
    """For each town in the state's towns list, its counties as indexes into P.COUNTIES ([] when not known)."""
    towns = json.load(open(P.TOWNS_PATH))
    got, idx = PLACES.town_counties(STATE, towns), {c: i for i, c in enumerate(P.COUNTIES)}
    return [[idx[c] for c in got.get(f"{t[0]}|{t[1] if len(t) > 1 else ''}", []) if c in idx] for t in towns]


def narrow_bill(r):
    """About one place, person or group, or a naming: the bills the "leave out narrow bills" switches drop."""
    return bool(r["narrow"] or r["places"])


def analytics_tags():
    """Visit counters for the public site once launched; none for the preview or local test builds."""
    import site_meta
    if not (site_meta.launched() and P.SITE_URL.startswith(P.PUBLIC_URL.rstrip("/"))):
        return ""
    tags = ""
    if P.CF_ANALYTICS_TOKEN:
        tags += ('<script defer src="https://static.cloudflareinsights.com/beacon.min.js" '
                 f'data-cf-beacon=\'{{"token": "{P.CF_ANALYTICS_TOKEN}"}}\'></script>\n')
    code = P.GOATCOUNTER_CODE or site_meta.GOATCOUNTER
    if code:
        tags += site_meta.counter_tag(code)
    return tags


# Until launch every page asks search engines not to list it; LAUNCHED=1 (build_site.sh's setting) drops the tag.
ROBOTS_META = "" if os.environ.get("LAUNCHED", "0") == "1" else '<meta name="robots" content="noindex, nofollow">\n'


def page_meta(title, desc, path=""):
    """A public page's description, link preview tags and canonical link (site_meta.py); path is the page's address
    within the state's folder ("", "2023.html", "watchlist/")."""
    import site_meta
    # (The state's own card, /cards/<st>.png (tools/state_cards.sh), not the site's: a legislator's or a state's page shared
    # on social media shows which state it is; 2026-12-12, the owner's Bluesky post of a member's page.)
    card = site_meta.root() + f"cards/{STATE}.png"
    # (Cloudflare Pages serves "2023.html" at "2023" and redirects the first there (308), and the sitemap lists "2023":
    # the canonical says the same, 2026-12-14, Search Console's "Alternate page with proper canonical tag".)
    if path.endswith(".html") and "/" not in path:
        path = path[: -len(".html")]
    # (A state's own page and its sessions' pages: their place in the site, State Bill Tracker > the state, as
    # breadcrumbs for search results; 2026-12-14, Bing's "No markup found". Person pages have person_ld().)
    crumbs = ""
    if "/" not in path:
        from urllib.parse import urljoin
        state_url = site_meta.state_root(P.PUBLIC_URL, P.SITE_URL)
        items = [("State Bill Tracker", urljoin(state_url, "../")), (P.STATE_NAME, state_url)]
        if path:
            try:
                label = P.session_label(path)
            except Exception:
                label = path
            items.append((f"{P.STATE_NAME} {label}", state_url + path))
        crumbs = ('<script type="application/ld+json">' + json.dumps(
            {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i, "name": nm, "item": u} for i, (nm, u) in enumerate(items, 1)]},
            ensure_ascii=False).replace("<", "\\u003c") + "</script>\n")
    return (crumbs + f'<meta name="description" content="{site_meta.attr(desc)}">\n'
            + site_meta.tags(title, desc, site_meta.state_root(P.PUBLIC_URL, P.SITE_URL) + path, image=card,
                             alt=P.SITE_NAME))


def person_ld(who, slug):
    """Structured data for a legislator's or the governor's page (2026-12-14): a Person who is a member of the legislature,
    and the page's place in the site (State Bill Tracker > the state > them), which search results show as breadcrumbs.
    who: "Sen. Lea Webb", "Governor Kathy Hochul"."""
    import site_meta
    from urllib.parse import urljoin
    state_url = site_meta.state_root(P.PUBLIC_URL, P.SITE_URL)
    url = state_url + f"{slug}/"
    title, _, name = who.partition(" ")
    person = {"@context": "https://schema.org", "@type": "Person", "@id": url, "url": url, "name": name or who,
              "honorificPrefix": title if name else "",
              ("worksFor" if slug in ("governor", "mayor", "president") else "memberOf"):
                  {"@type": "GovernmentOrganization",
                   "name": P.STATE_NAME if slug in ("governor", "mayor", "president") else P.LEGISLATURE}}
    if not person["honorificPrefix"]:
        del person["honorificPrefix"]
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "State Bill Tracker", "item": urljoin(state_url, "../")},
        {"@type": "ListItem", "position": 2, "name": P.STATE_NAME, "item": state_url},
        {"@type": "ListItem", "position": 3, "name": who, "item": url}]}
    dump = lambda o: json.dumps(o, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{dump(person)}</script>\n<script type="application/ld+json">{dump(crumbs)}</script>\n'


def state_words():
    """"Wyoming bills" (or "Bills in Congress") for link previews' titles."""
    return "Bills in Congress" if P.STATE_NAME == "Congress" else f"{P.STATE_NAME} bills"


def asset_file(text, kind, ext):
    """Writes text as <GITHUB>/assets/<kind>.<hash>.<ext> and returns its address on the site, /assets/<name>.
    tracker.html's styles and scripts are the same in every state, so each name is the same for all of them: build_site.sh
    moves each state's assets/ to the site's top (one copy for the site, kept by browsers for good: _headers), and a page
    is only its own markup and data tags. Named by their contents, as the data files are."""
    from urllib.parse import urljoin, urlparse
    name = f"{kind}.{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}.{ext}"
    folder = os.path.join(GITHUB, "assets")
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        os.makedirs(folder, exist_ok=True)
        with open(path + f".{os.getpid()}", "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(path + f".{os.getpid()}", path)
    # (The site's top is one level above the state's folder: SITE_URL is SITE_BASE/<state>/.)
    return urlparse(urljoin(P.SITE_URL, "../assets/" + name)).path


def github_page(html, meta=""):
    """Claude artifacts get a document skeleton added when published; GitHub Pages doesn't. meta: page_meta()'s tags.
    The page's styles and shared scripts go in files (asset_file()); the state's profile, the data tag and the page's
    markup stay in it. The Claude copies keep everything inline."""
    import site_meta
    from urllib.parse import urljoin
    # The links to the front page and About show from the start (the page would set them once loaded: they mustn't
    # push the title down).
    nav = ('<nav class="home-link" id="siteNav" aria-label="Site" hidden><a id="siteHome" href="../">&larr; State Bill Tracker</a>'
           '<a id="siteYours" href="../your-bills/">Your bills</a><a id="siteReps" href="../your-legislators/">Your legislators</a><a id="siteAboutTop" href="../about/">About</a></nav>')
    assert nav in html, "tracker.html's site links changed: update github_page()"
    # (The footer's link to the list of members, legislators_page(): what the state calls them.)
    html = html.replace('id="siteLegs" href="legislators/">Legislators</a>', f'id="siteLegs" href="legislators/">{members_word()}</a>', 1)
    html = html.replace('id="siteLegs" href="../legislators/">Legislators</a>', f'id="siteLegs" href="../legislators/">{members_word()}</a>', 1)
    html = html.replace(nav, f'<nav class="home-link" id="siteNav" aria-label="Site"><a id="siteHome" href="{html_escape(urljoin(P.SITE_URL, "../"))}">&larr; State Bill Tracker</a>'
                        f'<a id="siteYours" href="{html_escape(urljoin(P.SITE_URL, "../your-bills/"))}">Your bills</a>'
                        f'<a id="siteReps" href="{html_escape(urljoin(P.SITE_URL, "../your-legislators/"))}">Your legislators</a>'
                        f'<a id="siteAboutTop" href="{html_escape(urljoin(P.SITE_URL, "../about/"))}">About</a></nav>', 1)
    split = html.index('<div class="wrap">')
    # tracker.html's styles (with rows.css), in the head as before: a file now, render-blocking like the inline styles.
    s0 = html.index("<style>")
    assert s0 < split, "tracker.html's styles moved: update github_page()"
    s1 = html.index("</style>", s0) + len("</style>")
    # The fonts are the site's own (site_fonts.py): their rules lead the styles, and the files go in assets/fonts/, beside
    # the styles' file (fonts/... from /assets/app.<hash>.css). tracker.html's Google Fonts lines are for the Claude copies.
    import site_fonts
    google = site_fonts.google_link(html)
    assert google.end() <= s0, "tracker.html's Google Fonts lines moved: update github_page()"
    site_fonts.install(os.path.join(GITHUB, "assets", "fonts"))
    css = asset_file(site_fonts.css("fonts/", state=True) + html[s0 + len("<style>"):s1 - len("</style>")], "app", "css")
    # The shared scripts before the state's profile (named.js, the named lists' button and menu, on the public site only:
    # tracker.html's listButton(); watchrules.js, billfacts.js, watchrows.js; sankey.js) as one file, and the main script
    # after it as another. Both are ordinary (blocking) scripts where the inline ones were, so everything runs in the same
    # order; the head preloads them, so they download alongside the page.
    named = "\n".join(open(os.path.join(HERE, "lists_pages", f)).read() for f in ("named.js", "emails.js"))
    r0 = html.index('<script id="watch-rules">\n')
    p0 = html.index('<script id="state-profile">\n', r0)
    libs = [named] + [m.group(1) for m in re.finditer(r'<script id="(?:watch-rules|sankey)">\n(.*?)</script>', html[r0:p0], re.S)]
    assert len(libs) == 3, "the shared scripts before the profile changed: update github_page()"
    lib = asset_file("\n;\n".join(libs), "lib", "js")
    m0 = html.index("<script>\n// Stage wording", p0)
    m1 = html.index("</script>", m0)
    assert "<script" not in html[m1:], "a script after tracker.html's main script: update github_page()"
    app = asset_file(html[m0 + len("<script>\n"):m1], "app", "js")
    body = (html[split:r0] + f'<script src="{lib}"></script>\n' + html[p0:m0] + f'<script src="{app}"></script>' + html[m1 + len("</script>"):])
    head = (html[:google.start()] + html[google.end():s0] + f'<link rel="stylesheet" href="{css}">' + html[s1:split])
    preload = f'<link rel="preload" href="{lib}" as="script">\n<link rel="preload" href="{app}" as="script">\n'
    return ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
            + ROBOTS_META + meta + preload + site_meta.support_meta() +
            '<style>body { margin: 0; } [hidden] { display: none !important; }</style>\n'
            + analytics_tags() + site_meta.yours_tag() + head + '\n</head>\n<body>\n' + body + '\n</body>\n</html>\n')


def assembly_resolver(session):
    """Turns the Assembly's short vote names ("Kelles", "Carroll P") into district numbers."""
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    seats = json.load(open(path)).get("people", {}) if os.path.exists(path) else {}
    by_last = defaultdict(list)
    for seat, p in seats.items():
        if seat[0] == "A":
            words = p["key"].split()
            by_last[words[-1]].append((words[0], int(re.match(r"\d+", seat[2:]).group())))
    cache = {}

    def resolve(short):
        if short in cache:
            return cache[short]
        parts = short.replace(".", "").split()
        last = re.sub(r"[^a-z-]", "", parts[0].lower()) if parts else ""
        # Multi-word last names ("Pheffer Amato", "De Los Santos"): try the whole name, then its end.
        full = re.sub(r"[^a-z\s-]", "", short.lower())
        initials = parts[-1] if len(parts) > 1 and parts[-1].isupper() and len(parts[-1]) <= 3 else ""
        cands = by_last.get(full.replace(" " + initials.lower(), "").split()[-1] if initials else full.split()[-1], []) if full else []
        if not cands and full:
            # The Assembly cuts long names short ("Chandler-Waterm"): match the start of a last name.
            stem = full.split()[-1]
            cands = [c for last, cs in by_last.items() if len(stem) >= 5 and last.startswith(stem) for c in cs]
        if len(cands) > 1 and initials:
            cands = [c for c in cands if c[0][0].upper() in initials] or cands
        if short.strip().lower() in ("mr. speaker", "mr speaker", "madam speaker") and "A" in P.LEADERS:
            speaker = name_key(P.LEADERS["A"][0]).split()
            cands = [c for c in by_last.get(speaker[-1], []) if c[0] == speaker[0]]
        cache[short] = cands[0][1] if len(cands) == 1 else None
        return cache[short]
    return resolve


_PARTIES = {}


def parties(session, recs):
    """(Worked out once per session and list of records in a build: compute() asks for each session's several times.)"""
    if session in LIGHT_PARTIES:  # (a light session: the parties its file's header gives)
        return LIGHT_PARTIES[session]
    k = (session, tuple(map(id, recs)))
    if k not in _PARTIES:
        _PARTIES[k] = _parties(session, recs)
    return _PARTIES[k]


def _parties(session, recs):
    """Party ("D" or "R") for each legislator name as the bill data spells it, keyed by
    (house, name). Names are tied to parties through the seat each sponsor holds: sitting
    members from the contacts file, earlier holders from the Open States archive. A state's converter
    can supply its own (New Jersey's come from each session's roster)."""
    if hasattr(C, "parties"):
        return C.parties(session, recs)
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    seats = json.load(open(path)).get("people", {}) if os.path.exists(path) else {}
    hpath = os.path.join(P.DATA, "seat_parties.json")
    history = json.load(open(hpath)) if os.path.exists(hpath) else {}
    by_last = defaultdict(set)
    for seat, holders in history.items():
        for h in holders:
            if name_key(h["last"]).split():
                by_last[(seat[0], name_key(h["last"]).split()[-1])].add(h["party"])

    def held(h):
        return (not h["start"] or h["start"] <= str(session + span(session) - 1)) and (not h["end"] or h["end"] >= str(session))

    out = {}
    for r in recs:
        for v in r["vers"]:
            if not v["sponsor"]:
                continue
            house, last = v["p"][0], name_key(v["sponsor"]).split()[-1]
            seat_id = f"{house}:{v.get('district')}"
            seat, code = seats.get(seat_id), None
            if seat and seat["key"].split()[-1] == last:
                p = seat.get("party") or ""
                code = "D" if "Democrat" in p else "R" if "Republican" in p else None
            if not code:
                code = next((h["party"] for h in history.get(seat_id, [])
                             if held(h) and name_key(h["last"]).split()[-1:] == [last]), None)
            if not code and len(by_last.get((house, last), ())) == 1:
                code = next(iter(by_last[(house, last)]))
            if code:
                out[(house, v["sponsor"])] = code
    return out


def current_vers(r):
    """The versions whose sponsors stand behind the bill as it now reads: all of them, except for a bill whose text the
    second house replaced (r["rewrite"]: Congress's H.R. 2347, whose House co-sponsors backed a small tax bill, not the
    Senate's permitting package; the owner, 2026-12-01): then that house's versions only, when it has one."""
    rw = r.get("rewrite")
    # (Congress's: [house, day, words]. A state's "gut and amend" (states/rewrites.py, five fields) is one bill whose text was
    # replaced, its sponsors the same.)
    if rw and len(rw) <= 3:
        new = [v for v in r["vers"] if v["p"][:1] == rw[0]]
        if new:
            return new
    return r["vers"]


def party_in(party_of, house, name):
    """A sponsor's party: the version's own house's member of that name, else a member of the other house with it, when
    only one is (a version lists both houses' sponsors without saying which: South Dakota's House bills name their
    Senate prime sponsor and co-sponsors, Colorado's and California's too, and party_of keys each member by their own
    house; until 2026-12-06 they were missed, and 39% of South Dakota's bills had no party badge)."""
    p = party_of.get((house, name))
    if p or not name or not party_of:
        return p
    kept = _BY_NAME.get(id(party_of))
    if not kept or kept[0] is not party_of or kept[1] != len(party_of):
        index = defaultdict(dict)
        for (h, n), q in party_of.items():
            index[n][h] = q
        kept = _BY_NAME[id(party_of)] = (party_of, len(party_of), index)
    other = {q for h, q in kept[2].get(name, {}).items() if h != house}
    return other.pop() if len(other) == 1 else None


_BY_NAME = {}  # (party_in(): each party_of's members by name, made once)


def bill_parties(r, party_of):
    """How many sponsors and co-sponsors of each party are on either version (a rewritten bill: the new text's,
    current_vers()): [D, R]."""
    found = {}
    for v in current_vers(r):
        for n in [v["sponsor"]] + v.get("cosponsors", []):
            p = party_in(party_of, v["p"][0], n)
            if p:
                found[sponsor_key(party_of, v["p"][0], n)] = p
    vals = list(found.values())
    return [vals.count("D"), vals.count("R")]


def sponsor_key(party_of, house, name):
    """(house, name) of the member a version names, by the member's own house (2026-12-14, the owner: Texas's SB 10
    lists its House sponsors on the Senate bill, and HB 2696, its twin, the same people; keyed by the bill's house they
    counted twice: "150 sponsors, 135 Republicans" in a 150-member House). The version's own house when that house has
    the name or neither does; else the one other house that does."""
    if not party_of or (house, name) in party_of:
        return (house, name)
    kept = _BY_NAME.get(id(party_of))
    if not kept or kept[0] is not party_of or kept[1] != len(party_of):
        party_in(party_of, house, "\x00")   # (builds the index by name)
        kept = _BY_NAME.get(id(party_of))
    houses = [h for h in (kept[2].get(name, {}) if kept else {}) if h != house]
    return (houses[0], name) if len(houses) == 1 else (house, name)


def sponsor_total(r, party_of=None):
    """How many people sponsor or co-sponsor the bill, on either version (a joined record's House and Senate bills
    together; a rewritten bill: the new text's, current_vers()), each counted once by house and name as bill_parties()
    counts them, so "Who sponsors it" counts the same people in "David Tikoian, Gregory Costantino and 14 others" as in
    its "14 Democrats, 2 Republicans" (2026-12-07, the owner: Rhode Island's S830 said "8 others", its own bill's alone).
    A version that gives a count without all the names adds the ones it doesn't name."""
    seen, extra = set(), 0
    for v in current_vers(r):
        names = [n for n in [v["sponsor"]] + v.get("cosponsors", []) if n]
        seen.update(sponsor_key(party_of, v["p"][0], n) for n in names)
        extra += max(0, (v.get("cosp") or 0) + (1 if v["sponsor"] else 0) - len(names))
    return len(seen) + extra


def sponsor_letters(r, party_of):
    """Each version's sponsor's party letter, one character a version in the record's order ("DD"; "-" where the
    sponsor's party isn't known: a committee, a member party_of doesn't have), "" when none is known: the letter after
    each name on the line under a bill's title ("David Tikoian (D) / Gregory Costantino (D)", 2026-12-07, the owner)."""
    out = ""
    for v in r["vers"]:
        p = party_in(party_of, v["p"][0], v["sponsor"]) if v["sponsor"] else None
        out += p if isinstance(p, str) and len(p) == 1 and "A" <= p <= "Z" else "-"
    return out if out.strip("-") else ""


def sponsor_cells(r, party_of):
    """Each version's sponsor as the line under a bill's title names them, [[house, name, party letter or ""], ...]
    (sponsor_letters()): the status rows' sponsors (write_status() adds each one's page), for the rows on /list/ and Your
    bills (2026-12-09, the owner: the same line under the title in every row)."""
    out = []
    for v in r["vers"]:
        if v.get("sponsor"):
            p = party_in(party_of, v["p"][0], v["sponsor"])
            out.append([v["p"][0], v["sponsor"], p if isinstance(p, str) and len(p) == 1 and "A" <= p <= "Z" else ""])
    return out


def sponsor_extra(v, S):
    """A version's sponsor details past its link, as strings (tracker.html's decode()): the committee the sponsor went
    through ("via": Idaho's committee bills, asked for by the member named in the Statement of Purpose), members in the
    other house named with them ("with"), and the floor sponsors ("floor"), each list "S:Tammy Nichols|H:Jeff Ehlers".
    [] when a version has none (every other state), so their pages are unchanged."""
    pairs = lambda xs: "|".join(f"{h}:{n}" for h, n in xs) or None
    via, other, floor = v.get("via"), pairs(v.get("with") or []), pairs(v.get("floor") or [])
    # ("houses": each sponsor's own house where the source gives it and it isn't the version's, "H:Mike Lefor": the page
    # otherwise guesses from today's members, and North Dakota's HCR 3003 of 2025-26 listed Reps. Klemin and Lefor under
    # the Senate with no party, Delaware's HB 10 Sen. Sokola under the House; 2026-12-25.)
    houses = pairs([(h, n) for n, h in (v.get("houses") or {}).items() if h != v["p"][0]])
    if not (via or other or floor or houses):
        return []
    return ([] if v.get("link") else [-1]) + [S(via), S(other), S(floor)] + ([S(houses)] if houses else [])


def sponsor_class(r, party_of):
    """The bill's sponsors' party, for the issue pages' "Sponsor's party" menu: "D" or "R" when every prime (main)
    sponsor whose party is known is of that party, "B" (both parties) when the prime sponsors include both, or when the
    other party has at least one in five of the bill's sponsors and co-sponsors with a known party (so one Democrat among
    twenty Republicans doesn't make a bill bipartisan, but a Republican and a Democrat together do), and "" when no
    prime sponsor is a member with a known party (committee bills, bills by request, Nebraska's nonpartisan Legislature).
    Only Democrats and Republicans count: independents and third parties don't make a bill bipartisan."""
    primes, everyone = {}, {}
    for v in current_vers(r):
        house = v["p"][0]
        names = [v["sponsor"]] + v.get("cosponsors", [])
        k = max(1, v.get("primes") or 1)
        for i, n in enumerate(names):
            p = party_in(party_of, house, n) if n else None
            if p not in ("D", "R"):
                continue
            everyone[(house, n)] = p
            if i < k:
                primes[(house, n)] = p
    lead = set(primes.values())
    if not lead:
        return ""
    if len(lead) == 2:
        return "B"
    x = lead.pop()
    other = sum(1 for p in everyone.values() if p != x)
    return "B" if other and other * 5 >= len(everyone) else x


def photo_address(name):
    """A shrunk photo's address on the site (/assets/photos/<name>: finish() copies it there)."""
    from urllib.parse import urljoin, urlparse
    return urlparse(urljoin(P.SITE_URL, "../assets/photos/" + name)).path


def vacate(seats):
    """The contacts file's seats without the members the profile's VACANT lists ({"S:35": "2026-11-27"}: a member who died
    or resigned, before the legislature's own list drops them), and with its SEATED successors (balance.in_office()). Votes and sponsorships keep their names; only the current
    members (legislator pages, "Find your legislators", whom to write to, leaders) leave them out."""
    import balance
    return balance.in_office(P, seats)


def seated(session):
    """The member list of who holds each seat today, for the session's page: its own contacts_<session>.json, or a later
    session's once that session's members have taken office (balance.contacts_path(): North Dakota's 70th Assembly from
    December 1, 2026, Nevada's and Florida's in November, Pennsylvania's and West Virginia's on December 1, while the
    2025-26 or 2026 bills are still the main page's). Only "who's in office now" reads it: "Find your legislators",
    legislators' pages, whom to write to, the leaders and the party line. The session's own file still ties its sponsors
    and votes to parties and seats (_parties(), profiles())."""
    own = os.path.join(P.DATA, f"contacts_{session}.json")
    if session != CURRENT:
        return own
    import balance
    now = balance.contacts_path(STATE, folder=P.DATA)
    year = lambda p: int(re.search(r"contacts_(\d{4})\.json$", p).group(1))
    # (A new session with no list of its own yet: the last one's, not an empty page; Utah, 2027-01-01.)
    return now if now and (year(now) > session or not os.path.exists(own)) else own


def turnover(session):
    """When a later session's members hold the seats (seated()): ({key: day} of members of the session who no longer
    hold a seat, with the day their term ended; {key: day} of members who took a seat after the session's bills, with the
    day they took office). ({}, {}) otherwise. A member's key is name_key() of their name."""
    own, now = os.path.join(P.DATA, f"contacts_{session}.json"), seated(session)
    if now == own or not os.path.exists(own) or not os.path.exists(now):
        return {}, {}
    import balance
    from datetime import timedelta
    took = balance.in_office_from(STATE, int(re.search(r"contacts_(\d{4})\.json$", now).group(1)))
    before = json.load(open(own)).get("people", {})
    after = vacate(json.load(open(now)).get("people", {}))
    keys_now = {p["key"] for p in after.values()}
    keys_then = {p["key"] for p in before.values()}
    gone = {p["key"]: p.get("left") or (took - timedelta(days=1)).isoformat() for p in before.values() if p["key"] not in keys_now}
    new = {p["key"]: took.isoformat() for p in after.values() if p["key"] not in keys_then}
    return gone, new


_PLACES = None


def represents(house, district):
    """Where a member's district is, in a sentence for their page and its description (2026-12-13, the owner: so a
    search like "Ithaca legislators" finds them): "Represents Ithaca, Dryden and Cortland, in Tompkins and Cortland
    counties." Its largest towns and their counties, from states/district_places.json (tools/district_places.py); a
    district of no listed towns names its counties ("Represents a district in Alameda and Contra Costa counties.").
    Congress: a senator "Represents New York.", an at-large or nonvoting seat its place. "" when unknown (the District's
    wards, a district the file doesn't have)."""
    global _PLACES
    if STATE == "us":
        name = P.seat_name(house, district)
        if house == "S":
            return f"Represents {name}."
        if district % 100 == 0 or "(" in name:
            # (An at-large seat: "all of Wyoming"; a delegate's or the Resident Commissioner's: "the District of
            # Columbia", "Puerto Rico".)
            place = re.sub(r" at large$| [(].*", "", name)
            if "(" in name:
                return f"Represents {'the ' if place.startswith('District') else ''}{place}."
            return f"Represents all of {place}."
    if _PLACES is None:
        path = os.path.join(HERE, "states", "district_places.json")
        _PLACES = json.load(open(path)) if os.path.exists(path) else {}
    got = _PLACES.get(STATE, {}).get("S" if house == "S" else "L", {}).get(str(district))
    if not got:
        return ""
    towns, counties = got
    # (Congress's towns file names New York City as "New York": said plainly.)
    towns = ["New York City" if STATE == "us" and t == "New York" and 3600 <= district < 3700 else t for t in towns]
    and_ = lambda xs: xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
    cs = ""
    if counties:
        kind = {re.search(r" (County|Parish|Borough|Census Area|Municipality|City and Borough)$", c).group(1) if re.search(
            r" (County|Parish|Borough|Census Area|Municipality|City and Borough)$", c) else "" for c in counties}
        word = {"County": "counties", "Parish": "parishes"}.get(next(iter(kind)), "") if len(kind) == 1 else ""
        short = [re.sub(r" (County|Parish)$", "", c) for c in counties] if word else counties
        if len(counties) > 3:
            cs = f"{', '.join(short[:3])} and other {word or 'counties'}" if word else f"{', '.join(short[:3])} and others"
        elif len(counties) == 1:
            cs = counties[0]
        else:
            cs = f"{and_(short)} {word}" if word else and_(short)
    if towns:
        # (A town that is also its county's name, "Manhattan" in New York County, doesn't need the county too.)
        # (New York City's boroughs are their counties: "Represents Manhattan and Brooklyn.", the counties left out.)
        nyc = STATE == "ny" and set(counties) <= {"New York County", "Kings County", "Queens County", "Bronx County", "Richmond County"}
        return f"Represents {and_(towns)}" + (f", in {cs}." if cs and not nyc else ".")
    return f"Represents a district in {cs}." if cs else ""


def legislators(session):
    """Current legislators with a short page address each: last name, or first-last when shared. (Who holds each seat
    today: seated(); a member who took office after the session's bills carries "took", the day.)"""
    path = seated(session)
    if not os.path.exists(path):
        return []
    raw = json.load(open(path))
    _, joined_after = turnover(session)
    seats = vacate(raw.get("people", {}))
    since = raw.get("since", {})
    last = lambda p: p["key"].split()[-1]

    def committees_of(seat, p):
        house = seat[0]
        src = raw.get("senateCommittees" if house == "S" else "assemblyCommittees", {})
        def same(n):
            # Committee lists spell names their own way ("Patrick J. Carroll"); match on the
            # last name when it's unique in the house, else last name and first initial.
            k = name_key(n)
            if not k or k.split()[-1] != last(p):
                return False
            return k == p["key"] or house_counts[(house, last(p))] == 1 or k[0] == p["key"][0]
        found = [(c["name"], same(c.get("chair") or "")) for c in src.values() if any(same(m) for m in c.get("members", []))]
        return [{"name": n.replace(" And ", " and "), "chair": ch} for n, ch in sorted(found, key=lambda x: (not x[1], x[0]))]
    counts = Counter(last(p) for p in seats.values())
    house_counts = Counter((seat[0], last(p)) for seat, p in seats.items())
    out = []
    for seat, p in sorted(seats.items(), key=lambda kv: kv[1]["key"].split()[-1]):
        # "A:12", or "A:12a" where a district has two Assembly members.
        house, district = seat[0], re.match(r"\d+", seat[2:]).group()
        slug = last(p) if counts[last(p)] == 1 else p["key"].replace(" ", "-")
        out.append({"id": seat, "slug": slug, "name": p["name"], "title": TITLES[house],
                    "house": house, "district": int(district), "email": p.get("email"), "phone": p.get("phone"), "phones": office_counties(p.get("phones")),
                    "form": p.get("form"), "url": p.get("url"), "party": p.get("party"),
                    # (An independent's caucus where the record names one, Congress's: the asks at the executive's step.)
                    **({"caucus": p["caucus"]} if p.get("caucus") else {}),
                    "image": photos.image_of(P.DATA, seat, p, photo_address if GITHUB else None),
                    **({"photoBy": by} if (by := photos.credit_of(P.DATA, photos.image_of(P.DATA, seat, p))) else {}),
                    "since": since.get(seat), "committees": committees_of(seat, p),
                    **({"places": w} if (w := represents(house, int(district))) else {}),
                    **({"took": joined_after[p["key"]]} if p["key"] in joined_after else {})})
    return out


def contacts_for(session, recs, delegation_names):
    """Who to contact for the current session: committee chairs (and whether our legislators
    sit on each committee), our legislators, and email, phone and page for each person. (Who holds each seat today:
    seated(). A later session's members-elect whose committees aren't named yet, North Dakota's 70th Assembly in
    December 2026, keep the session's own committees, with only members still serving.)"""
    path = seated(session)
    if not os.path.exists(path):
        return None
    raw = json.load(open(path))
    own = os.path.join(P.DATA, f"contacts_{session}.json")
    if path != own and os.path.exists(own) and not (raw.get("senateCommittees") or raw.get("assemblyCommittees")):
        then = json.load(open(own))
        raw = {**raw, "senateCommittees": then.get("senateCommittees", {}), "assemblyCommittees": then.get("assemblyCommittees", {})}
    seats = vacate(raw.get("people", {}))  # "S:52" -> {name, key, email, phone, url}
    asm_members = raw.get("assemblyMembers", {})
    people = {}

    def lookup(name, house, district=None):
        """Contact details for a legislator, by seat when known (checking it's the same person)."""
        key = name_key(name)
        if not key.split():
            return {}  # no name ("—" for a bill with no listed sponsor)
        p = seats.get(f"{house}:{district}") if district else None
        if p and p["key"].split()[-1] != key.split()[-1]:
            p = None  # someone else holds that seat now
        if not p:
            hits = [v for k, v in seats.items() if k[0] == house and v["key"] == key]
            if not hits:
                hits = [v for k, v in seats.items() if k[0] == house and v["key"].split()[-1] == key.split()[-1]]
            p = hits[0] if len(hits) == 1 else None
        if p:
            return {"url": p["url"], "email": p["email"], "phone": p["phone"], "phones": office_counties(p.get("phones")), "form": p.get("form")}
        if house == "S" and getattr(P, "SENATOR_URLS", False):
            return {"url": senate_url(name)}
        m = asm_members.get(key) or {}
        return {"url": m.get("url"), "email": m.get("email")}

    def person(name, house, district=None):
        if name and name not in people:
            people[name] = lookup(name, house, district)
        return name

    ours = {"S": set(delegation_names.get("SENATE", [])), LOW: set(delegation_names.get("ASSEMBLY", []))}

    def ours_on(members, house):
        return sorted({n for n in ours[house] for m in members if name_key(m).endswith(" " + n.lower())})

    def serving(name, house):
        return bool(name) and (not seats or any(k[0] == house and v["key"].split()[-1] == name_key(name).split()[-1] for k, v in seats.items()))

    committees = {}
    for house, key in (("S", "senateCommittees"), (LOW, "assemblyCommittees")):
        for k, c in raw.get(key, {}).items():
            committees[f"{house}:{k}"] = {
                "name": c["name"],
                # A chair carried over from last session's committees counts only while still serving.
                "chair": person(c.get("chair"), house) if serving(c.get("chair"), house) else None,
                "meets": c.get("meets"),
                "url": c.get("url"),
                "ours": ours_on(c.get("members", []), house),
                # For telling when a bill's sponsors make up most of the committee it's stuck in, and whom to ask. Only
                # members still serving: a member who died or resigned (the profile's VACANT) stays on the legislature's
                # own committee list until it's updated (Senate Majority Leader Stewart-Cousins on New York's Rules
                # Committee after November 27, 2026, among "Members who don't sponsor it").
                "members": [m for m in c.get("members", []) if serving(m, house)],
            }
    for r in recs:
        for v in r["vers"]:
            person(v["sponsor"], v["p"][0], v.get("district"))
    reps = []
    for house, title in (("S", TITLES["S"]), (LOW, TITLES[LOW])):
        for district in sorted(P.delegation(session).get("SENATE" if house == "S" else "ASSEMBLY", ())):
            seat = seats.get(f"{house}:{district}")
            if seat and seat["key"].split()[-1] in {n.lower() for n in ours[house]}:
                name = next((n for n in people if name_key(n) == seat["key"]), seat["name"])
                people.setdefault(name, lookup(name, house, district))
                reps.append({"title": title, "name": name, "house": house, "last": seat["key"].split()[-1]})
    leaders = {}
    # Leaders as the state's own sites name them (Virginia's contacts carry them), else the profile's list. A
    # leader's pronoun comes from the profile when it names the same person, else "them".
    # The profile's leaders win (with LEADERS_NEXT applied from each one's first day): most contacts.py copy the profile
    # at download time, so their file still names the one before (Indiana's Speaker, 2026-11-17), and a legislature's
    # own site can lag too (Florida's still named the old leaders after the 2026-11-17 organization session). The
    # contacts file's leaders fill only a house the profile leaves out; check_site.py fails when a legislature's own
    # site (OWN_LEADERS there) names someone else, so the profile gets updated.
    due = set(P.LEADERS)
    listed = {h: (v["name"], v["role"], "them") for h, v in raw.get("leaders", {}).items() if h not in due}
    for house, who in {**P.LEADERS, **listed}.items():
        if not who:  # (a post the profile marks empty: New York's Senate leader from 2026-11-27, until one is chosen)
            continue
        name, role, pronoun = who
        if any(k[0] == house and v["key"] == name_key(name) for k, v in seats.items()):
            person(name, house)
            leaders[house] = {"name": name, "role": role, "pronoun": pronoun}
        elif (raw.get("leaders", {}).get(house) or {}).get("phone"):
            # A leader who isn't a member (Texas's Lieutenant Governor, who presides over the Senate): the contacts
            # file gives their own details and title.
            v = raw["leaders"][house]
            people[name] = {"url": v.get("url"), "email": v.get("email"), "phone": v["phone"], "phones": v.get("phones"),
                            "form": v.get("form"), "title": v.get("title")}
            leaders[house] = {"name": name, "role": role, "pronoun": pronoun}
    return {"fetched": raw.get("fetched"), "committees": committees, "people": people, "reps": reps, "leaders": leaders}


def choose_page(legs, heading=None):
    """A small page for a shared last name: pick which legislator you meant ("Which Ramos?", or the heading given)."""
    last = legs[0]["name"].split()[-1]
    items = "\n".join(
        f'<li><a href="../{l["slug"]}/">{l["title"]} {html_escape(l["name"])}</a> '
        f'<span>{P.seat_name(l["house"], l["district"]) if hasattr(P, "seat_name") else ("Senate" if l["house"] == "S" else getattr(P, "LOWER_NAME", "Assembly")) + " District " + str(l["district"])}</span></li>' for l in legs)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
{ROBOTS_META.strip()}<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='14' fill='%231d3b78'/><path d='M32 10 52 23H12z' fill='%23fff'/><rect x='14' y='25' width='36' height='4' fill='%23fff'/><rect x='17' y='31' width='6' height='16' fill='%23fff'/><rect x='29' y='31' width='6' height='16' fill='%23fff'/><rect x='41' y='31' width='6' height='16' fill='%23fff'/><rect x='11' y='49' width='42' height='5' fill='%23e3b04b'/></svg>"><title>{html_escape(heading or f"Which {last}?")} · {P.SITE_NAME}</title>
<style>
:root {{ --bg: #f5f7f8; --fg: #132a2e; --muted: #46575c; --link: #00777e; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #0f1515; --fg: #e4eded; --muted: #a2b3b5; --link: #4cc3be; color-scheme: dark; }} }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 40px max(16px, env(safe-area-inset-left, 0px)); }}
main {{ max-width: 560px; margin: 0 auto; }} h1 {{ font-size: 26px; margin: 0 0 16px; }}
ul {{ list-style: none; padding: 0; margin: 0 0 24px; display: grid; gap: 12px; }} a {{ color: var(--link); font-weight: 600; }}
li span {{ color: var(--muted); font-size: 14px; margin-left: 8px; }}
</style></head><body><main>
<h1>{html_escape(heading or f"Which {last}?")}</h1>
<ul>
{items}
</ul>
<p><a href="../">All bills</a></p>
</main></body></html>
"""


def session_opens(session):
    """The session's first day ("2027-01-05"), from the state's profile.js, or None."""
    import subprocess
    run = subprocess.run(["node", os.path.join(HERE, "lists_pages", "profilefacts.js"), os.path.join(os.path.dirname(P.__file__), "profile.js"), str(session)],
                         capture_output=True, text=True)
    if run.returncode:
        raise SystemExit(f"lists_pages/profilefacts.js failed: {run.stderr[-2000:]}")
    return json.loads(run.stdout)["opens"][str(session)] or next_session.OPENS.get(STATE)


def next_page(session, current, template):
    """The page of the next session before it has any bills (/<st>/2027, 2026-12-10, the owner): the state's header and
    session buttons over the balance of power after the election (next_session.py), with none of the bill app. The
    session's ordinary page takes its place, at the same address, once it has bills: each build writes the folder afresh.
    template: the main page's, with the session buttons written in."""
    opens = session_opens(session)
    label = P.session_label(session)
    title = f"{P.SITE_NAME} {label}"
    template = re.sub(r"<title>.*?</title>", lambda m: f"<title>{html_escape(title)}</title>", template, count=1)
    template = re.sub(r'(id="sessionLabel">)[^<]*<', lambda m: f"{m[1]}{html_escape(P.LEGISLATURE)} · {html_escape(label)} session<", template, count=1)
    page = github_page(template, page_meta(f"{state_words()}, {label} · State Bill Tracker",
                                           f"The balance of power in the {P.LEGISLATURE} in {label}, and its bills once they're filed.", f"{session}.html"))
    # Keep the head, the title block and the footer; the bill app's markup and scripts go.
    page = re.sub(r'<link rel="preload" href="[^"]*" as="script">\n', "", page)
    a, b = page.index('<div class="hdrrow">'), page.index("</main>") + len("</main>")
    main = next_session.page_main(STATE, P, session, current, opens, today_here(), legislators(current))
    # (The tabs, as on the other sessions' pages (2026-12-11, the owner): Watchlist and How laws are made open on the
    # current session's page. Statistics needs bills, so it's left out, as on a page of prefiled bills.)
    long_how = re.search(r'<span class="tab-long">.*?(?=</button>)', page, re.S).group()
    tabs = ('<nav class="views" aria-label="Page sections">\n    <a class="view-tab" href="" aria-current="page">Bills</a>\n'
            '    <a class="view-tab" href="./#watch">★ Watchlist</a>\n'
            f'    <a class="view-tab view-tab-end" href="./#how">{long_how}</a>\n  </nav>\n  ')
    # (The party line under the title, as the current session's page has it, with the new seats: 2026-12-29, the owner.)
    line = next_session.header_line(STATE, getattr(P, "LOWER_NAME", "Assembly"))
    row = f'<div class="hdrrow"><p class="power" id="power">{line}</p></div>\n  ' if line else ""
    page = page[:a] + row + "</header>\n  " + tabs + main + page[b:]
    c = page.index("<script", page.index("</footer>"))
    page = page[:c] + ("<script>document.querySelectorAll('.sessmenu').forEach((m) => m.addEventListener('change', (e) => { if (e.target.value) location.href = e.target.value; }));\n" + next_session.SCRIPT + "</script>\n"
                       "</body>\n</html>\n")
    page = page.replace('<html lang="en">', '<html lang="en" class="ready">', 1).replace('id="siteFoot" hidden', 'id="siteFoot"', 1)
    page = page.replace("</head>", f"<style>\n{next_session.STYLE}\n</style>\n</head>", 1)
    with open(os.path.join(GITHUB, f"{session}.html"), "w", encoding="utf-8") as f:
        f.write(page)
    print(f"{session}: no bills yet; its page shows the balance of power")


def moved_page(slug):
    """A small page at a legislator's old address that sends the visitor on to the new one (and tells search engines the
    new one is the page to keep)."""
    import site_meta
    to = f"../{slug}/"
    url = site_meta.state_root(P.PUBLIC_URL, P.SITE_URL) + f"{slug}/"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="robots" content="noindex">
<link rel="canonical" href="{html_escape(url)}"><meta http-equiv="refresh" content="0; url={html_escape(to)}">
<title>Moved · {P.SITE_NAME}</title>
<script>location.replace({json.dumps(to)} + location.search + location.hash)</script></head>
<body><p>This page has moved: <a href="{html_escape(to)}">{html_escape(to)}</a></p></body></html>
"""


def former_page(p, seat, session, until, now, current=None, where="", said=""):
    """The page at the address of a member of the session who no longer holds a seat (turnover(): North Dakota's 27
    members whose terms ended November 30, 2026): who they were, the day they left, their bills in the session (the main
    page's ?who= view) and who holds the seat now (`now`, legislators() rows). Indexed since 2026-12-13 (the owner). until: None where the day
    isn't known. current: the main page's session, when it isn't `session`: their bills are on the session's own page."""
    from urllib.parse import quote
    from datetime import date
    house, district = seat[0], re.match(r"\d+", seat[2:]).group()
    where = where or (P.seat_name(house, int(district)) if hasattr(P, "seat_name") else
                      f'{"Senate" if house == "S" else getattr(P, "LOWER_NAME", "Assembly")} District {district}')
    ended = "."  # (said: what to say instead, "Died November 27, 2026.")
    if until:
        day = date.fromisoformat(until)
        ended = f": their term ended {day.strftime('%B')} {day.day}, {day.year}."
    span = P.session_label(session)
    who = f'../{f"{session}.html" if current and current != session else ""}?who={quote(p["name"])}&h={house}&d={district}'
    succ = "".join(f'<li><a href="../{l["slug"]}/">{l["title"]} {html_escape(l["name"])}</a></li>' for l in now)
    title = f'{TITLES[house]} {p["name"]}'
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='14' fill='%231d3b78'/><path d='M32 10 52 23H12z' fill='%23fff'/><rect x='14' y='25' width='36' height='4' fill='%23fff'/><rect x='17' y='31' width='6' height='16' fill='%23fff'/><rect x='29' y='31' width='6' height='16' fill='%23fff'/><rect x='41' y='31' width='6' height='16' fill='%23fff'/><rect x='11' y='49' width='42' height='5' fill='%23e3b04b'/></svg>"><title>{html_escape(title)} · {P.SITE_NAME}</title>
<meta name="description" content="{html_escape(title)}: their bills in the {html_escape(P.session_label(session))} session, and who holds the seat now.">
<style>
:root {{ --bg: #f5f7f8; --fg: #132a2e; --muted: #46575c; --link: #00777e; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #0f1515; --fg: #e4eded; --muted: #a2b3b5; --link: #4cc3be; color-scheme: dark; }} }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 40px max(16px, env(safe-area-inset-left, 0px)); }}
main {{ max-width: 560px; margin: 0 auto; }} h1 {{ font-size: 26px; margin: 0 0 8px; }} h2 {{ font-size: 17px; margin: 24px 0 8px; }}
p {{ margin: 0 0 12px; }} .muted {{ color: var(--muted); }} a {{ color: var(--link); font-weight: 600; }}
ul {{ list-style: none; padding: 0; margin: 0 0 24px; display: grid; gap: 8px; }}
</style></head><body><main>
<h1>{html_escape(title)}</h1>
<p class="muted">{html_escape(p.get("party") or "")}{" · " if p.get("party") else ""}{html_escape(where)}</p>
<p>{html_escape(said) or f"No longer in office{ended}"}</p>
<p><a href="{html_escape(who)}">Their bills in {span}</a></p>
{f'<h2>{html_escape(where)} now</h2><ul>{succ}</ul>' if succ else ""}
<p><a href="../">All bills</a></p>
</main></body></html>
"""


def incoming_page(x, house, session, opens, listed, slug):
    """The page of a member elected in 2026 who isn't in office yet (2026-12-11, the owner): who they are, their seat and
    when they start, at the address their full page takes over once the state's own member list has them. x: a row of
    next_session.member_lists(). listed: whether the session's page has the list of members. Small (each is kept whole in
    people.json, which the Pages Function reads). Indexed since 2026-12-13 (the owner): people look up the newly elected,
    and the full page that takes over the address keeps what this one earned."""
    title = f"{TITLES[house]}-elect {x['name']}"
    party = {"D": "Democratic", "R": "Republican", "I": "Independent", "P": "Progressive"}.get(x["party"], "")
    chamber = "Council" if STATE == "dc" else next_session.name_of(house, getattr(P, "LOWER_NAME", "Assembly"))
    line = f"{chamber}, {x['seat']}" if chamber != "Legislature" else x["seat"]
    years = re.match(r"[\d\u2013]+", P.session_label(session)).group()
    when = f" The session opens {next_session.day_text(opens)}." if opens and opens > today_here() else ""
    c = x.get("contact") or {}
    reach = [f'<a href="mailto:{html_escape(c["email"])}">{html_escape(c["email"])}</a>' if c.get("email") else "",
             html_escape(c.get("phone") or ""),
             f'<a href="{html_escape(c["url"])}">Official page</a>' if str(c.get("url") or "").startswith("https://") else ""]
    reach = " · ".join(filter(None, reach))
    # The photo (2026-12-12, the owner): the state's own list's, else Wikidata's (photos.py's add_incoming()), as on a full
    # member's page: 96x120, rounded, the Commons credit on it. An address, never the image itself (people.json stays small).
    url = photos.incoming_image(P.DATA, house, x.get("key") or "", c.get("image"), photo_address if GITHUB else None)
    by = photos.credit_of(P.DATA, photos.incoming_image(P.DATA, house, x.get("key") or "", c.get("image"))) if url else ""
    tip = f' title="{html_escape(by)}"' if by else ""
    photo = (f'<div class="ph"{tip}><img src="{html_escape(url)}" alt="" width="96" height="120" '
             'onerror="this.parentNode.remove()"></div>') if url else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html_escape(title)} · {P.SITE_NAME}</title>
<meta name="description" content="{html_escape(title)}: {html_escape(line)}, elected in 2026. When they take office and how to reach them.">
<style>
:root {{ --bg: #f5f7f8; --fg: #132a2e; --muted: #46575c; --link: #00777e; --chip: #eaf0f2; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #0f1515; --fg: #e4eded; --muted: #a2b3b5; --link: #4cc3be; --chip: #1d2829; color-scheme: dark; }} }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.5 system-ui, sans-serif; padding: 40px 16px; }}
main {{ max-width: 560px; margin: 0 auto; }} h1 {{ font-size: 30px; line-height: 1.2; margin: 0 0 6px; }}
p {{ margin: 0 0 12px; }} .muted {{ color: var(--muted); }} a {{ color: var(--link); font-weight: 600; overflow-wrap: anywhere; }}
.who {{ display: flex; gap: 16px; align-items: center; margin: 20px 0 12px; }} .who > div:last-child {{ min-width: 0; }} .who p {{ margin: 0; }}
.ph {{ width: 96px; height: 120px; border-radius: 4px; overflow: hidden; flex: none; background: var(--chip); }}
.ph img {{ display: block; width: 100%; height: 100%; object-fit: cover; }}
.site {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 4px 16px; font: 600 13px/1.2 system-ui, sans-serif; margin: 0 0 16px; }}
.site span {{ display: flex; flex-wrap: wrap; gap: 4px 16px; }} .site a {{ text-decoration: none; }} .site a:hover, .site a:focus-visible {{ text-decoration: underline; }}
.mast {{ border-bottom: 1px solid color-mix(in srgb, var(--muted) 30%, transparent); padding-bottom: 12px; }}
.mast .name {{ font-size: 24px; line-height: 1.1; font-weight: 800; letter-spacing: -.01em; margin: 0; }} .mast .name a {{ color: var(--fg); text-decoration: none; }}
.follow {{ font: 600 15px system-ui, sans-serif; padding: 7px 16px; border-radius: 8px; border: 1px solid var(--link); background: none; color: var(--link); cursor: pointer; }}
.follow[aria-pressed="true"] {{ background: var(--link); color: var(--bg); }}
</style></head><body><main class="incoming">
<!-- (The site's header, as a state page's: 2026-12-23, the owner asked where it was.) -->
<nav class="site" aria-label="Site"><a href="../../">&larr; State Bill Tracker</a><span><a href="../../your-bills/">Your bills</a><a href="../../your-legislators/">Your legislators</a><a href="../../about/">About</a></span></nav>
<header class="mast"><p class="name"><a href="../">{P.SITE_NAME}</a></p></header>
<div class="who">{photo}<div>
<h1>{html_escape(title)}</h1>
<p class="muted">{party}{" · " if party else ""}{html_escape(line)}</p>
</div></div>
<p>New in {years}.{when} Their bills will be listed here.</p>
<p><button type="button" class="follow" id="follow" aria-pressed="false">Follow</button> <span class="muted" id="followNote">Their bills will show in Your bills once they take office.</span></p>
{f"<p>{reach}</p>" if reach else ""}{f'<p><a href="../{session}.html">All members in {years}</a></p>' if listed else ""}
<script>
// Follow now, before they take office (2026-12-23, the owner): the same record lists_pages/memberfollow.js keeps
// (abt:memberfollows, "<st>:<slug>"), found by name and page address once their full page takes this one's place.
(() => {{
  const KEY = "abt:memberfollows", id = {json.dumps(f"{STATE}:{slug}")}, m = {json.dumps({"st": STATE, "slug": slug, "house": house, "name": x["name"], "title": TITLES[house]})};
  const read = () => {{ try {{ return JSON.parse(localStorage.getItem(KEY) || "{{}}") || {{}}; }} catch (e) {{ return {{}}; }} }};
  const btn = document.getElementById("follow"), show = () => {{ const on = !!read()[id]; btn.setAttribute("aria-pressed", String(on)); btn.textContent = on ? "Following" : "Follow"; }};
  btn.addEventListener("click", () => {{
    const o = read(), day = new Date().toISOString().slice(0, 10);
    if (o[id]) delete o[id]; else o[id] = {{ ...m, since: day, seen: day, known: null }};
    try {{ localStorage.setItem(KEY, JSON.stringify(o)); }} catch (e) {{}}
    show();
  }});
  show();
}})();
</script>
</main></body></html>
"""


def incoming_pages(session):
    """{slug: html}: a page for each new member of the 2027 session (incoming_page()), until that session is the main one."""
    then = P.session_of(next_session.YEAR)
    if then <= session:
        return {}
    try:
        lists = next_session.member_lists(STATE, P, then, legislators(session), False)
    except Exception as e:  # (As on the session's own page: no list rather than no build.)
        print(f"   LOOK: no pages for {then}'s new members: {type(e).__name__}: {e}")
        return {}
    rows = [(h, x) for h, xs in lists.items() for x in xs if x.get("page")]
    if not rows:
        return {}
    opens, listed = session_opens(then), bool(next_session.empty_session(STATE, P, SESSIONS, session))
    return {x["page"]: incoming_page(x, h, then, opens, listed, x["page"]) for h, x in rows}


def next_legs(session, current):
    """The members a later session's sponsors link to (2026-12-28, the owner: 2027's prefiled bills named their sponsors
    without links): that session's own roster (next_session.member_lists(): returning members' pages, members-elect's
    pages, incoming_pages()), else today's members. [{"house", "name", "slug"}], as legislators() gives them."""
    now = legislators(current)
    try:
        lists = next_session.member_lists(STATE, P, session, now, False) or {}
    except Exception as e:
        print(f"   LOOK: {session}'s sponsors linked to today's members: no roster ({type(e).__name__}: {e})")
        lists = {}
    out = [{"house": h, "name": x["name"], "slug": (x.get("href") or x.get("page") or "").rstrip("/")}
           for h, xs in lists.items() for x in xs if x.get("name") and (x.get("href") or x.get("page"))]
    return out or now


def kept_pages(legs, session):
    """{slug: html}: the address of every member who had a page at the end of 2026 (states/members_2026.json) and no
    longer has that one: "No longer in office" with their bills and their successor (2026-12-11, the owner: "what will
    happen to the pages of outgoing ones?"), or on to their new address. Nothing while the member list is short of whole:
    a bad download isn't an election."""
    import balance
    from states import seated as S
    facts = balance.table()[STATE]["seats"]
    if any(sum(l["house"] == h for l in legs) < n * 0.9 for h, n in facts.items()):
        return {}
    out, slugs, then = {}, {l["slug"]: l for l in legs}, next_session.kept_members(STATE)
    for slug, (seat, name, party, where, *said) in then.items():
        house, district = seat[0], re.match(r"\d+", seat[2:]).group()
        mine = [l for l in legs if l["house"] == house and S.same_member(l["name"], name)]
        mine = [l for l in mine if str(l["district"]) == district] or mine or [l for l in legs if name_key(l["name"]) == name_key(name)]
        if len(mine) == 1:
            if mine[0]["slug"] != slug:
                out.setdefault(slug, moved_page(mine[0]["slug"]))
            continue
        if mine:
            continue  # (two it could be: say nothing)
        now = [l for l in legs if l["house"] == house and str(l["district"]) == district]
        page = former_page({"name": name, "party": party}, seat, P.session_of(2026), None, now if len(now) == 1 else [], session, where, said[0] if said else "")
        # (Where the address is a new member's of the same last name, first-last.)
        key = name_key(name)
        out.setdefault(slug if slug not in slugs else key.replace(" ", "-"), page)
    # (A new member whose page was at first-last before, the last name's address being someone else's: incoming_page().)
    for l in legs:
        key = name_key(l["name"])
        if l["slug"] in then and l["slug"] == key.split()[-1] and name_key(then[l["slug"]][1]) != key:
            out.setdefault(key.replace(" ", "-"), moved_page(l["slug"]))
    return out


def html_escape(x):
    return str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")

# ---- Statistics people can act on ----
# Titles of laws that are local or ceremonial (naming a road, one property's tax exemption,
# one town's arrangement), counted separately from substantive laws.
CEREMONIAL = re.compile(
    r"designat|dedicat|\bnam(e|es|ing)\b.*\b(highway|bridge|road|route|interchange|building)|"
    r"(to file|to receive|retroactive).*(exemption|exempt status)|real property tax exemption|"
    r"legaliz\w*,? validat|in the (town|village|city|county) of|of the (town|village|city|county) of|"
    r"authoriz\w* (the )?(town|village|city|county|school district|fire district)", re.I)


def reached(r):
    """How far a bill ever got this session (not where it is now)."""
    k = r["keyDates"]
    passed_s, passed_a = bool(k[1]), bool(k[2])
    # (A bill that passed both houses passed each, whatever dates its record kept: Vermont's older records often lack the
    # House's, so 462 "passed the House" against 1,076 "passed both houses", 2026-12-25. One house (Nebraska's "L"): none.)
    if r["stage"] >= 3 and LOW != "L":
        passed_s = passed_a = True
    return {
        "floor": bool(k[0]) or passed_s or passed_a,
        "passS": passed_s,
        "passA": passed_a,
        # Each house passing its own version, or passing in different years, isn't passing both.
        "both": r["stage"] >= 3,
        "law": r["stage"] == 5,
    }


# Bills whose contents became law inside a larger bill ({id(record)}, part_of()'s, filled by compute()): the odds chart's
# third ending (2026-12-01).
INSIDE_REC = set()
# The sessions (cycles, with STAT_CYCLE) whose records say which bills did: every full session, and a light one whose file
# carries `partOf` (states/light.py's mark_part_of()); filled by compute(). insights()' insideBy counts only these.
INSIDE_SESSIONS = set()


def odds_points(r, got):
    """The odds chart's points a bill reached ({point: True}), as insights() and write_compare() count them. A bill whose
    contents became law inside a larger bill also counts under "in:<the last step it reached>" (intro, floor, house, both),
    [bills, 0]: the chart's "Became law inside a larger bill", flowing from where it stopped (sankey.js). Only bills that
    stopped short of the governor (part_of() marks no others)."""
    points = {"intro": True, "floor": got["floor"], "passS": got["passS"], "passA": got["passA"], "both": got["both"],
              "house": got["passS"] or got["passA"], "vetoed": r["stage"] == 6,
              # Vetoed, then the veto overridden: a law, but the governor said no.
              "overridden": r["stage"] == 5 and bool(r["keyDates"][6])}
    if id(r) in INSIDE_REC and not got["law"]:
        last = "both" if got["both"] else "house" if points["house"] else "floor" if got["floor"] else "intro"
        points["in:" + last] = True
    return points


def apart(r):
    """A record left out of the statistics: a placeholder bill ("shell"), or a special session's bill shown with the year's
    ("xs", the special session's place in the year; 2026-12-10, the owner)."""
    return bool(r.get("shell") or r.get("xs"))


def without_shells(loaded, hist):
    """Illinois's shell bills (placeholders never rewritten into real bills) left out of the statistics, with each
    session's history renumbered to match."""
    keep = {s: [i for i, r in enumerate(loaded[s][0]) if not apart(r)] for s in loaded}
    return ({s: ([loaded[s][0][i] for i in keep[s]],) + tuple(loaded[s][1:]) for s in loaded},
            {s: defaultdict(dict, {k: hist[s][i] for k, i in enumerate(keep[s]) if i in hist[s]}) for s in loaded})


# Legislatures elected for two years that hold a different session each year (Arkansas's regular session in odd years
# and fiscal session in even ones, Wyoming's general and budget sessions, Kentucky's short and long ones): the
# statistics and /compare/ treat each odd-even pair as one two-year cycle, as New York's two-year sessions are
# (STAT_CYCLE in the profile). Each session keeps its own page: bills die when it ends.
CYCLE = bool(getattr(P, "STAT_CYCLE", False))
SESSION_OF = {}  # id(record) -> its own session, for records pooled into a cycle


def cyc(s):
    """The cycle a session belongs to, named by its first (odd) year; the session itself elsewhere."""
    return s - (s + 1) % 2 if CYCLE else s


def to_cycles(loaded, hist):
    """Sessions pooled into cycles: {cycle: (records,)} and their histories, other sessions' versions named by cycle."""
    out, h = {}, {}
    for s in sorted(loaded):
        c = cyc(s)
        recs = out.setdefault(c, ([],))[0]
        hc = h.setdefault(c, defaultdict(dict))
        for i, r in enumerate(loaded[s][0]):
            SESSION_OF[id(r)] = s
            if i in hist[s]:
                hc[len(recs)] = {k: [cyc(e[0])] + list(e[1:]) for k, e in hist[s][i].items()}
            recs.append(r)
    return out, h


@contextlib.contextmanager
def cycle_years():
    """While statistics are worked out by cycle: two years each, and the cycle under way is the current one."""
    global YEARS, CURRENT
    old = YEARS, CURRENT
    YEARS, CURRENT = 2, cyc(CURRENT)
    try:
        yield
    finally:
        YEARS, CURRENT = old


def party_map(s, recs):
    """parties() for a session, or for a cycle each of its sessions' own."""
    if not CYCLE:
        return parties(s, recs)
    out = {}
    for real in sorted({SESSION_OF.get(id(r), s) for r in recs}):
        out.update(parties(real, [r for r in recs if SESSION_OF.get(id(r), s) == real]))
    return out


def insights(loaded, hist, current):
    shells = sum(1 for s in loaded for r in loaded[s][0] if r.get("shell"))
    loaded, hist = without_shells(loaded, hist)
    # The session still running never counts as past, also on a page for an earlier session of another kind.
    past = [s for s in sorted(loaded) if s != current and s != CURRENT]
    # States whose sessions alternate between long and short (Oregon, Connecticut): compare a session only with past
    # sessions of the same kind, when there is one. A 35-day session with 300 bills isn't a slow 160-day one.
    past_kind = P.session_kind(current) if hasattr(P, "session_kind") and not CYCLE else ""
    if past_kind and any(P.session_kind(s) == past_kind for s in past):
        past = [s for s in past if P.session_kind(s) == past_kind]
    # Each topic also comes as "t|g" (general bills only: not about one place, person or group, nor a
    # naming), and "all|n" covers the narrow ones, for the Statistics switch and each bill's odds line.
    base = ["all"] + list(P.TOPICS)
    topics = base + [t + "|g" for t in base] + ["all|n"]

    def has(r, t):
        t, _, kind = t.partition("|")
        if kind and (kind == "n") != narrow_bill(r):
            return False
        return t == "all" or t in r["topics"]

    current_comms = {f"{h} · {n}" for r in loaded[current][0] for h, n, _ in r["firstComms"]}
    # A new session has few bills in its first weeks; until then, use the committees of the one before.
    if len(loaded[current][0]) < 2000 and past:
        current_comms |= {f"{h} · {n}" for r in loaded[past[-1]][0] for h, n, _ in r["firstComms"]}

    # Where bills die: share of bills each committee let out, current session and past sessions. (Past sessions whose records
    # name the committee mostly for the bills that got out are left out of every committee's figures: the profile's
    # COMM_UNNAMED, Chicago's 2019-23, docs/data-traps.md, 2026-12-22.)
    comm_unnamed = getattr(P, "COMM_UNNAMED", {}) or {}
    cpast = [s for s in past if s not in comm_unnamed]
    def committee_table(sessions, minimum=True):
        out = {t: defaultdict(lambda: [0, 0, 0]) for t in topics}
        for s in sessions:
            for r in loaded[s][0]:
                for house, name, left in r["firstComms"]:
                    for t in topics:
                        if has(r, t):
                            c = out[t][f"{house} · {name}"]
                            c[0] += 1
                            c[1] += left
                            c[2] += r["stage"] == 5
        # Only committees that exist this session; defunct ones would only confuse. Every one of those is shown (each row
        # gives its number of bills, so a share from a handful reads as what it is).
        return {t: {k: v for k, v in d.items() if k in current_comms and (not minimum or v[0] >= (40 if t == "all" else 15))} for t, d in out.items()}

    # Each step's odds, for an opened bill's next step (2026-11-23): of past sessions' bills, per committee (by house and
    # name, as committee_table() keys them) how many got out of it, counted apart for bills that hadn't passed the other
    # house when they got there ("fresh") and bills that had ("after": the other house passed it first, or it never passed
    # this one); the same for each house's committees together, for a committee with few bills; and per house, of the bills
    # that got out of its committee or passed it (or, with one house, reached its floor), how many passed it.
    def pass_day(r, h):
        d = r["keyDates"][1 if h == "S" else 2]
        return min(d.split(";")) if d else ""
    two_houses = any(r["keyDates"][1] for s in past for r in loaded[s][0])
    # ([4], [5]: of those that didn't get out, how many became law inside a larger bill that went through the same committee,
    # fresh and after: an omnibus bill's, OMNI_REC, 2026-11-30; they didn't stop there.)
    st_comm, st_house, st_floor = defaultdict(lambda: [0, 0, 0, 0, 0, 0]), defaultdict(lambda: [0, 0, 0, 0, 0, 0]), defaultdict(lambda: [0, 0])
    for s in past:
        for r in loaded[s][0]:
            out_of = {}
            for h, name, left in (r["firstComms"] if s in cpast else ()):
                other = ("S" if h != "S" else LOW) if two_houses else ""
                o, mine = (pass_day(r, other) if other else ""), pass_day(r, h)
                after = bool(o) and (not mine or o < mine)
                folded = not left and f"{h} · {name}" in OMNI_REC.get(id(r), ())
                for c in (st_comm[f"{h} · {name}"], st_house[h]):
                    c[2 if after else 0] += 1
                    c[3 if after else 1] += bool(left)
                    c[5 if after else 4] += folded
                out_of[h] = out_of.get(h, False) or bool(left)
            for h in (("S", LOW) if two_houses else (LOW,)):
                if out_of.get(h) or pass_day(r, h) or (not two_houses and r["keyDates"][0]):
                    st_floor[h][0] += 1
                    st_floor[h][1] += bool(pass_day(r, h))
    # (The omnibus counts only where there are any: the stats part stays as it was elsewhere.)
    trim = lambda v: v if v[4] or v[5] else v[:4]
    steps = {"comm": {k: trim(v) for k, v in st_comm.items() if k in current_comms and max(v[0], v[2]) >= 20},
             "house": {k: trim(v) for k, v in st_house.items()}, "floor": dict(st_floor),
             }

    # What usually happens next: of bills that reached each point, how many became law.
    odds = {t: defaultdict(lambda: [0, 0]) for t in topics}
    # Per session whose records say which bills became law inside a larger bill (all but the light history's): of the bills
    # that reached each point, how many did ({t: {session: {point: [bills, inside]}}}), so the headline and "Once a bill
    # gets this far" can give that share over those sessions alone (2026-12-01, the owner: never mix years).
    inside_by = {t: defaultdict(lambda: defaultdict(lambda: [0, 0])) for t in topics}
    # The odds chart's two strands (ODDS_SPLIT in the profile, 2026-12-22, the owner: Chicago's Mayor's ordinances beside
    # Alderpersons'): the same counts for the bills its record marks as the executive's own ("program"), drawn darker.
    split = getattr(P, "ODDS_SPLIT", None)
    odds_top = {t: defaultdict(lambda: [0, 0]) for t in topics} if split else None
    st_grp = defaultdict(lambda: [0, 0])
    for s in past:
        for r in loaded[s][0]:
            got = reached(r)
            points = odds_points(r, got)
            inside = any(p.startswith("in:") for p in points)
            mine = bool(split and r.get("program"))
            if split:
                # (And the committee step per group and kind, "top|g" or "rest|n": [bills, got out of committee], every
                # bill counted, for the opened bill's line, 2026-12-22, the owner: an Alderperson's ordinance was told the
                # committee's 92%, the Mayor's lifting it. Not per committee: Chicago's 2019-23 records name the committee
                # for 1,213 of the ordinances that got out but 63 of the 561 that died, docs/data-traps.md.)
                c = st_grp[f"{'top' if mine else 'rest'}|{'n' if r.get('narrow') else 'g'}"]
                c[0] += 1
                c[1] += bool(points.get("floor"))
            for t in topics:
                if has(r, t):
                    for p, ok in points.items():
                        if ok:
                            odds[t][p][0] += 1
                            odds[t][p][1] += got["law"]
                            if mine:
                                odds_top[t][p][0] += 1
                                odds_top[t][p][1] += got["law"]
                            if s in INSIDE_SESSIONS and not p.startswith("in:"):
                                c = inside_by[t][s][p]
                                c[0] += 1
                                c[1] += inside
    # (Only topics with such bills: the stats part stays as it was elsewhere.)
    inside_by = {t: {s: dict(v) for s, v in d.items()} for t, d in inside_by.items()
                 if any(c[1] for v in d.values() for c in v.values())}

    # Timing: how much floor action comes at the very end of each year's session.
    timing = []
    for s in past:
        for year in range(s, s + span(s)):
            dates = [d for r in loaded[s][0] for i in (1, 2) for d in r["keyDates"][i].split(";") if d.startswith(str(year))]
            if not dates:
                continue
            # The regular session ends in June; later votes are special sessions.
            regular = [d for d in dates if d <= f"{year}-07-15"]
            if not regular:
                continue
            # A one-day special session (e.g. July 2022) isn't the end of the regular session:
            # use the last day with a full slate of votes.
            per_day = Counter(regular)
            # (Ohio's Legislature meets all year, and some years have no day with 20 passages: then the last one.)
            last = max((d for d, n in per_day.items() if n >= 20), default=max(regular))
            from datetime import date, timedelta
            cut = (date.fromisoformat(last) - timedelta(days=21)).isoformat()
            timing.append({"year": year, "votes": len(regular), "lastVote": last,
                           "final3wk": sum(cut < d <= last for d in regular)})
    signed = [r["keyDates"][5] for s in past for r in loaded[s][0] if r["keyDates"][5]]
    # The governor's decisions: by month (past sessions) and by calendar year (all sessions).
    gov_months = defaultdict(lambda: [0, 0])
    gov_years = defaultdict(lambda: [0, 0, 0])  # signed, vetoed (overridden or not), of those overridden
    for s in sorted(loaded):
        if s in LIGHT:
            continue
        for r in loaded[s][0]:
            for i, kind in ((5, 0), (6, 1)):
                d = r["keyDates"][i]
                # A veto is the governor's decision even when it was overridden: the override (a "signed" date in
                # some states' records) isn't also counted as signing it.
                if not d or (kind == 0 and r["keyDates"][6]):
                    continue
                if kind == 1 and r["stage"] == 5:
                    gov_years[f"{d[:4]}|{P.governor_on(d)}"][2] += 1
                who = P.governor_on(d)
                if s != current:
                    gov_months[f"{who}|{d[5:7]}"][kind] += 1
                gov_years[f"{d[:4]}|{who}"][kind] += 1
    late_sign = sum(d[5:7] in ("10", "11", "12") for d in signed)

    # (Light sessions have no links between a bill's versions, no co-sponsor names and may predate the profile's governors:
    # what reads those counts full sessions only.)
    hpast = [s for s in past if s not in LIGHT]
    # Persistence: how many earlier sessions laws took, and what happens to bills that die.
    persist = {t: [0, 0, 0, 0, 0] for t in topics}  # laws with 0, 1, 2, 3+ earlier sessions; total
    for s in hpast[1:]:
        for i, r in enumerate(loaded[s][0]):
            if r["stage"] != 5:
                continue
            n = len({e[0] for e in hist[s][i].values() if e[0] < s})
            for t in topics:
                if has(r, t):
                    persist[t][min(n, 3)] += 1
                    persist[t][4] += 1
    comeback = {t: [0, 0, 0] for t in topics}  # died in committee; reintroduced next session; later became law
    for s in hpast[:-1]:
        nxt = s + span(s)
        for i, r in enumerate(loaded[s][0]):
            if r["stage"] != 0:
                continue
            later = [e for e in hist[s][i].values() if e[0] > s]
            for t in topics:
                if has(r, t):
                    c = comeback[t]
                    c[0] += 1
                    c[1] += any(e[0] == nxt for e in later)
                    c[2] += any(e[2] == 5 for e in later)

    # Bills that sat in committee all of the first year: [bills, approved by a committee in the second year, law].
    stuck = {t: [0, 0, 0] for t in topics}
    # (Not in a cycle of two sessions: bills die at the end of the first.)
    for s in (past if YEARS > 1 and not CYCLE else []):
        y2 = str(s + 1)
        for r in loaded[s][0]:
            kd = r["keyDates"]
            if r["first"] >= y2 or (kd[0] and kd[0] < y2):
                continue
            for t in topics:
                if has(r, t):
                    stuck[t][0] += 1
                    stuck[t][1] += bool(kd[0])
                    stuck[t][2] += r["stage"] == 5

    # Bills that died in committee, by what happened there: [died, back next session, later law].
    comm_fate = {t: {k: [0, 0, 0] for k in ("none", "amended", "held", "defeated", "passed")} for t in topics}
    for s in hpast[:-1]:
        for i, r in enumerate(loaded[s][0]):
            if r["stage"] != 0:
                continue
            later = [e for e in hist[s][i].values() if e[0] > s]
            for t in topics:
                if has(r, t):
                    c = comm_fate[t][r["commFate"]]
                    c[0] += 1
                    c[1] += any(e[0] == s + span(s) for e in later)
                    c[2] += any(e[2] == 5 for e in later)

    # What happened to bills that died, by how far they got: [died, back next session, later law].
    fate = {t: {k: [0, 0, 0] for k in ("committee", "floor", "oneHouse", "vetoed")} for t in topics}
    for s in hpast[:-1]:
        nxt = s + span(s)
        for i, r in enumerate(loaded[s][0]):
            k = {0: "committee", 1: "floor", 2: "oneHouse", 6: "vetoed"}.get(r["stage"])
            if not k:
                continue
            later = [e for e in hist[s][i].values() if e[0] > s]
            for t in topics:
                if has(r, t):
                    c = fate[t][k]
                    c[0] += 1
                    c[1] += any(e[0] == nxt for e in later)
                    c[2] += any(e[2] == 5 for e in later)

    # The current session's most persistent bills: introduced in the most earlier sessions.
    cur_recs = loaded[current][0]
    tries = []
    for i, r in enumerate(cur_recs):
        earlier = sorted({e[0] for e in hist[current][i].values() if e[0] < current})
        if len(earlier) >= 3:
            best = max((e[2] for e in hist[current][i].values() if e[0] < current), default=-1)
            tries.append((len(earlier), i, earlier[0], best))
    tries.sort(key=lambda x: (-x[0], -rank(x[3]) if x[3] >= 0 else 1, x[1]))
    persistent = {}
    for t in topics:
        if "|" in t:
            continue
        rows = [x for x in tries if has(cur_recs[x[1]], t)][:12]
        persistent[t] = [[cur_recs[i]["nums"][0], cur_recs[i]["title"], n, first, best, cur_recs[i]["stage"]] for n, i, first, best in rows]

    # Co-sponsor counts and outcomes, past sessions: [bills, passed both houses, became law] per range.
    cosp_bins = [(0, 0), (1, 4), (5, 9), (10, 19), (20, 39), (40, 10 ** 6)]
    cosp = {t: [[0, 0, 0] for _ in cosp_bins] for t in topics}
    for s in past:
        for r in loaded[s][0]:
            j = next(i for i, (lo, hi) in enumerate(cosp_bins) if lo <= r["cosp"] <= hi)
            for t in topics:
                if has(r, t):
                    c = cosp[t][j]
                    c[0] += 1
                    c[1] += r["stage"] >= 3
                    c[2] += r["stage"] == 5

    # The same by the sponsors' party, as every party tag says it (sponsor_class(), the one-in-five rule: 2026-12-07, the
    # owner; until then "both parties" was any sponsor or co-sponsor of each): both parties, Democrats, Republicans.
    party = {}
    for s in sorted(loaded):
        if s in LIGHT:
            continue
        party_of = party_map(s, loaded[s][0])
        key = "past" if s != current else "current"
        for r in loaded[s][0]:
            k = {"B": "DR", "D": "D", "R": "R"}.get(sponsor_class(r, party_of))
            if not k:
                continue
            for t in topics:
                if has(r, t):
                    c = party.setdefault(key, {}).setdefault(t, {}).setdefault(k, [0, 0, 0])
                    c[0] += 1
                    c[1] += r["stage"] >= 3
                    c[2] += r["stage"] == 5

    # When things happen, by month of the session (0-11 first year, 12-23 second, ... to 12 * YEARS), counted from the
    # session's first month (MONTH_START: Chicago's terms start in May), then MONTHS_AFTER months after its end: bills
    # passed in its last weeks that the governor or mayor signs or vetoes the next January (New Jersey, Congress, New
    # York City), or up to four months later (Illinois); tracker.html's monthChart() shows the ones holding anything.
    # Bills introduced, first approved by a committee, first passed by each house, became law, vetoed.
    # The past sessions whose records date each step (2026-12-25: Nebraska's 2015-21 light records have no committee
    # dates, so Timing averaged 104 committee approvals a session against Odds' 414). A step no record of a session dates,
    # while a later step is dated, is missing from that session's source, not zero: the average leaves that session out.
    LATER = {"intro": ("comm", "passS", "passA", "signed"), "comm": ("passS", "passA", "signed"), "passS": ("signed",),
             "passA": ("signed",), "signed": (), "vetoed": ()}

    def month_dated(sessions):
        out = {}
        # (Dated for fewer than half the bills that reached it counts as undated: Vermont's 2015-21 records date the
        # House's passage for some bills only, so Timing read 92 House passages a session against 247 in the Senate and
        # Odds' 230; 2026-12-26.)
        for s in sessions:
            dated, got = defaultdict(int), defaultdict(int)
            for r in loaded[s][0]:
                k, g = r["keyDates"], reached(r)
                for key, d, hit in (("intro", r["first"] or "", True), ("comm", k[0], g["floor"]), ("passS", k[1], g["passS"]),
                                    ("passA", k[2], g["passA"]), ("signed", k[5] if r["stage"] == 5 else "", r["stage"] == 5)):
                    got[key] += hit
                    dated[key] += hit and len(d) >= 7
            ok = {key for key in got if dated[key] and dated[key] * 2 >= got[key]}
            for key, later in LATER.items():
                if key in ok or not any(x in ok for x in later):
                    out.setdefault(key, []).append(s)
        return {k: v for k, v in out.items() if len(v) < len(sessions)}

    def month_counts(sessions, dated=None):
        """dated: month_dated()'s answer; a session it leaves out of a step adds nothing to that step."""
        out = {t: {k: [0] * (12 * YEARS + MONTHS_AFTER) for k in ("intro", "comm", "passS", "passA", "signed", "vetoed")}
               for t in topics}
        for s in sessions:
            last = session_months(s)
            for r in loaded[s][0]:
                k = r["keyDates"]
                when = {"intro": r["first"] or "", "comm": k[0], "passS": k[1].split(";")[0], "passA": k[2].split(";")[0],
                        # A veto counts as one even when overridden; the override isn't the governor signing it.
                        "signed": k[5] if r["stage"] == 5 and not k[6] else "", "vetoed": k[6] or ""}
                for key, d in when.items():
                    if len(d) < 7 or (dated and key in dated and s not in dated[key]):
                        continue
                    # Bills prefiled in late fall count as introduced when the session opens.
                    m = max(0, (int(d[:4]) - s) * 12 + int(d[5:7]) - MONTH_START)
                    if m >= last:
                        if m - last >= MONTHS_AFTER:
                            continue
                        m = 12 * YEARS + m - last
                    for t in topics:
                        if has(r, t):
                            out[t][key][m] += 1
        return out

    # Bills that passed both houses but that the governor's office still hadn't requested on
    # today's date in the same year of past sessions: how many became law. Bills still waiting
    # late in the year are more often vetoed than bills overall.
    from datetime import date, datetime
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date()
    year = today.year - current
    waiting = None
    if year in (0, 1):
        md = today.strftime("%m-%d")
        n = law = 0
        kinds = {"g": [0, 0], "n": [0, 0]}
        for s in past:
            cut = f"{s + year}-{md}"
            for r in loaded[s][0]:
                k = r["keyDates"]
                ps, pa = k[1].split(";")[0], k[2].split(";")[0]
                decided = min(filter(None, [k[5], k[6]]), default="")
                if not (ps and pa) or max(ps, pa) > cut or (decided and decided <= cut) or (k[4] and k[4] <= cut):
                    continue
                n += 1
                law += r["stage"] == 5
                kind = "n" if narrow_bill(r) else "g"
                # By kind, and by topic within kind ("env|g"), for each bill's own odds line.
                for key in [kind] + [f"{tp}|{kind}" for tp in r["topics"]]:
                    kk = kinds.setdefault(key, [0, 0])
                    kk[0] += 1
                    kk[1] += r["stage"] == 5
        waiting = {"date": md, "year": year, "n": n, "law": law, "kinds": kinds}

    # How the governor's office has asked for bills in this month of past years: how many large
    # batches (days with 10 or more bills requested), days from request to decision, and when the
    # bills still waiting on today's date were requested later that year. Only the current governor.
    requests = None
    mm = today.strftime("%m")
    asked = defaultdict(int)   # request day -> bills
    lags, later = [], defaultdict(int)
    for s in sorted(loaded):
        for r in loaded[s][0]:
            k = r["keyDates"]
            d = k[4].split(";")[-1]
            if not d or d < P.GOV_SINCE:
                continue
            decided = min(filter(None, [k[5], k[6]]), default="")
            # Earlier requests this year count toward the time to a decision; the rest uses whole years.
            if d[5:7] == mm and decided:
                lags.append((date.fromisoformat(decided) - date.fromisoformat(d)).days)
            if d[:4] >= str(today.year):
                continue
            asked[d] += 1
            ps, pa = k[1].split(";")[0], k[2].split(";")[0]
            if ps and pa and max(ps, pa) <= f"{d[:4]}-{today:%m-%d}" < d:
                later[d[5:7]] += 1
    years = sorted({d[:4] for d in asked if d[:7] >= P.GOV_SINCE[:7] and d[5:7] == mm} |
                   {str(y) for y in range(int(P.GOV_SINCE[:4]) + (P.GOV_SINCE[5:7] > mm), today.year)})
    if len(years) >= 3 and len(lags) >= 30:
        batches = sorted(sum(1 for d, n in asked.items() if d[:7] == f"{y}-{mm}" and n >= 10) for y in years)
        total = sum(later.values())
        requests = {"month": int(mm), "batches": [batches[len(batches) // 4], batches[3 * len(batches) // 4]],
                    "days": sorted(lags)[len(lags) // 2],
                    "later": sorted([int(m), round(100 * n / total)] for m, n in later.items()) if total >= 30 else []}

    return {
        "shells": shells,
        "waiting": waiting,
        "requests": requests,
        "months": month_counts(past, month_dated(past)),
        "monthsDated": month_dated(past),
        "monthsNow": month_counts([current]),
        "monthStart": MONTH_START, "monthsAfter": MONTHS_AFTER, "monthsLen": session_months(current),
        "cosponsors": cosp,
        "party": party,
        "fate": fate,
        "commFate": comm_fate,
        "persistent": persistent,
        "pastSessions": past,
        # (The full sessions among them: what persistence, the party table and the governor's counts cover.)
        **({"fullPast": hpast} if hpast != past else {}),
        "pastKind": past_kind if past_kind and all(P.session_kind(s) == past_kind for s in past) else "",
        "committees": {"current": committee_table([current], minimum=False), "past": committee_table(cpast, minimum=False)},
        **({"commSkipped": [comm_unnamed[s] for s in past if s in comm_unnamed]} if any(s in comm_unnamed for s in past) else {}),
        "odds": {t: dict(v) for t, v in odds.items()},
        **({"oddsTop": {t: dict(v) for t, v in odds_top.items()}, "oddsSplit": split} if split else {}),
        **({"insideBy": inside_by} if inside_by else {}),
        "steps": {**steps, **({"group": {k: v for k, v in st_grp.items() if v[0] >= 40}} if st_grp else {})},
        "timing": timing,
        "lateSigning": [late_sign, len(signed)],
        "govMonths": dict(sorted(gov_months.items())),
        "govYears": [[k.split("|")[0], k.split("|")[1], v[0], v[1], v[2]] for k, v in sorted(gov_years.items())],
        "persistence": persist,
        "comeback": comeback,
        "stuck": stuck,
        # Counted by two-year cycle (STAT_CYCLE): pastSessions are cycles, named by their first year; cycleNow the one
        # under way.
        **({"cycle": 2, "cycleNow": current} if CYCLE else {}),
    }


def governor_record(done, current):
    """The governor's page's "Past sessions": per finished session and governor (the one in office the day of the decision,
    or the day the bill was sent), [session, surname, the day they took office, bills that reached them, signed (the
    history shows the signature), vetoed (overridden or not), of those overridden, law without signature (the history
    says so), no decision recorded, law with neither in the history (Alabama's "Became law: Act 2025-403")]. Counted as
    the page counts the current session (tracker.html's GOV_KINDS, signedLaw(), unsignedLaw(); stages.py's ports): stage 4
    to 6; a veto is the governor's even when overridden. A state whose records never show the signature
    (STATE.noSignatures) has the page add signed and the last together as "Became law"."""
    out = {}
    for s in sorted(done):
        if s >= current:
            continue
        for r in done[s][0]:
            if r["stage"] not in (4, 5, 6) or r.get("ballot") or r.get("xs"):
                continue
            k = r["keyDates"]
            day = next((d.split(";")[0] for d in (k[6], k[5], k[4], r["last"] or "") if d), "")
            if not day:
                continue
            name, start = governors.in_office(P, day)
            c = out.setdefault((s, start), [s, name, start, 0, 0, 0, 0, 0, 0, 0])
            c[3] += 1
            if k[6]:
                c[5] += 1
                c[6] += r["stage"] == 5
            elif r["stage"] == 5:
                if unsigned(r):
                    c[7] += 1
                elif has_signature(r):
                    c[4] += 1
                else:
                    c[9] += 1
            elif r["stage"] == 4:
                c[8] += 1
            else:
                c[5] += 1  # vetoed with no veto date in the record
    return [out[k] for k in sorted(out)]


def write_compare(done, hist, current, insight):
    """Each finished session's odds chart numbers, for /compare/ and the front page's "Bills that became law" map
    (compare_site.py), into data/compare.json. Counted as insights() counts its odds chart (reached(), the same steps),
    one session at a time, with what skews comparisons left out: placeholder bills (shell), narrow bills (local, person,
    naming: the Statistics tab's "general bills") and constitutional amendments. As a check, the same counts with the
    amendments kept, summed over the sessions the Statistics tab pools, must equal its "general bills" odds chart.
    {"state", "name", "years", "chart": {sankey settings}, "sessions": [{"session", "label", "kind", "odds": {step: [bills,
    of them law]}, "cfate": {how it died in committee: [bills]}, "fate": {where it died: [died, back next session, later
    law]} (when the next session is downloaded), "left": {"shell", "narrow", "const"}}]}."""
    loaded, hist_ = without_shells(done, hist)
    # (The chart's wording comes from profile.js: save_compare(), each build.)
    chart = {"linked": any(e[0] < s for s in loaded for d in hist_[s].values() for e in d.values())}
    sessions, check = [], defaultdict(lambda: [0, 0])
    for s in sorted(loaded):
        if s >= current or s == CURRENT:
            continue
        recs = loaded[s][0]
        odds, cfate, fate, paired = defaultdict(lambda: [0, 0]), {}, {}, 0
        left = {"shell": sum(1 for r in done[s][0] if r.get("shell")), "narrow": 0, "const": 0}
        nxt = s + span(s) in loaded and s not in LIGHT  # (a light session has no links to the next one's bills)
        for i, r in enumerate(recs):
            if narrow_bill(r):
                left["narrow"] += 1
                continue
            got = reached(r)
            points = odds_points(r, got)
            for p, ok in points.items():
                if ok:
                    check[(s, p)][0] += 1
                    check[(s, p)][1] += got["law"]
            # (Constitutional amendments, and laws sent to the voters instead of the governor: Arizona's, Colorado's.)
            if "const" in (r["topics"] or []) or r.get("ballot"):
                left["const"] += 1
                continue
            for p, ok in points.items():
                if ok:
                    odds[p][0] += 1
                    odds[p][1] += got["law"]
            paired += (r.get("twinLaws") or 0) if got["law"] else 0
            later = [e for e in hist_[s][i].values() if e[0] > s]
            back, law = any(e[0] == s + span(s) for e in later), any(e[2] == 5 for e in later)
            if r["stage"] == 0:
                c = cfate.setdefault(r["commFate"], [0, 0, 0])
                c[0] += 1
                c[1] += back
                c[2] += law
            k = {0: "committee", 1: "floor", 2: "oneHouse", 6: "vetoed"}.get(r["stage"])
            if k and nxt:
                c = fate.setdefault(k, [0, 0, 0])
                c[0] += 1
                c[1] += back
                c[2] += law
        label = f"{s}–{str(s + 1)[2:]}" if CYCLE else P.session_label(s)
        sessions.append({"session": s, "label": label, "kind": P.session_kind(s) if hasattr(P, "session_kind") and not CYCLE else "",
                         "odds": dict(odds), "cfate": cfate, "fate": fate if nxt else None, "left": left,
                         # Laws that are two of the state's law numbers (Virginia's identical bills, one record each).
                         **({"pairedLaws": paired} if paired else {})})
    # The check: the Statistics tab's general-bills odds chart is the same counts, amendments kept, over its sessions.
    stats = insight["odds"].get("all|g") or {}
    for p, v in stats.items():
        mine = [sum(check[(s, p)][j] for s in insight["pastSessions"]) for j in (0, 1)]
        if mine != list(v):
            print(f"compare: {p} is {mine}, the Statistics tab says {v}", file=sys.stderr)
    return {"state": STATE, "name": "Congress" if STATE == "us" else P.STATE_NAME, "years": YEARS, "chart": chart, "sessions": sessions,
            **({"cycle": True} if CYCLE else {})}


def save_compare(out):
    """write_compare()'s numbers, with the chart's wording from the state's profile.js, into data/compare.json."""
    st = profile_settings()
    chart = {"uni": LOW == "L" or bool(st["passedBothText"]),
             "passedBoth": st["passedBothText"] or "Passed both houses",
             "exits": st["oddsExits"],
             "heldLabel": st["heldLabel"], "exec": "the President" if STATE == "us" else "the governor",
             "linked": out["chart"]["linked"]}
    with open(os.path.join(GITHUB, "data", "compare.json"), "w", encoding="utf-8") as f:
        json.dump({**out, "chart": chart}, f, separators=(",", ":"), ensure_ascii=False)


def profiles(session, recs, legs, party_of, prev_recs=None, joined=None):
    """Each sitting legislator's numbers this session, and the median for their party in their house. prev_recs: the
    session before's records (who sponsored bills then); joined: the contacts' {seat: day} for members who took their
    seats after the session began, where the source gives it (Congress's)."""
    if not legs:
        return {}, {}
    resolve = assembly_resolver(session)
    by_seat = {L["id"]: L for L in legs}
    last_of = {L["id"]: name_key(L["name"]).split()[-1] for L in legs}
    match = member_matcher(legs)

    def seat_of(house, v):
        """The current seat of a version's sponsor: by district (a seat id like "S:52"), else by name
        (New Jersey's two Assembly members per district have ids like "A:12a")."""
        seat = f"{house}:{v.get('district')}"
        return seat if seat in by_seat else match(house, v["sponsor"], v.get("district"))
    stats = {L["id"]: {"sponsored": 0, "floor": 0, "passedHouse": 0, "both": 0, "laws": 0, "lawsLocal": 0,
                       "otherParty": 0, "floorVotes": 0, "missed": 0, "comms": {}} for L in legs}
    first_bill, votes_seen, named_days, totals = {}, [], defaultdict(set), []
    for r in recs:
        got = reached(r)
        local = narrow_bill(r) or bool(CEREMONIAL.search(r["title"] or ""))
        for v in r["vers"]:
            house = v["p"][0]
            seat = seat_of(house, v)
            if seat not in stats or name_key(v["sponsor"] or "").split()[-1:] != [last_of[seat]]:
                continue
            st = stats[seat]
            st["sponsored"] += 1
            st["floor"] += got["floor"]
            st["passedHouse"] += got["passS"] if house == "S" else got["passA"]
            st["both"] += got["both"]
            # The committee their own house sent the bill to first: [bills, approved, became law].
            for h, name, left in r["firstComms"]:
                if h == house:
                    c = st["comms"].setdefault(name, [0, 0, 0])
                    c[0] += 1
                    c[1] += left
                    c[2] += got["law"]
                    break
            if got["law"]:
                st["lawsLocal" if local else "laws"] += 1
            mine = "D" if "Democrat" in (by_seat[seat].get("party") or "") else "R" if "Republican" in (by_seat[seat].get("party") or "") else None
            others = {party_of.get((vv["p"][0], n)) for vv in r["vers"] for n in [vv["sponsor"]] + vv.get("cosponsors", [])}
            st["otherParty"] += bool(mine and (others - {mine, None}))
        for v in r["vers"]:
            seat = seat_of(v["p"][0], v)
            if seat in stats and v["actions"] and name_key(v["sponsor"] or "").split()[-1:] == [last_of[seat]]:
                first_bill[seat] = min(first_bill.get(seat, "9999"), v["actions"][0][0])
        for h, kind, comm, date, y, n, ny, *rest in r["votes"]:
            # (A voice vote, "VP"/"VF", names no one and counts no one: not a roll call anyone missed.)
            if kind != "F" or str(rest[0] if rest else "").startswith("V"):
                continue
            absent, day = set(), str(date)[:10]
            for m, code in ny:
                if isinstance(m, str):
                    # Members named by seat already ("A:12a").
                    seat = m
                else:
                    mh, who = m
                    d = who if mh == "S" else resolve(who)
                    seat = f"{mh}:{d}" if d else None
                if seat in stats:
                    named_days[seat].add(day)
                    if code in ("E", "A"):
                        absent.add(seat)
            votes_seen.append((h, day, absent))
            # The roll call's count of members: yes, no and everyone it names otherwise (joiners()).
            totals.append((h, day, (y or 0) + (n or 0) + sum(1 for _, code in ny if code != "N")))
    # Members who joined during the session: count only the votes taken since (and the page shows none before: tracker.html's
    # voteOf()). Until 2026-12-02 that was anyone whose first bill came after March 1 (Michigan's Speaker Matt Hall, first
    # sponsor of one in June 2026, lost every earlier vote: 631 members in 40 states on the live site); now only on evidence
    # (joiners()).
    leaders = {f"{h}:{name_key(who[0])}" for h, who in (getattr(P, "LEADERS", {}) or {}).items() if who}
    leaders = {k for k in stats if f"{k[0]}:{name_key(by_seat[k]['name'])}" in leaders}
    before = set()
    for r in prev_recs or []:
        for v in r["vers"]:
            words = name_key(v.get("sponsor") or "").split()
            if words:
                before.add((v["p"][0], words[-1]))
    # (And members the contacts say served before the session: their "since", Virginia's and New Jersey's.)
    incumbents = {k for k in stats if (k[0], last_of[k]) in before or (by_seat[k].get("since") or session) < session}
    start = joiners(stats, first_bill, named_days, totals, leaders | incumbents, joined, session)
    for seat, d in start.items():
        stats[seat]["start"] = d
    # (In the build's log, to read over: a member here who sat from the start loses every earlier vote on their page.)
    if start:
        print(f"   joined mid-session ({len(start)}): " + "; ".join(f"{by_seat[k]['name']} ({k}) {d}" for k, d in sorted(start.items())),
              file=sys.stderr)
    for h, date, absent in votes_seen:
        for seat in stats:
            if seat[0] == h and date >= start.get(seat, ""):
                stats[seat]["floorVotes"] += 1
                stats[seat]["missed"] += seat in absent
    groups = defaultdict(list)
    for seat, st in stats.items():
        p = by_seat[seat].get("party") or ""
        code = "D" if "Democrat" in p else "R" if "Republican" in p else None
        if code and st["sponsored"]:
            groups[f"{seat[0]}:{code}"].append(st)

    def median(xs):
        xs = sorted(xs)
        return xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2

    peers = {}
    for g, sts in groups.items():
        peers[g] = {"members": len(sts)}
        for k in ("sponsored", "floor", "passedHouse", "both", "laws", "lawsLocal", "otherParty", "missed", "floorVotes"):
            peers[g][k] = median([x[k] for x in sts])
    for st in stats.values():
        st["comms"] = sorted(([k] + v for k, v in st["comms"].items()), key=lambda c: -c[1])
    return stats, peers


def seat_fills(totals, held=3):
    """[(house, day, members counted)] of floor roll calls -> {house: [(first day empty, last day empty, day filled,
    seats filled)]}. Where a house's roll calls account for every member (yes, no and each member named otherwise add up
    to the same count day after day: on 80% of voting days the same as the day before), a day the count rises to a level
    held on `held` voting days or more from a lower one held as long: seats empty from the lower level's first day to the
    last voting day before the rise (the member may have been sworn in during a recess between them)."""
    by = defaultdict(lambda: defaultdict(int))
    for h, day, t in totals:
        by[h][day] = max(by[h][day], t)
    out = {}
    for h, days in by.items():
        xs = sorted(days.items())
        if len(xs) < 2 * held or sum(a[1] == b[1] for a, b in zip(xs, xs[1:])) < 0.8 * (len(xs) - 1):
            continue
        runs = []  # [first day, count, voting days]
        for day, t in xs:
            if runs and runs[-1][1] == t:
                runs[-1][2] += 1
            else:
                runs.append([day, t, 1])
        held_runs = [r for r in runs if r[2] >= held]
        out[h] = [(a[0], max(d for d, _ in xs if d < b[0]), b[0], b[1] - a[1]) for a, b in zip(held_runs, held_runs[1:]) if b[1] > a[1]]
    return out


def joiners(seats, first_bill, named_days, totals, sitting=(), joined=None, session=None):
    """{seat: day} for members seated after the session began. The contacts' days where the source gives them (`joined`:
    Congress's). Otherwise only on the roll calls' evidence (seat_fills()): a seat filled whose member sponsored no bill
    while seats were empty or before, wasn't named on a roll call then, isn't the chamber's leader and sponsored no
    bills in that house the session before (`sitting`). Where more members fit than seats were filled, the evidence can't
    say who joined, and no one is cut: a quiet member's votes hidden would be wrong too (Delaware's Senate, 2025: the two
    seats filled on March 11 fit Daniel Cruce and Ray Seigfried, elected February 15, and no one else)."""
    if joined is not None:
        return {k: d for k, d in joined.items() if k in seats}
    out = {}
    for h, found in seat_fills(totals).items():
        for empty, last, day, n in found:
            fits = [k for k in seats if k[0] == h and k not in out and k not in sitting and first_bill.get(k, "9999") > last
                    and not any(empty <= d <= last for d in named_days.get(k, ()))]
            if len(fits) <= n:
                out.update((k, min(day, first_bill.get(k, day))) for k in fits)
    # Between a two-year session's years (an appointment or a special election while the Legislature was out, so no roll
    # call shows the seat empty): a member who sponsored bills only in the second year, never named on a roll call in the
    # first though their house's roll calls named members on 20 days or more, and who sat in neither the session before
    # nor as a leader: from their first sign in the second year (Hawaii's Joe Gedeon, Daisy Hartsfield and Rachele
    # Lamosao, appointed for 2026; Michigan's Senator Chedrick Greene, elected in 2026).
    if session and getattr(P, "YEARS", 2) >= 2:
        y1, y2 = str(session), str(session + 1)
        days_y1 = defaultdict(set)  # house -> first-year days its roll calls named a member
        for k, days in named_days.items():
            days_y1[k[0]] |= {day for day in days if day[:4] == y1}
        for k in seats:
            if k in out or k in sitting or (first_bill.get(k) or "")[:4] != y2 or len(days_y1[k[0]]) < 20:
                continue
            if not any(day[:4] == y1 for day in named_days.get(k, ())):
                out[k] = min([first_bill[k]] + [day for day in named_days.get(k, ()) if day[:4] == y2])
    return out


_PEOPLE_NOW = {}


def people_now():
    """Current legislators keyed by page slug, with the sessions each one served in (set by the build)."""
    return _PEOPLE_NOW


def person_history(loaded, current, legs):
    """Each sitting legislator's bills in every loaded session, by the name they sponsor under,
    with the typical (median) member of the same party and house that session:
    [[session, house, sponsored, passed both houses, laws, typical sponsored, typical both, typical laws]]."""
    def median(xs):
        xs = sorted(xs)
        return xs[len(xs) // 2] if len(xs) % 2 else (xs[len(xs) // 2 - 1] + xs[len(xs) // 2]) / 2

    match = member_matcher(legs)
    out = defaultdict(list)
    for s in sorted(loaded):
        recs = loaded[s][0]
        party_of = parties(s, recs)
        counts = defaultdict(lambda: [0, 0, 0])  # (house, sponsor) -> [bills, both, laws]
        district = {}
        for r in recs:
            got = reached(r)
            for v in r["vers"]:
                if v["sponsor"] and v.get("district"):
                    district[(v["p"][0], v["sponsor"])] = v["district"]
            for who in {(v["p"][0], v["sponsor"]) for v in r["vers"] if v["sponsor"]}:
                c = counts[who]
                c[0] += 1
                c[1] += got["both"]
                c[2] += got["law"]
        groups = defaultdict(list)
        # (No member with a party, the nonpartisan bodies (Nebraska, the city councils): the typical member of the house;
        # a party-only median read 0 beside every number, 2026-12-25.)
        anyp = any(party_of.get(who) for who in counts)
        for who, c in counts.items():
            if party_of.get(who) or not anyp:
                groups[(who[0], party_of.get(who) if anyp else None)].append(c)
        typical = {g: [median([c[i] for c in cs]) for i in range(3)] for g, cs in groups.items()}
        # (One member under two spellings, Chicago's "Walter Burnett Jr." and "Walter R. Burnett", is one row: a bill both
        # name counts once. Two rows for one term, 66 and 46 bills, contradicted his page's header; 2026-12-25.)
        bills = defaultdict(set)
        for r in recs:
            got = reached(r)
            for who in {(v["p"][0], v["sponsor"]) for v in r["vers"] if v["sponsor"]}:
                seat = match(who[0], who[1], district.get(who))
                if seat:
                    bills[(seat, who[0])].add((id(r), got["both"], got["law"]))
        firsts = {}
        for (house, name), c in counts.items():
            seat = match(house, name, district.get((house, name)))
            if seat and (seat, house) not in firsts:
                firsts[(seat, house)] = typical.get((house, party_of.get((house, name)) if anyp else None), [0, 0, 0])
        for (seat, house), ty in firsts.items():
            got = bills[(seat, house)]
            out[seat].append([s, house, len(got), sum(1 for x in got if x[1]), sum(1 for x in got if x[2])] + ty)
    return dict(out)


def member_matcher(legs):
    """Matches a name as bills or committee lists spell it ("Joseph P. Addabbo Jr.") to a
    current legislator listed under another form ("Joe Addabbo"): by seat when the district is
    known, else by last name within the house, else last name plus first initial."""
    by_seat = {L["id"]: L for L in legs}
    by_last = defaultdict(list)
    for L in legs:
        k = name_key(L["name"])
        if k:
            by_last[(L["id"][0], k.split()[-1])].append(L)

    def match(house, name, district=None):
        k = name_key(name or "")
        if not k:
            return None
        last = k.split()[-1]
        L = by_seat.get(f"{house}:{district}") if district else None
        if L and name_key(L["name"]).split()[-1:] == [last]:
            return L["id"]
        cands = by_last.get((house, last), [])
        for pick in (cands, [c for c in cands if name_key(c["name"]) == k], [c for c in cands if name_key(c["name"])[0] == k[0]]):
            if len(pick) == 1:
                return pick[0]["id"]
        return None
    return match


def net_counts(recs, key):
    """Co-sponsorship counts for the network chart. key(house, sponsor name) gives a node id or
    None. Returns bills sponsored per node, co-sponsor -> sponsor counts (same house), and
    Senate sponsor -> Assembly sponsor counts for bills both carried."""
    spons, w, cross = Counter(), Counter(), Counter()
    for r in recs:
        carriers = {"S": set(), LOW: set()}
        for v in r["vers"]:
            h = v["p"][0]
            s = key(h, v["sponsor"], v.get("district")) if v["sponsor"] else None
            if not s:
                continue
            spons[s] += 1
            carriers[h].add(s)
            for c in v.get("cosponsors", []):
                ck = key(h, c)
                if ck and ck != s:
                    w[(ck, s)] += 1
        for a in carriers["S"]:
            for z in carriers[LOW]:
                cross[(a, z)] += 1
    return spons, w, cross


def net_views(spons, w, cross, info, minimum=3):
    """The network for the Senate, the Assembly and both houses, as the page draws it:
    {view: {"nodes": [[id, label, party, bills]], "links": [[a, b, share, kind]]}}. Each member
    keeps their strongest few ties; the same rules as the live chart on the current page."""
    out = {}
    for sel in ("S", LOW, "B"):
        houses = ("S", LOW) if sel == "B" else (sel,)
        ids = [k for k in spons if info.get(k) and k[0] in houses]
        idset = set(ids)

        def pairs(m, kind, directed):
            res = {}
            for (a, s), c in m.items():
                if a not in idset or s not in idset or c < minimum:
                    continue
                share = c / spons[s] if directed else c / min(spons[a], spons[s])
                k = tuple(sorted((a, s)))
                p = res.setdefault(k, [k[0], k[1], 0.0, kind, 0])
                p[2] = max(p[2], share)
                p[4] += c
            return list(res.values())
        keep = {}
        groups = [(pairs(w, "co", True), 2 if sel == "B" else 4)]
        if sel == "B":
            groups.append((pairs(cross, "x", False), 2))
        # Rank ties by how many bills two members share, not by share of a sponsor's bills:
        # a member with few bills would otherwise be everyone's "strongest" tie.
        for lst, n in groups:
            for x in ids:
                mine = sorted((p for p in lst if x in p[:2]), key=lambda p: (-p[4], -p[2]))[:n]
                for p in mine:
                    keep[(p[0], p[1], p[3])] = p
        # Members with no strong ties are drawn too, as dots on their own.
        out[sel] = {"nodes": [[k, info[k][0], info[k][1], spons[k]] for k in ids],
                    "links": [[a, b, c, kind] for a, b, s, kind, c in keep.values()]}
    return out


def session_network(s, recs):
    """One session's network, with members named as that session's bills name them: from all
    bills, and from laws only (fewer bills, so 2 shared laws make a tie)."""
    party_of = parties(s, recs)
    key = lambda h, n, d=None: f"{h}:{n}" if party_of.get((h, n)) else None
    info = {f"{h}:{n}": [f"{TITLES.get(h, h)} {n}", p] for (h, n), p in party_of.items()}
    laws = [r for r in recs if r["stage"] == 5]
    return {"all": net_views(*net_counts(recs, key), info), "law": net_views(*net_counts(laws, key), info, minimum=2)}


def network_since(loaded, legs):
    """Today's members, with ties added up over every loaded session they served together."""
    key = member_matcher(legs)
    out = {}
    for kind in ("all", "law"):
        spons, w, cross = Counter(), Counter(), Counter()
        for s in sorted(loaded):
            recs = loaded[s][0] if kind == "all" else [r for r in loaded[s][0] if r["stage"] == 5]
            a, b2, c = net_counts(recs, key)
            spons += a
            w += b2
            cross += c
        out[kind] = (spons, w, cross)
    info = {}
    for L in legs:
        p = L.get("party") or ""
        code = "D" if "Democrat" in p else "R" if "Republican" in p else None
        if code:
            info[L["id"]] = [f"{L['title']} {L['name']}", code]
    return {kind: net_views(*counts, info) for kind, counts in out.items()}


# ---- Similar bills: same session, matched on the words of the title and summary and the law
# sections amended. Bills about one place, person or group (and road namings) are left out,
# since they'd only match each other.
SIM_STOP = set("""the a an of to and or for in on by with relates relating certain provides provide requires require establishes
establish authorizes authorize such any all from that this which shall may be are is as at its their other into under within
than law laws section sections act state new york department commissioner program programs including include includes
relation thereto amend amends amending enacts enact chapter
addressing address addresses prohibiting prohibit prohibits creating create creates establishing requiring regarding
concerning providing making makes increasing increase decreasing reducing allowing allow allows permitting""".split())
# (The title verbs from "addressing" on, 2026-12-26: with no summary to compare, Vermont's "Addressing barriers to
# blenderized tube feeding" matched "Addressing and preventing chronic absenteeism", and "Prohibiting ... a recount
# committee" matched "Prohibiting geoengineering".)
_SECTIONS = re.compile(r"§+\s*([\d\w.\-]+(?:\s*(?:,|&|-)\s*[\d\w.\-]+)*)")


def _law_terms(code):
    """'Amd §§2803 & 4902, Pub Health L' -> ['§Pub Health L:2803', '§Pub Health L:4902']"""
    out = []
    for seg in (code or "").split(";"):
        parts = seg.rsplit(",", 1)
        if len(parts) < 2:
            continue
        law = parts[1].strip()
        for m in _SECTIONS.finditer(parts[0]):
            out += [f"§{law}:{n}" for n in re.split(r"\s*(?:,|&)\s*", m.group(1)) if re.match(r"^\d", n)]
    return out


def _sim_words(text):
    out = []
    for w in re.findall(r"[a-z][a-z'-]+", text.lower()):
        w = w.strip("'-")
        if len(w) < 3 or w in SIM_STOP:
            continue
        if w.endswith("s") and len(w) > 4 and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


def divided_vote(r):
    """65536 when a recorded floor vote on the bill, in either house, had at least one in ten of those voting against;
    131072 when it has recorded floor votes and none had anyone against; else 0 (tracker.html's DIVIDED, the owner's
    2026-12-23 "Floor vote" filter). Voice votes ("VP"/"VF") and motions to reconsider ("R...") name no one: left out."""
    votes = nos = 0
    for h, kind, comm, date, y, n, *rest in r.get("votes") or []:
        res = str((rest[1] if len(rest) > 1 else "") or "")
        if kind != "F" or res.startswith(("V", "R")) or not isinstance(y, int) or not isinstance(n, int) or y + n < 5:
            continue
        if n * 10 >= y + n:
            return 65536
        votes, nos = votes + 1, nos + n
    return 131072 if votes and not nos else 0

# A bill whose contents became law inside a larger bill (states/part_of.py): the profile's PART_OF adds what the record
# doesn't say.
def law_notes(session):
    """What happened to a law after it passed, entered by hand from a court's ruling, a legislature or a news report
    (states/<st>/law_notes.json, 2026-12-15, the owner: "Do all these laws still stand?"): {"<session>:<number>": {"status",
    "since", "words" (under 12, plain: "Struck down by an Ohio court, Oct 2024"), "source", "source_name", "checked",
    "note" (for people)}}. {number: [words, source, source name, status]} for the session; the page shows them after "Became law"
    (tracker.html's laterNote(), issues_site.py's later_note()). A monthly check keeps them current (notes/law-notes.md)."""
    path = os.path.join(os.path.dirname(P.__file__), "law_notes.json")
    try:
        raw = json.load(open(path))
    except (OSError, ValueError):
        return {}
    out = {}
    for k, v in raw.items():
        s_, _, num = k.partition(":")
        if s_ != str(session) or not isinstance(v, dict) or not v.get("words") or not v.get("source"):
            continue
        out[note_key(num)] = [v["words"], v["source"], v.get("source_name", ""), v.get("status", "")]
    return out


def note_key(num):
    """A bill number as law_notes() keys it: no spaces or dots, no version letter ("S.B.174" and "SB 174A" are "SB174")."""
    return re.sub(r"(?<=\d)[A-Z]$", "", re.sub(r"[\s.]", "", num).upper())


def ballot_results(session):
    """Certified results of measures the Legislature sent to the voters, entered by hand from an official source
    (states/<st>/ballot_results.json, the owner's plan: {"<session>:<number>": {"election": "2025-11-04", "result":
    "approved" | "rejected", "yes": 52.1, "source": "<the election board's page>"}}). {number: [result, yes %, election
    day, words, challenge, source, more]} for the session (lists_pages/billfacts.js's resultWords() reads it; tracker.html's
    ballotText() links the last two).

    Besides a result (2026-12-02), an entry can say what the record can't: "scheduled" (an election other than the one
    the state's rule predicts, from the resolution or the election office: {"election": "2027-04-17"}), "removed" (taken
    off the ballot by a court: {"date": the order's day}) or "withdrawn" (by the Legislature: {"date"}), each with
    optional "words" for the status; and on a result, "challenge" ("certification challenged in court": Texas's 2021
    Proposition 2). Each needs its "source", as a result does; "note" is for people."""
    path = os.path.join(os.path.dirname(P.__file__), "ballot_results.json")
    try:
        raw = json.load(open(path))
    except (OSError, ValueError):
        return {}
    out = {}
    for k, v in raw.items():
        s_, _, num = k.partition(":")
        if s_ != str(session) or not isinstance(v, dict) or not v.get("source"):
            continue
        res = v.get("result")
        if res in ("approved", "rejected"):
            # ("unofficial": true, a result entered before the state certified it, the owner's rule of 2026-12-15: said
            # on the page until the certified figures replace it.)
            row = [res, v.get("yes"), v.get("election", ""), v.get("words", ""),
                   v.get("challenge", "") or ("the count isn't certified yet" if v.get("unofficial") else "")]
        elif res in ("removed", "withdrawn") and v.get("date"):
            row = [res, None, v["date"], v.get("words", ""), ""]
        elif res == "scheduled" and v.get("election"):
            row = [res, None, v["election"], "", ""]
        else:
            continue
        # (Where to read more, 2026-12-15, the owner: "where does the data come from?": the official source, and "more", a
        # neutral page on a court case or a removal, a court's own order or a news report. The page links both.)
        row += [v.get("source", "") if res != "scheduled" else "", v.get("more", "")]
        # (Trailing empty fields left off: most entries are [result, yes %, day].)
        while len(row) > 3 and not row[-1]:
            row.pop()
        out[re.sub(r"(?<=\d)[A-Z]$", "", num.replace(" ", "").upper())] = row
    return out


def ballot_of(r, votes_):
    """The record's entry in ballot_results(), by any of its numbers; else what the converter found in the record
    (r["offBallot"]: [kind, day, words], Maryland's amendments a later bill withdrew: states/md/convert.py)."""
    for v in r["vers"]:
        k = re.sub(r"(?<=\d)[A-Z]$", "", v["p"])
        if k in votes_:
            return votes_[k]
    off = r.get("offBallot")
    if off:
        return [off[0], None, off[1]] + ([off[2]] if len(off) > 2 and off[2] else [])
    return None


def part_of(recs, session):
    """({record index: [the law it went into, its chapter, the law's day, the day the bill's history says so]}, {record
    index: [the bill not (yet) a law it went into, that day]}): states/part_of.py's find() and into(). While the session
    is running (its newest action in the last three weeks), a summary naming the bill it took a part from counts for
    into() too (Minnesota's House Research summaries of an omnibus bill as a house passed it: "[H.F. 764]"); after the
    session, only a law's do (a summary of a bill that then died isn't where the part ended up)."""
    from states import part_of as PO
    own = getattr(P, "part_of_number", None)
    found = PO.targets(recs, PO.fixed_for(P, session), own and (lambda t: own(t, session)), PO.statements(P.DATA, session))
    newest = max((r["last"] or "" for r in recs), default="")
    from datetime import date, timedelta
    running = session >= CURRENT and newest >= (date.fromisoformat(today_here()) - timedelta(days=21)).isoformat()
    return PO.find(recs, found=found), PO.into(recs, found=found, cited=running)


# A committee whose omnibus bill takes in other bills (2026-11-30, the owner): from finished laws, never a guess. A
# committee counts in a session when at least this many bills waiting in it became law inside an omnibus law that went
# through it in the same house.
OMNIBUS_MIN = 5
# {id(a record): the committees ("H · Finance") of the law it became law inside}, filled by compute() for insights().
OMNI_REC = {}


def omnibus_comms(done, inside_of=None):
    """{"comms": {"H · Public Safety Finance and Policy": [[session, bills that became law inside those laws, how many of
    them were waiting in this committee, [[a law, the bills inside it, that house's first passage of it (YYYY-MM-DD), 1
    when it's an omnibus bill (states/omnibus.py), the day a committee first approved it], ...]], ...]}, "share": {the same
    committee: [[session, bills sent to it, approved by it, became law inside one of those laws instead], ...]}, "sessions":
    [[session, bills that became law inside a larger bill, [[law, bills], ...]], ...]}: for the panel's ask to include a
    bill in its committee's omnibus bill and How's "Omnibus bills". A law's own path in a house names the committees it
    went through; a committee most omnibus laws go through (a money or rules committee: Minnesota's Ways and Means,
    Finance) isn't anyone's own omnibus committee and is left out."""
    comms, sessions, share = defaultdict(list), [], defaultdict(list)
    stuck, pics = defaultdict(list), []
    for s in sorted(done):
        recs = done[s][0]
        inside = inside_of[s] if inside_of and s in inside_of else part_of(recs, s)[0]
        if not inside:
            continue
        idx = {r["nums"][0]: j for j, r in enumerate(recs)}
        laws = Counter(v[0] for v in inside.values())
        # (Also the session's laws, and the biggest ones' short names: Statistics' "How 2023–24's laws passed".)
        sessions.append([s, len(inside), laws.most_common(6), sum(1 for r in recs if r["stage"] == 5),
                         {n: [omni_name(recs[idx[n]]["title"]), short_title(recs[idx[n]]["title"])]
                          for n, _ in laws.most_common(6) if n in idx}, len(laws)])
        pic = omni_pic(recs, idx, inside, laws, s)
        if pic:
            pics.append(pic)
        for c, row in omni_stuck(recs, inside, s).items():
            stuck[c].append(row)
        # (Each bill's version in each house: the committee it was waiting in.)
        pair = defaultdict(set)
        for i, v in inside.items():
            for ver in recs[i]["vers"]:
                if ver.get("committee"):
                    pair[(f'{ver["p"][0]} · {ver["committee"]}', v[0])].add(i)
        paths = Counter(c for n in laws for c in set(recs[idx[n]]["comms"]))
        from states import omnibus as OM
        omni = {recs[j]["nums"][0] for j in OM.find(recs, STATE)}
        # (A committee most of these laws went through, from which few of their bills came, is a money or rules committee;
        # one they all came from is the omnibus committee itself: West Virginia's Senate Judiciary.)
        waiting = Counter(c for (c, law), bills in pair.items() if c in recs[idx[law]]["comms"] for _ in bills)
        taken = Counter({c: sum(laws[n] for n in laws if c in recs[idx[n]]["comms"]) for c in paths})
        generic = {c for c in paths if paths[c] >= 3 and 2 * paths[c] > len(laws) and 2 * waiting[c] < taken[c]}
        got = defaultdict(list)
        for (c, law), bills in pair.items():
            if len(bills) >= OMNIBUS_MIN and c in recs[idx[law]]["comms"] and c not in generic:
                got[c].append((law, len(bills)))
        for c, ls in got.items():
            k = 1 if c.split(" · ")[0] == "S" else 2
            ls.sort(key=lambda x: -laws[x[0]])
            comms[c].append([s, sum(laws[law] for law, _ in ls), sum(n for _, n in ls),
                             [[law, laws[law], min((d for d in recs[idx[law]]["keyDates"][k].split(";") if d), default=""),
                               int(law in omni), min((d for d in recs[idx[law]]["keyDates"][0].split(";") if d), default="")]
                              for law, _ in ls]])
        # Of the bills sent to each such committee (firstComms, as insights()' step odds): how many it approved, and how
        # many more became law inside a larger bill that went through it ("share": the panel's line, 2026-11-30).
        for c in got:
            sent = left_ = folded = 0
            for i, r in enumerate(recs):
                for h_, name, left in r["firstComms"]:
                    if f"{h_} · {name}" != c:
                        continue
                    sent += 1
                    left_ += bool(left)
                    folded += bool(not left and i in inside and c in recs[idx[inside[i][0]]]["comms"])
            share[c].append([s, sent, left_, folded])
    return {"comms": dict(comms), "sessions": sessions, "share": dict(share), "stuck": dict(stuck), "pics": pics} if sessions else {}


# The fewest bills inside one law for How's picture (omni_pic()); and for a committee's line (omni_stuck()), this many
# bills still waiting in it when the session ended that became law inside a larger bill, of at least OMNI_STUCK_OF.
OMNI_PIC_MIN = 20
OMNI_STUCK_MIN = 5
OMNI_STUCK_OF = 20


def omni_name(title):
    """A law's title as a short name for How's picture and Statistics ("Public safety finance and policy bill" -> "public
    safety", "Enacts provisions relating to state designations" -> "state designations", Nebraska's "Appropriate funds for
    the expenses of Nebraska State Government ..." -> "state budget"), or "" when it stays long."""
    t = re.sub(r"\s*\(.*$", "", title or "").strip().rstrip(".")
    if re.match(r"appropriate funds for the (?:expenses|operation) of", t, re.I):
        return "state budget"
    t = re.sub(r"^(?:enacts|modifies|changes|establishes) (?:various )?provisions (?:relating|related) to ", "", t, flags=re.I)
    t = re.sub(r"\s+(?:finance and policy |finance |policy |omnibus |supplemental budget )?bill$", "", t, flags=re.I)
    t = re.split(r";| for the biennium", t)[0].strip(" ,")
    return (t[0].lower() + t[1:]) if t and len(t) <= 34 else ""


def short_title(title, n=70):
    """A title cut at a word to about n characters ("Consumer protection, monetary and financial institutions policy…")."""
    t = (title or "").strip()
    if len(t) <= n:
        return t
    return t[:t.rfind(" ", 0, n - 1)].rstrip(",;: ") + "…"


def omni_pic(recs, idx, inside, laws, s):
    """How's "Omnibus bills" picture (2026-12-03, the owner): the session's biggest law with OMNI_PIC_MIN or more bills
    inside it, as [session, law, its short name, bills inside, the first eight of them by the day they were introduced,
    the first of those days, the day nine in ten of them had been, the day a committee first approved the law, the day it
    last passed a house, the day it was signed] (YYYY-MM-DD; "" when not known), or None."""
    if not laws:
        return None
    law, n = laws.most_common(1)[0]
    if n < OMNI_PIC_MIN or law not in idx:
        return None
    k = recs[idx[law]]["keyDates"]
    first = lambda x: min((d for d in (x or "").split(";") if d), default="")
    last = lambda x: max((d for d in (x or "").split(";") if d), default="")
    bills = sorted((recs[i]["first"] or "", recs[i]["nums"][0]) for i, v in inside.items() if v[0] == law)
    days = [d for d, _ in bills if d]
    if not days:
        return None
    return [s, law, omni_name(recs[idx[law]]["title"]), n, [b for _, b in bills[:8]], days[0], days[int((len(days) - 1) * 0.9)],
            first(k[0]), max(last(k[1]), last(k[2])), first(k[5])]


def omni_stuck(recs, inside, s):
    """{"H · Public Safety Finance and Policy": [session, bills sent to it first (firstComms, as the step odds), how many
    it approved, bills still waiting in it when the session ended, how many of those became law inside a larger bill, [the
    laws most of them went into, up to two]]} for committees with OMNI_STUCK_MIN or more of those out of OMNI_STUCK_OF or
    more waiting (2026-12-03, the owner: the bill panel's "Of the rest, about 1 in 8 still became law inside a larger
    bill"). Waiting: a record that never left committee (stage 0), in each committee one of its versions was in."""
    waiting, into, sent, left = Counter(), defaultdict(Counter), Counter(), Counter()
    for i, r in enumerate(recs):
        for h_, name, ok in r["firstComms"]:
            sent[f"{h_} · {name}"] += 1
            left[f"{h_} · {name}"] += bool(ok)
        if r["stage"] != 0:
            continue
        for c in {f'{v["p"][0]} · {v["committee"]}' for v in r["vers"] if v.get("committee")}:
            waiting[c] += 1
            if i in inside:
                into[c][inside[i][0]] += 1
    return {c: [s, sent[c], left[c], waiting[c], sum(into[c].values()), [x for x, _ in into[c].most_common(2)]]
            for c in waiting if waiting[c] >= OMNI_STUCK_OF and sum(into[c].values()) >= OMNI_STUCK_MIN}


def similar_bills(recs, k=8, floor=0.35):
    """For each bill, up to k others with similarity >= floor, as [[index, percent], ...]."""
    import math
    n = len(recs)
    docs = []
    for r in recs:
        # A state can give a longer text to compare (California's digests) without putting it in the page.
        tf = Counter(_sim_words(r["title"]) * 2 + _sim_words((r.get("simText") or r["summary"])[:800]))
        for t in _law_terms(r["lawCode"]):
            tf[t] += 2
        docs.append(tf)
    df = Counter(t for d in docs for t in d)
    vecs = []
    for d in docs:
        v = {t: (1 + math.log(c)) * math.log(n / df[t]) for t, c in d.items() if df[t] > 1}
        top = dict(sorted(v.items(), key=lambda x: -x[1])[:30])
        norm = math.sqrt(sum(x * x for x in top.values())) or 1
        vecs.append({t: x / norm for t, x in top.items()})
    def whole(i, j):
        """Two records' cosine over all their words, those only one bill uses included (short records only)."""
        a, b = ({t: (1 + math.log(c)) * math.log(n / df[t]) for t, c in docs[x].items()} for x in (i, j))
        norm = math.sqrt(sum(x * x for x in a.values()) * sum(x * x for x in b.values())) or 1
        return sum(x * b.get(t, 0) for t, x in a.items()) / norm
    skip = [narrow_bill(r) or bool(r.get("shell")) for r in recs]  # (placeholder bills say nothing: Illinois's, Oklahoma's)
    index = defaultdict(list)
    for i, v in enumerate(vecs):
        if not skip[i]:
            for t, x in v.items():
                if df[t] <= 500:  # very common words don't say two bills are alike
                    index[t].append((i, x))
    out = []
    for i, v in enumerate(vecs):
        if skip[i]:
            out.append([])
            continue
        score, shared = defaultdict(float), Counter()
        for t, x in v.items():
            for j, y in index.get(t, ()):
                if j != i:
                    score[j] += x * y
                    shared[j] += 1
        # (Two words in common at least: one alone decided short titles, "The role and structure of the Agency of
        # Education" beside "Analyzing benefits cliffs within Vermont's public assistance benefits' structure", 2026-12-26.)
        score = defaultdict(float, {j: sc for j, sc in score.items() if shared[j] >= 2})
        # The vectors leave out words only one bill uses, which hardly matters in a long text and decides a short one
        # (a title of a few words, no summary of its own): Vermont's PR 3 ("Declaration of Rights; right to collectively
        # bargain") and PR 4 ("... government for the people; equality of rights") scored 90 on "constitutional",
        # "declaration" and "rights", and showed as "nearly the same". When either record has fewer than SHORT_WORDS
        # words, 70 or more ("nearly the same") also takes 0.70 counting every word of both; otherwise the pair stays
        # listed, at 69. Records with real text are unchanged.
        # (simOwn: a bill nothing else is the same as, the House's and Senate's district maps in Mississippi.)
        for j in score:
            if score[j] >= 0.695 and (recs[i].get("simOwn") or recs[j].get("simOwn")):
                score[j] = 0.69
            if score[j] >= 0.695 and min(len(docs[i]), len(docs[j])) < SHORT_WORDS and whole(i, j) < 0.70:
                score[j] = 0.69
        best = sorted(((sc, j) for j, sc in score.items() if sc >= floor), reverse=True)[:k]
        out.append([[j, round(sc * 100)] for sc, j in best])
    return out


SHORT_WORDS = 8  # similar_bills(): a record with fewer different words than this is too short to call nearly the same


def topic_ring(loaded):
    """The order of topics around the "Who works on what" ring: the arrangement where neighbors most often
    share bills, all the way around (exact, by dynamic programming; 13 topics is small). Fixed across
    sessions so the picture doesn't shift from day to day."""
    topics = [t for t in P.TOPICS if t != "const"]
    n, co = Counter(), Counter()
    for sn in loaded:
        for r in loaded[sn][0]:
            if narrow_bill(r):
                continue
            ts = [t for t in r["topics"] if t in topics]
            n.update(ts)
            for i, a in enumerate(ts):
                for b in ts[i + 1:]:
                    co[frozenset((a, b))] += 1
    # How strongly two topics go together, not just how big they are.
    w = lambda a, b: co[frozenset((a, b))] / ((n[a] * n[b]) ** 0.5 or 1)
    start = max(topics, key=lambda t: n[t])
    rest = [t for t in topics if t != start]
    k = len(rest)
    best = {(1 << i, i): (w(start, rest[i]), [i]) for i in range(k)}
    for mask in range(1, 1 << k):
        for last in range(k):
            if (mask, last) not in best:
                continue
            score, path = best[(mask, last)]
            for nxt in range(k):
                if mask & (1 << nxt):
                    continue
                key, cand = (mask | (1 << nxt), nxt), score + w(rest[last], rest[nxt])
                if key not in best or cand > best[key][0]:
                    best[key] = (cand, path + [nxt])
    full = (1 << k) - 1
    _, path = max((best[(full, last)][0] + w(rest[last], start), best[(full, last)][1]) for last in range(k))
    return [start] + [rest[i] for i in path]


def trends(loaded, titles_only=False):
    """Per subject: bills per 1,000 in each session, the first bill on it, who sponsors most now, laws. titles_only: a
    light session lacks summaries (Montana's archive), so every session is matched on titles alone, like for like.
    Where sessions alternate in kind and one kind holds few policy bills (Arkansas's even-year fiscal sessions, nearly all
    appropriations, which put every subject at zero each other year), the profile's TRENDS_KIND names the kind compared
    (P.session_kind()): only those sessions are counted, and "kind" says so on the page."""
    kind = getattr(P, "TRENDS_KIND", None)
    sessions = sorted(s for s in loaded if not kind or P.session_kind(s) == kind)
    def scan(pattern, nocase):
        rx = re.compile(pattern, re.I if nocase else 0)
        per, counts, first, now, laws, total = [], [], None, Counter(), 0, 0
        for sn in sessions:
            recs = loaded[sn][0]
            hits = [r for r in recs if rx.search(r["title"] if titles_only else r["title"] + " . " + r["summary"][:600])]
            per.append(round(1000 * len(hits) / max(1, len(recs)), 1))
            counts.append(len(hits))
            total += len(hits)
            laws += sum(r["stage"] == 5 for r in hits)
            for r in hits:
                for v in r["vers"]:
                    # Committees' bills (Connecticut's "General Law Committee") aren't a person's: left out.
                    if not v["sponsor"] or re.search(r"\bCommittee\b", v["sponsor"]):
                        continue
                    key = (sn, r["first"] or "", v["p"])
                    if first is None or key < first[0]:
                        first = (key, v["p"][0], v["sponsor"])
                    if sn == sessions[-1]:
                        now[(v["p"][0], v["sponsor"])] += 1
        lead = [[h, name, c] for (h, name), c in now.most_common(3)]
        return {"per": per, "n": counts, "bills": total, "laws": laws, "lead": lead,
                "first": [first[1], first[2], first[0][0], first[0][2]] if first else None}
    out = {"sessions": sessions, "subjects": [], "wording": [], **({"titlesOnly": True} if titles_only else {}),
           # (lastDone: the last session counted isn't the newest, Arkansas's 2025 in its 2026 fiscal session.)
           **({"kind": kind, **({"lastDone": True} if sessions and sessions[-1] < max(loaded) else {})} if kind else {})}
    for kind, label, pattern, nocase in P.TRENDS:
        out["subjects"].append({"kind": kind, "label": label, **scan(pattern, nocase)})
    for old, new, *note in P.WORDING:
        out["wording"].append({"old": [old[0], scan(old[1], True)["per"]], "new": [new[0], scan(new[1], True)["per"]] if new else None,
                               "note": note[0] if note else ""})
    return out


def outcomes(recs, inside=()):
    """Counts per topic: [bills, passed both houses or further, signed, vetoed, passed one house only, laws that are two
    of the state's own law numbers (Virginia's identical House and Senate bills, each pair one record: "twinLaws"), pairs
    made one record (states/twins.py), pairs both vetoed (one veto here, two in the state's own count: "twinVetoes"),
    bills whose contents became law inside a larger bill (inside: their record indices, part_of()'s; counted where they
    stopped, the Statistics tab's note says so)]."""
    out = defaultdict(lambda: [0, 0, 0, 0, 0, 0, 0, 0, 0])
    for i, r in enumerate(recs):
        if apart(r):  # Illinois's shell bills and special sessions' bills, as in insights()
            continue
        for t in ["all"] + r["topics"]:
            c = out[t]
            c[0] += 1
            c[1] += r["stage"] >= 3
            c[2] += r["stage"] == 5
            c[3] += r["stage"] == 6
            c[4] += r["stage"] == 2
            c[5] += r.get("twinLaws") or 0
            c[6] += "twinLaws" in r
            c[7] += r.get("twinVetoes") or 0
            c[8] += i in inside
    return dict(out)


def sec_line(x):
    """"(Sec. 70411) This section establishes ..." -> "Sec. 70411 establishes ...": the section's number stays, so the issue's
    box on the bill says where in the law it is (2026-11-25, the owner); other openings as they are."""
    # (Tidied: the summaries' spacing slips, "destructive devices . As", "entities ." and doubled spaces.)
    x = re.sub(r"\s+", " ", re.sub(r"\s+([.,;:)])", r"\1", re.sub(r"\(\s+", "(", x or ""))).strip()
    m = re.match(r"^\((?:Sec|Section)s?\.?\s*([^)]*)\)\s*(This section\s+)?", x)
    if not m:
        return x
    rest = x[m.end():]
    return f"Sec. {m.group(1)} {rest}" if m.group(2) else f"Sec. {m.group(1)}: {rest[:1].upper()}{rest[1:]}"


def bill_parts(session, r, text):
    """A large bill's main parts and its sections, for "What it does" (2026-11-25, the owner: H.R. 1 of the 119th showed
    only its formal title, "An act to provide for reconciliation ..."): {"main": [[issue id, issue name, its short name,
    the section's sentence (short), and the whole sentence when the short one is cut], ...] for each issue it's on through a section (issues.part_issues(), less issues.EXCLUDE), "secs":
    [each section's opening, short]}. None for a bill without sections."""
    import issues  # (imported where it's used, as write_issues() does)
    body = " ".join(x for j, x in enumerate((text or [])[:5]) if j in (0, 3, 4) and isinstance(x, str))
    secs = r.get("sections") or issues.sections(body)
    if not secs:
        return None
    head = f"{r['title']}. {r['summary'] or ''}"
    drop = issues.EXCLUDE.get(f"{STATE}:{session}:{re.sub(r'(?<=\d)[A-Z]$', '', r['nums'][0])}", {})
    from issues_site import SHORT  # (each issue's short name: "school vouchers")
    # (The whole sentence too, when the short one is cut: its "More", 2026-12-15, the owner.)
    def line(i):
        whole = re.sub(r"\s+", " ", sec_line(issues.part_section(i, secs))).strip()
        short = issues.short_line(whole)
        return [short] + ([whole] if short != whole else [])
    main = [[i, issues.BY_ID[i]["name"], SHORT.get(i, issues.BY_ID[i]["name"]), *line(i)]
            for i in issues.part_issues(head, body, secs) if i not in drop]
    return {"main": main, "secs": [issues.short_line(sec_line(x), 120) for x in secs]}


def bill_texts(session, recs):
    """Bill (base number, as the page keys it) -> [sponsor's statement, committee, date, committee statement,
    fiscal summary, and (when the state's text isn't a sponsor's statement) where it's from], from
    data/<state>/texts_<session>.json when the state has one."""
    path = os.path.join(P.DATA, f"texts_{session}.json")
    if not os.path.exists(path):
        return {}
    raw = json.load(open(path))
    out = {}
    for r in recs:
        ts = [raw[n] for n in r["nums"] if n in raw]
        if not ts:
            # (A large bill with sections and no text of its own: its main parts are "What it does".)
            parts = bill_parts(session, r, None) if r.get("sections") else None
            if parts:
                out[re.sub(r"(?<=\d)[A-Z]$", "", r["nums"][0])] = ["", "", "", "", "", "", parts]
            continue
        stmt = next((t["statement"] for t in ts if t.get("statement")), "")
        # (A paragraph said twice in a row is said once: states/lead_first.py's drop_repeats(), 2026-12-03.)
        stmt = "\n".join(LF.drop_repeats(stmt.split("\n"))) if "\n" in stmt else stmt
        stmt = caps_text(stmt, r)  # (New York's memos in capitals: states/allcaps.py)
        stmt = LF.drop_about_doc(stmt)  # ("This summary is a high-level orientation to the bill ...": lead_first.py)
        comm = max((t["committee"] for t in ts if t.get("committee")), key=lambda c: c[1], default=["", "", ""])
        fisc = next((t["fiscal"] for t in ts if t.get("fiscal")), "")
        label = next((t["label"] for t in ts if t.get("label")), "")
        t = [stmt, comm[0], comm[1], comm[2], fisc] + ([label] if label else [])
        # A large bill (sections): its main parts and every section, the text's 7th entry (tracker.html's whatItDoesHtml()).
        parts = bill_parts(session, r, t)
        out[re.sub(r"(?<=\d)[A-Z]$", "", r["nums"][0])] = (t + [""] * (6 - len(t)) + [parts]) if parts else t
    return out


def issue_inputs(session, recs, texts, party_of=None, long=False):
    """What write_issues() reads from a session's records: {"total", "active", "rows": [[record index, head (title and
    summary), body ("What it does"), number, title, stage, last action's date, "const" or "", year introduced, date it
    became law or "", whether the title is under eight words, the other numbers, the sponsors' party]]}. Worked out with
    the data (and kept with it, data_bundle()); the matching itself is redone when issues.py changes. long: each body is
    the opening of a long document (a light record's `what` from a hook with WHAT_LONG: issues.issues_of(long=True)),
    the rows' 15th field. "place": the record indices of bills for one city or county, kept only for the issues that
    take them (issues.PLACES, under the filter "One place": issue_matches()) and not counted in total or active."""
    rows, total, active, place = [], 0, {}, []
    for i, r in enumerate(recs):
        if r.get("shell"):
            continue
        if r.get("narrow") == "place":
            place.append(i)
        else:
            total += 1
            # Bills introduced or acted on in each calendar year, so the map can tell a year the legislature didn't meet
            # (Texas, Montana, Nevada and North Dakota in even years) from one with no bills on an issue.
            for y in {max(session, int((r["first"] or str(session))[:4])), int((r["last"] or "0")[:4] or 0)}:
                if y:
                    active[str(y)] = active.get(str(y), 0) + 1
        key = re.sub(r"(?<=\d)[A-Z]$", "", r["nums"][0])
        t = texts.get(key) or []
        # ("aka": a title the record was also known by, matched too: Alaska's official short title, 2026-11-26.)
        head = f"{r['title']}. {r['summary'] or ''}" + (f" {r['aka']}." if r.get("aka") else "")
        body = " ".join(x for j, x in enumerate(t[:5]) if j in (0, 3, 4) and isinstance(x, str))
        if len(t) > 5 and "the sponsor's own case" in (t[5] or ""):
            body = ""  # (a sponsor's memo argues as well as says what the bill does: not matched to issues, 2026-12-24)
        intro = max(session, int((r["first"] or str(session))[:4]))
        law = ""
        if r["stage"] == 5:
            law = (r["keyDates"][5].split(";")[-1] if len(r["keyDates"]) > 5 else "") or r["last"] or ""
        rows.append([i, head, body, r["nums"][0], r["title"], r["stage"], r["last"] or "",
                     "const" if "const" in (r["topics"] or []) else "", intro, law, len(r["title"].split()) < 8,
                     r["nums"][1:], sponsor_class(r, party_of or {}),
                     # A large bill's own sections (Congress's full CRS summary: issues.part_issues()), else [].
                     r.get("sections") or []] + ([True] if long else []))
    # (Each bill's first day, its introduction or prefiling: the issue feeds' order and dates, issues_site.py's feeds().)
    first = {row[0]: (recs[row[0]]["first"] or "")[:10] for row in rows}
    # (Each law's chapter or act number as the record has it: "412", "2023-16", "176 of 2023", "715 and 716" (Virginia's
    # identical House and Senate bills). The issue pages' rows say "Became law · Chapter 412, 2025": issues_site.py's law_no().)
    chapter = {}
    for row in rows:
        r = recs[row[0]]
        if row[5] == 5 and r.get("chapter"):
            chapter[row[0]] = f'{r["chapter"]} and {r["chapter2"]}' if r.get("chapter2") else str(r["chapter"])
    return {"total": total, "active": active, "rows": rows, "first": first, "chapter": chapter, "place": place}


def issue_matches(session, inputs):
    """Each bill of inputs (issue_inputs()) on at least one issue: (record index, number, title, stage, last action's
    date, "const" or "", year introduced, date it became law, short title?, other numbers, party, issue ids, filters,
    excerpts, issues through one section, anchors), the overrides applied. For write_issues() and issue_ids()."""
    import issues
    # Matching is most of a state's build time, and a bill's matches depend only on its text and issues.py's rules: each
    # bill's are kept (cached_json(), keyed by its title, summary and "What it does"), so only new or changed texts
    # (or a change to issues.py) are matched again.
    version = file_hash(os.path.join(HERE, "issues.py"))
    memo = cached_json(f"issues_{session}", version)
    seen = {}

    def match(head, body, secs, long=False):
        k = hashlib.sha1(f"{head}\0{body}\0{json.dumps(secs)}{chr(0) + 'long' if long else ''}".encode("utf-8")).hexdigest()[:20]
        if k not in memo:
            found = issues.issues_of(head, body, secs, long)
            parts = issues.part_issues(head, body, secs, long)
            both = f"{head} {body}"
            # (A larger bill's line under its title is the section that put it on the issue, as the summary says it:
            # "Establishes a nonrefundable tax credit of up to $1,700 for cash contributions ...".)
            # ("(Sec. 70411) This section establishes ..." -> "Sec. 70411 establishes ...": the section's number stays, so the
            # issue's box on the bill says where in the law it is; 2026-11-25, the owner.)
            psec = {i: sec_line(issues.part_section(i, secs or issues.sections(body))) for i in parts}
            # (And where in a long "What it does" in parts the match is, so the bill's card opened from the issue puts that
            # part first: issues.anchor(), "offset|words".)
            at = {i: issues.anchor(i, head, body, long, issues.part_section(i, secs or issues.sections(body)) if i in parts else "") for i in found}
            memo[k] = [found, {i: issues.filters_of(i, both) for i in found if issues.BY_ID[i].get("filters")},
                       {i: (psec[i][:1].upper() + psec[i][1:]) if i in psec else issues.excerpt(i, head, body, long=long) for i in found}, parts,
                       {i: x for i, x in at.items() if x}]
        seen[k] = memo[k]
        return memo[k]
    out = []
    # (Bills for one city or county: only on the issues that take them, issues.PLACES, under "One place".)
    place = set(inputs.get("place") or [])
    for i, head, body, num, title, stage, last, const, intro, law, short, others, party, *more in inputs["rows"]:
        found, filters, excerpts, parts, at = match(head, body, more[0] if more else [], len(more) > 1 and more[1])
        if i in place:
            found = [k for k in found if k in issues.PLACES]
            if not found:
                continue
            filters = {**filters, **{k: (filters.get(k) or []) + [issues.PLACE_FILTER] for k in found}}
            parts = [k for k in parts if k in found]
        # A bill the rules miss, put on an issue by hand with its reason (issues.OVERRIDES; empty since 2026-11-25).
        ov = issues.OVERRIDES.get(f"{STATE}:{session}:{re.sub(r'(?<=\d)[A-Z]$', '', num)}", {})
        extra = [k for k in ov if k not in found]
        if extra:
            found, parts = found + extra, parts + extra
            # (Its reason is the line under "One part of a larger bill": "Laws 2023, ch. 62, art. 4, secs. 123-125 enact ...".)
            excerpts = {**excerpts, **{k: ov[k] for k in extra if ov[k]}}
        # And one the rules put on an issue wrongly, taken off with its reason (issues.EXCLUDE).
        drop = issues.EXCLUDE.get(f"{STATE}:{session}:{re.sub(r'(?<=\d)[A-Z]$', '', num)}", {})
        if drop:
            found, parts = [k for k in found if k not in drop], [k for k in parts if k not in drop]
        if not found:
            continue
        out.append((i, num, title, stage, last, const, intro, law, short, others, party, found, filters, excerpts, parts, at))
    # Only this build's bills are kept, so the cache doesn't grow.
    save_cached_json(f"issues_{session}", version, seen)
    return out


def issue_ids(session, inputs):
    """Each bill's issues for its shard ({record index: ["ai", "~vouchers"]}, "~" where it's on the issue through one
    section of a larger bill), for the "Issues:" line at the foot of an opened bill's "What it does" (tracker.html's
    topicLine(); 2026-12-05, the owner). The same matches as the issue pages' (issue_matches()), from the same cache."""
    return {str(m[0]): [("~" if k in m[14] else "") + k for k in m[11]] for m in issue_matches(session, inputs)}


def issue_names():
    """{issue id: its name}, for the "Issues:" line (in the stats part, which every opened bill waits for)."""
    import issues
    return {i["id"]: i["name"] for i in issues.ISSUES}


def write_issues(session, inputs, page, current, labels=None, light=None):
    """A session's bills on each national issue (issues.py), into data/issues_<session>.json for issues_site.py, which
    builds the issue pages from every state's files, by calendar year: {"state", "name", "session", "years" (P.YEARS),
    "upcoming", "label", "page", "total" (bills counted, for scale), "active" ({year: bills introduced or acted on}), "bills": [[issue ids, {issue: [filters]}, number,
    title, stage, its latest news's day (not paperwork: bill_labels(); else the last action's), "const" or "", year
    introduced (the session's first year at the earliest, so a bill prefiled in December counts in its session's year), date it became law or "", {issue: the sentence that
    matched} for titles under eight words, the record's other numbers, the sponsors' party (sponsor_class(): "D", "R", "B"
    or ""), the status words (bill_labels()), the issues it's on through one section of a larger bill (issues.part_issues():
    the lists say "One part of a larger bill")], ...]}. Local bills for one
    place and placeholder bills are left out, as in the statistics (bills for one place stay on issues.PLACES, filtered
    "One place", and out of "total"). labels may be a function of the matched records'
    indices, giving {index: label}. With light (a light session's, write_light_issues()): a function of the same giving
    {"urls": {index: the legislature's own page for the bill, or ""}, "titles": whether the file has titles only, "facts":
    {index: light_facts()}}; each bill's link is then its 15th field, its facts the 16th, and the file says "light" (no page on this site) and "titles"."""
    import issues
    bills, idx, ats = [], [], {}
    for i, num, title, stage, last, const, intro, law, short, others, party, found, filters, excerpts, parts, at in issue_matches(session, inputs):
        bills.append([found, filters, num, title, stage, last, const, intro, law,
                      # Under a bare title ("Wages"), or a title that doesn't name the issue (a budget bill carrying
                      # an immigration package), the sentence that matched, so readers see why the bill is there.
                      {k: re.sub(r"\s*\((?:Sub)?[Pp]art [A-Z]+(?:-\d+)?\)", "", x) for k, x in excerpts.items()
                       if x and (short or k in parts or not issues.matches(issues.BY_ID[k], title))},
                      # The record's other numbers (New York's identical Assembly and Senate bills are one record).
                      others, party,
                      "",  # (the status words: below)
                      # The issues it's on through one of its sections ("One part of a larger bill").
                      parts])
        idx.append(i)
        if at.keys() & set(found):
            ats[num] = {k: x for k, x in at.items() if k in found}
    # (Status words, and a light session's links, are worked out for the matched bills alone when they're functions.)
    if callable(labels):
        labels = labels(idx)
    extra_ = light(idx) if light else None
    for b, i in zip(bills, idx):
        b[12] = labels[i][0] if labels else ""
        # The day of its latest news (bill_labels()'s newsDay: not paperwork or a change of sponsors), the day the issue
        # pages show and sort by, as the status rows' (2026-12-06: Congress's HR 1849 of 2025 showed Feb 4, 2026, the day
        # a new first sponsor was named, for a bill last referred in March 2025). A light record has no history: its last.
        if labels and len(labels[i]) > 2 and labels[i][2] and labels[i][2] < (b[5] or ""):
            b[5] = labels[i][2]
        if extra_:
            b.append(extra_["urls"].get(i) or "")
            # (And what the issue pages' short panel shows for it: light_facts(), in issues/<id>/light.json.)
            if extra_.get("facts"):
                b.append(extra_["facts"].get(i) or {})
    # The day each bill was introduced (or prefiled), for the main page's and the next session's bills: the issue feeds
    # (/issues/<id>/feed.xml, issues_site.py's feeds()) list the newest first. (A data bundle kept from before 2026-12-01
    # has none: the feeds then use the last action's day.)
    first = inputs.get("first") or {}
    firsts = {b[2]: first[i] for b, i in zip(bills, idx) if first.get(i)} if not extra_ and (page == "./" or session > current) else {}
    # ({number: its chapter or act number}, the laws': issue_inputs()'s "chapter"; none from a data bundle kept from before
    # 2026-12-05.)
    chapter = inputs.get("chapter") or {}
    chs = {b[2]: chapter[i] for b, i in zip(bills, idx) if b[4] == 5 and chapter.get(i)}
    notes = law_notes(session)
    out = {"state": STATE, "name": P.STATE_NAME, "session": session, "years": span(session),
           "upcoming": session > current,
           "label": P.session_label(session), "page": page, "total": inputs["total"], "active": inputs["active"], "bills": bills,
           **({"light": True, "titles": extra_["titles"]} if extra_ else {}), **({"first": firsts} if firsts else {}),
           **({"ch": chs} if chs else {}),
           # ({number: [words, source, source name]}: what happened to a law later, law_notes(), the laws' only.)
           **({"afterLaw": lt} if (lt := {b[2]: notes[k] for b in bills if b[4] == 5 and (k := note_key(b[2])) in notes}) else {}),
           # ({number: {issue: "offset|words"}}: where in a long "What it does" in parts the bill matched, issues.anchor().)
           **({"at": ats} if ats and not extra_ else {})}
    with open(os.path.join(GITHUB, "data", f"issues_{session}.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)


# The page's names for a record's key dates (tracker.html's KEY_DATES; keyDates has all but the first, intro).
KEY_DATES = ["intro", "floor", "passS", "passA", "died", "deliv", "signed", "vetoed"]


def light_label_inputs(recs):
    """A light session's records as label_inputs() gives them to bill_labels(), from what the file keeps: no actions,
    committees or links to other sessions."""
    out = []
    for r in recs:
        kd = [r["first"] or ""] + list(r["keyDates"] or [])
        dates = {k: ((kd[j] if j < len(kd) else "") or "").split(";")[-1] or None for j, k in enumerate(KEY_DATES)}
        out.append({"stage": r["stage"], "comm": "", "passedIn": r["passedIn"] or "", "topics": r["topics"] or [],
                    "ballot": bool(r.get("ballot")), "budget": bool(r.get("budget")), "title": r["title"], "summary": r["summary"] or "",
                    "lapsed": False, "passedAgain": False, "differ": r.get("differ") or "", "conf": bool(r.get("conf")), "rewrite": {"h": r["rewrite"][0], "day": r["rewrite"][1], "was": r["rewrite"][2], "newVer": len(r["rewrite"]) <= 3} if r.get("rewrite") else None,
                    "nums": [v["p"] for v in r["vers"]] or list(r["nums"]),
                    "chapter": r["chapter"] or 0, "veto": r.get("veto") or 0, "last": r["last"] or "",
                    "vers": [{"p": v["p"], "committee": "", "statusDesc": v.get("statusDesc") or "", "sponsor": v.get("sponsor") or "",
                              "actions": []} for v in r["vers"]],
                    "dates": dates, "earlier": [], "later": []})
    return out


def light_facts(r):
    """A light record's facts for the issue pages' short panel on an older bill (2026-12-04, the owner: an older bill opens
    in place too, never straight to the legislature's site): its sponsor ("s"; "p" prime sponsors, "co" co-sponsors), first
    committees ("c": [house letter, name]), its days ("d": introduced, passed the Senate, passed the House or Assembly,
    sent to the governor, signed, vetoed; "" where none), its chapter ("ch"; 0 for none) and what it does ("w": the
    summary, else "What it does", cut at 600 characters as the file keeps them). issues_site.py moves them out of the page
    into issues/<id>/light.json, read when an older bill is first opened."""
    kd = [r.get("first") or ""] + list(r.get("keyDates") or [])
    day = lambda j: ((kd[j] if j < len(kd) else "") or "").split(";")[-1][:10]
    v = (r.get("vers") or [{}])[0]
    comms = [[c[0], c[1]] for c in (r.get("firstComms") or []) if len(c) > 1 and c[1]]
    if not comms:
        comms = [list(c.split(" · ", 1)) for c in (r.get("comms") or [])[:2] if " · " in c]
    out = {"s": v.get("sponsor") or "", "p": v.get("primes") or 0, "co": r.get("cosp") or 0, "c": comms[:3],
           "d": [day(0), day(2), day(3), day(5), day(6), day(7)], "ch": r.get("chapter") or 0,
           "w": r.get("summary") or r.get("what") or ""}
    return {k: x for k, x in out.items() if x}


def light_urls(session, nums, current, profile_js, own=False):
    """Each bill's page on the legislature's own site, from the profile's STATE.billUrl(number, session), or "" where the
    profile has none for an older session (lists_pages/billurls.js: an address that's the same for another bill, or for
    this bill in the current session, or an aggregator's). Numbers written another way in older files ("HB19-1204",
    "H.B.109") are asked for as today's ("HB1204", "HB109"). own: a session's own bills (their bill pages' sameAs,
    write_status()): the profile's billUrl as that session's page runs it, kept even where it's the current session's."""
    import subprocess
    if not nums:
        return []
    asked = [re.sub(r"^([A-Z]+)\d{2}-(?=\d)", r"\1", n.replace(".", "")) for n in nums]
    run = subprocess.run(["node", os.path.join(HERE, "lists_pages", "billurls.js")], capture_output=True, text=True,
                         input=json.dumps({"profile": profile_js, "session": session, "current": current, "nums": asked, "own": own}))
    if run.returncode:
        print(f"  lists_pages/billurls.js failed: {run.stderr.strip()[-300:]}")
        return [""] * len(nums)
    return json.loads(run.stdout)


def write_light_issues(light, current):
    """Each light session's issues file (write_issues()), data/issues_<session>.json marked "light": its bills have no page
    on this site, so each links to the legislature's own (light_urls()) or to nothing."""
    if not light:
        return
    prof_js = state_profile_js(P)
    facts = {"c": False, "u": False, "e": {}, "v": "", "m": "", "t": []}
    linked = []
    for s, L in sorted(light.items()):
        def labels(idx, L=L, s=s):
            return dict(zip(idx, bill_labels(s, [L["labels"][i] for i in idx], prof_js, facts) if idx else []))

        def extra(idx, L=L, s=s):
            urls = light_urls(s, [L["nums"][i] for i in idx], current, prof_js)
            # (A special session's bill has its own address in the file, or "": states/light.py's add_specials().)
            urls = [(v[0]["link"] if (v := L["recs"][i].get("vers")) and "link" in v[0] else u) for i, u in zip(idx, urls)]
            linked.append(sum(1 for u in urls if u))
            return {"urls": dict(zip(idx, urls)), "titles": L["titles"], "facts": {i: light_facts(L["recs"][i]) for i in idx}}
        write_issues(s, L["issues"], "", current, labels, extra)
    print(f"   light history: issues files for {len(light)} older sessions ({', '.join(map(str, sorted(light)))}); "
          f"{sum(linked)} bills linked to the legislature's pages")


def label_inputs(session, recs, hist_s):
    """Each record as the page sees it, for bill_labels()."""
    bills, (pof, pin), votes_ = [], part_of(recs, session), ballot_results(session)
    # (What the closed rows' odds read, billfacts.js's stepNow() and oddsLine(): a bill about one place, person or group;
    # a stalled pair; a one-house bill reported out of, or held at the desk of, the other house. 2026-12-08.)
    sr = second_reports(recs)
    for i, r in enumerate(recs):
        kd = [r["first"] or ""] + list(r["keyDates"] or [])
        dates = {k: ((kd[j] if j < len(kd) else "") or "").split(";")[-1] or None for j, k in enumerate(KEY_DATES)}
        # (Every day each house passed it, as the page has them: billfacts.js's stepHouse() names a step's house by them.)
        for j, k in ((2, "passSAll"), (3, "passAAll")):
            dates[k] = [x for x in ((kd[j] if j < len(kd) else "") or "").split(";") if x]
        bills.append({"stage": r["stage"], "comm": r["comm"] or "", "passedIn": r["passedIn"] or "", "topics": r["topics"] or [], "program": r.get("program") or "",
                      "ballot": bool(r.get("ballot")), "budget": bool(r.get("budget")), "title": r["title"], "summary": r["summary"] or "",
                      "lapsed": bool(r.get("lapsed")), "passedAgain": bool(r.get("passedAgain")),
                      "differ": r.get("differ") or "", "conf": bool(r.get("conf")), "rewrite": {"h": r["rewrite"][0], "day": r["rewrite"][1], "was": r["rewrite"][2], "newVer": len(r["rewrite"]) <= 3} if r.get("rewrite") else None,
                      "nums": [v["p"] for v in r["vers"]], "chapter": r["chapter"] or 0, "veto": r["veto"] or 0, "last": r["last"] or "",
                      "vers": [{"p": v["p"], "committee": v["committee"] or "", "statusDesc": v["statusDesc"] or "", "sponsor": v["sponsor"] or "",
                                "actions": [[a[0], a[1]] for a in v["actions"]]} for v in r["vers"]],
                      "dates": dates, "earlier": sorted((e for e in hist_s[i].values() if e[0] < session), key=lambda e: (e[0], str(e[1]))),
                      "later": sorted((e for e in hist_s[i].values() if e[0] > session), key=lambda e: (e[0], str(e[1]))),
                      **({"partOf": pof[i]} if i in pof else {}), **({"into": pin[i]} if i in pin else {}),
                      # (A vetoed bill's floor votes from its veto on: "Override failed, 30–40", billfacts.js's overrideWords().)
                      **({"votes": [{"house": v[0], "kind": v[1], "date": str(v[3] or "")[:10], "yes": v[4], "no": v[5]}
                                    for v in r.get("votes") or [] if v[1] == "F" and str(v[3] or "")[:10] >= (dates.get("vetoed") or "")[:10]]}
                         if r["stage"] == 6 and dates.get("vetoed") else {}),
                      **({"narrow": True} if (r.get("narrow") or r.get("places")) else {}),
                      **({"stalledPair": True} if isinstance(r.get("stalledPair"), list) else {}),
                      **({"secondReport": sr[str(i)]} if str(i) in sr else {}),
                      **({"ballotResult": ballot_of(r, votes_)} if ballot_of(r, votes_) else {})})
    return bills


def bill_labels(session, bills, profile_js, facts, odds=None):
    """Each record's [status words, flags, latest day with news, that news in plain words], worked out by the code the state's page runs
    (lists_pages/billlabels.js: billfacts.js, watchrules.js and the profile, in Node) from the bill as the page sees it
    (label_inputs()). The answers are kept (cached_json()), keyed by all it reads, today's date included (the rules read
    it), so an unchanged state isn't run through Node again."""
    import subprocess
    js = [os.path.join(HERE, "lists_pages", f) for f in ("billlabels.js", "billfacts.js", "moves.js", "watchrules.js")]
    # (A finished session's words don't change with the date: its key leaves the date out, so a new day doesn't run it
    # through Node again. test/cache_same.sh's next-day check compares with a build that works everything out. Its year
    # stays in: a first passage the next Legislature didn't pass reads as died from the year after that Legislature ends,
    # billfacts.js's lapsedOf(), whose ends are each a December 31.)
    key = hashlib.sha256(json.dumps([profile_js, session, facts, bills, odds, today_here() if facts.get("c") or os.environ.get("KEEP_SESSIONS") == "off" else today_here()[:4]],
                                    ensure_ascii=False).encode("utf-8")).hexdigest()[:20]
    version = file_hash(*js)
    saved = cached_json(f"labels_{session}", version)
    if saved.get("key") == key and len(saved.get("out") or []) == len(bills):
        return saved["out"]
    # In batches (each bill's words are its own), and a batch Node crashes on is run once more: one run with a whole
    # session's histories (Illinois, New York: ~10,000 bills) sometimes died in Node itself ("double free or corruption")
    # on the publish runners, 2026-11-19 and -20, failing that state's build.
    out = []
    for start in range(0, len(bills), 2000):
        batch = json.dumps({"profile": profile_js, "session": session, "facts": facts, "bills": bills[start:start + 2000], **(odds or {})}, ensure_ascii=False)
        for attempt in (1, 2):
            run = subprocess.run(["node", os.path.join(HERE, "lists_pages", "billlabels.js")], capture_output=True, text=True, input=batch)
            if not run.returncode:
                break
            print(f"  lists_pages/billlabels.js failed (bills {start}-{start + 1999}, try {attempt}): {run.stderr.strip()[-300:]}")
        else:
            raise SystemExit(f"lists_pages/billlabels.js failed: {run.stderr[-2000:]}")
        out += json.loads(run.stdout)
    save_cached_json(f"labels_{session}", version, {"key": key, "out": out})
    return out


def real_steps(session, recs, current):
    """Each record's latest real step's day (not paperwork: billfacts.js's realStep(), run in Node by
    lists_pages/realsteps.js with the state's profile), for the list's "Latest step" sort (2026-11-28). Kept like
    bill_labels(): keyed by all it reads, so an unchanged state isn't run through Node again."""
    import subprocess
    js = [os.path.join(HERE, "lists_pages", f) for f in ("realsteps.js", "billfacts.js", "watchrules.js")]
    prof_js = state_profile_js(P)
    bills = [{"stage": r["stage"], "last": r["last"] or "", "nums": [v["p"] for v in r["vers"]],
              "dates": {}, "vers": [{"p": v["p"], "actions": [[a[0], a[1]] for a in v["actions"]]} for v in r["vers"]]} for r in recs]
    facts = {"c": session >= current, "u": session > current}
    key = hashlib.sha256(json.dumps([prof_js, session, facts, bills], ensure_ascii=False).encode("utf-8")).hexdigest()[:20]
    version = file_hash(*js)
    saved = cached_json(f"steps_{session}", version)
    if saved.get("key") == key and len(saved.get("out") or []) == len(bills):
        return saved["out"]
    out = []
    for start in range(0, len(bills), 2000):
        run = subprocess.run(["node", js[0]], capture_output=True, text=True,
                             input=json.dumps({"profile": prof_js, "session": session, "facts": facts, "bills": bills[start:start + 2000]}, ensure_ascii=False))
        if run.returncode:
            print(f"  lists_pages/realsteps.js failed: {run.stderr.strip()[-300:]}; sorting by the last action")
            return [r["last"] or "" for r in recs]
        out += json.loads(run.stdout)
    save_cached_json(f"steps_{session}", version, {"key": key, "out": out})
    return out


def follow_targets(session, recs):
    """{record index: the first number of the omnibus bill its contents are now in}: a bill in committee or on the floor
    whose own record (or, while the session runs, the omnibus bill's summary) says its contents went into a bill that isn't
    a law, where that bill took in 3 or more or is an omnibus bill (states/omnibus.py) and didn't itself go into another.
    tracker.html's followOf(), the same rule: the state's page asks about that bill (STATE.omnibusAsks), and the Watchlist and
    /your-bills/ group the bill as that one (2026-11-30). The bills that became law inside it are counted as foldedInto()
    counts them."""
    from states import omnibus as OM
    pof, pin = part_of(recs, session)
    took = Counter(v[0] for i, v in pof.items() if recs[i]["stage"] <= 3)
    took.update(v[0] for i, v in pin.items() if recs[i]["stage"] <= 2)
    idx = {n: j for j, r in enumerate(recs) for n in r["nums"]}
    omni, out = OM.find(recs, STATE), {}
    for i, (n, _) in pin.items():
        j = idx.get(n)
        if recs[i]["stage"] > 2 or j is None or j == i:
            continue
        folded = (j in pof and recs[j]["stage"] <= 3) or (j in pin and recs[j]["stage"] <= 2)
        if not folded and (j in omni or sum(took[x] for x in recs[j]["nums"]) >= 3):
            out[i] = recs[j]["nums"][0]
    return out


def letter_of(r):
    """The executive's letter on the record, for the bill emails (write_moves()): "veto" (its veto letter: vetoed, or
    passed over the veto), "sign" (a signing memo: New York's approval memos) or ""."""
    if r.get("vetoMemo") and (r["stage"] == 6 or (r["stage"] == 5 and (r.get("keyDates") or [""] * 7)[6:7] != [""])):
        return "veto"
    return "sign" if r["stage"] == 5 and r.get("memo") else ""


def status_inputs(session, recs, agenda_of=None, later_of=None, texts=None, into_of=None, party_of=None):
    """What write_status() reads from a session's records: {"rows": [[record index, number, its row's first seven
    columns, the day it went to the governor, its committee meetings ([[when, committee]], all of them: write_status()
    keeps those still to come), "b"/"v" flags, its later version, its second number, the omnibus bill it's now part of
    (into_of: follow_targets()), how its versions differ (differ_words()), its sponsors' party (sponsor_class(), from
    party_of: "D", "R", "B" or "")]], "alias"}. Kept with the data (data_bundle())."""
    base = lambda n: re.sub(r"(?<=\d)[A-Z]$", "", n)
    into_of = into_of or {}
    rows, alias, taken, seo = [], {}, {}, {}
    for i, r in enumerate(recs):
        lead = base(r["nums"][0])
        # (Nebraska's "LB525A", the appropriation for LB 525, has the same key: the bill numbered exactly so keeps it.)
        if lead in taken and taken[lead] == lead and r["nums"][0] != lead:
            continue
        taken[lead] = r["nums"][0]
        acts = [a for v in r["vers"] for a in v["actions"] if a[0] == r["last"]]
        deliv = (r["keyDates"][4] or "").split(";")[-1] if r["stage"] == 4 and len(r["keyDates"]) > 4 else ""
        # (A floor calendar's day keeps its kind and note: [when, "Senate floor", "floor"(, "listed")].)
        meets = [[a[1], a[0]] + ([k for k in a[2:] if not isinstance(k, dict)] if a[2:3] == ["floor"] else [])
                 for a in (agenda_of(r) if agenda_of else [])]
        flags = ("b" if r.get("budget") else "") + ("v" if r.get("ballot") else "")
        later = later_of(i) if later_of else None
        rows.append([i, lead, [r["nums"][0], r["title"][:140], r["stage"], r["last"] or "", (acts[-1][1] if acts else "")[:120],
                               r["comm"] or "", "const" if "const" in (r["topics"] or []) else ""], deliv, meets, flags, later,
                     r["nums"][1] if len(r["nums"]) > 1 else "", into_of.get(i, ""), differ_words(r), sponsor_class(r, party_of or {}),
                     sponsor_cells(r, party_of or {}), letter_of(r)])
        for n in r["nums"][1:]:
            alias[base(n)] = lead
        # (Minnesota's special-session bills were "HFS16" until 2026-12-10, now "HFXA16" (states/special.py): the old
        # number still finds the bill, for lists and stars saved before; the owner's AI list, 2026-12-14.)
        if STATE == "mn":
            for n in r["nums"]:
                m = re.fullmatch(r"([A-Z]+)XA(\d+[A-Z]?)", base(n))
                if m:
                    alias.setdefault(f"{m[1]}S{m[2]}", lead)
        seo[lead] = seo_record(r, (texts or {}).get(lead))
        # Its meetings and floor days, for the bill page's "Coming up" (2026-12-16, the owner): [[when, committee, kind,
        # note]], the latest 12; the Function shows those still to come. A seventh item, after the sixth (its sameAs, ""
        # until write_status() fills it). Left out: committee meetings that name no bills ("meets"), votes only guessed
        # from the history ("likely"), and floor days once the bill has passed a house (as the tracker's nextFloor()).
        up = []
        for a in (agenda_of(r) if agenda_of else []):
            rest = [k for k in a[2:] if not isinstance(k, dict)]
            kind, note = (rest + ["", ""])[:2]
            if kind == "meets" or note == "likely" or (kind == "floor" and r["stage"] > 2):
                continue
            up.append([a[1], a[0], kind or "", note or ""])
        if up:
            seo[lead] = seo[lead] + [""] * (6 - len(seo[lead])) + [sorted(up)[-12:]]
    return {"rows": rows, "alias": alias, "seo": seo}


# A summary that says no more than the bill's enacting title (seo_record()).
ENACTING_ONLY = re.compile(r"(?is)^(?:a bill for )?an act\b[^.]{0,220}\.?$")


def seo_record(r, text=None):
    """What a bill's own page (/<st>/bill/<number>: lists_pages/bill_worker.js, 2026-11-28) shows besides its status row:
    [its title when the row's is cut (over 140 characters), "What it does" (its first paragraphs, up to about 900
    characters, cut at a sentence), its prime sponsors, its co-sponsors' count, the main steps [[day, words]]]. Written in
    pieces beside the status pieces (write_status_shards()'s .p<k>.json), read only by the Function. text: the bill's
    bill_texts() entry, whose statement is "What it does" where the record has no summary (Virginia, New Jersey ...).
    write_status() adds a sixth item: the bill's page on the legislature's own site, when the profile has one."""
    lower = getattr(P, "LOWER_NAME", "Assembly")
    one = lower in ("Legislature", "Council")
    # (Never a sponsor's own case, Pennsylvania's co-sponsorship memos: a page's summary would show it as the site's.)
    theirs = len(text or []) > 5 and "the sponsor's own case" in (text[5] or "")
    summ = re.sub(r"<[^>]+>", " ", r.get("summary") or (text[0] if text and isinstance(text[0], str) and not theirs else "")).lstrip("\x01")
    # (A summary that is only the enacting title, "A BILL FOR AN ACT to amend the Indiana Code concerning utilities.",
    # gives way to the legislature's own statement when there is one: Indiana's digest. 2026-12-24: 3,968 of Indiana's
    # 4,000 bill pages said only that.)
    stmt = text[0] if text and isinstance(text[0], str) else ""
    if theirs:
        stmt = ""
    if stmt.strip() and ENACTING_ONLY.match(summ.strip()):
        summ = re.sub(r"<[^>]+>", " ", stmt).lstrip("\x01")
    paras = [re.sub(r"[ \t]+", " ", x).strip() for x in summ.split("\n") if x.strip()]
    used, out = 0, []
    for x in paras:
        if used + len(x) > 900:
            if not out:  # one long paragraph: cut at the last sentence end before 900, else at a word
                c = x[:900]
                i = max(c.rfind(". "), c.rfind("; "))
                out.append(c[: i + 1] if i > 300 else c[: c.rfind(" ")] + "\u2026")
            break
        out.append(x)
        used += len(x)
    spons = []
    for v in r["vers"]:
        if v.get("sponsor") and v["sponsor"] not in spons and v["sponsor"] not in ("\u2014", "?"):
            spons.append(v["sponsor"])
    k = r["keyDates"]
    first = lambda d: (d or "").split(";")[0]
    steps = [[r.get("first") or "", "Introduced"]]
    for i, h in ((1, lower if one else "Senate"), (2, lower)):
        if first(k[i]) and not (one and i == 2 and first(k[1])):
            steps.append([first(k[i]), f"Passed the {h}"])
    if first(k[4]):
        steps.append([first(k[4]), f"Sent to the {GOV_SLUG}"])
    if first(k[6]):
        steps.append([first(k[6]), f"Vetoed by the {GOV_SLUG}"])
    if r["stage"] == 5 and first(k[5]):
        ch = r.get("chapter")
        steps.append([first(k[5]), "Became law" + (f" (chapter {ch})" if ch else "")])
    steps = sorted([x for x in steps if x[0]], key=lambda x: x[0])
    return [r["title"] if len(r["title"]) > 140 else "", "\n".join(out), spons[:4], r.get("cosp") or 0, steps]


def write_moves(session, inputs, page, labels, keep=True):
    """What the bill emails read (alerts_worker/; notes/email-alerts.md): data/moves.json, {session: {"p": page, "bills":
    {number: {"n": number shown, "t": title, "m": [[kind, day, words], ...] (lists_pages/moves.js: the last two weeks'
    steps that count), "a": [[when, committee], ...] (meetings to come), "x": [next step, words], "d": the governor's
    deadline, "o": its other numbers}}}} of a live or upcoming session: only the bills with a recent step or a meeting to come.
    No one's data is in it: which bills moved, nothing else. An earlier session (keep False) is in it only while it has
    bills: those that died when it ended, for some weeks after (lists_pages/billlabels.js)."""
    import html
    from datetime import date, timedelta
    today = date.today().isoformat()
    other = defaultdict(list)
    for n, lead in inputs["alias"].items():
        other[lead].append(n)
    bills, ended, end_day = {}, [], ""
    # (A bill signed or vetoed in the last 120 days that has the executive's letter stays in the file, "v", so the emails
    # can say when the letter is posted, weeks later in some states; 2026-12-27, the owner. Words: "The governor's veto
    # letter is posted".)
    recent = (date.today() - timedelta(days=120)).isoformat()
    words = {"veto": f"The {GOV_SLUG}’s veto letter is posted", "sign": f"The {GOV_SLUG}’s signing memo is posted"}
    for i, lead, row, deliv, meets, *rest in inputs["rows"]:
        mv = labels[i][5] if len(labels[i]) > 5 and labels[i][5] else [[], None, ""]
        ahead = [m for m in meets if m[0][:10] >= today]
        letter = rest[7] if len(rest) > 7 and (row[3] or "") >= recent else ""
        if not mv[0] and not ahead and not letter:
            continue
        # (A bill whose only step is dying with its session, "ended", is only a number in "e": [day, "S1 S2 A5786 ..."],
        # its other numbers too: when a session ends, most of its bills die at once, and their titles would make the file
        # megabytes. The emails take its title from what they already have.)
        # (A finished session's labels are kept for the year, so the window is checked here too: billlabels.js's ENDED_DAYS.)
        if not ahead and not mv[1] and len(mv[0]) == 1 and mv[0][0][0] == "ended":
            if mv[0][0][1] < (date.today() - timedelta(days=45)).isoformat():
                continue
            ended += [lead, *other.get(lead, [])]
            end_day = mv[0][0][1]
            continue
        # (The whole title: the row's is cut at 140 characters, the bill page's record has the rest; the owner, 2026-12-10.)
        full = ((inputs.get("seo") or {}).get(lead) or [""])[0] or row[1]
        bills[lead] = {"n": row[0], "t": html.unescape(full), "m": mv[0],
                       **({"a": ahead} if ahead else {}), **({"x": mv[1]} if mv[1] else {}), **({"d": mv[2]} if mv[2] else {}),
                       **({"o": other[lead]} if other.get(lead) else {}), **({"v": words[letter]} if letter else {})}
    path = os.path.join(GITHUB, "data", "moves.json")
    try:
        out = json.load(open(path))
    except (OSError, ValueError):
        out = {}
    if bills or ended or keep:
        out[str(session)] = {"p": page, "bills": bills, **({"e": [end_day, " ".join(ended)]} if ended else {})}
    elif str(session) not in out:
        return
    else:
        del out[str(session)]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)


REFILED_DAYS = 55  # (Under the 60 days the emails Worker remembers what it has said, so no bill is said twice.)


def refiled_inputs(session, loaded, current):
    """The bills of sessions that are over filed again in this one (REFILED), for the emails (2027-01-01, the owner):
    {"2025:A4716": [the new one's number (the same house's where it has two), 1 when the legislature's own record names the
    earlier bill, 1 when it's from the session just before, the new one's first day]}, each of the old bill's numbers."""
    import refiled as RF
    out, before = {}, max((s for s in SESSIONS if s < session), default=None)
    for (s, i), (t, j) in REFILED.items():
        if t != session or s >= current:
            continue
        new = loaded[t][0][j]
        # (The record's own filing date: New York's prefiled bills have no action until the session opens, 2027-01-01.)
        first = (new.get("first") or "")[:10] or min((a[0] for v in new["vers"] for a in v.get("actions") or [] if a[0]), default="")
        nums = [RF.base(n) for n in new["nums"]]
        for n in {RF.base(n) for n in loaded[s][0][i]["nums"]}:
            out[f"{s}:{n}"] = [next((x for x in nums if x[0] == n[0]), nums[0]), int(bool(REFILED_NAMED.get((s, i)))), int(s == before), first]
    return out


def write_refiled(session, found):
    """data/refiled.json, {session: {"2025:A4716": [number, named, last session's]}} (refiled_inputs()): only bills filed
    in the last REFILED_DAYS, so a match from a year ago is never news. A file of its own, apart from moves.json: in a
    session's first weeks it can be thousands of bills, and the emails Worker looks up a few without parsing it."""
    from datetime import date, timedelta
    since = (date.today() - timedelta(days=REFILED_DAYS)).isoformat()
    path = os.path.join(GITHUB, "data", "refiled.json")
    try:
        out = json.load(open(path))
    except (OSError, ValueError):
        out = {}
    out[str(session)] = {k: v[:3] for k, v in sorted(found.items()) if v[3] >= since}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)


def status_sponsors(cells, legs):
    """The status row's sponsors: [[name, party letter, their page here ("ritchie-torres/", relative to the state's
    folder) or ""], ...] from sponsor_cells(), a page only for a member of the legislators here (legs: the current session's;
    by name in the house, else the one member of that last name there, as tracker.html's legLink() matches)."""
    out = []
    for house, name, p in cells or []:
        L = next((x for x in legs if x.get("house") == house and x.get("name") == name), None)
        if not L:
            same = [x for x in legs if x.get("house") == house and _last_name(x.get("name")) == _last_name(name)]
            L = same[0] if len(same) == 1 else None
        out.append([name, p, f'{L["slug"]}/' if L and L.get("slug") else ""])
    return out


def seat_words(leg):
    """A member's seat in words: "Assembly District 125", "Senate, 8th Middlesex district"."""
    house = leg["house"]
    if STATE == "dc":
        seat = "Council of the District of Columbia"
    elif hasattr(P, "seat_line"):  # (the whole line: New York City's "Council District 5 (Manhattan)")
        seat = P.seat_line(house, leg["district"])
    elif hasattr(P, "seat_name"):
        seat = f'{"Senate" if house == "S" else getattr(P, "LOWER_NAME", "Assembly")}, {P.seat_name(house, leg["district"])}'
    else:
        # (Districts with names, Massachusetts's "8th Middlesex": as tracker.html's DNAME().)
        path, n = getattr(P, "DISTRICT_NAMES_PATH", ""), None
        if path and os.path.exists(path):
            n = json.load(open(path)).get(house, {}).get(str(leg["district"]))
        chamber = "Senate" if house == "S" else getattr(P, "LOWER_NAME", "Assembly")
        seat = f"{chamber}, {n} district" if n and len(n) > 1 and not re.fullmatch(r"\d+[A-Z]", n) else f'{chamber} District {n or leg["district"]}'
    return seat


def seat_short(leg):
    """The seat in a list under its chamber's heading: "12", "8th Middlesex" (seat_words() without the chamber's name)."""
    if STATE == "dc":  # (wards 1-8 and the five at-large seats, 9a-9e: district_names.json)
        n = json.load(open(P.DISTRICT_NAMES_PATH)).get(leg["house"], {}).get(re.match(r"\d+", str(leg["district"])).group(), "")
        return n or str(leg["district"])
    s = seat_words(leg)
    for c in ("Senate", "House", "Assembly", getattr(P, "LOWER_NAME", "Assembly")):
        if s.startswith(c + ", ") or s.startswith(c + " "):
            s = s[len(c) + 1:].lstrip(", ").strip()
            break
    # ("District" kept before a described district, beside citywide seats: Seattle's "District 1 (West Seattle, ...)" read
    # "1 (West Seattle, ...)" above "Position 8 (citywide)"; 2026-12-26.)
    if not re.match(r"District \w+ \(", s):
        s = re.sub(r"^District ", "", s)
    return re.sub(r" district$", "", s)


def how_page(template):
    """/<st>/how/: the How tab's own words as a page of their own, "How a bill becomes law in Ohio" (2026-12-21, the owner:
    the tab is the state page's /#how, which search engines can't tell from the state page). The steps and how to have an
    impact, as the tab shows them (the same text: states/<st>/how.html, else New York's in tracker.html); its buttons and
    the drawings the script makes are left out, and an explained word keeps its words. Links to the main page, /how/."""
    from html import escape
    start = template.find('<section class="howview" id="view-how"')
    if start < 0:
        return None
    sec = template[start:template.index("</section>", start)]
    parts = re.split(r'(<div class="howsec"[^>]*id="[^"]+"[^>]*>)', sec)
    keep = []
    for i in range(1, len(parts), 2):
        if re.search(r'id="(howSteps|impact)"', parts[i]):
            keep.append(parts[i].replace(" hidden", "") + parts[i + 1])
    body = "".join(keep)
    if "<li" not in body:
        return None
    body = re.sub(r"<button\b.*?</button>", "", body, flags=re.S)
    body = re.sub(r'<span class="term"[^>]*>(.*?)</span>', r"\1", body, flags=re.S)
    body = re.sub(r'<div class="howsec"[^>]*>', "<div>", body)
    body = re.sub(r"</div>\s*$", "", body.strip())  # (the last section's closing tag, where the split left one over)
    name = getattr(P, "STATE_NAME_IN", P.STATE_NAME)
    title = "How a bill becomes law in Congress" if P.STATE_NAME == "Congress" else f"How a bill becomes law in {name}"
    desc = (f"How a bill becomes law in {name}, step by step: committees, floor votes, "
            + ("the President" if P.STATE_NAME == "Congress" else f"the {GOV_SLUG}") + "'s decision, and how to have an impact.")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · State Bill Tracker</title>
{ROBOTS_META.strip()}{page_meta(f"{title} · State Bill Tracker", desc, "how/")}{analytics_tags()}
<style>
:root {{ --bg: #f5f7f8; --fg: #132a2e; --muted: #46575c; --link: #00777e; --rule: #dde4e7; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #0f1515; --fg: #e4eded; --muted: #a2b3b5; --link: #4cc3be; --rule: #2b3739; color-scheme: dark; }} }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 17px/1.6 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 32px max(16px, env(safe-area-inset-left, 0px)); }}
main {{ max-width: 680px; margin: 0 auto; }} h1 {{ font-size: 28px; line-height: 1.25; margin: 12px 0 16px; }}
h2 {{ font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin: 32px 0 8px; padding-top: 14px; border-top: 1px solid var(--rule); }}
ol, ul {{ padding-left: 1.3em; }} li {{ margin: 0 0 12px; }} a {{ color: var(--link); font-weight: 600; }} p {{ margin: 0 0 12px; }}
nav.more {{ margin-top: 36px; padding-top: 14px; border-top: 1px solid var(--rule); display: flex; flex-wrap: wrap; gap: 6px 18px; }}
</style></head><body><main>
<a href="../">&larr; {escape(P.SITE_NAME)}</a>
<h1>{escape(title)}</h1>
{body}
<nav class="more"><a href="../">{escape(state_words())}</a><a href="../legislators/">{escape(members_word())}</a><a href="../../how/">How it works in other states</a></nav>
</main></body></html>
"""


def members_word():
    """What a state's members are called in the list's title and the footer's link: "Legislators", "Members of
    Congress", "Council members"."""
    if P.STATE_NAME == "Congress":
        return "Members of Congress"
    if getattr(P, "MEMBERS_WORD", ""):
        return P.MEMBERS_WORD  # (Chicago's "Alderpersons")
    return "Council members" if getattr(P, "LOWER_NAME", "") == "Council" else "Legislators"


def legislators_page(legs, gov_name):
    """/<st>/legislators/: every member, by chamber and seat, each a link to their page, and the governor's (2026-12-21,
    the owner: Search Console found members' pages only in the sitemap, "Referring page: None detected", and left them
    "Discovered - currently not indexed"; the state page's footer links here). Plain HTML, read whole by search engines."""
    from html import escape
    word = members_word()
    lower = getattr(P, "LOWER_NAME", "Assembly")
    names = {"S": "Senate", "A": lower, "H": "House"} if P.STATE_NAME != "Congress" else {"S": "Senate", "H": "House"}
    if lower in ("Legislature", "Council"):
        names = {h: "" for h in names}
    dist = lambda l: [int(x) if x.isdigit() else x for x in re.findall(r"\d+|\D+", str(l["district"]))]
    groups = []
    for house in sorted({l["house"] for l in legs}, key=lambda h: (h != "S", h)):
        rows = sorted((l for l in legs if l["house"] == house), key=lambda l: (dist(l), l["name"]))
        items = "\n".join(f'<tr><td>{escape(seat_short(l))}</td><td><a href="../{l["slug"]}/">{escape(l["name"])}</a> <span>{escape(l.get("party") or "")}</span></td></tr>' for l in rows)
        head = names.get(house, house)
        groups.append((f"<h2>{escape(head)} ({len(rows)})</h2>" if head and len({l["house"] for l in legs}) > 1 else "") + f"<table>{items}</table>")
    gov = f'<p><a href="../{GOV_SLUG}/">{escape(gov_name)}</a></p>' if gov_name else ""
    title = word if P.STATE_NAME == "Congress" else f"{P.STATE_NAME} {word if word.startswith('Council') else word.lower()}"
    desc = f"Every member of the {P.LEGISLATURE}" + (f" and {gov_name}" if gov_name else "") + ": their seats, parties, bills and how to get in touch."
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · {P.SITE_NAME}</title>
{ROBOTS_META.strip()}{page_meta(f"{title} · State Bill Tracker", desc, "legislators/")}{analytics_tags()}
<style>
:root {{ --bg: #f5f7f8; --fg: #132a2e; --muted: #46575c; --link: #00777e; --rule: #dde4e7; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg: #0f1515; --fg: #e4eded; --muted: #a2b3b5; --link: #4cc3be; --rule: #2b3739; color-scheme: dark; }} }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; padding: 32px max(16px, env(safe-area-inset-left, 0px)); }}
main {{ max-width: 680px; margin: 0 auto; }} h1 {{ font-size: 26px; line-height: 1.25; margin: 12px 0 8px; }}
h2 {{ font-size: 13px; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin: 28px 0 6px; padding-top: 12px; border-top: 1px solid var(--rule); }}
table {{ border-collapse: collapse; }} td {{ padding: 3px 0; vertical-align: baseline; }}
td:first-child {{ color: var(--muted); font-size: 14px; font-variant-numeric: tabular-nums; padding-right: 14px; max-width: 22em; }}  /* (wraps: Seattle's "7 (Downtown to Magnolia, including Queen Anne, ...)" squeezed the names into two lines and the page past 1,100px, 2026-12-25) */
@media (min-width: 481px) {{ td:last-child {{ white-space: nowrap; }} }}
a {{ color: var(--link); font-weight: 600; }} td span {{ color: var(--muted); font-size: 14px; margin-left: 6px; }} p {{ margin: 0 0 8px; }}
@media (max-width: 480px) {{ td:first-child {{ white-space: normal; width: 8.5em; }} }}  /* (Congress's longest seats, "Northern Mariana Islands at-large", made the page 388px wide at 375: 2026-12-23) */
</style></head><body><main>
<a href="../">&larr; {escape(P.SITE_NAME)}</a>
<h1>{escape(title)}</h1>
{gov}
{"".join(groups)}
</main></body></html>
"""


def person_words(leg, inputs, legs, session, each=5):
    """The words about a legislator in their page itself, shown while it loads and read by search engines (2026-12-10, the
    owner; as the bill pages have): name, party, seat, committees, and their latest bills. Short: every member's are in one
    file, people.json, which the Pages Function reads (its 10 ms a request)."""
    from html import escape, unescape
    seat = seat_words(leg)
    comms = leg.get("committees") or []
    chairs, sits = [c["name"] for c in comms if c["chair"]], [c["name"] for c in comms if not c["chair"]]
    out = [f'<h1>{escape(leg["title"])} {escape(leg["name"])}</h1>', f'<p>{escape(" · ".join(x for x in (leg.get("party"), seat) if x))}</p>']
    if leg.get("places"):
        out.append(f'<p>{escape(leg["places"])}</p>')
    if chairs:
        out.append(f'<p>Chairs: {escape(", ".join(chairs))}</p>')
    if sits:
        out.append(f'<p>Committees: {escape(", ".join(sits))}</p>')
    bills = inputs["by_member"].get(leg["id"], [])[:each] if inputs else []
    if bills:
        rows = []
        for lead, row in bills:
            title = unescape(row[1])
            title = title if len(title) <= 100 else title[:100].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
            rows.append(f'<li><a href="../bill/{session}/{lead}">{escape(row[0])}</a> {escape(title)}</li>')
        out.append(f'<h2>Latest bills</h2><ul>{"".join(rows)}</ul>')
    return "".join(out)


def governor_words(name, party, since, inputs, session, each=8):
    """The words about the governor in their page itself, shown while it loads and read by search engines, as members'
    pages have (person_words()): 2026-12-29, the owner; Bing found the page nearly empty ("Loading 1,606 bills..."). The
    bills on their desk now, and how many became law or were vetoed since they took office in this session, with the
    latest of each. "Became law", not "Signed": the records don't all say a signature (CLAUDE.md)."""
    from html import escape, unescape
    party = {"D": "Democratic", "R": "Republican", "I": "Independent"}.get(party, party or "")
    rows = [(lead, row, flags) for _, lead, row, _d, _m, flags, *_ in (inputs or {}).get("rows", [])]
    rows = [(lead, row) for lead, row, flags in rows if "v" not in (flags or "")]  # (not those sent to the voters instead)
    desk = sorted([(lead, row) for lead, row in rows if row[2] == 4], key=lambda x: x[1][3] or "", reverse=True)
    done = sorted([(lead, row) for lead, row in rows if row[2] in (5, 6) and (row[3] or "") >= (since or "")],
                  key=lambda x: x[1][3] or "", reverse=True)
    laws, vetoes = sum(1 for _, r in done if r[2] == 5), sum(1 for _, r in done if r[2] == 6)
    label = P.session_label(session)

    def items(xs):
        # (No dates: a bill's latest step is often not the decision: Florida's laws' is July 1, the day they take effect.)
        out = []
        for lead, row in xs[:each]:
            title = unescape(row[1])
            title = title if len(title) <= 100 else title[:100].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
            out.append(f'<li><a href="../bill/{session}/{lead}">{escape(row[0])}</a> {escape(title)}</li>')
        return "<ul>" + "".join(out) + "</ul>"

    out = [f"<h1>{escape(name)}</h1>"]
    if party:
        out.append(f"<p>{escape(party)}</p>")
    tally = [f"{len(desk):,} bill{'s' if len(desk) != 1 else ''} waiting for a decision"] if desk else []
    if laws or vetoes:
        tally.append(f"{laws:,} became law and {vetoes:,} {'was' if vetoes == 1 else 'were'} vetoed")
    if tally:
        out.append(f"<p>In the {escape(label)} session: {escape('; '.join(tally))}.</p>")
    if desk:
        out.append("<h2>Waiting for a decision</h2>" + items(desk))
    # (Laws and vetoes apart: a veto's last step, the message read in the house, often comes weeks later and would fill a
    # single list sorted by it.)
    if laws:
        out.append("<h2>Became law</h2>" + items([x for x in done if x[1][2] == 5]))
    if vetoes:
        out.append("<h2>Vetoed</h2>" + items([x for x in done if x[1][2] == 6]))
    return "".join(out)


def bills_by_member(inputs, legs):
    """{member's id: [(number, status row), ...]}, newest action first: the bills each sitting member sponsors."""
    slugs = {f'{l["slug"]}/': l["id"] for l in legs if l.get("slug")}
    cache, out = {}, defaultdict(list)
    for r in inputs["rows"]:
        lead, row = r[1], r[2]
        # (The sponsors are the row's twelfth item, sponsor_cells(): not its last, since letter_of() follows, 2026-12-27.)
        for cell in ((r[11] if len(r) > 11 else None) or []):
            k = tuple(cell)
            if k not in cache:
                cache[k] = slugs.get(status_sponsors([cell], legs)[0][2])
            m = cache[k]
            if m and (lead, row) not in out[m][-1:]:
                out[m].append((lead, row))
    for m in out:
        out[m].sort(key=lambda x: x[1][3], reverse=True)
    return out


def member_key(name):
    """A member's last name as the member files key it ("José De La Cruz Jr." -> "cruz"): letters only, accents dropped,
    a suffix left out. lists_pages/memberfollow.js's lastKey() is the same."""
    import unicodedata
    words = [re.sub(r"[^a-z]", "", unicodedata.normalize("NFD", w).encode("ascii", "ignore").decode().lower()) for w in str(name or "").split()]
    words = [w for w in words if w and w not in ("jr", "sr", "ii", "iii", "iv")]
    return words[-1] if words else ""


MEMBERS_GZ = 12_000  # each member piece, gzipped (as the status pieces)


def party_letter(party):
    """"D", "R", "I" or "" for a member's party as the records name it (tracker.html's legParty())."""
    p = party or ""
    return "D" if "Democrat" in p else "R" if "Republican" in p else "I" if "Independent" in p else (p[:1].upper() if p else "")


def office_words():
    """Each house's members in words, for /your-legislators/'s cards: "State Senator", "Assembly Member", "U.S. Senator"."""
    if STATE == "us":
        return {"S": "U.S. Senator", "H": "U.S. Representative"}
    if STATE == "dc":
        return {h: "Councilmember" for h in TITLES}
    if getattr(P, "MEMBERS_WORD", ""):
        return {LOW: P.REPS_WORD}  # (Chicago's "Alderperson")
    low = getattr(P, "LOWER_NAME", "Assembly")
    word = {"House": "State Representative", "House of Delegates": "Delegate", "Legislature": "State Senator"}.get(low, f"{low} Member")
    return {"S": "State Senator", LOW: word}


def seat_label(house, district):
    """A district in words for a card: "District 52", "Belknap 1" (seat_name()), "New York's 19th District" (Congress)."""
    if STATE == "us":
        if house == "S":
            return ""
        n = P.seat_name(house, district)
        return f"{n} District" if re.search(r"\d(st|nd|rd|th)$", n) else n
    if STATE == "dc" and house == "B" and not district:
        return "At large"
    if hasattr(P, "seat_name"):
        try:
            return str(P.seat_name(house, district))
        except Exception:
            pass
    return f"District {district}"


def dist_maps(session=None):
    """The chambers with a district map (tools/district_maps.py), as house letters; with session, only maps whose lines
    still hold in its first year (the file's "until", where the lines are known to change: a redrawn chamber shows no map
    until it's drawn again, not a wrong one)."""
    d = os.path.join(HERE, "states", STATE)
    out = []
    for f in sorted(os.listdir(d) if os.path.isdir(d) else []):
        m = re.fullmatch(r"district_map_([A-Z])\.json", f)
        if not m:
            continue
        if session:
            until = re.search(rb'"until":\s*(\d{4})', open(os.path.join(d, f), "rb").read()[-200:])
            if until and int(str(session)[:4]) > int(until.group(1)):
                continue
        out.append(m.group(1))
    return out


def write_seats(session, legs):
    """Who holds each district, for "Your legislators" on Your bills (2026-12-13, the owner: one list of a visitor's state
    and federal legislators, lists_pages/home.js): data/seats.json, {"s": the current session, "low": the lower house's
    letter, "t": {house: title}, "m": {house: {district: [[slug, name, party letter], ...]}}, "g": [governor's name, party,
    their page], "gn": [governor-elect, party, first day] or absent, "c": {county: [Senate district, lower-house district]}
    (each county's largest, as a state page's county choice), "n": the district names (the Census geocoder names them),
    "e": the next session's members once elected, {"s", "opens", "m": {house: {district: [[page, name, party letter]]}}},
    until that session is the current one (next_session.member_lists()). Small: no bills, no contacts; a visitor's
    districts (never their address) pick the names out of it in the browser."""
    if not legs:
        return
    m = {}
    for L in legs:
        if not L.get("slug"):
            continue
        # (Then, for the cards of /your-legislators/, 2026-12-13: photo, phone, email, contact form, the district in words.)
        m.setdefault(L["house"], {}).setdefault(str(L["district"]), []).append(
            [L["slug"], L["name"], party_letter(L.get("party")), L.get("image") or "", L.get("phone") or "", L.get("email") or "",
             L.get("form") or "", seat_label(L["house"], L["district"])])
    out = {"s": session, "low": LOW, "t": TITLES, "m": m, "w": office_words()}
    try:
        facts = governors.facts_on(json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"].get(STATE) or {})
        if facts.get("governor"):
            g = governors.facts_governor(facts)
            # (Then the office's phone and message form, from the profile's govReach, as the bill panel shows them: the card
            # of /your-legislators/ reaches the governor as it reaches the legislators. 2026-12-13, the owner.)
            # (Florida's is a getter whose form address changes with the new term: its phone is still read.)
            js = open(os.path.join(os.path.dirname(P.__file__), "profile.js")).read()
            k = js.find("govReach")
            reach = js[k:k + 800] if k >= 0 else ""
            gphone = re.search(r'href="tel:[^"]*"[^>]*>([^<]+)<', reach)
            gform = re.search(r'href="(https?://[^"]+)"[^>]*data-contact="online\|governor"', reach)
            gmail = re.search(r'href="mailto:([^"]+)"', reach)
            out["g"] = [g[0], g[1] or "", f"{GOV_SLUG}/", gov_photo(g[0]).get("photo", ""),
                        gphone.group(1) if gphone else "", gform.group(1) if gform else "", gmail.group(1) if gmail else ""]
            nxt = governors.facts_next(facts)
            if nxt:
                out["gn"] = [nxt[0], nxt[1] or "", nxt[2]]
    except Exception as e:  # (No governor line rather than no build.)
        print(f"   LOOK: seats.json has no governor: {type(e).__name__}: {e}")
    path = getattr(P, "DISTRICTS_PATH", "")
    if path and os.path.exists(path):
        c = json.load(open(path, encoding="utf-8"))
        out["c"] = {k: [v["S"][0][0] if v.get("S") else 0, (v.get(LOW) or v.get("A") or [[0]])[0][0]] for k, v in c.items()}
    names = getattr(P, "DISTRICT_NAMES_PATH", "")
    if names and os.path.exists(names):
        out["n"] = json.load(open(names, encoding="utf-8"))
    # (One district for both houses, as the towns list has it: New Jersey, the Dakotas; tracker.html's townsSplitByHouse().)
    towns = getattr(P, "TOWNS_PATH", "")
    if towns and os.path.exists(towns) and not out.get("c"):
        first = (json.load(open(towns, encoding="utf-8")) or [[]])[0]
        if len(first) <= 3:
            out["one"] = True
    then = P.session_of(next_session.YEAR)
    if then > session:
        try:
            lists = next_session.member_lists(STATE, P, then, legs, False)
        except Exception as e:
            print(f"   LOOK: seats.json has no members-elect: {type(e).__name__}: {e}")
            lists = {}
        e = {}
        for h, xs in lists.items():
            for x in xs:
                if x.get("d") is None:
                    continue
                e.setdefault(h, {}).setdefault(str(x["d"]), []).append([(x.get("href") or "").rstrip("/"), x["name"], x.get("party") or ""])
        if e:
            out["e"] = {"s": then, "opens": session_opens(then) or "", "m": e}
    os.makedirs(os.path.join(GITHUB, "data"), exist_ok=True)
    with open(os.path.join(GITHUB, "data", "seats.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    # Each chamber's district map (tools/district_maps.py, states/<st>/district_map_<house>.json), read by the members box
    # and the members' pages (tracker.html's distSvg(); 2026-12-24, the owner); DATA.distMaps lists them.
    import shutil
    for h in dist_maps():
        shutil.copyfile(os.path.join(HERE, "states", STATE, f"district_map_{h}.json"), os.path.join(GITHUB, "data", f"district_map_{h}.json"))


def write_members(session, inputs, legs):
    """The bills each sitting member sponsors in a live session, for following a legislator (2026-12-12, the owner): on
    Your bills and in the bill emails (lists_pages/memberfollow.js, alerts_worker/). data/v/<session>.<hash>.m<k>.json,
    {last name (member_key()): [[slug, house, name, title, [[number, last action's day, stage], ...]], ...]}, a member in
    piece shard_of(member_key(name), n); every member is listed, with or without bills, so a member not found has left
    office. Prime sponsors only (each version's, as the rows' sponsor line: bills_by_member()). The governor is listed as
    a member of house "G" with the bills that reached their desk (2026-12-14). The pieces' hashes go in
    data/status.json as the session's "m" (8 characters each)."""
    import hashlib
    by = bills_by_member(inputs, legs) if legs else {}
    entries = defaultdict(list)
    for leg in legs or []:
        if not leg.get("slug"):
            continue
        bills = [[lead, row[3] or "", row[2]] for lead, row in by.get(leg["id"], [])]
        entries[member_key(leg["name"])].append([leg["slug"], leg["house"], leg["name"], leg["title"], bills])
    # The governor (the President, DC's Mayor) too, for following them (2026-12-14, the owner: "No follow for Hochul?"):
    # house "G", their page's folder (GOV_SLUG) as the slug, and the bills that reached their desk this session: on it
    # (stage 4), and their decisions (law 5, vetoed 6) since they took office; not the laws sent to the voters instead.
    # Found by the full name, so a new governor isn't the one followed (memberfollow.js: "Not in office now").
    if entries:
        try:
            facts = json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"].get(STATE) or {}
            g = governors.facts_governor(facts) if facts.get("governor") else None
            if g and g[0]:
                nxt = facts.get("governorNext")
                since = nxt[2] if nxt and nxt[0] == g[0] else governors.in_office(P)[1]
                desk = [[lead, row[3] or "", row[2]] for _, lead, row, _d, _m, flags, *_ in inputs["rows"]
                        if row[2] in (4, 5, 6) and "v" not in (flags or "") and (row[2] == 4 or (row[3] or "") >= since)]
                title = {"us": "President", "dc": "Mayor"}.get(STATE, "Gov.")
                entries[member_key(g[0])].append([GOV_SLUG, "G", g[0], title, desk])
        except Exception as e:  # (No governor to follow rather than no build.)
            print(f"   LOOK: the member pieces have no governor: {type(e).__name__}: {e}")
    if not entries:
        return ""
    def make(n):
        out = [{} for _ in range(n)]
        for k, xs in entries.items():
            out[shard_of(k, n)][k] = xs
        return [json.dumps(x, separators=(",", ":"), ensure_ascii=False) for x in out]
    n = max(1, -(-len(gzip.compress(json.dumps(entries, ensure_ascii=False).encode(), 6)) // MEMBERS_GZ))
    texts = make(n)
    hashes = [hashlib.sha256(t.encode("utf-8")).hexdigest()[:8] for t in texts]
    os.makedirs(os.path.join(GITHUB, "data", "v"), exist_ok=True)
    for k, (h, t) in enumerate(zip(hashes, texts)):
        with open(os.path.join(GITHUB, "data", "v", f"{session}.{h}.m{k}.json"), "w", encoding="utf-8") as f:
            f.write(t)
    path = os.path.join(GITHUB, "data", "status.json")
    index = json.load(open(path))
    if str(session) in index:
        index[str(session)]["m"] = "".join(hashes)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(index, f, separators=(",", ":"), ensure_ascii=False)
    return "".join(hashes)


def write_status(session, inputs, page, live, facts=None, labels=None, current=None, legs=None):
    """Where each bill is, for the front page's "Your bills" (home.html) and /your-bills/, which show the bills a visitor
    starred on any state's page or on the front page: data/status_<session>.json, {"page", "live" (the session isn't
    over), "bills": {number without its amendment letter: [number, title, stage, last action's date, the latest news in
    plain words (bill_labels(): as the state's Watchlist tab says it after "New:"; "" when there's none), committee, "const" or "", and what the watchlist's deadline rules (lists_pages/watchrules.js) read: the day it went
    to the governor (stage 4), its committee meetings to come ([[when, committee]]), flags ("b" a budget bill, "v" sent
    to the voters; and bill_labels()'s: "e" ended before the session did, "a" an amendment that doesn't go to the governor,
    "2" its second passage, "d" decided by the voters, "r" a veto that can still be overridden), its version in the newest
    later session ([session, number]), the status words (bill_labels(): as its state's page words them), the latest day
    with news (an action that isn't paperwork; left empty when it's the last action's day, "-" when there's none), its
    second number as the state's Bills list shows it under the first (New York's same-as bill: "S7547A"), the omnibus bill
    its contents are now in (follow_targets(): /your-bills/ groups it as that bill, from that bill's own row), its
    sponsors' party (sponsor_class(): "D", "R", "B"; the rows' badge), the step's odds as the opened bill says them (a live
    session's bill that can still move: bill_labels()'s fifth, billfacts.js's oddsLine(); the closed rows' grey line on
    /list/ and Your bills, 2026-12-08)]}, "alias": {the record's other
    numbers: its first}}; the columns after the seventh are left off from the last one that's empty. The watchlist keys
    bills as "<session>:<number without the letter>". facts: the session's facts the rules read (write_status_shards())."""
    from datetime import date, timedelta
    soon = (date.today() - timedelta(days=1)).isoformat()
    bills, alias = {}, inputs["alias"]
    for i, lead, row, deliv, meets, flags, later, *other in inputs["rows"]:
        meets = [m for m in meets if m[0] >= soon]
        lab = labels[i] if labels else ["", "", ""]
        flags += lab[1]
        news = "" if lab[2] == row[3] else lab[2] or "-"  # ("-": nothing but paperwork)
        # (The sponsors' party last, sponsor_class()'s: the rows' badge, 2026-12-06; inputs from before it have none.)
        # (And the sponsors, status_sponsors(): the line under the title on /list/ and Your bills, 2026-12-09.)
        extra = [deliv, meets, flags, later or "", lab[0], news, (other or [""])[0], other[1] if len(other) > 1 else "",
                 other[3] if len(other) > 3 else "", lab[4] if len(lab) > 4 else "",
                 status_sponsors(other[4], legs or []) if len(other) > 4 and other[4] else ""]
        while extra and not extra[-1]:
            extra.pop()
        # (The latest news in the state page's own words, bill_labels()'s: what "New:" says on the pages without it.)
        if labels:
            row = [*row[:4], lab[3] if len(lab) > 3 else "", *row[5:]]
        # (Passed in different versions: how different, as the state's Bills list says it, "Senate rewrote it": differ_words().)
        if len(other) > 2 and other[2]:
            row = [*row[:4], other[2], *row[5:]]
        bills[lead] = [*row, *extra]
    with open(os.path.join(GITHUB, "data", f"status_{session}.json"), "w", encoding="utf-8") as f:
        json.dump({"session": session, "page": page, "live": live, "bills": bills, "alias": alias, **({"facts": facts} if facts else {})},
                  f, separators=(",", ":"), ensure_ascii=False)
    # Each bill page's link to the legislature's own page for the bill (its schema.org sameAs, 2026-12-05): the profile's
    # billUrl, added to the bill page's record as its sixth item ("" where the profile has none of its own).
    seo = inputs.get("seo")
    if seo and current:
        leads = [k for k in seo if k in bills]
        urls = dict(zip(leads, light_urls(session, [bills[k][0] for k in leads], current, state_profile_js(P), own=True)))
        seo = {k: (rec[:5] + [urls[k]] + rec[6:]) if urls.get(k) else rec for k, rec in seo.items()}
    write_status_shards(session, bills, alias, page, live, facts, seo)


# The status file in pieces, for the pages that show a few bills from it (/list/, /your-bills/, the list editor, the
# front page's "Your bills"): data/v/<session>.<hash>.t<k>.json, {"bills": {number: row}, "alias": {other number: its
# record's number}}, a bill (or an other number) in piece shard_of(number, n). The rows are write_status()'s; an alias's
# record can be in another piece, which the reader then fetches too. Pieces of a current or upcoming session are about
# STATUS_GZ["current"] gzipped, so a list of ten bills fetches about ten small files; a past session's are bigger, to
# keep the site's file count down (each piece is a file). data/status.json lists each session's {"p": page, "l": live,
# "h": the pieces' hashes, 8 characters each, in order}; build_site.sh gathers every state's into /status.json, which
# the pages fetch (checked on each visit; the pieces are kept for good).
STATUS_GZ = {"current": 12_000, "past": 40_000}


SEO_GZ = 30_000  # each bill-page piece, gzipped (the Function reads one per bill page)


def write_status_shards(session, bills, alias, page, live, facts=None, seo=None):
    import hashlib
    target = STATUS_GZ["current" if live else "past"]
    def make(n):
        out = [{"bills": {}, "alias": {}} for _ in range(n)]
        for k, row in bills.items():
            out[shard_of(k, n)]["bills"][k] = row
        for k, lead in alias.items():
            out[shard_of(k, n)]["alias"][k] = lead
        return [json.dumps(x, separators=(",", ":"), ensure_ascii=False) for x in out]
    # The count from the whole file's size, then once more from the pieces' (each piece compresses less well).
    n = max(1, -(-len(gzip.compress(json.dumps({"b": bills, "a": alias}, ensure_ascii=False).encode(), 6)) // target))
    texts = make(n)
    if n > 1:
        again = max(1, round(sum(len(gzip.compress(t.encode(), 6)) for t in texts) / target))
        if again != n:
            n, texts = again, make(again)
    hashes = [hashlib.sha256(t.encode("utf-8")).hexdigest()[:8] for t in texts]
    os.makedirs(os.path.join(GITHUB, "data", "v"), exist_ok=True)
    for k, (h, t) in enumerate(zip(hashes, texts)):
        with open(os.path.join(GITHUB, "data", "v", f"{session}.{h}.t{k}.json"), "w", encoding="utf-8") as f:
            f.write(t)
    path = os.path.join(GITHUB, "data", "status.json")
    try:
        index = json.load(open(path))
    except (OSError, ValueError):
        index = {}
    # The bill pages' pieces (seo_record()): data/v/<session>.<hash>.p<k>.json, {number: record}, a bill in piece
    # shard_of(number, m), their hashes as "s" (m = len(s) / 8).
    seo_h = ""
    if seo:
        m = max(1, -(-len(gzip.compress(json.dumps(seo, ensure_ascii=False).encode(), 6)) // SEO_GZ))
        parts = [{} for _ in range(m)]
        for k, rec in seo.items():
            parts[shard_of(k, m)][k] = rec
        for k, part in enumerate(parts):
            t = json.dumps(part, separators=(",", ":"), ensure_ascii=False)
            h = hashlib.sha256(t.encode("utf-8")).hexdigest()[:8]
            seo_h += h
            with open(os.path.join(GITHUB, "data", "v", f"{session}.{h}.p{k}.json"), "w", encoding="utf-8") as f:
                f.write(t)
    # ("y": the session as the state's pages write it, "2025–26", for the bill pages' titles: lists_pages/bill_worker.js.)
    index[str(session)] = {"p": page, "l": live, "h": "".join(hashes), **({"s": seo_h} if seo_h else {}), "y": P.session_label(session),
                           **({"f": facts} if facts else {})}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(index.items())), f, separators=(",", ":"), ensure_ascii=False)


# On the public site each session's data is split so that a visitor downloads only what they look at (data/v/, each
# file named by a hash of its contents, so browsers keep them for good: build_site.sh's _headers):
#   <session>.<hash>.list.json.gz (gzipped: hashed_name()): what the first view and the filters need: every bill's numbers, stage, topics,
#     committees, sponsors, dates, places, parties and agendas, the titles and histories of the bills the list shows
#     first (FIRST_ROWS); legislators, contacts.
#   .rows.json: every bill's title, history and what else only its row, its panel and some filters read (ROW_COLS: the
#     committees, laws and parties filters, the sort by co-sponsors, How's committees), for any other list of bills and a
#     search of the titles; fetched when something needs it, or a few seconds after the list is drawn.
#   .s<k>.json, the shards: everything an opened bill shows (summary, history, co-sponsors, votes, its versions in other
#     sessions, similar bills, the governor's veto message), with the titles and histories of the similar bills it
#     names. A bill's shard is shard_of() its number, so opening a bill (or the watchlist) fetches a few small files.
#   .stats.json (statistics and legislators' profiles: an opened bill's odds line and votes, the Statistics tab),
#     .net.json (networks, and how far each bill's versions in other sessions got: the history filter, the sort by
#     sessions, the Statistics tab), .search.json (summaries, for a text search),
#     .votes.json (the vote filter, a legislator's numbers), .hist.json (other sessions' bill numbers), .cos.json
#     (co-sponsors: legislators' pages, networks), .towns.json (Congress's 35,000 places): each fetched when needed.
# The page's data tag names every file (data-parts, data-shards), so a page that outlives a deploy finds the new names.
# Per-bill columns (index in the record row, as decode() reads them) that the list part leaves empty, for all but the
# bills the list shows first: in the rows part and the shards (laws, committees, co-sponsors' count, program, law,
# parties, the main topic, the governor's signing memo, the committee it's in; and each version's co-sponsors' count,
# status and committee)...
ROW_COLS = {2: [], 3: [], 10: -1, 12: 0, 15: -1, 16: -1, 21: "", 25: "", 27: "", 33: []}
# (The sponsors' party, 35, and each sponsor's party letter, 36, are in the list part since 2026-12-07: the line under every
# bill's title shows them.)
# ... and in the shards only:
DETAIL_COLS = {1: "summary", 14: "lawCode", 22: "votes", 26: "similar", 28: "vetoNote"}
DETAIL_EMPTY = {"summary": "", "lawCode": "", "votes": [], "similar": [], "vetoNote": 0}
STATS_TOP = ("insights", "profiles", "peers", "govRecord", "vetoMsgs", "moneyRoute")
NET_TOP = ("network", "networkSince")
# A towns list this big (Congress's 35,000 places) waits; small ones are needed for the sidebar's town picker.
BIG_TOWNS = 500_000
# The list shows 100 bills at first (tracker.html's PAGE); a few more in case its order differs at the edge.
FIRST_ROWS = 150
# About how big (gzipped) a shard is on a current (or upcoming) session's page: small enough that an opened bill, or a
# watchlist of ten, comes quickly (NY, slow 4G: a bill 0.7 s, ten 1.3 s), large enough to keep the site's files well
# under Cloudflare Pages' 20,000 (22 KB doubled NY's shards for 0.6 s less on the watchlist). Past sessions have none.
SHARD_GZ = {"current": 40_000}


def shard_of(num, n):
    """Which of n shards holds a bill: FNV-1a of its first number without the version letter (tracker.html's
    shardOf() is the same)."""
    h = 0x811C9DC5
    for c in re.sub(r"(?<=\d)[A-Z]$", "", num).encode():
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h % n


def _keep_none(f):
    """f for indexes into the strings table, leaving -1 (no string) as it is."""
    return lambda i: i if i is None or i < 0 else f(i)


def _map_strings(cols, f):
    """The record columns with every index into the strings table passed through f (-1, no string, stays -1)."""
    g = _keep_none(f)
    out = list(cols)
    out[2] = [[g(x) for x in v] for v in cols[2]]
    out[3] = [[g(x) for x in v] for v in cols[3]]
    for i in (10, 15, 16):
        out[i] = [g(x) for x in cols[i]]
    out[17] = [[[v[0], g(v[1]), v[2], g(v[3]), g(v[4]), [[a[0], g(a[1])] for a in v[5]], [g(x) for x in v[6]]] + v[7:9]
                + [g(x) for x in v[9:]] for v in vers] for vers in cols[17]]
    out[22] = [_map_votes(v, g) for v in cols[22]]
    out[23] = [[[g(a[0])] + a[1:] for a in v] for v in cols[23]]
    out[28] = [_map_veto(v, g) for v in cols[28]]
    return out


def _map_votes(votes, f):
    g = _keep_none(f)
    # (x[7:]: the vote's result where the count alone says otherwise, enc_votes()'s.)
    return [[x[0], x[1], g(x[2])] + x[3:6] + [[[g(m), code] for m, code in x[6]]] + x[7:] for x in votes or []]


def _map_veto(v, f):
    return v[:2] + [_keep_none(f)(v[2])] + v[3:] if v else v


def _own_strings(T, walk):
    """A part with its own strings table: walk(f) builds the part with every string index passed through f. Returns
    (the part, its table), the table in the old table's order (so repeated wording stays together)."""
    seen = set()

    def collect(i):
        seen.add(i)
        return i
    walk(_keep_none(collect))
    order = sorted(seen)
    at = {old: k for k, old in enumerate(order)}
    return walk(_keep_none(at.__getitem__)), [T[i] for i in order]


def _gz(obj):
    return len(gzip.compress(json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8"), 6))


def _last_name(n):
    """tracker.html's lastName(): the last word of a name, without accents, punctuation or "Jr.", in lower case."""
    import unicodedata
    n = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", n or "")).lower()
    words = [w for w in re.split(r"\s+", re.sub(r"[^a-z\s-]", "", n)) if w not in ("jr", "sr", "ii", "iii")]
    return (words or [""])[-1]


def api_names(legislators, cols, T):
    """The legislators, each with apiName: the name the bill data uses for them (the sponsor name most often on bills
    from their seat that shares their last name, else their name). The one copy: tracker.html's setupLegislators()
    reads it, on the public site and the Claude copies alike."""
    named = defaultdict(dict)
    for vers in cols[17]:
        for v in vers:
            sponsor = T[v[1]] if v[1] is not None and v[1] >= 0 else None
            if sponsor and v[7]:
                k = f"{v[0][0]}:{v[7]}"
                named[k][sponsor] = named[k].get(sponsor, 0) + 1
    out = []
    for L in legislators:
        names = sorted(((n, c) for n, c in named.get(L["id"], {}).items() if _last_name(n) == _last_name(L["name"])),
                       key=lambda x: -x[1])
        out.append({**L, "apiName": names[0][0] if names else L["name"]})
    return out


# tracker.html's walkCommittees() and meetings(), worked out here for the public site: the days each committee approved a
# bill ("S:education": [...]), which "who decides" counts (meetingsSkipped()). In the stats part, so an opened bill doesn't
# need every bill's history (the rows part) for it. Keep the two in step: test/ports_check.js fails when they differ.
_SENT_TO = re.compile(r"^(?:REPORTED (?:AND )?|COMMITTEE DISCHARGED AND )?(?:REFERRED|COMMITTED|RECOMMITTED|AMEND(?: \(T\))? AND RECOMMIT) TO (.+?)(?: \d+[A-Z]?)?$")
_comm_key = lambda n: re.sub(r"[^a-z]", "", (n or "").lower().replace("and", ""))


def meeting_days(cols, T):
    days = defaultdict(set)
    for vers in cols[17]:
        for v in vers:
            house, comm = v[0][:1], None
            for d, t in v[5]:
                t = T[t] if isinstance(t, int) and t >= 0 else (t if isinstance(t, str) else "")
                day = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
                moved = re.match(r"^(?:DELIVERED|RETURNED) TO (SENATE|ASSEMBLY)$", t)
                if moved:
                    house, comm = moved.group(1)[0], None
                    continue
                if re.match(r"^(REPORTED|1ST REPORT CAL)", t) and comm and comm != "rules":
                    days[f"{house}:{comm}"].add(day)
                m = _SENT_TO.match(t)
                if m:
                    comm = _comm_key(m.group(1))
                elif re.match(r"^(REPORTED|1ST REPORT CAL|ADVANCED|ORDERED|PASSED|REPASSED)", t):
                    comm = None
    return {k: sorted(v) for k, v in days.items()}


# About how big (gzipped) a diff piece is: the details of what each amendment changed, for the bills whose number
# shard_of(number, pieces) picks (New York 2025-26: about 3,500 bills, 3 MB, about 75 pieces).
DIFF_GZ = 40_000


def diff_pieces(vdiffs):
    """The diff pieces: [{bill number: details}, ...], as many as make each about DIFF_GZ gzipped (tracker.html's
    vdiffPiece() finds a bill's by the same hash)."""
    details = {v["n"]: v["d"] for v in vdiffs.values()}
    count = max(1, -(-_gz(details) // getattr(P, "DIFF_GZ", DIFF_GZ)))
    pieces = [{} for _ in range(count)]
    for n, d in details.items():
        pieces[shard_of(n, count)][n] = d
    return pieces


# About how big (gzipped) a law piece is: the law sections each bill changes, with their headings, for the bills whose
# number shard_of(number, pieces) picks (New York 2025-26: about 12,500 bills, about 220 KB, about 6 pieces).
LAW_GZ = 40_000


def law_pieces(rows):
    """The law pieces: [{bill number: rows}, ...], as many as make each about LAW_GZ gzipped (tracker.html's lawsPiece()
    finds a bill's by the same hash)."""
    count = max(1, -(-_gz(rows) // LAW_GZ))
    pieces = [{} for _ in range(count)]
    for n, r in rows.items():
        pieces[shard_of(n, count)][n] = r
    return pieces


def split_payload(data, current=True, hooks=None):
    """The public site's files (above): (list part, {kind: part}, [shard, ...]). Constitutional amendments keep every
    field in the list part (whether one is a second passage, shown in its row, can read its summary, votes or other
    sessions), as do lawCodes naming the bills a chapter amendment changes (its row's tag). hooks: which of the state's
    settings read a bill's history to word how far it got ({"endedNote": True, "heldAction": False})."""
    hooks = hooks or {}
    cols, T = data["cols"], data["strings"]
    lst = {k: v for k, v in data.items() if k not in STATS_TOP + NET_TOP and k not in ("cols", "strings")}
    parts = {"stats": {k: data[k] for k in STATS_TOP if k in data}, "net": {k: data[k] for k in NET_TOP if k in data}}
    if data.get("towns") and len(json.dumps(data["towns"], separators=(",", ":"))) > BIG_TOWNS:
        parts["towns"] = {"towns": lst.pop("towns"), **({"townCounties": lst.pop("townCounties")} if "townCounties" in lst else {})}
        lst["townsLater"] = True
    lst["split"] = True
    # Each bill's matches with the budget's Parts (states/ny/money.py's by_bill()): only an opened bill reads them, so they
    # go in its shard (the entry's 12th field), not the list part.
    money = (data.get("moneyFacts") or {}).get("bills") or {}
    if "moneyFacts" in lst:
        lst["moneyFacts"] = {k: v for k, v in lst["moneyFacts"].items() if k != "bills"}
    # What each amendment changed (states/ny/version_diffs.py): each bill's line per print in its shard (the entry's
    # 13th field), the details in diff pieces ("d0", "d1" ...: diff_pieces()), fetched when the fold opens.
    vdiffs = lst.pop("versionDiffs", None) or {}
    # The law sections each bill changes (states/ny/law_refs.py, 2026-12-03): the fold's line in its shard (the entry's
    # 14th field: law_refs.py's line()), the rows with their headings in law pieces ("law0", "law1" ...: law_pieces()),
    # fetched when the fold opens; the laws' names in the stats part. Current session only.
    lrefs = lst.pop("lawRefs", None) or {}
    lline = {}
    # The issues each bill is on (issue_ids()): its shard's 15th field; their names in the stats part.
    iids = lst.pop("issueIds", None) or {}
    # Joined records each house passed only its own copy of (data["stalledPairs"]): each copy's facts in the shard's 16th
    # field; a one-house bill's report out of the other house's committee (data["secondReports"]) in its 17th.
    stalled = lst.pop("stalledPairs", None) or {}
    reports = lst.pop("secondReports", None) or {}
    skips = lst.pop("commSkips", None) or {}
    if "issueNames" in lst:
        names_ = lst.pop("issueNames")
        if iids:
            parts["stats"]["issueNames"] = {k: v for k, v in names_.items() if any(k in x or f"~{k}" in x for x in iids.values())}
    if "lawNames" in lst:
        names = lst.pop("lawNames")
        if lrefs and current:
            parts["stats"]["lawNames"] = names
    if vdiffs:
        for k, piece in enumerate(diff_pieces(vdiffs)):
            parts[f"d{k}"] = piece
    if lrefs and current and cols:
        for k, piece in enumerate(law_pieces({cols[17][int(j)][0][0]: x["rows"] for j, x in lrefs.items()})):
            parts[f"law{k}"] = piece
        lline = {j: x["line"] for j, x in lrefs.items()}
    if not cols:
        lst.update(cols=[], strings=T, rowsIn=[])
        parts["rows"] = {"title": [], "acts": [], "strings": []}
        return lst, parts, []
    n = len(cols[0])
    if current:
        parts["stats"]["meetingDays"] = meeting_days(cols, T)
    keep = {j for j, t in enumerate(cols[4]) if "const" in (t or [])}
    # The list's first page as the page orders it (sortBills()'s "recent": the latest real step, column 30 when it isn't
    # the last action's day, then furthest along; the sort keeps the records' order among equals, as Python's does).
    news = cols[30] if len(cols) > 30 else [0] * n
    first = set(sorted(range(n), key=lambda j: (news[j] or cols[11][j], cols[6][j]), reverse=True)[:FIRST_ROWS])
    shown = keep | first
    out = list(cols)
    out[0] = [v if j in shown else "" for j, v in enumerate(cols[0])]
    for i, name in DETAIL_COLS.items():
        col = cols[i]
        if name == "lawCode":
            # (A law code is read only to find the bills a chapter amendment changes.)
            out[i] = [v if j in keep or (v and re.search(r"as proposed in", v, re.I)) else "" for j, v in enumerate(col)]
        else:
            out[i] = [v if j in keep else DETAIL_EMPTY[name] for j, v in enumerate(col)]
    # Other sessions: in the net part, each one's year and how far the bill got there (the history filter, the sort by
    # sessions, the statistics); with their numbers in the shards and the hist part.
    out[19] = [h if j in keep else [] for j, h in enumerate(cols[19])]
    parts["net"]["hist"] = [[[e[0], e[2]] for e in h] for h in cols[19]]
    for i, empty in ROW_COLS.items():
        out[i] = [v if j in shown else empty for j, v in enumerate(cols[i])]
    # Each version's co-sponsors' count (its 3rd field), status (4th), committee (5th), history (6th), co-sponsors (7th)
    # and, where the legislators are known (the name each goes by in the bill data is worked out here: api_names()), its
    # sponsor's district (8th).
    if lst.get("legislators"):
        lst["legislators"] = api_names(lst["legislators"], cols, T)
    out[17] = [vers if j in keep else [v[:2] + ([v[2], v[3], v[4], v[5]] if j in shown else [0, -1, -1, []]) + [[]]
                                       + [0 if lst.get("legislators") else v[7]] + v[8:]
                                       for v in vers]
               for j, vers in enumerate(cols[17])]
    lst["cols"], lst["strings"] = _own_strings(T, lambda f: _map_strings(out, f))
    lst["rowsIn"] = sorted(shown)
    acts = lambda j, f: [[[a[0], f(a[1])] for a in v[5]] for v in cols[17][j]]
    cos = lambda j, f: [[f(x) for x in v[6]] for v in cols[17][j]]
    # A bill's ROW_COLS: [laws, committees, co-sponsors, program, law, parties, main topic, [[co-sponsors, status,
    # committee] for each version], signing memo, committee], the recordings of its hearings where it has any, and its
    # sponsors' party where it has one (sponsor_class(), 2026-12-06: then the recordings' slot is kept, [] for none).
    g = _keep_none
    vids = lambda j: cols[33][j] if len(cols) > 33 else []
    pcls = lambda j: cols[35][j] if len(cols) > 35 else ""
    more = lambda j, f: [[g(f)(x) for x in cols[2][j]], [g(f)(x) for x in cols[3][j]], cols[12][j], g(f)(cols[15][j]),
                         g(f)(cols[16][j]), cols[21][j], cols[25][j], [[v[2], g(f)(v[3]), g(f)(v[4])] for v in cols[17][j]],
                         cols[27][j], g(f)(cols[10][j])] + ([vids(j) or [], pcls(j)] if pcls(j) else [vids(j)] if vids(j) else [])
    # A chapter amendment's panel shows the memo of the law it changes (tracker.html's amendedBills(), chapterAmendment():
    # the first bill with either number): that bill comes with its shard too.
    first_with = {}
    for j in range(n):
        for v in cols[17][j]:
            first_with.setdefault(re.sub(r"(?<=\d)[A-Z]$", "", v[0]), j)

    def changes(j):
        m = re.search(r"as proposed in (?:legislative bills? (?:numbers? )?)?S\.?\s?(\d+)[-A-Z]*\s*(?:&|and)\s*A\.?\s?(\d+)",
                      cols[14][j] or "", re.I)
        found = [first_with[k] for k in (f"S{m[1]}", f"A{m[2]}") if k in first_with] if m else []
        return {min(found)} if found else set()
    rows, rs = _own_strings(T, lambda f: [[acts(j, f), more(j, f)] for j in range(n)])
    parts["rows"] = {"title": cols[0], "acts": [x[0] for x in rows], "more": [x[1] for x in rows], "strings": rs}
    parts["search"] = {"summary": cols[1]}
    votes, vs = _own_strings(T, lambda f: [_map_votes(v, f) for v in cols[22]])
    parts["votes"] = {"votes": votes, "strings": vs}
    parts["hist"] = {"hist": cols[19]}
    c, cs = _own_strings(T, lambda f: [cos(j, f) for j in range(n)])
    parts["cos"] = {"cos": c, "strings": cs}
    # The shards. Each bill: [index, number, title, history, summary, other sessions, votes, similar bills, veto
    # message, co-sponsors, ROW_COLS, and its budget matches where it has any]; then the similar bills they name that are in neither the shard nor the list part:
    # [index, number, title], with its history and ROW_COLS where the panel's word for how far it got can depend on the
    # history (tracker.html's endedOf(): a state's endedNote for bills that haven't passed both houses, its heldAction for
    # bills in committee).
    num = lambda j: cols[17][j][0][0]
    vline = lambda j: {k: v for k, v in vdiffs[str(j)].items() if k != "d"}
    def tail(j):
        # [its budget matches, what its amendments changed, the law sections it changes, the issues it's on, a stalled
        # pair's facts, its report out of the other house's committee], without empty ones at the end.
        t = [money.get(str(j)), vline(j) if str(j) in vdiffs else None, lline.get(str(j)), iids.get(str(j)), stalled.get(str(j)),
             reports.get(str(j)), skips.get(str(j))]
        while t and t[-1] is None:
            t.pop()
        return t
    entry = lambda j, f: [j, num(j), cols[0][j], acts(j, f), cols[1][j], cols[19][j], _map_votes(cols[22][j], f),
                          cols[26][j], _map_veto(cols[28][j], f), cos(j, f), more(j, f)] + tail(j)
    if not current:
        # A past session's page, rarely visited, has no shards: its parts and every bill's details (without the titles,
        # histories and ROW_COLS, which the rows part has) are one file, "more", and "bundle" names the parts in it.
        lite = lambda j, f: [j, num(j), None, None, cols[1][j], cols[19][j], _map_votes(cols[22][j], f), cols[26][j],
                             _map_veto(cols[28][j], f), cos(j, f), None] + tail(j)
        shard, strings = _own_strings(T, lambda f: {"b": [lite(j, f) for j in range(n)], "x": []})
        shard["strings"] = strings
        inside = {k: parts.pop(k) for k in ("stats", "net", "towns") if k in parts}
        for k in ("search", "votes", "hist", "cos"):
            parts.pop(k)
        parts["more"] = {"parts": inside, "shard": shard}
        lst["bundle"] = list(inside) + ["search", "votes", "hist", "cos"]
        return lst, parts, []
    with_acts = lambda j: (hooks.get("endedNote") and cols[6][j] <= 2) or (hooks.get("heldAction") and cols[6][j] == 0)
    target = SHARD_GZ["current"]

    def make(count):
        members = defaultdict(list)
        for j in range(n):
            members[shard_of(num(j), count)].append(j)
        out = []
        for k in range(count):
            mine = members.get(k, [])
            whole = set().union(*[changes(j) for j in mine]) - set(mine) - shown
            extra = sorted(({x[0] for j in mine for x in cols[26][j]} | whole) - set(mine) - shown)
            part, strings = _own_strings(T, lambda f: {"b": [entry(j, f) for j in mine],
                                                       "x": [[j, num(j), cols[0][j]] + ([acts(j, f), more(j, f)] if with_acts(j) or j in whole else [])
                                                             for j in extra]})
            part["strings"] = strings
            out.append(part)
        return out
    # As many as make them about the target size: a first guess from the bills' own data, then once more from the
    # shards' real size (each carries its own strings and its similar bills' titles).
    count = max(1, -(-_gz(_own_strings(T, lambda f: [entry(j, f) for j in range(n)])) // target))
    shards = make(count)
    size = sum(_gz(x) for x in shards)
    if count > 1 or size > target * 1.5:
        again = max(1, round(size / target))
        if again != count:
            shards = make(again)
    return lst, parts, shards


def commitee_skips(recs):
    """{index: {house: why}}: states/roadfacts.py's committee_skips() for each record that passed a house. "Never
    referred" counts only where the session's histories name referrals (most passed bills' own houses show one)."""
    from states import roadfacts as RF
    passed = [r for r in recs if r["stage"] >= 2 and r.get("vers")]
    with_ref = sum(1 for r in passed if any(RF.REFERRED_ANY.search(str(a[1] or "")) for a in r["vers"][0].get("actions") or []))
    recorded = bool(passed) and with_ref >= 0.8 * len(passed)
    out = {}
    for i, r in enumerate(recs):
        if r["stage"] >= 2:
            sk = RF.committee_skips(r, recorded)
            if sk:
                out[str(i)] = sk
    return out


def second_reports(recs):
    """{index: [day, line]} for one-number bills one house passed (stage 2) that a committee of the other house reported
    out since their last passage (states/roadfacts.py's second_report()); ["", "", "n"] for one never referred to a
    committee there since (held at the desk: Congress's "Held at the desk."), whose lane shows nothing until it is, or
    ["", "", "c"] for one placed on that house's calendar without a committee (2026-12-06). Not stalled pairs: theirs is in their facts."""
    from states import roadfacts as RF
    out = {}
    for i, r in enumerate(recs):
        if r["stage"] != 2 or r.get("stalledPair") or bool(r["passedS"]) == bool(r["passedA"]):
            continue
        kd = r["keyDates"]
        died = str(kd[3] or "")[:10] if len(kd) > 3 else ""
        days = [d[:10] for d in str(kd[1 if r["passedS"] else 2] or "").split(";") if d and d[:10] > died]
        if not days:
            continue
        # (A record with a companion that stopped before the passage, Minnesota's "Replaced by HF 3131" of 2025-26: the
        # passed bill's own history tells the other house's steps. A companion with steps since (New York's same-as
        # bills) has its own: left out. 2026-12-06.)
        if len(r["vers"]) != 1 and any(str(a[0] or "")[:10] > max(days) for v in r["vers"][1:] for a in v.get("actions") or []):
            continue
        acts = r["vers"][0]["actions"]
        rep = RF.second_report(acts, max(days))
        if rep:
            out[str(i)] = rep
        elif RF.second_referral(acts, max(days)):
            # ("r": referred to a committee there, and no report since: in that committee.)
            out[str(i)] = RF.second_referral(acts, max(days)) + ["r"]
        else:
            # ("c": placed on the other house's calendar without one, Congress's "Placed on Senate Legislative Calendar
            # under General Orders": on the floor there.)
            cal = any(re.search(r"\bcalendar\b", t or "", re.I) for _, t in RF.after_passage(acts, max(days)))
            out[str(i)] = ["", "", "c" if cal else "n"]
    return out


def latest_bills(core, session, current, each=25, labels=None):
    """The session's latest bills as plain links, in the page itself where it says "Loading N bills…" (the owner,
    2026-12-24): search engines read every state's page as the same empty frame (Search Console: "Crawled - currently not
    indexed"), and found no link from it to a bill. Shown while the list loads; the list then takes its place. The bill
    pages' addresses are the sitemap's (tools/sitemap.py): bill/<number> on the current session's page, else
    bill/<session>/<number>. Each line's status is the list's own words (labels: bill_labels()), "Passed both houses", not the legislature's last action ("PRESENTED TO GOVERNOR 12/22/2026 12:14 PM": Michigan's,
    2026-12-27)."""
    from datetime import date
    from html import escape, unescape
    rows = (core.get("status") or {}).get("rows") or []
    rows = sorted((r for r in rows if r[2][3]), key=lambda r: (r[2][3], r[1]), reverse=True)[:each]
    if not rows:
        return ""
    where = "bill/" if session == current else f"bill/{session}/"
    out = []
    for r in rows:
        num, title, stage, last, act = r[2][:5]
        title = unescape(title)
        title = title if len(title) <= 110 else title[:110].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
        d = date.fromisoformat(last[:10])
        lab = labels[r[0]] if labels and r[0] < len(labels) and labels[r[0]] else None
        act = unescape(lab[0] if lab and lab[0] else (act or ""))
        act = re.sub(r"<[^>]+>", "", act)
        act = act if len(act) <= 90 else act[:90].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
        out.append(f'<li><a href="{where}{escape(r[1])}">{escape(num)}</a> {escape(title)}'
                   f'<span>{d.strftime("%b")} {d.day}{f" · {escape(act)}" if act else ""}</span></li>')
    return f'<section class="fl-latest"><h2>Latest action</h2><ul>{"".join(out)}</ul></section>'


def frame_tabs(page, kind):
    """The tabs as the page will show them once its data is drawn (hydrate() sets the same), so the page's frame, shown
    while the data loads, doesn't change when it arrives. kind: "past", "upcoming", "person" (a legislator's page) or
    "watch" (/watchlist/: no tabs) or "gov" (the governor's page: no tabs, their card and record)."""
    tab = lambda v: f'<button class="view-tab" type="button" data-view="{v}">'
    hide = {"past": ["watch"], "upcoming": ["stats"], "person": ["watch", "stats"]}.get(kind, [])
    for v in hide:
        page = page.replace(tab(v), tab(v)[:-1] + " hidden>", 1)
    if kind == "person":
        page = page.replace('data-view="how"><span', 'data-view="how" hidden><span', 1)
        page = page.replace(tab("person")[:-1] + " hidden>", tab("person"), 1)
        # Only a legislator's page has the "Open for comment" tab (their bills to weigh in on).
        page = page.replace(tab("act")[:-1] + " hidden>", tab("act"), 1)
    if kind == "gov":
        # The governor's page is their card and record only: no tabs (tracker.html's hydrate() hides them too).
        page = page.replace('<nav class="views" aria-label="Page sections">', '<nav class="views" aria-label="Page sections" hidden>', 1)
    # "Where you live" is for the current session's pages (a legislator's page is about them).
    if kind in ("past", "upcoming", "person", "gov"):
        page = page.replace('<details class="where" id="whereBox">', '<details class="where" id="whereBox" hidden>', 1)
    if kind == "watch":
        page = page.replace('<nav class="views" aria-label="Page sections">', '<nav class="views" aria-label="Page sections" hidden>', 1)
    # Issues and Rules, links to the place's own pages (2026-12-31, the owner: one row of tabs for its bills, issues and
    # rules): on its session pages in public builds (the pages exist only there: issues_site.py), Rules only where the
    # place has rules (data/<st>/rules.json); not on a legislator's page, the governor's or /watchlist/, nor a city's
    # (a city's bills aren't on the issue pages). A hidden one has no address: search engines follow it (Bing's scan,
    # 2027-01-01: /pa/rules/ and six more, not found).
    for tid, sub in (("tabIssues", "issues/"), ("tabRules", "rules/")):
        shown = f'<a class="view-tab" id="{tid}" href="{P.SITE_URL}{sub}">'
        hidden = re.compile(rf'<a class="view-tab" id="{tid}"(?: href="[^"]*")?(?: hidden)?>')
        want = (kind in ("", "past", "upcoming") and bool(P.SITE_URL) and len(STATE) == 2
                and (tid == "tabIssues" or os.path.exists(os.path.join(HERE, "data", STATE, "rules.json"))))
        page = hidden.sub(shown if want else f'<a class="view-tab" id="{tid}" hidden>', page, count=1)
    return page


# Where a place's proposed rules are published, for the places whose rules the site reads (data/<st>/rules.json:
# states/registers/, issues_site.py's RULE_PLACES).
REGISTERS = {"ny": "the State Register", "us": "the Federal Register"}


def how_rules(page):
    """How's two sentences on agencies' rules (2026-12-31, the owner: rules in the explanations): after the steps, what
    comes after a law; and a last tip under "How to have an impact". Every state, DC and Congress, not a city; where the
    site has the place's rules, which register prints them and a link to its rules page."""
    if len(STATE) != 2:
        return page
    who = {"us": "Federal agencies", "dc": "District agencies"}.get(STATE, "State agencies")
    rules = os.path.exists(os.path.join(HERE, "data", STATE, "rules.json")) and STATE in REGISTERS
    link = (f' <a href="{P.SITE_URL}rules/">{"Federal" if STATE == "us" else html_escape(P.STATE_NAME)} rules open for comment&nbsp;&rsaquo;</a>'
            if rules and P.SITE_URL else "")
    after = (f'<p class="howafter"><b>After it becomes law.</b> {who} often write rules that spell out how a law works. '
             + (f"Each proposed rule is published in {REGISTERS[STATE]}, and anyone can comment before it&rsquo;s final."
                if rules else "Anyone can comment on a proposed rule before it&rsquo;s final.") + f"{link}</p>")
    tip = ("<li><b>After it becomes law, watch for the rules.</b> The agency that carries out a law often proposes rules "
           f"for it, and anyone can comment before they&rsquo;re final.{link}</li>\n    ")
    i = page.find('<ol class="steps">')
    j = page.find("</ol>", i)
    if i < 0 or j < 0:
        return page
    page = page[:j + 5] + "\n    " + after + page[j + 5:]
    i = page.find('<ul class="impact">')
    j = page.find("</ul>", i)
    if i >= 0 and j >= 0:
        page = page[:j] + tip + page[j:]
    return page


def hashed_name(session, kind, text):
    """<session>.<hash>.<kind>.json.gz: the parts are stored gzipped (-9: gz_part()), since Cloudflare's own compression of
    JSON on the way out is weaker (brotli at a low setting: NJ's list part 140 KB, gzip -9 122 KB). A .gz file goes out as
    application/gzip, which Cloudflare leaves alone, and the page unpacks it (tracker.html's getJson())."""
    import hashlib
    return f"{session}.{hashlib.sha256(text.encode('utf-8')).hexdigest()[:12]}.{kind}.json.gz"


def gz_part(text):
    return gzip.compress(text.encode("utf-8"), 9, mtime=0)


def state_profile_js(P):
    """The state's page settings and rules (states/<code>/profile.js), as its pages and /your-bills/ read them."""
    state_js = open(os.path.join(os.path.dirname(P.__file__), "profile.js")).read()
    # Shared watchlists go to the state-lists Worker (lists_worker/); LISTS_API names another (a local test copy), as
    # in build_site.sh.
    if os.environ.get("LISTS_API"):
        state_js = re.sub(r'listsApi: "[^"]*"', f'listsApi: "{os.environ["LISTS_API"]}"', state_js)
    # A known wait the owner acknowledged (states/<code>/waiting.json: the source moved or refuses programs while access
    # is asked): the page's "update is behind" warning says its notice instead, until its "until" day (tracker.html's
    # staleNotice(); check_site.py's freshness() reads the same file).
    try:
        w = json.load(open(os.path.join(os.path.dirname(P.__file__), "waiting.json"), encoding="utf-8"))
        w = {k: w[k] for k in ("notice", "since", "until") if w.get(k)}
        state_js += "\nSTATE.waiting = " + json.dumps(w, ensure_ascii=False).replace("</", "<\\/") + ";\n"
    except OSError:
        pass
    return state_js


def last_checked():
    """When the state's download last succeeded (data/<state>/last_checked), in the state's time zone, or None."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    folder = getattr(P, "DATA", os.path.join(HERE, "data"))
    # (New York's files are at the top of data/, its mark in data/ny/: P.LAST_CHECKED.)
    try:
        stamp = open(getattr(P, "LAST_CHECKED", None) or os.path.join(folder, "last_checked")).read().strip()
        t = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except (OSError, ValueError):
        return None
    return t.astimezone(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")


# A finished session's converted records (C.load_session()) are kept between builds and reused while every file the
# converter read for it is unchanged (2026-11-24: a state's daily rebuild worked its past sessions out again from the same
# files; New York's four took about a minute of 2 min 40 s). The files are those it opened or listed while converting that
# session, recorded by an audit hook; the key also covers the build's own code (the state's code and the shared code in
# state_hash.data_files(), not its data) and the site's address, but not today's date: a finished session's records
# don't depend on it (test/cache_same.sh's next-day check compares with a build that works it all out).
_READS = None


def _audit(event, args):
    if _READS is None:
        return
    try:
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)) and not str(args[1] or "r").startswith(("w", "a", "x")):
            _READS[0].add(os.path.abspath(os.fsdecode(args[0])))
        elif event in ("os.listdir", "os.scandir") and args and args[0] is not None and not isinstance(args[0], int):
            _READS[1].add(os.path.abspath(os.fsdecode(args[0])))
    except Exception:
        pass


sys.addaudithook(_audit)


def _code_key():
    """The build's own code and tables (no data) and the site's address."""
    import state_hash
    data_dir = os.path.join(HERE, "data") + os.sep
    h = hashlib.sha256(json.dumps([STATE, os.environ.get("SITE_URL", ""), os.environ.get("SITE_BASE", ""),
                                   os.environ.get("LAUNCHED", "0"), bool(GITHUB)]).encode())
    state_hash.digest(h, [p for p in state_hash.data_files(STATE) if not p.startswith(data_dir)])
    return h.hexdigest()


def _file_sig(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()
    except OSError:
        return None


def _dir_sig(path):
    try:
        return hashlib.sha1("\0".join(sorted(os.listdir(path))).encode()).hexdigest()
    except OSError:
        return None


def _containers():
    """The state modules' tables a converter may fill while converting (module-level dicts, lists and sets, and those on
    module-level objects such as legiscan_convert's RULES): {(module, name, attribute or ""): the table}."""
    out = {}
    for mname, m in list(sys.modules.items()):
        if not (mname.startswith("states.") or mname == "states") or m is None:
            continue
        for name, v in list(vars(m).items()):
            if name.startswith("__"):
                continue
            if isinstance(v, (dict, list, set)):
                out[(mname, name, "")] = v
            elif hasattr(v, "__dict__") and not isinstance(v, (type, type(sys))) and not callable(v):
                for an, av in list(vars(v).items()):
                    if isinstance(av, (dict, list, set)):
                        out[(mname, name, an)] = av
    return out


def _snapshot(conts):
    return {k: (dict(v) if isinstance(v, dict) else len(v) if isinstance(v, list) else set(v)) for k, v in conts.items()}


def _delta(conts, before):
    """What converting added to each table: new or replaced dict entries, appended list items, added set items."""
    out = {}
    for k, v in conts.items():
        b = before.get(k)
        if isinstance(v, dict):
            d = {kk: vv for kk, vv in v.items() if b is None or kk not in b or b[kk] is not vv}
        elif isinstance(v, list):
            d = v[b or 0:] if b is not None else list(v)
        else:
            d = v - (b or set())
        if d:
            out[k] = d
    return out


def _restore(delta):
    conts = _containers()
    if any(not isinstance(conts.get(k), (dict, list, set)) for k in delta):
        raise KeyError("a converter table is gone")  # (checked first: nothing half put back)
    for k, d in delta.items():
        v = conts[k]
        if isinstance(v, dict):
            v.update(d)
        elif isinstance(v, list):
            v.extend(d)
        else:
            v.update(d)


def differ_words(r):
    """A bill passed in different versions, how different, as tracker.html's differWords() words it for the row: "Senate
    rewrote it", "House's small changes"; "" otherwise (or where it isn't known)."""
    h = r.get("differHow") if r.get("differ") and r.get("stage") == 2 else None
    if not h or h.get("lv") not in ("small", "substantial", "rewrote"):
        return ""
    name = "Senate" if r["differ"] == "S" else getattr(P, "LOWER_NAME", "Assembly")
    return f"{name} rewrote it" if h["lv"] == "rewrote" else f"{name}'s {h['lv']} changes"


def differ_how(r):
    """Row column 34: [level 1 small, 2 substantial, 3 rewrote, [added], [dropped], [more added, more dropped], [lines]],
    or 0 (states/differ_level.py's and states/us/differ.py's r["differHow"])."""
    h = r.get("differHow") if r.get("differ") else None
    if not h or h.get("lv") not in ("small", "substantial", "rewrote"):
        return 0
    return [["small", "substantial", "rewrote"].index(h["lv"]) + 1, h.get("add") or [], h.get("drop") or [],
            h.get("more") or [0, 0], h.get("lines") or []]


def one_committee(r):
    """The committee a bill in committee waits in, for its status words ("In the Health Committee"); none ("In
    committee") when its versions wait in different committees (2026-12-05, the owner: NY S10685 in the Senate's Rules
    Committee and A11669 in the Assembly's Education Committee read "In the Rules Committee" over "Referred to the
    Education Committee"). Its committees are on the bill's road picture."""
    if r.get("stage") != 0 or not r.get("comm"):
        return r.get("comm")
    names = {re.sub(r"^(?:senate|house|assembly)\s+|\s+committee$", "", v["committee"].strip().lower())
             for v in r.get("vers") or [] if v.get("committee") and re.search("committee", v.get("statusDesc") or "", re.I)}
    return None if len(names) > 1 else r["comm"]


def one_spelling(s, recs):
    """A sitting member whose bills come under two spellings of their name takes the commonest everywhere (sponsor and
    co-sponsors), so their page, which matches bills by one name (api_names()), counts all of them: Illinois's "Adriane
    Johnson" 87 and "Adriane L. Johnson" 21, Michigan's "Tonya Myers-Phillips" and "Tonya Myers Phillips", Chicago's
    Walter Burnett (2026-12-25; test/data_check.py's check_sponsor_spellings()). By the session's own contacts file: a
    house's member of that first and last name, the only one, middle names and suffixes left out."""
    path = os.path.join(P.DATA, f"contacts_{s}.json")
    if not os.path.exists(path):
        return
    import unicodedata
    def key(n):
        w = [x for x in re.sub(r"[^a-z]+", " ", unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower()).split()
             if x not in ("jr", "sr", "ii", "iii", "iv")]
        return (w[0], w[-1]) if len(w) > 1 else None
    try:
        people = json.load(open(path)).get("people") or {}
    except ValueError:
        return
    seated = Counter((seat[:1], key(p.get("name"))) for seat, p in people.items() if not p.get("left") and key(p.get("name")))
    names = defaultdict(Counter)
    for r in recs:
        for v in r["vers"]:
            for nm in [v.get("sponsor"), *(v.get("cosponsors") or [])]:
                k = (v["p"][:1], key(nm)) if isinstance(nm, str) else None
                if k and seated.get(k) == 1:
                    names[k][nm] += 1
    swap = {(k[0], nm): c.most_common(1)[0][0] for k, c in names.items() if len(c) > 1 for nm in c}
    if not swap:
        return
    for r in recs:
        for v in r["vers"]:
            h = v["p"][:1]
            if v.get("sponsor") and (h, v["sponsor"]) in swap:
                v["sponsor"] = swap[(h, v["sponsor"])]
            if v.get("cosponsors"):
                v["cosponsors"] = list(dict.fromkeys(swap.get((h, x), x) for x in v["cosponsors"]))
    print(f"   {s}: one spelling for {len({x for x in swap.values()})} members' names, e.g. "
          f"{sorted({f'{a} -> {b}' for (_, a), b in swap.items() if a != b})[:3]}", file=sys.stderr)


def load_session_kept(s, code_key):
    """C.load_session(s), from the cache when s is a finished session whose files are unchanged."""
    global _READS
    import pickle
    if not code_key or CURRENT is None or s >= CURRENT:
        return C.load_session(s)
    path = os.path.join(CACHE_DIR, "sessions", f"{s}.pickle.gz")
    try:
        with gzip.open(path, "rb") as f:
            saved = pickle.load(f)
        if saved["code"] == code_key and all(_file_sig(p) == sig for p, sig in saved["files"].items()) \
                and all(_dir_sig(p) == sig for p, sig in saved["dirs"].items()):
            # (What converting it left in the converter's tables, put back: South Dakota's parties() reads the party
            # each session's member list gave, filled while converting.)
            _restore(saved["state"])
            print(f"{s}: its records from the last build (its files unchanged)")
            return saved["out"]
    except (OSError, EOFError, ValueError, KeyError, TypeError, pickle.UnpicklingError, AttributeError, ImportError):
        pass
    before = _snapshot(_containers())
    _READS = (set(), set())
    try:
        out = C.load_session(s)
    finally:
        reads, _READS = _READS, None
    state = _delta(_containers(), before)
    here = os.path.abspath(HERE) + os.sep
    files = {p: _file_sig(p) for p in sorted(reads[0]) if p.startswith(here) and os.path.isfile(p) and not p.endswith(".pyc")}
    dirs = {p: _dir_sig(p) for p in sorted(reads[1]) if p.startswith(here) and os.path.isdir(p)}
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}"
        with gzip.open(tmp, "wb", compresslevel=1) as f:
            pickle.dump({"code": code_key, "files": files, "dirs": dirs, "state": state, "out": out}, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, path)
    except (OSError, pickle.PicklingError, TypeError, AttributeError) as e:
        # (A converter's table that can't be kept: the session is worked out every time, as before.)
        print(f"   ({s}'s records not kept: {e})")
        with contextlib.suppress(OSError):
            os.remove(f"{path}.{os.getpid()}")
    return out


TITLE_ABBR = re.compile(r"\.\.$|\b(?:Inc|Co|Corp|Ltd|Jr|Sr|St|No|Nos|etc|al|Dist|Mt|Ft|Dr|Assn|Dept|[ap]\.m|[A-Z])\.$")


def compute(prev=None):
    """Everything a build works out from the state's data (not from the page's code): per session a core dict that
    finish() (in main()) turns into the files. On the public site it's kept between builds (data_bundle()). prev: the
    last build's cores (another day, or other data), whose similar bills and split files are reused where their inputs
    are the same."""
    prev = prev or {}
    code_key = _code_key() if CACHE_DIR and GITHUB and os.environ.get("KEEP_SESSIONS") != "off" else None
    loaded = {s: load_session_kept(s, code_key) for s in SESSIONS}
    for s in loaded:
        one_spelling(s, loaded[s][0])
    # A veto override's result from its count against the state's rule, in every state (states/vote_result.py,
    # 2026-12-18): Kansas's Senate override of 26-14 (27 needed) and Virginia's House overrides of 50-46 (two-thirds of
    # those present) were shown carried, read from more yeas than nays.
    from states import vote_result
    for s in SESSIONS:
        vote_result.settle(loaded[s][0], STATE)
    # A number with no title and no dates is a placeholder the source lists before a bill exists: left out. One with
    # dates but no title yet (OH SB 342 of 2023, IL SB 4214 of 2025) gets a stand-in title.
    for s in SESSIONS:
        recs = loaded[s][0]
        recs[:] = [r for r in recs if (r.get("title") or "").strip() or r.get("first") or r.get("stage")]
        for r in recs:
            if not (r.get("title") or "").strip():
                r["title"] = "(No title in the official records yet)"  # OH SB 342 of 2023: introduced, never titled; ("official", not "the Legislature's": New York City's Council, 2026-12-21)
            # (Titles end without a period in every state: New Jersey, Pennsylvania, Texas and Virginia write one,
            # 2026-12-09. An abbreviation's stays, "Inc.", "U.S.".)
            elif r["title"].endswith(".") and not TITLE_ABBR.search(r["title"]):
                r["title"] = r["title"][:-1].rstrip()
        for r in recs:
            r["comm"] = one_committee(r)
        if P.COUNTIES and STATE != "ny":
            PLACES.fill(STATE, recs)
        # Passed both houses in different versions: how different (states/differ_level.py, 2026-12-05; Congress's
        # converter compares the texts itself).
        from states import differ_level as DL
        for r in recs:
            DL.of_record(r, STATE, s)
        # Laws the Legislature referred to the voters (states/<st>/ballot_results.json's "referred" entries): at the
        # voters' step, as Colorado's (states/referred.py, 2026-12-03).
        REFERRED.mark(STATE, s, recs)
    CAPS_FROM.clear()
    CAPS_FROM.update(loaded)
    for s in SESSIONS:
        fixed = caps_fix(loaded[s][0])
        if fixed:
            print(f"   {s}: {fixed} titles in capitals shown in sentence case")
    dropped = empty_new(loaded)
    if dropped:
        print(f"   no bills yet in {', '.join(map(str, dropped))}: left out; {max(s for s in SESSIONS if s not in dropped)} stays the main page")
        drop_sessions(dropped)
        for s in dropped:
            del loaded[s]
    # For the issue pages' "Sponsor's party": a name's party from the other sessions shown, where they all agree, for a
    # session whose own records lack it (California's and Virginia's past sessions have no member lists with parties).
    seen_party = defaultdict(set)
    for s in SESSIONS:
        for k, v in parties(s, loaded[s][0]).items():
            seen_party[k].add(v)
    other_party = {k: next(iter(v)) for k, v in seen_party.items() if len(v) == 1}
    urls = json.load(open(URLS_FILE)) if os.path.exists(URLS_FILE) else {}
    current_session = CURRENT
    if GITHUB:
        urls = {str(s): ("./" if s == current_session else f"{s}.html") for s in SESSIONS}

    # Cross-session links. Each bill lists its own earlier versions; later sessions' lists
    # give the reverse direction. Entries: [session, "S1/A2", stage, chapter, veto].
    def entry(s, i):
        r = loaded[s][0][i]
        return [s, " / ".join(r["nums"]), r["stage"], r["chapter"] or 0, r["veto"] or 0]

    old_path = os.path.join(P.DATA, "old_outcomes.json.gz")
    old = json.load(gzip.open(old_path, "rt")) if os.path.exists(old_path) else {}
    # The light history's older sessions (load_light()): their outcomes for "earlier version" links, and the statistics.
    light = load_light()
    hist = {s: defaultdict(dict) for s in SESSIONS}  # session -> rec index -> {(s, idx|printNo): entry}
    for s in SESSIONS:
        recs, index = loaded[s][0], loaded[s][1]
        for i, r in enumerate(recs):
            for ps, pp in r["prev"]:
                if ps in loaded and pp in loaded[ps][1]:
                    j = loaded[ps][1][pp]
                    hist[s][i][(ps, j)] = entry(ps, j)
                    hist[ps][j][(s, i)] = entry(s, i)
                elif ps in loaded:
                    # Version exists but was withdrawn (stricken), so it isn't in that session's list.
                    e = hist[s][i].setdefault((ps, "withdrawn"), [ps, "", -2, 0, 0])
                    e[1] = " / ".join(sorted(filter(None, e[1].split(" / ") + [pp]), key=lambda n: (n[0] != "S", n)))
                else:
                    # Session not downloaded: list its bill numbers together, with the outcome
                    # from the short list of older sessions when there is one.
                    e = hist[s][i].setdefault((ps, None), [ps, "", -1, 0, 0])
                    e[1] = " / ".join(sorted(filter(None, e[1].split(" / ") + [pp]), key=lambda n: (n[0] != "S", n)))
                    codes = [old.get(str(ps), {}).get(n[:1] + re.sub(r"[A-Z]+$", "", n[1:]))
                             for n in e[1].split(" / ")]
                    codes = [c for c in codes if c is not None]
                    # (A light session's bill: its stage, as a code like the short list's, stage * 4 + passage bits.)
                    if not codes and ps in light:
                        lrecs, lidx = light[ps][0], light[ps][1]
                        codes = [lrecs[lidx[n]]["stage"] * 4 + bool(lrecs[lidx[n]]["passedS"]) + 2 * bool(lrecs[lidx[n]]["passedA"])
                                 for n in e[1].split(" / ") if n in lidx]
                    if codes:
                        st = max((c // 4 for c in codes), key=rank)
                        flags = 0
                        for c in codes:
                            flags |= c & 3
                        e[2] = 3 if rank(st) < rank(3) and flags == 3 else st
    link_light(loaded, hist, light)
    refiled_links(loaded, hist, entry)
    # The issue pages' older years (2026-11-29): each light session's bills, matched on their titles and summaries (the
    # file's, cut at 600 characters; no "What it does"), their sponsors' parties from the file's header, else from the
    # sessions shown (other_party); their status words and links are worked out in write_light_issues().
    # (Every light session, past a gap too: load_light(skip=...).)
    ilight = {**load_light(skip=set(light)), **light} if GITHUB else {}
    # (A light record's "What it does", cut at 600 characters, where it has no summary (California's digests, Maryland's
    # synopses ...: states/light.py's add_what()) is matched as its summary; Trends still reads the summaries alone.)
    # A hook whose `what` is the opening of a long document (WHAT_LONG: New Jersey's sponsor statements, Washington's bill
    # reports; 2026-11-30) has it matched as the full sessions match "What it does": twice, or the issue's own "body"
    # (issues.py), not once as a summary, which put bills on issues they only mention in passing. (Beside a summary too:
    # Louisiana's digests next to its subject labels, WHAT_BESIDE, 2026-12-02.)
    long_what = bool(getattr(light_hook(), "WHAT_LONG", False))
    if long_what:
        iwhat = {s: ilight[s][0] for s in ilight}
        itexts = {s: {re.sub(r"(?<=\d)[A-Z]$", "", r["nums"][0]): [r["what"]] for r in ilight[s][0] if r.get("what")}
                  for s in ilight}
    else:
        # (Both where a hook adds `what` beside a long-title summary: states/light.py's add_what(beside=True).)
        iwhat = {s: [{**r, "summary": " ".join(x for x in (r["summary"], r.get("what")) if x)} for r in ilight[s][0]] for s in ilight}
        itexts = {s: {} for s in ilight}
    light_issues = {s: {"issues": issue_inputs(s, iwhat[s], itexts[s], {**other_party, **LIGHT_PARTIES.get(s, {})}, long=long_what),
                        "labels": light_label_inputs(ilight[s][0]),
                        "nums": [r["nums"][0] for r in ilight[s][0]],
                        "recs": ilight[s][0],
                        "titles": sum(1 for r in iwhat[s] if r["summary"] or r.get("what")) < len(iwhat[s]) / 2}
                    for s in ilight}

    current = CURRENT
    # Statistics, outcomes and histories leave out an upcoming session's prefiled bills.
    done = {s: v for s, v in loaded.items() if s <= current}
    # With the light history's older sessions: what the Statistics tab, Trends and /compare/ count.
    sdone = {**light, **done}
    shist = {**{s: defaultdict(dict) for s in light}, **hist}
    # (Also when a light session's summaries are mostly missing: Rhode Island's 2015-22 from LegiScan have them for about 20
    # bills a year, against nearly every bill since 2024, so titles plus summaries would make every subject look like it rose.)
    titles_only = any("summary" in LIGHT_LACKS[s] or sum(1 for r in light[s][0] if r["summary"]) < len(light[s][0]) / 2
                      for s in light)
    # (Each session's bills that became law inside another, worked out once: outcomes() and omnibus_comms() read them.)
    inside_of = {s: part_of(done[s][0], s)[0] for s in done}
    # (The light sessions' own, kept on each record when its file was written: states/light.py's mark_part_of(), from the
    # source's history lines, which a light file doesn't keep; 2026-12-01.)
    light_inside = {s: {i: r["partOf"] for i, r in enumerate(light[s][0]) if r.get("partOf")} for s in light}
    # Each bill that became law inside a larger bill: the committees that law went through (insights()' step counts).
    for s, recs_ in [(s, done[s][0]) for s in done] + [(s, light[s][0]) for s in light]:
        idx_ = {n: j for j, r in enumerate(recs_) for n in reversed(r["nums"])}
        for i, v in (inside_of[s] if s in done else light_inside[s]).items():
            INSIDE_REC.add(id(recs_[i]))  # (the odds chart's third ending, odds_points())
            if v[0] in idx_:
                OMNI_REC[id(recs_[i])] = set(recs_[idx_[v[0]]]["comms"])
    INSIDE_SESSIONS.update(cyc(s) for s in done)
    INSIDE_SESSIONS.update(cyc(s) for s in light if light_inside[s])
    summary = {s: outcomes(sdone[s][0], inside_of[s] if s in done else light_inside.get(s, ())) for s in sdone}
    if CYCLE:
        LIGHT.update({cyc(s) for s in light if all(cyc(x) != cyc(s) for x in done)})
        cdone, chist = to_cycles(sdone, shist)
        with cycle_years():
            insight = insights(cdone, chist, cyc(current))
    else:
        insight = insights(sdone, shist, current)
    # (Special sessions' bills left out, as from the statistics: apart().)
    plain = lambda d: {s: ([r for r in d[s][0] if not r.get("xs")],) + tuple(d[s][1:]) for s in d}
    insight["trends"] = trends(plain(sdone), titles_only)
    insight["topicRing"] = topic_ring(plain(done))
    # Committees whose omnibus bill takes in other bills, and each session's count (omnibus_comms()).
    insight["omnibus"] = omnibus_comms(done, inside_of)
    # How often this legislature overrides a veto of a bill whose passage votes reached the line, by whether the
    # executive's party holds it (override_rates.py; notes/override-odds.md): the asks at the executive's step
    # (tracker.html's overrideB(), execAsksB()). From every shown session's records, the current one too.
    import override_rates
    if STATE in override_rates.RULE:
        ov_rows = override_rates.rows(STATE, {s_: loaded[s_][0] for s_ in SESSIONS if s_ in loaded})
        insight["override"] = override_rates.rates(STATE, ov_rows)
    # Where sessions alternate in kind (Arkansas's regular and fiscal sessions, Oregon's long and short ones), a page
    # for a session of another kind than the current one compares it with past sessions of its own kind: the newest
    # finished session of each kind gets its own statistics.
    insight_of = {}
    if hasattr(P, "session_kind") and not CYCLE:
        newest = {}
        for s_ in sorted(done):
            newest[P.session_kind(s_)] = s_
        for kind, ref in newest.items():
            if kind != P.session_kind(current):
                insight_of[kind] = {**insights(sdone, shist, ref), "trends": insight["trends"], "topicRing": insight["topicRing"]}
    gov_record = governor_record(done, current)
    # Each finished session's odds chart, for /compare/ (compare_site.py).
    if CYCLE and GITHUB:
        with cycle_years():
            compare_out = write_compare(cdone, chist, cyc(current), insight)
    else:
        compare_out = write_compare(sdone, shist, current, insight) if GITHUB else None
    cores = {}

    # Current legislators for past sessions' pages (profile card and the sessions they served in).
    legs_now = legislators(current)
    served_by = {seat: sorted({row[0] for row in rows}) for seat, rows in person_history(done, current, legs_now).items()}
    keep = ("id", "slug", "name", "title", "party", "house", "district", "since", "image", "url", "email", "phone", "phones", "form")
    _PEOPLE_NOW.update({L["slug"]: {**{k: L.get(k) for k in keep}, "served": served_by.get(L["id"], [])} for L in legs_now if L.get("slug")})

    for session in ONLY:
        recs, _, fetched, names = loaded[session]
        fetched0 = fetched
        # The current session is as fresh as the last successful download (data/<state>/last_checked, written by
        # download.yml), not its newest bill file: between sessions no bill may change for weeks. (On the public site
        # the list part carries FETCHED_MARK, which finish() replaces: last_checked isn't part of the data bundle's key.)
        if session == current:
            fetched = max(fetched or "", last_checked() or "")
        law_count, comm_count = Counter(), Counter()
        for r in recs:
            law_count.update(r["laws"])
            comm_count.update(r["comms"])

        # Embedded in the HTML, since the page can't fetch side files. Repeated strings go
        # in one table and records become arrays to keep the page under the 16 MB limit.
        strings, sidx = [], {}

        def S(x):
            if x is None:
                return -1
            if x not in sidx:
                sidx[x] = len(strings)
                strings.append(x)
            return sidx[x]

        party_of = parties(session, recs)
        # (The sponsors' party class, sponsor_class(), as the issue pages and status rows read it: other sessions' parties too.)
        class_party = {**other_party, **party_of}
        resolve = assembly_resolver(session)
        # Senate committee agendas (current session only): when a committee takes up the bill.
        apath = os.path.join(P.DATA, f"agendas_{session}.json")
        agendas = json.load(open(apath)) if session == current and os.path.exists(apath) else {}
        if session == current and hasattr(C, "agendas"):
            agendas = C.agendas(session)
        # Recordings of past committee hearings, where the legislature's own record names each one's video (a converter's
        # videos(): {bill: [["2025-04-09", "Senate Judiciary", "https://..."(, "audio" for a sound recording)], ...]};
        # notes/hearing-video-survey.md).
        try:
            video_of = (C.videos(session) or {}) if hasattr(C, "videos") else {}
        except Exception as e:
            print(f"videos({session}) failed: {e!r}")
            video_of = {}

        # Agendas and videos name a bill without its version's letter ("S1234A" -> "S1234"), except where the lettered
        # number is a record of its own and the unlettered one another record: Nebraska's A bills ("LB13A", the money for
        # LB13) keep their letter and never take LB13's hearings.
        rec_nums = {n for r in recs for n in r["nums"]}

        def named(table, r, p):
            k = re.sub(r"(?<=\d)[A-Z]$", "", p)
            if k != p and p in rec_nums and k in rec_nums and k not in r["nums"]:
                k = p
            return table.get(k, [])

        def videos_of(r):
            seen = []
            for v in r["vers"]:
                for d, c, u, *audio in named(video_of, r, v["p"]):
                    # (Never a day that isn't one, or is still to come: Utah's 2025 floor videos, "27/2/2025" read as
                    # 2025-27-02, showed as "Mar 2, 2027". data_check fails on them; here they're left out.)
                    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])", d[:10]) or d[:10] > today_here():
                        continue
                    x = [d.replace("-", ""), c, u] + (["audio"] if audio[:1] == ["audio"] else [])
                    if x not in seen:
                        seen.append(x)
            return sorted(seen)

        def agenda_of(r):
            seen = []
            for v in r["vers"]:
                # ([committee, when], or with a third item, the meeting's kind: Congress's "markup" or "hearing"; "floor"
                # for a floor calendar's day, with the house as committee ("Senate floor") and a fourth item "listed" when
                # the calendar lists bills that can come up that day rather than a vote set for it.) A last item may be a
                # dict of the meeting's room and its live video page ({"room": "Capitol 120", "live": "https://..."}).
                for c, w, *kind in named(agendas, r, v["p"]):
                    entry = [c.replace(" And ", " and "), w] + [k for k in kind if k]
                    # A floor day in a house that passed the bill that day or in the week before it: the calendar was
                    # printed before the vote, or lists the bill for the whole week (Congress's House schedule). (The
                    # vote's own day counts: S6655 of 2025 showed "passed the Senate Jun 4" and "Senate floor vote Jun 4".)
                    if entry[2:3] == ["floor"]:
                        from datetime import date, timedelta
                        passed = r["keyDates"][1 if c.startswith("Senate") else 2] if len(r["keyDates"]) > 2 else ""
                        week = (date.fromisoformat(w[:10]) - timedelta(days=6)).isoformat()
                        if any(week <= d[:10] <= w[:10] for d in (passed or "").split(";") if d):
                            continue
                    if entry not in seen:
                        seen.append(entry)
            return sorted(seen, key=lambda x: x[1])

        def member_id(m):
            # A state's converter may name members by id already ("A?Name").
            if isinstance(m, str):
                return m
            house, who = m
            if house == "S":
                return f"S:{who}"
            d = resolve(who)
            return f"A:{d}" if d else f"A?{who}"

        # A vote's eighth field, when a converter gives one, is its result where the count alone says otherwise ("F": a
        # majority of those voting that still failed, "P", and "RP"/"RF" for a motion to reconsider: California's), read
        # by tracker.html's decodeVotes() as `result` ("H": a motion that held the bill, as continuing it; "VP"/"VF" a voice
        # vote). Its ninth, what the vote did where "approved" would be wrong ("Continued to next year"), is `did`; its
        # tenth, on a record joining two bills, the other bill's number when the vote was that bill's (`of`).
        def enc_votes(votes):
            return [[h, kind, S(comm), date.replace("-", ""), y, n, [[S(member_id(m)), code] for m, code in ny]] + list(rest[:3])
                    for h, kind, comm, date, y, n, ny, *rest in votes]
        def veto_note(i, r):
            """[year, governor, reasons, bill numbers, 1 if this bill's own veto, kind(, scanned letter's address)] or 0.
            Kind is "conditional" for a bill sent back with the governor's changes (New Jersey), else "absolute"."""
            m = r["vetoMemo"]
            # Its own message: vetoed, or (New Jersey) sent back with changes, whatever happened next.
            # (A message read from a scanned letter by OCR carries the letter's address, last: the page links it.)
            # (A letter copied by hand from a published copy, states/letters.py's by_hand(), names that copy, last:
            # [scanned letter's address or "", "From the copy published by ...", the copy's address].)
            scan = lambda m: ([m["url"] if m.get("ocr") and m.get("url") else "", m["credit"], m.get("creditUrl") or ""]
                              if m.get("credit") else [m["url"]] if m.get("ocr") and m.get("url") else [])
            if m and (r["stage"] == 6 or m.get("kind") in ("conditional", "line-item")):
                return [m["year"], m["signer"], S(m["text"]), " / ".join(r["nums"]), 1, m.get("kind") or "absolute"] + scan(m)
            # A law passed over the veto keeps the governor's reasons (the owner's choice, 2026-11-22).
            if m and r["stage"] == 5:
                return [m["year"], m["signer"], S(m["text"]), " / ".join(r["nums"]), 1, "overridden"] + scan(m)
            for (ps, j) in sorted((k for k in hist[session][i] if isinstance(k[1], int) and k[0] < session), reverse=True):
                old = loaded[ps][0][j]
                if old["stage"] == 6 and old.get("vetoMemo"):
                    m = old["vetoMemo"]
                    return [m["year"], m["signer"], S(m["text"]), " / ".join(old["nums"]), 0, m.get("kind") or "absolute"] + scan(m)
            return 0

        rows = []
        # (The last build's, when every record's words are the same: similar_bills() is a few seconds a session.)
        sim_in = hashlib.sha256(json.dumps([file_hash(__file__)] + [[r["title"], (r.get("simText") or r["summary"])[:800], r["lawCode"],
                                             narrow_bill(r), bool(r.get("shell"))] for r in recs]).encode()).hexdigest()
        was = prev.get(session) or {}
        sims = was["sims"] if was.get("simIn") == sim_in else similar_bills(recs)
        pof, pin = part_of(recs, session)
        # Budget and omnibus bills (states/omnibus.py): flags & 32768.
        from states import omnibus as OM
        omni = OM.find(recs, STATE)
        steps = real_steps(session, recs, current)
        for i, r in enumerate(recs):
            flags = (r["local"] and 1) | (r["senDeleg"] and 2) | (r["budget"] and 4) | (r["asmDeleg"] and 8) | (r["passedS"] and 16) | (r["passedA"] and 32) | (["", "person", "org", "naming"].index(r["narrow"]) << 6 if r["narrow"] != "place" else 512) | (256 if r.get("shell") else 0) | (1024 if r.get("ballot") else 0) | (2048 if r.get("lapsed") else 0) | (4096 if r.get("passedAgain") else 0) | (8192 if r.get("differ") else 0) | (16384 if r.get("conf") else 0) | (32768 if i in omni else 0) | divided_vote(r)
            vers = [[v["p"], S(v["sponsor"]), v["cosp"], S(v["statusDesc"]), S(v["committee"]),
                     [[a[0].replace("-", ""), S(a[1])] for a in v["actions"]],
                     [S(n) for n in v["cosponsors"]] if session >= current else [], v.get("district") or 0,
                      max(0, (v.get("primes") or 1) - 1)] + ([S(v["link"])] if v.get("link") else []) + sponsor_extra(v, S)
                    for v in r["vers"]]
            h = sorted(hist[session][i].values(), key=lambda e: (e[0], e[1]))
            summ = r["summary"][:2500]
            # A summary that repeats the title is stored as the rest of it, marked with \x01.
            if summ.startswith(r["title"]) and summ != r["title"] and r["title"]:
                summ = "\x01" + summ[len(r["title"]):]
            rows.append([r["title"], summ, [S(x) for x in r["laws"]], [S(x) for x in r["comms"]],
                         r["topics"], flags, r["stage"], r["passedIn"] or "", (f'{r["chapter"]} and {r["chapter2"]}' if r.get("chapter2") else r["chapter"] or 0), r["veto"] or 0,
                         S(r["comm"]), r["last"].replace("-", ""), r["cosp"], "", r["lawCode"],
                         S(r["program"]), S(r["law"]), vers, max(session, int((r["first"] or str(session))[:4])), h,
                         [d.replace("-", "") for d in [r["first"] or ""] + r["keyDates"]],
                         # (And third, how many people sponsor it on either version: sponsor_total().)
                         bill_parties(r, party_of) + [sponsor_total(r, party_of)], enc_votes(r["votes"]),
                         [[S(a[0]), *a[1:]] for a in agenda_of(r)],
                         [(P.COUNTIES + ["?"]).index(c) for c in r["places"]], r["mainTopic"], sims[i], r["memo"], veto_note(i, r), pof.get(i, 0),
                         # The latest real step's day, when it isn't the last action's (the "Latest step" sort).
                         (steps[i] or "").replace("-", "") if (steps[i] or "") != (r["last"] or "") else 0,
                         # Its text replaced by the second house (Congress's "vehicle" bills: states/us/convert.py's
                         # rewrite_of()): [that house, the day, the earlier version in a few words]; a state's "gut and
                         # amend" (states/rewrites.py) adds the committee and the earlier version's official name, and
                         # Illinois's its official short title when the title shown is the new subject's.
                         [r["rewrite"][0], r["rewrite"][1].replace("-", ""), *r["rewrite"][2:6]] if r.get("rewrite") else 0,
                         # The bill not (yet) a law its history says it went into (states/part_of.py's into()): [its
                         # number, the day] ("Folded into HB148"; a law's is column 29).
                         pin.get(i, 0),
                         # Recordings of its past hearings: [[day, committee, address]] (videos_of(); a ROW_COLS column).
                         videos_of(r),
                         # Passed both houses in different versions, how different (states/differ_level.py, Congress's
                         # states/us/differ.py; 2026-12-05): [level, [parts added], [parts dropped], [more added, more
                         # dropped], [the amendments' own lines]]; in the list part, as the row says the level.
                         differ_how(r),
                         # Its sponsors' party, "D", "R", "B" or "" (sponsor_class(); a ROW_COLS column): the watchlist row's badge.
                         sponsor_class(r, class_party),
                         # Each version's sponsor's party letter, "DD" (sponsor_letters()): the line under the title.
                         sponsor_letters(r, class_party)])

        data = {
            "session": session,
            # An upcoming session's page works like the current one (watchlist, filters), marked as prefiled.
            "current": session >= current,
            "upcoming": session > current,
            "fetched": FETCHED_MARK if GITHUB else fetched,
            "topics": {k: v[0] for k, v in P.TOPICS.items()},
            "lawList": sorted(law_count.items()),
            "commList": sorted(comm_count.items()),
            "delegation": names,
            "sessions": [{"session": s, "url": urls.get(str(s)), **({"upcoming": True} if s > current else {})} for s in SESSIONS],
            # The 2027 session while it has no bills: its page shows the balance of power (next_page()).
            **({"emptyNext": nxt_} if GITHUB and (nxt_ := next_session.empty_session(STATE, P, SESSIONS, current)) else {}),
            "outcomes": {str(s): summary[s] for s in summary},
            # Light sessions (no page): their outcomes are above; "lacks" names what their source didn't have.
            **({"lightSessions": [{"session": s, "lacks": LIGHT_LACKS.get(s, [])} for s in sorted(LIGHT_LACKS)]} if LIGHT_LACKS else {}),
            "insights": insight_of.get(P.session_kind(session), insight) if insight_of and session < current else
                        # (By cycle, the deadline rules still read when past sessions of this one's kind ended.)
                        {**insight, "sessionTiming": [t for t in insight["timing"] if t["year"] % 2 == session % 2]} if CYCLE else insight,
            # Past pages don't carry co-sponsor names, so their network is worked out here.
            "network": session_network(session, [r for r in recs if not apart(r)]) if session < current else None,
            # Date of the last floor vote in either house this session.
            "sessionEnd": {y: d for y, d in SESSION_END.items() if session <= int(y) < session + span(session)},
            # The state's time zone, for meeting times in calendar files (tracker.html's icsFile()).
            "tz": P.TIMEZONE,
            "lastVote": max((d for r in recs if not r.get("xs") for i in (1, 2) for d in r["keyDates"][i].split(";")), default=""),
            # The last committee vote, or the next committee meeting on an agenda (watchrules.js: committees meeting
            # means the Legislature isn't out, whatever the floor).
            # (Committee reports' signatures, kind "R", aren't votes.)
            "lastComm": max([str(v[3])[:10] for r in recs if not r.get("xs") for v in r.get("votes") or [] if v[1] not in ("F", "R") and v[3]]
                            + [a[1][:10] for r in recs for a in agenda_of(r)], default="") if session == current else "",
            "strings": strings,
            # Stored column by column (all titles, then all summaries, ...), which compresses
            # about a fifth smaller than bill by bill; the page turns it back into rows.
            "cols": [list(c) for c in zip(*rows)] if rows else [],
            # Joined records (twins, same-as, companions) whose copies each passed only their own house, never both by one
            # bill (states/twins.py's stalled(), 2026-12-05): their indexes. Passed one house; the panel says why its
            # history shows both houses' passages. On the public site, in each one's shard (split_payload()).
            **({"stalledPairs": sp} if (sp := {str(i): r["stalledPair"] for i, r in enumerate(recs) if isinstance(r.get("stalledPair"), list)}) else {}),
            # A bill one house passed, reported out of a committee of the other since (states/roadfacts.py's
            # second_report()): the road's "Committee ✓" there, where its committee now reads as one that only schedules
            # floor votes (Washington's Rules: HB 2120 of 2025-26). [day, line]; in the shards.
            **({"secondReports": sr} if (sr := second_reports(recs)) else {}),
            # Houses that passed a bill with no committee of their own acting (states/roadfacts.py's committee_skips()):
            # {index: {house: why}}; the road's committee there is skipped, not ✓. In the shards (18th field).
            **({"commSkips": cs} if (cs := commitee_skips(recs)) else {}),
            "counties": P.COUNTIES,
            # The current governor, for telling whether an earlier veto was theirs.
            "governor": governors.in_office(P)[0],
            # Their full name, party and first day in office, and their page's folder (GOV_SLUG, public site only).
            **({"govPage": f"{GOV_SLUG}/"} if session == current and GITHUB else {}),
            **({"govNow": {"name": g[0], "party": g[1], "since": governors.in_office(P)[1], **gov_photo(g[0])}} if session == current and (g := governors.facts_governor(
                json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", "legislatures.json")))["states"].get(STATE)
                or {"governor": ["", ""]})) and g[0] else {}),
            # A governor-elect not yet in office: {"name": full name, "start": "YYYY-MM-DD"} (states/legislatures.json).
            **({"governorNext": {"name": nx[0], "start": nx[2]}} if (nx := governors.facts_next(
                json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", "legislatures.json")))["states"].get(STATE, {}))) else {}),
            # Current Senate and Assembly districts in each county, for "Where you live".
            "districtCounties": json.load(open(P.DISTRICTS_PATH)) if session == current and os.path.exists(P.DISTRICTS_PATH) else {},
            # States that find legislators by town: [[town, county, [[district, share of its people], ...]], ...].
            **({"towns": json.load(open(P.TOWNS_PATH))} if session == current and os.path.exists(getattr(P, "TOWNS_PATH", "")) else {}),
            # Each of those towns' counties, as indexes into "counties", in the same order (Atlanta: Fulton and DeKalb), for
            # "Hide bills about other places" (states/places.py's town_counties()).
            **({"townCounties": town_counties()} if session == current and STATE != "ny" and P.COUNTIES
               and os.path.exists(getattr(P, "TOWNS_PATH", "")) else {}),
            # Districts with names (Massachusetts): {"S": {"3": "1st Middlesex"}, "H": {...}}, keyed by the seat number.
            **({"districtNames": json.load(open(P.DISTRICT_NAMES_PATH))} if session == current and os.path.exists(getattr(P, "DISTRICT_NAMES_PATH", "")) else {}),
            **({"distMaps": dist_maps(session)} if session == current and dist_maps(session) else {}),
        }
        # Certified results of amendments and measures sent to the voters (ballot_results()), on any session's page.
        # (And what the records themselves say took an amendment off the ballot: r["offBallot"], ballot_of().)
        ballots = ballot_results(session)
        ballots = {**{r["vers"][0]["p"]: ballot_of(r, {}) for r in recs if r.get("offBallot")}, **ballots}
        if ballots:
            data["ballots"] = ballots
        # What happened to a law later: struck down, blocked, repealed (law_notes()), on any session's page.
        later = law_notes(session)
        if later:
            data["afterLaw"] = later
        # Each bill's official fiscal note, where the state publishes them (states/<st>/fiscal.py's notes(session):
        # {bill number: {"u": address, "by": who wrote it, "c": its headline or "", "v": which version, "t": a tip}};
        # 2026-12-03, notes/fiscal-notes-survey.md), on every session's page. Only an opened bill reads it: in its shard
        # with the money facts (moneyOf(b).fn, tracker.html's fiscalNote()); a past session's in its "more" file.
        fiscal_notes = {}
        if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", STATE, "fiscal.py")):
            fn = importlib.import_module(f"states.{STATE}.fiscal").notes(session)
            for i, r in enumerate(recs):
                f = next((fn[n] for n in r["nums"] if n in fn), None)
                if f:
                    fiscal_notes[str(i)] = f
            print(f"   fiscal notes: {len(fiscal_notes)} bills, {sum(1 for f in fiscal_notes.values() if f.get('c'))} with a headline",
                  file=sys.stderr)
        if session < current:
            # Current legislators, so a past session opened for one of them can show their profile card.
            data["peopleNow"] = people_now()
        if session == current:
            data["contacts"] = contacts_for(session, recs, names)
            # The money step's facts, where a state has them (states/<st>/money.py, 2026-11-30): New York's budget
            # calendar, California's suspense file (tracker.html's budgetStep(), suspenseStep(), aheadLine()).
            if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", STATE, "money.py")):
                mf = importlib.import_module(f"states.{STATE}.money").money_facts
                # (The finished sessions' records, for the measured rates: 2026-12-02, money_facts(..., past=).)
                kw = {"past": {s_: done[s_][0] for s_ in done if s_ < session}} if "past" in inspect.signature(mf).parameters else {}
                data["moneyFacts"] = mf(recs, session, **kw)
                # Rates measured on finished sessions (the early money line: tracker.html's moneyAhead()) go in the stats
                # part, which an opened bill's odds line reads.
                if "route" in data["moneyFacts"]:
                    data["moneyRoute"] = data["moneyFacts"].pop("route")
        for k, f in fiscal_notes.items():
            data.setdefault("moneyFacts", {}).setdefault("bills", {}).setdefault(k, {})["fn"] = f
        # What each amendment changed (states/<st>/version_diffs.py, New York since 2026-12-02, California since 2026-12-03):
        # a line per print in each bill's shard (a past page's "more" file), the details in the diff pieces
        # (split_payload()); public pages only (the Claude copies would carry every bill's details). The current session's
        # page and the one before it (2026-12-03, the owner: people still look up last session's bills when a new one
        # opens), and an upcoming one's.
        if session >= min([s_ for s_ in SESSIONS if s_ < current][-1:] or [current]) and GITHUB and os.path.exists(
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", STATE, "version_diffs.py")):
            vd = importlib.import_module(f"states.{STATE}.version_diffs").for_page(recs, session)
            if vd:
                data["versionDiffs"] = vd
            print(f"   version diffs: {len(vd)} bills", file=sys.stderr)
        if session == current:
            # Committees' own codes, by the name agendas give them ("House Judiciary": "HJUD"), where a state's testimony
            # form is addressed by one (Oregon, Virginia's House: the profile's testify.url(), tracker.html's testifyRow()).
            if hasattr(C, "testimony_codes"):
                data["commCodes"] = C.testimony_codes(session)
            # The law sections each bill changes, named and linked (states/<st>/law_refs.py, New York since 2026-12-03;
            # notes/statute-links.md): public pages only, the line in the shards and the rows in law pieces.
            if GITHUB and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "states", STATE, "law_refs.py")):
                lr = importlib.import_module(f"states.{STATE}.law_refs")
                data["lawRefs"], data["lawNames"] = lr.for_page(recs), lr.names()
                print(f"   law sections: {len(data['lawRefs'])} bills", file=sys.stderr)
            data["legislators"] = legislators(session)
            # Parties of sponsors who aren't among the legislators (members who left during the session: Texas's SB 10
            # names Schatzline and Creighton), for the sponsor list's party groups (tracker.html's sponsorGroups()).
            sat = {(L.get("house"), x) for L in data["legislators"] for x in (L.get("name"), L.get("apiName")) if x}
            gone = {f"{h}|{n}": q for (h, n), q in party_of.items() if (h, n) not in sat and q in ("D", "R")}
            if gone and data["legislators"]:
                data["pastParties"] = gone
            print(f"   sponsors not among the legislators, with a party: {len(gone)} (of {len(party_of)} names)", file=sys.stderr)
            # Seats the profile marks vacant (VACANT): "Find your legislators" says "Senate District 35: vacant".
            if getattr(P, "VACANT", None):
                data["vacant"] = [[k.split(":")[0], int(k.split(":")[1])] for k in P.VACANT if k.split(":")[1].isdigit()]
            # The governor's page (/<st>/governor/, tracker.html's renderGov()): their record in past sessions, and this
            # session's bills whose veto came with a message (indexes into the rows).
            data["govRecord"] = gov_record
            data["vetoMsgs"] = [i for i, r in enumerate(recs) if r.get("vetoMemo") and r["keyDates"][6]
                                and (r.get("vetoMemo") or {}).get("kind") in (None, "absolute")]
            # Legislators' numbers leave out Illinois's shell bills, like the statistics.
            real, real_done = [r for r in recs if not apart(r)], without_shells(done, {s: {} for s in done})[0]
            # (The session before's sponsors: members who sat then weren't seated mid-session. Congress's contacts give
            # the day each member took a seat after the session began, "joined".)
            prior = max((s for s in done if s < session), default=None)
            cpath = os.path.join(P.DATA, f"contacts_{session}.json")
            joined = json.load(open(cpath)).get("joined") if os.path.exists(cpath) else None
            data["profiles"], data["peers"] = profiles(session, real, data["legislators"], party_of,
                                                       [r for r in done[prior][0] if not apart(r)] if prior else None, joined)
            data["networkSince"] = network_since(real_done, data["legislators"])
            # Without legislators the site would lose every legislator page and contact; stop
            # so yesterday's site stays up rather than publishing a broken one.
            # (A state without legislators yet, with no contacts file at all, builds without them.)
            if GITHUB and not data["legislators"] and os.path.exists(os.path.join(P.DATA, f"contacts_{session}.json")):
                raise SystemExit("No legislators in the contacts file; not building")
            for seat, rows in person_history(real_done, current, data["legislators"]).items():
                if seat in data["profiles"]:
                    data["profiles"][seat]["history"] = rows
        # An earlier session (no member list): each sponsor's district, as the records give it ({"house:name": district}),
        # so "Your legislators in 2023–24" can name who held the visitor's districts then (tracker.html's myReps();
        # 2026-12-13, the owner). Only where the records carry the sponsor's district (New York's do).
        elif GITHUB:
            seats = {f'{v["p"][0]}:{v["sponsor"]}': v["district"] for r in recs for v in r["vers"] if v.get("sponsor") and isinstance(v.get("district"), int)}
            if seats:
                data["sponsorDistricts"] = seats
        # What each bill does, in the legislature's own words (states/<code>/texts.py), kept apart from the
        # bill data and loaded when someone opens a bill.
        texts = bill_texts(session, recs)
        data["hasText"] = bool(texts)
        stages = Counter(r["stage"] for r in recs)
        reintro = sum(1 for i in range(len(recs)) if any(k[0] < session for k in hist[session][i]))
        core = {"n": len(recs), "fetched": fetched0,
                "report": [f"{session}: {len(recs)} bills, {reintro} with earlier versions, {sum(1 for r in recs if not r['topics'])} untagged",
                           f"   stages: {({STAGE_LABEL[k]: stages[k] for k in sorted(stages)})} delegation: {names}"]}
        if GITHUB:
            # In parts and shards (split_payload()), under names that change with their contents (data/v/), so they can
            # be cached for good; a rebuild replaces the state's whole folder, so old ones don't pile up. Which of the
            # profile's settings read a bill's history (hooks) changes what the shards hold: a data bundle made with
            # other hooks isn't used (data_bundle()).
            hooks = profile_hooks()
            core["hooks"] = hooks
            # (The issues each bill is on, for its shard: issue_ids(); the same inputs write_issues() reads.)
            core["issues"] = issue_inputs(session, recs, texts, {**other_party, **party_of})
            data["issueIds"] = issue_ids(session, core["issues"])
            if data["issueIds"]:
                data["issueNames"] = issue_names()
            core["simIn"], core["sims"] = sim_in, sims
            # (The last build's files, when the data and hooks are the same: often so on a new day.)
            core["splitIn"] = hashlib.sha256(json.dumps([file_hash(__file__), data, hooks, session >= current], separators=(",", ":"),
                                                        ensure_ascii=False).encode("utf-8")).hexdigest()
            if was.get("splitIn") == core["splitIn"] and was.get("files"):
                for k in ("files", "parts", "shards", "bundle"):
                    core[k] = was[k]
            else:
                lst, parts_, shards_ = split_payload(data, session >= current, hooks)
                dump = lambda part_: json.dumps(part_, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
                core["files"] = {"list": dump(lst), **{kind: dump(part_) for kind, part_ in parts_.items()},
                                 **{f"s{k}": dump(part_) for k, part_ in enumerate(shards_)}}
                core["parts"], core["shards"], core["bundle"] = list(parts_), len(shards_), lst.get("bundle") or []
            core["legislators"] = data.get("legislators", [])
            # What each bill does, in pieces of 500 bill numbers (data/<session>-text/A10.json holds A5000-A5499), so
            # opening a bill loads only its piece; named in the page so it asks only for those (a range of numbers with
            # no summaries has no piece: Missouri's House bills).
            core["texts"] = defaultdict(dict)
            # (A large bill's every section, hundreds of lines (NDAAs: over a thousand), is its own file,
            # data/<session>-text/secs/HR2670.json, fetched when its fold opens; the piece keeps the count: a defense bill
            # added 55 KB gzipped to the piece every bill numbered near it loads.)
            core["secs"] = {}
            for k, v in texts.items():
                if len(v) > 6 and isinstance(v[6], dict) and v[6].get("secs"):
                    core["secs"][k] = v[6]["secs"]
                    v = v[:6] + [{**{x: y for x, y in v[6].items() if x != "secs"}, "n": len(v[6]["secs"])}]
                core["texts"][f"{k[0]}{int(re.sub(r'[^0-9]', '', k) or 0) // 500}"][k] = v
            core["texts"] = dict(core["texts"])
            core["text_names"] = sorted({f"{k[0]}{int(re.sub(r'[^0-9]', '', k) or 0) // 500}" for k in texts}) if texts else []
            # The session's facts the watchlist's deadline rules read (lists_pages/watchrules.js), for /your-bills/:
            # {c: current, u: upcoming, e: scheduled last days by year, v: the last floor vote, t: past sessions' last votes}
            # (and "s", the profile's file: finish()).
            # ("z": the state's time zone, for /your-bills/'s calendar file: lists_pages/watchrules.js's CalFile.)
            core["facts"] = {"c": session >= current, "u": session > current, "e": data.get("sessionEnd") or {}, "z": P.TIMEZONE,
                             "v": data.get("lastVote") or "", "m": data.get("lastComm") or "", "t": [t["lastVote"] for t in (data.get("insights") or {}).get("sessionTiming", (data.get("insights") or {}).get("timing")) or [] if t.get("lastVote")]}
            core["labels"] = label_inputs(session, recs, hist[session])
            # (The closed rows' odds, the current session's: the statistics its page's "Next:" block reads, and the
            # committees whose bills go into omnibus bills, where only the page can say it; lists_pages/billlabels.js.)
            ins = data.get("insights") or {}
            omni_ = (ins.get("omnibus") or {})
            core["oddsIn"] = {"odds": {"steps": ins.get("steps"), "odds": {k: v for k, v in (ins.get("odds") or {}).items() if k in ("all|g", "all|n")},
                                       "waiting": ins.get("waiting"), **({"oddsSplit": ins["oddsSplit"]} if ins.get("oddsSplit") else {})},
                              "omni": sorted(set(omni_.get("comms") or {}) | set(omni_.get("stuck") or {}))} \
                if session == current and ins.get("steps") else None

            # (Its newest version filed again, refiled_links(): Your bills' and the shared lists' "Filed again as ...".
            # Until 2026-12-07 any later version, "Back in"; a law or a bill carried over has none now.)
            def later_of(i):
                k = REFILED.get((session, i))
                if not k:
                    return None
                who = REFILED_BY.get((session, i))
                return [k[0], re.sub(r"(?<=\d)[A-Z]$", "", loaded[k[0]][0][k[1]]["nums"][0])] + ([who] if who else [])
            if session >= current:
                core["refiled"] = refiled_inputs(session, loaded, current)
            core["status"] = status_inputs(session, recs, agenda_of, later_of, texts, follow_targets(session, recs) if session >= current else None,
                                           class_party)
        else:
            # (The name each legislator goes by in the bill data, as on the public site: api_names(), the one copy.)
            if data.get("legislators"):
                data["legislators"] = api_names(data["legislators"], data["cols"], data["strings"])
            core["payload"] = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/")
            core["tpayload"] = json.dumps(texts, separators=(",", ":"), ensure_ascii=False).replace("</", "<\\/") if texts else ""
        cores[session] = core
    return {"cores": cores, "compare": compare_out, "light": light_issues, "dropped": dropped}


# The data's "fetched" in the list part until finish() writes it in (the last download's time, which changes every run).
FETCHED_MARK = "\0fetched\0"


_PROFILE_SETTINGS = None


def profile_settings():
    """The state's profile.js settings the build reads (lists_pages/profilefacts.js: the profile run in Node, as its page
    runs it, not read with regular expressions): {hooks, passedBothText, heldLabel, oddsExits, ...}."""
    global _PROFILE_SETTINGS
    if _PROFILE_SETTINGS is None:
        import subprocess
        run = subprocess.run(["node", os.path.join(HERE, "lists_pages", "profilefacts.js"), os.path.join(os.path.dirname(P.__file__), "profile.js")],
                             capture_output=True, text=True)
        if run.returncode:
            raise SystemExit(f"lists_pages/profilefacts.js failed: {run.stderr[-2000:]}")
        _PROFILE_SETTINGS = json.loads(run.stdout)
    return _PROFILE_SETTINGS


def profile_hooks():
    """Which of the state's settings read a bill's history to word how far it got (split_payload()'s hooks)."""
    return dict(profile_settings()["hooks"])


def today_here():
    from datetime import date
    return os.environ.get("BUILD_TODAY") or date.today().isoformat()  # (BUILD_TODAY: a test of the next day's build)


# What compute() works out from the data is kept between builds (BUILD_CACHE/<state>/bundle.pickle.gz), keyed by
# everything it reads: the state's data files and the build's Python code (state_hash.data_files()), the address the
# site is built for and today's date (the converters and the statistics read it). A build whose key matches (a change to
# the page's code: tracker.html, lists_pages/, the state's profile.js, how.html or weighin.html) reuses it and only
# writes the pages and what depends on the page's code (bill_labels(), the issues and status files). BUILD_CACHE=off
# turns it off.
def bundle_key():
    import state_hash
    h = hashlib.sha256()
    h.update(json.dumps([today_here(), STATE, ONLY, os.environ.get("SITE_URL", ""), os.environ.get("SITE_BASE", ""),
                         os.environ.get("LAUNCHED", "0"), CURRENT, bool(GITHUB),
                         os.environ.get(f"{STATE.upper()}_SOURCE", "")]).encode())  # (ME_SOURCE: a test build from another source)
    state_hash.digest(h, state_hash.data_files(STATE))
    return h.hexdigest()


def data_bundle(key):
    """(The kept bundle if it's for this key and the profile's hooks, else None; the kept one's cores whatever its key.)"""
    import pickle
    try:
        with gzip.open(os.path.join(CACHE_DIR, "bundle.pickle.gz"), "rb") as f:
            saved = pickle.load(f)
        cores = saved["bundle"]["cores"]
    except (OSError, EOFError, ValueError, KeyError, TypeError, pickle.UnpicklingError, AttributeError, ImportError):
        return None, {}
    hooks = profile_hooks()
    if saved.get("key") != key or any(core.get("hooks") != hooks for core in cores.values()):
        return None, cores
    return saved["bundle"], cores


def save_data_bundle(key, bundle):
    import pickle
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        tmp = os.path.join(CACHE_DIR, f"bundle.pickle.gz.{os.getpid()}")
        with gzip.open(tmp, "wb", compresslevel=1) as f:
            pickle.dump({"key": key, "bundle": bundle}, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, os.path.join(CACHE_DIR, "bundle.pickle.gz"))
    except OSError as e:
        print(f"   (data bundle not saved: {e})")


def main():
    use_cache = bool(GITHUB and CACHE_DIR)
    key = bundle_key() if use_cache else None
    bundle, prev = data_bundle(key) if use_cache else (None, {})
    if bundle:
        print("data unchanged: pages only (the data from the last build)")
        drop_sessions(bundle.get("dropped") or [])
    else:
        bundle = compute(prev)
        if use_cache:
            save_data_bundle(key, bundle)
    # (After compute(): a new session with no bills yet is left out, and the current session is worked out again.)
    current = CURRENT
    urls = json.load(open(URLS_FILE)) if os.path.exists(URLS_FILE) else {}
    if GITHUB:
        urls = {str(s): ("./" if s == current else f"{s}.html") for s in SESSIONS}
    if GITHUB:
        os.makedirs(os.path.join(GITHUB, "data"), exist_ok=True)
        save_compare(bundle["compare"])
    for session in ONLY:
        finish(session, bundle["cores"][session], current, urls)
    if GITHUB:
        write_light_issues(bundle.get("light") or {}, current)


def finish(session, core, current, urls):
    """A session's files from its core (compute()): the data files, and the pages."""
    fetched = max(core["fetched"] or "", last_checked() or "") if session == current else core["fetched"]
    if GITHUB:
        # On GitHub Pages the data is a separate file the page fetches, so the
        # per-legislator pages can share it.
        os.makedirs(os.path.join(GITHUB, "data"), exist_ok=True)
        # Tab and home-screen icons, at the site's root.
        for name in os.listdir(os.path.join(HERE, "static")):
            with open(os.path.join(HERE, "static", name), "rb") as src, open(os.path.join(GITHUB, name), "wb") as dst:
                dst.write(src.read())
        # Heavy legislators' photos' small copies (photos.py), at /assets/photos/ (build_site.sh moves assets/ up).
        for name, path in photos.small_copies(P.DATA).items():
            dst = os.path.join(GITHUB, "assets", "photos", name)
            if not os.path.exists(dst):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(path, "rb") as a, open(dst, "wb") as b:
                    b.write(a.read())
        texts_ = {**core["files"], "list": core["files"]["list"].replace(json.dumps(FETCHED_MARK), json.dumps(fetched, ensure_ascii=False), 1)}
        names_ = {kind: hashed_name(session, kind, text) for kind, text in texts_.items()}
        os.makedirs(os.path.join(GITHUB, "data", "v"), exist_ok=True)
        for kind, text in texts_.items():
            with open(os.path.join(GITHUB, "data", "v", names_[kind]), "wb") as f:
                f.write(gz_part(text))
        # The page's data tag, from a page in the state's folder (prefix "") or one level down ("../"): the list
        # part's address, and the other files' hashes (<session>.<hash>.<kind>.json.gz in data-v: tracker.html's
        # partUrl()); and a preload hint, so the list part starts downloading while the page's script is read.
        hash_of = lambda kind: names_[kind].split(".")[1]
        part_list = " ".join(f"{kind}:{hash_of(kind)}" for kind in core["parts"])
        shard_list = " ".join(hash_of(f"s{k}") for k in range(core["shards"]))
        bundle = " ".join(core["bundle"])
        text_names = core["text_names"]
        def data_tag(prefix, base=""):
            return (f'<script type="application/json" id="bill-data" data-src="{prefix}data/v/{names_["list"]}" '
                    f'data-v="{prefix}data/v/" data-session="{session}" data-parts="{part_list}" data-shards="{shard_list}" data-bundle="{bundle}" '
                    f'data-texts="{prefix}data/{session}-text/" data-text-parts="{" ".join(text_names)}"'
                    f'{base} data-root="{P.SITE_URL}"></script>')
        def preload(prefix):
            return f'<link rel="preload" href="{prefix}data/v/{names_["list"]}" as="fetch" crossorigin="anonymous">\n'
        if core["texts"]:
            os.makedirs(os.path.join(GITHUB, "data", f"{session}-text"), exist_ok=True)
            for name, part in core["texts"].items():
                with open(os.path.join(GITHUB, "data", f"{session}-text", f"{name}.json"), "w", encoding="utf-8") as f:
                    json.dump(part, f, separators=(",", ":"), ensure_ascii=False)
            if core.get("secs"):
                os.makedirs(os.path.join(GITHUB, "data", f"{session}-text", "secs"), exist_ok=True)
                for k, secs in core["secs"].items():
                    with open(os.path.join(GITHUB, "data", f"{session}-text", "secs", f"{k}.json"), "w", encoding="utf-8") as f:
                        json.dump(secs, f, separators=(",", ":"), ensure_ascii=False)
        # The state's profile (its STATE object) as its own file, data/v/profile.<hash>.js, so /your-bills/ loads only
        # the starred states' rules; its hash is the facts' "s".
        prof_js = state_profile_js(P)
        prof_hash = hashlib.sha256(prof_js.encode("utf-8")).hexdigest()[:12]
        with open(os.path.join(GITHUB, "data", "v", f"profile.{prof_hash}.js"), "w", encoding="utf-8") as f:
            f.write(prof_js)
        facts = {"s": prof_hash, **core["facts"]}
        # Each bill's status words, as its state's page words them (lists_pages/billfacts.js, run in Node), for the
        # views that show it without the page.
        labels = bill_labels(session, core["labels"], prof_js, facts, core.get("oddsIn"))
        write_issues(session, core["issues"], urls.get(str(session)) or "./", current, labels)
        write_status(session, core["status"], urls.get(str(session)) or "./", session >= current, facts, labels, current,
                     core.get("legislators") if session == current else next_legs(session, current) if session > current else None)
        # (Each sitting member's bills in a live session, for following a legislator: write_members().)
        if session >= current:
            write_members(session, core["status"], core.get("legislators") or [])
        # (Who holds each district, for "Your legislators" on Your bills: write_seats().)
        if session == current:
            write_seats(session, core.get("legislators") or [])
        # (An earlier session too, for the weeks after it ended: its bills that died with it, billlabels.js's endOn.)
        write_moves(session, core["status"], urls.get(str(session)) or "./", labels, keep=session >= current)
        if session >= current:
            write_refiled(session, core.get("refiled") or {})
    # The template is written with New York's names (title, header and the script that updates them).
    template = open(TEMPLATE).read().replace("Albany Bill Tracker", P.SITE_NAME).replace("New York State Legislature", P.LEGISLATURE)
    template = template.replace("How a bill becomes law in New York", f"How a bill becomes law in {getattr(P, 'STATE_NAME_IN', P.STATE_NAME)}")
    # (A state's own word for its legislators: the District's "Councilmembers", P.REPS_WORD and STATE.repsWord.)
    template = template.replace(">Find your legislators<", f">Find your {getattr(P, 'REPS_WORD', 'legislators')}<")
    # A state's own explanation (states/<code>/how.html) replaces New York's sections of the How tab.
    how = os.path.join(os.path.dirname(P.__file__), "how.html")
    if os.path.exists(how):
        start = template.index('    <div class="howsec" id="howSteps">')
        end = template.index('  </section>', start)
        text = open(how).read()
        # (A state whose sources depend on a setting rewrites its own text: Alabama's LegiScan fallback, P.how_html().)
        if hasattr(P, "how_html"):
            text = P.how_html(text)
        template = template[:start] + text + template[end:]
    template = how_rules(template)
    # Where the legislators' photos come from, when photos.py found some (one shared sentence, at the end of "About this
    # data"'s notes: the second-to-last </div> of the section).
    if (photos.load(P.DATA) or photos.incoming(P.DATA)) and 'id="howData"' in template:
        commons = (" Some are from <a href=\"https://commons.wikimedia.org/\" target=\"_blank\" rel=\"noopener\">Wikimedia "
                   "Commons</a>, through Wikidata, under their authors' licenses (named on each photo)."
                   if photos.uses_commons(P.DATA) else "")
        credit = ("<p>Photos of members are the Government Publishing Office's, from the unitedstates/images project."
                  + commons + "</p>"
                  if STATE == "us" else
                  # (A place whose photos are all its own says so: New York City's, P.PHOTO_CREDIT.)
                  f"<p>{P.PHOTO_CREDIT}{commons}</p>" if hasattr(P, "PHOTO_CREDIT") else
                  "<p>Legislators' photos the Legislature's own files don't include come from Open States' people "
                  "data, which takes most of them from the Legislature's website"
                  + (", and some from Ballotpedia" if photos.uses_ballotpedia(P.DATA) else "") + "." + commons + "</p>")
        at = template.index('id="howData"')
        sec_end = template.index("</section>", at)
        last = template.rfind("</div>", at, sec_end)
        notes_end = template.rfind("</div>", at, last)
        if notes_end > at:
            template = template[:notes_end] + credit + "\n    " + template[notes_end:]
    # And the governor's (the President's) photo: its author and license, from Wikimedia Commons.
    gov_name = governors.facts_governor(json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"].get(STATE)
                                        or {"governor": ["", ""]})[0]
    if gov_photo(gov_name) and 'id="howData"' in template:
        p = GOV_PHOTOS[gov_name]
        # (A mayor's place says so: DC's and New York City's "executive" in legislatures.json.)
        exe = (json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"].get(STATE) or {}).get("executive")
        who = "The President" if STATE == "us" else f"The {exe}" if exe else "The governor"
        by = "" if p.get("license", "").lower() in ("public domain", "cc0") else p.get("author", "")
        credit = (f"<p>{who}'s photo is from <a href=\"{html_escape(p.get('page') or 'https://commons.wikimedia.org/')}\" "
                  f"target=\"_blank\" rel=\"noopener\">Wikimedia Commons</a>"
                  + (f", by {html_escape(by)}" if by else "") + (f" ({html_escape(p['license'])})" if p.get("license") else "") + ".</p>")
        at = template.index('id="howData"')
        sec_end = template.index("</section>", at)
        last = template.rfind("</div>", at, sec_end)
        notes_end = template.rfind("</div>", at, last)
        if notes_end > at:
            template = template[:notes_end] + credit + "\n    " + template[notes_end:]
    # And its own Weigh in text (states/<code>/weighin.html): how to weigh in, the governor's office and
    # who decides at each stage.
    weighin = os.path.join(os.path.dirname(P.__file__), "weighin.html")
    if os.path.exists(weighin):
        start = template.index('    <div class="act-sec">\n      <h2>Residents, organizations and local governments</h2>')
        end = template.index('  </section>', start)
        template = template[:start] + open(weighin).read() + template[end:]
    # The state's page settings and rules, read by the main script as STATE.
    state_js = state_profile_js(P)
    # The watchlist's deadline rules (lists_pages/watchrules.js, shared with /your-bills/), just before it.
    rules_js = open(os.path.join(HERE, "lists_pages", "watchrules.js")).read()
    # The status words and what a bill's history says (lists_pages/billfacts.js, which the build runs too, for the
    # other pages), and the watchlist's rows and groups (lists_pages/watchrows.js and rows.css, shared with /your-bills/).
    rules_js += "\n" + open(os.path.join(HERE, "lists_pages", "billfacts.js")).read()
    rules_js += "\n" + open(os.path.join(HERE, "lists_pages", "watchrows.js")).read()
    # (Following a legislator: the Follow button on a member's page, the same follows as Your bills' Legislators.)
    rules_js += "\n" + open(os.path.join(HERE, "lists_pages", "memberfollow.js")).read()
    # (Where the visitor lives, site-wide: the districts of an address looked up once, for every session's maps.)
    rules_js += "\n" + open(os.path.join(HERE, "lists_pages", "home.js")).read()
    assert "/*rows.css*/" in template, "tracker.html's styles lost the /*rows.css*/ marker"
    template = template.replace("/*rows.css*/", open(os.path.join(HERE, "lists_pages", "rows.css")).read(), 1)
    # The odds chart's styles (lists_pages/sankey.css, shared with /compare/, as its drawing, sankey.js, is).
    assert "/*sankey.css*/\n" in template, "tracker.html's styles lost the /*sankey.css*/ marker"
    template = template.replace("/*sankey.css*/\n", open(os.path.join(HERE, "lists_pages", "sankey.css")).read(), 1)
    # The odds chart (lists_pages/sankey.js, shared with /compare/).
    sankey_js = open(os.path.join(HERE, "lists_pages", "sankey.js")).read()
    template = template.replace('<script id="state-profile"></script>', f'<script id="watch-rules">\n{rules_js}</script>\n<script id="sankey">\n{sankey_js}</script>\n<script id="state-profile">\n{state_js}</script>', 1)
    if session != current:
        template = template.replace(f"<title>{P.SITE_NAME}</title>",
                                    f"<title>{P.SITE_NAME} {P.session_label(session)}</title>", 1)
    # The header line is written in now, matching what the page sets, so it doesn't change length
    # (and push the title down) when the data arrives.
    def fmt_updated(f):
        """"2026-11-20 09:21" -> "Nov 20, 9:21 a.m." (tracker.html's fmtUpdated())."""
        m = re.match(r"(\d{4})-(\d\d)-(\d\d)(?:[ T](\d\d):(\d\d))?", f or "")
        if not m:
            return f or ""
        mon = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(m.group(2)) - 1]
        hh = m.group(4)
        return f"{mon} {int(m.group(3))}" + (f", {int(hh) % 12 or 12}:{m.group(5)} {'a.m.' if int(hh) < 12 else 'p.m.'}" if hh else "")
    label = f"{P.LEGISLATURE} · {P.session_label(session)} session" + (
        f" · updated {fmt_updated(fetched)}" if session == current else f" · prefiled bills · updated {fmt_updated(fetched)}" if session > current else " (final)")
    template = template.replace(f'id="sessionLabel">{P.LEGISLATURE}<', f'id="sessionLabel">{html_escape(label)}<', 1)
    # Party control now (balance.py), on the current session's page only: written in, so nothing moves on load.
    if session == current:
        import balance
        lower = getattr(P, "LOWER_NAME", "Assembly")
        # (Each house's name and the governor's open a list under the header: tracker.html's openLegs().)
        power = balance.summary_html(STATE, lower, buttons=True)
        if power:
            # ("veto-proof" explains itself on hover, focus or a tap: the sentence on what the balance means, 2026-11-28,
            # the owner: no ⓘ. tracker.html's .term.)
            why = html_escape(balance.meaning(STATE, lower))
            if why:
                power = re.sub(r'<span class="bp-vp" title="[^"]*">', f'<span class="bp-vp term" role="button" tabindex="0" data-tip="{why}" aria-description="{why}">', power)
            template = template.replace('<p class="power" id="power"></p>',
                                        f'<p class="power" id="power">{power}<span class="bp-why">{why}</span></p>', 1)
    elif session > current and session == P.session_of(next_session.YEAR):
        # A page of prefiled bills: the balance of power when its session opens (2026-12-10).
        power = next_session.power_line(STATE, getattr(P, "LOWER_NAME", "Assembly"))
        template = template.replace('<p class="power" id="power"></p>', f'<p class="power" id="power">{power}</p>', 1)
    # The frame shown while the data loads: the tabs this page will have, and how many bills are coming.
    template = frame_tabs(template, "past" if session < current else "upcoming" if session > current else "")
    template = template.replace('id="frameLoad">Loading bills…<', f'id="frameLoad">Loading {core["n"]:,} bills…<', 1)
    # And the session buttons beside the title (renderSessions() draws the same), so the title's block is already
    # as tall as it will be. (A legislator's page moves them into their card: not there.)
    latest = max(s for s in SESSIONS if s <= current)

    empty_next = next_session.empty_session(STATE, P, SESSIONS, current) if GITHUB else None

    def sessions_nav(base, here=session):
        # (On a phone, one menu instead of the buttons: tracker.html's sessionMenu().)
        out, opts = [], []
        for s in SESSIONS:
            label = html_escape(f"{P.session_label(s)}{' (current)' if s == latest else ' (prefiled)' if s > latest else ''}")
            url = urls.get(str(s))
            if s == here:
                out.append(f'<span class="here" aria-current="page">{label}</span>')
                opts.append(f'<option value="" selected>{label}</option>')
            elif not url:
                out.append(f'<span class="off">{label}</span>')
                opts.append(f'<option value="" disabled>{label}</option>')
            elif re.match(r"https?:", url):
                out.append(f'<a href="{html_escape(url)}" target="_blank" rel="noopener">{label}</a>')
                opts.append(f'<option value="{html_escape(url)}" data-ext>{label}</option>')
            else:
                out.append(f'<a href="{html_escape(base + url)}">{label}</a>')
                opts.append(f'<option value="{html_escape(base + url)}">{label}</option>')
        if empty_next and here == empty_next:
            out.append(f'<span class="here" aria-current="page">{html_escape(P.session_label(empty_next))}</span>')
            opts.append(f'<option value="" selected>{html_escape(P.session_label(empty_next))}</option>')
        elif empty_next:
            out.append(f'<a href="{base}{empty_next}.html">{html_escape(P.session_label(empty_next))}</a>')
            opts.append(f'<option value="{base}{empty_next}.html">{html_escape(P.session_label(empty_next))}</option>')
        menu = f'<select class="sessmenu" aria-label="Session">{"".join(opts)}</select>' if len(opts) > 1 else ""
        # (More than four: the last three as buttons, the older ones in an "Earlier" menu before them, 2026-12-15, the
        # owner: New York's six wrapped onto two lines. tracker.html's foldSessions() does the same.)
        if len(out) > 4:
            old = opts[:-3]
            here_old = any(" selected>" in o for o in old)
            out = [f'<select class="sessmenu sessold{" here" if here_old else ""}" aria-label="Earlier sessions">'
                   + ("" if here_old else '<option value="" selected disabled>Earlier</option>') + "".join(old) + "</select>"] + out[-3:]
        return "".join(out) + menu
    nav_marker = '<nav class="sessions" id="sessions" aria-label="Legislative sessions"></nav>'
    with_nav = lambda page, base="": page.replace(nav_marker, nav_marker.replace("></nav>", f">{sessions_nav(base)}</nav>"), 1)
    person_template = template
    if empty_next and session == current:
        next_page(empty_next, current, template.replace(nav_marker, nav_marker.replace("></nav>", f">{sessions_nav('', empty_next)}</nav>"), 1))
    template = with_nav(template)
    marker = '<script type="application/json" id="bill-data"></script>'
    assert marker in template, "template is missing the data marker"
    # The Claude copies carry the data gzipped and base64-encoded (about a third the size), unpacked in the
    # browser; GitHub Pages pages load the shared JSON file instead, which the server compresses anyway.
    if not GITHUB:
        packed = base64.b64encode(gzip.compress(core["payload"].encode("utf-8"), 9, mtime=0)).decode("ascii")
        html = template.replace(marker, f'<script type="application/octet-stream" id="bill-data" data-enc="gzip64">{packed}</script>')
        if core["tpayload"]:
            tpacked = base64.b64encode(gzip.compress(core["tpayload"].encode("utf-8"), 9, mtime=0)).decode("ascii")
            html = html.replace(f'data-enc="gzip64">{packed}</script>',
                                f'data-enc="gzip64">{packed}</script>\n<script type="application/octet-stream" id="bill-text" data-enc="gzip64">{tpacked}</script>', 1)
    if GITHUB:
        out = os.path.join(GITHUB, "index.html" if session == current else f"{session}.html")
        if session == current:
            meta = page_meta(f"{state_words()} · State Bill Tracker",
                             f"Follow bills in the {P.LEGISLATURE}: where each one is, who sponsored it, who decides next, and what to ask them. Free and nonpartisan.")
        else:
            meta = page_meta(f"{state_words()}, {P.session_label(session)} · State Bill Tracker",
                             (f"Bills prefiled so far for the {P.LEGISLATURE}'s {P.session_label(session)} session." if session > current
                              else f"Every bill in the {P.LEGISLATURE}'s {P.session_label(session)} session, where it ended up and who sponsored it, with the session's statistics."),
                             f"{session}.html")
        html = github_page(template.replace(marker, data_tag("")), preload("") + meta)
        # (The latest bills where it says "Loading N bills…": latest_bills(), 2026-12-24.)
        latest_html = latest_bills(core, session, current, labels=locals().get("labels"))
        if latest_html:
            m = re.search(r'(<div class="frameload" id="frameLoad">[^<]*)</div>', html)
            if m:
                html = html.replace(m.group(0), m.group(1) + latest_html + "</div>", 1)
        if session == current:
            # (On a legislator's or the governor's page the person's name is the page's h1, tracker.html's renderPerson():
            # the site's name in the header is a div styled the same, 2026-11-28.)
            person_template = person_template.replace('<h1><a id="homeLink"', '<div class="h1"><a id="homeLink"', 1)
            i = person_template.find('<div class="h1"><a id="homeLink"')
            j = person_template.find("</h1>", i)
            if i >= 0 and j >= 0:
                person_template = person_template[:j] + "</div>" + person_template[j + 5:]
            # The pages at /<slug>/ (members, shared last names, moved addresses, former members) aren't files: they go into
            # data/people.json, and the site's Pages Function puts each together at its address, the same page byte for
            # byte (person_pages.py, lists_pages/bill_worker.js's personPage(); 2026-12-09, Cloudflare's 20,000 files).
            # members: {slug: (who, id)}, whole: {slug: html}; a later page at the same address replaces an earlier one,
            # as the files did. A folder the build writes itself (governor/, watchlist/) keeps its file.
            import person_pages
            person_template = person_template.replace('<a id="siteLegs" href="legislators/"', '<a id="siteLegs" href="../legislators/"', 1)
            person_template = person_template.replace('<a id="siteHow" href="how/"', '<a id="siteHow" href="../how/"', 1)
            person_template = person_template.replace('<a id="siteBills" href="bills/"', '<a id="siteBills" href="../bills/"', 1)
            person_base = frame_tabs(person_template, "person").replace(marker, data_tag("../", ' data-base="../"'))
            # (The words about them where the page says "Loading": person_words().)
            opened = re.search(r'<div class="frameload" id="frameLoad">[^<]*</div>', person_base)
            assert opened, "template is missing the loading frame"
            person_base = person_base.replace(opened.group(0), '<div class="frameload" id="frameLoad"><article class="pw">' + person_pages.STANDIN["b"] + "</article></div>", 1)
            about = {"by_member": bills_by_member(core["status"], core["legislators"])} if core.get("status") else None
            n_legs = len(core["legislators"])
            words = {leg["slug"]: person_words(leg, about, core["legislators"], session, 5 if n_legs <= 260 else 3) for leg in core["legislators"]}
            places = {leg["slug"]: leg["places"] for leg in core["legislators"] if leg.get("places")}
            def person_page(who, id_, slug):
                preset = json.dumps({"who": id_}).replace('"', "&quot;")
                page = person_base.replace(f"<title>{P.SITE_NAME}</title>",
                                           f'<title>{who} · {P.SITE_NAME}</title>\n<meta name="abt-preset" content="{preset}">', 1)
                page = page.replace(person_pages.STANDIN["b"], person_pages.STANDIN["b"] if slug == person_pages.STANDIN["s"] else words.get(slug, ""), 1)
                # (Where they represent, after it: "Represents Ithaca, Cortland and Dryden, in Tompkins and Cortland
                # counties." A gap of its own in people.json, person_pages.STANDIN["p"].)
                where = person_pages.STANDIN["p"] if slug == person_pages.STANDIN["s"] else (" " + places[slug] if places.get(slug) else "")
                return github_page(page, preload("../") + person_ld(who, slug) + page_meta(f'{who} · {state_words()} · State Bill Tracker',
                                                                    f'{who} in the {P.LEGISLATURE}: bills, committees and how to get in touch.{where}',
                                                                    f'{slug}/'))
            members, whole = {}, {}
            def put(slug, html):
                if os.path.isdir(os.path.join(GITHUB, slug)):
                    with open(os.path.join(GITHUB, slug, "index.html"), "w") as f:
                        f.write(html)
                    return
                members.pop(slug, None)
                whole[slug] = html
            taken = lambda slug: slug in members or slug in whole or os.path.exists(os.path.join(GITHUB, slug))
            for leg in core["legislators"]:
                whole.pop(leg["slug"], None)
                members[leg["slug"]] = (f'{leg["title"]} {leg["name"]}', leg["id"])
            # /governor/ (Congress: /president/): the same page, opened to the governor's record (tracker.html's renderGov()).
            if any(leg["slug"] == GOV_SLUG for leg in core["legislators"]):
                print(f"   warning: a legislator's page is at /{GOV_SLUG}/; no governor's page")
            else:
                facts = json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"].get(STATE) or {"governor": ["", ""]}
                gov_name = f'{GOV_SLUG.capitalize()} {governors.facts_governor(facts)[0]}'.strip()
                page = frame_tabs(with_nav(person_template, "../"), "gov").replace(marker, data_tag("../", ' data-base="../"'))
                # (Its words where the page says "Loading", as members' pages have: governor_words(), 2026-12-29.)
                g_facts = governors.facts_governor(facts)
                g_since = (facts.get("governorNext") or [None, None, None])[2] if (facts.get("governorNext") or [None])[0] == g_facts[0] else governors.in_office(P)[1]
                g_load = re.search(r'<div class="frameload" id="frameLoad">[^<]*</div>', page)
                if g_load and core.get("status"):
                    page = page.replace(g_load.group(0), '<div class="frameload" id="frameLoad"><article class="pw">'
                                        + governor_words(gov_name, g_facts[1] if len(g_facts) > 1 else "", g_since, core["status"], session)
                                        + "</article></div>", 1)
                page = page.replace(f"<title>{P.SITE_NAME}</title>",
                                    f'<title>{html_escape(gov_name)} · {P.SITE_NAME}</title>\n<meta name="abt-preset" content="{{&quot;gov&quot;: true}}">', 1)
                os.makedirs(os.path.join(GITHUB, GOV_SLUG), exist_ok=True)
                with open(os.path.join(GITHUB, GOV_SLUG, "index.html"), "w") as f:
                    f.write(github_page(page, preload("../") + person_ld(gov_name, GOV_SLUG) + page_meta(f"{gov_name} · {state_words()} · State Bill Tracker",
                                                        f"{gov_name}: the bills waiting for a decision, what was signed and vetoed, and how to get in touch.",
                                                        f"{GOV_SLUG}/")))
            # /legislators/: every member, linked (legislators_page(); the state page's footer links it, 2026-12-21).
            if any(leg["slug"] == "legislators" for leg in core["legislators"]):
                print("   warning: a legislator's page is at /legislators/; no list of members")
            else:
                os.makedirs(os.path.join(GITHUB, "legislators"), exist_ok=True)
                with open(os.path.join(GITHUB, "legislators", "index.html"), "w") as f:
                    f.write(legislators_page(core["legislators"], "" if any(leg["slug"] == GOV_SLUG for leg in core["legislators"]) else gov_name))
            # /how/: the How tab as a page of its own (how_page(), 2026-12-21).
            how_html = how_page(template) if not any(leg["slug"] == "how" for leg in core["legislators"]) else None
            if how_html:
                os.makedirs(os.path.join(GITHUB, "how"), exist_ok=True)
                with open(os.path.join(GITHUB, "how", "index.html"), "w") as f:
                    f.write(how_html)
            # /watchlist/: the same page, opened to the visitor's own watchlist.
            page = frame_tabs(with_nav(person_template, "../"), "watch").replace(marker, data_tag("../", ' data-base="../"'))
            page = page.replace(f"<title>{P.SITE_NAME}</title>",
                                f'<title>Watchlist · {P.SITE_NAME}</title>\n<meta name="abt-preset" content="{{&quot;watch&quot;: true}}">', 1)
            os.makedirs(os.path.join(GITHUB, "watchlist"), exist_ok=True)
            with open(os.path.join(GITHUB, "watchlist", "index.html"), "w") as f:
                f.write(github_page(page, preload("../") + page_meta(f"Watchlist · {state_words()} · State Bill Tracker",
                                                    f"Your own list of {P.LEGISLATURE} bills to follow.", "watchlist/")))
            # A shared last name gets a page for picking the right person, e.g. /ramos/.
            by_last = defaultdict(list)
            for leg in core["legislators"]:
                by_last[name_key(leg["name"]).split()[-1]].append(leg)
            for last, legs in by_last.items():
                if len(legs) > 1:
                    put(last, choose_page(legs))
            # Legislator addresses that changed (a profile's MOVED_PAGES: old slug -> new slug, or a list of slugs when the
            # old address named several people): the old address forwards, or offers the choice, so links keep working.
            by_slug = {leg["slug"]: leg for leg in core["legislators"]}
            for old_slug, new in (getattr(P, "MOVED_PAGES", None) or {}).items():
                if old_slug in by_slug or taken(old_slug):
                    continue  # (the address is someone's page again)
                legs = [by_slug[x] for x in ([new] if isinstance(new, str) else new) if x in by_slug]
                if not legs:
                    continue
                put(old_slug, moved_page(legs[0]["slug"]) if len(legs) == 1 else choose_page(legs, "Which legislator?"))
            # Members of the session who no longer hold a seat (a later session's members took office first: turnover()):
            # their old address says so, links their bills in the session, and names who holds the seat now.
            gone, _ = turnover(session)
            if gone:
                then = json.load(open(os.path.join(P.DATA, f"contacts_{session}.json"))).get("people", {})
                lasts = Counter(p["key"].split()[-1] for p in then.values())
                wrote = 0
                for seat, p in then.items():
                    if p["key"] not in gone:
                        continue
                    slug = p["key"].split()[-1] if lasts[p["key"].split()[-1]] == 1 else p["key"].replace(" ", "-")
                    if not re.fullmatch(r"[a-z0-9-]+", slug) or taken(slug):
                        continue  # (the address is a sitting member's page, or a "Which ...?" page)
                    district = re.match(r"\d+", seat[2:]).group()
                    now = [l for l in core["legislators"] if l["house"] == seat[0] and str(l["district"]) == district]
                    put(slug, former_page(p, seat, session, gone[p["key"]], now))
                    wrote += 1
                print(f"   {wrote} pages for members no longer in office")
            # Every other member of 2026's old address, and the new members' pages until they take office (2026-12-11).
            kept = {s: h for s, h in kept_pages(core["legislators"], session).items() if not taken(s)}
            for s, h in kept.items():
                put(s, h)
            coming = {s: h for s, h in incoming_pages(session).items() if not taken(s)}
            for s, h in coming.items():
                put(s, h)
            if kept or coming:
                print(f"   {len(kept)} pages kept for members no longer in office or moved, {len(coming)} for members-elect")
            # (A folder the build writes or the Function's routes leave out, _routes.json: a file there, as before.)
            own = lambda s: os.path.isdir(os.path.join(GITHUB, s)) or s in (GOV_SLUG, "watchlist", "legislators", "how", "data", "assets", "bill")
            packed, left = person_pages.pack(person_page, {s: v for s, v in members.items() if not own(s)},
                                             {s: v for s, v in whole.items() if not own(s)})
            left.update({s: person_page(*v, s) for s, v in members.items() if own(s)})
            left.update({s: v for s, v in whole.items() if own(s)})
            # (Not "html": that's the session's page, written below; a page left as a file once replaced it, 2026-12-23.)
            for slug, page_html in left.items():  # (a page that couldn't be packed: a file, as before)
                os.makedirs(os.path.join(GITHUB, slug), exist_ok=True)
                with open(os.path.join(GITHUB, slug, "index.html"), "w") as f:
                    f.write(page_html)
            os.makedirs(os.path.join(GITHUB, "data"), exist_ok=True)
            with open(os.path.join(GITHUB, "data", "people.json"), "w", encoding="utf-8") as f:
                json.dump(packed, f, ensure_ascii=False, separators=(",", ":"))
            print(f"   {len(core['legislators'])} legislator pages ({len(packed['m'])} members' and {len(packed['x'])} other pages in "
                  f"data/people.json, {os.path.getsize(os.path.join(GITHUB, 'data', 'people.json')) // 1024} KB; {len(left)} as files)")
    else:
        out = os.path.join(SITE, f"{session}.html")
        # A Claude artifact page can't be larger than 16 MB.
        size = len(html.encode("utf-8"))
        if size > 16_000_000:
            raise SystemExit(f"{out} is {size / 1e6:.1f} MB, over the 16 MB page limit")
        if size > 15_300_000:
            print(f"   warning: {out} is {size / 1e6:.1f} MB, close to the 16 MB page limit")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        f.write(html)
    print(f"{core['report'][0]}, {os.path.getsize(out) / 1e6:.1f} MB -> {out}")
    print(core["report"][1])


if __name__ == "__main__":
    main()

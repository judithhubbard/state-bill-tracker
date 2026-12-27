#!/usr/bin/env python3
"""Open States as a second source of history lines for the LegiScan states Tennessee, Oklahoma, Maine and Rhode Island
(the owner's decision of 2026-12-14, after the measurement in states/LEGISCAN.md, "Open States as a replacement"):
LegiScan's copy stays the base (votes, sponsors, texts, calendars, every line it has); Open States adds only the lines
LegiScan's copy lacks or has late. The trigger: Rhode Island's H 7183 / S 2260 of 2026, vetoed 2026-06-24 and made law
over the veto on 2026-12-01 ("Effective Notwithstanding Governor's veto" in Open States), still shown as vetoed.

Maine since 2026-12-17: Open States' files are its source (states/me/openstates_source.py, its own job, which downloads
them and writes this module's lines file too); this merge adds lines only when its LegiScan fallback is on.

Download (`python3 states/openstates_actions.py [--minutes N] tn ok ri`, in the LegiScan job after legiscan.py): once a
day a state (data/<st>/openstates/state.json's "checked"; once more that day after a failed download), one API request (/jurisdictions/<id>?include=
legislative_sessions: the sessions and their bulk files' names; the owner's free key, OPENSTATES_API_KEY or
~/.openstates_api_key, never printed), then each regular session that is live, about to start (prefiled bills) or ended
within the last 183 days (overrides and late signings come after sine die) has its public CSV bulk file
(data.openstates.org/csv/latest/, no API request) downloaded when its name or "updated_at" differs from the copy's. A file
is rebuilt about 23:00 UTC on days its data changed, so the copy is up to a day behind Open States. Only the bills' history
lines are kept: data/<st>/openstates/<session>.json.gz (our session key: its first year, as legiscan_convert's folders()),
{"file", "updated_at", "read", "session", "bills": {number: [[date, house, description, classification], ...]}} with the
number as legiscan_convert.number() writes LegiScan's ("HB5", Rhode Island's "H7183", Maine's "LD1328"), house "H", "S",
"G" (the governor) or "" (the whole legislature, a committee of unknown house), lines in Open States' order. A failed
download keeps the last copy; nothing here marks a state incomplete.

Merging (`merge()`, called by legiscan_convert.load_session() for a state whose Rules set `openstates = True`), for each
bill LegiScan has (a bill only Open States has isn't added: the record needs LegiScan's sponsors and votes):
- a line dated after LegiScan's latest line (and not after today) is added, unless LegiScan has the same words within the
  14 days before (Open States dates a few lines a day later);
- a line on LegiScan's latest day is added only when it decides the outcome (the state's decode() reads it as signed,
  law without signature, veto, override or chapter) and LegiScan has no such step that day;
- an outcome LegiScan already has (signed, without signature, vetoed, chapter, sent; an override by the same house) isn't
  added twice, whatever the day.
Lines are added at the end in Open States' order, with Open States' wording (Rhode Island's "12/01/2026 " prefix taken
off), marked "openstates": True. The state's own decode() reads them, so stages come from the history text, never from
Open States' classifications (wrong for "Engrossed to House" and Maine's vetoes, the measurement found). LegiScan's lines
are never removed or reordered. No file, or a stale one, adds nothing.
"""
import csv, gzip, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
API = "https://v3.openstates.org"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
STATES = ("tn", "ok", "me", "ri")
RECENT_DAYS = 183     # a session that ended this long ago or less is still read (overrides, late signings)
SAME_WORDS_DAYS = 14  # LegiScan's same words this many days before: the same line, dated differently
OUTCOMES = {"signed", "nosign", "veto", "override", "chapter"}
ONCE = {"signed", "nosign", "veto", "chapter", "sent"}
LAW = {"signed", "nosign"}


# ---------------------------------------------------------------- numbers and sessions

def norm(st, ident):
    """Open States' identifier as legiscan_convert.number() writes LegiScan's: "HB 0005" -> "HB5"; Rhode Island's "HB 7183"
    -> "H7183" (LegiScan's numbers have no type letters there; joint resolutions are "HR" in Open States)."""
    s = re.sub(r"\s+", "", ident or "").upper()
    m = re.match(r"([A-Z]+)0*(\d+)$", s)
    if not m:
        return s
    p, n = m.groups()
    if st == "ri":
        p = p[0]
    return f"{p}{n}"


def session_key(st, ident):
    """Open States' regular session identifier -> our session (its first year), or None (special sessions: "114S1")."""
    if not re.fullmatch(r"\d+", ident or ""):
        return None
    n = int(ident)
    if st == "tn":
        return 2025 + 2 * (n - 114)          # the 114th General Assembly is 2025-26
    if st == "me":
        return 2025 + 2 * (n - 132)          # the 132nd Legislature is 2025-26
    if st == "ok":
        return n if n % 2 else n - 1         # the even year's file holds the whole Legislature, keyed by the odd year
    return n                                 # Rhode Island: one session a year


def folder(st):
    return os.path.join(ROOT, "data", st, "openstates")


def path_of(st, key):
    return os.path.join(folder(st), f"{key}.json.gz")


# ---------------------------------------------------------------- reading a bulk file

def read_tables(opener, st, prefix=""):
    """{number: [[date, house, description, classification]]} from a CSV export's bills, bill_actions and organizations
    tables. opener(suffix) returns a text stream or None."""
    import ast
    csv.field_size_limit(10 ** 9)

    def rows(suffix):
        f = opener(suffix)
        return csv.DictReader(f) if f else []

    orgs, parent = {}, {}
    for o in rows("_organizations.csv"):
        orgs[o["id"]], parent[o["id"]] = o.get("classification") or "", o.get("parent_id") or ""
    house = {"lower": "H", "upper": "S", "executive": "G"}

    def house_of(oid):
        c = orgs.get(oid, "")
        if c == "committee":
            c = orgs.get(parent.get(oid), "")
        return house.get(c, "")

    num = {b["id"]: norm(st, b["identifier"]) for b in rows("_bills.csv")}
    out = {}
    for a in rows("_bill_actions.csv"):
        n = num.get(a["bill_id"])
        if not n:
            continue
        try:
            cls = ",".join(ast.literal_eval(a.get("classification") or "[]"))
        except (ValueError, SyntaxError):
            cls = ""
        out.setdefault(n, []).append((int(a.get("order") or 0), [(a.get("date") or "")[:10], house_of(a.get("organization_id")),
                                                                 a.get("description") or "", cls]))
    return {n: [x for _, x in sorted(v, key=lambda t: t[0])] for n, v in out.items()}


def from_zip(data, st):
    z = zipfile.ZipFile(io.BytesIO(data))

    def opener(suffix):
        n = next((x for x in z.namelist() if x.endswith(suffix)), None)
        return io.TextIOWrapper(z.open(n), encoding="utf-8", newline="") if n else None
    return read_tables(opener, st)


def from_dir(prefix, st):
    """From an unpacked export: prefix ".../RI/2026/RI_2026" (local tests)."""
    def opener(suffix):
        p = prefix + suffix
        return open(p, encoding="utf-8", newline="") if os.path.exists(p) else None
    return read_tables(opener, st)


def save(st, key, bills, meta):
    os.makedirs(folder(st), exist_ok=True)
    p = path_of(st, key)
    tmp = p + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump({**meta, "bills": bills}, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, p)


def load(st, key):
    try:
        with gzip.open(path_of(st, key), "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- download

def api_key():
    k = os.environ.get("OPENSTATES_API_KEY") or ""
    if not k:
        try:
            k = open(os.path.expanduser("~/.openstates_api_key")).read()
        except OSError:
            pass
    return k.strip()


def get(url, headers=None, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def sessions_of(st):
    """The jurisdiction's sessions with their bulk files (one API request)."""
    jid = f"ocd-jurisdiction/country:us/state:{st}/government"
    url = f"{API}/jurisdictions/{urllib.parse.quote(jid, safe='')}?include=legislative_sessions"
    return json.loads(get(url, {"X-API-KEY": api_key()})).get("legislative_sessions") or []


def wanted(s, today):
    """A regular session that's live, about to start, or ended within RECENT_DAYS."""
    end = s.get("end_date") or ""
    # (Not only the last 183 days, 2026-12-14: Tennessee's, Oklahoma's and Maine's 2025-26 sessions ended in the spring
    # and still had bills LegiScan's copy left behind. Every session ending this year or last; a file downloads only when
    # Open States has changed it, so a finished session costs nothing once read.)
    # (A blank classification is a regular session: Open States leaves Oklahoma's and Maine's blank, and names special
    # sessions apart, "2023S1", which session_key() leaves out. Read as not primary until 2026-12-27, Oklahoma's files
    # were never downloaded.)
    return (s.get("classification") or "primary") == "primary" and (not end or int(end[:4]) >= today.year - 1)


def fetch_state(st, deadline):
    """One state's files (the module's docstring). The session list is asked for at most twice a day: once, and once more
    if a file then failed to download or the run ran out of time ("tries")."""
    today = date.today()
    sp = os.path.join(folder(st), "state.json")
    state = {}
    try:
        state = json.load(open(sp))
    except (OSError, ValueError):
        pass
    tries = state.get("tries") or {}
    if state.get("checked") == today.isoformat() or (tries.get("day") == today.isoformat() and tries.get("n", 0) >= 2):
        print(f"{st}: Open States checked today already")
        return
    state["tries"] = {"day": today.isoformat(), "n": (tries.get("n", 0) if tries.get("day") == today.isoformat() else 0) + 1}
    done = False
    try:
        try:
            sessions = sessions_of(st)
        except (urllib.error.URLError, OSError, ValueError) as e:
            print(f"{st}: Open States' session list didn't answer ({type(e).__name__}); the last copy stays")
            return
        files = state.setdefault("files", {})
        done = True
        idents = {s.get("identifier") for s in sessions}
        for s in sessions:
            key = session_key(st, s.get("identifier"))
            if key is None or not wanted(s, today):
                continue
            # (Oklahoma: the even year's file holds the whole Legislature, both years; the odd year's, a part, is read
            # only while the even year's isn't listed.)
            if st == "ok" and int(s["identifier"]) % 2 and str(int(s["identifier"]) + 1) in idents:
                continue
            dl = next((d for d in s.get("downloads") or [] if d.get("data_type") == "csv"), None)
            if not dl:
                continue
            name, upd = dl["url"].rsplit("/", 1)[-1], dl.get("updated_at") or ""
            have = files.get(str(key)) or {}
            if have.get("file") == name and have.get("updated_at") == upd and os.path.exists(path_of(st, key)):
                print(f"{st} {key}: {name} unchanged")
                continue
            if time.time() > deadline:
                print(f"{st} {key}: out of time; next run")
                done = False
                return
            try:
                data = get(dl["url"], timeout=600)
                bills = from_zip(data, st)
            except (urllib.error.URLError, OSError, ValueError, zipfile.BadZipFile) as e:
                print(f"{st} {key}: {name} didn't download ({type(e).__name__}); the last copy stays")
                done = False
                continue
            if not bills:
                print(f"{st} {key}: {name} has no bills; the last copy stays")
                continue
            read = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            save(st, key, bills, {"file": name, "updated_at": upd, "read": read, "session": s.get("identifier")})
            files[str(key)] = {"file": name, "updated_at": upd, "read": read}
            print(f"{st} {key}: {name} ({len(data) // 1_000_000} MB), {len(bills)} bills, {sum(map(len, bills.values()))} lines")
    finally:
        if done:
            state["checked"] = today.isoformat()
        os.makedirs(folder(st), exist_ok=True)
        with open(sp + ".tmp", "w") as f:
            json.dump(state, f, indent=1)
        os.replace(sp + ".tmp", sp)


def main(argv):
    minutes = 5
    if "--minutes" in argv:
        i = argv.index("--minutes")
        minutes = float(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    if "--from-dir" in argv:
        # Local test: python3 states/openstates_actions.py --from-dir ri 2026 /path/RI/2026/RI_2026
        _, st, key, prefix = argv[argv.index("--from-dir"):][:4]
        bills = from_dir(prefix, st)
        save(st, int(key), bills, {"file": os.path.basename(prefix), "updated_at": "", "read": "local", "session": key})
        print(f"{st} {key}: {len(bills)} bills from {prefix}")
        return
    if not api_key():
        print("No Open States API key (OPENSTATES_API_KEY): Open States' lines not read")
        return
    deadline = time.time() + minutes * 60
    for st in [a for a in argv if a in STATES] or STATES:
        fetch_state(st, deadline)


# ---------------------------------------------------------------- merging

def words(t):
    t = re.sub(r"^\d{1,2}/\d{1,2}/\d{4}\s*", "", (t or "").strip())
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def clean(t):
    """Open States' description as a history line: Rhode Island's own date in front ("12/01/2026 ...") off, spaces closed."""
    return re.sub(r"\s+", " ", re.sub(r"^\d{1,2}/\d{1,2}/\d{4}\s+", "", (t or "").strip()))


_LOADED = {}
# (st, session) -> [(number, LegiScan's newest day, Open States' newest day)] for each bill Open States had newer lines
# of, as merge() found them (test/data_check.py's LOOK).
AHEAD = {}


def lines_for(st, session):
    """The session's Open States lines by number, or {} (no file)."""
    if (st, session) not in _LOADED:
        d = load(st, session)
        _LOADED[(st, session)] = (d or {}).get("bills") or {}
    return _LOADED[(st, session)]


def said(t):
    """The outcome a line's words name, whatever the state's decode() makes of them: {"signed"}, {"nosign"}, {"veto"},
    {"chapter"} or none. Only to keep an outcome LegiScan's copy already has from being added twice."""
    low = t.lower()
    if re.search(r"\bveto", low):
        return set() if re.search(r"overrid|notwithstanding|sustain", low) else {"veto"}
    if re.search(r"without (?:the )?governor'?s signature", low):
        return {"nosign"}
    if re.search(r"\b(?:signed|approved) by (?:the )?governor", low):
        return {"signed"}
    if re.search(r"\bchapter\b", low) and re.search(r"\blaws?\b|\bresolve|\bacts?\b", low):
        return {"chapter"}
    return set()


LAW_WORDS = re.compile(r"\b(?:signed|approved) by (?:the )?governor\b|without (?:the )?governor'?s signature|"
                       r"notwithstanding (?:the )?governor'?s veto|\bbecame law\b", re.I)


def law_line(lines):
    """The first of a bill's Open States lines (up to today) whose words say it became law (signed, without signature,
    over the veto), as (day, words), or None (test/data_check.py)."""
    today = date.today().isoformat()
    return next(((d, clean(t)) for d, _, t, _ in lines if d and d <= today and LAW_WORDS.search(t or "")), None)


def kinds_of(R, i, action, chamber, b, kind):
    try:
        return [(h, k) for h, k, _, _ in R.decode_line(i, action, chamber, b, kind)]
    except Exception:
        return []


def merge(R, st, session, b, kind, number):
    """Add Open States' lines LegiScan's copy of bill b lacks (the module's docstring). Returns the number added."""
    theirs = lines_for(st, session).get(number)
    if not theirs:
        return 0
    from states.legiscan_convert import text
    hist = list(b.get("history") or [])
    today = date.today().isoformat()
    latest = max(((a.get("date") or "")[:10] for a in hist), default="")
    newest = max((day for day, _, _, _ in theirs if day and day <= today), default="")
    if newest > latest:
        AHEAD.setdefault((st, session), []).append((number, latest, newest))
    if not any(latest <= (day or "") <= today for day, _, _, _ in theirs):
        return 0
    mine = [((a.get("date") or "")[:10], words(text(a.get("action")))) for a in hist]
    had = set()   # (house for an override else "", kind) of LegiScan's lines
    day_kinds = set()
    R.forget(b)
    for i, a in enumerate(hist):
        for h, k in kinds_of(R, i, text(a.get("action")), a.get("chamber") or "", b, kind):
            had.add((h if k == "override" else "", k))
            if (a.get("date") or "")[:10] == latest:
                day_kinds.add(k)
    added = 0
    last_house = next((a.get("chamber") for a in reversed(hist) if a.get("chamber") in ("H", "S")), "")
    b["history"] = hist
    # (By day, Open States' order within a day: Maine's committee lines come after the floor's in its file.)
    for day, house, desc, _cls in sorted(theirs, key=lambda x: x[0] or ""):
        t = clean(desc)
        if not day or not t or day > today or day < latest:
            continue
        w = words(t)
        since = (date.fromisoformat(day) - timedelta(days=SAME_WORDS_DAYS)).isoformat()
        if any(d2 == w and since <= d1 <= day for d1, d2 in mine):
            continue
        # (A line of the whole legislature or a committee of no known house: the house of the line before.)
        ch = house if house in ("H", "S") else ("" if house == "G" else last_house)
        hist.append({"date": day, "action": t, "chamber": ch, "chamber_id": 0, "importance": 0, "openstates": True})
        R.forget(b)
        ks = kinds_of(R, len(hist) - 1, t, ch, b, kind)
        # (What the words say too, where the state's decode() doesn't read Open States' wording: Maine's "Signed by
        # Governor", which LegiScan's copy lacks and the law's page (states/me/laws.py) already gives.)
        kk = {k for _, k in ks} | said(t)
        if (day == latest and not (kk & (OUTCOMES - day_kinds))) or any(("", k) in had for k in kk & ONCE) or \
                (kk & LAW and any(("", k) in had for k in LAW)) or any((h, "override") in had for h, k in ks if k == "override"):
            hist.pop()
            continue
        for h, k in ks:
            had.add((h if k == "override" else "", k))
        mine.append((day, w))
        last_house = ch if ch in ("H", "S") else last_house
        added += 1
    R.forget(b)
    return added


if __name__ == "__main__":
    sys.path.insert(0, ROOT)
    main(sys.argv[1:])

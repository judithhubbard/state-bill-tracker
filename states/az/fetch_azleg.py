#!/usr/bin/env python3
"""Download Arizona's bills from the Legislature's own data service, apps.azleg.gov, with its webmaster's permission
(2026-11-24, states/az/NOTES.md: "This should be fine"), on the terms asked: each bill's status, actions and votes and
the session's member list; only bills changed since the last run, plus the session's bill list; one request every 10
seconds, identified as statebilltracker.org. (Its robots.txt is "Disallow: /": nothing else there is read.)

For each regular session from FIRST on (2023 since 2026-12-18, the owner's decision to read Arizona fully from the
Legislature; 2025, the 57th Legislature, before, when 2023 and 2024 stayed Open States' finished copies):
- GET /api/Bill/?sessionId=<id>: the session's bill list (every measure, about 2,000, with its reading dates, the
  governor's action, chapter, final disposition ...), compressed, about 7 MB: read at most every LIST_EVERY hours (a
  finished session once a week). Each entry also carries the public's Request to Speak positions (names of people and
  groups): they're dropped on arrival, never saved.
- For each House or Senate bill, and each concurrent resolution, whose list entry changed since its last read (a
  signature of its fields, `sig()`), or never read:
  GET /api/Bill/?billNumber=HB2001&sessionId=<id>&legislativeBody=H&verbose=true (every committee and floor action, with
  tallies, and the transmittals), GET /api/BillSponsor/?id=<BillId> (prime and co-sponsors, with party), and for each
  third-reading or final vote with a recorded roll call, GET /api/BillStatusFloorAction/?billStatusId=..&
  billStatusActionId=..&includeVotes=true (each member's vote). Committee of the Whole and concurrence motions have no
  roll call and aren't asked for. And, for a bill with a committee tally, GET /api/BillStatusStandingAction/?billStatusId=
  ..&includeVotes=true (2026-12-02: every committee's roll call on it, each member's vote). So a bill that never left
  committee is 2 or 3 requests; a law about 6. Bills read before the committee roll calls were asked for get them after
  the changed bills, one request each (`--no-committee` skips that).
  Order (so a partial copy is right where it matters): laws and vetoes first, then bills that passed a house or failed
  on the floor, then the rest; within each, the newest activity first.
The first copy of 2025-26 was about 10,600 requests (about 30 hours at the 10-second pace), over many runs; 2023-24's
about as many, read after each run's changed bills (the sessions kept up to date first, then the first copies, the
newest session first); then a run reads the lists and the few bills they show changed. (2023's list answered HTTP 500
three times on 2026-11-30: a failed list is asked again the next run, and the session waits; the web service's copy,
fetch_service.py, is the fallback meanwhile.) A session's copy is whole (data/az/azleg_api/<year>/complete) once
every bill on its list has been read; convert.py uses this source for that session only then.

For the sessions before FIRST (Open States'; none in the window since 2026-12-18, so these two steps now do nothing
unless AZ_APPS_FROM is set later), only the bill list, once a month, for the laws' chapter numbers and
each bill's final disposition (chapter_lists(): azleg_api/<year>/chapters.json; `--chapters` does only that); and, last
in a run, their committee roll calls, a few hundred bills a run (older_committee_votes(): azleg_api/<year>/committee/;
`--older` does only that).

Into data/az/azleg_api/: sessions.json, <year>/list.json (the list's fields, positions dropped), <year>/bills/<HB2001>.json
({"detail", "sponsors", "votes": {actionId: [...]}, "sig", "read"}), <year>/state.json, <year>/complete.
Usage: python3 states/az/fetch_azleg.py [--minutes N]   (default: 5 minutes before FETCH_MINUTES, else no limit)
"""
import gzip, hashlib, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.az import profile as P

API = "https://apps.azleg.gov/api"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DELAY = 10.0  # the terms granted: one request every 10 seconds, never faster
# Every session from 2023 (the shared window's first year) on: the 57th Legislature (2025-26) since 2026-11-24, the 56th
# (2023-24) since 2026-12-18 (the owner: Arizona fully official; Open States' bulk copies of 2023-24 stay only as the
# fallback until these copies are whole). AZ_APPS_FROM=2025 goes back to reading only 2025 on.
FIRST = int(os.environ.get("AZ_APPS_FROM") or 2023)
ROOT = os.path.join(P.DATA, "azleg_api")
LIST_EVERY = 4 * 3600  # the bill list at most this often (a session finished: a week)
STARTED = time.time()
_args = sys.argv[1:]
BUDGET = (float(_args[_args.index("--minutes") + 1]) if "--minutes" in _args else
          max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5)) * 60
_last = [0.0]
REQUESTS = [0]
KEEP = re.compile(r"^(HB|SB|HCR|SCR)\d+$")
# Floor actions whose roll call is the bill's own vote (the converter's passages and failures).
ROLL = {"THIRD", "FINAL", "RECON", "OVERRIDE"}


def out_of_time():
    return bool(BUDGET) and time.time() - STARTED > BUDGET


def call(path):
    """One GET, DELAY seconds after the last; parsed JSON, or None (a 404, or three failures)."""
    for attempt in range(3):
        wait = _last[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        REQUESTS[0] += 1
        req = urllib.request.Request(f"{API}/{path}", headers={"User-Agent": AGENT, "Accept": "application/json",
                                                               "Accept-Encoding": "gzip"})
        try:
            # (The bill lists are about 7 MB compressed; everything else is small. A stalled connection gives up.)
            with urllib.request.urlopen(req, timeout=300 if path.startswith("Bill/?sessionId") else 60) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                return json.loads(body.decode("utf-8"))
        except urllib.error.HTTPError as e:
            print(f"{path}: HTTP {e.code}", flush=True)
            if e.code in (400, 404):
                return None
            if e.code in (403, 429):
                raise SystemExit(f"apps.azleg.gov answered {e.code}: stopping (the terms: stop at once if asked)")
        except (OSError, ValueError) as e:
            print(f"{path}: {type(e).__name__}", flush=True)
    return None


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def age(stamp):
    try:
        return time.time() - datetime.fromisoformat(stamp).timestamp()
    except (TypeError, ValueError):
        return float("inf")


def scalars(x):
    """A list or detail entry without its lists (positions, actions) and nested records."""
    return {k: v for k, v in x.items() if not isinstance(v, (list, dict))}


def sig(entry):
    return hashlib.sha1(json.dumps(scalars(entry), sort_keys=True).encode()).hexdigest()[:16]


def sessions(first=FIRST):
    """Year -> SessionId for the regular sessions from `first` ("2026 - Fifty-seventh Legislature - Second Regular
    Session"); asked for once a month."""
    path = os.path.join(ROOT, "sessions.json")
    got = load(path, {})
    if age(got.get("read")) > 30 * 86400:
        rows = call("Session/")
        if rows:
            got = {"read": now(), "rows": [{"id": r["SessionId"], "code": r["Code"], "name": r["Name"]} for r in rows]}
            save(path, got)
    out = {}
    for r in got.get("rows", []):
        m = re.match(r"(\d{4}) - .* Regular Session", r["name"])
        if m and int(m.group(1)) >= first:
            out[int(m.group(1))] = r["id"]
    return out


def activity(e):
    """The latest date the list shows for a bill (for the order)."""
    ds = [v for k, v in e.items() if isinstance(v, str) and re.match(r"\d{4}-\d\d-\d\dT", v)]
    return max(ds, default="")


def rank(e):
    """0: laws and vetoes; 1: passed a house or failed on the floor; 2: the rest."""
    if e.get("GovernorAction") or e.get("ChapterNumber"):
        return 0
    other = e.get("Senate1stRead") if e["Number"][0] == "H" else e.get("House1stRead")
    if other or re.search(r"Third Reading|Committee of Whole|Concurrence|Final", e.get("FinalDisposition") or ""):
        return 1
    return 2


def kinds(year):
    """Concurrent resolution -> "amendment" | "measure" | "other", from www.azleg.gov's official titles (azleg.py's
    resolutions.json)."""
    return {k: v.get("kind") for k, v in load(os.path.join(P.DATA, "azleg", "resolutions.json"), {}).get(str(year), {}).items()}


def wanted(e, kind):
    """House and Senate bills, and the concurrent resolutions that propose constitutional amendments or send a law to the
    voters ("measure"), or aren't known yet: the only measures the site shows (convert.py)."""
    n = e["Number"]
    return n[:2] in ("HB", "SB") or kind.get(n) in (None, "amendment", "measure")


def read_bill(year, sid, e):
    """A bill's status record, sponsors and roll calls -> the saved record, or None if the status didn't load."""
    num = e["Number"]
    detail = call(f"Bill/?billNumber={num}&sessionId={sid}&legislativeBody={num[0]}&verbose=true")
    if not isinstance(detail, dict) or not detail.get("BillId"):
        return None
    detail.pop("BillPositions", None)  # the public's Request to Speak positions: never kept
    sponsors = call(f"BillSponsor/?id={detail['BillId']}")
    if sponsors is None:
        return None
    votes = {}
    for h in detail.get("FloorHeaders") or []:
        if h.get("CommitteeShortName") in ROLL and (h.get("TotalVotes") or 0) > 0:
            got = call(f"BillStatusFloorAction/?billStatusId={detail['BillId']}&billStatusActionId={h['BillStatusActionId']}&includeVotes=true")
            if got is None:
                return None
            votes[str(h["BillStatusActionId"])] = got
    # (A finished session's committee roll calls already read for its Open States records, older_committee_votes(): the
    # same answer for the same BillId, kept in committee/<HB2001>.json; 2023-24's, about 1,650 requests saved.)
    old = load(os.path.join(ROOT, str(year), "committee", f"{num}.json"), {})
    if year < datetime.now().year and old.get("id") == detail["BillId"] and old.get("rows") is not None:
        committee = old["rows"] if tallied(detail) else []
    else:
        committee = committee_votes(detail)
    if committee is None:
        return None
    return {"detail": detail, "sponsors": sponsors, "votes": votes, "committee": committee, "sig": sig(e), "read": now()}


def tallied(detail):
    """Whether any committee action on the bill has a recorded tally (every committee action that reports or holds a
    bill is a roll call; an untallied one, "PFC" with no count or "None", has no names to ask for)."""
    return any(((a.get("Ayes") or 0) + (a.get("Nays") or 0)) > 0 and (a.get("Committee") or {}).get("TypeName") != "Floor"
               for a in detail.get("BillStatusAction") or [])


def committee_votes(detail):
    """Each committee action's roll call (2026-12-02): GET /api/BillStatusStandingAction/?billStatusId=<BillId>&
    includeVotes=true, one request a bill (every committee the bill went to, each member's vote by LegislatorId), only for
    bills with a committee tally. [] when there is none; None when the request failed (the bill is read again)."""
    if not tallied(detail):
        return []
    got = call(f"BillStatusStandingAction/?billStatusId={detail['BillId']}&includeVotes=true")
    if not isinstance(got, list):
        return None
    return stand_rows(got)


def stand_rows(got):
    """BillStatusStandingAction's answer, trimmed to what the site reads: each committee action with its tally and each
    member's vote (name, LegislatorId)."""
    keep = ("CommitteeId", "ReferralNumber", "DisplayOrder", "Action", "Ayes", "Nays", "Excused", "NotVoting", "Absent",
            "Present", "Vacant", "ReportDate", "VoteRecon")
    return [{**{k: a.get(k) for k in keep},
             "Committee": {k: (a.get("Committee") or {}).get(k) for k in ("CommitteeName", "CommitteeShortName", "LegislativeBody", "TypeName")},
             "Votes": [{"LegislatorId": v.get("LegislatorId"), "Vote": v.get("Vote"),
                        "FullName": (v.get("Legislator") or {}).get("FullName"), "Body": (v.get("Legislator") or {}).get("Body")}
                       for v in a.get("Votes") or []]}
            for a in got]


# The older sessions' committee roll calls (2023-24, about 1,700 bills): at most this many requests a run.
OLD_PER_RUN = int(os.environ.get("AZ_OLD_COMMITTEE") or 300)
# Open States actions that say nothing about a committee: a bill with any other one may have had a committee vote (2025's
# copies, 2026-12-02: each of the 932 bills with a committee tally on apps.azleg.gov has another action in Open States'
# record, and 19 more have one without a tally).
QUIET = {"reading-1", "reading-2", "filing"}


def heard(b):
    return any(not set(a.get("classification") or []) <= QUIET and not re.match(r"(House|Senate) Placed", a.get("description") or "")
               for a in b.get("actions") or [])


def older_committee_votes():
    """Committee roll calls by name for the sessions before FIRST, which stay Open States' (their records have no committee
    votes; 2026-12-02): for each bill the site shows whose Open States record has more than its readings, GET
    /api/BillStatusStandingAction/?billStatusId=<BillId>&includeVotes=true (the BillId from the session's bill list,
    chapter_lists()'s "ids"), kept as azleg_api/<year>/committee/<HB2001>.json ({"read", "id", "rows"}) and read once
    (the sessions are over; a failure is asked again a week later). The newest session first; laws and vetoes, then bills
    that passed a house, then the rest; at most OLD_PER_RUN requests a run, within the run's minutes. convert.py adds them
    to the Open States records by bill number (azleg_source.py's older_cvotes())."""
    from states import window as W
    todo = []
    for year in sorted(sessions(W.first_year()), reverse=True):
        if year >= FIRST:
            continue
        ids = load(os.path.join(ROOT, str(year), "chapters.json"), {}).get("ids") or {}
        kind = kinds(year)
        base = os.path.join(P.DATA, str(year), "bills")
        for f in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            num = f[:-5]
            if num not in ids or not (num[:2] in ("HB", "SB") or kind.get(num) in (None, "amendment", "measure")):
                continue
            path = os.path.join(ROOT, str(year), "committee", f)
            saved = load(path, {}) if os.path.exists(path) else {}
            if "rows" in saved or age(saved.get("tried")) < 7 * 86400:
                continue
            b = load(os.path.join(base, f), {})
            if not heard(b):
                continue
            cls = {c for a in b.get("actions") or [] for c in a.get("classification") or []}
            order = 0 if cls & {"executive-signature", "executive-veto"} else 1 if "reading-3" in cls else 2
            last = max((a.get("date") or "" for a in b.get("actions") or []), default="")
            todo.append((-year, order, last, ids[num], path))
    todo.sort(key=lambda t: t[2], reverse=True)
    todo.sort(key=lambda t: (t[0], t[1]))
    asked = read = 0
    for _, _, _, bid, path in todo:
        if out_of_time() or asked >= OLD_PER_RUN:
            break
        asked += 1
        got = call(f"BillStatusStandingAction/?billStatusId={bid}&includeVotes=true")
        if isinstance(got, list):
            save(path, {"read": now(), "id": bid, "rows": stand_rows(got)})
            read += 1
        else:
            save(path, {"tried": now(), "id": bid})
    if todo:
        print(f"older sessions' committee roll calls: {read} bills read, {len(todo) - read} left", flush=True)


def chapter_lists():
    """The laws' chapter numbers for the sessions before FIRST, which stay Open States' (Open States has no chapters,
    2026-11-30): each one's bill list, once a month (the list only: no bill is read), kept as azleg_api/<year>/chapters.json,
    {"read": ..., "chapters": {"HB2001": 118}, "disposition": {"HB2022": "Failed in House on Final Passage"}}. Two
    requests a month. (The final dispositions, 2026-12-01: Open States' records have no concurrence, reconsideration or
    conference lines, and convert.py's `settle_differ()` reads from these which bills ended passed by both houses in
    different versions. A copy read before then, without them, is read again.) And each bill's substitution partner
    ("subst", 2026-12-02: the list's SubstBill and SubstBill2, the identical bill of the other house substituted for it on
    third reading), for convert.py's twins(); a copy without them is read again once.) And each bill's BillId ("ids",
    2026-12-02), for older_committee_votes(); a copy without them is read again once."""
    from states import window as W
    for year, sid in sorted(sessions(W.first_year()).items()):
        if year >= FIRST:
            continue
        path = os.path.join(ROOT, str(year), "chapters.json")
        saved = load(path, {})
        # (2023's list answered 500 three times on 2026-11-30: a failure is tried again a day later, not every run.)
        if (age(saved.get("read")) < 30 * 86400 and "disposition" in saved and "subst" in saved and "ids" in saved) or age(saved.get("tried")) < 86400:
            continue
        got = call(f"Bill/?sessionId={sid}")
        if isinstance(got, dict) and got.get("ListItems"):
            ch = {x["Number"]: int(x["ChapterNumber"]) for x in got["ListItems"]
                  if KEEP.match(x.get("Number") or "") and str(x.get("ChapterNumber") or "").strip().isdigit()}
            disp = {x["Number"]: x["FinalDisposition"].strip() for x in got["ListItems"]
                    if KEEP.match(x.get("Number") or "") and (x.get("FinalDisposition") or "").strip()}
            subst = {x["Number"]: sorted({x.get("SubstBill") or "", x.get("SubstBill2") or ""} - {"", x["Number"]})
                     for x in got["ListItems"] if KEEP.match(x.get("Number") or "")}
            ids = {x["Number"]: x["BillId"] for x in got["ListItems"] if KEEP.match(x.get("Number") or "") and x.get("BillId")}
            save(path, {"read": now(), "chapters": ch, "disposition": disp, "subst": {k: v for k, v in subst.items() if v}, "ids": ids})
            print(f"{year}: {len(ch)} chapter numbers and {len(disp)} final dispositions from the bill list", flush=True)
        else:
            save(path, {**saved, "tried": now()})


def main():
    chapter_lists()
    if "--chapters" in _args:
        return
    if "--older" in _args:
        older_committee_votes()  # (only the older sessions' committee roll calls)
        return
    years = sessions()
    # (For tests: --year 2025 reads one session; --bills HB2001,SB1002 only those bills.)
    if "--year" in _args:
        years = {y: s for y, s in years.items() if y == int(_args[_args.index("--year") + 1])}
    only = set(_args[_args.index("--bills") + 1].split(",")) if "--bills" in _args else None
    todo = []
    for year, sid in sorted(years.items(), reverse=True):
        folder = os.path.join(ROOT, str(year))
        state = load(os.path.join(folder, "state.json"), {})
        finished = os.path.exists(os.path.join(folder, "complete")) and year < datetime.now().year
        if age(state.get("list")) > (7 * 86400 if finished else LIST_EVERY):
            got = call(f"Bill/?sessionId={sid}")
            if isinstance(got, dict) and got.get("ListItems"):
                rows = [scalars(x) for x in got["ListItems"] if KEEP.match(x.get("Number") or "")]
                save(os.path.join(folder, "list.json"), rows)
                state["list"] = now()
                save(os.path.join(folder, "state.json"), state)
                print(f"{year}: the bill list, {len(rows)} bills and concurrent resolutions", flush=True)
        kind = kinds(year)
        rows = [e for e in load(os.path.join(folder, "list.json"), []) if wanted(e, kind)]
        for e in rows:
            path = os.path.join(folder, "bills", f"{e['Number']}.json")
            saved = load(path, {}) if os.path.exists(path) else {}
            if saved.get("sig") != sig(e) and (only is None or e["Number"] in only):
                todo.append((rank(e), activity(e), year, sid, e, path))
    # The sessions being kept up to date first (this year's and next, and any whose copy is whole: their changed bills),
    # then the first copies of finished sessions (2023-24's backlog, 2026-12-18), the newest session first; within each,
    # laws and vetoes first, then passed a house, then the rest, the newest activity first.
    this = datetime.now().year
    backlog = lambda y: 0 if y >= this or os.path.exists(os.path.join(ROOT, str(y), "complete")) else this - y
    todo.sort(key=lambda t: t[1], reverse=True)
    todo.sort(key=lambda t: (backlog(t[2]), t[0]))
    # Then the committee roll calls of bills read before they were asked for (2026-12-02): one request each, the newest
    # session first, laws and vetoes first; only bills with a committee tally.
    backfill = []
    for year, sid in sorted(years.items(), reverse=True):
        base = os.path.join(ROOT, str(year), "bills")
        queued = {t[5] for t in todo}
        for f in sorted(os.listdir(base)) if os.path.isdir(base) and "--no-committee" not in _args else []:
            path = os.path.join(base, f)
            if path in queued or (only is not None and f[:-5] not in only):
                continue
            rec = load(path, {})
            if "committee" not in rec and rec.get("detail"):
                if not tallied(rec["detail"]):
                    rec["committee"] = []
                    save(path, rec)
                else:
                    backfill.append((rank(rec["detail"]), year, path))
    backfill.sort(key=lambda t: (-t[1], t[0]))
    print(f"{len(todo)} bills to read", flush=True)
    done = 0
    for _, _, year, sid, e, path in todo:
        if out_of_time():
            break
        rec = read_bill(year, sid, e)
        if rec:
            save(path, rec)
            done += 1
            if done % 25 == 0:
                print(f"  {done} read ({REQUESTS[0]} requests, {round((time.time() - STARTED) / 60)} minutes)", flush=True)
    filled = 0
    for _, year, path in backfill:
        if out_of_time():
            break
        rec = load(path, {})
        got = committee_votes(rec["detail"])
        if got is not None:
            rec["committee"] = got
            save(path, rec)
            filled += 1
    if backfill:
        print(f"committee roll calls: {filled} of {len(backfill)} bills read before them filled in", flush=True)
    # Then the older sessions' (2023-24: Open States' records) committee roll calls, a few hundred a run.
    if "--no-committee" not in _args and only is None and "--year" not in _args:
        older_committee_votes()
    for year in years:
        folder = os.path.join(ROOT, str(year))
        kind = kinds(year)
        rows = [e for e in load(os.path.join(folder, "list.json"), []) if wanted(e, kind)]
        missing =[e["Number"] for e in rows if not os.path.exists(os.path.join(folder, "bills", f"{e['Number']}.json"))]
        if rows and not missing and not os.path.exists(os.path.join(folder, "complete")):
            open(os.path.join(folder, "complete"), "w").write(now())
            print(f"{year}: every bill read; the site can use this copy", flush=True)
        elif missing:
            print(f"{year}: {len(missing)} of {len(rows)} bills not read yet", flush=True)
    print(f"{done} bills read, {REQUESTS[0]} requests, {round((time.time() - STARTED) / 60)} minutes", flush=True)


if __name__ == "__main__":
    main()

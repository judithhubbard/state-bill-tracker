#!/usr/bin/env python3
"""Download the Chicago City Council's ordinances from the City Clerk's eLMS public API
(https://api.chicityclerkelms.chicago.gov; states/chi/NOTES.md). No key; one request a second, as statebilltracker.org.

Which: type Ordinance, not marked routine by the Clerk (`routine` "NO": the routine ones are parking signs, sidewalk
cafes, refunds ...), filed in a year of a term in the window (states/window.py; terms.py: 2019-23, 2023-27).

Each run:
- the list: every such ordinance of each file year (a few pages of 500), as the list gives them (no actions).
- each ordinance's whole record (/matter/<id>: actions with members' votes, sponsors, attachments, relations), read
  when its list entry changed (`lastPublicationDate`, status, final action) or was never read, re-read once a day while
  its newest action is under 30 days old, and once in 14 days for any other ordinance of the current term.
- members (/person) and committees with their members (/body), once a day.
- meetings from today for 60 days (/meeting), each run, with each one's agenda (/meeting-agenda/<id>) once published.

Into data/chi/elms/: <fileYear>.json (the list), matters/<matterId>.json, persons.json, bodies.json, meetings.json,
meta.json ({"details": {id: [signature, read time, last action day]}, "people": time}).
A run stops reading records a few minutes before FETCH_MINUTES; the rest come next run (the first copy: ~5,000
records, about an hour and a half).
Usage: python3 states/chi/fetch.py [--minutes N] [year ...]
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W
from states.chi import terms as T

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data", "chi"))
ROOT = os.path.join(DATA, "elms")
API = "https://api.chicityclerkelms.chicago.gov"
UA = "statebilltracker.org"
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
STARTED = time.time()
DAY = 86400
WHICH = "type eq 'Ordinance' and routine eq 'NO'"
# Records from before the Clerk's eLMS (filed before 2023) leave `routine` blank (""): there the routine kinds are told
# by their category, as the Clerk marks them since: in 2024's 3,962 ordinances parking was routine 2,371 times of 2,376,
# zoning map changes 383 of 383, traffic 163 of 164 (2026-12-21); "Public way usage" (canopies, signs over the sidewalk:
# 325 of 2021's first 500) no longer appears. Streets, property and alleys are mixed and kept (marked narrow).
LEGACY = "type eq 'Ordinance' and routine eq ''"
ROUTINE_KINDS = {"PARKING", "ZONING RECLASSIFICATIONS", "TRAFFIC", "VARIOUS - PARKING", "VARIOUS - TRAFFIC", "PUBLIC WAY USAGE"}


def kept(m):
    """Not routine: the Clerk's flag, or for a record without one, its category."""
    if m.get("routine") == "NO":
        return True
    if m.get("routine"):
        return False
    return (m.get("matterCategory") or "").split(" | ")[0].strip().upper() not in ROUTINE_KINDS


class ElmsError(Exception):
    pass


class Client:
    """One request a second; three tries; counts for the run's last line (as legistar.py's summary())."""

    def __init__(self):
        self.last, self.n, self.secs, self.slow, self.failed = 0.0, 0, 0.0, 0, 0

    def get(self, path, tries=3, **params):
        url = API + urllib.parse.quote(path) + ("?" + urllib.parse.urlencode(params) if params else "")
        err = None
        for i in range(tries):
            wait = self.last + 1.0 - time.time()
            if wait > 0:
                time.sleep(wait)
            t0 = time.time()
            self.last = t0
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}),
                                            timeout=90) as r:
                    out = json.load(r)
                if isinstance(out, str):  # (asked with Accept: application/json, a record comes back as JSON in a string)
                    out = json.loads(out)
                dt = time.time() - t0
                self.n += 1
                self.secs += dt
                self.slow += dt > 10
                return out
            except urllib.error.HTTPError as e:
                err = f"HTTP {e.code} {path}"
                if e.code < 500 and e.code != 429:
                    break
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                err = f"{type(e).__name__} {path}: {e}"
            time.sleep(5 * (i + 1))
        self.failed += 1
        raise ElmsError(err)

    def all_pages(self, path, **params):
        out, skip = [], 0
        while True:
            d = self.get(path, top=500, skip=skip, **params)
            out += d.get("data") or []
            skip += 500
            if skip >= (d.get("meta") or {}).get("count", 0):
                return out

    def summary(self):
        avg = self.secs / self.n if self.n else 0
        return f"{self.n} requests, answers {avg:.1f} s on average, {self.slow} over 10 s, {self.failed} failed"


def years():
    """File years of the terms in the window: a term counts while any of its years is in it."""
    first = W.first_year()
    terms = [t for t in T.starts() if int(T.term_end(t)[:4]) >= first]
    return list(range(min(terms), date.today().year + 1))


def save(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, ensure_ascii=False)
    os.replace(tmp, path)


def load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def out_of_time(limit):
    return limit and time.time() - STARTED > limit


def sig(m):
    """What in a list entry changes when the ordinance moves."""
    return "|".join(str(m.get(k) or "") for k in ("lastPublicationDate", "status", "subStatus", "finalActionDate", "recordNumber"))


def last_day(d):
    days = [(a.get("actionDate") or "")[:10] for a in d.get("actions") or []]
    days = [x for x in days if x and x > "1901"]  # (a committee action dated 1900-01-01: NOTES.md)
    return max(days) if days else ""


def due(m, meta, current, now):
    had = meta.get(m["matterId"])
    if not had:
        return "new"
    if sig(m) != had[0]:
        return "changed"
    age = now - datetime.fromisoformat(had[1]).timestamp()
    last = (had[2] if len(had) > 2 else "") or ""
    if last and last >= (date.today() - timedelta(days=30)).isoformat() and age > DAY:
        return "recent"
    if current and age > 14 * DAY:
        return "fortnight"
    return ""


def main(args):
    limit = BUDGET
    if "--minutes" in args:
        i = args.index("--minutes")
        limit = float(args[i + 1]) * 60
        args = args[:i] + args[i + 2:]
    want = [int(a) for a in args] or years()
    c = Client()
    meta_path = os.path.join(ROOT, "meta.json")
    meta = load(meta_path, {"details": {}, "people": ""})
    now = time.time()

    # Members and committees, once a day.
    if not meta.get("people") or now - datetime.fromisoformat(meta["people"]).timestamp() > DAY:
        try:
            save(os.path.join(ROOT, "persons.json"), c.all_pages("/person"))
            save(os.path.join(ROOT, "bodies.json"), c.all_pages("/body"))
            meta["people"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            save(meta_path, meta)
        except ElmsError as e:
            print(f"members and committees not read ({e}): the last copy kept")

    # Meetings from today for 60 days, each run, with their agendas.
    today = date.today().isoformat()
    until = (date.today() + timedelta(days=60)).isoformat()
    mts = None
    # (Date filters are refused, HTTP 400: the newest 100 meetings by date, kept from today on.)
    try:
        got = c.get("/meeting", top=100, sort="date desc").get("data") or []
        mts = [m for m in got if today <= (m.get("date") or "")[:10] < until]
    except ElmsError as e:
        print(f"meetings not read ({e}): the last copy kept")
    if mts is not None:
        for m in mts:
            try:
                m["_agenda"] = c.get(f"/meeting-agenda/{m['meetingId']}")
            except ElmsError:
                m["_agenda"] = None
        save(os.path.join(ROOT, "meetings.json"), mts)

    current_term = max(T.starts())
    read = 0
    for y in sorted(want, reverse=True):
        try:
            ms = c.all_pages("/matter", filter=f"fileYear eq {y} and {WHICH}", sort="introductionDate desc")
            if y < 2024:
                ms += [m for m in c.all_pages("/matter", filter=f"fileYear eq {y} and {LEGACY}", sort="introductionDate desc") if kept(m)]
            if y == 2023:
                # (The Clerk renumbered items in June 2023 ("O2023-1609" to "O2023-0001684") and recorded the Council's
                # vote on the new record only. Where the new one is routine (honorary street names, 703 of them) the list
                # leaves it out, and the old copy kept read "Recommended to Pass": each new routine record's outcome, by
                # the old number, for convert.py's all_matters(). 2026-12-25.)
                tw = c.all_pages("/matter", filter=f"fileYear eq {y} and type eq 'Ordinance' and routine eq 'YES' and legacyRecordNumber ne ''")
                save(os.path.join(ROOT, f"routine_twins_{y}.json"),
                     {m["legacyRecordNumber"].strip(): [m.get("recordNumber"), m.get("subStatus"), (m.get("finalActionDate") or "")[:10]]
                      for m in tw if (m.get("legacyRecordNumber") or "").strip()})
        except ElmsError as e:
            print(f"{y}: the list not read ({e}): the last copy kept")
            continue
        save(os.path.join(ROOT, f"{y}.json"), ms)
        todo = [(due(m, meta["details"], T.term_of((m.get("introductionDate") or f"{y}-12-31")[:10]) == current_term, now), m)
                for m in ms]
        order = {"new": 0, "changed": 1, "recent": 2, "fortnight": 3}
        todo = [(w, m) for w, m in todo if w]
        todo.sort(key=lambda x: (order[x[0]], -int((x[1].get("introductionDate") or "0")[:10].replace("-", "") or 0)))
        print(f"{y}: {len(ms)} ordinances; {len(todo)} to read ({', '.join(f'{k} {sum(1 for w, _ in todo if w == k)}' for k in order)})", flush=True)
        for n, (w, m) in enumerate(todo):
            if out_of_time(limit):
                print(f"  stopped for time: {len(todo) - n} left in {y}")
                break
            try:
                d = c.get(f"/matter/{m['matterId']}")
            except ElmsError as e:
                print(f"  {m.get('recordNumber')}: {e}")
                continue
            d["_read"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            save(os.path.join(ROOT, "matters", f"{m['matterId']}.json"), d)
            meta["details"][m["matterId"]] = [sig(m), d["_read"], last_day(d)]
            read += 1
            if read % 25 == 0:
                save(meta_path, meta)
        save(meta_path, meta)
        if out_of_time(limit):
            break
    # (Until every listed ordinance's record has been read once, data/chi/incomplete holds Chicago back: build_site.sh
    # builds no partial copy, and keeps the last build's pages once there is one. 2026-12-22, at launch.)
    never, lists_missing = 0, []
    for y in want:
        ms = load(os.path.join(ROOT, f"{y}.json"), None)
        if ms is None:
            lists_missing.append(str(y))
            continue
        never += sum(1 for m in ms if m["matterId"] not in meta["details"])
    marker = os.path.join(DATA, "incomplete")
    if never or lists_missing:
        with open(marker, "w") as f:
            f.write(f"{never} records never read; lists missing: {' '.join(lists_missing) or 'none'}\n")
        print(f"not complete yet: {never} records never read, lists missing: {lists_missing or 'none'}", flush=True)
    elif os.path.exists(marker):
        os.remove(marker)
    open(os.path.join(DATA, "last_checked"), "w").write(datetime.now(timezone.utc).isoformat(timespec="seconds"))
    print(f"read {read} ordinances' records; {c.summary()}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])

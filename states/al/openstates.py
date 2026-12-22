#!/usr/bin/env python3
"""Alabama's bills from Open States (https://v3.openstates.org/; the owner's free API key in ~/.openstates_api_key or
OPENSTATES_API_KEY, never printed), for a year the Legislature's own API can't be read (alaleg.gov answers programs
403 since 2026-12-02: states/al/NOTES.md). The owner chose Open States as Alabama's fallback on 2026-12-16 (LegiScan's
prepared copy stays as the second fallback: legiscan_source.py). Runs only while profile.py's SOURCE is "openstates"
(or with --year, for a check); years with a finished official copy (data/al/<year>/state.json "finished": 2023-26) are
never read here.

Open States copies ALISON: the history lines in the Legislature's own words (with "(Committee)" added on committee
steps), each roll call member by member, sponsors with party and district, and links to the bill texts on alaleg.gov.
It has no Act numbers: states/al/acts.py reads them from the laws' enacted fiscal notes, which its records link.
states/al/openstates_source.py turns these records into ALISON's shape for convert.py.

Into data/al/<year>/openstates/<HB1>.json, each bill (session "<year>rs") with sponsorships, actions, votes, versions,
documents, abstracts and related bills, 20 to a request; data/al/<year>/openstates.json: {"cursor", "page", "read"}.
Each run asks only for bills updated since the newest one already read ("updated_since", oldest first), so a quiet day
costs one request and a session day a few.

The quota: the free tier allows 250 requests a day, shared with Iowa's, Hawaii's and Arizona's runs. This script counts
its own per UTC day in data/al/openstates_quota.json and stops at DAILY_MAX (40; OPENSTATES_AL_DAILY sets it), or at once
when Open States says the day's limit is used up; the place is saved and the next run goes on. One request every 6
seconds.
Usage: python3 states/al/openstates.py [--year 2026]
"""
import glob, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

if __name__ == "__main__":
    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))

from states.al import profile as P
from states import window as W

API = "https://v3.openstates.org"
DATA = P.DATA
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DELAY = 6.0
DAILY_MAX = int(os.environ.get("OPENSTATES_AL_DAILY") or 40)
INCLUDE = ["sponsorships", "actions", "votes", "versions", "documents", "abstracts", "related_bills", "sources"]
QUOTA = os.path.join(DATA, "openstates_quota.json")
SESSIONS = os.path.join(DATA, "openstates_sessions.json")

START = time.time()
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
STATS = {"requests": 0, "bills": 0, "failures": 0}
LAST = [0.0]


class Stop(Exception):
    """The day's quota (ours or Open States') or the run's time is used up: save the place and stop."""


def out_of_time():
    return BUDGET and time.time() - START > BUDGET


def key():
    k = os.environ.get("OPENSTATES_API_KEY") or ""
    if not k:
        try:
            k = open(os.path.expanduser("~/.openstates_api_key")).read()
        except OSError:
            pass
    return k.strip()


def load(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


def utc_day():
    return datetime.now(timezone.utc).date().isoformat()


def used_today():
    q = load(QUOTA, {})
    return q.get("used", 0) if q.get("day") == utc_day() else 0


def count_request():
    save({"day": utc_day(), "used": used_today() + 1}, QUOTA)


def get(path, params):
    """The JSON answer, or None after five tries. Raises Stop at the daily limit or the time limit."""
    url = f"{API}{path}?" + urllib.parse.urlencode(params, doseq=True)
    for attempt in range(5):
        if out_of_time():
            raise Stop("the run's time limit")
        if used_today() >= DAILY_MAX:
            raise Stop(f"this script's daily share ({DAILY_MAX} requests)")
        wait = LAST[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        LAST[0] = time.time()
        STATS["requests"] += 1
        count_request()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT, "X-API-KEY": key()})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            STATS["failures"] += 1
            if e.code == 429:
                body = e.read().decode("utf-8", "replace")
                if "per day" in body or "/day" in body:
                    raise Stop("Open States' daily limit")
                time.sleep(60 * (attempt + 1))  # over the per-minute limit: wait and try again
                continue
            if e.code in (401, 403):
                raise SystemExit(f"Open States refused the request ({e.code}): check the API key")
            time.sleep(10 * (attempt + 1))
        except Exception:
            STATS["failures"] += 1
            time.sleep(10 * (attempt + 1))
    return None


def sessions():
    """Open States' Alabama session identifiers ("2027rs"), asked once a day (one request)."""
    s = load(SESSIONS, {})
    if s.get("day") != utc_day():
        d = get("/jurisdictions/al", {"include": "legislative_sessions"})
        if d:
            s = {"day": utc_day(), "ids": [x["identifier"] for x in d.get("legislative_sessions") or []]}
            save(s, SESSIONS)
    return set(s.get("ids") or [])


def finished(year):
    return bool((load(os.path.join(DATA, str(year), "state.json"), {}) or {}).get("finished"))


def year_(year, known):
    """Every bill of the year updated since the last one read (see the module's note)."""
    sid = f"{year}rs"
    if known and sid not in known:
        print(f"{year}: Open States has no {sid} session yet", flush=True)
        return
    folder = os.path.join(DATA, str(year), "openstates")
    path = os.path.join(DATA, str(year), "openstates.json")
    st = load(path, {})
    got = 0
    try:
        while True:
            cursor, page = st.get("cursor") or "", st.get("page") or 1
            params = {"jurisdiction": "al", "session": sid, "classification": "bill", "per_page": 20, "sort": "updated_asc", "include": INCLUDE,
                      "page": page}
            if cursor:
                params["updated_since"] = cursor
            d = get("/bills", params)
            if d is None:
                print(f"{year}: a page unreadable; asked again next run", flush=True)
                break
            res = d.get("results") or []
            for b in res:
                save(b, os.path.join(folder, re.sub(r"\s+", "", b["identifier"]) + ".json"))
                got += 1
                STATS["bills"] += 1
            newest = max((b.get("updated_at") or "")[:19] for b in res) if res else cursor
            # (The next ask starts from the newest read, to the second; a page whose bills all share that second goes on
            # to the next page instead, so it can't ask for the same page for ever.)
            if newest and newest != cursor:
                st.update(cursor=newest, page=1)
            else:
                st["page"] = page + 1
            if len(res) < 20 or page >= ((d.get("pagination") or {}).get("max_page") or 1):
                st["page"] = 1
                break
            save(st, path)
    finally:
        st["read"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        save(st, path)
        n = len(os.listdir(folder)) if os.path.isdir(folder) else 0
        print(f"{year}: {got} bills read this run, {n} on file", flush=True)


def texts(year):
    """Each bill's introduced PDF on alaleg.gov (the Open States record's link), read once for its synopsis, byline and
    title, as fetch.py does for the official copy (fetch.intro_pdfs(), a second apart; alaleg.gov has no robots.txt and
    serves the PDFs): data/al/<year>/texts_raw.json.gz and texts.json, which openstates_source.py reads."""
    from states.al import fetch as F
    folder = os.path.join(DATA, str(year))
    bills = []
    for f in sorted(glob.glob(os.path.join(folder, "openstates", "*.json"))):
        b = load(f, {}) or {}
        url = next((l.get("url") for v in b.get("versions") or [] if (v.get("note") or "").strip().lower() == "introduced"
                    for l in v.get("links") or [] if l.get("url")), None)
        if url:
            bills.append({"instrumentNbr": re.sub(r"\s+", "", b.get("identifier") or ""), "introducedFileUrl": url})
    if bills:
        F.intro_pdfs(folder, bills)
        F.write_texts(folder)


def main(argv):
    if not key():
        raise SystemExit("No Open States API key (~/.openstates_api_key or OPENSTATES_API_KEY)")
    forced = [int(argv[argv.index("--year") + 1])] if "--year" in argv else []
    if not forced and P.SOURCE not in ("openstates", "alison"):
        print("Open States is not Alabama's source (profile.py's SOURCE): nothing to do", flush=True)
        return
    # (With "alison", the Legislature's API (2026-12-21 on): Open States' copy is read for its roll calls' members, which
    # the API lacks, and stands in whole only for a year the API has never given (openstates_source.uses()). Its PDF
    # texts and Act numbers are read only for such a year: fetch.py reads the API's own.)
    from states.al import openstates_source as OPEN
    years = forced or [y for y in W.years() if not finished(y)]
    stopped = ""
    try:
        known = sessions()
        for y in years:
            year_(y, known)
            whole = P.SOURCE == "openstates" or OPEN.uses(y)
            if not forced and whole and not out_of_time():
                texts(y)
            # The laws' Act numbers from their enacted fiscal notes on alaleg.gov (states/al/acts.py; no Open States
            # requests), each read once.
            if not forced and whole and not out_of_time():
                from states.al import acts as ACTS
                ACTS.fetch(y, out_of_time)
    except Stop as e:
        stopped = str(e)
    print(f"run: {STATS['requests']} requests ({STATS['bills']} bills), {round((time.time() - START) / 60)} min; "
          f"{used_today()} of this script's {DAILY_MAX} used today (UTC)"
          + (f"; stopped at {stopped}, the next run goes on" if stopped else "")
          + (f"; {STATS['failures']} request failures" if STATS["failures"] else "; no request failures"), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])

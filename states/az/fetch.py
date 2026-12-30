#!/usr/bin/env python3
"""Download Arizona's bills from Open States (https://v3.openstates.org/; free API key in ~/.openstates_api_key or the
OPENSTATES_API_KEY environment variable). Arizona's own data service, apps.azleg.gov, has robots.txt "Disallow: /", and
the owner decided (2026-10-31) to use Open States' public-domain data instead; see the az-open-states memory.

- Each regular session's bills, 20 to a request, with sponsors, actions, votes (member by member) and abstracts, into
  data/az/<year>/bills/<HB2001>.json. A finished session is read once; the current one asks only for bills updated since
  the last run (updated_since).
- The current legislators (Open States' public-domain people data, from its repository on GitHub: openstates_people.py) into data/az/openstates_people.csv.
Sessions are one a year ("57th-1st-regular" is 2025). One request every 6 seconds. The free tier allows 250 requests a
day (20 bills each), so a first copy of three sessions (about 300 requests) takes two days; then a day's changes are a
few requests.
Years older than the API's three (2023, in the shared window of states/window.py) aren't asked for here: they come only
from Open States' bulk file (states/openstates_bulk.py az, listed in states/az/bulk.json by the owner: the 2023 file is
"AZ_56th-1st-regular_json_<id>.zip"), which marks them complete, so they never cost API requests or hold Arizona off
the site. A year the API listed before stays as it was downloaded.
Usage: python3 states/az/fetch.py
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
import openstates_people as OP
from states import openstates_bulk
from states.az import summaries as S

API = "https://v3.openstates.org"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "az"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
YEAR = date.today().year
INCOMPLETE = []


class QuotaUsed(Exception):
    pass


def key():
    k = os.environ.get("OPENSTATES_API_KEY") or ""
    if not k:
        try:
            k = open(os.path.expanduser("~/.openstates_api_key")).read()
        except OSError:
            pass
    return k.strip()


def get(path, params):
    url = f"{API}{path}?" + urllib.parse.urlencode(params, doseq=True)
    for attempt in range(5):
        time.sleep(6)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT, "X-API-KEY": key()})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                body = e.read().decode("utf-8", "replace")
                if "per day" in body or "/day" in body:
                    # The free tier allows 250 requests a day: stop, and resume from this page on the next run.
                    raise QuotaUsed(body)
                time.sleep(60 * (attempt + 1))  # over the per-minute limit: wait and try again
                continue
            if e.code in (401, 403):
                raise SystemExit(f"Open States refused the request ({e.code}): check the API key")
            time.sleep(10 * (attempt + 1))
        except Exception:
            time.sleep(10 * (attempt + 1))
    return None


def sessions():
    """Year -> Open States session id, for the regular sessions of the last three years (older ones: the bulk file)."""
    j = get("/jurisdictions/ocd-jurisdiction/country:us/state:az/government", {"include": "legislative_sessions"}) or {}
    out = {}
    for s in j.get("legislative_sessions") or []:
        if "regular" in s["identifier"] and (s.get("start_date") or "")[:4].isdigit():
            y = int(s["start_date"][:4])
            if y >= YEAR - 2:
                out[y] = s["identifier"]
    return out


def begun(year):
    """Whether a year's session has convened (the second Monday of January): one listed earlier is read when it's there
    but its first copy never holds Arizona off the site."""
    return date.today() >= date(year, 1, 1 + (0 - date(year, 1, 1).weekday()) % 7 + 7)


def session(year, sid):
    folder = os.path.join(DATA, str(year), "bills")
    # A session Open States lists before it has bills (2027's, from 2026-11): one request a run, and no folder until
    # its first prefiled bill, so no empty session shows.
    if year > YEAR and not os.path.isdir(folder):
        d = get("/bills", {"jurisdiction": "az", "session": sid, "per_page": 1})
        if not (d or {}).get("results"):
            print(f"{year} ({sid}): no bills prefiled yet", flush=True)
            return
    os.makedirs(folder, exist_ok=True)
    state_path = os.path.join(DATA, str(year), "state.json")
    try:
        state = json.load(open(state_path))
    except (OSError, ValueError):
        state = {}
    finished = state.get("complete") and year < YEAR
    if finished:
        return
    params = {"jurisdiction": "az", "session": sid, "per_page": 20, "sort": "updated_asc",
              "include": ["sponsorships", "actions", "votes", "abstracts", "sources"]}
    started = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
    if state.get("complete") and state.get("since"):
        params["updated_since"] = (datetime.fromisoformat(state["since"]) - timedelta(hours=6)).isoformat(timespec="seconds")
    # A first copy too long for one run resumes where the last stopped (pages are in order of last update).
    page, got = (state.get("page", 1) if not state.get("complete") else 1), 0
    while True:
        d = get("/bills", dict(params, page=page))
        if d is None:
            INCOMPLETE.append(f"{year}:page{page}")
            break
        state["page"] = page
        for b in d.get("results") or []:
            num = b["identifier"].replace(" ", "")
            json.dump(b, open(os.path.join(folder, f"{num}.json"), "w"), ensure_ascii=False)
            got += 1
        if page >= (d.get("pagination") or {}).get("max_page", 1):
            state.update(complete=True, since=state.get("first_started") or started, page=1)
            state.pop("first_started", None)
            break
        if not state.get("complete"):
            state.setdefault("first_started", started)
            json.dump(state, open(state_path, "w"))
        page += 1
    json.dump(state, open(state_path, "w"))
    print(f"{year} ({sid}): {got} bills saved", flush=True)


def official_serving(year):
    """Whether the Legislature's own copy is serving the year, so Open States isn't asked for it (the owner, 2026-12-16:
    Open States only while the official downloads are failing, to keep the shared key's 250 a day for the states that
    need it): apps.azleg.gov's (states/az/fetch_azleg.py) when its bill list was read in the last day, or, for a year
    before this one, its copy is whole; else the web service's (states/az/fetch_service.py, the fallback since
    2026-12-18) when its copy is whole and its change list was read in the last day, or the year is past. After a day
    without either, this download takes the year up again as the last fallback."""
    from states.az import azleg_source as A
    fresh = lambda root: time.time() - A.last_read(year, root) < 86400
    if year < YEAR and (A.complete(year, A.APPS) or A.complete(year, A.SERVICE)):
        return True
    return fresh(A.APPS) or (A.complete(year, A.SERVICE) and fresh(A.SERVICE))


def main():
    if not key():
        raise SystemExit("No Open States API key (~/.openstates_api_key or OPENSTATES_API_KEY)")
    os.makedirs(DATA, exist_ok=True)
    listed = {}
    try:
        listed = sessions()
        for year, sid in sorted(listed.items(), reverse=True):  # the current session first
            if official_serving(year):
                print(f"{year} ({sid}): read from the Legislature (fetch_azleg.py, fetch_service.py); Open States not asked", flush=True)
                continue
            session(year, sid)
    except QuotaUsed as e:
        print(f"Open States' daily limit is used up ({e}); the next run continues")
        INCOMPLETE.append("daily limit")
    # The bill summaries' file names (states/az/summaries.py): the bulk files' years once, then the API's, after the bills
    # and within their own daily share. Never holds Arizona back.
    # 2025 on from the Legislature's web service first (states/az/legservice.py); Open States only for the years it
    # couldn't bring up to date this run.
    served = set()
    try:
        years = set(listed) | {int(n) for n in os.listdir(DATA) if n.isdigit() and os.path.isdir(os.path.join(DATA, n, "bills"))}
        served = S.service_index(years, partial=served)
    except S.LS.Stop as e:
        print(f"az summaries: web service not used ({str(e)[:160]}); Open States' documents instead", flush=True)
    except Exception as e:
        print(f"az summaries: web service failed ({type(e).__name__}: {str(e)[:160]}); Open States' documents instead", flush=True)
    try:
        S.bulk_index(openstates_bulk.fetch)
        if "daily limit" not in INCOMPLETE:
            S.api_index(get, listed, skip=served)
    except (QuotaUsed, S.Stop) as e:
        print(f"az summaries: stopped for today ({str(e)[:120]}); the next run continues", flush=True)
    except Exception as e:
        print(f"az summaries: file names not listed ({type(e).__name__}: {e})", flush=True)
    try:
        body = OP.download("az")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
        if not body:
            raise ValueError("GitHub's copy didn't download")
        open(os.path.join(DATA, "openstates_people.csv"), "wb").write(body)
    except Exception as e:
        print(f"people: {e}; kept the last copy")
    marker = os.path.join(DATA, "incomplete")
    # Only a session whose first copy isn't whole keeps Arizona off the site: a failed page or the daily limit during a
    # later run's update keeps the saved bills (the next run asks again from the same time).
    if INCOMPLETE:
        print(f"not read this run: {' '.join(INCOMPLETE)}")
    if any((not os.path.exists(os.path.join(DATA, str(y), "state.json")) or
            not json.load(open(os.path.join(DATA, str(y), "state.json"))).get("complete")) and not official_serving(y)
           for y in range(YEAR - 2, YEAR + 1) if begun(y)):
        INCOMPLETE.append("first copy")
        open(marker, "w").write(" ".join(INCOMPLETE) + "\n")
    elif os.path.exists(marker):
        os.remove(marker)


if __name__ == "__main__":
    main()

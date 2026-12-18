"""Requests to legislature.vermont.gov for Vermont's own readers (journals.py, members.py, agendas.py; 2026-12-18).

robots.txt (read 2026-12-18): "Crawl-delay: 30", and only four status-page loaders barred (/bill/loadBillDetailedStatus/,
/bill/loadBillRollCalls/, /bill/loadBillRollCallDetails/, /bill/loadBillsIntroduced/), none of which is asked for here.
One request every 30.5 seconds, counted from the start of the process too (the job's scripts run one after another,
each its own process), identified as statebilltracker.org only. `get()` sends If-Modified-Since when given the saved
Last-Modified, so a journal or agenda read again costs the server a 304.
"""
import os, sys, time, urllib.error, urllib.request

SITE = "https://legislature.vermont.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
GAP = 30.5
BARRED = ("/bill/loadBillDetailedStatus/", "/bill/loadBillRollCalls/", "/bill/loadBillRollCallDetails/",
          "/bill/loadBillsIntroduced/")
_LAST = [time.time()]  # (the script before may have just asked: the delay counts from the start)


class Refused(RuntimeError):
    """The site said no (403, 429, 503): stop for this run."""


def get(path, since=None):
    """(status, body, Last-Modified) for a path on the site: 200 with the body, 304 when unchanged since `since`, 404, or
    (None, None, None) when the site couldn't be reached. Raises Refused on 403, 429 or 503."""
    if any(path.startswith(b) for b in BARRED):
        raise ValueError(f"robots.txt bars {path}")
    wait = _LAST[0] + GAP - time.time()
    if wait > 0:
        time.sleep(wait)
    headers = {"User-Agent": AGENT}
    if since:
        headers["If-Modified-Since"] = since
    try:
        with urllib.request.urlopen(urllib.request.Request(SITE + path, headers=headers), timeout=120) as r:
            body = r.read()
            return r.status, body, r.headers.get("Last-Modified")
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return 304, None, since
        if e.code in (403, 429, 503):
            raise Refused(f"HTTP {e.code} for {path}")
        return e.code, None, None
    except (urllib.error.URLError, OSError) as e:
        print(f"vt site: {path}: {e}", file=sys.stderr)
        return None, None, None
    finally:
        _LAST[0] = time.time()


def left(stop):
    """True while another request fits before `stop` (a time)."""
    return time.time() + GAP < stop

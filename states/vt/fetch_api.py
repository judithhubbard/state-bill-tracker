#!/usr/bin/env python3
"""Download Vermont's bills from the Legislature's own API (legislature.vermont.gov/api/v1/), with the key its IT office
gave the owner (2026-11-30; ~/.vt_api_key, or the VT_API_KEY variable in GitHub's runs; sent as "Authorization: Bearer
<key>", never printed). The API has two endpoints (its spec: /swagger/api/v1/swagger.json):

- bill/list?Biennium=2026: every bill of the biennium in one answer (about 1 MB for 2025-26's 1,288): number, title,
  Act number, Passed, Vetoed and the last action with its day. Read every run for a running biennium, once a day for a
  finished one.
- bill/id?Biennium=2026&billId=H.141: one bill: its whole history (the journals' lines, LegiScan's copy of which this
  replaces), sponsors, roll-call totals and every document it has (the Act summary, the vetoed bill summary).
  Read when the bill's list entry differs from the one its saved copy was read for (`listed`), or it was never read;
  a law or vetoed bill without its summary among the documents is read again weekly for a year (the summaries come
  weeks after the act).

Bienniums: each two-year session in the window (states/window.py) by its second year ("2024" is 2023-24), and the next
one from November of an even year, once the API answers for it. One request a second, newest biennium first and the
most recently changed bills first, within --minutes (the rest come next run: each bill file keeps the list entry it was
read for, so an interrupted run resumes). The first copy is about 3,000 bills (about an hour, so a few runs).

Into data/vt/api/<biennium>/: list.json (the last list, rewritten only when it changes), last_checked (when it was
read), bills/<H.141>.json ({"listed": the list
entry, "read": time, "bill": the API's record}).
Usage: python3 states/vt/fetch_api.py [--minutes N] [biennium ...]
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W
from states.vt import profile as P

API = "https://legislature.vermont.gov/api/v1"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DELAY = 1.0
ROOT = os.path.join(P.DATA, "api")
DAY = 86400
WEEK = 7 * DAY
STARTED = time.time()


def key():
    k = os.environ.get("VT_API_KEY")
    if not k:
        p = os.path.expanduser("~/.vt_api_key")
        k = open(p).read().strip() if os.path.exists(p) else ""
    return k


_LAST = [0.0]


def get(path, params):
    """The API's JSON answer, or raises. One request a second."""
    wait = _LAST[0] + DELAY - time.time()
    if wait > 0:
        time.sleep(wait)
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {KEY}", "User-Agent": AGENT,
                                               "Accept": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                _LAST[0] = time.time()
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            _LAST[0] = time.time()
            if e.code in (400, 401, 403, 404) or attempt == 2:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            _LAST[0] = time.time()
            if attempt == 2:
                raise
        time.sleep(10 * (attempt + 1))


def read_json(path, default=None):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def bienniums(today=None):
    """[(biennium, running)], newest first: "2026" for 2025-26."""
    today = today or date.today()
    y = today.year
    out = []
    for first in range(W.first_session(today=today), y + 1, 2):
        b = first + 1
        out.append((str(b), b >= y))
    # The next General Assembly's bills, once they're numbered (prefiling: November of an even year).
    if y % 2 == 0 and today.month >= 11:
        out.append((str(y + 2), True))
    return sorted(out, reverse=True)


def flat(answer):
    """The list's bills (the API nests them in a list of lists)."""
    out = []
    for g in answer.get("bills") or []:
        out.extend(g if isinstance(g, list) else [g])
    return [b for b in out if isinstance(b, dict) and b.get("BillNumber")]


def mdy(s):
    try:
        m, d, y = (int(x) for x in (s or "").split("/"))
        return f"{y:04d}-{m:02d}-{d:02d}"
    except ValueError:
        return ""


def lacks_summary(saved):
    """A law or vetoed bill whose documents don't yet include Legislative Counsel's summary of it."""
    lst, docs = saved.get("listed") or {}, (saved.get("bill") or {}).get("Documents") or {}
    if lst.get("ActNo"):
        return "summary" not in docs
    if lst.get("Vetoed"):
        return not any("Vetoed Bill Summary" in str(v) for v in docs.values())
    return False


def main(argv):
    minutes = None
    if "--minutes" in argv:
        i = argv.index("--minutes")
        minutes = float(argv[i + 1])
        del argv[i:i + 2]
    limit = STARTED + minutes * 60 if minutes else None
    want = set(argv)
    now = time.time()
    plan = []
    for bien, running in bienniums():
        if want and bien not in want:
            continue
        folder = os.path.join(ROOT, bien)
        old = read_json(os.path.join(folder, "list.json"), {}) or {}
        checked = read_json(os.path.join(folder, "last_checked"), 0) or 0
        if running or now - checked > DAY or not old.get("bills"):
            try:
                bills = flat(get("bill/list", {"Biennium": bien}))
            except urllib.error.HTTPError as e:
                # A biennium the API doesn't know yet answers 400 (or 500: "2028" from November 2026).
                print(f"vt api {bien}: list not read (HTTP {e.code})", file=sys.stderr)
                continue
            except Exception as e:
                print(f"vt api {bien}: list not read ({e})", file=sys.stderr)
                return 1
            if not bills:
                print(f"vt api {bien}: no bills listed", file=sys.stderr)
                continue
            # (Rewritten only when it changed, so a quiet run leaves the build's hash alone: state_hash.py skips files
            # named last_checked.)
            if old.get("bills") != bills:
                write_json(os.path.join(folder, "list.json"), {"bills": bills})
            write_json(os.path.join(folder, "last_checked"), int(time.time()))
        else:
            bills = old["bills"]
        todo = []
        for b in bills:
            num = b["BillNumber"]
            saved = read_json(os.path.join(folder, "bills", f"{num}.json"))
            if not saved:
                why = "new"
            elif saved.get("listed") != b:
                why = "changed"
            elif lacks_summary(saved) and now - (saved.get("read") or 0) > WEEK and \
                    mdy((b.get("LastRecordedAction") or {}).get("StatusDate")) >= date.fromtimestamp(now - 400 * DAY).isoformat():
                why = "summary"
            else:
                continue
            day = mdy((b.get("LastRecordedAction") or {}).get("StatusDate"))
            todo.append((why != "summary", day, bien, num, b))
        print(f"vt api {bien}: {len(bills)} bills listed, {len(todo)} to read", file=sys.stderr)
        plan.extend(todo)
    # Newest biennium first, then changed bills before summary checks, most recent action first.
    plan.sort(key=lambda t: (t[2], t[0], t[1]), reverse=True)
    n = failed = 0
    for _, _, bien, num, listed in plan:
        if limit and time.time() > limit:
            break
        try:
            ans = get("bill/id", {"Biennium": bien, "billId": num})
        except Exception as e:
            failed += 1
            print(f"vt api {bien} {num}: {e}", file=sys.stderr)
            if failed >= 5:
                print("vt api: five bills failed; stopping here (the rest next run)", file=sys.stderr)
                break
            continue
        rec = next((b for b in (ans.get("bills") or []) if isinstance(b, dict) and b.get("BillNumber") == num), None)
        if not rec:
            failed += 1
            print(f"vt api {bien} {num}: no record in the answer", file=sys.stderr)
            continue
        write_json(os.path.join(ROOT, bien, "bills", f"{num}.json"), {"listed": listed, "read": int(time.time()), "bill": rec})
        n += 1
        if n % 250 == 0:
            print(f"vt api: {n} of {len(plan)} bills read", file=sys.stderr)
    print(f"vt api: read {n} bills, {failed} failed; {max(0, len(plan) - n - failed)} left for later runs", file=sys.stderr)
    mark_incomplete()
    return 0


def mark_incomplete():
    """data/vt/incomplete (build_site.sh leaves the state off the site while it's there; legiscan.py wrote it until
    Vermont left its command on 2026-12-18) only while no biennium of this year or last has a saved list: a new
    biennium with no bills yet, or a failed refresh, never holds the state off (the last copy stays)."""
    path = os.path.join(P.DATA, "incomplete")
    have = [b for b, _ in bienniums() if W.recent(int(b) - 1) or W.recent(int(b))
            if (read_json(os.path.join(ROOT, b, "list.json"), {}) or {}).get("bills")]
    if have:
        if os.path.exists(path):
            os.remove(path)
    else:
        os.makedirs(P.DATA, exist_ok=True)
        with open(path, "w") as f:
            f.write("no biennium's bill list saved yet\n")
        print("VT: incomplete (no biennium's bill list saved yet)", file=sys.stderr)


KEY = key()

if __name__ == "__main__":
    if not KEY:
        sys.exit("vt api: no key (VT_API_KEY or ~/.vt_api_key)")
    sys.exit(main(sys.argv[1:]))

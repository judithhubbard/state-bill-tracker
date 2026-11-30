#!/usr/bin/env python3
"""Every print of each year's Article VII budget bills (2026-11-30, the owner): the governor's bills as introduced, the
30-day amendments, each house's one-house print and the final one, with each print's day and act clause (its Parts'
subjects), for states/ny/money.py's budget_prints() and in_budget(): "A similar measure is in the governor's budget".

fetch_bills.py keeps only a bill's active print, so this asks the Senate's API for each budget bill once more
(/api/3/bills/<session>/<print>?view=no_fulltext, about 50 KB), and only when the bill has a print the saved copy lacks:
about 10 Article VII bills a year, Senate and Assembly. Requests are 2 seconds apart.

Writes data/ny/budget_prints_<session>.json.gz: {"session", "bills": {"S3006": {"chamber", "prints": {"": [day, act clause],
"A": [...], ...}}}}, about 110 KB a session. Kept in git (the starting point when the Actions cache is empty; .gitignore) and in
the New York job's cache (data/ny, .github/states.json).

Usage: python3 states/ny/budget_prints.py <session>   (run by states/ny/fetch.py after the bills)
API key from NYSENATE_API_KEY, else ~/.nysenate_api_key.
"""
import gzip, json, os, sys, time, urllib.parse, urllib.request

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA = os.path.join(HERE, "data")


def path(session):
    return os.path.join(DATA, "ny", f"budget_prints_{session}.json.gz")


def load(session):
    try:
        return json.load(gzip.open(path(session), "rt"))
    except (OSError, ValueError):
        return {"session": session, "bills": {}}


def bills(session):
    p = os.path.join(DATA, f"bills_{session}.json")
    d = json.load(open(p)) if os.path.exists(p) else json.load(gzip.open(p + ".gz", "rt"))
    b = d["bills"]
    return b.values() if isinstance(b, dict) else b


def article7(b):
    """An Article VII bill: flagged as a budget bill, with Parts."""
    return b.get("budget") and "(Part " in (b.get("actClause") or "")


def fetch(session, num, key):
    q = urllib.parse.urlencode({"key": key, "view": "no_fulltext"})
    url = f"https://legislation.nysenate.gov/api/3/bills/{session}/{num}?{q}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                d = json.load(r)
            if d.get("success"):
                return d["result"]
        except Exception as e:  # (never print the address: it carries the key)
            print(f"  {num}: retry {attempt + 1} ({type(e).__name__})", file=sys.stderr)
        time.sleep(5 * (attempt + 1))
    return None


def main():
    session = int(sys.argv[1])
    key = os.environ.get("NYSENATE_API_KEY") or open(os.path.expanduser("~/.nysenate_api_key")).read().strip()
    saved = load(session)
    asked = 0
    for b in bills(session):
        if not article7(b):
            continue
        num, have = b["printNo"], saved["bills"].get(b["printNo"], {}).get("prints", {})
        if (b.get("activeVersion") or "") in have:
            continue
        if asked:
            time.sleep(2)
        asked += 1
        r = fetch(session, num, key)
        if not r:
            print(f"  {num}: not read; the last copy is kept", file=sys.stderr)
            continue
        prints = {v: [a.get("publishDate"), a.get("actClause") or ""] for v, a in (r["amendments"]["items"] or {}).items()}
        saved["bills"][num] = {"chamber": b.get("chamber"), "prints": dict(sorted(prints.items()))}
        print(f"  {num}: prints {', '.join(v or '(original)' for v in sorted(prints))}", file=sys.stderr)
    if asked:
        saved["bills"] = dict(sorted(saved["bills"].items()))
        # (mtime=0: the same contents make the same file, so the cache sees no change.)
        with gzip.GzipFile(path(session) + ".tmp", "wb", mtime=0) as f:
            f.write(json.dumps(saved, ensure_ascii=False, indent=0).encode())
        os.replace(path(session) + ".tmp", path(session))
    print(f"budget prints {session}: {asked} requests, {len(saved['bills'])} bills", file=sys.stderr)


if __name__ == "__main__":
    main()

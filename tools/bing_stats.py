#!/usr/bin/env python3
"""Bing's search numbers for statebilltracker.org (2026-12-15, the owner): which searches showed the site, which pages,
how often clicked, from Bing Webmaster Tools' API. The key is in ~/.bing_webmaster_key (or BING_WEBMASTER_KEY); never
printed. `python3 tools/bing_stats.py [--days 30]`."""
import json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

SITE = "https://statebilltracker.org/"
API = "https://ssl.bing.com/webmaster/api.svc/json/"


def key():
    k = os.environ.get("BING_WEBMASTER_KEY")
    if not k:
        try:
            k = open(os.path.expanduser("~/.bing_webmaster_key")).read().strip()
        except OSError:
            sys.exit("no key: ~/.bing_webmaster_key or BING_WEBMASTER_KEY")
    return k


def call(method, **args):
    q = urllib.parse.urlencode({"siteUrl": SITE, "apikey": key(), **args})
    req = urllib.request.Request(f"{API}{method}?{q}", headers={"User-Agent": "statebilltracker.org stats"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r).get("d")
    except urllib.error.HTTPError as e:
        sys.exit(f"{method}: HTTP {e.code} {e.read()[:200]!r}")


def day(s):
    """Bing's "/Date(1765756800000-0800)/" -> "2026-12-15"."""
    m = re.search(r"\((\d+)", s or "")
    return datetime.fromtimestamp(int(m.group(1)) / 1000, timezone.utc).date().isoformat() if m else ""


def table(rows, name, n=25):
    rows = sorted(rows or [], key=lambda r: (-r.get("Impressions", 0), -r.get("Clicks", 0)))
    if not rows:
        # (The API gives searches and pages a week at a time, some days after the week ends; Bing's own pages show
        # them by day sooner: 2026-12-16, the dashboard listed 8 searches while the API had none.)
        print(f"\n{name}: none from the API yet (it reports them by week, some days late; Bing Webmaster Tools' Search Performance shows them sooner)")
        return
    print(f"\n{name}: {len(rows)}")
    for r in rows[:n]:
        pos = r.get("AvgImpressionPosition") or r.get("AvgClickPosition") or 0
        print(f"  {r.get('Impressions', 0):>6} shown  {r.get('Clicks', 0):>4} clicks  pos {pos:>5.1f}  {r.get('Query') or r.get('Page')}")


def main():
    days = int(sys.argv[sys.argv.index("--days") + 1]) if "--days" in sys.argv else 30
    since = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
    q = [r for r in call("GetQueryStats") or [] if day(r.get("Date")) >= since]
    p = [r for r in call("GetPageStats") or [] if day(r.get("Date")) >= since]
    t = call("GetRankAndTrafficStats") or []
    t = [r for r in t if day(r.get("Date")) >= since]
    print(f"Bing, last {days} days: {sum(r.get('Impressions', 0) for r in t)} times shown, {sum(r.get('Clicks', 0) for r in t)} clicks")
    for r in sorted(t, key=lambda r: day(r.get("Date"))):
        if r.get("Impressions") or r.get("Clicks"):
            print(f"  {day(r.get('Date'))}: {r.get('Impressions', 0)} shown, {r.get('Clicks', 0)} clicks")
    table(q, "Searches")
    table(p, "Pages")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Requests by host name, day by day (the owner, 2026-12-24: how much of the crawling came in at www., before the www
redirect rule of 2026-12-23?). Read-only: one Cloudflare analytics query a day back, counts only (no addresses).
Run on GitHub (.github/workflows/cf-hosts.yml), where the token is. Usage: python3 tools/cf_hosts.py [DAYS]
"""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.cloudflare.com/client/v4/graphql"
Q = """query($zone: String!, $since: Time!, $until: Time!) {
  viewer { zones(filter: {zoneTag: $zone}) {
    httpRequestsAdaptiveGroups(limit: 100, orderBy: [count_DESC], filter: {datetime_geq: $since, datetime_lt: $until}) {
      count dimensions { clientRequestHTTPHost verifiedBotCategory edgeResponseStatus } } } } }"""


def main():
    token, zone = os.environ["CLOUDFLARE_API_TOKEN"], os.environ["CLOUDFLARE_ZONE_ID"]
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    lines = ["| Day (UTC) | statebilltracker.org | of it crawlers | www | of it crawlers | www redirected (301) |", "|---|---|---|---|---|---|"]
    for k in range(days, -1, -1):
        a = today - timedelta(days=k)
        b = min(a + timedelta(days=1), datetime.now(timezone.utc).replace(microsecond=0))
        body = json.dumps({"query": Q, "variables": {"zone": zone, "since": a.isoformat(), "until": b.isoformat()}}).encode()
        req = urllib.request.Request(API, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        try:
            d = json.loads(urllib.request.urlopen(req, timeout=60).read())
            rows = d["data"]["viewer"]["zones"][0]["httpRequestsAdaptiveGroups"]
        except Exception as e:
            lines.append(f"| {a:%Y-%m-%d} | not available: {str(e)[:80]} {str(d.get('errors') if 'd' in dir() else '')[:120]} | | | | |")
            continue
        c = {"root": 0, "rootbot": 0, "www": 0, "wwwbot": 0, "www301": 0}
        for r in rows:
            h, bot, st = r["dimensions"]["clientRequestHTTPHost"], r["dimensions"]["verifiedBotCategory"], r["dimensions"]["edgeResponseStatus"]
            key = "www" if h.startswith("www.") else "root" if h == "statebilltracker.org" else None
            if not key:
                continue
            c[key] += r["count"]
            if bot:
                c[key + "bot"] += r["count"]
            if key == "www" and st == 301:
                c["www301"] += r["count"]
        lines.append(f"| {a:%Y-%m-%d} | {c['root']:,} | {c['rootbot']:,} | {c['www']:,} | {c['wwwbot']:,} | {c['www301']:,} |")
    out = "## Requests by host\n\n" + "\n".join(lines) + "\n\n(Cloudflare's adaptive sampling: counts are estimates.)\n"
    print(out)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(out)


main()

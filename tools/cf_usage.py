"""How many times the account's Workers and Pages Functions ran in the last 24 hours (2026-11-28, the owner's request).

The bill pages (/<st>/bill/<num>) are answered by the Pages project's Function (lists_pages/bill_worker.js). Cloudflare's
free plan allows about 100,000 runs a day across the account's Workers and Pages Functions together (the state-lists,
state-cron and state-ga-relay Workers too); past that, those addresses fail until 00:00 UTC. Search engines reading every
bill page could approach it. This reads the counts from Cloudflare's GraphQL Analytics API and:
  - writes the day's count to the run's summary;
  - warns (summary and an annotation) above 30,000;
  - fails the run (GitHub emails the owner) above 70,000.
It needs CLOUDFLARE_ACCOUNT_ID and a CLOUDFLARE_API_TOKEN with the account permission "Account Analytics: Read". Without
that permission (or without the secrets) it says so in the summary and passes: it never holds up the site.
Usage: python3 tools/cf_usage.py   (CF_USAGE_MOCK=file.json reads a saved API answer instead, for testing)
"""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

WARN, FAIL, LIMIT, PROJECT, RATE = 30000, 70000, 100000, 80000, 50000
API = "https://api.cloudflare.com/client/v4/graphql"
# Pages Functions and Workers are counted in two datasets; each answers per script (the Pages project's Function has a
# script name of its own). Requests summed over the last 24 hours.
QUERY = """query($account: String!, $since: Time!, $until: Time!) {
  viewer { accounts(filter: {accountTag: $account}) {
    pages: pagesFunctionsInvocationsAdaptiveGroups(limit: 50, filter: {datetime_geq: $since, datetime_lt: $until}) {
      sum { requests errors } dimensions { scriptName } }
    workers: workersInvocationsAdaptive(limit: 50, filter: {datetime_geq: $since, datetime_lt: $until}) {
      sum { requests errors } dimensions { scriptName } }
  } } }"""


def summary(text):
    print(text, flush=True)
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def ask(hours=24, since=None):
    mock = os.environ.get("CF_USAGE_MOCK")
    if mock:
        return json.load(open(mock))
    token, account = os.environ.get("CLOUDFLARE_API_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    if not token or not account:
        return None
    until = datetime.now(timezone.utc).replace(microsecond=0)
    since = since or until - timedelta(hours=hours)
    body = json.dumps({"query": QUERY, "variables": {"account": account, "since": since.isoformat(),
                                                     "until": until.isoformat()}}).encode()
    req = urllib.request.Request(API, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return json.load(e)
        except ValueError:
            return {"errors": [{"message": f"HTTP {e.code}"}]}
    except (OSError, ValueError) as e:
        return {"errors": [{"message": f"{type(e).__name__}: {e}"}]}


def runs(d):
    """The runs in one answer of ask(), or None when it has none."""
    try:
        acc = d["data"]["viewer"]["accounts"][0]
    except (TypeError, KeyError, IndexError):
        return None
    return sum(int((g.get("sum") or {}).get("requests") or 0) for k in ("pages", "workers") for g in acc.get(k) or [])


def main():
    d = ask()
    if d is None:
        summary("Cloudflare runs: not checked (no CLOUDFLARE_API_TOKEN or CLOUDFLARE_ACCOUNT_ID).")
        return 0
    errors = [e.get("message", "") for e in d.get("errors") or []]
    accounts = (((d.get("data") or {}).get("viewer") or {}).get("accounts")) or []
    if not accounts:
        why = "; ".join(errors)[:300] or "no data"
        denied = any(w in why.lower() for w in ("not authorized", "authentication", "permission", "access"))
        summary("Cloudflare runs: not checked: " + (
            "the API token can't read analytics. Add the account permission \"Account Analytics: Read\" to the token "
            "saved as the CLOUDFLARE_API_TOKEN secret." if denied else why))
        return 0
    rows = []
    for kind in ("pages", "workers"):
        for g in accounts[0].get(kind) or []:
            rows.append((kind, (g.get("dimensions") or {}).get("scriptName") or "?", int((g.get("sum") or {}).get("requests") or 0)))
    total = sum(n for _, _, n in rows)
    top = ", ".join(f"{s} ({'Pages' if k == 'pages' else 'Worker'}) {n:,}" for k, s, n in sorted(rows, key=lambda x: -x[2])[:5])
    if errors:
        top += f" (partial: {'; '.join(errors)[:200]})"
    line = f"Cloudflare runs in the last 24 hours: {total:,} of the free plan's {LIMIT:,} a day" + (f": {top}" if top else "")
    summary(line)
    # (2026-12-14: scrapers took the day to 75% between two daily checks. The limit is per UTC day: today's count so far,
    # plus the last hour's rate to midnight, says where the day is heading; past PROJECT, the run fails and emails.)
    now = datetime.now(timezone.utc)
    today, hour = runs(ask(since=now.replace(hour=0, minute=0, second=0, microsecond=0))), runs(ask(hours=1))
    if today is not None and hour is not None:
        left = 24 - now.hour - now.minute / 60
        heading = int(today + hour * left)
        summary(f"Today (UTC) so far: {today:,}; last hour: {hour:,}; at that rate the day ends near {heading:,}.")
        # (Only when the current rate is itself too high, past RATE a day: a day already high from earlier hours, its
        # cause dealt with, would fail every run until midnight otherwise.)
        if heading > PROJECT and hour * 24 > RATE:
            print(f"::error::Cloudflare runs heading for {heading:,} today (limit {LIMIT:,}): {hour:,} in the last hour. "
                  "Tail the Function (docs/hosting.md, \"Scrapers posing as browsers\") and add the new networks to the rule.")
            return 1
    if total > FAIL and (hour is None or hour * 24 > RATE):
        print(f"::error::{line}. Bill pages stop working past {LIMIT:,} until 00:00 UTC: consider Workers Paid ($5 a month).")
        return 1
    if total > WARN:
        print(f"::warning::{line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

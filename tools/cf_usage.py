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
from zoneinfo import ZoneInfo

# Times in the messages are Eastern (2026-12-19, the owner). Cloudflare's day still runs midnight to midnight UTC: 7 p.m.
# to 7 p.m. Eastern (8 p.m. in summer).
ET = ZoneInfo("America/New_York")


def et(t):
    return t.astimezone(ET).strftime("%-I:%M %p").replace("AM", "a.m.").replace("PM", "p.m.")


def reset_et():
    return datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(ET).strftime("%-I %p").replace("AM", "a.m.").replace("PM", "p.m.")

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


# (2026-12-19: bill pages are stored copies since Dec 17 and cost nothing; the Function's runs are now the session and
# legislator pages, so these count the pages that aren't bill pages. Until then the alarm named the networks reading
# stored bill pages, and missed a scraper on session pages: the owner saw 61,000 before it said so.)
# The networks sending the most requests for other pages in the last hour (not verified crawlers such as Google's or Claude's
# search, and not requests a rule already blocked or challenged) (zone analytics: needs "Zone: Analytics: Read" on the
# token, else it says so), for the alarm's message: the culprit and the rule to paste (2026-12-14, the owner).
NETS = """query($zone: String!, $since: Time!, $until: Time!) {
  viewer { zones(filter: {zoneTag: $zone}) {
    httpRequestsAdaptiveGroups(limit: 2000, orderBy: [count_DESC], filter: {datetime_geq: $since, datetime_lt: $until,
      clientRequestPath_notlike: "%/bill/%", verifiedBotCategory: "",
      securityAction_notin: ["block", "managed_challenge", "challenge", "jschallenge"]}) {
      count dimensions { clientIP } } } } }"""
ZONE = os.environ.get("CLOUDFLARE_ZONE_ID", "")
# (The ASNs of the "Scraper networks" rule, deleted 2026-12-17 when bill pages became stored copies; kept for the record.
# An alarm now names a network that stands out on its own, for a narrow rule like Shock Hosting's: docs/hosting.md.)
RULE = [64249, 212238, 9009, 62874, 30058, 55470, 396356, 27411, 18779, 3257]


# Bill pages by network, browsers only (the Early Hints probes left out), as NETS counts other pages.
BILLNETS = NETS.replace('clientRequestPath_notlike: "%/bill/%", verifiedBotCategory: "",', 'clientRequestPath_like: "%/bill/%", userAgent_notlike: "%early hints%",')


def networks(query=None, addrs=None):
    """[(count, asn, name), ...] for the last hour's bill pages, or a reason it couldn't read them."""
    addrs = ADDRS if addrs is None else addrs
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token or not ZONE:
        return "no CLOUDFLARE_ZONE_ID"
    until = datetime.now(timezone.utc).replace(microsecond=0)
    body = json.dumps({"query": query or NETS, "variables": {"zone": ZONE, "since": (until - timedelta(hours=1)).isoformat(),
                                                    "until": until.isoformat()}}).encode()
    req = urllib.request.Request(API, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        if d.get("errors"):
            said = "Cloudflare said: " + "; ".join(e.get("message", "") for e in d["errors"])[:300]
            # (A field the plan doesn't offer: name the ones it does, to choose from.)
            if "does not have access to the field" in said:
                q = "query($zone: String!) { viewer { zones(filter: {zoneTag: $zone}) { settings { httpRequestsAdaptiveGroups { availableFields } } } } }"
                r2 = urllib.request.Request(API, data=json.dumps({"query": q, "variables": {"zone": ZONE}}).encode(), headers=req.headers)
                with urllib.request.urlopen(r2, timeout=30) as r:
                    s = json.load(r)
                try:
                    said += " | fields offered: " + ", ".join(s["data"]["viewer"]["zones"][0]["settings"]["httpRequestsAdaptiveGroups"]["availableFields"])
                except Exception:
                    said += " | " + json.dumps(s)[:600]
            return said
        rows = d["data"]["viewer"]["zones"][0]["httpRequestsAdaptiveGroups"]
    except Exception as e:
        return f"couldn't read them ({type(e).__name__}; the token may need Zone Analytics: Read)"
    # (The free plan reports visitors' addresses, not their networks: each address's network from iptoasn.com's public
    # table, downloaded weekly by the workflow (CF_ASN_DB) and read here, so no address leaves the run.)
    table = asn_table()
    if table is None:
        return "no network table (CF_ASN_DB)"
    by = {}
    for g in rows:
        asn, name = asn_of(table, g["dimensions"]["clientIP"])
        c = by.setdefault(asn, [0, asn, name])
        c[0] += g["count"]
        # (How many addresses each network's requests came from (2026-12-16): a few, and a per-address rate limit
        # stops them; thousands, a scraper renting home connections. Counted only: no address is printed.)
        addrs[asn] = addrs.get(asn, 0) + 1
    return sorted((tuple(v) for v in by.values()), reverse=True)


ADDRS = {}
# The last hour's bill pages by browser name (user agent), the same filter as NETS (2026-12-16).
AGENTS = NETS.replace("count dimensions { clientIP }", "count dimensions { userAgent }").replace("limit: 2000", "limit: 8")


# The last hour's requests of every kind by address (2026-12-25: the networks named on other pages made a few hundred of
# 4,000 runs an hour, so which addresses make the runs): all requests, challenged ones and bill pages included.
PATHS = """query($zone: String!, $since: Time!, $until: Time!) {
  viewer { zones(filter: {zoneTag: $zone}) {
    httpRequestsAdaptiveGroups(limit: 5000, orderBy: [count_DESC], filter: {datetime_geq: $since, datetime_lt: $until}) {
      count dimensions { clientRequestPath securityAction } } } } }"""


def paths():
    """[(count, kind), ...] for the last hour, by kind of address, or a reason it couldn't read them."""
    import re
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token or not ZONE:
        return "no CLOUDFLARE_ZONE_ID"
    until = datetime.now(timezone.utc).replace(microsecond=0)
    body = json.dumps({"query": PATHS, "variables": {"zone": ZONE, "since": (until - timedelta(hours=1)).isoformat(),
                                                     "until": until.isoformat()}}).encode()
    req = urllib.request.Request(API, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        if d.get("errors"):
            return "Cloudflare said: " + "; ".join(e.get("message", "") for e in d["errors"])[:300]
        rows = d["data"]["viewer"]["zones"][0]["httpRequestsAdaptiveGroups"]
    except Exception as e:
        return f"couldn't read them ({type(e).__name__})"
    by, top = {}, {}
    for g in rows:
        path, act = g["dimensions"]["clientRequestPath"] or "/", g["dimensions"].get("securityAction") or ""
        if re.search(r"/bill/", path):
            kind = "bill pages"
        elif re.search(r"\.(js|css|json|png|jpg|webp|svg|ico|gz|txt|xml|woff2?)$", path):
            kind = "files (." + path.rsplit(".", 1)[1] + ")"
        else:
            kind = "pages"
        if act in ("block", "managed_challenge", "challenge", "jschallenge"):
            kind += " (challenged)"
        by[kind] = by.get(kind, 0) + g["count"]
        if kind == "pages":
            top[path] = top.get(path, 0) + g["count"]
    PAGES[:] = sorted(((c, p) for p, c in top.items()), reverse=True)[:8]
    return sorted(((c, k) for k, c in by.items()), reverse=True)


PAGES = []
# Bill pages by browser name: the crawlers named in "Stored bill pages" get the built page, a Function run each.
BILLAGENTS = """query($zone: String!, $since: Time!, $until: Time!) {
  viewer { zones(filter: {zoneTag: $zone}) {
    httpRequestsAdaptiveGroups(limit: 8, orderBy: [count_DESC], filter: {datetime_geq: $since, datetime_lt: $until,
      clientRequestPath_like: "%/bill/%"}) {
      count dimensions { userAgent } } } } }"""


def agents(query=None):
    """[(count, user agent), ...] for the last hour's bill pages, or a reason it couldn't read them."""
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token or not ZONE:
        return "no CLOUDFLARE_ZONE_ID"
    until = datetime.now(timezone.utc).replace(microsecond=0)
    body = json.dumps({"query": query or AGENTS, "variables": {"zone": ZONE, "since": (until - timedelta(hours=1)).isoformat(),
                                                      "until": until.isoformat()}}).encode()
    req = urllib.request.Request(API, data=body, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r)
        if d.get("errors"):
            return "Cloudflare said: " + "; ".join(e.get("message", "") for e in d["errors"])[:300]
        return [(g["count"], g["dimensions"]["userAgent"]) for g in d["data"]["viewer"]["zones"][0]["httpRequestsAdaptiveGroups"]]
    except Exception as e:
        return f"couldn't read them ({type(e).__name__})"


def asn_table():
    """(starts, rows) from iptoasn.com's ip2asn-v4.tsv.gz (range_start range_end AS_number country AS_description), or None."""
    import gzip, ipaddress
    path = os.environ.get("CF_ASN_DB")
    if not path or not os.path.exists(path):
        return None
    starts, rows = [], []
    with gzip.open(path, "rt", encoding="utf-8", errors="replace") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 5 and p[2] != "0":
                starts.append(int(ipaddress.IPv4Address(p[0])))
                rows.append((int(ipaddress.IPv4Address(p[1])), int(p[2]), p[4]))
    return starts, rows


def asn_of(table, ip):
    import bisect, ipaddress
    try:
        n = int(ipaddress.IPv4Address(ip))
    except ValueError:
        return 0, "IPv6 addresses"
    starts, rows = table
    i = bisect.bisect_right(starts, n) - 1
    if i >= 0 and n <= rows[i][0]:
        return rows[i][1], rows[i][2]
    return 0, "unknown network"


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
    td = ask(since=now.replace(hour=0, minute=0, second=0, microsecond=0))
    today, hour = runs(td), runs(ask(hours=1))
    # (Today's count by script, to set beside the dashboard's "Requests today": 2026-12-25 the watch read 9,110 where the
    # dashboard said 5,119.)
    try:
        acc = td["data"]["viewer"]["accounts"][0]
        summary("Today by script: " + ", ".join(f"{(g.get('dimensions') or {}).get('scriptName')} ({k}) {int((g.get('sum') or {}).get('requests') or 0):,}"
                                               f" ({int((g.get('sum') or {}).get('errors') or 0):,} errors)" for k in ("pages", "workers") for g in acc.get(k) or []))
    except (TypeError, KeyError, IndexError):
        pass
    if today is not None and hour is not None:
        left = 24 - now.hour - now.minute / 60
        heading = int(today + hour * left)
        summary(f"Cloudflare's day so far (since {reset_et()} Eastern): {today:,}; last hour: {hour:,}; at that rate the day ends near {heading:,}.")
        # (Only when the current rate is itself too high, past RATE a day: a day already high from earlier hours, its
        # cause dealt with, would fail every run until midnight otherwise.)
        # (The steps below send the emails, once each; this line only reports the pace, as every 30 minutes would
        # otherwise email again and again.)
        if heading > PROJECT and hour * 24 > RATE:
            print(f"::warning::Heading for {heading:,} today at the last hour's rate.")
            # (And once a day, an email: the steps alone said "50%" and nothing while the pace took the day toward 98,000,
            # 2026-12-19. Named: the networks and browser names now taking the runs.)
            if os.environ.get("CF_STEPS"):
                mark = os.environ.get("CF_STEPS_FILE") or "cf_steps.txt"
                day = now.strftime("%Y-%m-%d")
                try:
                    sent = set(open(mark).read().split())
                except OSError:
                    sent = set()
                # (Again, once, when the pace points past the limit itself: a second surge the same day sent nothing new
                # until the next step, 2026-12-25, the owner.)
                kind = "heading" if f"{day}:heading" not in sent else "limit" if heading > LIMIT and f"{day}:limit" not in sent else None
                if kind:
                    with open(mark, "a") as f:
                        f.write(f"{day}:{kind}\n")
                    nets, ags = networks(), agents()
                    top = "; ".join(f"{name} (ASN {asn}): {c:,}" for c, asn, name in nets[:4]) if isinstance(nets, list) else nets
                    tops = "; ".join(f"{c:,}: {a[:90]}" for c, a in ags[:3]) if isinstance(ags, list) else ags
                    print(f"::error::Cloudflare runs are heading for {heading:,} today ({today:,} by {et(now)} Eastern, {hour:,} in the "
                          f"last hour; the limit is {LIMIT:,}, until {reset_et()} Eastern). Most from: {top}. Browser names: {tops}.")
                    return 1
    # Steps of the day's allowance (2026-12-14, the owner: "check before we get to 75%: 25%, 50%"): the first run past
    # each step that day fails once (an email), naming the networks. (25% only before noon UTC: at that pace the day
    # passes 50,000; ordinary days pass 25,000 in the evening.) Once: the count 30 minutes ago was under the step.
    # (Each watch run's summary names the last hour's top networks on bill pages, so the lookup is seen working before
    # an email needs it.)
    if os.environ.get("CF_STEPS"):
        nets = networks()
        summary("Other pages (the Function's runs) in the last hour by network: " + ("; ".join(f"{name} (ASN {asn}): {c:,} from {ADDRS.get(asn, 0):,} addresses" for c, asn, name in nets[:6])
                                                              if isinstance(nets, list) else nets))
        ps = paths()
        summary("Every request in the last hour by kind: " + ("; ".join(f"{k} {c:,}" for c, k in ps[:10]) if isinstance(ps, list) else ps)
                + ("; most-read pages: " + "; ".join(f"{p[:60]} {c:,}" for c, p in PAGES) if PAGES else ""))
        bad = {}
        bn = networks(BILLNETS, bad)
        summary("Bill pages (browsers) in the last hour by network: " + ("; ".join(f"{name} (ASN {asn}): {c:,} from {bad.get(asn, 0):,} addresses" for c, asn, name in bn[:8])
                                                                    if isinstance(bn, list) else bn))
        fn = agents(BILLAGENTS.replace('clientRequestPath_like: "%/bill/%"}', 'clientRequestPath_like: "%/bill/%", cacheStatus: "dynamic"}'))
        summary("Bill pages the Function answered (not stored copies) in the last hour by browser name: " + ("; ".join(f"{c:,}: {a[:110]}" for c, a in fn[:8]) if isinstance(fn, list) else fn))
        bags = agents(BILLAGENTS)
        summary("Bill pages in the last hour by browser name: " + ("; ".join(f"{c:,}: {a[:110]}" for c, a in bags[:8]) if isinstance(bags, list) else bags))
        ags = agents()
        summary("Other pages in the last hour by browser name: " + ("; ".join(f"{c:,}: {a[:110]}" for c, a in ags[:6]) if isinstance(ags, list) else ags))
    # (The 30-minute watch alone, CF_STEPS=1, usage-watch.yml: a publish in the same half hour would email twice.)
    # (2026-12-18: GitHub ran the "every 30 minutes" watch every 4-7 hours, so "passed in the last half hour" never saw
    # 50,000 pass. Now each step emails once a day whenever it's first seen passed: the steps already sent are kept in
    # CF_STEPS_FILE (usage-watch.yml keeps it in the Actions cache, one file a UTC day).)
    if today is not None and os.environ.get("CF_STEPS"):
        mark = os.environ.get("CF_STEPS_FILE") or "cf_steps.txt"
        day = now.strftime("%Y-%m-%d")
        try:
            sent = set(open(mark).read().split())
        except OSError:
            sent = set()
        # (90%: past 75% nothing more was sent before bill pages stop at the limit; 2026-12-25, the owner.)
        for step in (90000, 75000, 50000, 25000):
            if step <= today and f"{day}:{step}" not in sent and (step > 25000 or now.hour < 12):
                with open(mark, "a") as f:
                    f.write("".join(f"{day}:{s}\n" for s in (90000, 75000, 50000, 25000) if s <= step))
                nets = networks()
                top = "; ".join(f"{name} (ASN {asn}): {c:,}" for c, asn, name in nets[:5]) if isinstance(nets, list) else nets
                new = [asn for c, asn, name in (nets if isinstance(nets, list) else []) if c >= 0.15 * max(hour or 1, 1) and asn]
                rule = ("(ip.src.asnum in {" + " ".join(str(a) for a in new) + "})") if new else ""
                summary(f"Other pages in the last hour by network: {top}")
                print(f"::error::Cloudflare runs passed {step * 100 // LIMIT}% of today's {LIMIT:,} ({today:,} by {et(now)} Eastern; "
                      f"{hour or 0:,} in the last hour). Top networks: {top}."
                      + (f" A network that stands out (look before blocking: a hosting company, not people?): a custom rule {rule}, Managed Challenge, as for Shock Hosting (docs/hosting.md)." if rule else " No new network stands out."))
                return 1
    if total > FAIL:
        print(f"::warning::{line}. Bill pages stop working past {LIMIT:,} until {reset_et()} Eastern.")
    if total > WARN:
        print(f"::warning::{line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

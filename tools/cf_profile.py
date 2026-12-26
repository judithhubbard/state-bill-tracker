"""A profile of the last hour's bill-page readers posing as browsers (2026-12-26, the owner: "can you tell what the scraper
might be?"): where they come from, what they read and in what order, how many addresses and browser names, and how they
ask. Read from Cloudflare's GraphQL Analytics API with the usage watch's token; written to the run's summary only.
Visitors' addresses are counted, never printed (their networks from the watch's table, as tools/cf_usage.py does).
Usage: python3 tools/cf_profile.py   (the usage watch's workflow, run with profile=true)
"""
import collections, json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(__file__))
import cf_usage as U

API = "https://api.cloudflare.com/client/v4/graphql"
ZONE = os.environ.get("CLOUDFLARE_ZONE_ID", "")
TOKEN = os.environ.get("CLOUDFLARE_API_TOKEN", "")
# Bill pages, not Cloudflare's own Early Hints checks, not verified crawlers (Google's, Bing's, ...).
FILTER = 'clientRequestPath_like: "%/bill/%", userAgent_notlike: "%early hints%", verifiedBotCategory: ""'


def say(line):
    print(line)
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out:
        with open(out, "a") as f:
            f.write(line + "\n\n")


def q(dims, limit=50, extra="", hours=1):
    until = datetime.now(timezone.utc).replace(microsecond=0)
    query = f"""query($zone: String!, $since: Time!, $until: Time!) {{ viewer {{ zones(filter: {{zoneTag: $zone}}) {{
      httpRequestsAdaptiveGroups(limit: {limit}, orderBy: [count_DESC], filter: {{datetime_geq: $since, datetime_lt: $until, {FILTER}{extra}}}) {{
        count dimensions {{ {dims} }} }} }} }} }}"""
    body = json.dumps({"query": query, "variables": {"zone": ZONE, "since": (until - timedelta(hours=hours)).isoformat(),
                                                     "until": until.isoformat()}}).encode()
    req = urllib.request.Request(API, data=body, headers={"Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        d = json.load(r)
    if d.get("errors"):
        raise RuntimeError("; ".join(e.get("message", "") for e in d["errors"])[:300])
    return [(g["count"], g["dimensions"]) for g in d["data"]["viewer"]["zones"][0]["httpRequestsAdaptiveGroups"]]


def section(name, fn):
    try:
        say(f"**{name}:** {fn()}")
    except Exception as e:
        say(f"**{name}:** couldn't read ({type(e).__name__}: {str(e)[:200]})")


def top(dim, n=10, limit=50):
    rows = q(dim, limit)
    return "; ".join(f"{str(d.get(dim) or '(none)')[:90]} {c:,}" for c, d in rows[:n])


def paths():
    rows = q("clientRequestPath", 5000)
    total = sum(c for c, _ in rows)
    st, sess, kind = collections.Counter(), collections.Counter(), collections.Counter()
    for c, d in rows:
        p = d["clientRequestPath"]
        m = re.match(r"^/([a-z]{2,3})/bill/(?:(\d{4})/)?([^/]+)", p)
        if not m:
            kind["other"] += c
            continue
        st[m.group(1)] += c
        sess[m.group(2) or "current"] += c
        kind["trailing slash" if p.endswith("/") else "no slash"] += c
    return (f"{total:,} requests to {len(rows):,} addresses (pages), {total / max(1, len(rows)):.1f} each. "
            f"States: {', '.join(f'{k} {v:,}' for k, v in st.most_common(12))}. Sessions: {', '.join(f'{k} {v:,}' for k, v in sess.most_common(6))}. "
            f"Form: {', '.join(f'{k} {v:,}' for k, v in kind.most_common())}.")


def addresses():
    rows = q("clientIP", 5000)
    per = sorted((c for c, _ in rows), reverse=True)
    total = sum(per)
    table = U.asn_table()
    nets = collections.Counter()
    if table is not None:
        for c, d in rows:
            asn, name = U.asn_of(table, d["clientIP"])
            nets[f"{name} ({asn})"] += 1
    v6 = sum(1 for _, d in rows if ":" in d["clientIP"])
    buckets = collections.Counter("1" if c == 1 else "2-5" if c <= 5 else "6-20" if c <= 20 else "21-100" if c <= 100 else "over 100" for c in per)
    return (f"{len(per):,} addresses ({v6:,} IPv6) made {total:,} requests; the busiest made {', '.join(map(str, per[:5]))}. "
            f"Pages per address: {', '.join(f'{k}: {buckets[k]:,}' for k in ('1', '2-5', '6-20', '21-100', 'over 100'))}. "
            f"Networks by number of addresses: {'; '.join(f'{k} {v}' for k, v in nets.most_common(8))}.")


def agents():
    rows = q("userAgent", 2000)
    total = sum(c for c, _ in rows)
    chrome = collections.Counter()
    for c, d in rows:
        m = re.search(r"Chrome/(\d+)", d["userAgent"] or "")
        chrome[m.group(1) if m else "not Chrome"] += c
    return (f"{len(rows):,} different browser names for {total:,} requests. By Chrome version: "
            f"{', '.join(f'{k} {v:,}' for k, v in sorted(chrome.items(), key=lambda x: -x[1])[:12])}.")


def sequence():
    # The busiest address's requests minute by minute: the order it reads pages in (the address itself not printed).
    rows = q("clientIP", 1)
    if not rows:
        return "none"
    ip = rows[0][1]["clientIP"]
    seq = q("datetimeMinute clientRequestPath userAgent", 60, extra=f', clientIP: "{ip}"')
    seq.sort(key=lambda x: x[1]["datetimeMinute"])
    uas = {d["userAgent"] for _, d in seq}
    return (f"{len(uas)} browser name(s); " + "; ".join(f"{d['datetimeMinute'][11:16]} {d['clientRequestPath']} ×{c}" for c, d in seq[:25]))


def main():
    if not (TOKEN and ZONE):
        say("No Cloudflare token or zone: nothing read.")
        return 0
    say("### Who reads bill pages (the last hour; browsers only: no Early Hints checks, no verified crawlers)")
    section("What they read", paths)
    section("Addresses", addresses)
    section("Browser names", agents)
    section("Countries", lambda: top("clientCountryName", 12))
    section("Referrers", lambda: top("clientRefererHost", 8))
    section("Protocol", lambda: top("clientRequestHTTPProtocol", 5))
    section("Answers", lambda: top("edgeResponseStatus", 6))
    section("Query strings", lambda: top("clientRequestQuery", 6))
    section("Cache", lambda: top("cacheStatus", 6))
    section("One address's order (the busiest)", sequence)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Reading the site's GoatCounter statistics (code `statebilltracker`, site_meta.GOATCOUNTER), shared by
tools/accuracy_check.py (it samples the most-starred bills first) and, later, "Most watched" (notes/todo.md).

The API (v0, read-only token: GOATCOUNTER_TOKEN, else ~/.goatcounter_token):
  GET https://statebilltracker.goatcounter.com/api/v0/stats/hits?start=…&end=…&limit=100[&include_paths=1,2,…]
  with "Authorization: Bearer <token>". It answers {"hits": [{path_id, path, count, event, stats: [per day]}],
  "more": bool}, most counted first; events (countUse() in tracker.html, home.html, yourbills.html) are paths too.
  There's no filter on the path's text (an unknown parameter is a 400), so every path is read: their ids are listed
  with GET paths?limit=200&after=<last id>, and their counts asked for a few dozen at a time with include_paths=
  (asking with exclude_paths= every id already seen grew the address until it failed with a 404). `count` is visitors, not clicks: GoatCounter counts
  one visitor's repeats of a path once per session, which also damps one person starring a bill over and over.
  Rate limit: a few requests a second; PAUSE between pages, and a 429 is waited out.

Stars: tracker.html, home.html and /your-bills/ send "starred/<st>/<num>" and "unstarred/<st>/<num>" (<num> is
baseNum() of the bill's first number) since 2026-11-30.

Usage: python3 tools/goatcounter.py [--days 30] [--min 5]   (prints stars, unstars and net per bill, by state)"""
import http.client, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

SITE = "https://statebilltracker.goatcounter.com/api/v0/"
PAUSE = 1.0
STAR = re.compile(r"(starred|unstarred)/([a-z]{2,3})/([A-Za-z0-9.\- ]+)$")


def token():
    tok = os.environ.get("GOATCOUNTER_TOKEN") or ""
    if not tok:
        try:
            tok = open(os.path.expanduser("~/.goatcounter_token")).read()
        except OSError:
            tok = ""
    return tok.strip()


CRAWLERS = SITE.replace("statebilltracker.", "statebilltracker-crawlers.")  # the crawler site (site_meta.counter_tag())


def crawler_token():
    """The crawler site's read key: GOATCOUNTER_CRAWLERS_TOKEN, else ~/.goatcounter_crawlers_token; "" without one."""
    tok = os.environ.get("GOATCOUNTER_CRAWLERS_TOKEN") or ""
    if not tok:
        try:
            tok = open(os.path.expanduser("~/.goatcounter_crawlers_token")).read()
        except OSError:
            tok = ""
    return tok.strip()


def get(query, tok, tries=3, site=None):
    """One API request; JSON back. Raises RuntimeError with GoatCounter's own error words. `site`: CRAWLERS for the
    crawler site."""
    req = urllib.request.Request((site or SITE) + query, headers={"Authorization": "Bearer " + tok, "Accept": "application/json"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read()[:200].decode("utf-8", "replace").strip()
            # (A 404 that is GoatCounter's HTML page, not its JSON error, is a passing hiccup: the readership page stopped on
            # one, 2026-12-21 19:07 UTC.)
            if (e.code == 429 or e.code >= 500 or (e.code == 404 and body.startswith("<"))) and i + 1 < tries:
                time.sleep(min(int(e.headers.get("Retry-After") or 0) or 5 * (i + 1), 60))
                continue
            raise RuntimeError(f"HTTP {e.code} {body or e.reason} ({query.split('?')[0]})") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as e:
            # (Also a connection dropped before any answer, http.client.RemoteDisconnected: the readership page stopped
            # on one, 2026-12-30 08:01 UTC, outside the outage handling, which reads "Connection" in the message.)
            if i + 1 < tries:
                time.sleep(5 * (i + 1))
                continue
            raise RuntimeError(f"Connection: {type(e).__name__}: {e}") from None


def span(days, now=None):
    """(start, end) of the last `days` days up to now, as the API wants them."""
    now = now or datetime.now(timezone.utc)
    return ((now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ"), now.strftime("%Y-%m-%dT%H:%M:%SZ"))


def path_ids(tok, site=None):
    """Every path's id ever counted, read with the API's own pager (GET paths?limit=200&after=<last id>)."""
    ids, after = [], None
    while True:
        d = get("paths?limit=200" + (f"&after={after}" if after else ""), tok, site=site)
        rows = d.get("paths") or []
        ids += [p["id"] for p in rows]
        if not d.get("more") or not rows:
            return ids
        after = rows[-1]["id"]
        time.sleep(PAUSE)


CHUNK = 40


def row(h):
    """One path's line from stats/hits, its visitors day by day too."""
    return {"id": h["path_id"], "path": h.get("path") or "", "title": h.get("title") or "",
            "event": bool(h.get("event")), "count": h.get("count") or 0,
            "days": {x["day"]: x.get("daily") or 0 for x in h.get("stats") or [] if x.get("daily")}}


def hit_rows(days=30, tok=None, now=None, start=None, end=None, site=None):
    """[{id, path, title, event, count, days: {day: visitors}}] for every path (pages and events) counted in the last
    `days` days, or from `start` to `end` (the API's "2026-12-14T14:00:00Z") when given; `site`: CRAWLERS for the
    crawler site.

    The paths are listed first (paths?after=…), then their counts asked for CHUNK ids at a time with include_paths=.
    The old way (exclude_paths= every id already seen) made the address longer each page until GoatCounter answered
    404; a chunk that still fails with a 404 is split in two."""
    tok = tok or token()
    if not tok:
        raise RuntimeError("no GOATCOUNTER_TOKEN")
    if not (start and end):
        start, end = span(days, now)
    out, todo = {}, []
    ids = path_ids(tok, site)
    todo = [ids[i:i + CHUNK] for i in range(0, len(ids), CHUNK)]
    while todo:
        part = todo.pop(0)
        time.sleep(PAUSE)
        try:
            d = get(f"stats/hits?start={start}&end={end}&limit=100&include_paths=" + ",".join(map(str, part)), tok, site=site)
        except RuntimeError as e:
            if str(e).startswith("HTTP 404") and len(part) > 1:
                todo[:0] = [part[:len(part) // 2], part[len(part) // 2:]]
                continue
            raise
        for h in d.get("hits") or []:
            out[h["path_id"]] = row(h)
    # (The paths pager misses some: it lists paths in the order of their text but pages with after=<id>, ids above
    # the last one, so ids between are skipped; visit/first and the stars went uncounted until 2026-12-13. The most
    # counted paths are also read straight from stats/hits, a page at a time, leaving out the ones already read on
    # earlier pages while the address stays short enough.)
    seen = []
    while True:
        time.sleep(PAUSE)
        d = get(f"stats/hits?start={start}&end={end}&limit=100" + ("&exclude_paths=" + ",".join(map(str, seen)) if seen else ""), tok, site=site)
        for h in d.get("hits") or []:
            seen.append(h["path_id"])
            out.setdefault(h["path_id"], row(h))
        if not d.get("more") or not d.get("hits") or len(seen) > 600:
            break
    return sorted(out.values(), key=lambda r: -r["count"])


def hits(days=30, tok=None, rows=None):
    """{path: count} for every path (pages and events) over the last `days` days, up to now."""
    out = {}
    for h in hit_rows(days, tok) if rows is None else rows:
        out[h["path"]] = out.get(h["path"], 0) + h["count"]
    return out


def stars(days=30, tok=None, counts=None):
    """{(st, num): {"starred": n, "unstarred": n, "net": n}} over the last `days` days (num upper case, no spaces)."""
    counts = hits(days, tok) if counts is None else counts
    out = {}
    for path, n in counts.items():
        m = STAR.match(path.lstrip("/"))
        if m:
            row = out.setdefault((m.group(2), m.group(3).replace(" ", "").upper()),
                                 {"starred": 0, "unstarred": 0, "net": 0})
            row[m.group(1)] += n
    for row in out.values():
        row["net"] = row["starred"] - row["unstarred"]
    return out


def most_starred(days=30, tok=None, counts=None):
    """{st: [num, ...]} bills with more stars than unstars, most net stars first (then most stars)."""
    by = {}
    for (st, num), r in stars(days, tok, counts).items():
        if r["net"] > 0:
            by.setdefault(st, []).append((-r["net"], -r["starred"], num))
    return {st: [num for *_, num in sorted(v)] for st, v in by.items()}


def main(a):
    days = int(a[a.index("--days") + 1]) if "--days" in a else 30
    least = int(a[a.index("--min") + 1]) if "--min" in a else 5
    counts = hits(days)
    s = stars(days, counts=counts)
    print(f"GoatCounter, last {days} days: {len(counts)} paths, {sum(counts.values())} visitor counts")
    print(f"  stars {sum(r['starred'] for r in s.values())}, unstars {sum(r['unstarred'] for r in s.values())}, "
          f"bills starred {sum(1 for r in s.values() if r['starred'])}, with {least}+ net "
          f"{sum(1 for r in s.values() if r['net'] >= least)}")
    by = {}
    for (st, num), r in s.items():
        by.setdefault(st, []).append((r["net"], r["starred"], r["unstarred"], num))
    for st in sorted(by):
        rows = sorted(by[st], reverse=True)
        print(f"  {st}: {sum(1 for r in rows if r[0] >= least)} with {least}+; "
              + ", ".join(f"{num} {net} ({st_}+/{un}-)" for net, st_, un, num in rows[:10]))


if __name__ == "__main__":
    main(sys.argv[1:])

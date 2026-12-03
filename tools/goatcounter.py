#!/usr/bin/env python3
"""Reading the site's GoatCounter statistics (code `statebilltracker`, site_meta.GOATCOUNTER), shared by
tools/accuracy_check.py (it samples the most-starred bills first) and, later, "Most watched" (notes/todo.md).

The API (v0, read-only token: GOATCOUNTER_TOKEN, else ~/.goatcounter_token):
  GET https://statebilltracker.goatcounter.com/api/v0/stats/hits?start=…&end=…&limit=100[&exclude_paths=1,2,…]
  with "Authorization: Bearer <token>". It answers {"hits": [{path_id, path, count, event, stats: [per day]}],
  "more": bool}, most counted first; events (countUse() in tracker.html, home.html, yourbills.html) are paths too.
  There's no filter on the path (an unknown parameter is a 400), so every path is read: the next page is asked for
  with exclude_paths= the ids already seen, until "more" is false. `count` is visitors, not clicks: GoatCounter counts
  one visitor's repeats of a path once per session, which also damps one person starring a bill over and over.
  Rate limit: a few requests a second; PAUSE between pages, and a 429 is waited out.

Stars: tracker.html, home.html and /your-bills/ send "starred/<st>/<num>" and "unstarred/<st>/<num>" (<num> is
baseNum() of the bill's first number) since 2026-11-30.

Usage: python3 tools/goatcounter.py [--days 30] [--min 5]   (prints stars, unstars and net per bill, by state)"""
import json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta, timezone

SITE = "https://statebilltracker.goatcounter.com/api/v0/"
PAUSE = 1.0
STAR = re.compile(r"(starred|unstarred)/([a-z]{2})/([A-Za-z0-9.\- ]+)$")


def token():
    tok = os.environ.get("GOATCOUNTER_TOKEN") or ""
    if not tok:
        try:
            tok = open(os.path.expanduser("~/.goatcounter_token")).read()
        except OSError:
            tok = ""
    return tok.strip()


def get(query, tok, tries=3):
    """One API request; JSON back. Raises RuntimeError with GoatCounter's own error words."""
    req = urllib.request.Request(SITE + query, headers={"Authorization": "Bearer " + tok, "Accept": "application/json"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read()[:200].decode("utf-8", "replace").strip()
            if (e.code == 429 or e.code >= 500) and i + 1 < tries:
                time.sleep(min(int(e.headers.get("Retry-After") or 0) or 5 * (i + 1), 60))
                continue
            raise RuntimeError(f"HTTP {e.code} {body or e.reason} ({query.split('?')[0]})") from None
        except (urllib.error.URLError, TimeoutError) as e:
            if i + 1 < tries:
                time.sleep(5 * (i + 1))
                continue
            raise RuntimeError(str(e)) from None


def hits(days=30, tok=None, max_pages=200):
    """{path: count} for every path (pages and events) over the last `days` days, up to now."""
    tok = tok or token()
    if not tok:
        raise RuntimeError("no GOATCOUNTER_TOKEN")
    now = datetime.now(timezone.utc)
    start = (now - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    end = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    seen, out = [], {}
    for page in range(max_pages):
        if page:
            time.sleep(PAUSE)
        q = f"stats/hits?start={start}&end={end}&limit=100"
        if seen:
            q += "&exclude_paths=" + ",".join(map(str, seen))
        d = get(q, tok)
        rows = d.get("hits") or []
        new = [h for h in rows if h.get("path_id") not in seen]
        for h in new:
            seen.append(h["path_id"])
            out[h.get("path") or ""] = out.get(h.get("path") or "", 0) + (h.get("count") or 0)
        if not d.get("more") or not new:
            return out
    raise RuntimeError(f"more than {max_pages} pages of paths")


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

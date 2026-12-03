#!/usr/bin/env python3
"""The headings of New York's laws, article by article and section by section (2026-12-03; notes/statute-links.md),
for states/ny/law_refs.py: the bill panel's "Laws it changes" ("Education Law § 7210  Certificates of authorization").

One request to the Senate's API per law, /api/3/laws/<law id> (the law's tree: every chapter, title, article and
section with its heading, no text; Education Law 850 KB), only for the laws the session's law codes name (about 100).
A law's tree is asked for again after a week (AGE: the Senate republishes a law's changes weekly at most). Sections
the tree leaves out though the Senate has them (Education Law § 3602-ee, universal pre-kindergarten: sections printed
with a "*", two versions in force, have no parent) are asked for one at a time, /api/3/laws/<law id>/<location>/, when
a bill amends or repeals one; each again after a week too (a section never found is remembered as "" and asked again
after a week). About 100 such sections in 2025-26.

Kept in data/ny/law_heads.json.gz (the New York job's Actions cache, not git): {"laws": {law id: {location: heading}},
"one": {"EDN/3602-EE": heading}, "asked": {law id or "EDN/3602-EE": unix time}}; law_refs.load_heads() merges the two.
Each run stops after FETCH_MINUTES (default 5); requests 1 second apart, so the first copy (about 100 trees, some of
them megabytes) fills in over a few runs. Run by states/ny/fetch.py on GitHub; from the owner's computer only with
--max (under 100 requests).

Usage: python3 states/ny/law_heads.py <session> [--only EDN,PBH] [--max N] [--from DIR]
(--from DIR: read trees saved earlier as DIR/<law id>.json instead of asking the API; no single sections.)
API key from NYSENATE_API_KEY, else ~/.nysenate_api_key (never printed: the request's address carries it).
"""
import gzip, json, os, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import law_refs as R  # noqa: E402

AGE = 7 * 86400


def tree_heads(tree):
    """{location id: heading} for a law's tree (the API's result.documents)."""
    out = {}

    def walk(n):
        if n.get("docType") in ("SECTION", "ARTICLE", "TITLE", "PART", "SUBPART", "RULE") and n.get("title"):
            out[n["locationId"]] = " ".join(n["title"].split())
        for c in (n.get("documents") or {}).get("items") or []:
            walk(c)
    walk(tree)
    return out


def ask(path):
    key = os.environ.get("NYSENATE_API_KEY") or open(os.path.expanduser("~/.nysenate_api_key")).read().strip()
    url = f"https://legislation.nysenate.gov/api/3/{path}?" + urllib.parse.urlencode({"key": key})
    req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return json.load(r).get("result")
    except urllib.error.HTTPError as e:
        # (The key is in the address: say only the path.)
        raise RuntimeError(f"{path}: HTTP {e.code}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"{path}: {e.reason}") from None


def load(path=R.HEADS):
    try:
        d = json.load(gzip.open(path, "rt"))
    except (OSError, ValueError):
        return {"laws": {}, "one": {}, "asked": {}}
    if "laws" not in d:  # (the first, flat copy: {law id: {location: heading}, "_asked": {...}})
        asked = d.pop("_asked", {})
        d = {"laws": d, "one": {}, "asked": asked}
    return d


def save(d, path=R.HEADS):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    # (mtime=0: the same contents make the same bytes, so the download's cache is saved only on a real change.)
    with open(tmp, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=9, mtime=0) as f:
        f.write(json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    os.replace(tmp, path)


def main(a):
    session = a[0]
    p = os.path.join(HERE, "data", f"bills_{session}.json")
    d = json.load(open(p)) if os.path.exists(p) else json.load(gzip.open(p + ".gz", "rt"))
    refs = [r for b in d["bills"] for r in R.parse(b.get("lawCode") or "") if r.get("law")]
    order = [k for k, _ in Counter(r["law"] for r in refs).most_common()]
    if "--only" in a:
        order = a[a.index("--only") + 1].split(",")
    most = int(a[a.index("--max") + 1]) if "--max" in a else 10_000
    src = a[a.index("--from") + 1] if "--from" in a else None
    H = load()
    now = time.time()
    stop = now + 60 * float(os.environ.get("FETCH_MINUTES", "5"))
    asked = trees = ones = fails = 0
    for law in order:
        if asked >= most or time.time() > stop or fails >= 5:
            break
        if not src and law in H["laws"] and now - H["asked"].get(law, 0) < AGE:
            continue
        try:
            if src:
                f = os.path.join(src, f"{law}.json")
                if not os.path.exists(f):
                    continue
                tree = json.load(open(f))["result"]["documents"]
            else:
                asked += 1
                tree = ask(f"laws/{law}")["documents"]
                time.sleep(1)
        except Exception as e:  # a law the API doesn't have, or a timeout: keep the last copy
            print(f"  {law}: {e}", file=sys.stderr)
            fails += 1
            continue
        H["laws"][law] = tree_heads(tree)
        H["asked"][law] = int(now)
        trees += 1
    # Sections a bill amends or repeals that the law's tree leaves out: one request each.
    if not src:
        want = sorted({f"{r['law']}/{r['sec']}" for r in refs if r["sec"] and r["act"] != "add" and r["law"] in H["laws"]
                       and r["sec"] not in H["laws"][r["law"]]})
        for k in want:
            if asked >= most or time.time() > stop or fails >= 5:
                break
            if k in H["one"] and now - H["asked"].get(k, 0) < AGE:
                continue
            law, loc = k.split("/", 1)
            try:
                asked += 1
                r = ask(f"laws/{law}/{urllib.parse.quote(loc)}/") or {}
                H["one"][k] = " ".join((r.get("title") or "").split())
                time.sleep(1)
            except Exception as e:
                # (A section the Senate doesn't have: a typo in the law code, or a section since renumbered.)
                H["one"][k] = ""
                if "HTTP 4" not in str(e):
                    fails += 1
                print(f"  {k}: {e}", file=sys.stderr)
            H["asked"][k] = int(now)
            ones += 1
    if trees or ones or not os.path.exists(R.HEADS):
        save(H)
    found = sum(1 for v in H["one"].values() if v)
    print(f"law headings: {len(H['laws'])} laws, {sum(len(v) for v in H['laws'].values())} headings, {len(H['one'])} single "
          f"sections ({found} found); this run {trees} trees and {ones} sections, {asked} requests; "
          f"{os.path.getsize(R.HEADS):,} bytes")


if __name__ == "__main__":
    main(sys.argv[1:])

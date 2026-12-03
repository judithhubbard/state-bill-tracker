#!/usr/bin/env python3
"""The headings of New York's laws, article by article and section by section (a mock behind ?laws=b;
notes/statute-links.md), for states/ny/law_refs.py: "Education Law § 7210: certificates of authorization".

One request to the Senate's API per law, /api/3/laws/<law id> (the law's tree: every chapter, title, article and
section with its heading, no text; Education Law 850 KB), kept as {law id: {location id: heading}} in
data/ny/law_heads.json.gz (about 120 laws; only the laws the bills' law codes name are asked for). A law's tree is
asked for again after a week (the Senate republishes a law's changes weekly at most); each run stops after
FETCH_MINUTES (default 5), so the first copy fills in over a few runs. Meant for GitHub Actions, in the New York job;
from the owner's computer only with --max (under 100 requests).

Usage: python3 states/ny/law_heads.py <session> [--only EDN,PBH] [--max N] [--from DIR]
(--from DIR: read trees saved earlier as DIR/<law id>.json instead of asking the API.)
API key from NYSENATE_API_KEY, else ~/.nysenate_api_key (never printed: the request's address carries it).
"""
import gzip, json, os, sys, time, urllib.parse, urllib.request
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


def ask(law):
    key = os.environ.get("NYSENATE_API_KEY") or open(os.path.expanduser("~/.nysenate_api_key")).read().strip()
    url = f"https://legislation.nysenate.gov/api/3/laws/{law}?" + urllib.parse.urlencode({"key": key})
    req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)["result"]["documents"]


def main(a):
    session = a[0]
    p = os.path.join(HERE, "data", f"bills_{session}.json")
    d = json.load(open(p)) if os.path.exists(p) else json.load(gzip.open(p + ".gz", "rt"))
    wanted = Counter(r["law"] for b in d["bills"] for r in R.parse(b.get("lawCode") or "") if r.get("law"))
    order = [k for k, _ in wanted.most_common()]
    if "--only" in a:
        order = a[a.index("--only") + 1].split(",")
    most = int(a[a.index("--max") + 1]) if "--max" in a else 10_000
    src = a[a.index("--from") + 1] if "--from" in a else None
    heads = R.load_heads()
    meta = heads.pop("_asked", {})
    stop = time.time() + 60 * float(os.environ.get("FETCH_MINUTES", "5"))
    asked = 0
    for law in order:
        if asked >= most or time.time() > stop:
            break
        if not src and law in heads and time.time() - meta.get(law, 0) < AGE:
            continue
        try:
            if src:
                f = os.path.join(src, f"{law}.json")
                if not os.path.exists(f):
                    continue
                tree = json.load(open(f))["result"]["documents"]
            else:
                tree = ask(law)
                asked += 1
                time.sleep(1)
        except Exception as e:  # a law the API doesn't have, or a timeout: keep the last copy
            print(f"  {law}: {e}", file=sys.stderr)
            continue
        heads[law] = tree_heads(tree)
        meta[law] = int(time.time())
    heads["_asked"] = meta
    os.makedirs(os.path.dirname(R.HEADS), exist_ok=True)
    tmp = R.HEADS + ".tmp"
    with gzip.open(tmp, "wt", compresslevel=9) as f:
        json.dump(heads, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, R.HEADS)
    print(f"law headings: {len(heads) - 1} laws, {sum(len(v) for k, v in heads.items() if k != '_asked')} headings, "
          f"{asked} requests; {os.path.getsize(R.HEADS):,} bytes")


if __name__ == "__main__":
    main(sys.argv[1:])

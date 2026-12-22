#!/usr/bin/env python3
"""Each place's name as an address (2026-12-22, the owner: "/chicago would be better than /chi"): statebilltracker.org/chicago,
/california, /new-york and /newyork forward to the place's page (/chi/, /ca/, /ny/), with or without the last "/". Only
the place's own page: its bill and legislator addresses keep the short code (the Function takes /*/bill/*, so a rule
there wouldn't apply). Names from home.html's NAMES; plus /congress, /washington-dc and /nyc's long forms. Static
rules only (Pages allows 2,000; dynamic ones, 100). Appends to SITE_DIR's _redirects for every place, built this time
or not (a publish builds only the places that changed, 2026-12-22: /texas was missing).

Usage: python3 tools/place_aliases.py SITE_DIR"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRA = {"us": ["congress", "us-congress"], "dc": ["washington-dc"], "nyc": ["new-york-city", "newyorkcity"]}


def names():
    text = open(os.path.join(ROOT, "home.html"), encoding="utf-8").read()
    block = re.search(r"const NAMES = \{(.*?)\};", text, re.S).group(1)
    return {k.lower(): v for k, v in re.findall(r'(\w+): "([^"]+)"', block)}


def main(site):
    taken = {d for d in os.listdir(site)}
    lines, seen = [], set()
    for st, name in sorted({**{k: "" for k in EXTRA}, **names()}.items()):
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        for alias in [slug, slug.replace("-", ""), *EXTRA.get(st, [])]:
            if not alias or alias == st or alias in seen or alias in taken:
                continue
            seen.add(alias)
            lines += [f"/{alias} /{st}/ 301", f"/{alias}/ /{st}/ 301"]
    with open(os.path.join(site, "_redirects"), "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Place names as addresses: {len(seen)} ({len(lines)} rules)")


if __name__ == "__main__":
    main(sys.argv[1])

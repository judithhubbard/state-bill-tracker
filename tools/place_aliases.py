#!/usr/bin/env python3
"""Each place's name as an address (2026-12-22, the owner: "/chicago would be better than /chi"): statebilltracker.org/chicago,
/california, /new-york and /newyork forward to the place's page (/chi/, /ca/, /ny/). Only the place's own page: its bill
and legislator addresses keep the short code. Names from home.html's NAMES; plus /congress and the cities' long forms;
/washington is Washington State. Every place, built this time or not (a publish builds only the places that changed).

Each name is a small page, SITE_DIR/<name>/index.html, that forwards at once (refresh and location.replace, canonical
the place's page): not _redirects rules, because Pages applied only the first 100 lines there (2026-12-22: /oklahoma on
were ignored, 136 rules in all).

Usage: python3 tools/place_aliases.py SITE_DIR"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTRA = {"us": ["congress", "us-congress"], "dc": ["washington-dc"], "nyc": ["new-york-city", "newyorkcity"]}


def names():
    text = open(os.path.join(ROOT, "home.html"), encoding="utf-8").read()
    block = re.search(r"const NAMES = \{(.*?)\};", text, re.S).group(1)
    return {k.lower(): v for k, v in re.findall(r'(\w+): "([^"]+)"', block)}


MARK = "<!-- place name -->"
PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">""" + MARK + """
<title>State Bill Tracker</title><meta name="robots" content="noindex">
<link rel="canonical" href="/{st}/"><meta http-equiv="refresh" content="0; url=/{st}/">
<script>location.replace("/{st}/" + location.search + location.hash)</script>
</head><body><p><a href="/{st}/">State Bill Tracker: {name}</a></p></body></html>
"""


def main(site):
    def ours(d):
        f = os.path.join(site, d, "index.html")
        return os.path.isfile(f) and MARK in open(f, encoding="utf-8").read(600)
    taken = {d for d in os.listdir(site) if not ours(d)}
    seen = set()
    for st, name in sorted({**{k: "" for k in EXTRA}, **names()}.items()):
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        for alias in [slug, slug.replace("-", ""), *EXTRA.get(st, [])]:
            if not alias or alias == st or alias in seen or alias in taken:
                continue
            seen.add(alias)
            os.makedirs(os.path.join(site, alias), exist_ok=True)
            with open(os.path.join(site, alias, "index.html"), "w", encoding="utf-8") as f:
                f.write(PAGE.format(st=st, name=name or st.upper()))
    print(f"Place names as addresses: {len(seen)} pages")


if __name__ == "__main__":
    main(sys.argv[1])

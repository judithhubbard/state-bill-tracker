#!/usr/bin/env python3
"""Every live place (build_site.sh's STATES) in each list of place names that decides whether its addresses work (2026-12-22:
New York City's bill and member pages answered 404 since its launch, tools/bill_worker.py's NAMES lacking "nyc"; its visits
went uncounted, engagement.py's; its feeds were titled "NYC", feed.js's). Fails, naming the place and the file."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def live_places():
    """The places the site builds: build_site.sh's STATES, and New York."""
    sh = open(os.path.join(ROOT, "build_site.sh")).read()
    return sorted(set(re.search(r'STATES=\$\{ONLY:-"([^"]+)"\}', sh).group(1).split()) | {"ny"})


live = live_places()
LISTS = {"tools/bill_worker.py": r'"{}":', "tools/engagement.py": r'"{}":', "lists_worker/src/feed.js": r'\b{}:'}
bad = []
for f, pat in LISTS.items():
    text = open(os.path.join(ROOT, f)).read()
    block = re.search(r"NAMES = \{.*?\}", text, re.S).group(0)
    bad += [f"{f}: no {st}" for st in live if not re.search(pat.format(st), block)]
# (And the lists Worker's places, whose bills a list across places may hold: DC's and New York City's were refused there.)
f = "lists_worker/src/index.js"
block = re.search(r"const STATES = new Set\(\(.*?\)\.split", open(os.path.join(ROOT, f)).read(), re.S).group(0)
bad += [f"{f}: no {st} in STATES" for st in live if not re.search(rf"\b{st}\b", block)]
# (And the front page's map: each city a dot on its state's square, home.html's CITY_IN; D.C. is its own square. 2026-12-22:
# Chicago went live with no dot, CITY_IN naming only New York City.)
f = "home.html"
block = re.search(r"const CITY_IN = \{[^}]*\}", open(os.path.join(ROOT, f)).read()).group(0)
bad += [f"{f}: no {st.upper()} in CITY_IN (its dot on the map)" for st in live if len(st) == 3 and not re.search(rf"\b{st.upper()}:", block)]
for b in bad:
    print("FAIL place names:", b)
print(f"Place names: {len(live)} places in {len(LISTS) + 2} lists" + (f", {len(bad)} missing" if bad else ", all there"))
sys.exit(1 if bad else 0)

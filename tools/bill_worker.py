"""Writes the bill links' (and issue feeds') Pages Function into the built site (build_site.sh): DIR/_worker.js from lists_pages/bill_worker.js
with the site's address and each folder's name filled in, DIR/_routes.json giving it each state's folder (bill and legislators' pages), /issues/*.xml, /list/* and /by/*, and each state's
link preview card (tools/cards/<st>.png, made by tools/state_cards.sh) at DIR/cards/. Usage: python3 tools/bill_worker.py DIR"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import site_meta  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {"al": "Alabama", "ak": "Alaska", "az": "Arizona", "ar": "Arkansas", "ca": "California", "co": "Colorado",
         "ct": "Connecticut", "dc": "District of Columbia", "de": "Delaware", "fl": "Florida", "ga": "Georgia", "hi": "Hawaii",
         "id": "Idaho", "il": "Illinois", "in": "Indiana", "ia": "Iowa", "ks": "Kansas", "ky": "Kentucky", "la": "Louisiana",
         "me": "Maine", "md": "Maryland", "ma": "Massachusetts", "mi": "Michigan", "mn": "Minnesota", "ms": "Mississippi",
         "mo": "Missouri", "mt": "Montana", "ne": "Nebraska", "nv": "Nevada", "nh": "New Hampshire", "nj": "New Jersey",
         "nm": "New Mexico", "ny": "New York", "nc": "North Carolina", "nd": "North Dakota", "oh": "Ohio", "ok": "Oklahoma",
         "or": "Oregon", "pa": "Pennsylvania", "ri": "Rhode Island", "sc": "South Carolina", "sd": "South Dakota",
         "tn": "Tennessee", "tx": "Texas", "ut": "Utah", "vt": "Vermont", "va": "Virginia", "wa": "Washington",
         "wv": "West Virginia", "wi": "Wisconsin", "wy": "Wyoming", "us": "Congress"}


def main(out):
    src = open(os.path.join(HERE, "..", "lists_pages", "bill_worker.js"), encoding="utf-8").read()
    src = src.replace("const ROOT = __ROOT__;", f"const ROOT = {json.dumps(site_meta.root())};", 1) \
             .replace("const NAMES = __NAMES__;", f"const NAMES = {json.dumps(NAMES)};", 1)
    # The shared page script's name (its hash changes with tracker.html): part of each cached page's key, so a change to
    # the page alone reaches the bill pages too (2026-12-04: they kept the old script for a day, until the state's data
    # changed).
    import glob
    build = ",".join(sorted(os.path.basename(f) for f in glob.glob(os.path.join(out, "assets", "app.*.js"))))
    src = src.replace("const BUILD = __BUILD__;", f"const BUILD = {json.dumps(build)};", 1)
    # The lists Worker, for shared lists' own addresses (/list/<slug>) and their previews.
    api = os.environ.get("LISTS_API", "https://state-lists.lists-worker.workers.dev").rstrip("/")
    src = src.replace("const LISTS = __LISTS__;", f"const LISTS = {json.dumps(api)};", 1)
    assert "= __" not in src, "bill_worker.js: a placeholder wasn't filled in"
    open(os.path.join(out, "_worker.js"), "w", encoding="utf-8").write(src)
    with open(os.path.join(out, "_routes.json"), "w") as f:
        # (And each issue's feed for one state, /issues/<id>/<st>.xml, made from the issue's by-state.txt; the issue's own
        # feed.xml is a file: 2026-12-01, issues_site.py's feeds().)
        # (And each shared list's own address, /list/<slug>, with its preview: listPage(), 2026-12-05.)
        # (And a group's lists, /by/<group>, and each one's short address, /by/<group>/<short>: groupPage(), listPage(),
        # 2026-12-08, a mock.)
        # (And legislators' pages, /<st>/<slug>/, from each state's data/people.json: personPage(), 2026-12-09. So each
        # state's folder, /<st>/* (which takes in its bill pages), less what is surely a file: its data, the session pages
        # by their .html names, icons, the watchlist and the governor's page. A rule ending in "/" or "/*" also takes the
        # address without it, and "*" spans slashes (wrangler's isRoutingRuleMatch(), as Pages does), so no rule can pick
        # out one-segment addresses; the state's own page, /<st>/, and a session's, /<st>/2023, reach the Function and are
        # passed on to the files. 52 + 4 includes and 9 excludes: Pages allows 100 rules.)
        include = [f"/{st}/*" for st in NAMES] + ["/issues/*.xml", "/list/*", "/by/*", "/sitemap-lists.xml"]
        exclude = ["/issues/*/feed.xml", "/*/data/*", "/*/20*.html", "/*.ico", "/*.png", "/*/watchlist/*", "/*/governor/*",
                   "/us/president/*", "/dc/mayor/*"]
        assert len(include) + len(exclude) <= 100
        json.dump({"version": 1, "include": include, "exclude": exclude}, f)
    os.makedirs(os.path.join(out, "cards"), exist_ok=True)
    for st in NAMES:
        card = os.path.join(HERE, "cards", f"{st}.png")
        if os.path.exists(card):
            shutil.copyfile(card, os.path.join(out, "cards", f"{st}.png"))


if __name__ == "__main__":
    main(sys.argv[1])

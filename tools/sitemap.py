"""Writes sitemap.xml for the built site (build_site.sh, after every state is built; only when LAUNCHED=1).

Usage: python3 tools/sitemap.py OUT_DIR [BASE_URL]

Lists every page a search engine should find: the front page, About, Compare states, the issue pages, each state's
session pages, its legislators' pages and its governor's page. Left out: pages that are one visitor's own (watchlists,
Your bills, shared lists but groups' public ones (sitemap-lists.xml, bill_worker.js), the list editor, the New York welcome page) and any page marked noindex. And every bill's own
page (2026-11-28: /<st>/bill/<number>, written by the bill-page Function, lists_pages/bill_worker.js), one sitemap per
state and session (sitemap-bills-<st>-<session>.xml) from the state's status files: a session the state's main page
shows at /<st>/bill/<number>, the others at /<st>/bill/<session>/<number>, each bill once (its record's first number).
sitemap.xml is the index of them all and of the pages' sitemap-1.xml (sitemap-2.xml ... past 50,000 addresses). Bills
carry <lastmod>, the day of their latest action as their page says it (2026-12-15, the owner: so search engines fetch a
bill again when its status changes; bill_worker.js's actionDay()), and the index gives each bills' sitemap its newest bill's day (2026-12-31). Other pages have none (unchanged states are copied
from the last build, so file times don't say when a page changed), but those that say their day themselves: the rules'
pages' <meta name="sbt:changed"> (2026-12-31).
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import person_pages  # noqa: E402

OUT = sys.argv[1]
BASE = (sys.argv[2] if len(sys.argv) > 2 else "https://statebilltracker.org/").rstrip("/") + "/"
SKIP_DIRS = {"assets", "data", "search", "list", "lists", "your-bills", "welcome", "watchlist", "manage", "admin",
             "status", "embed"}
MAX = 50000


def pages():
    """Every page's address, in the order os.walk with sorted folders reads them (a folder's files before its folders).
    Legislators' pages aren't files (2026-12-09): each state's data/people.json holds them (person_pages.py), read here as
    if each were <st>/<slug>/index.html."""
    found = []  # (sort key, rel, head)
    for root, dirs, files in os.walk(OUT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
        rel_root = os.path.relpath(root, OUT).replace(os.sep, "/")
        parts = [] if rel_root == "." else rel_root.split("/")
        for f in files:
            if f.endswith(".html"):
                with open(os.path.join(root, f), "rb") as fh:
                    found.append((parts, f, fh.read(20000).decode("utf-8", "ignore")))
        if len(parts) == 1:  # (a state's folder: its packed pages, unless a file is there)
            for slug, page in person_pages.expand(os.path.join(root, "data", "people.json")).items():
                if slug not in SKIP_DIRS and not os.path.exists(os.path.join(root, slug, "index.html")):
                    found.append((parts + [slug], "index.html", page[:20000]))
    found.sort(key=lambda x: tuple((1, d) for d in x[0]) + ((0, x[1]),))
    for parts, f, head in found:
        if re.search(r'<meta[^>]+name="robots"[^>]+noindex', head, re.I):
            continue
        # (A page that says when it last changed, a rule's and the rules' lists (issues_site.py's changed_meta()), carries
        # that day: 2026-12-31, rules are open about 60 days.)
        changed = re.search(r'<meta name="sbt:changed" content="(\d{4}-\d\d-\d\d)"', head)
        rel = "/".join(parts + [f])
        if rel == "index.html":
            rel = ""
        elif rel.endswith("/index.html"):
            rel = rel[: -len("index.html")]
        elif rel in ("404.html",) or re.fullmatch(r"issues/[^/]+/list\.html", rel):
            continue  # (an issue's list.html is a part of its page, read by the page: issues_site.py)
        else:  # Cloudflare Pages serves "ny/2023.html" at "ny/2023" and redirects the first (308): list the address it keeps
            rel = rel[: -len(".html")]
        yield (BASE + rel, changed[1]) if changed else BASE + rel


def write(path, urls):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
        for u in urls:
            u, day = u if isinstance(u, tuple) else (u, "")
            fh.write(f"<url><loc>{escape(u)}</loc>" + (f"<lastmod>{day}</lastmod>" if day else "") + "</url>\n")
        fh.write("</urlset>\n")


def day(row):
    """A bill's latest action day as its page says it (bill_worker.js's actionDay(): the status row's 13th column, its
    latest news, else its last action's day), "" if none."""
    d = row[12] if len(row) > 12 and row[12] and row[12] != "-" else row[3] if len(row) > 3 else ""
    return d if isinstance(d, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) else ""


def bill_maps():
    """[(file name, [addresses])] for every state's sessions' bills."""
    out = []
    for st in sorted(os.listdir(OUT)):
        try:
            index = json.load(open(os.path.join(OUT, st, "data", "status.json")))
        except (OSError, ValueError):
            continue
        for session, one in sorted(index.items()):
            try:
                bills = json.load(open(os.path.join(OUT, st, "data", f"status_{session}.json")))["bills"]
            except (OSError, ValueError, KeyError):
                continue
            where = f"{BASE}{st}/bill/" + ("" if one.get("p") == "./" else f"{session}/")
            urls = [(where + n, day(bills[n])) for n in sorted(bills) if re.fullmatch(r"[A-Za-z]{1,7}\d{1,11}", n)]
            for k in range(0, len(urls), MAX):
                out.append((f"sitemap-bills-{st}-{session}{'' if k == 0 else f'-{k // MAX + 1}'}.xml", urls[k:k + MAX]))
    return out


urls = list(pages())
maps = [(f"sitemap-{i}.xml", urls[k:k + MAX]) for i, k in enumerate(range(0, len(urls), MAX), 1)] + bill_maps()
for name, part in maps:
    write(os.path.join(OUT, name), part)
with open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8") as fh:
    fh.write('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    # (Each bills' sitemap with its newest bill's day, never past today (2026-12-31, the owner's Search Console: 444,000
    # bills "Discovered - currently not indexed"): Google reads the index's <lastmod> to choose which sitemaps to fetch
    # again, so a session's new and moving bills are read first, not the 2017 ones. The pages' sitemaps: their rules' newest.)
    today = datetime.now(timezone.utc).date().isoformat()
    for name, part in maps + [("sitemap-lists.xml", [])]:  # (the last: groups' public lists, from the Function)
        last = min(max((u[1] for u in part if isinstance(u, tuple) and u[1]), default=""), today) if part else ""
        fh.write(f"<sitemap><loc>{BASE}{name}</loc>" + (f"<lastmod>{last}</lastmod>" if last else "") + "</sitemap>\n")
    fh.write("</sitemapindex>\n")
print(f"sitemap: {len(urls)} pages, {sum(len(p) for n, p in maps if n.startswith('sitemap-bills-'))} bills in "
      f"{sum(1 for n, _ in maps if n.startswith('sitemap-bills-'))} files")

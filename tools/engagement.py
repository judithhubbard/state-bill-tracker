#!/usr/bin/env python3
"""A weekly engagement summary from GoatCounter, as one small self-contained HTML page (the owner's, 2026-12-05).

It reads the last 7 and the last 30 days (tools/goatcounter.py; GOATCOUNTER_TOKEN, else ~/.goatcounter_token) and
shows: page visits (GoatCounter has no count of different people site-wide), people new to a state's page and
people coming back (visit/first, visit/returning), where they came from,
the pages most visited, what people did (opened a bill, opened a message, copied or sent it, "I did this", stars,
follows, lists), and the bills and lists opened most. The counts are GoatCounter's visitors: one person doing the
same thing twice in a visit counts once. Event names are the countUse()/countOnce() names in tracker.html,
lists_pages/ and issues_site.py; a new event worth showing needs a line in ACTIONS below.

Usage: python3 tools/engagement.py [OUT.html]   (default: engagement.html in the current folder)"""
import functools, html, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goatcounter as G  # noqa: E402

NAMES = {
    "al": "Alabama", "ak": "Alaska", "az": "Arizona", "ar": "Arkansas", "ca": "California", "co": "Colorado",
    "ct": "Connecticut", "de": "Delaware", "fl": "Florida", "ga": "Georgia", "hi": "Hawaii", "id": "Idaho",
    "il": "Illinois", "in": "Indiana", "ia": "Iowa", "ks": "Kansas", "ky": "Kentucky", "la": "Louisiana", "me": "Maine",
    "md": "Maryland", "ma": "Massachusetts", "mi": "Michigan", "mn": "Minnesota", "ms": "Mississippi", "mo": "Missouri",
    "mt": "Montana", "ne": "Nebraska", "nv": "Nevada", "nh": "New Hampshire", "nj": "New Jersey", "nm": "New Mexico",
    "ny": "New York", "nc": "North Carolina", "nd": "North Dakota", "oh": "Ohio", "ok": "Oklahoma", "or": "Oregon",
    "pa": "Pennsylvania", "ri": "Rhode Island", "sc": "South Carolina", "sd": "South Dakota", "tn": "Tennessee",
    "tx": "Texas", "ut": "Utah", "vt": "Vermont", "va": "Virginia", "wa": "Washington", "wv": "West Virginia",
    "wi": "Wisconsin", "wy": "Wyoming", "dc": "DC", "us": "Congress", "nyc": "NYC", "chi": "Chicago", "sea": "Seattle", "mke": "Milwaukee"}
SITE = "https://statebilltracker.org"

# What people did, in the order of the steps: (label, note, test on the event's name). None: not counted by the site.
ACTIONS = [
    ("Opened a bill", "in any list, on any page", lambda p: p.startswith("opened/")),
    ("Picked a side", "for or against", lambda p: p.startswith("side/")),
    ("Opened a message to write", "", lambda p: p == "act/write"),
    ("Copied or sent the message", "", lambda p: p in ("act/copied", "email-copied-several", "list/email-copied-several")
     or p.startswith(("act/sent/", "email-copied/"))),
    ("Clicked a legislator's phone or email", "", lambda p: p.startswith("contact/")),
    ("Said “I did this”", "", lambda p: p == "act/noted" or p.startswith(("act/i did this/", "action-logged/"))),
    ("Starred a bill", "", lambda p: p.startswith("starred/")),
    ("Removed a star", "", lambda p: p.startswith("unstarred/")),
    ("Followed an issue", "", lambda p: p.startswith("issue/followed/")),
    ("Followed someone’s list", "", lambda p: p == "list/followed"),
    ("Made a list", "", lambda p: p in ("list-editor/made a list", "list-editor/new list from a bill", "list-shared",
                                        "list-published", "your-bills/shared", "your-bills/shared for a group",
                                        "list-editor/shared for a group")),
    ("Shared a list’s link", "", lambda p: p in ("list-link-copied", "list-editor/link copied", "list/link copied",
                                                     "your-bills/link copied") or " share by " in p),
    ("Shared a bill’s link", "", lambda p: p in ("bill-link-copied", "bill-link-copied/side", "view-link-copied")),
]

REFS = [  # (name, test on the referrer's name)
    ("Facebook", lambda r: re.search(r"(^|\.)facebook\.com$|^fb\.me$", r)),
    ("Bluesky", lambda r: r in ("bsky.app", "go.bsky.app") or r.endswith(".bsky.app")),
    ("LinkedIn", lambda r: "linkedin" in r or r == "lnkd.in"),
    ("Google Groups", lambda r: r == "groups.google.com"),
    ("Google Sites", lambda r: r == "sites.google.com"),
    ("Google search", lambda r: r == "Google" or re.match(r"(www\.)?google\.[a-z.]+$", r)),
    ("Reddit", lambda r: "reddit" in r),
    ("Other search engines", lambda r: re.search(r"(^|\.)(bing\.com|duckduckgo\.com|kagi\.com|search\.yahoo\.com|yahoo\.com|ecosia\.org|search\.brave\.com|startpage\.com)$", r)),
    ("AI chat", lambda r: re.search(r"(^|\.)(chatgpt\.com|chat\.openai\.com|perplexity\.ai|claude\.ai|gemini\.google\.com|copilot\.microsoft\.com)$", r)),
    ("Email", lambda r: r == "Email"),
    ("The old Albany Bill Tracker address", lambda r: r.startswith("albanybilltracker.")),
    ("Typed in, bookmarked or from an app", lambda r: r == ""),
]
OURS = re.compile(r"^(www\.)?statebilltracker\.(org|pages\.dev)|\.statebilltracker\.pages\.dev")


def esc(s):
    return html.escape(str(s), quote=True)


def visitors(days, tok):
    """Page visits: GoatCounter's total less its events. Its totals add up each page's visitors (an event is a page
    to it), so a person who saw three pages counts three times; there's no count of different people site-wide."""
    start, end = G.span(days)
    d = G.get(f"stats/total?start={start}&end={end}", tok)
    return (d.get("total") or 0) - (d.get("total_events") or 0)


def crawler_visits(days):
    """Page visits counted on the crawler site (site_meta.py's counter_tag(): a page with no sign of a person within 5
    seconds counts there, not on the main site; 2026-12-14). Its own read key: GOATCOUNTER_CRAWLERS_TOKEN, else
    ~/.goatcounter_crawlers_token. None without one."""
    tok = os.environ.get("GOATCOUNTER_CRAWLERS_TOKEN") or ""
    if not tok:
        try:
            tok = open(os.path.expanduser("~/.goatcounter_crawlers_token")).read().strip()
        except OSError:
            return None
    start, end = G.span(days)
    req = urllib.request.Request(G.SITE.replace("statebilltracker.", "statebilltracker-crawlers.")
                                 + f"stats/total?start={start}&end={end}",
                                 headers={"Authorization": "Bearer " + tok, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
    except Exception:
        return None
    return (d.get("total") or 0) - (d.get("total_events") or 0)


LISTS_API = "https://state-lists.lists-worker.workers.dev/lists/"


@functools.lru_cache(None)
def list_title(slug):
    """A shared list's own title, from the state-lists Worker's public GET /lists/<slug>; "" when it can't be read."""
    try:
        req = urllib.request.Request(LISTS_API + slug, headers={"User-Agent": "statebilltracker-admin"})
        with urllib.request.urlopen(req, timeout=20) as r:
            d = json.load(r)
        return (d.get("title") or d.get("group") or "").strip()
    except Exception:
        return ""


@functools.lru_cache(None)
def by_slug(group, short):
    """A group's list's random code, from the Worker's public GET /by/<group>/<short>; "" when it can't be read
    (2026-12-29: so the readership page counts a list's visits at its group address with its openings)."""
    try:
        req = urllib.request.Request(LISTS_API.replace("/lists/", f"/by/{group}/{short}"),
                                     headers={"User-Agent": "statebilltracker-admin"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return (json.load(r).get("slug") or "").strip()
    except Exception:
        return ""


def referrers(days, tok):
    start, end = G.span(days)
    d = G.get(f"stats/toprefs?start={start}&end={end}&limit=100", tok)
    out = {}
    for r in d.get("stats") or []:
        name = r.get("name") or ""
        if OURS.search(name):
            continue
        label = next((lab for lab, t in REFS if t(name)), name)
        out[label] = out.get(label, 0) + (r.get("count") or 0)
    return out


def page_kind(p):
    """(group, label, link) for a page's path, or None for an event."""
    if p in ("/", ""):
        return "Front page", "Front page", "/"
    m = re.match(r"^/([a-z]{2,3})(/.*)?$", p)
    if m and m.group(1) in NAMES:
        st, rest = m.group(1), (m.group(2) or "").rstrip("/")
        b = re.match(r"^/bill/(.+)$", rest)
        if b:
            y = re.match(r"^(\d{4})/(.+)$", b.group(1))
            return "Bill pages", f"{NAMES[st]} {y.group(2)} ({y.group(1)})" if y else f"{NAMES[st]} {b.group(1)}", p
        if not rest:
            return "State pages", NAMES[st], p
        if re.match(r"^/\d{4}", rest):
            return "State pages", f"{NAMES[st]}, {rest[1:5]}", p
        # (A place's issues, /va/issues/, an issue page; its bills' index and How laws are made, its own pages: until
        # 2026-12-30 all three were counted as legislators' pages.)
        if rest == "/issues":
            return "Issues", f"{NAMES[st]} by issue", p
        if rest == "/bills" or rest.startswith("/bills/"):
            return "State pages", f"{NAMES[st]}, every bill", p
        if rest == "/how":
            return "State pages", f"{NAMES[st]}, How laws are made", p
        if rest == "/legislators":
            return "Legislator and governor pages", f"{NAMES[st]}: every legislator", p
        return "Legislator and governor pages", f"{NAMES[st]}: {rest[1:]}", p
    if p.startswith("/issues"):
        return "Issues", ("All issues" if p.rstrip("/") == "/issues" else "Issue: " + p.split("/")[2]), p
    if p.startswith("/list"):
        return "Shared lists", ("A shared list (which one isn’t kept)" if p.rstrip("/") == "/list" else "List " + p.split("/")[2]), p
    # (A group's lists, /by/<group>, and a list's short address, /by/<group>/<short>: "Other" until 2026-12-30.)
    if p.startswith("/by/"):
        return "Shared lists", "Lists by " + p.split("/")[2] if p.rstrip("/").count("/") == 2 else "List " + "/".join(p.split("/")[2:4]), p
    if p.startswith("/welcome"):
        return "Other", "Welcome from the old Albany site", p
    named = {"/about": "About", "/your-bills": "Your bills", "/compare": "Compare states",
             "/your-legislators": "Your legislators", "/lists/edit": "List editor", "/emails/settings": "Email settings",
             "/how": "How laws are made, every state", "/feedback": "Feedback", "/rules": "Rules open for comment"}
    return "Other", named.get(p.rstrip("/"), p), p


def gather(days, tok):
    rows = G.hit_rows(days, tok)
    time.sleep(G.PAUSE)
    v = visitors(days, tok)
    time.sleep(G.PAUSE)
    refs = referrers(days, tok)
    ev = {r["path"].lstrip("/"): r["count"] for r in rows if r["event"]}
    pages = [r for r in rows if not r["event"]]
    return {"rows": rows, "visitors": v, "refs": refs, "ev": ev, "pages": pages,
            "titles": {r["path"]: r["title"] for r in rows}}


def evsum(ev, test):
    return sum(n for p, n in ev.items() if test(p))


def num(n):
    return f"{n:,}" if n else "<span class=dim>0</span>"


def table(head, rows, w=None):
    """rows: [(label_html, n7, n30)] sorted already."""
    out = [f'<table><thead><tr><th>{esc(head)}</th><th class=n>7 days</th><th class=n>30 days</th></tr></thead><tbody>']
    for lab, a, b in rows:
        out.append(f"<tr><td>{lab}</td><td class=n>{num(a)}</td><td class=n>{num(b)}</td></tr>")
    if not rows:
        out.append('<tr><td colspan=3 class=dim>None yet</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def merged(a, b, top=None):
    """[(key, a[key], b[key])] by the 30-day count, then the 7-day one."""
    keys = sorted(set(a) | set(b), key=lambda k: (-b.get(k, 0), -a.get(k, 0), str(k)))
    return [(k, a.get(k, 0), b.get(k, 0)) for k in keys[:top]]


def build(w, m, now):
    parts = []
    titles = {**w["titles"], **m["titles"]}

    def list_name(slug):
        t = list_title(slug)
        if t:
            return t
        t = re.sub(r"\s*·\s*State Bill Tracker$", "", titles.get(f"/list/{slug}", "")).strip()
        return t if t and t != "Shared list" else f"List {slug}"

    def page_name(lab, path):
        if path.startswith("/list/"):
            return list_name(path.split("/")[2])
        if path.startswith("/issues/"):
            t = re.sub(r"\s*·\s*State Bill Tracker$", "", titles.get(path, "")).strip()
            return f"Issue: {t}" if t and t != "State Bill Tracker" else lab
        return lab

    # Visitors
    first7, first30 = w["ev"].get("visit/first", 0), m["ev"].get("visit/first", 0)
    back7, back30 = w["ev"].get("visit/returning", 0), m["ev"].get("visit/returning", 0)
    tiles = [("Page visits", w["visitors"], m["visitors"], "a person seeing three pages counts three times"),
             ("New to a state", first7, first30, "first time on a state’s page"),
             ("Came back", back7, back30, "to a state’s page on a later day")]
    if w.get("crawlers") is not None and m.get("crawlers") is not None:
        tiles.append(("Crawler visits", w["crawlers"], m["crawlers"], "pages no person touched; left out of the counts above"))
    parts.append('<section><h2>Visitors</h2><div class=tiles>' + "".join(
        f'<div class=tile><div class=lab>{esc(lab)}</div><div class=big>{a:,}</div>'
        f'<div class=sub>{b:,} in 30 days</div><div class=note>{esc(note)}</div></div>'
        for lab, a, b, note in tiles) + "</div></section>")

    # Where from
    parts.append('<section><h2>Where they came from</h2>'
                 + table("Came from", [(esc(k), a, b) for k, a, b in merged(w["refs"], m["refs"], 12)])
                 + "</section>")

    # Pages
    def groups(d):
        g, top = {}, {}
        for r in d["pages"]:
            kind = page_kind(r["path"])
            g[kind[0]] = g.get(kind[0], 0) + r["count"]
            top[kind[1:]] = top.get(kind[1:], 0) + r["count"]
        return g, top
    g7, t7 = groups(w)
    g30, t30 = groups(m)
    order = ["Front page", "State pages", "Bill pages", "Issues", "Shared lists", "Legislator and governor pages", "Other"]
    grows = [(esc(k), g7.get(k, 0), g30.get(k, 0)) for k in order if g7.get(k) or g30.get(k)]
    trows = [(f'<a href="{esc(SITE + link)}">{esc(page_name(lab, link))}</a>', a, b)
             for (lab, link), a, b in merged(t7, t30, 15)]
    parts.append('<section><h2>Pages visited</h2><div class=two>' + table("Kind of page", grows)
                 + table("Most visited", trows) + "</div></section>")

    # What people did
    arows = []
    for lab, note, test in ACTIONS:
        if test is None:
            arows.append(f'<tr><td>{esc(lab)}<span class=note> {esc(note)}</span></td>'
                         f'<td colspan=2 class="n dim">not counted yet</td></tr>')
            continue
        a, b = evsum(w["ev"], test), evsum(m["ev"], test)
        arows.append(f'<tr><td>{esc(lab)}{f"<span class=note> {esc(note)}</span>" if note else ""}</td>'
                     f'<td class=n>{num(a)}</td><td class=n>{num(b)}</td></tr>')
    parts.append('<section><h2>What people did</h2><table><thead><tr><th>Step</th><th class=n>7 days</th>'
                 '<th class=n>30 days</th></tr></thead><tbody>' + "".join(arows) + "</tbody></table></section>")

    # Bills and lists opened most
    # (A bill's count: opened in a list, plus visits to its own address, /nh/bill/SB129 or another session's
    # /nh/bill/2027/SB129. Until 2026-12-30 only the first: the owner saw GoatCounter's visits to NH SB129 and "opened
    # only once" here. The list's event has no session, so the two sessions' SB129 are one row, linked to the address seen.)
    seen_at = {}

    def bills(d):
        out = {}
        for p, n in d["ev"].items():
            mm = re.match(r"^opened/([a-z]{2,3})/(.+)$", p)
            if mm and mm.group(1) in NAMES:
                out[(mm.group(1), mm.group(2))] = out.get((mm.group(1), mm.group(2)), 0) + n
        for r in d["pages"]:
            mm = re.match(r"^/([a-z]{2,3})/bill/(?:(\d{4})/)?([^/]+)$", r["path"])
            if mm and mm.group(1) in NAMES:
                k = (mm.group(1), mm.group(3))
                out[k] = out.get(k, 0) + (r.get("count") or 0)
                seen_at.setdefault(k, r["path"])
        return out
    brows = [(f'<a href="{esc(SITE + seen_at.get((st, n), f"/{st}/bill/{n}"))}">{esc(NAMES[st])} {esc(n)}</a>', a, b)
             for (st, n), a, b in merged(bills(w), bills(m), 10) if a or b]

    def lists(d):
        out = {}
        for p, n in d["ev"].items():
            mm = re.match(r"^list/opened/([a-z0-9]+)$", p)
            if mm:
                out[mm.group(1)] = out.get(mm.group(1), 0) + n
        return out
    lrows = [(f'<a href="{esc(f"{SITE}/list/{s}")}">{esc(list_name(s))}</a>', a, b)
             for s, a, b in merged(lists(w), lists(m), 10)]
    parts.append('<section><h2>Opened most</h2><div class=two>' + table("Bill", brows) + table("Shared list", lrows)
                 + "</div></section>")

    when = now.astimezone().strftime("%-d %B %Y at %-I:%M %p").replace("AM", "a.m").replace("PM", "p.m")
    return PAGE.replace("{{when}}", esc(when)).replace("{{body}}", "\n".join(parts))


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weekly engagement</title>
<style>
:root{--bg:#fbfaf8;--card:#fff;--ink:#1d1d1f;--mute:#6b6b70;--line:#e6e3de;--accent:#2f5d8a}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#16171a;--card:#1f2024;--ink:#ececee;--mute:#9a9aa2;--line:#33343a;--accent:#8db4dc}}
:root[data-theme="dark"]{--bg:#16171a;--card:#1f2024;--ink:#ececee;--mute:#9a9aa2;--line:#33343a;--accent:#8db4dc}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}
main{max-width:820px;margin:0 auto;padding:32px 16px 48px}
h1{font-size:24px;margin:0 0 4px;letter-spacing:-.01em}
.lede{color:var(--mute);margin:0 0 28px}
h2{font-size:15px;text-transform:uppercase;letter-spacing:.06em;color:var(--mute);margin:0 0 10px;font-weight:600}
section{margin:0 0 32px}
.tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.lab{font-weight:600}.big{font-size:32px;font-weight:650;line-height:1.1;margin:6px 0 2px;font-variant-numeric:tabular-nums}
.sub{color:var(--ink)}.note{color:var(--mute);font-size:13px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{overflow-wrap:anywhere;padding:7px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
tbody tr:last-child td{border-bottom:0}
th{font-size:13px;color:var(--mute);font-weight:600}
.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;width:5.5em}
.dim{color:var(--mute)}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
footer{color:var(--mute);font-size:13px;border-top:1px solid var(--line);padding-top:12px}
@media (max-width:640px){.tiles,.two{grid-template-columns:1fr}.big{font-size:28px}}
</style></head><body><main>
<h1>State Bill Tracker: who came and what they did</h1>
<p class=lede>The last 7 days and the last 30 days, up to {{when}}.</p>
{{body}}
<footer>From GoatCounter. Each number counts people, not clicks: someone who does the same thing twice in one visit
is counted once. New and returning people are counted once a day for each state they look at. Steps in a frame (a card on Your bills, a list or an issue page) count as on the page around it.</footer>
</main></body></html>
"""


def main(a):
    out = a[0] if a else "engagement.html"
    tok = G.token()
    if not tok:
        sys.exit("no GOATCOUNTER_TOKEN (or ~/.goatcounter_token)")
    now = datetime.now(timezone.utc)
    w = gather(7, tok)
    m = gather(30, tok)
    w["crawlers"], m["crawlers"] = crawler_visits(7), crawler_visits(30)
    page = build(w, m, now)
    with open(out, "w") as f:
        f.write(page)
    print(f"{out}: {len(page):,} bytes; visitors {w['visitors']} (7 days), {m['visitors']} (30 days)")


if __name__ == "__main__":
    main(sys.argv[1:])

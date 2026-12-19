#!/usr/bin/env python3
"""The owner's readership page (2026-12-18): one self-contained HTML page, rebuilt each day by .github/workflows/
readership.yml and shown at statebilltracker.org/admin/readership/ behind the owner's password, by the state-lists
Worker (docs/hosting.md, "Readership page"). It reads, each where it can:

- GoatCounter's people site (tools/goatcounter.py; GOATCOUNTER_TOKEN, else ~/.goatcounter_token) from START, when the
  counter began leaving crawlers out (site_meta.counter_tag(), 2026-12-14); earlier visits are one line at the end.
  Visits, new and returning visitors (visit/first, visit/returning), how far people went (the steps' events, and
  reached/<step> once a page view since 2026-12-18), the bills that moved people to act (acted/<st>/<num>/<step>, since
  2026-12-18), states, bills, issue, legislator and list pages, searches (and words that found nothing), and where
  visitors came from with the pages they landed on (each top page's own referrers).
- GoatCounter's crawler site (GOATCOUNTER_CRAWLERS_TOKEN, else ~/.goatcounter_crawlers_token): its own section.
- Google Search Console (a service account's JSON key: GSC_SERVICE_ACCOUNT, the JSON itself, else
  ~/.gsc_service_account.json; property GSC_SITE, else sc-domain:statebilltracker.org): clicks, impressions, searches
  and pages. Signed with the openssl command, so nothing to install.
- The email alerts' counts (alerts_worker's GET /emails/stats with ALERTS_STATS_KEY, else ~/.alerts_stats_key; on the
  owner's computer without a key, `wrangler d1 execute` reads the same counts): subscribers, sign-ups, emails sent a
  day against the daily cap, bounces and unsubscribes.
A part that can't be read says so in one line and is skipped. Counts only: nothing here names a person.

Usage: python3 tools/readership.py [OUT.html]   (default: readership.html)"""
import base64, collections, html, json, os, re, subprocess, sys, tempfile, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import goatcounter as G  # noqa: E402
import engagement as E  # noqa: E402

SITE = "https://statebilltracker.org"
# When the person check went live (commit 028c2c07, 7:46 a.m. Eastern on 2026-12-14, published within the hour): from
# here on the people site counts only pages where a person showed up.
START = "2026-12-19T05:00:00Z"  # midnight Eastern, Dec 19: the first whole day of the one-signal counter
# (2026-12-18, the owner: "I don't like having these mixed and confusing metrics ... we can start the counter now". The
# page counts from Dec 18's publish, when every page began counting each browser once a day, week and month
# (unique/...) and each visit's furthest steps (reached/...): one measure for each question. Earlier counts, made other
# ways, are one line at the end.)
LAUNCH = "2026-11-21T00:00:00Z"
TZ = ZoneInfo("America/New_York")
TOP_PAGES_FOR_REFS = 120  # pages whose own referrers are read (one request each, a second apart)
NAMES = E.NAMES
esc = E.esc
STEP_NAMES = {"side": "Side", "box": "Box", "write": "Message", "sent": "Sent", "did": "Did it"}


# ---------- reading ----------

def gc_people(tok, end):
    rows = G.hit_rows(tok=tok, start=START, end=end)
    time.sleep(G.PAUSE)
    before = G.get(f"stats/total?start={LAUNCH}&end={START}", tok)
    # Each page's own referrers (the most visited TOP_PAGES_FOR_REFS), for where visitors came from and the pages they
    # landed on. (The site-wide stats/toprefs adds in the events' referrers, so a visit counted once a click there.)
    landed = {}
    for r in [r for r in rows if not r["event"]][:TOP_PAGES_FOR_REFS]:
        time.sleep(G.PAUSE)
        try:
            d = G.get(f"stats/hits/{r['id']}?start={START}&end={end}&limit=20", tok)
        except RuntimeError:
            continue
        for x in d.get("refs") or []:
            lab = ref_label(x.get("name") or "")
            if lab:   # (not a link from the site's own pages)
                got = landed.setdefault(lab, {})
                got[r["path"]] = got.get(r["path"], 0) + (x.get("count") or 0)
    # US states (GoatCounter's region, from the visit's internet address; 2026-12-19, the owner): all time from START,
    # and the last 7 days.
    states = {}
    for key, s in (("all", START), ("wk", (datetime.fromisoformat(end.replace("Z", "+00:00")) - timedelta(days=7)).strftime("%Y-%m-%dT%H:00:00Z"))):
        time.sleep(G.PAUSE)
        try:
            d = G.get(f"stats/locations/US?start={max(s, START)}&end={end}&limit=60", tok)
            states[key] = {x.get("name") or "": x.get("count") or 0 for x in d.get("stats") or []}
        except RuntimeError:
            states[key] = None
    return {"rows": rows, "landed": landed, "states": states,
            "before": (before.get("total") or 0) - (before.get("total_events") or 0)}


def gc_crawlers(end):
    tok = G.crawler_token()
    if not tok:
        return None
    try:
        rows = G.hit_rows(tok=tok, start=START, end=end, site=G.CRAWLERS)
        time.sleep(G.PAUSE)
        systems = G.get(f"stats/systems?start={START}&end={end}&limit=6", tok, site=G.CRAWLERS).get("stats") or []
    except RuntimeError as e:
        return {"error": str(e)}
    pages = [r for r in rows if not r["event"]]
    return {"total": sum(r["count"] for r in pages), "days": by_day(pages), "top": pages,
            "events": sum(r["count"] for r in rows if r["event"]), "systems": systems}


def ref_label(name):
    if E.OURS.search(name):
        return ""
    return next((lab for lab, t in E.REFS if t(name)), name)


def gsc(end_day):
    """Google Search Console's last 28 days (its numbers lag about two days), or a reason it can't be read."""
    raw = os.environ.get("GSC_SERVICE_ACCOUNT") or ""
    if not raw:
        try:
            raw = open(os.path.expanduser("~/.gsc_service_account.json")).read()
        except OSError:
            return "Not connected yet: it needs a Google service account added to Search Console (the setup steps are in docs/hosting.md)."
    try:
        sa = json.loads(raw)
        tok = google_token(sa)
    except Exception as e:  # (never the key in the message)
        return f"Google refused the service account ({type(e).__name__})."
    start = (end_day - timedelta(days=27)).isoformat()
    want = [os.environ["GSC_SITE"]] if os.environ.get("GSC_SITE") else ["sc-domain:statebilltracker.org", SITE + "/"]
    for prop in want:
        url = ("https://searchconsole.googleapis.com/webmasters/v3/sites/" + urllib.parse.quote(prop, safe="")
               + "/searchAnalytics/query")

        def ask(dims, limit):
            body = json.dumps({"startDate": start, "endDate": end_day.isoformat(), "dimensions": dims,
                               "rowLimit": limit}).encode()
            req = urllib.request.Request(url, data=body, headers={"Authorization": "Bearer " + tok,
                                                                  "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r).get("rows") or []
        try:
            return {"site": prop, "start": start, "days": ask(["date"], 40), "queries": ask(["query"], 25),
                    "pages": ask(["page"], 15)}
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            continue
    return f"Search Console answered {last}: add the service account's email as a user of the property."


def google_token(sa):
    b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=")
    now = int(time.time())
    head = b64(json.dumps({"alg": "RS256", "typ": "JWT"}).encode())
    claims = b64(json.dumps({"iss": sa["client_email"], "scope": "https://www.googleapis.com/auth/webmasters.readonly",
                             "aud": sa.get("token_uri") or "https://oauth2.googleapis.com/token",
                             "iat": now, "exp": now + 3600}).encode())
    msg = head + b"." + claims
    fd, keyfile = tempfile.mkstemp()
    try:
        with os.fdopen(fd, "w") as f:
            f.write(sa["private_key"])
        sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", keyfile], input=msg, capture_output=True,
                             check=True).stdout
    finally:
        os.remove(keyfile)
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                   "assertion": (msg + b"." + b64(sig)).decode()}).encode()
    with urllib.request.urlopen(urllib.request.Request(sa.get("token_uri") or "https://oauth2.googleapis.com/token",
                                                       data=body), timeout=30) as r:
        return json.load(r)["access_token"]


# The same counts as alerts_worker's stats(), for reading with wrangler on the owner's computer.
D1_SQL = [
    ("people", "one", "SELECT COUNT(*) n, COALESCE(SUM(often = 'd'), 0) daily, COALESCE(SUM(often = 'w'), 0) weekly, COALESCE(SUM(stars), 0) stars FROM people"),
    ("joined", "all", "SELECT date(created / 1000, 'unixepoch') day, COUNT(*) n FROM people GROUP BY day ORDER BY day"),
    ("waiting", "n", "SELECT COUNT(*) n FROM asks WHERE expires > CAST(strftime('%s','now') AS INTEGER) * 1000"),
    ("follow", "one", "SELECT (SELECT COUNT(*) FROM bills) bills, (SELECT COUNT(DISTINCT person) FROM lists) list_people, (SELECT COUNT(DISTINCT slug) FROM lists) lists, (SELECT COUNT(DISTINCT person) FROM members) member_people, (SELECT COUNT(DISTINCT member) FROM members) members, (SELECT COUNT(DISTINCT bill) FROM follows) followed"),
    ("tallies", "all", "SELECT k, n FROM hits WHERE k LIKE 'sent%' OR k LIKE 'mail%' OR k LIKE 'unsub%' ORDER BY k"),
    ("blocked", "all", "SELECT day, why, COUNT(*) n FROM blocked GROUP BY day, why ORDER BY day"),
]


def email_stats():
    key = os.environ.get("ALERTS_STATS_KEY") or ""
    if not key:
        try:
            key = open(os.path.expanduser("~/.alerts_stats_key")).read().strip()
        except OSError:
            key = ""
    if key:
        req = urllib.request.Request(SITE + "/emails/stats", headers={"Authorization": "Bearer " + key,
                                                                      "User-Agent": "statebilltracker-admin"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:
            return f"The email Worker's counts couldn't be read ({getattr(e, 'code', type(e).__name__)})."
    if os.environ.get("CI"):
        return "Not connected yet: the email Worker's counts need its STATS_KEY (the setup steps are in docs/hosting.md)."
    # (The owner's computer: wrangler, already signed in there, reads the same counts.)
    try:
        out = subprocess.run(["npx", "-y", "wrangler@4.152.0", "d1", "execute", "state-alerts", "--remote", "--json",
                              "--command", "; ".join(q for _, _, q in D1_SQL)],
                             cwd=os.path.join(HERE, "..", "alerts_worker"), capture_output=True, text=True, timeout=180)
        res = json.loads(out.stdout)
    except Exception as e:
        return f"The email counts couldn't be read ({type(e).__name__})."
    d = {"cap": 95, "open": True}
    for (name, kind, _), r in zip(D1_SQL, res):
        rows = r.get("results") or []
        d[name] = rows if kind == "all" else (rows[0] if kind == "one" else rows[0]["n"])
    try:
        cap = re.search(r'DAILY_CAP = "(\d+)"', open(os.path.join(HERE, "..", "alerts_worker", "wrangler.toml")).read())
        d["cap"] = int(cap.group(1))
    except (OSError, AttributeError):
        pass
    return d


# ---------- shaping ----------

def ev_of(rows):
    return {r["path"].lstrip("/"): r for r in rows if r["event"]}


def total(ev, test):
    return sum(r["count"] for p, r in ev.items() if test(p))


def by_day(rows):
    out = {}
    for r in rows:
        for d, n in r["days"].items():
            out[d] = out.get(d, 0) + n
    return out


def days_from(first, last):
    d, out = first, []
    while d <= last:
        out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def clean_title(t):
    """A page's own title without the site's name ("Sen. Lea Webb · New York Bill Tracker": "Sen. Lea Webb")."""
    t = re.sub(r"\s*[·|–]\s*[A-Za-z. ]*Bill Tracker$", "", t or "").strip()
    return "" if t in ("State Bill Tracker", "Shared list") or t.endswith("Bill Tracker") else t


def cut(t, n=80):
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def plural(n, one, many=None):
    return f"{n:,} {one if n == 1 else (many or one + 's')}"


def short(day):
    return datetime.fromisoformat(day).strftime("%b %-d")


# ---------- drawing ----------

def num(n):
    return f"{n:,}" if n else "<span class=dim>0</span>"


def bars(series, cap=None, cap_label="", unit="visits"):
    """A plain bar chart, one bar a day, in HTML (its text stays readable at phone width): each bar's count above it
    while there are 16 bars or fewer, else only the highest; a bar's hover says its day and count (series items are
    (day, n) or (day, n, hover text)). `cap`: a dashed line, drawn only when the bars come within a third of it."""
    if not series:
        return ""
    top = max([x[1] for x in series] + [1])
    near = bool(cap) and top >= cap / 3
    hi = max(top, cap) if near else top
    every = max(1, -(-len(series) // 8))
    cols = []
    for i, x in enumerate(series):
        d, v = x[0], x[1]
        tip = x[2] if len(x) > 2 else f"{short(d)}: {v:,} {unit}"
        show = len(series) <= 16 or v == top
        cols.append(f'<div class=col title="{esc(tip)}"><div class=plot><div class=bv style="height:{100 * v / hi:.1f}%">'
                    f'{f"<span>{v:,}</span>" if show and v else ""}</div></div>'
                    f'<div class=bd>{esc(short(d)) if i % every == 0 else ""}</div></div>')
    line = (f'<div class=capline style="bottom:calc(18px + {cap / hi:.3f} * var(--plot))"><span>{esc(cap_label)}</span></div>'
            if near else "")
    return f'<div class=bars role="img" aria-label="{esc(unit)} a day">{line}{"".join(cols)}</div>'


def table(head, rows, cols, empty="None yet"):
    """rows: [(label_html, n, ...)]; cols: the number columns' heads."""
    out = [f'<div class=tw><table><thead><tr><th>{esc(head)}</th>' + "".join(f"<th class=n>{esc(c)}</th>" for c in cols)
           + "</tr></thead><tbody>"]
    for r in rows:
        out.append(f"<tr><td>{r[0]}</td>" + "".join(f"<td class=n>{num(n) if isinstance(n, int) else n}</td>" for n in r[1:]) + "</tr>")
    if not rows:
        out.append(f'<tr><td colspan={len(cols) + 1} class=dim>{esc(empty)}</td></tr>')
    return "".join(out) + "</tbody></table></div>"


def link(path, label):
    return f'<a href="{esc(SITE + path)}">{esc(label)}</a>'


def section(title, body, note=""):
    return f'<section><h2>{esc(title)}</h2>{f"<p class=note>{note}</p>" if note else ""}{body}</section>'


def skipped(title, why):
    return f'<section><h2>{esc(title)}</h2><p class=dim>{esc(why)}</p></section>'


# ---------- the page ----------

def build(gp, cr, gs, em, now):
    rows, ev = gp["rows"], ev_of(gp["rows"])
    pages = [r for r in rows if not r["event"]]
    titles = {r["path"]: r["title"] for r in rows}
    today = now.astimezone(TZ).date()
    first = datetime.fromisoformat(START.replace("Z", "+00:00")).astimezone(TZ).date()
    span_days = days_from(first, today)
    wk = set(days_from(today - timedelta(days=6), today))
    two = len(span_days) > 8   # a "last 7 days" column once there's more than a week
    cols = ["Page visits"] + (["Last 7 days"] if two else [])

    def n7(r):
        return sum(n for d, n in r["days"].items() if d in wk)

    def counts(rs):
        return (sum(r["count"] for r in rs),) + ((sum(n7(r) for r in rs),) if two else ())

    parts = []

    # Visitors
    visits = sum(r["count"] for r in pages)
    pd = by_day(pages)
    subs = em["people"]["n"] if isinstance(em, dict) else None
    # Different visitors (the owner, 2026-12-18: "I want to know unique visitors"): the counter on every page sends
    # unique/day, unique/week and unique/month once per browser in each (site_meta.counter_tag(), from 2026-12-18), so
    # a week's unique/week events are that week's different browsers (START is when they began).
    # (One event a browser sends with the periods new to it, unique/dwm, unique/dw or unique/d, since Dec 18's second
    # publish; the first that day sent unique/day, unique/week and unique/month apart, and some got lost.)
    NEW = {"day": "d", "week": "w", "month": "m"}
    def unique_days(period):
        out = collections.Counter()
        for k, r in ev.items():
            m = re.fullmatch(r"unique/([dwm]+)", k)
            if (m and NEW[period] in m.group(1)) or k == f"unique/{period}":
                out.update((r.get("days") or {}))
        return out
    def in_period(period, start):
        return sum(n for d, n in unique_days(period).items() if d >= start.isoformat())
    monday = today - timedelta(days=today.weekday())
    week_from = max(monday, first)
    tiles = [("Visitors this week", in_period("week", week_from), f"each browser once, since {short(week_from.isoformat())}"),
             ("Visitors this month", in_period("month", max(today.replace(day=1), first)), "each browser once"),
             ("Page visits", visits, "a person reading three pages is three")]
    if subs is not None:
        tiles.append(("Email subscribers", subs, "confirmed addresses now"))
    body = '<div class=tiles>' + "".join(
        f'<div class=tile><div class=lab>{esc(lab)}</div><div class=big>{n:,}</div><div class=note>{esc(note)}</div></div>'
        for lab, n, note in tiles) + "</div>"
    uday = unique_days("day")
    # Today so far (since midnight Eastern), the page being remade every hour (2026-12-19, the owner): from the same rows,
    # whose days are GoatCounter's (Eastern) days.
    ti = today.isoformat()
    opened = (ev.get("reached/opened") or {}).get("days", {}).get(ti, 0)
    if today >= first:
        body += (f'<p class=today><b>Today so far</b> (since midnight Eastern): {plural(uday.get(ti, 0), "visitor")}, '
                 f'{plural(pd.get(ti, 0), "page visit")}, {plural(opened, "bill")} opened.</p>')
    people = [(d, uday.get(d, 0), f"{short(d)}: {uday.get(d, 0):,} visitors, {pd.get(d, 0):,} page visits") for d in span_days]
    body += '<h3>Visitors a day</h3>' + bars(people, unit="visitors")
    parts.append(section("Visitors", body,
                         "A visitor is a browser: one person on a phone and a laptop counts twice, and a private window "
                         "counts again. Desktop Linux isn’t counted (from Dec 19: a scraper claims to be it), so its few real readers are missing. "
                         "Nothing is kept that could tell who anyone is."))

    # How far people went
    steps = [
        ("Opened a bill", lambda p: p.startswith("opened/"), "opened"),
        ("Opened a part of a bill", lambda p: p.startswith("fold/"), "read"),   # (from Dec 19: reached/read)
        ("Picked a side", lambda p: p.startswith("side/"), "side"),
        ("Opened “Contact lawmakers”", lambda p: p == "act/contact box opened", "box"),
        ("Opened a message", lambda p: p == "act/write", "write"),
        ("Copied or sent it", lambda p: p in ("act/copied", "email-copied-several", "list/email-copied-several")
         or p.startswith(("act/sent/", "email-copied/")), "sent"),
        ("Said “I did this”", lambda p: p == "act/noted" or p.startswith(("act/i did this/", "action-logged/")), "did"),
        ("Starred a bill", lambda p: p.startswith("starred/"), "starred"),
    ]
    # (Since the start and, once there's more than a week, the last 7 days beside it: 2026-12-19, the owner. The bars
    # are the last 7 days' then, so a week's change shows.)
    reach = {k[len("reached/"):]: r for k, r in ev.items() if k.startswith("reached/")}
    vals = [(lab, (reach.get(k) or {}).get("count", 0), n7(reach[k]) if k in reach else 0) for lab, _, k in steps]
    top = max([(w if two else v) for _, v, w in vals] + [1])
    frows = "".join(f'<div class=frow><div class=flab>{esc(lab)}</div><div class=fbar><span style="width:{100 * (w if two else v) / top:.1f}%">'
                    f'</span></div>' + (f'<div class=fn>{w:,}</div>' if two else "") + f'<div class=fn>{v:,}</div></div>' for lab, v, w in vals)
    since = f"Since {short(first.isoformat())}"
    head = ('<div class="frow fhead"><div class=flab></div><div class=fbar></div>' + ('<div class=fn>Last 7 days</div>' if two else "")
            + f'<div class=fn>{since if two else "Visits"}</div></div>')
    parts.append(section("How far people went", '<div class=funnel>' + head + frows + "</div>",
                         "Visits that did each at least once. Not every step follows the one before."
                         + (" The last 7 days appear beside the total from Dec 26." if not two else "")))

    # What people read in a bill (2026-12-19, the owner): the folds opened in a bill (fold/<name>, once per bill shown)
    # and the links out to the legislature's own pages (read/<kind>), each against the bills opened.
    n_open = sum(r["count"] for k, r in ev.items() if k.startswith("opened/")) or 0
    OUT = {"bill-text": "The bill’s text, on the legislature’s site", "summary": "The legislature’s summary",
           "bill-page": "The bill’s page on the legislature’s site", "fiscal-note": "Its fiscal note",
           "veto-copy": "The veto letter’s source", "budget": "The budget", "budget-amendment": "A budget amendment"}
    folds = sorted(((k[len("fold/"):], r["count"]) for k, r in ev.items() if k.startswith("fold/")), key=lambda x: -x[1])
    outs = sorted(((OUT.get(k[len("read/"):], k[len("read/"):]), r["count"]) for k, r in ev.items() if k.startswith("read/")),
                  key=lambda x: -x[1])
    pct = lambda n: f"{100 * n / n_open:.0f}%" if n_open else "–"
    rb = (f'<p>{plural(n_open, "bill")} opened.</p><div class=two>'
          + table("Part opened", [(esc(k), n, pct(n)) for k, n in folds[:20]], ["Bills", "Of bills opened"],
                  "Counted from Dec 19; none yet.")
          + table("Went on to", [(esc(k), n, pct(n)) for k, n in outs[:12]], ["Clicks", "Of bills opened"], "None yet.")
          + "</div>")
    parts.append(section("What people read in a bill", rb,
                         "A part counts once for each bill it was opened in. “Went on to”: links out to the legislature’s own pages."))

    # Bills that moved people to act
    acted = {}
    for k, r in ev.items():
        m = re.match(r"^acted/([a-z]{2})/([^/]+)/(\w+)$", k)
        if m and m.group(1) in NAMES:
            acted.setdefault((m.group(1), m.group(2)), {})[m.group(3)] = r["count"]
    opened = {}
    for k, r in ev.items():
        m = re.match(r"^opened/([a-z]{2})/(.+)$", k)
        if m and m.group(1) in NAMES:
            opened[(m.group(1), m.group(2))] = opened.get((m.group(1), m.group(2)), 0) + r["count"]

    def bill_label(st, n):
        t = clean_title(titles.get(f"/{st}/bill/{n}", ""))
        t = re.sub(r"^.*?\(\d{4}(?:[–-]\d{2,4})?\):\s*", "", t)   # ("New York S8544 (2025–26): Excludes ...")
        lab = f"{st.upper()} {n}"
        return link(f"/{st}/bill/{n}", lab) + (f'<div class=sub>{esc(cut(t))}</div>' if t and t != lab else "")
    order = sorted(acted, key=lambda b: tuple(-acted[b].get(s, 0) for s in ("did", "sent", "write", "box", "side")))
    arows = [(bill_label(*b), opened.get(b, 0), *[acted[b].get(s, 0) for s in STEP_NAMES]) for b in order[:15]]
    parts.append(section("Bills that moved people to act",
                         table("Bill", arows, ["Opened"] + list(STEP_NAMES.values()),
                               "Counted bill by bill from Dec 18’s publish on; none yet."),
                         "Side: picked one. Box: opened “Contact lawmakers”. Message: opened a message to a lawmaker. Did it: said “I did this” or logged an action."))

    # Watchlists, state pages and people's pages (2026-12-19, the owner): what visitors did there, from the counts the
    # pages already send. Each table: the action's plain name, and how many times (most are once a page view).
    def did(rows_spec):
        out = []
        for lab, test in rows_spec:
            n = sum(r["count"] for k, r in ev.items() if test(k))
            if n:
                out.append((esc(lab), n))
        return out
    def by_prefix(prefix, names=None, skip=()):
        res = collections.Counter()
        for k, r in ev.items():
            if k.startswith(prefix) and not any(k.startswith(s) for s in skip):
                rest = k[len(prefix):]
                res[(names or {}).get(rest, rest[:1].upper() + rest[1:])] += r["count"]
        return [(esc(k), n) for k, n in res.most_common(15)]

    # Watchlists: each browser reports its watchlist's size once a day per state (watchlist/<st>/<size>).
    sizes = collections.Counter()
    for k, r in ev.items():
        m = re.fullmatch(r"watchlist/[a-z]{2}/(none|1-5 bills|6-20 bills|21\+ bills)", k)
        if m:
            sizes[m.group(1)] += r["count"]
    with_stars = sum(n for s, n in sizes.items() if s != "none")
    wl = did([
        ("Opened a state’s Watchlist tab", lambda k: k.startswith("move/") and k.endswith("→ watch")),
        ("Opened a bill on a Watchlist tab", lambda k: k == "watchlist/opened a bill"),
        ("Changed how a Watchlist tab is grouped", lambda k: k.startswith("watchlist/group by")),
        ("Opened Your bills", lambda k: k == "your-bills/opened"),
        ("Opened a bill on Your bills", lambda k: k == "your-bills/opened a bill"),
        ("Switched tabs on Your bills", lambda k: k.startswith("your-bills/tab ")),
        ("Changed how Your bills is grouped", lambda k: k.startswith("your-bills/group by")),
        ("Marked all seen", lambda k: k == "your-bills/marked all seen"),
        ("Shared their bills", lambda k: k in ("your-bills/shared", "your-bills/shared for a group") or k.startswith("your-bills/share by")),
        ("Opened “Use on another device”", lambda k: k == "copy/opened"),
        ("Copied or shared that link", lambda k: k in ("copy/copied", "copy/shared")),
        ("Starred a bill", lambda k: k.startswith("starred/")),
        ("Unstarred a bill", lambda k: k.startswith("unstarred/")),
    ])
    wb = (f'<p>Visits to a state’s page by a browser with starred bills there: {with_stars:,} '
          f'({", ".join(f"{s}: {sizes[s]:,}" for s in ("1-5 bills", "6-20 bills", "21+ bills") if sizes[s]) or "none yet"}); '
          f'with none: {sizes["none"]:,}. Counted once a day for each state a browser visits.</p>'
          + table("What they did", wl, ["Times"], "Nothing yet."))
    parts.append(section("Watchlists", wb, "Starred bills are kept in each browser; your own visits aren’t counted."))

    # On a state's page: its tabs, filters and searches, Statistics and How, finding one's legislators, the tips.
    tabs = collections.Counter()
    TAB = {"bills": "Bills", "watch": "Watchlist", "stats": "Statistics", "how": "How laws are made", "person": "A person’s page", "act": "Weigh in"}
    for k, r in ev.items():
        m = re.fullmatch(r"move/(\w+) → (\w+)", k)
        if m:
            tabs[TAB.get(m.group(2), m.group(2))] += r["count"]
    sp = did([
        ("Filtered by topic or issue", lambda k: k.startswith("filter/")),
        ("Opened “Find your legislators”", lambda k: k == "where/opened"),
        ("Found their legislators (from a bill or the box)", lambda k: k.startswith("where/") and k not in ("where/opened", "where/cleared")),
        ("Opened the legislators list", lambda k: k == "legislators/opened"),
        ("Read an explained word", lambda k: k.startswith("tip/")),
        ("Copied a bill’s link", lambda k: k == "bill-link-copied"),
        ("Added a calendar date", lambda k: k.startswith("calendar/")),
        ("Opened a “What changed” comparison", lambda k: k.startswith("vdiff/")),
    ])
    stat = by_prefix("stats/")
    how = by_prefix("how/")
    spb = ('<div class=two>'
           + table("Went to the tab", [(esc(k), n) for k, n in tabs.most_common()], ["Times"], "Nothing yet.")
           + table("What they did", sp, ["Times"], "Nothing yet.")
           + "</div><div class=two>"
           + table("Statistics section", stat, ["Times"], "None yet.")
           + table("How laws are made section", how, ["Times"], "None yet.")
           + "</div>")
    parts.append(section("On a state’s page", spb, "Tabs: switching from another tab (each once a page view)."))

    # Legislators' and the governor's pages.
    pp = did([
        ("Opened a bill from a person’s page", lambda k: k == "person/opened a bill"),
        ("Searched a person’s bills", lambda k: k == "governor/searched"),
        ("Picked a kind of the governor’s record", lambda k: k.startswith("governor/") and k not in ("governor/searched",)),
        ("Followed a legislator or the governor", lambda k: k.startswith("followed-person/")),
        ("Followed their own legislators", lambda k: k == "your-legislators/followed"),
        ("Unfollowed", lambda k: k.endswith("/unfollowed")),
        ("Contacted a lawmaker (call, email, form)", lambda k: k.startswith("contact/")),
    ])
    who = collections.Counter()
    for k, r in ev.items():
        m = re.fullmatch(r"contact/([^/]+)/([^/]+)", k)
        if m:
            who[f"{m.group(1)[:1].upper() + m.group(1)[1:]} by {m.group(2)}"] += r["count"]
    ppb = ('<div class=two>' + table("What they did", pp, ["Times"], "Nothing yet.")
           + table("Contacts", [(esc(k), n) for k, n in who.most_common(10)], ["Times"], "None yet.") + "</div>")
    parts.append(section("Legislators’ and the governor’s pages", ppb,
                         "Visits to these pages are under “What people looked at”. Contacts are clicks on a phone number, email or form, from any page."))

    # What people looked at
    kinds = {}
    for r in pages:
        k = E.page_kind(r["path"])
        kinds.setdefault(k[0], []).append((r, k))
    st_pages, st_open = {}, {}
    for r, k in kinds.get("State pages", []):
        st = r["path"].split("/")[1]
        st_pages.setdefault(st, []).append(r)
    for (st, _), n in opened.items():
        st_open[st] = st_open.get(st, 0) + n
    srows = sorted(set(st_pages) | set(st_open), key=lambda s: -(sum(r["count"] for r in st_pages.get(s, [])) + st_open.get(s, 0)))
    state_t = table("State", [(link(f"/{s}/", NAMES[s]), sum(r["count"] for r in st_pages.get(s, [])), st_open.get(s, 0))
                              for s in srows[:12]], ["Main page visits", "Bills opened"])   # (the state's own page and its sessions; bill pages are their own kind: 2026-12-19, the owner)
    # Stars and follows, item by item (2026-12-18): starred/<st>/<num> (state pages, Your bills, and issue pages from
    # Dec 18), followed-person/<st>/<slug>, list/followed/<slug>, issue/starred/issues/<issue>/ (bills starred there).
    def per(rx):
        out = {}
        for k, r in ev.items():
            m = re.match(rx, k)
            if m and (len(m.groups()) < 2 or m.group(1) in NAMES):
                key = m.groups() if len(m.groups()) > 1 else m.group(1)
                out[key] = out.get(key, 0) + r["count"]
        return out
    starred = per(r"^starred/([a-z]{2})/(.+)$")
    pfollow = per(r"^followed-person/([a-z]{2})/(.+)$")
    lfollow = per(r"^list/followed/([a-z0-9-]+)$")
    istar = per(r"^issue/starred(/issues/.+)$")
    brows = sorted(set(opened) | set(starred), key=lambda b: (-opened.get(b, 0), -starred.get(b, 0)))[:12]
    bill_t = table("Bill", [(bill_label(st, n), opened.get((st, n), 0), starred.get((st, n), 0)) for st, n in brows],
                   ["Times opened", "Starred"])

    def page_table(kind, head, namer, top_n=10, extra=None):
        """extra: (column name, {path: count}) for a count beside the visits (follows, stars)."""
        got = {}
        for r, k in kinds.get(kind, []):
            key = namer(r, k)
            if key:
                got.setdefault(key, []).append(r)
        rs = sorted(got.items(), key=lambda x: -sum(r["count"] for r in x[1]))[:top_n]
        if not extra:
            return table(head, [(link(rr[0]["path"], lab), *counts(rr)) for lab, rr in rs], cols)
        name, by_path = extra
        def ex(rr):
            return sum(by_path.get(r["path"].rstrip("/") + "/", 0) for r in rr)
        return table(head, [(link(rr[0]["path"], lab), *counts(rr), ex(rr)) for lab, rr in rs], cols + [name])

    issue_t = page_table("Issues", "Issue page", lambda r, k: clean_title(titles.get(r["path"], "")) or k[1],
                         extra=("Bills starred", {p.rstrip("/") + "/": n for p, n in istar.items()}))
    def leg_name(r, k):
        st = r["path"].split("/")[1]
        name = clean_title(titles.get(r["path"], "")) or k[1]
        return f"{name} ({NAMES[st]})" if st in NAMES and NAMES[st] not in name else name
    legs_t = page_table("Legislator and governor pages", "Legislator or governor", leg_name,
                        extra=("Followed", {f"/{st}/{slug}/": n for (st, slug), n in pfollow.items()}))

    lists = {}
    for r, k in kinds.get("Shared lists", []):
        m = re.match(r"^/list/([a-z0-9-]+)", r["path"])
        if m:
            lists.setdefault(m.group(1), [0, 0])[0] += r["count"]
    for k, r in ev.items():
        m = re.match(r"^list/opened/([a-z0-9-]+)$", k)
        if m:
            lists.setdefault(m.group(1), [0, 0])[1] += r["count"]
    for r in pages:
        m = re.match(r"^/by/([^/]+)/([^/]+)", r["path"])
        if m:
            lists.setdefault("by:" + m.group(1) + "/" + m.group(2), [0, 0])[0] += r["count"]

    def list_name(slug):
        if slug.startswith("by:"):
            return clean_title(titles.get("/by/" + slug[3:], "")) or slug[3:]
        return E.list_title(slug) or clean_title(titles.get(f"/list/{slug}", "")) or f"List {slug}"
    lrows = sorted(lists.items(), key=lambda x: -sum(x[1]))[:10]
    list_t = table("Shared list", [(link("/by/" + s[3:] if s.startswith("by:") else f"/list/{s}", list_name(s)), a, b,
                                    lfollow.get(s, 0)) for s, (a, b) in lrows], ["Page visits", "Opened", "Followed"])
    other_t = page_table("Other", "Other pages", lambda r, k: k[1])
    front = sum(r["count"] for r, _ in kinds.get("Front page", []))
    parts.append(section("What people looked at",
                         f"<div class=two>{state_t}{bill_t}{issue_t}{legs_t}{list_t}{other_t}</div>",
                         f"The front page: {front:,} visits. “Times opened” counts a bill opened in any list. Stars and follows are "
                         f"counted one by one from Dec 18; bills starred on issue pages from Dec 18."))

    # Where people said they live (2026-12-18): the address lookup (found or not; "Use my location" is lookup/here-...),
    # a county chosen (county-in/<st>/<county> from Dec 18; county/<county> before, without the state), and Your
    # legislators. Counts only: the address itself is never sent anywhere but the Census Bureau's lookup.
    look = {w: total(ev, lambda p, w=w: p == f"lookup/{w}") for w in ("found", "not-found", "here-found", "here-not-found")}
    yl = {w: total(ev, lambda p, w=w: p == f"your-legislators/{w}") for w in ("found", "not-found")}
    counties = per(r"^county-in/([a-z]{2})/(.+)$")
    old_c = {k[7:]: r["count"] for k, r in ev.items() if k.startswith("county/")}
    crow = sorted(counties.items(), key=lambda x: -x[1])[:12]
    ctable = (table("County chosen", [(f"{esc(c)} ({NAMES[st]})", n) for (st, c), n in crow], ["Times"]) if crow else
              table("County chosen", [(esc(c), n) for c, n in sorted(old_c.items(), key=lambda x: -x[1])[:12]], ["Times"],
                    "No county chosen yet."))
    wbody = (f"<p>Address lookups on state pages: {look['found']:,} found the person’s legislators, {look['not-found']:,} didn’t. "
             f"“Use my location”: {look['here-found']:,} found, {look['here-not-found']:,} didn’t. "
             f"On Your legislators: {yl['found']:,} found, {yl['not-found']:,} didn’t.</p>" + ctable)
    parts.append(section("Where people said they live", wbody,
                         "Counts only. Addresses go to the Census Bureau’s lookup and are never kept or counted."))

    # Searches
    used, nothing = total(ev, lambda p: p == "search/used"), total(ev, lambda p: p == "search/found nothing")
    home = {w: total(ev, lambda p, w=w: p == f"home/search/{w}") for w in ("found bills", "found a page", "found nothing")}
    words = {}
    for k, r in ev.items():
        m = re.match(r"^search/nothing/([a-z]{2})/(.+)$", k) or re.match(r"^home/search/nothing/()(.+)$", k)
        if m:
            key = (m.group(1), m.group(2))
            words[key] = words.get(key, 0) + r["count"]
    wrows = [(esc(w) + (f' <span class=dim>{esc(NAMES.get(st, st))}</span>' if st else ' <span class=dim>front page</span>'), n)
             for (st, w), n in sorted(words.items(), key=lambda x: -x[1])[:20]]
    sbody = (f'<p>On states’ pages, {plural(used, "visit")} searched and {nothing:,} found nothing. On the front page, '
             f'{plural(home["found bills"], "search", "searches")} found bills, {home["found a page"]:,} found a page, and '
             f'{home["found nothing"]:,} found nothing.</p>'
             + table("Searched for, found nothing", wrows, ["Times"]))
    parts.append(section("Searches", sbody))

    # The front page's issues line (home.html's .isrow, from 2026-12-19): which links people followed.
    irows = []
    for k, r in sorted(ev.items(), key=lambda x: -x[1]["count"]):
        m = re.fullmatch(r"home/issues line/([a-z0-9-]+)", k)
        if m:
            i = m.group(1)
            irows.append((link("/issues/", "All issues") if i == "all" else link(f"/issues/{i}/", page_name(f"/issues/{i}/", titles)),) + counts([r]))
    parts.append(section("Front page: the issues line", table("Clicked", irows, cols, "No clicks yet."),
                         "The links under the front page’s search box (from Dec 19)."))

    # Where readers are: US states
    st_all, st_wk = (gp.get("states") or {}).get("all"), (gp.get("states") or {}).get("wk") or {}
    if st_all is not None:
        srows = [(esc(n or "State not known"), c) + ((st_wk.get(n, 0),) if two else ())
                 for n, c in sorted(st_all.items(), key=lambda x: (x[0] == "", -x[1]))]
        parts.append(section("Where readers are", table("US state", srows, cols, "No visits yet."),
                             "From each visit’s internet connection, not anything the reader entered: phone networks and VPNs "
                             "often place people at a hub, so states with big network hubs (Virginia, Illinois) run high."))

    # Where visitors came from
    rrows = []
    for lab, got in sorted(gp["landed"].items(), key=lambda x: -sum(x[1].values()))[:14]:
        top3 = sorted(got.items(), key=lambda x: -x[1])[:3]
        where = ", ".join(f'{link(p, page_name(p, titles))} <span class=dim>{c:,}</span>' for p, c in top3)
        rrows.append((f"{esc(lab)}" + (f'<div class=sub>{where}</div>' if where else ""), sum(got.values())))
    parts.append(section("Where visitors came from", table("Came from, and the pages they landed on most", rrows, ["Visits"]),
                         "Visits that arrived from outside the site, by the page they arrived on."))

    # Google
    if isinstance(gs, dict):
        clicks = sum(r["clicks"] for r in gs["days"])
        imps = sum(r["impressions"] for r in gs["days"])
        gb = (f'<p>Last 28 days of Google’s numbers (from {short(gs["start"])}; they run about two days behind): '
              f'{clicks:,} clicks from {imps:,} times the site was shown in results.</p>'
              + bars([(r["keys"][0], int(r["clicks"])) for r in gs["days"]], unit="clicks")
              + '<div class=two>'
              + table("Searched for", [(esc(r["keys"][0]), int(r["clicks"]), int(r["impressions"])) for r in gs["queries"]], ["Clicks", "Shown"])
              + table("Page", [(link(urllib.parse.urlparse(r["keys"][0]).path or "/", page_name(urllib.parse.urlparse(r["keys"][0]).path or "/", titles)),
                                int(r["clicks"]), int(r["impressions"])) for r in gs["pages"]], ["Clicks", "Shown"])
              + "</div>")
        parts.append(section("Google search", gb))
    else:
        parts.append(skipped("Google search", gs))

    # Email alerts
    if isinstance(em, dict):
        tal = {x["k"]: x["n"] for x in em.get("tallies") or []}
        sent = {k[4:]: n for k, n in tal.items() if k.startswith("sent")}
        conf = {k[4:]: n for k, n in tal.items() if k.startswith("mail")}
        unsub = sum(n for k, n in tal.items() if k.startswith("unsub"))
        blocked = em.get("blocked") or []
        joined = {x["day"]: x["n"] for x in em.get("joined") or []}
        p, f = em["people"], em.get("follow") or {}
        tday = today.isoformat()
        eb = '<div class=tiles>' + "".join(
            f'<div class=tile><div class=lab>{esc(lab)}</div><div class=big>{n:,}</div><div class=note>{esc(note)}</div></div>'
            for lab, n, note in [
                ("Subscribers", p["n"], f'{p["daily"]:,} daily, {p["weekly"]:,} weekly'),
                ("Waiting to confirm", em.get("waiting") or 0, "asked in the last 7 days"),
                ("Alert emails today", sent.get(tday, 0), f'the Worker stops at {em["cap"]} a day'),
            ]) + "</div>"
        sd = [d for d in span_days if d >= min(list(sent) + list(conf) + [tday])]
        most = max([sent.get(d, 0) for d in sd] + [0])
        if len([d for d in sd if d in sent or d in conf]) >= 3:
            eb += '<h3>Emails sent a day</h3>' + bars(
                [(d, sent.get(d, 0) + conf.get(d, 0), f"{short(d)}: {sent.get(d, 0):,} alerts, {conf.get(d, 0):,} confirming or sign-in")
                 for d in sd], cap=em["cap"], cap_label=f'{em["cap"]} a day: the cap for alerts', unit="emails")
        eb += (f'<p>Most alert emails in a day: {most:,} of the {em["cap"]} allowed'
               + (f'; confirming and sign-in emails: {sum(conf.values()):,} in all' if conf else "") + ".</p>")
        bl = {}
        for x in blocked:
            bl[x["why"]] = bl.get(x["why"], 0) + x["n"]
        bl_text = ", ".join(f'{n:,} {w}' for w, n in sorted(bl.items())) or "none"
        eb += (f'<p>Sign-ups confirmed: {sum(joined.values()):,} in all, {sum(n for d, n in joined.items() if d in wk):,} in the '
               f'last 7 days. Stopped by Resend (bounced, called spam or refused): {bl_text}. Unsubscribed: {unsub:,}'
               f'{" (counted from the Worker’s next upload)" if not any(k.startswith("unsub") for k in tal) else ""}.</p>'
               f'<p class=note>They follow {f.get("bills", 0):,} starred bills, {f.get("lists", 0):,} lists '
               f'({f.get("list_people", 0):,} people) and {f.get("members", 0):,} legislators '
               f'({f.get("member_people", 0):,} people): {f.get("followed", 0):,} bills in all.'
               + ("" if em.get("open", True) else " Sign-ups are still limited to the test addresses.")
               + (" Emails a day before the Worker’s next upload: only the last two days were kept." if not conf else "")
               + "</p>")
        parts.append(section("Email alerts", eb))
    else:
        parts.append(skipped("Email alerts", em))

    # Contributions (2026-12-19, the owner): the About page's visits, the "Glad this helped" note (shown once in 90 days
    # after someone acts: support/shown, support/give its "chip in"), and clicks on any contribute link by where it was
    # (site_meta.counter_tag(): support/clicked/footer, about, note, other; from Dec 19). Counts only; Stripe has the money.
    evc = lambda k: (ev.get(k) or {}).get("count", 0)
    about = sum(r["count"] for r in pages if r["path"].rstrip("/") == "/about")
    places = {"footer": "Footers", "about": "The About page", "note": "The “Glad this helped” note", "other": "Elsewhere"}
    crow = [(lab, evc(f"support/clicked/{k}")) for k, lab in places.items()]
    cb = (f'<p>About page: {plural(about, "visit")}. The “Glad this helped” note was shown {plural(evc("support/shown"), "time")}, '
          f'and its “chip in” link clicked {plural(evc("support/give"), "time")}.</p>'
          + table("Contribute link clicked from", crow, ["Clicks"]))
    parts.append(section("Contributions", cb, "Clicks counted from Dec 19. Contributions themselves are in Stripe."))

    # Crawlers
    if cr is None:
        parts.append(skipped("Crawlers", "Not read: no key for the crawler counter."))
    elif "error" in cr:
        parts.append(skipped("Crawlers", "The crawler counter couldn’t be read: " + cr["error"]))
    else:
        ck = {}
        for r in cr["top"]:
            k = E.page_kind(r["path"])[0]
            ck[k] = ck.get(k, 0) + r["count"]
        alls = sum(s.get("count", 0) for s in cr["systems"]) or 1
        sysx = ", ".join(f'{esc(s.get("name") or "?")} {100 * s.get("count", 0) / alls:.0f}%' for s in cr["systems"][:3])
        cb = (f'<p>{cr["total"]:,} page visits where no person showed up (no touch, click, key or reading time), kept on '
              f'their own counter and left out of everything above. Mostly {sysx}.</p>'
              + bars([(d, cr["days"].get(d, 0)) for d in span_days], unit="crawler visits")
              + '<div class=two>'
              + table("Kind of page", [(esc(k), n) for k, n in sorted(ck.items(), key=lambda x: -x[1])], ["Visits"])
              + table("Page", [(link(r["path"], page_name(r["path"], {r["path"]: r["title"]})), r["count"]) for r in cr["top"][:10]], ["Visits"])
              + "</div>")
        parts.append(section("Crawlers", cb))

    when = now.astimezone(TZ).strftime("%b %-d, %Y, %-I:%M %p").replace("AM", "a.m.").replace("PM", "p.m.")
    lede = ((f"From {short(first.isoformat())}, when the site began counting each visitor once, to today. " if today >= first
             else f"Counting starts {short(first.isoformat())}; the first numbers appear within the hour. ")
            + f"Updated {when} (Eastern).")
    foot = (f"Before {short(first.isoformat())}, counted in other ways (and until Dec 14 with crawlers): "
            f"{gp['before']:,} page visits from Nov 21, left out above. From GoatCounter (two counters: people and crawlers), Google Search Console and "
            f"the email Worker’s own counts. Counts only: nothing here names a person.")
    return (PAGE.replace("{{lede}}", esc(lede)).replace("{{body}}", "\n".join(parts)).replace("{{foot}}", esc(foot)))


def page_name(path, titles):
    t = clean_title(titles.get(path, ""))
    k = E.page_kind(path)
    if k and k[0] == "Bill pages":
        return k[1]
    return t or (k[1] if k else path)


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>Readership · State Bill Tracker</title>
<style>
:root{--bg:#fbfaf8;--card:#fff;--ink:#1d1d1f;--mute:#6b6b70;--line:#e6e3de;--accent:#2f5d8a;--bar:#2f5d8a;--track:#eeebe6;--grid:#ebe8e3}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#16171a;--card:#1f2024;--ink:#ececee;--mute:#9a9aa2;--line:#33343a;--accent:#8db4dc;--bar:#6f9fd0;--track:#2a2b30;--grid:#2c2d33}}
:root[data-theme="dark"]{--bg:#16171a;--card:#1f2024;--ink:#ececee;--mute:#9a9aa2;--line:#33343a;--accent:#8db4dc;--bar:#6f9fd0;--track:#2a2b30;--grid:#2c2d33}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}
main{max-width:900px;margin:0 auto;padding:32px 16px 48px}
h1{font-size:26px;margin:0 0 4px;letter-spacing:-.01em}
.lede{color:var(--mute);margin:0 0 32px}
.today{margin:4px 0 20px}
h2{font-size:19px;margin:0 0 6px;letter-spacing:-.005em}
h3{font-size:13px;color:var(--mute);font-weight:600;margin:18px 0 4px}
section{margin:0 0 40px}
p{margin:0 0 12px}
.note{color:var(--mute);font-size:13px;margin:0 0 12px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px;margin:8px 0 4px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.lab{font-weight:600;font-size:14px}.big{font-size:30px;font-weight:650;line-height:1.1;margin:4px 0 2px;font-variant-numeric:tabular-nums}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{overflow-wrap:anywhere;padding:7px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
tbody tr:last-child td{border-bottom:0}
th{font-size:13px;color:var(--mute);font-weight:600}
.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;width:4.5em}
.tw{overflow-x:auto;border-radius:10px}
.sub{color:var(--mute);font-size:13px;margin-top:2px}
.dim{color:var(--mute)}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.bars{--plot:110px;position:relative;display:flex;gap:2px;align-items:stretch;margin:4px 0 8px;border-bottom:0}
.col{flex:1 1 0;min-width:0;display:flex;flex-direction:column}
.plot{height:var(--plot);display:flex;align-items:flex-end;border-bottom:1px solid var(--grid);padding-top:16px;box-sizing:content-box}
.bv{width:100%;max-width:64px;margin:0 auto;background:var(--bar);border-radius:4px 4px 0 0;position:relative;min-height:1px}
.bv span{position:absolute;bottom:100%;left:50%;transform:translateX(-50%);font-size:12px;color:var(--mute);padding-bottom:2px;white-space:nowrap;font-variant-numeric:tabular-nums}
.col:hover .bv{opacity:.8}
.bd{height:18px;box-sizing:border-box;padding-top:3px;font-size:12px;line-height:14px;color:var(--mute);text-align:center;white-space:nowrap}
.capline{position:absolute;left:0;right:0;border-top:1.5px dashed var(--mute);pointer-events:none}
.capline span{position:absolute;right:0;bottom:2px;font-size:12px;color:var(--mute);background:var(--bg);padding-left:4px}
.funnel{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:8px 14px}
.frow{display:grid;grid-template-columns:minmax(120px,15em) 1fr 4.5em;gap:12px;align-items:center;padding:5px 0}
.funnel:has(.fn+.fn) .frow{grid-template-columns:minmax(120px,15em) 1fr 4.5em 4.5em}
.fhead{font-size:13px;color:var(--mute);font-weight:600;padding:0 0 2px}
.fbar{height:14px;background:var(--track);border-radius:4px;overflow:hidden}.fhead .fbar{background:none}
.fbar span{display:block;height:100%;background:var(--bar);border-radius:0 4px 4px 0;min-width:2px}
.fn{text-align:right;font-variant-numeric:tabular-nums}
footer{color:var(--mute);font-size:13px;border-top:1px solid var(--line);padding-top:12px}
@media (max-width:640px){.two{grid-template-columns:1fr}.big{font-size:26px}th,td{padding:7px 8px}.n{width:auto}th:first-child,td:first-child{min-width:5em}
 .frow,.funnel:has(.fn+.fn) .frow{grid-template-columns:1fr 4em;row-gap:2px}.frow .fbar{grid-column:1/-1;grid-row:2}
 .funnel:has(.fn+.fn) .frow{grid-template-columns:1fr 4em 4em}}
</style></head><body><main>
<h1>Readership</h1>
<p class=lede>{{lede}}</p>
{{body}}
<footer>{{foot}}</footer>
</main></body></html>
"""


def main(a):
    # (--load FILE: draw from what an earlier run kept with --save FILE, to work on the page without reading again.)
    opt = {k: a[a.index(k) + 1] for k in ("--save", "--load") if k in a}
    a = [x for i, x in enumerate(a) if x not in opt.values() and x not in opt]
    out = a[0] if a else "readership.html"
    if "--load" in opt:
        d = json.load(open(opt["--load"]))
        now = datetime.fromisoformat(d["now"])
        gp, cr, gs, em = d["gp"], d["cr"], d["gs"], d["em"]
    else:
        tok = G.token()
        if not tok:
            sys.exit("no GOATCOUNTER_TOKEN (or ~/.goatcounter_token)")
        now = datetime.now(timezone.utc)
        end = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        gp = gc_people(tok, end)
        cr = gc_crawlers(end)
        gs = gsc(now.astimezone(TZ).date() - timedelta(days=1))
        em = email_stats()
    if "--save" in opt:
        with open(opt["--save"], "w") as f:
            json.dump({"now": now.isoformat(), "gp": gp, "cr": cr, "gs": gs, "em": em}, f)
    page = build(gp, cr, gs, em, now)
    tmp = out + ".tmp"
    with open(tmp, "w") as f:
        f.write(page)
    os.replace(tmp, out)
    print(f"{out}: {len(page):,} bytes; {len(gp['rows'])} paths; Search Console: {'yes' if isinstance(gs, dict) else 'no'}; "
          f"emails: {'yes' if isinstance(em, dict) else 'no'}; crawlers: {'yes' if cr and 'error' not in cr else 'no'}")


if __name__ == "__main__":
    main(sys.argv[1:])

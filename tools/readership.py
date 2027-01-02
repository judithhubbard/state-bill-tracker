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
# Midnight Eastern, Dec 21: the first whole day of people counts (people/<step>), so every part of the page starts the same
# day (2026-12-21, the owner: parts said "since Dec 19" and others "from Dec 21"). The one-signal counter began Dec 19;
# those two days are in the footnote's "before" total.
START = "2026-12-21T05:00:00Z"
# (2026-12-18, the owner: "I don't like having these mixed and confusing metrics ... we can start the counter now". The
# page counts from Dec 18's publish, when every page began counting each browser once a day, week and month
# (unique/...) and each visit's furthest steps (reached/...): one measure for each question. Earlier counts, made other
# ways, are one line at the end.)
LAUNCH = "2026-11-21T00:00:00Z"
TZ = ZoneInfo("America/New_York")
TOP_PAGES_FOR_REFS = 120  # pages whose own referrers are read (one request each, a second apart)
NAMES = E.NAMES
esc = E.esc
# ("Sent" was the click that hands the draft to their own email program, or copies it: the site can't see whether it
# went. "Said they did": they answered yes to "Did you send it?", or "I did this", or logged an action. 2026-12-29.)
STEP_NAMES = {"side": "Side", "box": "Box", "write": "Message", "sent": "Emailed or copied", "did": "Said they did"}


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
    ids = ",".join(str(r["id"]) for r in rows if not r["event"])
    for key, s in (("all", START), ("wk", (datetime.fromisoformat(end.replace("Z", "+00:00")) - timedelta(days=7)).strftime("%Y-%m-%dT%H:00:00Z"))):
        time.sleep(G.PAUSE)
        try:
            # (Page visits only: without include_paths every event counted as a visit, 2026-12-20: Indiana's 100 were one
            # browser's clicks, and the column added to six times the page visits.)
            d = G.get(f"stats/locations/US?start={max(s, START)}&end={end}&limit=60&include_paths={ids}", tok)
            states[key] = {x.get("name") or "": x.get("count") or 0 for x in d.get("stats") or []}
        except RuntimeError:
            states[key] = None
    return {"rows": rows, "landed": landed, "states": states,
            "before": (before.get("total") or 0) - (before.get("total_events") or 0)}


def gc_flows():
    """Where visits went after the page they started on (2026-12-20, the owner: "if they arrive on the main page, where
    do they go? If they arrive on a bill page?"), from GoatCounter's export of single page views (kept since Dec 19's
    evening): each visit's own session code (GoatCounter's, short-lived, naming no one), its pages in order. Counts only:
    {kind of first page: {"n": visits, "next": {what came next: visits}}}, or a reason it couldn't be read. One export an
    hour is allowed; the page is remade hourly. The key: GOATCOUNTER_EXPORT_TOKEN (or ~/.goatcounter_export_token)."""
    import csv, gzip, io
    tok = os.environ.get("GOATCOUNTER_EXPORT_TOKEN") or ""
    if not tok:
        try:
            tok = open(os.path.expanduser("~/.goatcounter_export_token")).read().strip()
        except OSError:
            return "no export key"
    def call(path, body=None):
        req = urllib.request.Request(G.SITE + path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()
    try:
        x = json.loads(call("export", {"format": "csv"}))
        for _ in range(30):
            time.sleep(5)
            st = json.loads(call(f"export/{x['id']}"))
            if st.get("finished_at"):
                break
        else:
            return "the export didn’t finish in time"
        raw = call(f"export/{x['id']}/download")
    except urllib.error.HTTPError as e:
        return "GoatCounter allows one export an hour; next hour’s update will have it" if e.code == 429 else f"export failed (HTTP {e.code})"
    except Exception as e:
        return f"export failed ({type(e).__name__})"
    try:
        raw = gzip.decompress(raw)
    except OSError:
        pass
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8", "replace"))))
    head, rows = rows[0], rows[1:]
    col = {h.lstrip("0123456789"): i for i, h in enumerate(head)}   # (the first heading carries the format's number: "2Path")
    visits = collections.defaultdict(list)
    for r in rows:
        # (From START, like the rest of the page: 2026-12-21.)
        if len(r) < len(head) or r[col["Bot"]] not in ("0", "") or r[col["Path"]].startswith("/admin") or r[col["Date"]] < START:
            continue
        visits[r[col["Session"]]].append((r[col["Date"]], r[col["Event"]] in ("1", "true"), r[col["Path"]]))
    out = {}
    for xs in visits.values():
        xs.sort()
        pv = [p for _, ev, p in xs if not ev]
        if not pv:
            continue
        first = E.page_kind(pv[0])[0]
        nxt = next((E.page_kind(p)[0] for p in pv[1:] if p.rstrip("/") != pv[0].rstrip("/")), None)
        if not nxt:
            evs = [p.lstrip("/") for _, ev, p in xs if ev]
            nxt = ("Stayed and opened a bill there" if any(e.startswith("opened/") for e in evs) else
                   "Stayed and used the page" if any(not e.startswith(("unique/", "visit/", "watchlist/", "watchlists/")) for e in evs) else "Left")
        o = out.setdefault(first, {"n": 0, "next": {}})
        o["n"] += 1
        o["next"][nxt] = o["next"].get(nxt, 0) + 1
    return {"since": max(START, min((r[col["Date"]] for r in rows), default=START)), "flows": out}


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
    ("waiting", "n", "SELECT COUNT(DISTINCT email) n FROM asks WHERE expires > CAST(strftime('%s','now') AS INTEGER) * 1000 AND email NOT IN (SELECT email FROM people)"),
    ("follow", "one", "SELECT (SELECT COUNT(*) FROM bills) bills, (SELECT COUNT(DISTINCT person) FROM bills) bill_people, (SELECT COUNT(DISTINCT person) FROM lists) list_people, (SELECT COUNT(DISTINCT slug) FROM lists) lists, (SELECT COUNT(DISTINCT person) FROM members) member_people, (SELECT COUNT(DISTINCT member) FROM members) members, (SELECT COUNT(DISTINCT bill) FROM follows) followed"),
    ("tallies", "all", "SELECT k, n FROM hits WHERE k LIKE 'sent%' OR k LIKE 'mail%' OR k LIKE 'unsub%' OR k LIKE 'short%' ORDER BY k"),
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


def weekly(series, unit):
    """Daily (day, n, ...) as one bar a week (Monday to Sunday): the week's average a day, rounded."""
    weeks = collections.OrderedDict()
    for x in series:
        d = datetime.fromisoformat(x[0]).date()
        weeks.setdefault((d - timedelta(days=d.weekday())).isoformat(), []).append(x[1])
    return [(w, round(sum(v) / len(v)), f"Week of {short(w)}: {sum(v) / len(v):,.1f} {unit} a day") for w, v in weeks.items()]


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


def sid(title):
    return re.sub(r"[^a-z]+", "-", title.lower()).strip("-")


def section(title, body, note=""):
    return f'<section id="{sid(title)}"><h2>{esc(title)}</h2>{f"<p class=note>{note}</p>" if note else ""}{body}</section>'


def skipped(title, why):
    return f'<section id="{sid(title)}"><h2>{esc(title)}</h2><p class=dim>{esc(why)}</p></section>'


# ---------- the page ----------

def window(gp, cr, lo, hi):
    """The counts of the days from lo through hi (ISO dates, Eastern), for one time span of the page: each path's days
    in it and their sum. The parts GoatCounter gives only for the whole period (where visits came from, their first
    pages, the crawlers' pages) stay as they are; build() leaves them out or says so."""
    def w(r):
        days = {d: n for d, n in (r.get("days") or {}).items() if lo <= d <= hi}
        return {**r, "days": days, "count": sum(days.values())}
    rows = [x for x in (w(r) for r in gp["rows"]) if x["count"]]
    cr2 = cr
    if cr and "error" not in cr and "days" in cr:
        days = {d: n for d, n in cr["days"].items() if lo <= d <= hi}
        cr2 = {**cr, "days": days, "total": sum(days.values())}
    return {**gp, "rows": rows}, cr2


# The page's time spans (2026-12-22, the owner approved a choice of span on 2026-12-21, in place of fixed periods): each
# built in turn from the same reading, shown one at a time by the buttons at the top. A span is offered once it differs
# from "Since" (Last 7 days from the 8th day of counts on).
def spans(now):
    today = now.astimezone(TZ).date()
    first = datetime.fromisoformat(START.replace("Z", "+00:00")).astimezone(TZ).date()
    out = [("all", f"Since {short(first.isoformat())}", None, None)]
    for key, lab, lo, hi in (("today", "Today", today, today), ("yesterday", "Yesterday", today - timedelta(days=1), today - timedelta(days=1)),
                             ("7", "Last 7 days", today - timedelta(days=6), today), ("30", "Last 30 days", today - timedelta(days=29), today)):
        if hi >= first and (key in ("today", "yesterday") or lo > first):
            out.append((key, lab, lo, hi))
    return out


def build(gp, cr, gs, em, now, span=None):
    """One time span's page (span: (key, label, first day, last day), or None for the whole period)."""
    if span and span[2]:
        gp, cr = window(gp, cr, span[2].isoformat(), span[3].isoformat())
    rows, ev = gp["rows"], ev_of(gp["rows"])
    pages = [r for r in rows if not r["event"]]
    titles = {r["path"]: r["title"] for r in rows}
    today = now.astimezone(TZ).date()
    first = datetime.fromisoformat(START.replace("Z", "+00:00")).astimezone(TZ).date()
    whole = not (span and span[2])
    last = today if whole else span[3]
    if not whole:
        first = max(first, span[2])
    span_days = days_from(first, last)
    wk = set(days_from(today - timedelta(days=6), today))
    # (No "Last 7 days" column since the choice of span: the span is the period.)
    two = False
    # The period in words, for the notes ("since Dec 21", "today", "in the last 7 days").
    period = (f"since {short(first.isoformat())}" if whole else {"today": "today", "yesterday": "yesterday"}.get(span[0], f"in the {span[1].lower()}"))
    cols = ["Page visits"] + (["Last 7 days"] if two else [])

    def n7(r):
        return sum(n for d, n in r["days"].items() if d in wk)

    def counts(rs):
        return (sum(r["count"] for r in rs),) + ((sum(n7(r) for r in rs),) if two else ())

    parts = []
    glance = []   # (the headline numbers at the top, each a link to its section: 2026-12-20, the owner)
    # (2026-12-20, the owner: five questions in turn, who came, what for, did they find something, did they act, what else
    # they used; rows with nothing in them left out, unused features named in one line.)
    evc = lambda k: (ev.get(k) or {}).get("count", 0)

    # ---- 1. Who came ----
    visits = sum(r["count"] for r in pages)
    pd = by_day(pages)
    # Different visitors (the owner, 2026-12-18: "I want to know unique visitors"): the counter on every page sends one
    # event with the periods new to the browser, unique/dwm, unique/dw or unique/d (site_meta.counter_tag()), so a
    # week's events with "w" are that week's different browsers. One with "d" but no "m" is a browser already counted
    # this month: a returning visitor.
    NEW = {"day": "d", "week": "w", "month": "m"}
    def unique_days(period, returning=None):
        out = collections.Counter()
        for k, r in ev.items():
            m = re.fullmatch(r"unique/([dwm]+)", k)
            if m and NEW[period] in m.group(1) and (returning is None or returning == ("m" not in m.group(1))):
                out.update((r.get("days") or {}))
            elif k == f"unique/{period}" and returning is None:
                out.update((r.get("days") or {}))
        return out
    def in_period(period, start, returning=None):
        return sum(n for d, n in unique_days(period, returning).items() if d >= start.isoformat())
    monday = today - timedelta(days=today.weekday())
    week_from = max(monday, first)
    uday = unique_days("day")
    back_days = unique_days("day", returning=True)
    # (A day's visitors are at least its new browsers, visit/first: until 2026-12-24 a page sent its four counts at once
    # and the last, unique/..., often didn't arrive (Dec 24 had 2 visit/first and no unique/...). site_meta.counter_tag()
    # now spaces them and sends unique/ first.)
    for d, k in ((ev.get("visit/first") or {}).get("days") or {}).items():
        uday[d] = max(uday.get(d, 0), k)
    back_wk = sum(n for d, n in back_days.items() if d >= week_from.isoformat())
    if whole:
        # (The headline's visitors are the chosen range's, not this week's, 2026-12-30, the owner. GoatCounter counts a
        # browser once a month at most, so a range over two months adds the months up.)
        one_month = (first.year, first.month) == (today.year, today.month)
        glance.append(("Visitors", in_period("month", first), "each browser once" if one_month else "each browser once a month, added up", "who-came"))
        tiles = [("Visitors this month", in_period("month", max(today.replace(day=1), first)), "each browser once"),
                 ("Came back this week", back_wk, "visitors seen earlier this month, once a day"),
                 ("Page visits", visits, "a person reading three pages is three")]
    else:
        # (A browser is counted once a day, so over several days these add up visitor-days.)
        one = len(span_days) == 1
        v_n, b_n = sum(uday.get(d, 0) for d in span_days), sum(back_days.get(d, 0) for d in span_days)
        glance.append(("Visitors", v_n, "each browser once" if one else "each browser once a day, added up", "who-came"))
        tiles = [("Visitors", v_n, "each browser once" if one else "each browser once a day, added up"),
                 ("Came back", b_n, "seen earlier in the month"),
                 ("Page visits", visits, "a person reading three pages is three")]
    body = '<div class=tiles>' + "".join(
        f'<div class=tile><div class=lab>{esc(lab)}</div><div class=big>{n:,}</div><div class=note>{esc(note)}</div></div>'
        for lab, n, note in tiles) + "</div>"
    ti = today.isoformat()
    opened_today = (ev.get("reached/opened") or {}).get("days", {}).get(ti, 0)
    if whole and today >= first:
        body += (f'<p class=today><b>Today so far</b> (since midnight Eastern): {plural(uday.get(ti, 0), "visitor")} '
                 f'({back_days.get(ti, 0):,} back again), {plural(pd.get(ti, 0), "page visit")}, {plural(opened_today, "bill")} opened.</p>')
    people = [(d, uday.get(d, 0), f"{short(d)}: {uday.get(d, 0):,} visitors ({back_days.get(d, 0):,} back again), "
               f"{pd.get(d, 0):,} page visits") for d in span_days]
    # (Page visits a day beside it, 2026-12-21, the owner asked for one like it.)
    visits_day = [(d, pd.get(d, 0), f"{short(d)}: {pd.get(d, 0):,} page visits, {uday.get(d, 0):,} visitors") for d in span_days]
    # (One above the other, day under day, 2026-12-29, the owner. Past six weeks, a bar a week, each the week's daily
    # average, so the bars stay wide enough to read at phone width.)
    head = "a day"
    if len(span_days) > 42:
        people, visits_day = weekly(people, "visitors"), weekly(visits_day, "page visits")
        head = "a day, averaged by week"
    body += (f'<div class=stack><h3>Visitors {head}</h3>' + bars(people, unit="visitors")
             + f'<h3>Page visits {head}</h3>' + bars(visits_day, unit="page visits") + '</div>')
    # Where they came from (each page's referrers) and where they are (US states, page visits only).
    rrows = []
    for lab, got in sorted(gp["landed"].items(), key=lambda x: -sum(x[1].values()))[:14]:
        top3 = sorted(got.items(), key=lambda x: -x[1])[:3]
        where = ", ".join(f'{link(p, page_name(p, titles))} <span class=dim>{c:,}</span>' for p, c in top3)
        rrows.append((f"{esc(lab)}" + (f'<div class=sub>{where}</div>' if where else ""), sum(got.values())))
    st_all, st_wk = (gp.get("states") or {}).get("all"), (gp.get("states") or {}).get("wk") or {}
    if not whole:
        st_all = (gp.get("states") or {}).get("wk") if span[0] == "7" else None
    place_t = ""
    if st_all is not None:
        known = sorted(((n, c) for n, c in st_all.items() if n), key=lambda x: -x[1])
        place_t = ('<div class=tw><table><thead><tr><th>Where they are (US state)</th><th class=n>Page visits</th></tr></thead></table>'
                   + '<ul class=cols2>' + "".join(f'<li><span>{esc(n)}</span><span class=n>{c:,}</span></li>' for n, c in known)
                   + "</ul></div><p class=note>"
                   + f'State not known: {st_all.get("", 0):,}. From the internet connection, not anything the reader entered: '
                   f'phone networks and VPNs often place people at a hub (Virginia, Illinois).</p>')
    # Where visits start (2026-12-20, the owner): each page's visits that arrived from outside the site (gp["landed"],
    # by source), added up by page, with the sources beside each.
    starts = collections.defaultdict(collections.Counter)
    for lab, got in gp["landed"].items():
        for pth, c in got.items():
            starts[pth][lab] += c
    srt = sorted(starts.items(), key=lambda x: -sum(x[1].values()))[:12]
    land_rows = [(link(pth, page_name(pth, titles)) + f'<div class=sub>{esc(", ".join(f"{s} {c:,}" for s, c in src.most_common(3)))}</div>',
                  sum(src.values())) for pth, src in srt]
    if whole:
        body += ('<div class=two>' + table("Where visits start", land_rows, ["Visits"], "None yet.")
                 + "<div>" + table("Came from, and the pages they landed on most", rrows, ["Visits"]) + place_t + "</div></div>")
    else:
        # (GoatCounter gives these for the whole period: one request a page, too many to read for every span.)
        body += (place_t + f'<p class=note>Where visits came from and the pages they started on: under '
                 f'“Since {short(datetime.fromisoformat(START.replace("Z", "+00:00")).astimezone(TZ).date().isoformat())}”.</p>')
    parts.append(section("Who came", body,
                         "A visitor is a browser: one person on a phone and a laptop counts twice, and a private window "
                         "counts again. Desktop Linux isn’t counted (from Dec 19: a scraper claims to be it), so its few real readers are missing. "
                         "Nothing is kept that could tell who anyone is."))

    # ---- 2. What they came for ----
    # (The bills table "Bills that moved people to act" counts from the same day as "Did they act"'s people, the first
    # day of people/ counts: one side picked Dec 19 showed in the table and not in the chart, 2026-12-21, the owner.)
    p_start = min((d for k, r in ev.items() if k.startswith("people/") for d in (r.get("days") or {})), default=None)
    def since_p(r):
        return sum(n for d, n in (r.get("days") or {}).items() if d >= p_start) if p_start and r.get("days") else r["count"]
    acted, opened = {}, {}
    for k, r in ev.items():
        m = re.match(r"^acted/([a-z]{2,3})/([^/]+)/(\w+)$", k)
        if m and m.group(1) in NAMES:
            acted.setdefault((m.group(1), m.group(2)), {})[m.group(3)] = since_p(r)
        m = re.match(r"^opened/([a-z]{2,3})/(.+)$", k)
        if m and m.group(1) in NAMES:
            opened[(m.group(1), m.group(2))] = opened.get((m.group(1), m.group(2)), 0) + since_p(r)
    # (And each visit to a bill's own address, /nh/bill/SB129 or another session's /nh/bill/2027/SB129: until 2026-12-30
    # only openings in a list counted, so a bill people reached from a link or a search read "opened once", the owner on NH
    # SB129. The list's event names no session, so the two sessions' SB129 are one row, linked to the address seen.)
    bill_at = {}
    for r in pages:
        m = re.match(r"^/([a-z]{2,3})/bill/(?:\d{4}/)?([^/]+?)/?$", r["path"])
        if m and m.group(1) in NAMES:
            opened[(m.group(1), m.group(2))] = opened.get((m.group(1), m.group(2)), 0) + since_p(r)
            bill_at.setdefault((m.group(1), m.group(2)), r["path"])
    acted = {b: s for b, s in acted.items() if any(s.values())}

    def bill_label(st, n):
        at = bill_at.get((st, n), f"/{st}/bill/{n}")
        t = clean_title(titles.get(at, "")) or live_title(st, n)
        t = re.sub(r"^.*?\(\d{4}(?:[–-]\d{2,4})?\):\s*", "", t)   # ("New York S8544 (2025–26): Excludes ...")
        lab = f"{st.upper()} {n}"
        return link(at, lab) + (f'<div class=sub>{esc(cut(t))}</div>' if t and t != lab else "")

    kinds = {}
    for r in pages:
        k = E.page_kind(r["path"])
        kinds.setdefault(k[0], []).append((r, k))
    st_pages, st_open = {}, {}
    for r, k in kinds.get("State pages", []):
        st_pages.setdefault(r["path"].split("/")[1], []).append(r)
    for (st, _), n in opened.items():
        st_open[st] = st_open.get(st, 0) + n
    srows = sorted(set(st_pages) | set(st_open) | {r["path"].split("/")[1] for r in pages if re.match(r"^/[a-z]{2,3}(?:/|$)", r["path"])},
                   key=lambda s: -(sum(r["count"] for r in pages if r["path"].startswith(f"/{s}/") or r["path"] == f"/{s}") + st_open.get(s, 0)))
    tables = []
    if srows:
        # Visitors: each browser once a day for each state whose page it opened (watchlist/<st>/<size>, sent once a day
        # per state: 2026-12-20, the owner asked for different visitors beside the visits).
        st_people = collections.Counter()
        for k, r in ev.items():
            m = re.fullmatch(r"watchlist/([a-z]{2,3})/(?:none|1-5 bills|6-20 bills|21\+ bills)", k)
            if m:
                st_people[m.group(1)] += r["count"]
        st_any = collections.Counter()   # (every page of the state: its main page, sessions, bill and people pages)
        for r in pages:
            m = re.match(r"^/([a-z]{2,3})(?:/|$)", r["path"])
            if m and m.group(1) in NAMES:
                st_any[m.group(1)] += r["count"]
        tables.append(table("State", [(link(f"/{s}/", NAMES[s]), st_people.get(s, 0), st_any.get(s, 0), st_open.get(s, 0))
                                      for s in srows[:12] if s in NAMES], ["Visitors", "Page visits", "Bills opened"]))
    # Stars and follows, item by item (2026-12-18): starred/<st>/<num>, followed-person/<st>/<slug>, list/followed/<slug>,
    # issue/starred/issues/<issue>/ (bills starred there).
    def per(rx):
        out = {}
        for k, r in ev.items():
            m = re.match(rx, k)
            if m and (len(m.groups()) < 2 or m.group(1) in NAMES):
                key = m.groups() if len(m.groups()) > 1 else m.group(1)
                out[key] = out.get(key, 0) + r["count"]
        return out
    starred = per(r"^starred/([a-z]{2,3})/(.+)$")
    pfollow = per(r"^followed-person/([a-z]{2,3})/(.+)$")
    lfollow = per(r"^list/followed/([a-z0-9-]+)$")
    ifollow = per(r"^followed-issue/([a-z0-9-]+)$")  # (issuefollow.js's follow(), from 2026-12-20)
    istar = per(r"^issue/starred(/issues/.+)$")
    brows = sorted(set(opened) | set(starred), key=lambda b: (-opened.get(b, 0), -starred.get(b, 0)))[:12]
    if brows:
        tables.append(table("Bill", [(bill_label(st, n), opened.get((st, n), 0), starred.get((st, n), 0)) for st, n in brows],
                            ["Times opened", "Starred"]))

    def page_table(kind, head, namer, top_n=10, extra=None):
        """extra: (column name, {path: count}), or a list of them, for counts beside the visits (follows, stars). "" when
        there are none."""
        got = {}
        for r, k in kinds.get(kind, []):
            key = namer(r, k)
            if key:
                got.setdefault(key, []).append(r)
        if not got:
            return ""
        rs = sorted(got.items(), key=lambda x: -sum(r["count"] for r in x[1]))[:top_n]
        if not extra:
            return table(head, [(link(rr[0]["path"], lab), *counts(rr)) for lab, rr in rs], cols)
        extras = extra if isinstance(extra, list) else [extra]  # (one column or several: the Issues table has two)
        def ex(rr, by_path):
            return sum(by_path.get(r["path"].rstrip("/") + "/", 0) for r in rr)
        return table(head, [(link(rr[0]["path"], lab), *counts(rr), *(ex(rr, bp) for _, bp in extras)) for lab, rr in rs],
                     cols + [nm for nm, _ in extras])

    tables.append(page_table("Issues", "Issue page", lambda r, k: clean_title(titles.get(r["path"], "")) or k[1],
                             extra=[("Bills starred", {p.rstrip("/") + "/": n for p, n in istar.items()}),
                                    ("Followed", {f"/issues/{slug}/": n for slug, n in ifollow.items()})]))
    def leg_name(r, k):
        st = r["path"].split("/")[1]
        name = clean_title(titles.get(r["path"], "")) or k[1]
        return f"{name} ({NAMES[st]})" if st in NAMES and NAMES[st] not in name else name
    tables.append(page_table("Legislator and governor pages", "Legislator or governor", leg_name,
                             extra=("Followed", {f"/{st}/{slug}/": n for (st, slug), n in pfollow.items()})))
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
            # (The same list as its /list/<code> address and its openings, when the Worker names its code.)
            lists.setdefault(E.by_slug(m.group(1), m.group(2)) or "by:" + m.group(1) + "/" + m.group(2), [0, 0])[0] += r["count"]

    def list_name(slug):
        if slug.startswith("by:"):
            return clean_title(titles.get("/by/" + slug[3:], "")) or slug[3:]
        return E.list_title(slug) or clean_title(titles.get(f"/list/{slug}", "")) or f"List {slug}"
    if lists:
        lrows = sorted(lists.items(), key=lambda x: -sum(x[1]))[:10]
        tables.append(table("Shared list", [(link("/by/" + s[3:] if s.startswith("by:") else f"/list/{s}", list_name(s)), a, b,
                                             lfollow.get(s, 0)) for s, (a, b) in lrows], ["Page visits", "Opened", "Followed"]))
    tables.append(page_table("Other", "Other pages", lambda r, k: k[1]))
    front = sum(r["count"] for r, _ in kinds.get("Front page", []))
    parts.append(section("What they came for", f'<p class=today><b>Front page:</b> {plural(front, "visit")}.</p>'
                         f"<div class=two>{''.join(x for x in tables if x)}</div>",
                         f"State: any of its pages (bills, legislators). Visitors: each "
                         f"browser once a day for each state. Page visits: each visit once, however many times it reloads. “Times opened”: a bill opened in any list, or at its own link."))

    # Where they went next (gc_flows()): a row for each kind of first page, a column for each outcome (2026-12-20, the
    # owner: "could be better presented").
    fl = gp.get("flows")
    if isinstance(fl, dict) and fl.get("flows"):
        OUT = [("Left", "Left"), ("Stayed and opened a bill there", "Opened a bill"), ("Stayed and used the page", "Used the page")]
        frows = []
        for kind, o in sorted(fl["flows"].items(), key=lambda x: -x[1]["n"]):
            pct = lambda c: f'{100 * c / o["n"]:.0f}%' if c else '<span class=dim>–</span>'
            went = sorted(((k, c) for k, c in o["next"].items() if k not in dict(OUT)), key=lambda x: -x[1])
            on = sum(c for _, c in went)
            where = ", ".join(("another " + k.lower().rstrip("s").replace(" page", "") + " page" if k == kind else
                               {"Front page": "the front page", "Other": "another page"}.get(k, k.lower().rstrip("s"))) + f" {c:,}" for k, c in went)
            frows.append((esc(kind), o["n"], *[pct(o["next"].get(k, 0)) for k, _ in OUT],
                          pct(on) + (f'<div class=sub>{esc(where)}</div>' if where else "")))
        since = short(fl.get("since", "")[:10]) if fl.get("since") else ""
        parts.append(section("Where they went next", table("Started on", frows, ["Visits"] + [l for _, l in OUT] + ["Went on to"]),
                             f"Each visit’s first page and what it did next. Since {esc(since)}; a visit is GoatCounter’s "
                             f"short-lived session, naming no one."))
    elif isinstance(fl, str):
        parts.append(skipped("Where they went next", fl))

    # ---- 3. Did they find something ----
    # people/<step>: once a browser a day for each step (tracker.html's personDay(), from 2026-12-20); before it, only
    # reached/<step>, once a page view. Shares are of visitor-days (uday) over the same days.
    pdays = {k[len("people/"):]: r for k, r in ev.items() if k.startswith("people/")}
    reach = {k[len("reached/"):]: r for k, r in ev.items() if k.startswith("reached/")}
    p_from = min((d for r in pdays.values() for d in (r.get("days") or {})), default=None)
    def ppl(step, wk_only=False):
        r = pdays.get(step)
        return sum(n for d, n in (r.get("days") or {}).items() if not wk_only or d in wk) if r else 0
    vdays = sum(n for d, n in uday.items() if p_from and d >= p_from)
    share = lambda n: f"{100 * n / vdays:.0f}%" if vdays else "–"
    n_open = sum(r["count"] for k, r in ev.items() if k.startswith("opened/")) or 0
    OUT = {"bill-text": "The bill’s text, on the legislature’s site", "summary": "The legislature’s summary",
           "bill-page": "The bill’s page on the legislature’s site", "fiscal-note": "Its fiscal note",
           "veto-copy": "The veto letter’s source", "budget": "The budget", "budget-amendment": "A budget amendment"}
    folds = sorted(((k[len("fold/"):], r["count"]) for k, r in ev.items() if k.startswith("fold/")), key=lambda x: -x[1])
    outs = sorted(((OUT.get(k[len("read/"):], k[len("read/"):]), r["count"]) for k, r in ev.items() if k.startswith("read/")),
                  key=lambda x: -x[1])
    pct = lambda n: f"{100 * n / n_open:.0f}%" if n_open else "–"
    used, nothing = total(ev, lambda p: p == "search/used"), total(ev, lambda p: p == "search/found nothing")
    home = {w: total(ev, lambda p, w=w: p == f"home/search/{w}") for w in ("found bills", "found a page", "found nothing")}
    if p_from:
        fb = (f'<p>Of the {plural(vdays, "visitor-day")} since {short(p_from)}: {share(ppl("opened"))} opened a bill, '
              f'{share(ppl("read"))} opened a part of one (past its summary), {share(ppl("searched"))} searched a state’s bills.</p>')
    else:
        fb = (f'<p>{plural(reach.get("opened", {}).get("count", 0), "visit")} opened a bill and '
              f'{reach.get("read", {}).get("count", 0):,} opened a part of one. (Counted in people from the next publish.)</p>')
    fb += (f'<p>Searches: on states’ pages {plural(used, "visit")} searched and {nothing:,} found nothing; on the front page '
           f'{home["found bills"]:,} found bills, {home["found a page"]:,} a page and {home["found nothing"]:,} nothing.</p>')
    words = {}
    for k, r in ev.items():
        m = re.match(r"^search/nothing/([a-z]{2,3})/(.+)$", k) or re.match(r"^home/search/nothing/()(.+)$", k)
        if m:
            words[(m.group(1), m.group(2))] = words.get((m.group(1), m.group(2)), 0) + r["count"]
    wrows = [(esc(w) + (f' <span class=dim>{esc(NAMES.get(st, st))}</span>' if st else ' <span class=dim>front page</span>'), n)
             for (st, w), n in sorted(words.items(), key=lambda x: -x[1])[:20]]
    ft = [table("Part of a bill opened", [(esc(k), n, pct(n)) for k, n in folds[:20]], ["Bills", "Of bills opened"]) if folds else "",
          table("Went on to the legislature’s", [(esc(k), n, pct(n)) for k, n in outs[:12]], ["Clicks", "Of bills opened"]) if outs else "",
          table("Searched for, found nothing", wrows, ["Times"]) if wrows else ""]
    if any(ft):
        fb += f"<div class=two>{''.join(x for x in ft if x)}</div>"
    # (The "Visits from Google" tile is gone, 2026-12-28, the owner: not very helpful; "Picked a side" took its place, below.
    # Google's visits stay in Who came.)
    glance.append(("Bills opened", n_open, period, "did-they-find-something"))
    # (Legislator and governor pages, 2026-12-21, the owner: they had become a large part of the visits.)
    glance.append(("Legislator pages", sum(r["count"] for r, _ in kinds.get("Legislator and governor pages", [])),
                   f"views {period}, governors’ too", "what-they-came-for"))
    # (Issue pages, 2026-12-30, the owner: "put issues page visits on the top".)
    n_issue_follow = sum(ifollow.values())
    glance.append(("Issue pages", sum(r["count"] for r, _ in kinds.get("Issues", [])),
                   f"views {period}" + (f"; {plural(n_issue_follow, 'follow')}" if n_issue_follow else ""), "what-they-came-for"))
    parts.append(section("Did they find something", fb,
                         f"{plural(n_open, 'bill')} opened in all. A part counts once for each bill it was opened in."))

    # ---- 4. Did they act ----
    steps = [("Opened a bill", "opened"), ("Read more of it", "read"), ("Picked a side", "side"), ("Opened “Contact lawmakers”", "box"),
             ("Opened a message", "write"), ("Copied or sent it", "sent"), ("Said “I did this”", "did")]
    if p_from:
        vals = [(lab, ppl(k), ppl(k, True)) for lab, k in steps]
        unit = "People"
    else:
        vals = [(lab, (reach.get(k) or {}).get("count", 0), n7(reach[k]) if k in reach else 0) for lab, k in steps]
        unit = "Visits"
    top = max([(w if two else v) for _, v, w in vals] + [1])
    frows = "".join(f'<div class=frow><div class=flab>{esc(lab)}</div><div class=fbar><span style="width:{100 * (w if two else v) / top:.1f}%">'
                    f'</span></div>' + (f'<div class=fn>{w:,}</div>' if two else "") + f'<div class=fn>{v:,}</div></div>' for lab, v, w in vals)
    head = ('<div class="frow fhead"><div class=flab></div><div class=fbar></div>' + ('<div class=fn>Last 7 days</div>' if two else "")
            + f'<div class=fn>{unit}</div></div>')
    ab = '<div class=funnel>' + head + frows + "</div>"
    # (The "Kept track" line of Star and Follow clicks is gone (2026-12-20, the owner: "just the emails"): clicks aren't
    # people, and follows without email stay in each browser. Email follows: "What subscribers follow" below.)
    order = sorted(acted, key=lambda b: tuple(-acted[b].get(s, 0) for s in ("did", "sent", "write", "box", "side")))
    if order:
        arows = [(bill_label(*b), opened.get(b, 0), *[acted[b].get(s, 0) for s in STEP_NAMES]) for b in order[:15]]
        ab += "<h3>Bills that moved people to act</h3>" + table("Bill", arows, ["Opened"] + list(STEP_NAMES.values()))
    # (A headline box for acting, 2026-12-22, the owner: the site's point. People who copied or sent a message, with "I did
    # this" and clicks on a lawmaker's email, phone or form links beside it: clicks, not people, so not added in.)
    # (2026-12-22, the owner: saying they did counts too. people/lawmaker: once a person a day for either; on days
    # before it was kept, the larger of the two, so nobody is counted twice.)
    sent_n = dict((lab, v) for lab, v, _ in vals)
    clicks = sum(r["count"] for k, r in ev.items() if k.startswith("contact/"))
    if p_from:
        both = (pdays.get("lawmaker") or {}).get("days") or {}
        days = set(both) | set((pdays.get("sent") or {}).get("days") or {}) | set((pdays.get("did") or {}).get("days") or {})
        sent_d, did_d = ((pdays.get(k) or {}).get("days") or {} for k in ("sent", "did"))
        contacted = sum(both[d] if d in both else max(sent_d.get(d, 0), did_d.get(d, 0)) for d in days)
    else:
        contacted = max(sent_n["Copied or sent it"], sent_n["Said “I did this”"])
    # (Picked a side, 2026-12-28, the owner: more useful than visits from Google.)
    side_bills = sum(1 for b in acted if acted[b].get("side"))
    glance.append(("Picked a side", sent_n["Picked a side"],
                   f"{unit.lower()} who chose support or oppose, on {plural(side_bills, 'bill')}", "did-they-act"))
    # (Saved something, 2026-12-29, the owner: in place of a Watchlists tile, which counted only browsers coming back with
    # stars and read 0 while people did star bills and follow people. Each star or follow once; bills starred on an issue
    # page are already among the stars.)
    saves = [("starred", sum(starred.values()), "bill"), ("followed", sum(pfollow.values()), "person"),
             ("followed", sum(lfollow.values()), "list"), ("followed", sum(ifollow.values()), "issue")]
    said = [f"{verb} {n:,} {noun if n == 1 else 'people' if noun == 'person' else noun + 's'}" for verb, n, noun in saves if n]
    glance.append(("Saved something", sum(n for _, n, _ in saves),
                   "; ".join(said) or "starred a bill, or followed a person, list or issue", "features-used"))
    glance.append(("Contacted a lawmaker", contacted,
                   f'{unit.lower()}: {sent_n["Copied or sent it"]:,} emailed or copied a message, {sent_n["Said “I did this”"]:,} said they did; {plural(clicks, "contact link")} clicked',
                   "did-they-act"))
    parts.append(section("Did they act", ab,
                         ("Each person once a day for each step (from " + short(p_from) + "). " if p_from else
                          "Visits that did each at least once; counted in people from the next publish. ")
                         + "Not every step follows the one before. Read more: “Read more” or another part of a bill (history, sponsors, votes…). Side: picked one. Box: opened “Contact lawmakers”. "
                         "Message: opened a message to a lawmaker. Did it: said “I did this” or logged an action."))

    # ---- 5. Features used ----
    # One table of everything else, most used first; features nobody used yet are named in one line.
    TAB = {"bills": "Bills tab", "watch": "Watchlist tab", "stats": "Statistics tab", "how": "How laws are made tab",
           "person": "A person’s page", "act": "Coming up tab (a person’s page)"}
    feats = [
        ("Switched to the Watchlist tab", lambda k: k.startswith("move/") and k.endswith("→ watch")),
        ("Switched to the Bills tab", lambda k: k.startswith("move/") and k.endswith("→ bills")),
        ("Switched to the Statistics tab", lambda k: k.startswith("move/") and k.endswith("→ stats")),
        ("Switched to How laws are made", lambda k: k.startswith("move/") and k.endswith("→ how")),
        ("Opened a Statistics section", lambda k: k.startswith("stats/")),
        ("Opened a How laws are made section", lambda k: k.startswith("how/")),
        ("Filtered by topic or issue", lambda k: k.startswith("filter/")),
        ("Read an explained word", lambda k: k.startswith("tip/")),
        ("Opened the legislators list", lambda k: k == "legislators/opened"),
        # (where/from a bill is the box opened from a bill's panel, not a find: "Found their legislators" counted it until
        # 2026-12-30; no other where/ event is sent.)
        ("Opened “Find your legislators”", lambda k: k in ("where/opened", "where/from a bill")),
        ("Found their legislators", lambda k: k in ("lookup/found", "lookup/here-found", "your-legislators/found")),
        ("Looked up an address and found no one", lambda k: k in ("lookup/not-found", "lookup/here-not-found", "your-legislators/not-found")),
        ("Chose a county", lambda k: k.startswith(("county-in/", "county/"))),
        ("Your legislators: chose a state", lambda k: k == "your-legislators/chose a state"),
        ("Opened a bill on a Watchlist tab", lambda k: k == "watchlist/opened a bill"),
        ("Grouped a Watchlist tab another way", lambda k: k.startswith("watchlist/group by")),
        ("Opened Your bills", lambda k: k == "your-bills/opened"),
        ("Opened a bill on Your bills", lambda k: k == "your-bills/opened a bill"),
        ("Grouped Your bills another way", lambda k: k.startswith("your-bills/group by")),
        ("Marked all seen", lambda k: k == "your-bills/marked all seen"),
        ("Shared their bills", lambda k: k in ("your-bills/shared", "your-bills/shared for a group") or k.startswith("your-bills/share by")),
        ("Opened “Use on another device”", lambda k: k == "copy/opened"),
        # (Star and Follow clicks, moved here from the "Kept track" line, 2026-12-20, the owner: counted, but not beside
        # the email subscribers' follows, since clicks aren't people.)
        ("Starred a bill", lambda k: k.startswith("starred/")),
        ("Followed a legislator or the governor", lambda k: k.startswith("followed-person/") or k == "your-legislators/followed"),
        ("Followed a shared list", lambda k: k.startswith("list/followed/")),
        ("Followed an issue", lambda k: k.startswith("followed-issue/")),
        ("Unstarred a bill", lambda k: k.startswith("unstarred/")),
        ("Opened a bill from a person’s page", lambda k: k == "person/opened a bill"),
        ("Searched a person’s bills", lambda k: k == "governor/searched"),
        ("Unfollowed someone", lambda k: k.endswith("/unfollowed")),
        ("Called, emailed or wrote a lawmaker (from a contact link)", lambda k: k.startswith("contact/")),
        ("Copied a bill’s link", lambda k: k in ("bill-link-copied", "bill-link-copied/side")),
        ("Added a calendar date", lambda k: k.startswith("calendar/")),
        ("Opened a “What changed” comparison", lambda k: k.startswith("vdiff/")),
        ("Clicked the front page’s issues line", lambda k: k.startswith("home/issues line/")),
        # (Sent but shown nowhere until 2026-12-30, the counting audit: the front page's, the issue pages', the rules',
        # shared lists' and Your bills' own steps, and the prompts.)
        ("Front page: went to a state from the map", lambda k: k.startswith("home/to a state/map")),
        ("Front page: went to a state from the list or search", lambda k: k.startswith("home/to a state/") and not k.startswith("home/to a state/map")),
        ("Front page: colored the map by an issue", lambda k: k.startswith("home/topic/") and k not in ("home/topic/party control", "home/topic/searched all bills")),
        ("Front page: picked a year", lambda k: k.startswith("home/year/")),
        ("Front page: switched the map to a chart", lambda k: k == "home/view/chart" or k.startswith("home/chart/")),
        ("Front page: filtered by party", lambda k: k.startswith("home/party filter/")),
        ("Front page search: opened a bill", lambda k: k == "home/search/opened a bill"),
        ("Front page search: opened a legislator", lambda k: k == "home/search/opened a legislator"),
        ("Front page search: narrowed the results", lambda k: k.startswith(("home/search/earlier sessions", "home/search/only ", "home/search/level ", "home/search/issue/"))),
        ("Front page search: showed the results on the map", lambda k: k == "home/search/shown on the map"),
        ("Issue page: opened a bill", lambda k: k in ("issue/bill opened", "issue/older bill opened")),
        ("Issue page: chose a state", lambda k: k in ("issue/state chosen", "issue/state chosen on the map", "issue/my state chosen") or k.startswith("issue/to a state/")),
        ("Issue page: switched to all years or laws", lambda k: k.startswith("issue/view/") and k not in ("issue/view/chart", "issue/view/map")),
        ("Issue page: filtered its bills", lambda k: k.startswith(("issue/year/", "issue/outcome/", "issue/party filter/", "issue/topic/")) or k == "issue/places changed"),
        ("Issue page: searched its bills", lambda k: k == "issue/words searched"),
        ("Issue page: opened its table", lambda k: k == "issue/table opened"),
        ("Issue page: jumped to a group", lambda k: k == "issue/jumped to a group"),
        ("Issue page: opened or copied its feed", lambda k: k.startswith("issue/feed ")),
        ("Rules: opened “Comment”", lambda k: k.startswith("rules/comment/")),
        ("Rules: opened “More”", lambda k: k.startswith("rules/more/")),
        ("Rules: said they commented", lambda k: k.startswith("rules/commented/")),
        ("Shared list: opened a bill", lambda k: k == "list/opened a bill"),
        ("Shared list: jumped to a section", lambda k: k.startswith("list/jumped to a")),
        ("Shared list: sorted by state", lambda k: k == "list/sorted by state"),
        ("Shared list: opened every bill", lambda k: k == "list/expanded all"),
        ("Shared list: wrote about several bills at once", lambda k: k == "list/wrote to my legislators about several"),
        ("Your bills: opened an issue", lambda k: k in ("your-bills/opened an issue", "your-bills/jumped to an issue")),
        ("Your bills: opened an issue's list of places", lambda k: k == "your-bills/issue places opened"),
        ("Your bills: jumped to a section", lambda k: k.startswith("your-bills/jumped to a ")),
        ("Starred every bill shown", lambda k: k == "starred-all"),
        ("Removed a bill from a Watchlist tab", lambda k: k == "watchlist/removed"),
        ("Downloaded a list of bills", lambda k: k == "download"),
        ("Opened a person’s page from a tab", lambda k: k.startswith("move/") and k.endswith("→ person")),
        ("Switched to a person’s Coming up tab", lambda k: k.startswith("move/") and k.endswith("→ act")),
        ("Governor’s page: switched between signed, vetoed and waiting", lambda k: k.startswith("governor/") and k not in ("governor/searched", "governor/followed")),
        ("Opened the legislators’ seating chart", lambda k: k == "legislators/desk"),
        ("Sorted or filtered the legislators list", lambda k: k.startswith("legislators/sort/") or k == "legislators/filter"),
        # (A prompt's use, with how often it was shown: nudge/<which>/shown.)
        ("Starred a bill from “Email me when it moves”", lambda k: k == "nudge/act/starred", lambda k: k == "nudge/act/shown"),
        # (A bill's quiet row, "Email me when it moves", 2026-12-30, the owner: tracker.html's billMail().)
        ("Opened “Email me when it moves” on a bill", lambda k: k == "emails/offer/opened", lambda k: k == "emails/offer/shown"),
        ("Signed up for emails from a bill", lambda k: k == "emails/signed up/bill"),
        ("Added a bill to their emails (signed up already)", lambda k: k == "emails/added a bill"),
        ("Clicked “Write now” on a decision coming up", lambda k: k.startswith("nudge/near/clicked/"), lambda k: k.startswith("nudge/near/shown/")),
        ("Shared a bill from “Multiply your impact”", lambda k: k == "nudge/share/clicked", lambda k: k == "nudge/share/shown"),
        ("Closed a prompt for good", lambda k: k.startswith("nudge/") and k.endswith("/dismissed")),
    ]
    frows, unused = [], []
    for lab, test, *shown in feats:
        n = sum(r["count"] for k, r in ev.items() if test(k))
        seen = sum(r["count"] for k, r in ev.items() if shown and shown[0](k))
        if n:
            frows.append((esc(lab) + (f'<div class=sub>The prompt was shown {plural(seen, "time")}</div>' if seen else ""), n))
        else:
            unused.append((esc(lab), n))
    frows.sort(key=lambda x: -x[1])
    sizes = collections.Counter()
    for k, r in ev.items():
        m = re.fullmatch(r"watchlist/[a-z]{2,3}/(none|1-5 bills|6-20 bills|21\+ bills)", k)
        if m:
            sizes[m.group(1)] += r["count"]
    with_stars = sum(n for s, n in sizes.items() if s != "none")
    fb = (table("Feature", frows, ["Times"], "Nothing yet.")
          + (f'<p class=note>Not used yet: {", ".join(lab for lab, _ in unused)}.</p>' if unused else "")
          + f'<p class=note>State-page visits by a browser with starred bills there: {with_stars:,}; with none: {sizes["none"]:,} '
          f'(once a day for each state a browser visits).</p>')
    parts.append(section("Features used", fb, "Times used, mostly once a page view. Your own visits aren’t counted."))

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
        # (The mornings whose work wasn't all done: the Worker's shortfall(), 2026-12-22, also a note to the site's inbox.
        # The last 7 days only. FALSE: tallies known to be wrong, left in the Worker's counts: 2026-12-24's legislator was
        # followed after that morning's reading closed and was read the next day (commit 02838721).)
        FALSE = {"2026-12-24:legislators"}
        week = (today - timedelta(days=6)).isoformat()
        shortd = {}
        for k, n in tal.items():
            if k.startswith("short") and ":" in k and k[5:] not in FALSE:
                d, what = k[5:].split(":", 1)
                if d >= week:
                    shortd.setdefault(d, []).append((what, n))
        WHAT = {"people": ("person with news got no email", "people with news got no email"),
                "states": ("state's news wasn't taken in", "states' news wasn't taken in"),
                "lists": ("followed list wasn't read", "followed lists weren't read"),
                "legislators": ("followed legislator wasn't read", "followed legislators weren't read"),
                "signups": ("sign-up turned away", "sign-ups turned away")}
        say = lambda w, n: f"{n:,} " + (WHAT[w][n != 1] if w in WHAT else w)
        if shortd:
            kinds = {w for v in shortd.values() for w, _ in v}
            why = ["What wasn't done waited for the next morning."] if kinds - {"signups"} else []
            if "people" in kinds:
                why.append(f"Emails stop at {em['cap']} a day; more a day means a paid email plan.")
            if "signups" in kinds:
                why.append("Sign-up emails stop at 40 a day. If most of that day’s sign-ups confirmed, the ones turned away were probably real people.")
            eb += ('<p class=warn><b>Mornings that didn’t get everything done:</b> ' + "; ".join(
                f'{short(d)}: ' + ", ".join(say(w, n) for w, n in sorted(v)) for d, v in sorted(shortd.items()))
                + ". " + " ".join(why) + '</p>')
        else:
            eb += '<p>Every morning this week got everything done: each list and legislator followed was read, and everyone with news got their email.</p>'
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
               # (Each kind of follow with the people who use it, 2026-12-20, the owner: one line had run them together.
               # bill_people is new then: "—" until the email Worker answers with it.)
               + "<p><b>What subscribers follow</b></p>"
               + table("How they follow", [("Starred bills", f.get("bill_people", "—"), f.get("bills", 0)),
                                           ("Shared lists", f.get("list_people", 0), f.get("lists", 0)),
                                           ("Legislators and governors", f.get("member_people", 0), f.get("members", 0))],
                       ["Subscribers", "Bills, lists or people followed"])
               + f'<p class=note>Together that’s {f.get("followed", 0):,} bills, since following a legislator covers every '
               f'bill they sponsor.'
               + ("" if em.get("open", True) else " Sign-ups are still limited to the test addresses.")
               + (" Emails a day before the Worker’s next upload: only the last two days were kept." if not conf else "")
               + "</p>")
        parts.append(section("Email alerts", eb))
        glance.append(("Email subscribers", p["n"], f'{sum(n for d, n in joined.items() if first.isoformat() <= d <= last.isoformat()):,} joined {period}; '
                       f'{sent.get(tday, 0):,} alerts sent today', "email-alerts"))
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
          f'and its “chip in” link clicked {plural(evc("support/give"), "time")}. '
          # (The returning reader's note, 2026-12-22: tracker.html's regularNote(), regular/shown, testimonial, share, give.)
          f'The “Glad you keep coming back” note was shown {plural(evc("regular/shown"), "time")}: '
          f'“Write a testimonial” clicked {plural(evc("regular/testimonial"), "time")}, “share it” {plural(evc("regular/share"), "time")}, '
          f'“chip in” {plural(evc("regular/give"), "time")}.</p>'
          + table("Contribute link clicked from", crow, ["Clicks"]))
    glance.append(("Contribute clicks", sum(c for _, c in crow), f"About page: {plural(about, 'visit')}", "contributions"))
    parts.append(section("Contributions", cb, f"Clicks counted {period}. Contributions themselves are in Stripe."))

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
    if not whole:
        lede = (f"{span[1]}" + (f", {short(first.isoformat())}" if len(span_days) == 1 else f", {short(first.isoformat())} to {short(last.isoformat())}")
                + f". Search Console, the email counts and where visits came from keep their own periods. Updated {when} (Eastern).")
    foot = (f"Before {short(first.isoformat())}, counted in other ways (and until Dec 14 with crawlers): "
            f"{gp['before']:,} page visits from Nov 21, left out above. From GoatCounter (two counters: people and crawlers), Google Search Console and "
            f"the email Worker’s own counts. Counts only: nothing here names a person.")
    # (Two rows of five, 2026-12-30, the owner: who came and what they found, then what they did; Issue pages added.)
    order = ["Visitors", "Bills opened", "Legislator pages", "Issue pages", "Email subscribers",
             "Picked a side", "Saved something", "Contacted a lawmaker", "Contribute clicks"]
    glance.sort(key=lambda t: order.index(t[0]) if t[0] in order else len(order))
    parts.insert(0, '<div class="tiles glance">' + "".join(
        f'<a class=tile href="#{h}"><div class=lab>{esc(lab)}</div><div class=big>{n:,}</div><div class=note>{esc(note)}</div></a>'
        for lab, n, note, h in glance) + "</div>")
    return lede, "\n".join(parts), foot


def page(gp, cr, gs, em, now):
    """Every span's page in one (build() for each), the buttons at the top choosing which shows; the choice kept in the
    browser. Each span's ids are its own (all-who-came, today-who-came), so the headline tiles' links stay in their span."""
    out, buttons = [], []
    for key, lab, lo, hi in spans(now):
        lede, body, foot = build(gp, cr, gs, em, now, (key, lab, lo, hi) if lo else None)
        body = body.replace(' id="', f' id="{key}-').replace(' href="#', f' href="#{key}-')
        out.append(f'<div class=span data-span="{key}"{"" if key == "all" else " hidden"}><p class=lede>{esc(lede)}</p>{body}'
                   f'<footer>{esc(foot)}</footer></div>')
        buttons.append(f'<button type=button data-span="{key}" aria-pressed="{str(key == "all").lower()}">{esc(lab)}</button>')
    nav = f'<nav class=spanpick aria-label="Time span">{"".join(buttons)}</nav>' if len(buttons) > 1 else ""
    return PAGE.replace("{{body}}", nav + "\n".join(out))


_LIVE_TITLES = {}


def live_title(st, n):
    """A bill's title from its page on the site, for bills opened only in lists (GoatCounter has titles only for pages
    visited): 2026-12-20, the owner asked why some bills had titles and others not."""
    k = (st, n)
    if k not in _LIVE_TITLES:
        _LIVE_TITLES[k] = ""
        try:
            req = urllib.request.Request(f"https://statebilltracker.org/{st}/bill/{urllib.parse.quote(n)}/",
                                         headers={"User-Agent": "statebilltracker.org"})
            with urllib.request.urlopen(req, timeout=20) as r:
                m = re.search(r"<title>([^<]*)</title>", r.read(200_000).decode("utf-8", "replace"))
            _LIVE_TITLES[k] = clean_title(html.unescape(m.group(1))) if m else ""
        except Exception:
            pass
    return _LIVE_TITLES[k]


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
a.tile{color:inherit;text-decoration:none}a.tile:hover{border-color:var(--link,#4a7fc1)}.glance{margin:4px 0 28px;grid-template-columns:repeat(5,1fr);gap:10px}@media (max-width:560px){.glance{grid-template-columns:repeat(2,1fr)}.glance .tile:last-child:nth-child(odd){grid-column:1/-1}}
/* (The headline tiles' labels all two lines tall, so the numbers line up: "Bills opened" fits on one, 2026-12-21, the owner.) */
.glance .lab{line-height:1.35;min-height:2.7em}
.warn{background:#fff4e0;border-left:4px solid #e08a00;padding:8px 12px;border-radius:4px}
@media (prefers-color-scheme:dark){.warn{background:#3a2a10}}
.two>div>.tw+.tw,.two>div>.note+.tw{margin-top:16px}
.cols2{list-style:none;margin:0;padding:4px 14px 8px;columns:2;column-gap:28px}
.cols2 li{display:flex;justify-content:space-between;padding:5px 0;border-bottom:1px solid var(--line);break-inside:avoid}
.tw table+.cols2{border-top:0}
.lab{font-weight:600;font-size:14px}.big{font-size:30px;font-weight:650;line-height:1.1;margin:4px 0 2px;font-variant-numeric:tabular-nums}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px;align-items:start;margin-bottom:16px}.two>div>table+table,.two>div>.note+table{margin-top:16px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{overflow-wrap:anywhere;padding:7px 12px;text-align:left;border-bottom:1px solid var(--line);vertical-align:top}
tbody tr:last-child td{border-bottom:0}
th{font-size:13px;color:var(--mute);font-weight:600}
.n{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums;width:4.5em}
.tw{overflow:auto;border-radius:10px;max-height:34em;border:1px solid var(--line)}.tw table{border:0;border-radius:0}thead th{position:sticky;top:0;background:var(--card);z-index:1}
.sub{color:var(--mute);font-size:13px;margin-top:2px}
/* (A breakdown under a number wraps: the numbers' no-wrap once made one long line widen its column and squeeze the
   first into a letter a line, "Where they went next", the owner, 2026-12-23; and no first column narrower than its words.) */
.n .sub{white-space:normal;min-width:16em}td:first-child,th:first-child{min-width:7.5em}
.dim{color:var(--mute)}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
.stack{margin-bottom:16px}.stack .bars{--plot:80px}.stack .col{flex:1 1 0}.stack h3+.bars{margin-bottom:14px}
.bars{--plot:110px;position:relative;display:flex;gap:2px;align-items:stretch;margin:4px 0 8px;border-bottom:0}
.col{flex:0 1 56px;min-width:0;display:flex;flex-direction:column}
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
.spanpick{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 14px}
.spanpick button{font:inherit;font-size:14px;padding:5px 12px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);cursor:pointer}
.spanpick button[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--bg);font-weight:600}
@media (max-width:640px){.two{grid-template-columns:1fr}.big{font-size:26px}th,td{padding:7px 8px}.n{width:auto}th:first-child,td:first-child{min-width:5em}
 .frow,.funnel:has(.fn+.fn) .frow{grid-template-columns:1fr 4em;row-gap:2px}.frow .fbar{grid-column:1/-1;grid-row:2}
 .funnel:has(.fn+.fn) .frow{grid-template-columns:1fr 4em 4em}}
</style></head><body><main>
<p class=lede><a href="/admin/">Shared lists</a> · <b>Readership</b></p>
<h1>Readership</h1>
{{body}}
</main>
<script>
(() => {
  const pick = (k) => {
    if (!document.querySelector(`.span[data-span="${k}"]`)) k = "all";
    for (const d of document.querySelectorAll(".span")) d.hidden = d.dataset.span !== k;
    for (const b of document.querySelectorAll(".spanpick button")) b.setAttribute("aria-pressed", String(b.dataset.span === k));
    try { localStorage.setItem("readership:span", k); } catch (e) {}
  };
  document.querySelector(".spanpick")?.addEventListener("click", (e) => { const b = e.target.closest("button[data-span]"); if (b) pick(b.dataset.span); });
  let k = "all";
  try { k = localStorage.getItem("readership:span") || "all"; } catch (e) {}
  pick(k);
})();
</script>
</body></html>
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
        try:
            gp = gc_people(tok, end)
        except RuntimeError as e:
            # GoatCounter not answering (2026-12-30: its server reset every connection for hours): exit 75, and the
            # workflow keeps the last page, failing only when none has been sent for six hours.
            if re.search(r"urlopen error|timed out|Connection|HTTP 5\d\d", str(e)):
                print(f"GoatCounter can't be reached: {e}", file=sys.stderr)
                sys.exit(75)
            raise
        gp["flows"] = gc_flows()
        cr = gc_crawlers(end)
        gs = gsc(now.astimezone(TZ).date() - timedelta(days=1))
        em = email_stats()
    if "--save" in opt:
        with open(opt["--save"], "w") as f:
            json.dump({"now": now.isoformat(), "gp": gp, "cr": cr, "gs": gs, "em": em}, f)
    text = page(gp, cr, gs, em, now)
    tmp = out + ".tmp"
    with open(tmp, "w") as f:
        f.write(text)
    os.replace(tmp, out)
    print(f"{out}: {len(text):,} bytes; {len(gp['rows'])} paths; Search Console: {'yes' if isinstance(gs, dict) else 'no'}; "
          f"emails: {'yes' if isinstance(em, dict) else 'no'}; crawlers: {'yes' if cr and 'error' not in cr else 'no'}")


if __name__ == "__main__":
    main(sys.argv[1:])

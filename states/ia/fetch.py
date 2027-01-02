#!/usr/bin/env python3
"""Download Iowa's bills from the Legislature's website, www.legis.iowa.gov (server-built HTML pages, PDFs and the bill
texts as HTML; there is no API, bulk file or change feed). Its robots.txt (checked 2026-11-13) bars only /chambers/,
for all user agents, and sets no crawl delay: nothing under /chambers/ is read (the journals' index pages are there,
and the leadership pages, so leaders aren't downloaded; the journal PDFs themselves are under /docs/ and aren't needed,
since each floor roll call has its own PDF). One request at a time, DELAY (6) seconds apart, counted from the end of
the last answer. The site (behind a FortiWeb firewall: the "cookiesession1" cookie) answers now and then with a script
challenge instead of the page (a page that only runs JavaScript): on 2026-11-13 once during a few dozen requests by
hand, and once in the first run, after 345 requests in 10 minutes at a request a second (hence the slower pace, the
owner's choice). That challenge, a 401, 403 or 429 ends the run at once: everything read so far is saved, the page
isn't asked again in that run, and the summary says "stopped at the site's bot check after N requests"; the next run
carries on from there. It isn't worked around (same User-Agent, no browser emulation). Whether the Legislature will
allow this download hasn't been asked (webmaster@legis.iowa.gov).

On GitHub the challenge comes after about 45 requests a run (checked 2026-11-14; from the owner's computer the same pages
load), so the first copy of each bill comes from Open States instead (states/ia/openstates.py, run first; decided
2026-11-14), and this script reads, in order: the lists; every bill whose list entry shows an action after its Open
States record's latest, or that has none; the members and committees; then the rest, the most recently active first, so
the official record replaces Open States' over time (`histories()`'s backfill pass). A bill with an Open States record
counts as downloaded for the marker, and Open States' people file stands in for the members until they're read.

Iowa's General Assembly sits for two years (the 91st is 2025-26, the 90th 2023-24), a session each year from the second
Monday of January to April or May; bills carry over from the first session to the second. Special sessions' bills are
numbered with the regular ones. For the General Assembly before this one, this one, and (from November of an even year)
the next one once its prefiled bills are listed, into data/ia/<first year>/ (2025 for the 91st):
- lists/disposition_H.html and disposition_S.html (/legislation/billTracking/billDisposition?ga=91&chamberID=H, the
  table only) and list.json, read from them: {"ga": 91, "bills": {"HF100": {"last": "Introduced, referred to
  Transportation. H.J. 109.", "date": "2025-01-22"}}}. "Disposition of Bills" lists every bill, study bill and
  resolution of each house with its last action; that is the change signal. Read every run for the current General
  Assembly (two requests), weekly for a finished one.
- bills/<HF100>.html: each bill's history (/legislation/billTracking/billHistory?billName=HF%20100&ga=91, the content
  section only): status ("Status: Signed by Governor"), floor managers, the LSB number and the study bill it came from
  ("HSB785"), companion ("(C) SF2508"), sponsors ("By Meggers", "By COMMITTEE ON WAYS AND MEANS"), title, then every
  action with its date and journal page ("Introduced, referred to Transportation. H.J. 109.", "Subcommittee: Meggers,
  Bagniewski and Young.", "Passed House, yeas 75, nays 17.", "Signed by Governor.", "Fiscal note."). The lines aren't
  always in date order (they're in journal order). Read for every House File, Senate File and House and Senate Joint
  Resolution (HF, SF, HJR, SJR: Iowa's constitutional amendments are joint resolutions, which pass two General
  Assemblies and go to the voters, never the governor; the converter tells them from the others by title). Read again
  when the bill's last action changes; during January to June also any not read for a week (subcommittee steps don't
  always change the last action), the most recently active first, at most REFRESH_MAX a run.
- study/<HSB1>.html: the same history for each House and Senate study bill (HSB, SSB): a committee's draft, which
  becomes a numbered bill when the committee approves it ("Committee report approving bill, renumbered as SF 149.";
  the new bill's history says "Formerly HSB 785"). Read after everything else, and they don't hold the state back.
  Whether the site shows them is undecided.
- texts/<HF100>.json: the Legislative Services Agency's explanation from the bill as introduced
  (/docs/publications/LGI/91/attachments/HF100.html, the text as positioned HTML; LGR is the reprinted version, LGE
  the enrolled one, which carry no explanation): {"read", "by" (the "BY MEGGERS" lines), "explanation" (paragraphs
  separated by blank lines, page headers and line numbers removed)}. Read once per bill (the introduced text doesn't
  change); a bill whose text answers 404 is asked again a week later. "What it does".
- enrolled_<year>.json: the enrolled bills of each year (/law/statutory/acts/enrolledBills?year=2025): bill, title,
  date passed, the governor's signature date, effective date. Read when missing, weekly while the General Assembly is
  current; for checking totals.
- votes/list_<year>.json and votes/<year>/<S16037>.txt: every floor vote on a bill (/legislation/findLegislation/
  floorVotes?ga=91&session=1: bill, chamber, date, tallies, the substituted bill, and the roll call's id), and each roll
  call's PDF (?action=result&calendarItemID=16037&useFile=true&chamberID=S: "RECORD ROLL CALL", the yeas, nays,
  present, absent or not voting and excused by surname, as text by pdftotext -layout), read once. These are the final
  passage votes (and votes on bills substituted for the other house's companion); amendment votes aren't read. The list
  is read every run during January to June of its year, weekly after while its General Assembly is current, and monthly
  for the older ones (the shared window, states/window.py: from the 90th, 2023-24, until 2029).
- journals/<H20260219>.txt: the House or Senate Journal of a day (/docs/publications/HJNL/20260219_HJNL.pdf, SJNL for
  the Senate, as text by pdftotext -layout), read once (2026-11-22): their committee reports print each committee's
  final vote member by member ("Final Vote: Yeas, 18: Bousselot, ... Nays, 2: Knox and Schultz. Excused, none."; the
  House's only since 2025), and every floor vote member by member (since 2026-12-18). The days the histories record a
  passage (both houses, both General Assemblies) first, then the days of their committee reports (`journal_days()`,
  states/ia/journals.py), each group newest first; EARLY_JOURNALS (6) requests each run before the histories' backfill,
  the rest with the extras. About 600 for the 90th and 91st General Assemblies. A day without a journal (404) is noted and not asked again.
- state.json: each bill's signal ("sig", its last action and date) when its history was read, the day it was read
  ("read"), bills that answer 404 ("absent"), texts read or absent, and when the lists were read.
And into data/ia/members/<first year>/: house.html and senate.html (/legislators/house?ga=91: name, district, party,
county, email; members who left show their dates of service), pages/<personID>.html (/legislators/legislator?ga=91&
personID=6174: committees with "(Chair)", "(Ranking Member)" and dates for former memberships, "Legislative Email",
"Capitol Phone" (nearly all the House's 515.281.3221 or the Senate's 515.281.3371 switchboard), home phone and address
where given), and members.json, what this script reads from them. Read weekly for the current General Assembly, once
for older ones. And data/ia/committees.json and committees/<groupID>.html: the current General Assembly's House and
Senate standing committees and the joint appropriations subcommittees (/committees, then /committees/committee?ga=91&
groupID=629: each member with party, district and "Chair", "Vice Chair" or "Ranking Member"), weekly.

A first copy (about 5,700 bill histories, 5,700 texts, 1,900 study bills and 2,400 roll calls for two General
Assemblies, plus about 450 member and committee pages) is about 16,000 requests: about 28 hours at one every 6 seconds,
so a day or two of runs (two-hour runs every two hours; fewer if the bot check cuts runs short). The histories, members
and committees come first (about 5,800 requests, 10 hours: what the marker waits for); then roll calls, texts and
study bills. Since 2026-11-22 a few texts (EARLY_TEXTS, laws first) go before the histories' backfill each run, since
the bot check's cut left no requests for them. After
that, out of session, a run is a few requests (the lists); during a session, the bills that moved and their votes.

The governor's letters on vetoes and item vetoes: states/ia/vetoes.py, a few a run after the bills that moved.

Not downloaded: leaders (only under /chambers/, which robots.txt bars); fiscal notes, the LSA's "Summary of
Legislation" and bill versions after the first (PDFs); committee minutes (prose; committee votes by member come from the
Journals' "Final Vote" lines instead); amendment votes; committee meeting agendas.

data/ia/incomplete says "running" during the first copy, then lists what was never downloaded (a General Assembly's
lists, a listed HF, SF, HJR or SJR's history, the current members or committees); it is removed when nothing is
missing. Texts, votes, study bills and the enrolled lists fill in on later runs and don't hold the state back, nor does
a General Assembly not yet begun. A request that fails where a last copy exists keeps that copy and doesn't count; a
page that answers 404 is noted and doesn't count. The roll-call PDFs need pdftotext (poppler-utils: on GitHub's Ubuntu
runner, sudo apt-get install -y poppler-utils); without it they're skipped (and asked again next run).
Usage: python3 states/ia/fetch.py [first year]   (default: every General Assembly above; one leaves the marker alone)
"""
import html, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W

SITE = "https://www.legis.iowa.gov"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ia"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
TODAY = date.today()
YEAR = TODAY.year
ONLY = int(sys.argv[1]) if len(sys.argv) > 1 else None
DELAY = 6.0  # seconds from the end of one answer to the next request (the site's bot check tripped at one a second)
BILLS = ("HF", "SF", "HJR", "SJR")  # read in full; their histories decide whether the state is complete
STUDY = ("HSB", "SSB")  # committees' drafts: histories only, last
REFRESH_MAX = 300  # histories re-read per run only because a week has passed (January to June)
WEEKLY = 7
MARKER = os.path.join(DATA, "incomplete")
PDFTOTEXT = shutil.which("pdftotext")

# The run's own time limit (FETCH_MINUTES, set by the workflow): stop a few minutes early, with everything read so far
# saved and a summary printed, rather than be cut off silently mid-request.
START = time.time()
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
# Once there's a first copy, a run takes at most this long: the other states' publish waits for it, and the site isn't asked
# for hours at a time (2027-01-02: 1,022 requests in 105 minutes, the bot check not stopping it for once).
if BUDGET and os.path.exists(os.path.join(DATA, "last_checked")):
    BUDGET = min(BUDGET, 25 * 60)
FAILS = Counter()  # why requests failed, for the summary
STATS = Counter()  # what was read, for the summary
LAST = [0.0]  # when the last answer ended
CODE = [0]  # the last request's HTTP status (404: not there)


class Refused(Exception):
    """The server turned us away (401/403/429, or a script challenge instead of the page): stop the run."""


def out_of_time():
    return BUDGET and time.time() - START > BUDGET


def ga_of(year):
    """The General Assembly sitting in a year: 2025 and 2026 -> 91."""
    return (year - 1843) // 2


def first_year(ga):
    return 2 * ga + 1843


def request(url, label, must=None, binary=False):
    """The page as text (bytes if binary), or None after three tries; None at once for a 404 (CODE[0] is then 404).
    must is a piece of text the page has to contain (else it's counted as a failure: an error page served as 200)."""
    CODE[0] = 0
    for attempt in range(3):
        if out_of_time():
            return None
        wait = LAST[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        STATS["requests"] += 1
        if STATS["requests"] % 100 == 0:
            print(f"  {STATS['requests']} requests, {round((time.time() - START) / 60)} min"
                  + (f"; failures {dict(FAILS)}" if FAILS else ""), flush=True)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
                length = r.headers.get("Content-Length")
            LAST[0] = time.time()
            if b"eval(function(p,a,c,k,e,d)" in body[:3000] and b"<title" not in body[:3000]:
                raise Refused(f"{label}: a script challenge instead of the page")
            if length and int(length) != len(body):
                FAILS["cut off"] += 1
            elif binary:
                if must and not body.startswith(must):
                    FAILS["unexpected file"] += 1
                else:
                    return body
            else:
                text_ = body.decode("utf-8", "replace")
                if must and must not in text_:
                    FAILS["unexpected page"] += 1
                else:
                    return text_
        except Refused:
            raise
        except urllib.error.HTTPError as e:
            LAST[0] = time.time()
            FAILS[f"HTTP {e.code}"] += 1
            if e.code in (401, 403, 429):
                raise Refused(f"{label}: HTTP {e.code}")
            if e.code == 404:
                CODE[0] = 404
                return None
        except Exception as e:
            LAST[0] = time.time()
            FAILS[type(e).__name__] += 1
        time.sleep(5 * (attempt + 1))
    print(f"{label}: failed three times", flush=True)
    return None


def save_text(body, path):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(body)
    os.replace(path + ".tmp", path)


def save(obj, path):
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=0)
    os.replace(path + ".tmp", path)


def load(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def text(fragment):
    """Plain text of an HTML fragment, whitespace collapsed."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment)).replace("\xa0", " ")).strip()


def strip(body):
    return re.sub(r"<script\b.*?</script>|<style\b.*?</style>|<input\b[^>]*>", "", body, flags=re.S)


def content(page):
    """A page's content: the #content element, without the site's menus and footer."""
    a = page.find('<div id="content">')
    b = page.find("<footer", max(a, 0))
    return strip(page[max(a, 0):b if b > 0 else len(page)])


def stale(day, days=WEEKLY):
    return not day or day < (TODAY - timedelta(days=days)).isoformat()


def iso(mdy):
    m = re.match(r"(\d\d)/(\d\d)/(\d{4})", mdy or "")
    return f"{m.group(3)}-{m.group(1)}-{m.group(2)}" if m else ""


def selected_ga(page):
    """The General Assembly a page shows (an unknown one falls back to the newest, so it has to be checked)."""
    m = re.search(r'<li class="selected nocsscolor" data-ga="(\d+)"(?: data-session="(\d+)")?', page or "")
    return (int(m.group(1)), int(m.group(2)) if m.group(2) else None) if m else (None, None)


def key_of(name):
    return re.sub(r"\s+", "", name).upper()


def pdf_text(body):
    """A PDF's text (pdftotext -layout), or None."""
    if not PDFTOTEXT or not body or not body.startswith(b"%PDF"):
        return None
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in.pdf")
        with open(src, "wb") as f:
            f.write(body)
        try:
            out = subprocess.run([PDFTOTEXT, "-layout", "-enc", "UTF-8", src, "-"], capture_output=True, timeout=120)
        except Exception:
            return None
        return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None


# ----------------------------------------------------------------------------------------------- lists and bills

def read_lists(ga, folder, state):
    """The two houses' Disposition of Bills into list.json. False when the General Assembly isn't listed yet."""
    path = os.path.join(folder, "list.json")
    live = ga >= ga_of(YEAR)
    if os.path.exists(path) and not live and not stale(state.get("listed")):
        return True
    bills = {}
    for house in ("H", "S"):
        if out_of_time():
            return os.path.exists(path)
        page = request(f"{SITE}/legislation/billTracking/billDisposition?ga={ga}&chamberID={house}",
                       f"{ga} disposition {house}", "Disposition of Bills")
        if page is None or selected_ga(page)[0] != ga:
            if page is not None and not os.path.exists(path):
                print(f"{ga}: not listed yet", flush=True)
                return False
            print(f"{ga} disposition {house}: unreadable; kept the last copy", flush=True)
            return os.path.exists(path)
        a = page.find('<table class="standard divideVert sortable"')
        b = page.find("</table>", max(a, 0))
        table = page[a:b + 8] if a >= 0 else ""
        os.makedirs(os.path.join(folder, "lists"), exist_ok=True)
        save_text(table, os.path.join(folder, "lists", f"disposition_{house}.html"))
        for m in re.finditer(r"<tr>\s*<td><a[^>]*>([^<]+)</a></td>\s*<td[^>]*>(.*?)</td>\s*<td>([^<]*)</td>", table, re.S):
            bills[key_of(m.group(1))] = {"last": text(m.group(2)), "date": iso(m.group(3).strip())}
    if not bills:
        if not os.path.exists(path):
            print(f"{ga}: no bills listed yet", flush=True)
            return False
        print(f"{ga}: the lists are empty; kept the last copy", flush=True)
        return True
    save({"ga": ga, "bills": bills}, path)
    state["listed"] = TODAY.isoformat()
    kinds = Counter(re.match(r"[A-Z]+", k).group(0) for k in bills)
    print(f"{ga}: {len(bills)} listed ({', '.join(f'{n} {k}' for k, n in sorted(kinds.items()))})", flush=True)
    return True


def all_bills(ga, folder, state):
    """The General Assembly's "All Bills" page (/legislation/findLegislation/allbills?ga=92: one server-built table of
    every bill, study bill and resolution with its title, companion, similar bills and sponsor) into all_bills.json:
    {"ga": 92, "bills": {"HF100": {"title": ..., "sponsor": "MEGGERS", "companion": "SF2508", "similar": "..."}}}. With
    the Disposition of Bills (last action and date), a bill's first record before its history page is read
    (states/ia/convert.py's from_list()): since 2026-12-27, so the first copy needs no Open States API (Pro). One request,
    every run for the current General Assembly, weekly for a finished one. False when unreadable (the last copy stays)."""
    path = os.path.join(folder, "all_bills.json")
    if os.path.exists(path) and ga < ga_of(YEAR) and not stale(state.get("all_bills")):
        return True
    if out_of_time():
        return False
    page = request(f"{SITE}/legislation/findLegislation/allbills?ga={ga}", f"{ga} all bills", "Bill Title")
    if page is None:
        return False
    table = next((m.group(0) for m in re.finditer(r"<table\b.*?</table>", page, re.S) if "Bill Title" in m.group(0)), "")
    if not table:
        print(f"{ga} all bills: no table; kept the last copy", flush=True)
        return False
    heads = [text(h).lower() for h in re.findall(r"<th\b[^>]*>(.*?)</th>", table, re.S)]
    col = lambda name: next((i for i, h in enumerate(heads) if h == name), None)
    ib, it, ic, isim, isp = col("bill"), col("bill title"), col("companion"), col("similar"), col("sponsor")
    bills = {}
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", table, re.S):
        cells = re.findall(r"<td\b[^>]*>(.*?)</td>", row, re.S)
        if ib is None or it is None or len(cells) <= max(ib, it):
            continue
        k = key_of(text(cells[ib]))
        if not re.fullmatch(r"[A-Z]+\d+", k):
            continue
        get = lambda i: text(cells[i]) if i is not None and i < len(cells) else ""
        bills[k] = {"title": get(it), "sponsor": get(isp), "companion": key_of(get(ic)) if get(ic) else "",
                    "similar": get(isim)}
    if not bills:
        print(f"{ga} all bills: no rows read (columns {heads}); kept the last copy", flush=True)
        return False
    os.makedirs(os.path.join(folder, "lists"), exist_ok=True)
    save_text(table, os.path.join(folder, "lists", "all_bills.html"))
    save({"ga": ga, "bills": bills}, path)
    state["all_bills"] = TODAY.isoformat()
    print(f"{ga} all bills: {len(bills)} with titles", flush=True)
    return True


def history_part(page):
    """The history section of a bill history page."""
    a = page.find('<section class="grid_12 alpha omega">')
    b = page.find("</section>", max(a, 0))
    return strip(page[a:b + 10]) if a >= 0 and b > 0 else None


def open_states(folder, k):
    """The date of the latest action in the bill's Open States record (states/ia/openstates.py), or "" without one."""
    rec = load(os.path.join(folder, "openstates", f"{k}.json")) or {}
    return (rec.get("latest_action_date") or "")[:10]


def covered(folder, k, listed):
    """Whether a bill not read here yet is up to date in its Open States record: no action listed since its latest."""
    d = open_states(folder, k)
    return bool(d) and d >= listed["date"]


def histories(ga, folder, state, kinds, sub, backfill=False):
    """Each listed bill's history (kinds: BILLS or STUDY, into bills/ or study/): new and moved ones first. A bill never
    read here whose Open States record is up to date waits for the backfill pass (backfill=True), which reads those in
    the requests left, the most recently active first, so the official record replaces Open States' over time."""
    listing = load(os.path.join(folder, "list.json")) or {}
    bills = {k: v for k, v in (listing.get("bills") or {}).items() if re.match(r"[A-Z]+", k).group(0) in kinds}
    if not bills:
        return
    os.makedirs(os.path.join(folder, sub), exist_ok=True)
    sigs, read, absent = state.setdefault("sig", {}), state.setdefault("read", {}), state.setdefault("absent", {})
    sig = {k: f"{v['date']} {v['last']}" for k, v in bills.items()}
    have = lambda k: os.path.exists(os.path.join(folder, sub, f"{k}.html"))
    waiting = [k for k in bills if not have(k) and absent.get(k) != sig[k] and covered(folder, k, bills[k])]
    urgent = [k for k in bills if (not have(k) and absent.get(k) != sig[k] and k not in waiting)
              or (have(k) and sigs.get(k) != sig[k])]
    rest = []
    if backfill:
        urgent, rest = [], sorted(waiting, key=lambda k: bills[k]["date"], reverse=True)
    elif ga == ga_of(YEAR) and TODAY.month <= 6 and kinds == BILLS:
        rest = [k for k in bills if k not in urgent and have(k) and stale(read.get(k))]
        rest.sort(key=lambda k: bills[k]["date"], reverse=True)  # most recently active first
    todo = urgent + (rest if backfill else rest[:REFRESH_MAX])
    if not todo:
        return
    print(f"{ga} {sub}: {len(bills)} listed; " + (f"{len(rest)} still from Open States only" if backfill else
          f"{len(urgent)} new or moved, {len(rest)} a week old, {len(waiting)} up to date from Open States")
          + f"; {len(todo)} to read", flush=True)
    got = 0
    for k in todo:
        if out_of_time():
            break
        name = re.sub(r"^([A-Z]+)", r"\1 ", k)
        page = request(f"{SITE}/legislation/billTracking/billHistory?billName={urllib.parse.quote(name)}&ga={ga}",
                       f"{ga} {k}", "Bill History")
        part = history_part(page) if page else None
        if not part or "Bill History for" not in part:
            if page is not None or CODE[0] == 404:
                absent[k] = sig[k]  # no such bill page: asked again when the list changes
            continue  # the last copy stays, and it's asked again next run
        save_text(part, os.path.join(folder, sub, f"{k}.html"))
        sigs[k], read[k] = sig[k], TODAY.isoformat()
        absent.pop(k, None)
        got += 1
        STATS[sub] += 1
        if got % 25 == 0:
            save(state, os.path.join(folder, "state.json"))
    save(state, os.path.join(folder, "state.json"))
    print(f"{ga} {sub}: {got} of {len(todo)} read", flush=True)


def explanation(page):
    """The sponsors line and the LSA's explanation from a bill text page (positioned HTML: one span per word)."""
    lines = []
    for m in re.finditer(r"<span class='t' style='top:(\d+)px;'>(.*?)\n</span>", page, re.S):
        words = []
        for w in re.finditer(r"<span class='t' style='([^']*)'>(.*?)</span>", m.group(2), re.S):
            if "<a name=" in w.group(2):
                continue  # a line number
            left = re.search(r"left:(\d+)px", w.group(1))
            words.append((int(left.group(1)) if left else 0, html.unescape(re.sub(r"<[^>]+>", "", w.group(2)))))
        if words:
            lines.append((int(m.group(1)), words[0][0], " ".join(w for _, w in words).strip()))
    by, i = [], 0
    for i, (_, _, line) in enumerate(lines[:40]):
        if line.startswith("BY "):
            by.append(line[3:])
            for _, _, more in lines[i + 1:i + 8]:
                if re.match(r"(A BILL FOR|A JOINT RESOLUTION|An Act|\(SUCCESSOR|\(COMPANION|\(PROPOSED)", more):
                    break
                by.append(more)
            break
    start = next((j for j, l in enumerate(lines) if l[2] == "EXPLANATION"), None)
    if start is None:
        return {"by": " ".join(by), "explanation": ""}
    paras, cur = [], ""
    for top, left, line in lines[start + 1:]:
        if top < 100 or top > 750 or re.fullmatch(r"-\d+-", line):
            continue  # page headers and footers ("H.F. 100", "-2-", "LSB 1082YH (3) 91", "th/ns 2/ 4")
        if line.startswith("The inclusion of this explanation"):
            continue
        if line.startswith("the explanation") and "substance by the members" in line:
            continue
        if left > 110 and cur:  # an indented first line starts a paragraph
            paras.append(cur)
            cur = ""
        cur = cur[:-1] + line if cur.endswith("-") and not cur.endswith(" -") else (cur + " " + line).strip()
    if cur:
        paras.append(cur)
    return {"by": " ".join(by), "explanation": "\n\n".join(paras)}


LAWISH = re.compile(r"Signed by Governor|Secretary of State|[Ii]tem veto|without signature|Vetoed", re.I)


def texts(ga, folder, state, limit=None):
    """The explanation from each bill's introduced text, once (a 404 is asked again a week later): laws and vetoes
    first, then the bills that moved most recently (the list's last action). `limit`: at most that many this call (a
    few go early in each run, before the backfill of histories takes the rest of what the bot check allows)."""
    listing = load(os.path.join(folder, "list.json")) or {}
    entries = listing.get("bills") or {}
    keys = [k for k in entries if re.match(r"[A-Z]+", k).group(0) in BILLS]
    keys.sort(key=lambda k: (not LAWISH.search((entries[k] or {}).get("last") or ""),
                             "".join(chr(0x10FFFF - ord(c)) for c in (entries[k] or {}).get("date") or "")))
    os.makedirs(os.path.join(folder, "texts"), exist_ok=True)
    gone = state.setdefault("texts_absent", {})
    todo = [k for k in keys if not os.path.exists(os.path.join(folder, "texts", f"{k}.json")) and stale(gone.get(k))]
    if not todo:
        return
    if limit is not None:
        todo = todo[:limit]
    print(f"{ga} texts: {len(todo)} to read", flush=True)
    got = 0
    for k in todo:
        if out_of_time():
            break
        page = request(f"{SITE}/docs/publications/LGI/{ga}/attachments/{k}.html", f"{ga} {k} text", "<span class='t'")
        if not page:
            if CODE[0] == 404:
                gone[k] = TODAY.isoformat()
            continue
        save({"read": TODAY.isoformat(), "version": "LGI", **explanation(page)},
             os.path.join(folder, "texts", f"{k}.json"))
        gone.pop(k, None)
        got += 1
        STATS["texts"] += 1
        if got % 50 == 0:
            save(state, os.path.join(folder, "state.json"))
    save(state, os.path.join(folder, "state.json"))
    print(f"{ga} texts: {got} of {len(todo)} read", flush=True)


def enrolled(ga, folder, state):
    """Each year's enrolled bills list: when missing, and weekly while the General Assembly is current."""
    for year in (first_year(ga), first_year(ga) + 1):
        if year > YEAR or out_of_time():
            continue
        path = os.path.join(folder, f"enrolled_{year}.json")
        if os.path.exists(path) and not (ga == ga_of(YEAR) and stale(state.get(f"enrolled_{year}"))):
            continue
        page = request(f"{SITE}/law/statutory/acts/enrolledBills?year={year}", f"{year} enrolled", "enrolledBillsTable")
        if not page:
            continue
        a = page.find('<table id="enrolledBillsTable"')
        rows = []
        for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page[a:page.find("</table>", a)], re.S):
            cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
            if len(cells) >= 5:
                rows.append({"bill": key_of(cells[0]), "title": cells[1], "passed": iso(cells[2]), "governor": cells[3],
                             "signed": iso(cells[3]), "effective": cells[4],
                             "applicability": cells[5] if len(cells) > 5 else ""})
        save(rows, path)
        state[f"enrolled_{year}"] = TODAY.isoformat()
        print(f"{year} enrolled: {len(rows)}", flush=True)


# ----------------------------------------------------------------------------------------------- floor votes

def vote_list(ga, session, folder, state):
    """One session's floor votes on bills into votes/list_<year>.json; False if the list can't be had."""
    year = first_year(ga) + session - 1
    path = os.path.join(folder, "votes", f"list_{year}.json")
    when = state.get(f"votes_{year}")
    if os.path.exists(path):
        if year == YEAR and TODAY.month <= 6:
            pass  # every run during the session
        elif ga == ga_of(YEAR) and not stale(when):
            return True
        elif ga < ga_of(YEAR) and not stale(when, 30):
            return True
    page = request(f"{SITE}/legislation/findLegislation/floorVotes?ga={ga}&session={session}", f"{year} floor votes",
                   "Floor Votes on Bills")
    if page is None or selected_ga(page) != (ga, session):
        if page is not None:
            print(f"{year} floor votes: not listed", flush=True)
        return os.path.exists(path)
    out = []
    for block in page.split('<div class="section bill sortable"')[1:]:
        attr = dict(re.findall(r"data-([a-z]+)=['\"]([^'\"]*)['\"]", block[:block.find(">", block.find("data-billname"))]))
        pdf = re.search(r"data-sequence='(\d+)' data-year=\"(\d+)\"[^>]*href=\"\?action=result&calendarItemID=(\d+)"
                        r"&useFile=true&chamberID=([HS])\"", block)
        tally = {k.lower(): int(v) for k, v in re.findall(r"<div class=\"srow\">(AYES|NAYS|ABSENT OR NOT VOTING): (\d+)",
                                                          block)}
        sub = re.search(r"<label>Substituted:</label><span>([^<]*)</span>", block)
        out.append({"bill": key_of(attr.get("billname", "")), "chamber": attr.get("chamber"),
                    "id": int(attr["id"]) if attr.get("id", "").lstrip("-").isdigit() else None,
                    "time": int(attr["timestamp"]) if attr.get("timestamp", "").isdigit() else None,
                    "date": datetime.fromtimestamp(int(attr["datestamp"]) / 1000 + 43200, timezone.utc).date().isoformat()
                    if attr.get("datestamp", "").isdigit() else "",
                    "sequence": int(pdf.group(1)) if pdf else None, "pdf": bool(pdf),
                    "ayes": tally.get("ayes"), "nays": tally.get("nays"), "absent": tally.get("absent or not voting"),
                    "substituted": key_of(sub.group(1)) if sub else ""})
    os.makedirs(os.path.join(folder, "votes"), exist_ok=True)
    save(out, path)
    state[f"votes_{year}"] = TODAY.isoformat()
    print(f"{year} floor votes: {len(out)} ({sum(v['pdf'] for v in out)} roll calls)", flush=True)
    return True


def roll_calls(ga, folder, state):
    """Each listed roll call's PDF as text, once."""
    for session in (1, 2):
        year = first_year(ga) + session - 1
        if year > YEAR or (year == YEAR and TODAY.month == 1 and TODAY.day < 10) or out_of_time():
            continue
        if not vote_list(ga, session, folder, state):
            continue
        votes = load(os.path.join(folder, "votes", f"list_{year}.json")) or []
        out_dir = os.path.join(folder, "votes", str(year))
        os.makedirs(out_dir, exist_ok=True)
        todo = [v for v in votes if v["pdf"] and v["id"] and not os.path.exists(os.path.join(out_dir, f"{v['chamber']}{v['id']}.txt"))]
        if not todo:
            continue
        if not PDFTOTEXT:
            STATS["roll calls skipped (no pdftotext)"] += len(todo)
            continue
        print(f"{year} roll calls: {len(todo)} to read", flush=True)
        got = 0
        for v in todo:
            if out_of_time():
                break
            body = request(f"{SITE}/legislation/findLegislation/floorVotes?action=result&calendarItemID={v['id']}"
                           f"&useFile=true&chamberID={v['chamber']}", f"{year} roll call {v['chamber']}{v['id']}",
                           must=b"%PDF", binary=True)
            words = pdf_text(body)
            if not words or "ROLL CALL" not in words:
                if body:
                    FAILS["unreadable roll call"] += 1
                continue
            save_text(words, os.path.join(out_dir, f"{v['chamber']}{v['id']}.txt"))
            got += 1
            STATS["roll calls"] += 1
        print(f"{year} roll calls: {got} of {len(todo)} read", flush=True)


def journal_days(ga, folder):
    """The House and Senate Journals that can hold committee votes by member (states/ia/journals.py), newest first: the
    days of the histories' "Committee report" lines, and for the House the two weekdays after (it prints a recommendation
    in a later day's journal) and the four before a committee bill's first line (its study bill's report, when the study
    bill's own history isn't read). The House only from the 91st General Assembly: its journals before 2025 print no
    committee votes."""
    from states.ia import convert as C, journals as J
    try:
        _, secs = C.chains(first_year(ga))
    except Exception as e:  # the histories unreadable: nothing to ask for this run
        print(f"{ga} journals: histories unreadable ({type(e).__name__}: {e})", flush=True)
        return []
    out = set()
    for (h, day) in list(J.report_days(secs)) + J.committee_bill_days(secs):
        if h == "H" and ga < 91:
            continue
        out.add((h, day))
        if h == "H":
            out |= {(h, d) for d in J.next_days(day, 3)[:2]}
    # Floor roll calls by member (2026-12-18): every day a history records a passage, both houses and both General
    # Assemblies, and these first (newest first): most days with a committee report also have passages.
    floor = set(J.passage_days(secs))
    out |= floor
    return sorted(((h, d) for h, d in out if d <= TODAY.isoformat()),
                  key=lambda x: ((x in floor), x[1], x[0]), reverse=True)


def journals(ga, folder, state, limit=None):
    """Each wanted day's House or Senate Journal (/docs/publications/HJNL/20260219_HJNL.pdf; robots.txt bars only
    /chambers/) as text, journals/<H|S><YYYYMMDD>.txt, once: their committee reports print each committee's final vote
    member by member. A day with no journal (404: no session) is noted and not asked again. `limit`: at most that many
    requests this call (a few go early each run, before the backfill takes what the bot check leaves)."""
    from states.ia import journals as J
    if not PDFTOTEXT:
        return
    gone = state.setdefault("journals_absent", {})
    todo = [(h, d) for h, d in journal_days(ga, folder)
            if not os.path.exists(J.path(folder, h, d)) and f"{h}{d}" not in gone]
    if not todo:
        return
    if limit is not None:
        todo = todo[:limit]
    os.makedirs(os.path.join(folder, "journals"), exist_ok=True)
    print(f"{ga} journals: {len(todo)} to read", flush=True)
    got = 0
    for h, d in todo:
        if out_of_time():
            break
        body = request(J.url(SITE, h, d), f"{ga} journal {h}{d}", must=b"%PDF", binary=True)
        if body is None:
            if CODE[0] == 404:
                gone[f"{h}{d}"] = TODAY.isoformat()
            continue
        words = pdf_text(body)
        if not words or "JOURNAL OF THE" not in words:
            FAILS["unreadable journal"] += 1
            continue
        save_text(words, J.path(folder, h, d))
        got += 1
        STATS["journals"] += 1
    save(state, os.path.join(folder, "state.json"))
    print(f"{ga} journals: {got} of {len(todo)} read", flush=True)


EARLY_JOURNALS = 6  # journal requests each run before the histories' backfill


# ----------------------------------------------------------------------------------------------- members, committees

# ----------------------------------------------------------------------------------------------- floor calendars
# Each house's Daily Debate Calendar (states/floorcal.py): the Senate's ("TENTATIVE SENATE DEBATE CALENDAR", from the
# majority leader's office, posted the afternoon before) and the House's ("HOUSE DEBATE CALENDAR", posted the morning
# before), each a short text PDF listed with its day on /legislation/eligibleDebate/senateDebateCalendar and
# houseDebateCalendar ("Daily Debate Calendar 03-23-2026" -> /docs/publications/SDCAL/1603328.pdf). Each bill opens a line:
# "SF 2138     A bill for an act ...".
DEBATE = {"Senate": "/legislation/eligibleDebate/senateDebateCalendar", "House": "/legislation/eligibleDebate/houseDebateCalendar"}


def debate_bills(text):
    """A calendar's bills, in order: lines opening with "HF 2651", "SF 2138", "HJR 9" (companions named inside an entry,
    "[SIMILAR/COMPANION To HF 2200 ...]", are indented and left out)."""
    out = []
    for a, b in re.findall(r"^(HF|SF|HJR|SJR)\s+(\d+)\b", text or "", re.M):
        if f"{a}{b}" not in out:
            out.append(f"{a}{b}")
    return out


def debate_calendars(folder):
    """January to May: both houses' calendar lists (two requests), then each calendar dated today or later not read yet
    (a new calendar is a new file), into <folder>/floor.json {file: {"house", "day", "bills"}}; days past are dropped."""
    if not 1 <= TODAY.month <= 5:
        return
    path = os.path.join(folder, "floor.json")
    have = {k: v for k, v in (load(path, {}) or {}).items() if v.get("day", "") >= TODAY.isoformat()}
    for house, page in DEBATE.items():
        index = request(SITE + page, f"{house} debate calendars", must="Daily Debate Calendar")
        for link, mdy in re.findall(r'href="(/docs/publications/[SH]DCAL/\d+\.pdf)"[^>]*>\s*Daily Debate Calendar (\d\d-\d\d-\d{4})', index or ""):
            day = f"{mdy[6:]}-{mdy[:2]}-{mdy[3:5]}"
            if day < TODAY.isoformat() or link in have:
                continue
            body = request(SITE + link, f"{house} debate calendar {mdy}", must=b"%PDF-", binary=True)
            if body:
                have[link] = {"house": house, "day": day, "bills": debate_bills(pdf_text(body))}
                STATS["debate calendars"] += 1
    save(have, path)


def member_page(page, pid):
    """One member's page: title, party, district, committees and the "Other Information" fields."""
    head = re.search(r'<h2 style="display: inline">(.*?)</h2>', page, re.S)
    out = {"person": pid, "heading": text(head.group(1)) if head else "", "committees": [], "info": {}}
    side = re.search(r'<div style="text-align: center;">(.*?)</section>', page, re.S)
    if side:
        bits = [text(b) for b in re.findall(r"<div>(.*?)</div>", side.group(1), re.S)]
        out["role"], out["party"] = (bits + ["", ""])[:2]
        d = re.search(r"District (\d+)", side.group(1))
        out["district"] = int(d.group(1)) if d else None
    for sec in re.finditer(r"<h4>(.*?)</h4>(.*?)</ul>", page, re.S):
        kind = text(sec.group(1))
        for c in re.finditer(r'groupID=(\d+)">(.*?)</a>', sec.group(2), re.S):
            label = text(c.group(2))
            dates = re.search(r"\((\d\d/\d\d/\d{4}) - (\d\d/\d\d/\d{4})\)$", label)
            if dates:
                label = label[:dates.start()].strip()
            role = re.search(r"\(([^()]*)\)$", label)
            out["committees"].append({"kind": kind, "group": int(c.group(1)),
                                      "name": label[:role.start()].strip() if role else label,
                                      "role": role.group(1) if role else "",
                                      "from": iso(dates.group(1)) if dates else "", "to": iso(dates.group(2)) if dates else ""})
    for label, value in re.findall(r"<label>(.*?):?</label></td><td>(.*?)</td>", page, re.S):
        out["info"][text(label).rstrip(":")] = text(value)
    return out


def members(ga):
    """A General Assembly's members: both houses' lists and each member's page. Weekly for the current one, once for
    one before. A page that fails keeps its last copy. Each page read is noted ("pages": {person: day}) and saved as it
    goes, so a run the bot check stops resumes with the next page instead of starting over (on GitHub every run was
    stopped at the same member, about the 45th request, and the members never finished)."""
    folder = os.path.join(DATA, "members", str(first_year(ga)))
    path = os.path.join(folder, "members.json")
    last = load(path) or {}
    if last and not last.get("missing") and (ga < ga_of(YEAR) or not stale(last.get("read"))):
        return
    # One that's over isn't asked for again, even with pages never read: many of them fail now, three tries each, and
    # every run from 2027-01-01 spent its requests on them until the bot check stopped it.
    if len(last.get("members") or []) >= 140 and ga < ga_of(YEAR):
        return
    os.makedirs(os.path.join(folder, "pages"), exist_ok=True)
    rows = []
    for house in ("house", "senate"):
        page = request(f"{SITE}/legislators/{house}?ga={ga}", f"{ga} {house} members", "sortableTable")
        if page is None or selected_ga(page)[0] != ga:
            print(f"{ga} {house} members: unreadable" + ("; kept the last copy" if last else ""), flush=True)
            return
        a = page.find('<table id="sortableTable"')
        table = page[a:page.find("</table>", a) + 8]
        f = page.find("<h2>Former Members</h2>")  # members who left during the term, with their dates
        former = page[f:page.find("</table>", f) + 8] if f > 0 else ""
        save_text(table + "\n" + former, os.path.join(folder, f"{house}.html"))
        for row in re.findall(r"<tr>(.*?)</tr>", table + former, re.S):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
            pid = re.search(r"personID=(\d+)", row)
            if len(cells) < 5 or not pid:
                continue
            name = text(cells[1])
            served = re.search(r"\((\d\d/\d\d/\d{4}) - (\d\d/\d\d/\d{4})\)$", name)
            rows.append({"person": int(pid.group(1)), "chamber": text(cells[0]),
                         "name": name[:served.start()].strip() if served else name,
                         "served": [iso(served.group(1)), iso(served.group(2))] if served else None,
                         "district": int(text(cells[2])) if text(cells[2]).isdigit() else text(cells[2]),
                         "party": text(cells[3]), "county": text(cells[4]),
                         "email": text(cells[5]).lower() if len(cells) > 5 else ""})
    if not rows:
        print(f"{ga} members: none listed" + ("; kept the last copy" if last else ""), flush=True)
        return
    before = {m["person"]: m for m in last.get("members", [])}
    pages = dict(last.get("pages") or {})
    fresh = lambda pid: pages.get(str(pid), "") >= (TODAY - timedelta(days=WEEKLY)).isoformat()
    out, missing = [], []

    def keep(finished):
        done = out + [before.get(m["person"], m) for m in rows[len(out):]]
        unread = [m["person"] for m in rows if not fresh(m["person"]) and not m["served"]]
        save({"ga": ga, "read": TODAY.isoformat() if finished else last.get("read", ""), "members": done,
              "missing": missing if finished else sorted(set(missing) | set(unread)), "pages": pages}, path)

    try:
        for m in rows:
            if out_of_time():
                keep(False)
                return
            saved = os.path.join(folder, "pages", f"{m['person']}.html")
            if fresh(m["person"]) and os.path.exists(saved):
                out.append({**m, **member_page(open(saved, encoding="utf-8").read(), m["person"])})
                continue
            page = request(f"{SITE}/legislators/legislator?ga={ga}&personID={m['person']}", f"member {m['person']}",
                           "Other Information")
            if page:
                part = content(page)
                save_text(part, saved)
                pages[str(m["person"])] = TODAY.isoformat()
                out.append({**m, **member_page(part, m["person"])})
            elif m["person"] in before:
                out.append(before[m["person"]])
            else:
                out.append(m)
                if not m["served"]:  # a member who left needn't have a page
                    missing.append(m["person"])
    except Refused:
        keep(False)
        raise
    keep(True)
    print(f"{ga} members: {sum(m['chamber'] == 'House' for m in out)} House, {sum(m['chamber'] == 'Senate' for m in out)}"
          f" Senate ({sum(bool(m.get('served')) for m in out)} served part of the term), "
          f"{sum(bool(m.get('info', {}).get('Capitol Phone')) for m in out)} with phones"
          + (f"; {len(missing)} pages never read" if missing else ""), flush=True)


def committees(ga):
    """The current General Assembly's House and Senate standing committees and the appropriations subcommittees,
    weekly. A committee whose page fails keeps its last copy. Pages read are noted ("pages") and saved as they go, so a
    run the bot check stops resumes where it stopped (as members() does)."""
    folder = os.path.join(DATA, "committees")
    path = os.path.join(DATA, "committees.json")
    last = load(path) or {}
    if last.get("ga") == ga and not last.get("missing") and not stale(last.get("read")):
        return
    os.makedirs(folder, exist_ok=True)
    page = request(f"{SITE}/committees", "committees", "Standing Committees")
    if not page:
        print("committees: list unreadable; kept the last copy", flush=True)
        return
    found, section = [], None
    for m in re.finditer(r"<h[2-5][^>]*>(.*?)</h[2-5]>|href=\"/committees/committee\?ga=(\d+)&(?:amp;)?groupID=(\d+)\"",
                         page, re.S):
        if m.group(1) is not None:
            section = text(m.group(1))
        elif section in ("Senate", "House", "Appropriations") and int(m.group(2)) == ga:
            found.append((int(m.group(3)), section))
    if not found:
        print("committees: none found on the list; kept the last copy", flush=True)
        return
    before = {c["group"]: c for c in last.get("committees", [])} if last.get("ga") == ga else {}
    pages = dict(last.get("pages") or {}) if last.get("ga") == ga else {}
    fresh = lambda g: pages.get(str(g), "") >= (TODAY - timedelta(days=WEEKLY)).isoformat()
    out, missing = [], []

    def keep(finished):
        unread = [g for g, _ in found if not fresh(g) and g not in before]
        save({"ga": ga, "read": TODAY.isoformat() if finished else last.get("read", ""),
              "committees": out + [before[g] for g, _ in found[len(out) + len(missing):] if g in before],
              "missing": missing if finished else sorted(set(missing) | set(unread)), "pages": pages}, path)

    try:
        for group, section in found:
            if out_of_time():
                keep(False)
                return
            saved = os.path.join(folder, f"{group}.html")
            if fresh(group) and os.path.exists(saved):
                out.append(committee_page(open(saved, encoding="utf-8").read(), group, section))
                continue
            page = request(f"{SITE}/committees/committee?ga={ga}&groupID={group}", f"committee {group}", "<h1>")
            if not page:
                if group in before:
                    out.append(before[group])
                else:
                    missing.append(group)
                continue
            part = content(page)
            save_text(part, saved)
            pages[str(group)] = TODAY.isoformat()
            out.append(committee_page(part, group, section))
    except Refused:
        keep(False)
        raise
    keep(True)
    print(f"committees: {len(out)} ({sum(any(m['role'] == 'Chair' for m in c['members']) for c in out)} with a chair)"
          + (f"; {len(missing)} never read" if missing else ""), flush=True)


def committee_page(part, group, section):
    """A committee's name and members (with "Chair", "Vice Chair" or "Ranking Member") from its page."""
    name = re.search(r"<h1>(.*?)</h1>", part, re.S)
    mems, house = [], None
    for m in re.finditer(r"<h5>(.*?)</h5>|<li>(.*?)</li>", part, re.S):
        if m.group(1) is not None:
            house = text(m.group(1))
            continue
        item = m.group(2)
        pid = re.search(r"personID=(\d+)", item)
        if not pid or not house or not house.endswith("Members"):
            continue
        who = re.search(r'data-pid="\d+">(.*?)</a>\s*\(([A-Z]), District\s*<a[^>]*>(\d+)</a>\)(.*)', item, re.S)
        mems.append({"person": int(pid.group(1)), "house": house.split()[0],
                     "name": text(who.group(1)) if who else text(item),
                     "party": who.group(2) if who else "", "district": int(who.group(3)) if who else None,
                     "role": text(who.group(4)).strip(", ") if who else ""})
    return {"group": group, "section": section, "name": text(name.group(1)) if name else "", "members": mems}


# ----------------------------------------------------------------------------------------------- the run

def assemblies():
    """The General Assemblies to read, newest first: the next one (November and December of an even year, once listed),
    the current one and those of the shared window before it (states/window.py: the 90th, 2023-24, until 2029)."""
    cur = ga_of(YEAR)
    gas = list(range(cur, ga_of(W.first_session()) - 1, -1))
    if YEAR % 2 == 0 and TODAY.month >= 11:
        gas.insert(0, cur + 1)
    return [g for g in gas if not ONLY or first_year(g) == ONLY]


def convened(ga):
    """Whether a General Assembly has convened (the second Monday of January of its first year). One listed earlier, with
    prefiled bills, is read when it's there but never holds Iowa off the site."""
    y = first_year(ga)
    return TODAY >= date(y, 1, 1 + (0 - date(y, 1, 1).weekday()) % 7 + 7)


def never_downloaded(gas, begun):
    """What was never downloaded: a begun General Assembly's lists, a listed HF, SF, HJR or SJR's history, the current
    members and committees. (Texts, votes, study bills and the enrolled lists don't count; nor does a failed refresh
    with a last copy, a General Assembly not yet listed, or a page that answers 404.)"""
    out = []
    cur = ga_of(YEAR)
    for ga in gas:
        if not convened(ga):
            continue
        folder = os.path.join(DATA, str(first_year(ga)))
        listing = load(os.path.join(folder, "list.json"))
        if not listing:
            if ga < cur or (ga == cur and (YEAR > first_year(ga) or TODAY.month > 1)) or ga in begun:
                out.append(f"{first_year(ga)}:lists")
            continue
        state = load(os.path.join(folder, "state.json")) or {}
        absent = state.get("absent", {})
        if any(re.match(r"[A-Z]+", k).group(0) in BILLS and not os.path.exists(os.path.join(folder, "bills", f"{k}.html"))
               and not open_states(folder, k) and k not in absent for k in listing["bills"]):
            out.append(f"{first_year(ga)}:bills")
    if cur in gas and convened(cur):
        m = load(os.path.join(DATA, "members", str(first_year(cur)), "members.json"))
        if (not m or m.get("missing")) and not os.path.exists(os.path.join(DATA, "openstates_people.csv")):
            out.append("members")
        c = load(os.path.join(DATA, "committees.json"))
        if not c or c.get("missing"):
            out.append("committees")
    return out


EARLY_TEXTS = 8  # texts read each run before the histories' backfill (about 45 requests a run get through the bot check)


def main():
    os.makedirs(DATA, exist_ok=True)
    # Before the first copy, a run cut off without its summary leaves this, so a partial copy isn't published.
    if not ONLY and not any(name.isdigit() for name in os.listdir(DATA)):
        with open(MARKER, "w") as f:
            f.write("running\n")
    gas = assemblies()
    listed, refused = [], False
    states = {}
    try:
        for ga in gas:  # the newest first: lists, then histories
            if out_of_time():
                break
            folder = os.path.join(DATA, str(first_year(ga)))
            state = states[ga] = load(os.path.join(folder, "state.json"), {})
            exists = os.path.isdir(folder)
            os.makedirs(folder, exist_ok=True)
            if read_lists(ga, folder, state):
                listed.append(ga)
                all_bills(ga, folder, state)
                save(state, os.path.join(folder, "state.json"))
            elif not exists and not os.listdir(folder):
                os.rmdir(folder)  # a General Assembly not listed yet leaves nothing behind
        # The floor's daily debate calendars (a few requests, in session only), before the bills.
        if ga_of(YEAR) in listed and not out_of_time():
            debate_calendars(os.path.join(DATA, str(first_year(ga_of(YEAR)))))
        # The firewall stops a run after about 45 requests (see openstates.py), so what changed comes first: the
        # bills that moved, then members and committees, then the bills read only from Open States so far.
        for ga in listed:
            if not out_of_time():
                histories(ga, os.path.join(DATA, str(first_year(ga))), states[ga], BILLS, "bills")
        # The governor's letters on vetoes and item vetoes (states/ia/vetoes.py): a few a run, each read once.
        from states.ia import vetoes
        for ga in listed:
            if not out_of_time():
                STATS["veto letters"] += vetoes.fetch(
                    ga, first_year(ga), states[ga], lambda u: request(u, f"{ga}th veto letter", must=b"%PDF-", binary=True),
                    lambda: CODE[0] == 404)
        if ga_of(YEAR) in gas and not out_of_time():
            members(ga_of(YEAR))
            committees(ga_of(YEAR))
        # A few journals (committee votes by member, 2026-11-22) before the backfill too, the newest General Assembly's
        # first.
        early = EARLY_JOURNALS
        for ga in listed:
            if early > 0 and not out_of_time():
                before = STATS["requests"]
                journals(ga, os.path.join(DATA, str(first_year(ga))), states[ga], limit=early)
                early -= STATS["requests"] - before
        # A few texts ("What it does") before the backfill (2026-11-22): it used to take every request the bot check
        # left, so no text was ever read. The current General Assembly's laws first.
        for ga in listed[:1]:
            if not out_of_time():
                texts(ga, os.path.join(DATA, str(first_year(ga))), states[ga], limit=EARLY_TEXTS)
        for ga in listed:
            if not out_of_time():
                histories(ga, os.path.join(DATA, str(first_year(ga))), states[ga], BILLS, "bills", backfill=True)
        for ga in gas:
            if ga < ga_of(YEAR) and not out_of_time():
                members(ga)
        for ga in listed:  # the extras
            folder = os.path.join(DATA, str(first_year(ga)))
            if not out_of_time():
                enrolled(ga, folder, states[ga])
            # (Not roll_calls(): the converter takes floor votes from the journals, 2026-12-18, and never read these PDFs,
            # over half of them unreadable; 2027-01-02, the first run the bot check didn't stop asked for 1,000 of them.)
            if not out_of_time():
                journals(ga, folder, states[ga])
            save(states[ga], os.path.join(folder, "state.json"))
        for ga in listed:
            if not out_of_time():
                texts(ga, os.path.join(DATA, str(first_year(ga))), states[ga])
        for ga in listed:
            if not out_of_time():
                histories(ga, os.path.join(DATA, str(first_year(ga))), states[ga], STUDY, "study")
    except Refused as e:
        print(f"Stopped: {e}", flush=True)  # the page isn't asked again in this run
        refused = True
    for ga in listed:
        save(states[ga], os.path.join(DATA, str(first_year(ga)), "state.json"))
    missing = never_downloaded([g for g in gas if g <= ga_of(YEAR)], listed)
    sizes = []
    for ga in listed:
        folder = os.path.join(DATA, str(first_year(ga)))
        count = lambda sub: len(os.listdir(os.path.join(folder, sub))) if os.path.isdir(os.path.join(folder, sub)) else 0
        votes = sum(len(os.listdir(os.path.join(folder, "votes", d))) for d in os.listdir(os.path.join(folder, "votes"))
                    if os.path.isdir(os.path.join(folder, "votes", d))) if os.path.isdir(os.path.join(folder, "votes")) else 0
        sizes.append(f"{ga}th: {count('bills')} bills, {count('study')} study bills, {count('texts')} texts, "
                     f"{votes} roll calls, {count('journals')} journals")
    print(f"run: {STATS['requests']} requests, {round((time.time() - START) / 60, 1)} min"
          + (f"; read {', '.join(f'{n} {k}' for k, n in STATS.items() if k != 'requests')}" if len(STATS) > 1 else "")
          + (f"; have {'; '.join(sizes)}" if sizes else "")
          + ("; stopped at the time limit" if out_of_time() else "")
          + (f"; stopped at the site's bot check after {STATS['requests']} requests" if refused else "")
          + ("" if PDFTOTEXT else "; no pdftotext (roll calls skipped)")
          + (f"; request failures {dict(FAILS)}" if FAILS else "; no request failures")
          + (f"; never downloaded: {' '.join(missing)}" if missing else "; nothing missing"), flush=True)
    if ONLY:
        return
    # Left while data that was never downloaded is missing, so a partial first copy isn't published (not for a new
    # General Assembly with nothing listed yet: states/window.py).
    missing = W.not_yet(missing, DATA)
    if missing:
        with open(MARKER, "w") as f:
            f.write(" ".join(missing) + "\n")
    elif os.path.exists(MARKER):
        os.remove(MARKER)


if __name__ == "__main__":
    main()

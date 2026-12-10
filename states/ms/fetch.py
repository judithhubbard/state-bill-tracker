#!/usr/bin/env python3
"""Download Mississippi's bills from the Legislature's bill status system (https://billstatus.ls.state.ms.us/), static XML
files that its own pages show through XSLT stylesheets. Neither billstatus.ls.state.ms.us nor www.legislature.ms.gov has
a robots.txt (both answer 404; checked 2026-11-08), so nothing is barred; one request at a time, a second apart.

The server omits the intermediate certificate its own certificate needs (GlobalSign RSA OV SSL CA 2018), so it's fetched
from GlobalSign (the address the certificate itself names) and added to a copy of the system's certificates
(data/ms/ca.pem); the connection is still fully checked. Folders answer 403 (no listings), so what exists comes from the
index files below, and what changed from their contents and each file's Last-Modified (sent back as If-Modified-Since;
the server answers 304 when the file is unchanged). Every file is ISO-8859-1 and is saved as served (bytes).

One regular session a year (bills don't carry over); extraordinary sessions ("20261E") go in folders of their own (specials()). For each year in the shared window (states/window.py: this year and the four before, not
before 2023) (and next year's once it exists, from November), into data/ms/<year>/:
- allmsrs.xml (/<year>/pdf/all_measures/allmsrs.xml, "Report of All Measures"): every measure with its short title,
  principal author (as the history files' author link names him: "Horan", "Creekmore IV"), last action ("03/17 Approved
  by Governor", "02/03 (H) Died In Committee": month/day, no year) and FLAGS (* amended, % three-fifths vote required,
  $ revenue, @ exempted from deadline, V vetoed, P partially vetoed). Kinds: HB, SB, HC and SC (House and Senate
  concurrent resolutions: constitutional amendments, "Constitution; amend Section 26 ...", are among them, with joint
  rules, Quebec and the like), HR, SR (simple resolutions), SN (Senate nominations) and JR (a joint resolution:
  redistricting, 2026). Only HB, SB, HC and SC are read further; telling amendments from the other concurrent
  resolutions (by title) is the converter's job.
- vetoes/<HB0895>.htm: the governor's veto message each vetoed bill's history links (<VETOMSG><VETO_OTHER>,
  /documents/<year>/html/veto/HB0895.htm), once (`veto_messages()`).
- history/<HB0001>.xml (/<year>/pdf/history/HB/HB0001.xml, the allmsrs entry's ACTIONLINK): short and long titles,
  DISPOSITION ("Law"), vote needed, revenue, effective date, CHAPNUM (chapter of the session laws), committees in each
  house (name, code link "../../House_cmtes/JB.xml", still in it), principal and co-authors (by author link), code
  sections amended, the numbered actions (ACT_DESC "01/08 (H) Passed As Amended": month/day, the house in parentheses,
  none for the governor's steps; a referral to two committees is "Referred To Judiciary, Division A;Appropriations",
  a double referral moving on "DR - TSDP: JA To AP"), and for each floor vote ACT_VOTE, a link to the roll call as a PDF
  (/<year>/pdf/votes/house/0030003.pdf). Also links to the bill's versions (PDF and HTML), amendments (with their
  disposition: "Adopted", "Voice Vote") and fiscal note.
- h_cmte.xml, s_cmte.xml (each house's committees, name and code), h_auth.xml, s_auth.xml (that session's members, full
  name and author link), read when they change.
- state.json: each bill's allmsrs entry when last read ("stamps"), the day it was read ("read") and its Last-Modified
  ("modified"); the list's Last-Modified; "finished" once a past year's bills have all been read after the year ended.
And into data/ms/members/ (the current members only; no per-session copies): hr_membs.xml and ss_membs.xml (the Speaker,
the Lieutenant Governor and pro tempores, each member's link) and each member's house/<slug>.xml and senate/<slug>.xml:
district, party, email user name ("khoran": @house.ms.gov or @senate.ms.gov is not given), home, business and Capitol
phones, Capitol room, counties, committees with OFFICER ("C" chair, "V" vice chair). The slug is the author link's
("anderson_(110th)"), so the history files' authors tie to members; links differ in case ("White.xml" and
"white.xml"), so slugs are saved in lower case. Read when older than a week.

A bill is read again when its allmsrs entry (action, flags, title, author) changes, which is how its history file
changes. Until a year is finished, bills not read for a week are also asked again with If-Modified-Since (at most 300 a
run, oldest first), for documents added without an action. A finished year's allmsrs is still asked each run (one
request, usually a 304: the 2024 list was regenerated in October 2026). A first copy of three years (about 3,700
histories a year, about 1.3 seconds each) takes about 4 hours; after that a run takes a minute or two, up to about 7
minutes when 300 week-old bills are asked again (mostly 304s).

And data/ms/<this year>/agendas.json: bills on the Senate's committee agendas, yesterday to three weeks ahead (agendas():
the agenda page www.legislature.ms.gov/calendars-and-schedules/senate-committee-agenda/ and the PDF it links, read with
pdftotext), every run. And data/ms/<this year>/house_meetings.json: the House committees' upcoming meetings from its
committee schedule (house_schedule(): /htms/h_sched.htm, one request), which names no bills; convert.agendas() gives each
meeting to the bills in that committee as "the committee meets".

And <year>/rollcalls.json: the text of each floor roll call a history file links (an action's ACT_VOTE: one PDF per
vote, members' votes are only there), read once each with pdftotext (roll_calls(): at most ROLLCALL_MAX a run, the newest
year first, so a first copy of four years' 9,000-odd roll calls takes several runs).

Not downloaded: the House's weekly summaries (PDFs), and bill texts. There are no committee roll calls and no plain-language summaries in the XML:
"What it does" can only be the long title.

data/ms/incomplete says "running" during a run, then lists what was never downloaded (a year's list, a listed bill's
history, the members); it is removed when nothing is missing. A request that fails where a last copy exists is reported
but doesn't count.
Usage: python3 states/ms/fetch.py [year]   (default: every year above; a single year leaves the marker alone)
"""
import json, os, re, shutil, ssl, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from html import unescape
from collections import Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W

SITE = "https://billstatus.ls.state.ms.us"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ms"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
INTERMEDIATE = "http://secure.globalsign.com/cacert/gsrsaovsslca2018.crt"
SYSTEM_CAS = ["/etc/ssl/certs/ca-certificates.crt", "/etc/ssl/cert.pem", "/etc/pki/tls/certs/ca-bundle.crt"]
CA = os.path.join(DATA, "ca.pem")
TODAY = date.today()
YEAR = TODAY.year
ONLY = int(sys.argv[1]) if len(sys.argv) > 1 else None
KINDS = ("HB", "SB", "HC", "SC")
REFRESH_DAYS = 7
REFRESH_MAX = 300  # bills asked again per run for being a week old (runs are two hours apart on GitHub)
MARKER = os.path.join(DATA, "incomplete")

# The run's own time limit (FETCH_MINUTES, set by the workflow): stop a few minutes early, with everything read so far
# saved and a summary printed, rather than be cut off silently mid-request.
START = time.time()
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
FAILS = Counter()  # why requests failed, for the summary
STATS = {"requests": 0, "unchanged": 0}
NOT_MODIFIED = object()  # a 304
CONTEXT = None


class Refused(Exception):
    """The server turned us away (401/403/429): stop the run."""


def out_of_time():
    return BUDGET and time.time() - START > BUDGET


def ca_bundle():
    """The system's certificates plus GlobalSign's intermediate (refreshed monthly)."""
    if not (os.path.exists(CA) and time.time() - os.path.getmtime(CA) < 30 * 86400):
        os.makedirs(DATA, exist_ok=True)
        req = urllib.request.Request(INTERMEDIATE, headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            pem = ssl.DER_cert_to_PEM_cert(r.read())
        system = next(p for p in SYSTEM_CAS if os.path.exists(p))
        with open(CA + ".tmp", "w") as f:
            f.write(open(system).read() + "\n" + pem)
        os.replace(CA + ".tmp", CA)
    return ssl.create_default_context(cafile=CA)


def request(url, label, since=None, end=None):
    """GET url: (body, Last-Modified); (NOT_MODIFIED, since) for a 304; (None, None) for a 404 or after three tries.
    end is bytes the whole file ends with (a cut-off transfer is retried). Refused on 401/403/429."""
    for attempt in range(3):
        if out_of_time():
            return None, None
        time.sleep(1)
        STATS["requests"] += 1
        if STATS["requests"] % 200 == 0:
            print(f"  {STATS['requests']} requests, {round((time.time() - START) / 60)} min"
                  + (f"; failures {dict(FAILS)}" if FAILS else ""), flush=True)
        headers = {"User-Agent": AGENT}
        if since:
            headers["If-Modified-Since"] = since
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=60, context=CONTEXT) as r:
                body = r.read()
                modified = r.headers.get("Last-Modified")
            if end and end not in body[-200:]:
                FAILS["cut off"] += 1
            else:
                return body, modified
        except urllib.error.HTTPError as e:
            if e.code == 304:
                STATS["unchanged"] += 1
                return NOT_MODIFIED, since
            FAILS[f"HTTP {e.code}"] += 1
            if e.code in (401, 403, 429):
                raise Refused(f"{label}: HTTP {e.code}")
            if e.code == 404:
                return None, None
        except Exception as e:
            FAILS[type(e).__name__] += 1
        time.sleep(5 * (attempt + 1))
    print(f"{label}: failed three times", flush=True)
    return None, None


def save(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


def write(body, path):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(body)
    os.replace(tmp, path)


def load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def fetch_file(url, path, label, modified, end):
    """Download url into path unless unchanged since modified (only asked when the file is there). Returns the new
    Last-Modified, or None when it failed."""
    body, stamp = request(url, label, modified if os.path.exists(path) else None, end)
    if body is NOT_MODIFIED:
        return stamp
    if body is None:
        return None
    write(body, path)
    return stamp or ""


def measures(year):
    """A year's saved allmsrs.xml -> {"HB0001": (stamp, history path under /<year>/pdf/)} for the kinds read; None
    when there's no list."""
    kinds = KINDS + (("JR",) if str(year).endswith("E") else ())  # (a special session's redistricting resolutions)
    try:
        root = ET.parse(os.path.join(DATA, str(year), "allmsrs.xml")).getroot()
    except (OSError, ET.ParseError):
        return None
    out = {}
    for g in root.iter("MSRGROUP"):
        link = (g.findtext("ACTIONLINK") or "").strip()
        m = re.fullmatch(r"\.\./(history/([A-Z]+)/(\2\d+)\.xml)", link)
        if not m or m.group(2) not in kinds:
            continue
        stamp = "|".join((g.findtext(f) or "").strip() for f in ("ACTION", "FLAGS", "SHORTTITLE", "AUTHOR"))
        out[m.group(3)] = (stamp, m.group(1))
    return out


# ---- committee agendas ---------------------------------------------------------------------------------------------

AGENDA_PAGE = "https://www.legislature.ms.gov/calendars-and-schedules/senate-committee-agenda/"
AGENDA_DAYS = 21
MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"])}
DAY_LINE = re.compile(r"^\s*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s+([A-Z][a-z]+)\.?\s+(\d{1,2})"
                      r"(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\s*$")
TIME = re.compile(r"^(\d{1,2})(?::(\d\d))?\s*([ap])\.?\s*m\.?", re.I)
MEETING_LEFT = re.compile(r"^(\d{1,2}(:\d\d)?\s*[ap]\.?\s*m\.?|noon|upon|after|immediately|tba|bc|aa|ar)\b", re.I)
BILL_REF = re.compile(r"\b([HS])\.\s*(B|C\.\s*R)\.\s*No\.\s*(\d+)")


def agenda_meetings(text, year):
    """The Senate's committee agendas (pdftotext -layout of its one PDF: a day line, "Tuesday, February 4, 2025"; then
    each meeting, its time in the left column and "Judiciary, Division A Committee" in the right on one line, the room
    below the time and the bills, "S. B. No. 2328: Squatters; ...", in the right column) -> [(name, iso, [bill keys])].
    A day line without a year takes the year (of the document's "Updated:" date, else this one) that puts it nearest."""
    out, day, cur = [], None, None
    upd = re.search(r"Updated:\s*([A-Z][a-z]+)\s+(\d{1,2}),\s*(\d{4})", text)
    for line in text.splitlines():
        m = DAY_LINE.match(line)
        if m and m.group(1).lower() in MONTHS:
            mon, d = MONTHS[m.group(1).lower()], int(m.group(2))
            y = int(m.group(3) or (upd.group(3) if upd else year))
            try:
                day = date(y, mon, d)
                if not m.group(3) and upd:  # "Monday, January 5th" in a document updated in December
                    ref = date(int(upd.group(3)), MONTHS.get(upd.group(1).lower(), 1), int(upd.group(2)))
                    day = min((date(y + k, mon, d) for k in (-1, 0, 1)), key=lambda x: abs((x - ref).days))
            except ValueError:
                day = None
            cur = None
            continue
        parts = re.split(r"\s{2,}", line.strip(), maxsplit=1)
        if day and len(parts) == 2 and MEETING_LEFT.match(parts[0]) and re.search(r"Committee\b", parts[1]) \
                and not BILL_REF.search(parts[1]):
            t = TIME.match(parts[0])
            clock = f"{int(t.group(1)) % 12 + (12 if t.group(3).lower() == 'p' else 0):02d}:{t.group(2) or '00'}:00" \
                if t else ("12:00:00" if parts[0].lower().startswith("noon") else "00:00:00")
            name = re.sub(r"\s*\((?:cancel+ed|will not meet)\)\s*$", "", parts[1], flags=re.I).strip()
            name = re.sub(r"\s+Committee$", "", name)
            cur = [f"Senate {name}", f"{day.isoformat()}T{clock}", [],
                   bool(re.search(r"cancel|will not meet|\bWNM\b|postponed", parts[1], re.I))]
            out.append(cur)
            continue
        if cur is None:
            continue
        if re.search(r"\b(cancel+ed|will not meet|postponed)\b", line, re.I) and not BILL_REF.search(line):
            cur[3] = True
        for h, kind, num in BILL_REF.findall(line):
            key = f"{h}{'B' if kind == 'B' else 'C'}{int(num)}"
            if key not in cur[2]:
                cur[2].append(key)
    return [(n, w, b) for n, w, b, canceled in out if not canceled]


def agendas(year):
    """Bills on the Senate's committee agendas, yesterday to three weeks ahead, into <year>/agendas.json:
    {"SB2328": [["Senate Judiciary, Division A", "2025-02-04T08:30:00"], ...]}. Two requests: the agenda page (for the
    PDF's address, which keeps an older year's name: 2025_SENATE_COMMITTEE_AGENDAS.pdf in 2026) and the PDF. The House
    posts only its committees' times and rooms (billstatus.ls.state.ms.us/htms/h_sched.htm), no bills. A failure keeps
    the last file."""
    path = os.path.join(DATA, str(year), "agendas.json")
    pdftotext = shutil.which("pdftotext")
    if not pdftotext:
        print("agendas: pdftotext isn't installed (poppler-utils); kept the last copy", flush=True)
        return
    try:
        page, _ = request(AGENDA_PAGE, "Senate agenda page")
        m = re.search(rb'href="([^"]+\.pdf)"', page or b"", re.I) if page is not NOT_MODIFIED else None
        if not m:
            print("agendas: the Senate's agenda page names no PDF; kept the last copy", flush=True)
            return
        url = urllib.parse.urljoin(AGENDA_PAGE, m.group(1).decode("latin-1"))
        body, _ = request(url, "Senate agendas")
    except Refused as e:
        print(f"agendas: refused ({e}); kept the last copy", flush=True)
        return
    if not body or body is NOT_MODIFIED or not body.startswith(b"%PDF"):
        print("agendas: the Senate's agendas PDF couldn't be read; kept the last copy", flush=True)
        return
    with tempfile.TemporaryDirectory() as tmp:
        pdf = os.path.join(tmp, "agendas.pdf")
        write(body, pdf)
        r = subprocess.run([pdftotext, "-layout", "-enc", "UTF-8", pdf, "-"], capture_output=True)
    if r.returncode:
        print("agendas: pdftotext failed; kept the last copy", flush=True)
        return
    lo, hi = TODAY - timedelta(days=1), TODAY + timedelta(days=AGENDA_DAYS)
    out, n = {}, 0
    for name, when, bills in agenda_meetings(r.stdout.decode("utf-8", "replace"), year):
        if not lo.isoformat() <= when[:10] <= hi.isoformat():
            continue
        n += 1
        for b in bills:
            if [name, when] not in out.setdefault(b, []):
                out[b].append([name, when])
    for entries in out.values():
        entries.sort(key=lambda x: x[1])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save(out, path)
    print(f"agendas: {len(out)} bills on {n} Senate meetings", flush=True)


HOUSE_SCHEDULE = f"{SITE}/htms/h_sched.htm"
SCHED_DAY = re.compile(r"<p[^>]*>\s*(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY),\s+([A-Z]+)\s+(\d{1,2}),\s+(\d{4})\s*</p>", re.I)
SCHED_WHEN = {"AA": "after the House adjourns", "AR": "after the House recesses", "BC": "before the House convenes"}


def house_meetings(page):
    """The House's committee schedule (h_sched.htm: a day line, "TUESDAY, DECEMBER 08, 2026"; then a row per meeting:
    the time ("10:00 AM", "AA+05" minutes after adjournment, "BC", "TBA"), the room ("WNM" when it won't meet) and the
    committee, with a line under it: "Standing Meeting", "Full Committee", "Subcommittee 1" and its members) ->
    [[committee, "2026-12-08T10:00:00", note]]: the note says when it isn't a clock time ("after the House adjourns"),
    and the time is then T00:00:00. Meetings that won't happen and subcommittees (which take up only some bills) are
    left out. No bills: the House doesn't say which bills its committees will take up."""
    html = page.decode("latin-1") if isinstance(page, bytes) else page
    days = [(m.start(), m) for m in SCHED_DAY.finditer(html)]
    out = []
    for i, (pos, m) in enumerate(days):
        mon = MONTHS.get(m.group(1).lower())
        if not mon:
            continue
        try:
            day = date(int(m.group(3)), mon, int(m.group(2)))
        except ValueError:
            continue
        chunk = html[pos:days[i + 1][0] if i + 1 < len(days) else len(html)]
        # Each row's last cell runs to the next row (or the day's end), so a row is split at the next row's start.
        for row in re.split(r'<div class="row"><div class="col-1"><p></p></div>', chunk)[1:]:
            cells = re.findall(r'<div class="col"><p>([^<]*)</p></div>', row)
            texts = [re.sub(r"\s+", " ", t).strip() for t in re.findall(r'<p class="text-wrap"[^>]*>([^<]*)</p>', row)]
            if len(cells) < 2 or not texts:
                continue  # the "Time / Room" heading row
            when, room = (unescape(c).strip() for c in cells[:2])
            name, rest = unescape(texts[0]), " ".join(unescape(t) for t in texts[1:])
            if room.upper() == "WNM" or re.search(r"\bWNM\b|will not meet|cancel", f"{when} {rest}", re.I) \
                    or re.search(r"\bsub-?committee\b", f"{name} {rest}", re.I):
                continue
            t = re.match(r"(\d{1,2}):(\d\d)\s*([AP])\.?M", when, re.I)
            if t:
                clock, note = f"{int(t.group(1)) % 12 + (12 if t.group(3).upper() == 'P' else 0):02d}:{t.group(2)}:00", ""
            else:
                clock, note = "00:00:00", SCHED_WHEN.get(re.sub(r"[^A-Z]", "", when.upper())[:2], "")
            out.append([name, f"{day.isoformat()}T{clock}", note])
    return out


def house_schedule(year):
    """The House committees' upcoming meetings (no bills), yesterday to three weeks ahead, into <year>/house_meetings.json:
    [["Judiciary A", "2027-01-20T10:00:00", ""], ["Rules", "2027-01-21T00:00:00", "after the House adjourns"]]. One
    request; a failure keeps the last file. convert.agendas() ties them to the bills in each committee."""
    path = os.path.join(DATA, str(year), "house_meetings.json")
    try:
        page, _ = request(HOUSE_SCHEDULE, "House committee schedule")
    except Refused as e:
        print(f"house schedule: refused ({e}); kept the last copy", flush=True)
        return
    if not page or page is NOT_MODIFIED or b"Committee Schedule" not in page:
        print("house schedule: couldn't be read; kept the last copy", flush=True)
        return
    lo, hi = (TODAY - timedelta(days=1)).isoformat(), (TODAY + timedelta(days=AGENDA_DAYS)).isoformat()
    meets = [m for m in house_meetings(page) if lo <= m[1][:10] <= hi]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    save(meets, path)
    print(f"house schedule: {len(meets)} House committee meetings", flush=True)


def specials(year):
    """The year's special sessions ("20263E", the third extraordinary session of 2026): those already kept, and the next
    one once the Legislature's site has its list."""
    out, k = [], 1
    while k <= 9 and not out_of_time():
        code = f"{year}{k}E"
        if not os.path.exists(os.path.join(DATA, code, "allmsrs.xml")):
            body, _ = request(f"{SITE}/{code}/pdf/all_measures/allmsrs.xml", f"{code} list", end=b"</LASTACTION>")
            if not body or body is NOT_MODIFIED:
                break
        out.append(code)
        k += 1
    return out


def session(code):
    """One year's (or special session's: specials()) lists and bill histories."""
    year, yr = code, int(str(code)[:4])
    folder = os.path.join(DATA, str(code))
    base = f"{SITE}/{year}/pdf"
    state_path = os.path.join(folder, "state.json")
    state = load(state_path, {})
    for field in ("stamps", "read", "modified", "lists"):
        state.setdefault(field, {})
    list_path = os.path.join(folder, "allmsrs.xml")
    if yr > YEAR and not os.path.exists(list_path):  # next year's session: only once it exists
        body, _ = request(f"{base}/all_measures/allmsrs.xml", f"{year} list", end=b"</LASTACTION>")
        if not body:
            return
    os.makedirs(os.path.join(folder, "history"), exist_ok=True)

    for name, end in (("all_measures/allmsrs.xml", b"</LASTACTION>"), ("h_cmte.xml", b"</COMMITTEES>"),
                      ("s_cmte.xml", b"</COMMITTEES>"), ("h_auth.xml", b"</LEGISLATURE>"), ("s_auth.xml", b"</LEGISLATURE>")):
        path = os.path.join(folder, os.path.basename(name))
        stamp = fetch_file(f"{base}/{name}", path, f"{year} {name}", state["lists"].get(name), end)
        if stamp is None:
            if out_of_time():
                return
            print(f"{year} {name}: unreadable; " + ("kept the last copy" if os.path.exists(path) else "none yet"), flush=True)
        else:
            state["lists"][name] = stamp
    save(state, state_path)
    listed = measures(year)
    if listed is None:
        return

    have = {k for k in listed if os.path.exists(os.path.join(folder, "history", f"{k}.xml"))}
    todo = [k for k in sorted(listed) if k not in have or state["stamps"].get(k) != listed[k][0]]
    if not state.get("finished"):  # and those not read for a week, so documents added without an action are caught
        week_ago = (TODAY - timedelta(days=REFRESH_DAYS)).isoformat()
        stale = sorted((k for k in have if k not in todo and state["read"].get(k, "") < week_ago),
                       key=lambda k: state["read"].get(k, ""))
        todo += stale[:REFRESH_MAX]
    got = 0
    for k in todo:
        if out_of_time():
            break
        path = os.path.join(folder, "history", f"{k}.xml")
        stamp = fetch_file(f"{base}/{listed[k][1]}", path, f"{year} {k}", state["modified"].get(k), b"</HISTORY>")
        if stamp is None:
            continue
        state["stamps"][k] = listed[k][0]
        state["read"][k] = TODAY.isoformat()
        state["modified"][k] = stamp
        got += 1
        if got % 100 == 0:
            save(state, state_path)
    missing = [k for k in listed if not os.path.exists(os.path.join(folder, "history", f"{k}.xml"))]
    # A past year is finished once every bill has been read after it ended.
    if yr < YEAR and not missing and all(state["read"].get(k, "") >= f"{yr + 1}-01-01" for k in listed):
        state["finished"] = True
    save(state, state_path)
    kinds = Counter(re.match(r"[A-Z]+", k).group() for k in listed)
    print(f"{year}: {got} of {len(todo)} histories read; {len(listed)} listed ({', '.join(f'{n} {c}' for c, n in sorted(kinds.items()))})"
          + (f"; {len(missing)} never downloaded" if missing else "") + ("; finished" if state.get("finished") else ""),
          flush=True)


def veto_messages(year):
    """The governor's veto message each vetoed bill's history file links (<VETOMSG><VETO_OTHER>
    ../../../../documents/2026/html/veto/HB0895.htm: the letter as a web page), once each, into vetoes/<HB0895>.htm.
    Never marks the copy incomplete: what fails is read next run."""
    folder = os.path.join(DATA, str(year))
    hist = os.path.join(folder, "history")
    if not os.path.isdir(hist):
        return
    todo = []
    for name in sorted(os.listdir(hist)):
        if not name.endswith(".xml"):
            continue
        m = re.search(r"<VETO_OTHER>\s*(?:\.\./)*(documents/\d{4}(?:\dE)?/html/veto/[A-Za-z0-9]+\.htm)\s*</VETO_OTHER>",
                      open(os.path.join(hist, name), encoding="utf-8", errors="replace").read())
        if m and not os.path.exists(os.path.join(folder, "vetoes", name[:-4] + ".htm")):
            todo.append((name[:-4], m.group(1)))
    got = 0
    for k, path in todo:
        if out_of_time():
            break
        body, _ = request(f"{SITE}/{path}", f"{year} {k} veto message")
        if body and b"VETO" in body.upper():
            os.makedirs(os.path.join(folder, "vetoes"), exist_ok=True)
            write(body, os.path.join(folder, "vetoes", f"{k}.htm"))
            got += 1
    if todo:
        print(f"{year}: {got} of {len(todo)} veto messages read", flush=True)


ROLLCALL_MAX = 900  # roll calls asked for per run, all years together (about 1.5 s each): a first copy of every year's takes several runs
ROLLCALL_RETRY = 7  # days before asking again for a roll call the server didn't have (404)


def roll_calls(year):
    """The floor roll calls each history file links (an action's <ACT_VOTE>, ../../../../2026/pdf/votes/house/0030003.pdf:
    one PDF per vote, posted the day of the vote; the name looks like the legislative day and a sequence number), read
    once each with pdftotext -layout into <year>/rollcalls.json: {"house/0030003": {"text": ..., "read": "2026-11-22"}},
    or {"missing": day} for one the server answered 404 (asked again after a week: the "Veto Referred To" line of HB 1653
    of 2026 links one that doesn't exist). A roll call isn't read again once it's there. Never marks the copy incomplete:
    what isn't read yet is read on later runs (at most ROLLCALL_MAX a run), the newest year first. Needs pdftotext."""
    folder = os.path.join(DATA, str(year))
    hist = os.path.join(folder, "history")
    pdftotext = shutil.which("pdftotext")
    if not os.path.isdir(hist) or not pdftotext:
        if os.path.isdir(hist) and not pdftotext:
            print(f"{year} roll calls: pdftotext isn't installed (poppler-utils); none read", flush=True)
        return
    path = os.path.join(folder, "rollcalls.json")
    have = load(path, {})
    links = set()
    for name in sorted(os.listdir(hist)):
        if name.endswith(".xml"):
            body = open(os.path.join(hist, name), encoding="latin-1").read()
            links.update(re.findall(rf"<ACT_VOTE>\s*(?:\.\./)*{year}/pdf/votes/((?:house|senate)/\d+)\.pdf\s*</ACT_VOTE>", body))
    retry = (TODAY - timedelta(days=ROLLCALL_RETRY)).isoformat()
    todo = sorted(k for k in links if k not in have or (have[k].get("missing") and have[k]["missing"] < retry))
    got = gone = 0
    for k in todo:
        if out_of_time() or STATS.get("rollcalls", 0) >= ROLLCALL_MAX:
            break
        STATS["rollcalls"] = STATS.get("rollcalls", 0) + 1
        before = FAILS["HTTP 404"]
        body, _ = request(f"{SITE}/{year}/pdf/votes/{k}.pdf", f"{year} roll call {k}", end=b"%%EOF")
        if body is None and FAILS["HTTP 404"] > before:
            have[k] = {"missing": TODAY.isoformat()}
            gone += 1
            continue
        if not body or body is NOT_MODIFIED or not body.startswith(b"%PDF"):
            continue
        with tempfile.TemporaryDirectory() as tmp:
            pdf = os.path.join(tmp, "v.pdf")
            write(body, pdf)
            r = subprocess.run([pdftotext, "-layout", "-enc", "UTF-8", pdf, "-"], capture_output=True)
        if r.returncode:
            continue
        txt = r.stdout.decode("utf-8", "replace")
        have[k] = {"text": txt.split("DISCLAIMER")[0].strip(), "read": TODAY.isoformat()}
        got += 1
        if got % 100 == 0:
            save(have, path)
    save(have, path)
    left = sum(1 for k in links if k not in have)
    print(f"{year} roll calls: {got} read, {gone} not on the server; {len(links)} linked, {left} still to read", flush=True)


def member_links(path):
    """A member list's links to members' files ("house/aguirre.xml"; not the Lieutenant Governor's website)."""
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError):
        return set()
    return {(e.text or "").strip() for e in root.iter()
            if e.tag.endswith("_LINK") and re.fullmatch(r"(house|senate)/[^/]+\.xml", (e.text or "").strip())}


def begun(year):
    """Whether a year's session has convened (the Tuesday after the first Monday of January)."""
    return TODAY >= date(year, 1, 2 + (0 - date(year, 1, 1).weekday()) % 7)


def never_downloaded(years):
    """What was never downloaded (a year's list, a listed bill's history, a member list or member): what keeps the
    marker. A failed request where a last copy exists doesn't count."""
    missing = []
    for year in years:
        if not begun(year):
            continue  # next year's session: its prefiled bills are read, but don't hold Mississippi back
        listed = measures(year)
        if listed is None:
            missing.append(f"{year}:list")
        elif any(not os.path.exists(os.path.join(DATA, str(year), "history", f"{k}.xml")) for k in listed):
            missing.append(f"{year}:bills")
    folder = os.path.join(DATA, "members")
    for index in ("hr_membs.xml", "ss_membs.xml"):
        links = member_links(os.path.join(folder, index))
        if not links or any(not os.path.exists(os.path.join(folder, link.lower())) for link in links):
            missing.append(f"members:{index[:2]}")
    return missing


def members():
    """The current members of both houses (read when older than a week)."""
    folder = os.path.join(DATA, "members")
    state_path = os.path.join(folder, "state.json")
    state = load(state_path, {"modified": {}})
    week_ago = (TODAY - timedelta(days=REFRESH_DAYS)).isoformat()
    if state.get("read", "") >= week_ago:
        return
    clean = True
    for index in ("hr_membs.xml", "ss_membs.xml"):
        os.makedirs(os.path.join(folder, "house" if index.startswith("h") else "senate"), exist_ok=True)
        path = os.path.join(folder, index)
        stamp = fetch_file(f"{SITE}/members/{index}", path, f"members {index}", state["modified"].get(index), b"</LEGISLATURE>")
        if stamp is None:
            clean = False
            if not os.path.exists(path):
                continue
        else:
            state["modified"][index] = stamp
        links = member_links(path)
        for link in sorted(links, key=str.lower):
            if out_of_time():
                return
            name = link.lower()
            target = os.path.join(folder, name)
            stamp = fetch_file(f"{SITE}/members/{link}", target, f"member {link}", state["modified"].get(name), b"</MEMBINFO>")
            if stamp is None:
                clean = False
            else:
                state["modified"][name] = stamp
        print(f"members {index}: {len(links)}", flush=True)
    # The Senate's own roster (kept up to date when the member files weren't: convert.py's FORMER and ADDED), as text
    # for contacts.py's comparison with the seats. Never holds the run back.
    try:
        pdf = os.path.join(folder, "s_roster.pdf")
        stamp = fetch_file(f"{SITE}/members/s_roster.pdf", pdf, "Senate roster", state["modified"].get("s_roster.pdf"), None)
        if stamp is not None and shutil.which("pdftotext") and os.path.exists(pdf):
            state["modified"]["s_roster.pdf"] = stamp
            r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", pdf, os.path.join(folder, "s_roster.txt")], capture_output=True)
            if r.returncode:
                print("Senate roster: pdftotext failed", flush=True)
    except Exception as e:
        print(f"Senate roster: not read ({type(e).__name__}: {e})", flush=True)
    if clean:
        state["read"] = TODAY.isoformat()
    save(state, state_path)


def main():
    global CONTEXT
    os.makedirs(DATA, exist_ok=True)
    # A run cut off by its time limit leaves this, so a partial copy isn't published (cleared after a clean run).
    if not ONLY:
        open(MARKER, "w").write("running\n")
    CONTEXT = ca_bundle()
    # The shared window (states/window.py), the current year first, and next year's prefiled bills from November.
    years = [ONLY] if ONLY else W.years()[::-1] + ([YEAR + 1] if TODAY.month >= 11 else [])
    try:
        if not ONLY:
            members()
        for year in years:  # the current year first
            if out_of_time():
                break
            session(year)
        # Special sessions (2026-12-10, the owner), each in its own folder.
        extra = [c for year in years if year <= YEAR for c in specials(year)]
        for code in extra:
            if not out_of_time():
                session(code)
        for year in [*extra, *years]:
            if not out_of_time():
                veto_messages(year)
        for year in [*extra, *years]:
            if not out_of_time():
                roll_calls(year)
        if not ONLY and not out_of_time():
            agendas(YEAR)
            house_schedule(YEAR)
    except Refused as e:
        print(f"Stopped: the server refused a request ({e})", flush=True)
    missing = never_downloaded(years)
    print(f"run: {STATS['requests']} requests ({STATS['unchanged']} unchanged), {round((time.time() - START) / 60)} min"
          + ("; stopped at the time limit" if out_of_time() else "")
          + (f"; request failures {dict(FAILS)}" if FAILS else "; no request failures")
          + (f"; never downloaded: {' '.join(missing)}" if missing else ""), flush=True)
    if ONLY:
        return
    # A year the window added back (2023) marks only itself (states/window.py).
    missing = W.settle(DATA, missing, years)
    if missing:
        open(MARKER, "w").write(" ".join(missing) + "\n")
    elif os.path.exists(MARKER):
        os.remove(MARKER)


if __name__ == "__main__":
    main()

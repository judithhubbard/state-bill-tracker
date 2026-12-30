#!/usr/bin/env python3
"""Download Maryland's bills and members from the General Assembly's website (https://mgaleg.maryland.gov/; no
robots.txt; see the state-survey-2026-10-31 memory).

- Each regular session's bill list (/<year>RS/misc/billsmasterlist/legislation.json: every bill's sponsors, synopsis,
  committees, the dates and results of each reading in each house, the chapter number and the status) into
  data/md/legislation_<year>RS.json. A finished session's (after its governor's last vetoes, by June) is read once.
- Special sessions' bill lists (/2026S1/misc/billsmasterlist/legislation.json, "[]" for one with no bills), into
  data/md/legislation_2026S1.json (`specials()`).
- The governor's actions and the veto overrides, which the bill list lacks: each bill the General Assembly passed, its
  page (/mgawebsite/Legislation/Details/<bill>?ys=<year>RS), whose history has the day the governor signed or vetoed it
  ("Post Passage") and any override, often months later in another session ("Overridden (111-23)", "Became law per
  Maryland Constitution, Chapter 3 of 2025 Special Session"; the bill list still says "Vetoed"). Into
  data/md/governor_<year>.json; a decided bill's page is read once, a vetoed one weekly while it can be overridden, an
  undecided one daily; at most GOV_MINUTES of a run, the rest on later runs.
- The governor's veto letters (/<year>RS/veto_letters/sb0448.pdf, linked from each vetoed bill's page; text PDFs),
  each once, as text (pdftotext -layout) into data/md/vetoes/<year>/<SB448>.txt (`veto_letters()`).
- The members: each house's member list (every run) and each member's page (district, county, party, committees, Annapolis
  phone, email; once a day, and at once for a new member), into data/md/members.json; then states/md/contacts.py.
- The floor roll calls (`roll_calls()`, last, in what's left of the run): each house's numbered vote PDFs
  (/<year>RS/votes/senate/0234.pdf, /votes/house/), each once, as text, into data/md/votes/<year>/<house>.json.
- The committee votes (`committee_votes()`, after them): each committee's voting record on each bill it reported
  (/<year>RS/votes_comm/hb0141_app.pdf), each once, as text, into data/md/votes/<year>/committee.json.
Usage: python3 states/md/fetch.py [--votes YEAR | --committee YEAR]   (only that year's roll calls or committee votes,
for testing)
"""
import html, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W

SITE = "https://mgaleg.maryland.gov"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "md"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
TODAY = date.today()
INCOMPLETE = []
START = time.time()
GOV_MINUTES = float(os.environ.get("MD_GOV_MINUTES", 11))  # of the state's 20-minute run; the members' pages take about 2, once a day


def get(url):
    for attempt in range(3):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=180) as r:
                return r.read().decode("utf-8", "replace")
        except Exception:
            time.sleep(10 * (attempt + 1))
    return None


def get_bytes(url):
    """A file's bytes, or None (a 404 at once)."""
    for attempt in range(3):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=180) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(10 * (attempt + 1))
        except Exception:
            time.sleep(10 * (attempt + 1))
    return None


def get_once(url):
    """A page, or None on any error, without retrying (a guessed floor agenda that isn't posted answers 500)."""
    time.sleep(1)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            return r.read().decode("utf-8", "replace")
    except Exception:
        return None


def veto_letters(y):
    """The governor's letter on each bill of year y's session that governor_<y>.json shows vetoed, once each."""
    if not shutil.which("pdftotext"):
        return
    try:
        have = json.load(open(os.path.join(DATA, f"governor_{y}.json")))
    except (OSError, ValueError):
        return
    folder = os.path.join(DATA, "vetoes", str(y))
    todo = [n for n, g in sorted(have.items()) if any(re.search(r"Vetoed by the Governor", l[2]) for l in g.get("lines") or [])
            and not os.path.exists(os.path.join(folder, f"{n}.txt"))]
    got = 0
    for n in todo:
        m = re.match(r"([A-Z]+)(\d+)$", n)
        pdf = get_bytes(f"{SITE}/{y}RS/veto_letters/{m.group(1).lower()}{int(m.group(2)):04d}.pdf")
        if not pdf or pdf[:5] != b"%PDF-":
            continue
        try:
            t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"], input=pdf, capture_output=True,
                               timeout=60).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            continue
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"{n}.txt"), "w", encoding="utf-8") as f:
            f.write(t)  # (empty for a scan: not asked for again)
        got += 1
    if todo:
        print(f"{y}: veto letters: {got} of {len(todo)} read now")


def plain(s):
    s = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", s)
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " | ", s)))
    return re.sub(r"(?:\|\s*)+", "| ", t)


def member(code, house):
    page = get(f"{SITE}/mgawebsite/Members/Details/{code}")
    if not page:
        return None
    t = plain(page)
    m = re.search(r"\| (Delegate|Senator) ([^|]+?) \| Main \| Legislation", t)
    if not m:
        return None
    field = lambda name: (re.search(rf"\| {name} \| ([^|]+?) \|", t) or [None, ""])[1].strip()
    comms = re.search(r"\| Committee Assignment\(s\) \| (.+?) \| Annapolis Info", t)
    phone = re.search(r"Annapolis Info .*?Phone (\d{3}-\d{3}-\d{4})", t)
    email = next((e for e in re.findall(r"mailto:([\w.+-]+@(?:senate|house)\.maryland\.gov)", page) if ".Ind@" not in e), None)
    # (The member's portrait: <img class="rounded details-page-image-padding" src="/2027RS/images/attar02.jpg">, 2026-12-30.)
    pic = re.search(r'<img class="rounded[^"]*" src="(/\d{4}RS/images/[^"]+\.(?:jpg|jpeg|png))"', page, re.I)
    return {"code": code, "house": house, "name": m.group(2).strip(), "district": field("District"), "county": field("County"),
            "party": field("Party"), "committees": [c.strip() for c in comms.group(1).split("|")] if comms else [],
            "phone": phone.group(1) if phone else "", "email": email,
            "url": f"{SITE}/mgawebsite/Members/Details/{code}", "image": SITE + pic.group(1) if pic else None}


def members():
    """Each house's member list is read every run; a member's own page at most once a day (the day each was last read is
    in members_read.json), and at once for a member the list names for the first time (a new member, or one who changed
    house)."""
    path, stamps_path = os.path.join(DATA, "members.json"), os.path.join(DATA, "members_read.json")
    old = {(m["house"], m["code"]): m for m in (json.load(open(path)) if os.path.exists(path) else [])}
    read = json.load(open(stamps_path)) if os.path.exists(stamps_path) else {}
    out, stamps, fetched = [], {}, 0
    for house, where in (("S", "senate"), ("H", "house")):
        page = get(f"{SITE}/mgawebsite/Members/Index/{where}") or ""
        for code in sorted(set(re.findall(r"/mgawebsite/Members/Details/([\w-]+)", page))):
            key = f"{house}:{code}"
            m = old.get((house, code)) if read.get(key) == TODAY.isoformat() else None
            if not m:
                m, fetched = member(code, house) or old.get((house, code)), fetched + 1  # (a page that fails: the last copy, read again next run)
            if m:
                out.append(m)
                stamps[key] = read.get(key) if m is old.get((house, code)) else TODAY.isoformat()
    if len(out) < 180:
        print(f"members: only {len(out)}; kept the last copy")
        if not os.path.exists(path):  # only a list never read holds the state off
            INCOMPLETE.append("members")
        return
    if out != list(old.values()):
        json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    json.dump(stamps, open(stamps_path, "w"), indent=0, sort_keys=True)
    print(f"members: {len(out)} ({fetched} member pages read; the others were read earlier today)")


def history(page):
    """A bill page's history table: [[chamber, calendar date (ISO), action]] for the governor's actions and everything
    from the first of them on (overrides), and the page's status."""
    rows, out, after = [], [], False
    for tr in re.findall(r"(?s)<tr>(.*?)</tr>", page):
        tds = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", td))).strip() for td in re.findall(r"(?s)<td>(.*?)</td>", tr)]
        if len(tds) >= 4 and tds[3] and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", tds[1]):
            m, d, y = tds[1].split("/")
            rows.append([tds[0], f"{y}-{int(m):02d}-{int(d):02d}", tds[3]])
    for r in rows:
        after = after or r[0] == "Post Passage"
        if after or re.search(r"governor|veto|overrid|became law", r[2], re.I):
            out.append(r)
    st = re.search(r'(?s)<dt class="col-sm-2">Status</dt>\s*<dd class="col-sm-10">(.*?)</dd>', page)
    return out, re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", st.group(1)))).strip() if st else ""


def specials(y):
    """Year y's special sessions' bill lists (/2026S1/misc/billsmasterlist/legislation.json), each into
    data/md/legislation_2026S1.json: the last one known is read again for two months after its last step, and the next
    one asked for (404 until there is one) every run this year, once for a past year (specials.json). Returns their codes
    ("2026S1"). Never marks Maryland incomplete."""
    asked_path = os.path.join(DATA, "specials.json")
    try:
        asked = json.load(open(asked_path))
    except (OSError, ValueError):
        asked = {}
    out, this_year = [], y == TODAY.year or (y == TODAY.year - 1 and TODAY.month == 1)
    for k in range(1, 10):
        code = f"{y}S{k}"
        path = os.path.join(DATA, f"legislation_{code}.json")
        if os.path.exists(path):
            newest = newest_day(path)
            if not this_year or newest and newest < (TODAY - timedelta(days=60)).isoformat():
                out.append(code)
                continue
        elif asked.get(code) and not this_year:
            break
        code_, body = vote_pdf(f"{SITE}/{code}/misc/billsmasterlist/legislation.json")
        try:
            data = json.loads(body.decode("utf-8").strip() or "[]") if code_ == 200 else None  # (2025S1's is blank: no bills)
        except ValueError:
            data = None
        if isinstance(data, list):
            json.dump(data, open(path + ".tmp", "w"), ensure_ascii=False)
            os.replace(path + ".tmp", path)
            out.append(code)
            print(f"{code}: {len(data)} bills (special session)")
            continue
        if os.path.exists(path):
            out.append(code)
        elif code_ == 404:
            asked[code] = TODAY.isoformat()
            json.dump(asked, open(asked_path, "w"), indent=0, sort_keys=True)
        break
    return out


def newest_day(path):
    """The newest date in a bill list's dates of steps ("...Date...": "2026-08-04"), or ""."""
    return max((str(v)[:10] for b in json.load(open(path)) for k, v in b.items() if "Date" in k and v), default="")


def governor(y, bills, vetoes_only=False):
    """The governor's actions and overrides of the bills the General Assembly passed in year y's session (or special
    session "2026S1": its pages are under that code)."""
    path = os.path.join(DATA, f"governor_{y}.json")
    codes = (y,) if isinstance(y, str) else (f"{y}RS", f"{y}S1", f"{y}S2")
    y = int(str(y)[:4])
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    live = y >= TODAY.year - 1  # a veto can be overridden at the next session (or a special one before it)

    def due(b):
        n = b["BillNumber"]
        got = have.get(n)
        if not got:
            return 0
        lines = " ".join(l[2] for l in got["lines"])
        age = (TODAY - date.fromisoformat(got["read"])).days
        # Decided for good: signed, law without signature, or law over the veto (one house's override isn't enough).
        if re.search(r"Approved by the Governor|Enacted under|Became law|Assigned a chapter|Gubernatorial Veto Override", lines):
            return None
        if not live:
            return None
        if re.search(r"Vetoed by the Governor", lines):
            return 2 if age >= 7 else None
        return 1 if age >= 1 else None

    todo = []
    for b in bills:
        if not b.get("PassedByMGA") or b["BillNumber"][:2] not in ("HB", "SB"):
            continue
        if b.get("ConstitutionalAmendment") and not str(b.get("Status", "")).startswith("Approved"):
            continue  # goes to the voters, not the governor
        k = due(b)
        if k is not None:
            # Vetoes first (a vetoed bill's status may show a later motion instead, but it has no chapter, or an override's)
            vetoish = "veto" in str(b.get("Status")).lower() or not b.get("ChapterNumber")
            if vetoish or not vetoes_only:
                todo.append((k, not vetoish, b["BillNumber"]))
    todo.sort()
    done = 0
    for _, _, n in todo:
        if time.time() - START > GOV_MINUTES * 60:
            break
        # Bills of a special session held after the regular one are in its list too (HB 2101 of 2026, August 3), with
        # pages under the special session's code ("NotFound" under 2026RS).
        for code in codes:
            page = get(f"{SITE}/mgawebsite/Legislation/Details/{n.lower()}?ys={code}")
            if not page or "Legislation History" in page:
                break
        if not page or "Legislation History" not in page:
            continue
        lines, status = history(page)
        have[n] = {"read": TODAY.isoformat(), "status": status, "lines": lines}
        done += 1
        if done % 50 == 0:
            json.dump(have, open(path + ".tmp", "w"), ensure_ascii=False)
            os.replace(path + ".tmp", path)
    if done:
        json.dump(have, open(path + ".tmp", "w"), ensure_ascii=False)
        os.replace(path + ".tmp", path)
    if todo:
        print(f"{y}: governor's actions read for {done} bills; {len(todo) - done} left for later runs" if len(todo) > done else
              f"{y}: governor's actions read for {done} bills")


# The IT office's test bills' titles (convert.py's TEST_BILL).
TEST_BILL = re.compile(r"^ITO Test", re.I)


def parse_meetings(page, year=None):
    """The Meetings page (/mgawebsite/Meetings/Day/<MMDDYYYY><MMDDYYYY>?ys=2026rs) -> [(committee, "2026-02-17T13:00:00",
    [bill numbers], room, video)]. Each committee's banner (class "senate", "house" or "other") is followed by its meetings, each a
    hearsched-hearing-header ("Canceled" first when it is) with the day, "Education, Energy, and the Environment
    Committee - Bill Hearing" (or "- Voting Session"), "1:00 PM - West Miller Senate Building, ...", then its bills
    (links to /mgawebsite/Legislation/Details/SB0325; struck-through rows, class hearsched-strike, were removed) and a
    footer that may say "Withdrawn bills: HB46, HB 296, ...". Canceled meetings are left out. The room is the line after
    the time ("West Miller Senate Building, Room 3", without ", Annapolis, MD"); the video, the heading's "Stream Recording"
    link (/mgawebsite/Committees/Media/false?cmte=b%26t&clip=BAT_1_28_2026_meeting_1&ys=2026rs), or "". With a year,
    only that session's bills (each link's "ys=")."""
    out = []
    banners = re.split(r'<div class="hearsched-committee-banner (senate|house|other)\b[^"]*">', page)
    for i in range(1, len(banners) - 1, 2):
        kind, block = banners[i], banners[i + 1]
        # The banner's text: a committee's linked name, a subcommittee's "Pensions Subcommittee - (Budget and Taxation
        # Committee)", or (class "other") a county delegation ("Anne Arundel", "No. 4 - Baltimore County"), a caucus.
        name = re.split(r'<a class="popover-icon"|</div>', block, 1)[0]
        name = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", name))).strip()
        if not name:
            continue
        sub = re.match(r"(.+?) - \((.+?) Committee\)$", name)
        if sub:
            name = f"{sub.group(2)} {sub.group(1)}"  # "Budget and Taxation Pensions Subcommittee"
        name = re.sub(r" Committee$", "", name)
        if kind == "other":
            caucus = re.search(r"Caucus|Board|Commission|Committee|Council", name)
            name = f"Joint {name}" if caucus else f"Joint {name} Delegation"
        else:
            name = f"{'Senate' if kind == 'senate' else 'House'} {name}"
        for meet in block.split('<div class="hearsched-hearing-header">')[1:]:
            head = meet.split("hearsched-table", 1)[0]
            if re.search(r'<div class="font-weight-bold">\s*Cancel+ed\s*</div>', head):
                continue
            day = re.search(r"(?:Sunday|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday), (\w+ \d+, \d{4})", head)
            if not day:
                continue
            try:
                d = datetime.strptime(day.group(1), "%B %d, %Y").date()
            except ValueError:
                continue
            t = re.search(r">\s*(\d+):(\d\d) ([AP])M\b", head)
            hour = (int(t.group(1)) % 12 + (12 if t.group(3) == "P" else 0)) if t else 0
            stamp = f"{d.isoformat()}T{hour:02d}:{int(t.group(2)) if t else 0:02d}:00"
            gone = set()
            foot = re.search(r"Withdrawn bills:([^<]*)", meet)
            if foot:
                gone = {f"{a}{int(b)}" for a, b in re.findall(r"\b([HS][BJ])\s*0*(\d+)", foot.group(1))}
            bills = []
            # Each bill's link names its session ("?ys=2027rs": in December the schedule holds next year's prefiled
            # bills under this year's address), and the IT office's test bills ("ITO Testing for 2027 Legislative
            # Session Bill 7", heard at test meetings on 2026-12-10) are left out, as load() leaves them out of the list.
            for strike, a, b, ys, rest in re.findall(r'<div class="col-sm-2( hearsched-strike)?"><a href="/mgawebsite/Legislation/Details/([HS][BJ])0*(\d+)\?(?:[^"]*?\bys=(\d{4}))?[^"]*"(?=(.{0,600}))', meet, re.S):
                k = f"{a}{int(b)}"
                title = re.search(r'<div class="col-sm-7">([^<]*)', rest)
                if title and TEST_BILL.search(html.unescape(title.group(1)).strip()):
                    continue
                if year and ys and int(ys) != year:
                    continue
                if not strike and k not in gone and k not in bills:
                    bills.append(k)
            room = re.search(r">\s*\d+:\d\d [AP]M - ([^<]+?)\s*<", head)
            room = re.sub(r",\s*Annapolis,\s*MD$", "", html.unescape(room.group(1)).strip()) if room else ""
            media = re.search(r'aria-label="Stream Recording" href="(/mgawebsite/Committees/Media/[^"]+)"', head)
            out.append((name, stamp, bills, room, SITE + html.unescape(media.group(1)) if media else ""))
    return out


def agendas(year):
    """Bills on committee meetings (hearings and voting sessions) from yesterday to three weeks ahead, from the General
    Assembly's hearing schedule, one page for the whole range, into data/md/agendas_<year>.json: bill -> [["Senate
    Education, Energy, and the Environment", "2026-02-17T13:00:00", {"room": ..., "live": the meeting's video page}], ...].
    Past meetings' videos (yesterday's, in the range) are added to data/md/videos_<year>.json: bill -> [["2026-01-28",
    "Senate Budget and Taxation", "https://mgaleg.maryland.gov/mgawebsite/Committees/Media/false?..."], ...] (the bills'
    "Video" links: convert.videos()). A failure keeps the last files."""
    first, last = TODAY - timedelta(days=1), TODAY + timedelta(days=21)
    page = get(f"{SITE}/mgawebsite/Meetings/Day/{first:%m%d%Y}{last:%m%d%Y}?budget=show&cmte=allcommittees&updates=show&ys={year}rs")
    if not page or "hearsched" not in page:
        print(f"{year}: no hearing schedule; kept the last agendas")
        return
    # Next year's session's bills (prefiled, heard in December) go to its own files once its bill list is here.
    for y in (year, year + 1):
        if y == year or os.path.exists(os.path.join(DATA, f"legislation_{y}RS.json")):
            agendas_of(y, page, first, last)


def agendas_of(year, page, first, last):
    """agendas()'s files for one session, from the schedule page."""
    out, n = {}, 0
    vpath = os.path.join(DATA, f"videos_{year}.json")
    try:
        vids = json.load(open(vpath))
    except (OSError, ValueError):
        vids = {}
    # (A video of another session's meeting, filed here before 2026-12-11, is dropped: its link says "ys=2027rs".)
    other = re.compile(rf"[?&]ys=(?!{year})\d{{4}}", re.I)
    vids = {b: kept for b, es in vids.items() if (kept := [e for e in es if not other.search(e[2])])}
    for name, stamp, bills, room, media in parse_meetings(page, year):
        if not first.isoformat() <= stamp[:10] <= last.isoformat():
            continue
        n += 1
        extra = {k: v for k, v in (("room", room), ("live", media)) if v}
        for b in bills:
            if not any(e[:2] == [name, stamp] for e in out.setdefault(b, [])):
                out[b].append([name, stamp] + ([extra] if extra else []))
            if media and stamp[:10] < TODAY.isoformat() and [stamp[:10], name, media] not in vids.setdefault(b, []):
                vids[b].append([stamp[:10], name, media])
    json.dump(vids, open(vpath + ".tmp", "w"), ensure_ascii=False)
    os.replace(vpath + ".tmp", vpath)
    path = os.path.join(DATA, f"agendas_{year}.json")
    json.dump(out, open(path + ".tmp", "w"), ensure_ascii=False)
    os.replace(path + ".tmp", path)
    print(f"{year}: agendas: {len(out)} bills on {n} meetings")


# ---- Floor agendas (states/floorcal.py) ----------------------------------------------------------------------------
# Each house's agenda for a floor session ("Agenda for Proceedings No. 56", /mgawebsite/FloorActions/Agenda/senate-56-?
# ys=2026RS; a continued session "senate-17-A"): committee reports (second reading), Special Order Calendars, Third Reading
# Calendars (carried ones too), Laid Over calendars, concurrence and messages, each a table headed by its day and the bills
# linked to their pages. The current ones are linked from /FloorActions/Agenda/agendas; the next number after the highest
# on each house's index (/FloorActions/Index/senate, the proceedings held, with their calendar and legislative days) is
# tried too (an agenda not posted answers 500). Into data/md/floor_<year>.json.
FLOOR_EVERY = 2  # hours before an upcoming agenda is read again


def parse_floor(page):
    """An agenda page -> {"house", "no", "items": [[kind, day, [bills]]]}, or None. A table's day is its "Second/Third
    Reading Date" when it has one, else its first date; kind is its heading without the dates ("Special Order Calendar
    No. 62", "Senate Third Reading Calendar No. 76 (General Senate Bills)", "Finance Committee Report No. 54")."""
    t = re.sub(r"<script.*?</script>", "", page, flags=re.S)
    head = re.search(r'agenda-header[^>]*>\s*(Senate|House)\s+Agenda for Proceedings No\.\s*(\d+)', t)
    if not head:
        return None
    items = []
    for p in re.split(r'<th colspan="4">', t)[1:]:
        if "</th>" not in p:
            continue
        th, body = p.split("</th>", 1)
        th = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", th))).strip()
        m = (re.search(r"(?:Second|Third) Reading Date: (\w+ \d{1,2}, \d{4})", th) or re.search(r"(\w+ \d{1,2}, \d{4})", th))
        if not m:
            continue
        try:
            day = datetime.strptime(m.group(1), "%B %d, %Y").date().isoformat()
        except ValueError:
            continue
        kind = re.sub(r"(?:Distribution|Second Reading|Third Reading) Date: \w+ \d{1,2}, \d{4}|\w+ \d{1,2}, \d{4}|\d+\w\w Day of Session", "", th)
        bills = []
        pieces = re.split(r'/Legislation/Details/([hsHS][bjBJ])0*(\d+)\?', body)
        for i in range(1, len(pieces) - 2, 3):
            k = f"{pieces[i].upper()}{int(pieces[i + 1])}"
            after = re.sub(r"<[^>]+>", " ", pieces[i + 2])[:300]
            # A committee report's unfavorable reports and bills withdrawn by their sponsors get no vote on the bill.
            if re.search(r"\bUnfavorable\b", after) or "WITHDRAWN" in pieces[i - 1][-400:]:
                continue
            if k not in bills:
                bills.append(k)
        items.append([re.sub(r"\s+", " ", kind).strip(), day, bills])
    return {"house": head.group(1), "no": int(head.group(2)), "items": items}


def floor_agendas(year):
    """The agendas posted for coming floor sessions (see above), each read again after FLOOR_EVERY hours while its day
    hasn't passed, into data/md/floor_<year>.json {"senate-57-": {"house", "no", "day", "read", "items"}}; agendas whose
    day has passed are dropped. The indexes and the guessed next numbers only January to April (the regular session); the
    agendas page every run. A failure keeps the last file."""
    path = os.path.join(DATA, f"floor_{year}.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    today = TODAY.isoformat()
    have = {k: v for k, v in have.items() if (v.get("day") or "") >= today}
    ys = f"{year}RS"
    names = []
    page = get(f"{SITE}/mgawebsite/FloorActions/Agenda/agendas")
    for name in re.findall(r"/FloorActions/Agenda/((?:senate|house)-\d+-[A-Z]?)\?ys=" + ys, page or "", re.I):
        if name.lower() not in names:
            names.append(name.lower())
    if 1 <= TODAY.month <= 4:
        for house in ("senate", "house"):
            index = get(f"{SITE}/mgawebsite/FloorActions/Index/{house}?ys={ys}") or ""
            held = [int(n) for n in re.findall(rf"/FloorActions/Media/{house}-(\d+)-[A-Z]?\?year={ys}", index)]
            nxt = f"{house}-{max(held) + 1 if held else 1}-"
            if nxt not in names:
                names.append(nxt)
    n = 0
    now = time.time()
    for name in names:
        old = have.get(name)
        if old and now - old.get("read", 0) < FLOOR_EVERY * 3600:
            continue
        body = get_once(f"{SITE}/mgawebsite/FloorActions/Agenda/{name}?ys={ys}")  # an agenda not posted answers 500
        got = parse_floor(body) if body else None
        if not got or not got["items"]:
            continue
        got["day"] = max(i[1] for i in got["items"])
        got["read"] = int(now)
        if got["day"] >= today:
            have[name] = got
            n += 1
    json.dump(have, open(path + ".tmp", "w"), ensure_ascii=False)
    os.replace(path + ".tmp", path)
    print(f"{year}: floor agendas: {n} read, {len(have)} kept ({len(names)} looked for)")


# ---- Floor roll calls ----------------------------------------------------------------------------------------------
# Each house numbers its recorded votes through a session (SEQ NO. 1, 2, ...) and posts each as a PDF the minute it's
# taken: /<year>RS/votes/senate/0234.pdf, /<year>RS/votes/house/0234.pdf (no robots.txt). The numbers have gaps (2026's
# Senate has no 1-7) and end at about 1,300 (Senate) and 1,750 (House) a year. Each PDF (150-300 KB) is read once, as text
# (pdftotext -layout, about 3 KB), into data/md/votes/<year>/<house>.json {"234": text}; the numbers that answered 404 and
# how far the walk got are in data/md/votes/<year>/state.json.
VOTE_MINUTES = float(os.environ.get("MD_VOTE_MINUTES", 15))  # of a run, after everything else
VOTE_GAP = 30  # numbers missing in a row that end a session's walk (the first time)
SPECIAL_NOW = set()  # years whose special session met in the last month (main())
VOTE_RECHECK = 7  # days before a missing number below the highest is asked again (this year's session only)


def vote_pdf(url):
    """(status, bytes): 200 with the file, 404, or 0 after three failures."""
    for attempt in range(3):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
                return 200, r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return 404, None
            time.sleep(10 * (attempt + 1))
        except Exception:
            time.sleep(10 * (attempt + 1))
    return 0, None


def roll_calls(y, deadline):
    """Year y's floor roll calls in each house, walking the sequence numbers from 1 (or where the last run stopped) until
    VOTE_GAP numbers in a row are missing; while this year's session can still vote (through June), each run then asks the
    next few numbers again, and numbers missing below the highest once a week. Never marks Maryland incomplete."""
    if not shutil.which("pdftotext"):
        return
    folder = os.path.join(DATA, "votes", str(y))
    os.makedirs(folder, exist_ok=True)
    spath = os.path.join(folder, "state.json")
    try:
        state = json.load(open(spath))
    except (OSError, ValueError):
        state = {}
    live = (y == TODAY.year and TODAY.month <= 6) or y in SPECIAL_NOW
    for house in ("senate", "house"):
        st = state.setdefault(house, {"next": 1, "high": 0, "missing": {}, "ended": False})
        tpath = os.path.join(folder, f"{house}.json")
        try:
            texts = json.load(open(tpath))
        except (OSError, ValueError):
            texts = {}
        if st["ended"] and not live:
            continue
        got = 0

        def one(n):
            nonlocal got
            code, pdf = vote_pdf(f"{SITE}/{y}RS/votes/{house}/{n:04d}.pdf")
            if code == 200 and pdf and pdf[:5] == b"%PDF-":
                try:
                    t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"], input=pdf, capture_output=True,
                                       timeout=60).stdout.decode("utf-8", "replace")
                except (OSError, subprocess.SubprocessError):
                    return 0
                texts[str(n)] = t
                st["missing"].pop(str(n), None)
                st["high"] = max(st["high"], n)
                got += 1
                if got % 100 == 0:
                    save()
                return 200
            if code == 404:
                st["missing"][str(n)] = TODAY.isoformat()
            return code

        def save():
            json.dump(texts, open(tpath + ".tmp", "w"), ensure_ascii=False)
            os.replace(tpath + ".tmp", tpath)
            json.dump(state, open(spath + ".tmp", "w"), indent=0, sort_keys=True)
            os.replace(spath + ".tmp", spath)

        # Numbers missing below the highest, asked again once a week while the session can still post them.
        if live:
            week = (TODAY - timedelta(days=VOTE_RECHECK)).isoformat()
            for k in sorted((k for k, d in st["missing"].items() if int(k) < st["high"] and d < week), key=int)[:50]:
                if time.time() > deadline:
                    break
                one(int(k))
        # The walk: from the next number until VOTE_GAP in a row are missing (3 once the walk has ended once).
        gap, n, stop = 0, st["next"] if not st["ended"] else st["high"] + 1, VOTE_GAP if not st["ended"] else 3
        while gap < stop and time.time() <= deadline:
            code = one(n)
            if code == 0:
                break  # failing: try again next run
            gap = 0 if code == 200 else gap + 1
            n += 1
            if not st["ended"]:
                st["next"] = n
        if gap >= stop:
            st["ended"] = True
            st["next"] = st["high"] + 1
        save()
        print(f"{y} {house} roll calls: {got} read now, {len(texts)} in all, highest {st['high']}"
              + ("" if st["ended"] else "; more on later runs"))


# ---- Committee votes -----------------------------------------------------------------------------------------------
# Each standing committee's voting record on a bill is a one-page PDF, linked from the bill's page and named for the bill
# and the committee: /<year>RS/votes_comm/sb0448_b&t.pdf, /votes_comm/hb0141_app.pdf (no robots.txt). A checkmark grid:
# the committee, the bill, "Vote Date: 2/25/2026", "Final Action: FAV" (FWA, UNF, WDR), each member's mark under Yea,
# Nay, Abstain, Excused or Absent, and a Totals line. A joint referral's second committee has its own. The names are
# predictable, so the bill pages aren't read: each committee the bill list shows reporting a bill (favorably or not) is
# asked once (a bill withdrawn by its sponsor has a record too, of the withdrawal: not asked). Each PDF (25-60 KB) is
# kept as text (pdftotext -layout, about 3 KB) in data/md/votes/<year>/committee.json {"HB141_app": text}; the ones
# that answered 404 are in committee_state.json, asked again weekly while this year's session can still post them.
COMM_MINUTES = float(os.environ.get("MD_COMM_MINUTES", 10))
# Each committee's file name, as the bill pages link them (checked 2026-11-22 on 2023-26 pages). The Senate's Rules and
# Executive Nominations committees post none (SB 844 of 2026: "Favorable Report by Rules", no record linked).
COMM_ABBR = {
    ("S", "Budget and Taxation"): "b&t", ("S", "Education, Energy, and the Environment"): "eee", ("S", "Finance"): "fin",
    ("S", "Judicial Proceedings"): "jpr", ("H", "Appropriations"): "app", ("H", "Economic Matters"): "ecm",
    ("H", "Environment and Transportation"): "ent", ("H", "Health and Government Operations"): "hgo",
    ("H", "Health"): "hlt", ("H", "Government, Labor, and Elections"): "gvc", ("H", "Judiciary"): "jud",
    ("H", "Rules and Executive Nominations"): "hru", ("H", "Ways and Means"): "w&m",
}


def committee_keys(bills):
    """The committee records to ask for: "HB141_app" for each committee the bill list shows reporting the bill
    (favorable, with amendments, or unfavorable), primary and secondary, in each house."""
    out = []
    for b in bills:
        n = b.get("BillNumber", "")
        if n[:2] not in ("HB", "SB"):
            continue
        origin = n[0]
        for side, o, h in (("HouseOfOrigin", "Origin", origin), ("OppositeHouse", "Opposite", "S" if origin == "H" else "H")):
            rep = str(b.get(f"ReportAction{side}") or "").strip()
            if not (rep.startswith("Favorable") or rep == "Unfavorable"):
                continue
            for which in ("Primary", "Secondary"):
                abbr = COMM_ABBR.get((h, str(b.get(f"Committee{which}{o}") or "").strip()))
                if abbr:
                    out.append(f"{n[:2]}{int(n[2:])}_{abbr}")
    return list(dict.fromkeys(out))


def committee_votes(y, bills, deadline):
    """Year y's committee voting records, each once (a 404 again weekly while this year's session can post it). Never
    marks Maryland incomplete; committee_state.json's "complete" says every record wanted has been asked once."""
    if not shutil.which("pdftotext"):
        return
    folder = os.path.join(DATA, "votes", str(y))
    os.makedirs(folder, exist_ok=True)
    tpath, spath = os.path.join(folder, "committee.json"), os.path.join(folder, "committee_state.json")
    try:
        texts = json.load(open(tpath))
    except (OSError, ValueError):
        texts = {}
    try:
        state = json.load(open(spath))
    except (OSError, ValueError):
        state = {}
    missing = state.setdefault("missing", {})
    live = y == TODAY.year and TODAY.month <= 6
    week = (TODAY - timedelta(days=7)).isoformat()
    want = committee_keys(bills)
    todo = [k for k in want if k not in texts and (k not in missing or (live and missing[k] < week))]
    got = failed = 0

    def save():
        json.dump(texts, open(tpath + ".tmp", "w"), ensure_ascii=False)
        os.replace(tpath + ".tmp", tpath)
        json.dump(state, open(spath + ".tmp", "w"), indent=0, sort_keys=True)
        os.replace(spath + ".tmp", spath)

    asked = 0
    for k in todo:
        if time.time() > deadline or failed >= 5:
            break
        bill, abbr = k.split("_", 1)
        m = re.match(r"([A-Z]+)(\d+)$", bill)
        code, pdf = vote_pdf(f"{SITE}/{y}RS/votes_comm/{m.group(1).lower()}{int(m.group(2)):04d}_{abbr}.pdf")
        asked += 1
        if code == 200 and pdf and pdf[:5] == b"%PDF-":
            try:
                t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"], input=pdf, capture_output=True,
                                   timeout=60).stdout.decode("utf-8", "replace")
            except (OSError, subprocess.SubprocessError):
                continue
            texts[k] = t
            missing.pop(k, None)
            got, failed = got + 1, 0
            if got % 100 == 0:
                save()
        elif code == 404 or code == 200:  # (a page that isn't a PDF: as missing)
            missing[k] = TODAY.isoformat()
            failed = 0
        else:
            failed += 1  # failing: the rest next run
    left = sum(1 for k in want if k not in texts and k not in missing)
    was = state.get("complete")
    state["complete"] = bool(was or left == 0)
    if asked or state["complete"] != was:
        save()
    if todo:
        print(f"{y} committee votes: {got} read now, {len(texts)} in all, {len(missing)} not posted"
              + (f"; {left} left for later runs" if left else ""))


def sessions():
    """The years of the shared window (states/window.py: this year and the four before, not before 2023), the current
    one first; a year's session from the second Wednesday of January. Each is one file, so a year the window adds back
    is either there or not, and never holds the state off the site. From November, next year's session first of all:
    its bill list is there from the autumn, empty ("[]") until bills are prefiled, and is saved once it lists one."""
    return W.years(ahead=1 if TODAY.month >= 11 else 0)[::-1]


def main():
    os.makedirs(DATA, exist_ok=True)
    if sys.argv[1:2] == ["--votes"]:
        roll_calls(int(sys.argv[2]), time.time() + VOTE_MINUTES * 60)
        return
    if sys.argv[1:2] == ["--committee"]:
        y = int(sys.argv[2])
        committee_votes(y, json.load(open(os.path.join(DATA, f"legislation_{y}RS.json"))), time.time() + COMM_MINUTES * 60)
        return
    for y in sessions():
        path = os.path.join(DATA, f"legislation_{y}RS.json")
        # A session's file changes until the governor's last vetoes (late May); after June it's final.
        if os.path.exists(path) and (y < TODAY.year - 1 or (y < TODAY.year and TODAY.month > 6)):
            continue
        body = get(f"{SITE}/{y}RS/misc/billsmasterlist/legislation.json")
        try:
            data = json.loads(body) if body else None
        except ValueError:
            data = None
        if y > TODAY.year and not os.path.exists(path) and not (
                isinstance(data, list) and any(str(b.get("BillNumber", ""))[:2] in ("HB", "SB") and not re.match(r"ITO Test", str(b.get("Title") or ""), re.I)
                                               for b in data if isinstance(b, dict))):
            # (Not the IT office's test records, "ITO Testing for 2027 Legislative Session Bill 1": convert.py's TEST_BILL.)
            print(f"{y}: no bills prefiled yet")  # no file (so no empty session shows) until one is listed
        elif data:
            json.dump(data, open(path + ".tmp", "w"), ensure_ascii=False)
            os.replace(path + ".tmp", path)
            print(f"{y}: {len(data)} bills")
        elif y < TODAY.year or TODAY.month > 1:
            print(f"{y}: no bill list; kept the last copy")
    extra = {}
    for y in sessions():
        try:
            extra[y] = specials(y) if y <= TODAY.year else []
            # (A special session's roll calls continue the year's numbers: the walk goes on while one is recent.)
            if any(newest_day(os.path.join(DATA, f"legislation_{c}.json")) >= (TODAY - timedelta(days=30)).isoformat() for c in extra[y]):
                SPECIAL_NOW.add(y)
        except Exception as e:  # noqa: BLE001  (never breaks the run)
            print(f"{y}: special sessions failed ({type(e).__name__}: {e}); kept what's here")
    try:
        agendas(TODAY.year)
    except Exception as e:  # agendas never break the run
        print(f"agendas failed ({type(e).__name__}); kept the last file")
    try:
        floor_agendas(TODAY.year)
    except Exception as e:  # never breaks the run
        print(f"floor agendas failed ({type(e).__name__}); kept the last file")
    # Every year's vetoes first (overrides), then the rest.
    for only in (True, False):
        for y in sessions():
            path = os.path.join(DATA, f"legislation_{y}RS.json")
            if os.path.exists(path):
                governor(y, json.load(open(path)), only)
            for code in extra.get(y, ()):
                try:  # (a special session's never hold the run back)
                    governor(code, json.load(open(os.path.join(DATA, f"legislation_{code}.json"))), only)
                except Exception as e:  # noqa: BLE001
                    print(f"{code}: governor's actions failed ({type(e).__name__}: {e})")
    for y in sessions():
        try:  # never holds the run back
            veto_letters(y)
        except Exception as e:  # noqa: BLE001
            print(f"{y}: veto letters failed ({type(e).__name__}: {e})")
    members()
    sys.path.insert(0, os.path.normpath(os.path.join(DATA, "..", "..")))
    from states.md import contacts
    try:
        contacts.main(contacts.P.session_of(TODAY.year))
    except SystemExit as e:
        print(e)
    # The Department of Legislative Services' fiscal and policy notes (states/md/fiscal.py): each bill's note, a few
    # minutes a run, 2 s apart, this year's first; never holds the run back.
    try:
        from states.md import fiscal
        fiscal.main(sessions(), time.time() + 60 * float(os.environ.get("MD_FISCAL_MINUTES") or (20 if os.environ.get("BRANCH_RUN") else 6)))
    except Exception as e:  # noqa: BLE001
        print(f"fiscal notes failed ({type(e).__name__}: {e})")
    # The floor roll calls last, in what's left of the run (FETCH_MINUTES, set by the workflow, less 3 minutes for saving
    # the cache), at most VOTE_MINUTES: this year's first, then the others.
    limit = float(os.environ.get("FETCH_MINUTES") or 0) * 60
    deadline = min(time.time() + VOTE_MINUTES * 60, START + limit - 180 if limit else float("inf"))
    for y in sessions():
        if y > TODAY.year or time.time() > deadline:
            continue
        try:  # never holds the run back
            roll_calls(y, deadline)
        except Exception as e:  # noqa: BLE001
            print(f"{y}: roll calls failed ({type(e).__name__}: {e})")
    # Then the committee votes, in what's left (at most COMM_MINUTES): this year's first.
    deadline = min(time.time() + COMM_MINUTES * 60, START + limit - 180 if limit else float("inf"))
    for y in sessions():
        path = os.path.join(DATA, f"legislation_{y}RS.json")
        if y > TODAY.year or time.time() > deadline or not os.path.exists(path):
            continue
        try:  # never holds the run back
            committee_votes(y, json.load(open(path)), deadline)
        except Exception as e:  # noqa: BLE001
            print(f"{y}: committee votes failed ({type(e).__name__}: {e})")
    marker = os.path.join(DATA, "incomplete")
    if INCOMPLETE:
        open(marker, "w").write(" ".join(INCOMPLETE) + "\n")
    elif os.path.exists(marker):
        os.remove(marker)


if __name__ == "__main__":
    main()

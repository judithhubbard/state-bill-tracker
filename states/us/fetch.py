#!/usr/bin/env python3
"""Download Congress's bills, roll calls and members (no keys; see each site's notes below) into data/us/.

Bills: the Government Publishing Office's bulk data, BILLSTATUS (https://www.govinfo.gov/bulkdata/BILLSTATUS/), one XML
file per bill with everything congress.gov shows: titles, sponsor and cosponsors (bioguide ids), committees and their
activities, every action (the House's and the Senate's floor and committee lines, plus the Library of Congress's
summary lines with numeric codes: 8000 passed the House, 17000 passed the Senate, 28000 presented to the President,
36000 became law, 31000 vetoed ...), recorded votes on each action (roll number and the clerk's or Senate's XML
address), related bills, laws ("Public Law 118-50"), the policy area and subjects, and the Congressional Research
Service's summaries of each version. govinfo.gov's robots.txt bars only its site machinery (/core/, /admin/, /search/
...), not /bulkdata/, and lists the bulk data's sitemaps itself (checked 2026-11-16).
- Each Congress's bills of each kind come as one zip (BILLSTATUS-118-hr.zip, about 35 MB for the House's bills), kept as
  data/us/<congress>/BILLSTATUS-<congress>-<type>.zip, for hr, s, hjres and sjres (House and Senate bills and joint
  resolutions; simple and concurrent resolutions aren't downloaded: they don't make law).
- The zips are rebuilt every few days. Files changed since are found in the sitemap (sitemap/bulkdata/BILLSTATUS/
  119hr/sitemap.xml: each file's address and lastmod) and read one by one into data/us/<congress>/updates/, which the
  converter prefers to the zip's copy. A zip is downloaded again when the server's copy is a week newer than ours (the
  current Congress's), or a month newer (an earlier one's); updates older than the new zip are then removed.

Roll calls: each bill's own recorded floor votes (passage, suspension of the rules, agreeing to the other house's
amendment, conference reports, veto overrides, and the Senate's cloture votes on the bill; not amendments, motions to
recommit or procedural votes: convert.own_vote() decides), member by member, from the House Clerk
(clerk.house.gov/evs/<year>/roll<NNN>.xml) and the Senate (www.senate.gov/legislative/LIS/roll_call_votes/vote<congress>
<session>/vote_<congress>_<session>_<NNNNN>.xml), at the addresses the BILLSTATUS actions give. Neither site has a
robots.txt (clerk.house.gov answers 404; senate.gov redirects to its "file not found" page; checked 2026-11-16). One
request a second; each roll call is read once, into data/us/<congress>/votes/house_<year>_<roll>.xml or
senate_<session>_<roll>.xml. The first copy (about 2,500 roll calls for three Congresses) takes about 45 minutes, and a
run reads at most --votes-minutes (default 40) of them: the rest fill in on later runs and never hold the site back.

Members and committees: the public-domain congress-legislators data (https://unitedstates.github.io/
congress-legislators/; GitHub Pages, no robots.txt): legislators-current.json and committees-current.json and
committee-membership-current.json daily, legislators-historical.json (13 MB: every member since 1789) weekly, into
data/us/members/. contacts.py builds each Congress's contacts from them.

Senate committee reports: each S. Rept. on a bill, from GovInfo, for the roll call on reporting it
(`committee_reports()`, read by convert.py's report_votes()).

The houses' versions of a bill both passed in different versions (states/us/differ.py, 2026-12-05): the engrossed bill
and the engrossed amendments from GovInfo (`differ_texts()`), each once, a second apart, at most 3 minutes a run.

Veto messages: the House documents the President's messages are printed as, from GovInfo (`vetoes()`; a Senate bill's
message is printed only in the Congressional Record, not read).

data/us/incomplete lists what was never downloaded (a Congress's zip, the members); it is removed when nothing is
missing. A list that fails where a last copy exists keeps that copy.
Usage: python3 states/us/fetch.py [--votes-minutes N] [congress ...]   (default: the 117th to the current one)
"""
import glob, json, os, re, sys, time, urllib.error, urllib.request, xml.etree.ElementTree as ET, zipfile
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states.us import convert as C  # noqa: E402
from states.us import profile as P  # noqa: E402
from states import window as W  # noqa: E402

DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data", "us"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
BULK = "https://www.govinfo.gov/bulkdata/BILLSTATUS"
SITEMAP = "https://www.govinfo.gov/sitemap/bulkdata/BILLSTATUS"
MEMBERS = "https://unitedstates.github.io/congress-legislators"
TYPES = ("hr", "s", "hjres", "sjres")
ARGS = sys.argv[1:]
VOTE_MINUTES = 40.0
if "--votes-minutes" in ARGS:
    i = ARGS.index("--votes-minutes")
    VOTE_MINUTES = float(ARGS[i + 1])
    del ARGS[i:i + 2]
CONGRESSES = [int(a) for a in ARGS] or C.CONGRESSES
NOW = datetime.now(timezone.utc)
missing = []


def get(url, binary=True, tries=3):
    """The answer's bytes and its Last-Modified header; None after three failures (a 404 at once)."""
    for n in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=300) as r:
                return r.read(), r.headers.get("Last-Modified")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, None
            print(f"  {url}: HTTP {e.code}")
        except Exception as e:  # noqa: BLE001 (timeouts, resets)
            print(f"  {url}: {e}")
        time.sleep(5 * (n + 1))
    return None, None


def head(url):
    """The server's Last-Modified for a file, as a datetime, or None."""
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            lm = r.headers.get("Last-Modified")
            return datetime.strptime(lm, "%a, %d %b %Y %H:%M:%S %Z").replace(tzinfo=timezone.utc) if lm else None
    except Exception as e:  # noqa: BLE001
        print(f"  {url}: {e}")
        return None


def save(path, data):
    """Writes a file, unless it already holds exactly this (download.yml saves a state's copy only when a file changed)."""
    if os.path.exists(path) and os.path.getsize(path) == len(data) and open(path, "rb").read() == data:
        return
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def state(congress):
    path = os.path.join(DATA, str(congress), "state.json")
    return json.load(open(path)) if os.path.exists(path) else {}


def save_state(congress, st):
    save(os.path.join(DATA, str(congress), "state.json"), json.dumps(st, indent=1, sort_keys=True).encode())


def bills(congress):
    """The zips, then the files changed since (the current Congress)."""
    folder = os.path.join(DATA, str(congress))
    os.makedirs(os.path.join(folder, "updates"), exist_ok=True)
    st = state(congress)
    current = congress == max(C.CONGRESSES)
    # The Congress just ended is read like the current one until March 1: the President's actions on its last bills
    # (ten days, Sundays excepted, after they're presented) come in through January.
    newest = P.session_of_congress(max(C.CONGRESSES))
    live = current or (congress == max(C.CONGRESSES) - 1 and NOW.date() < date(newest, 3, 1))
    for t in TYPES:
        name = f"BILLSTATUS-{congress}-{t}.zip"
        path = os.path.join(folder, name)
        url = f"{BULK}/{congress}/{t}/{name}"
        ours = st.get("zips", {}).get(t)
        if os.path.exists(path) and ours:
            theirs = head(url)
            ours_t = datetime.fromisoformat(ours)
            if not theirs or (theirs - ours_t).days < (7 if live else 30):
                continue
        print(f"{congress} {t}: downloading {name}")
        data, lm = get(url)
        if not data or not zipfile.is_zipfile(__import__("io").BytesIO(data)):
            # A new Congress's zips appear some days after January 3: until then it isn't missing, just not there yet;
            # nor while the last Congress's copy is saved (its first year: states/window.py's opening(), 2026-12-01).
            first = P.session_of_congress(congress)
            new = current and ((NOW.date() - date(first, 1, 3)).days < 45
                               or W.opening(first, W.saved_before(DATA, first, P.session_of_congress), NOW.date()))
            if not os.path.exists(path) and not new:
                missing.append(name)
            continue
        save(path, data)
        when = datetime.strptime(lm, "%a, %d %b %Y %H:%M:%S %Z").replace(tzinfo=timezone.utc) if lm else NOW
        st.setdefault("zips", {})[t] = when.isoformat()
        # Updates the new zip already holds are removed.
        upd = st.setdefault("updates", {})
        for f, lastmod in list(upd.items()):
            if f.startswith(f"BILLSTATUS-{congress}{t}") and re.match(rf"BILLSTATUS-{congress}{t}\d", f) and lastmod <= when.isoformat():
                p = os.path.join(folder, "updates", f)
                if os.path.exists(p):
                    os.remove(p)
                del upd[f]
        save_state(congress, st)
        time.sleep(2)
    if not live:
        return
    # Files changed since each zip was made: the sitemap's lastmod is later than the zip's and than our copy's. A new
    # Congress's files are read from its sitemaps before its first zips are built (every file then counts as changed).
    upd = st.setdefault("updates", {})
    n = 0
    for t in TYPES:
        if t not in st.get("zips", {}) and not current:
            continue
        raw, _ = get(f"{SITEMAP}/{congress}{t}/sitemap.xml", tries=1 if t not in st.get("zips", {}) else 3)
        if not raw:
            continue
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        zip_t = st.get("zips", {}).get(t, "")
        for u in ET.fromstring(raw).findall("s:url", ns):
            loc, lastmod = u.findtext("s:loc", "", ns), u.findtext("s:lastmod", "", ns)
            f = loc.rsplit("/", 1)[-1]
            lm = datetime.fromisoformat(lastmod.replace("Z", "+00:00")).isoformat() if lastmod else ""
            if not lm or lm <= zip_t or upd.get(f, "") >= lm:
                continue
            data, _ = get(loc)
            if data and data.lstrip().startswith(b"<?xml"):
                save(os.path.join(folder, "updates", f), data)
                upd[f] = lm
                n += 1
                if n % 100 == 0:
                    save_state(congress, st)
            time.sleep(0.5)
        time.sleep(1)
    save_state(congress, st)
    print(f"{congress}: {n} bills changed since the zips ({len(upd)} kept in updates/)")


API = "https://api.congress.gov/v3"
API_MINUTES = 15  # a run's time for it; the rest waits for the next run
API_DAYS = 21  # actions newer than GovInfo's file are fetched for bills whose latest action is this recent


def api_get(path, k, **q):
    """The Congress.gov API's JSON answer (the key in the X-Api-Key header, never in the address); None on failure."""
    q = {"format": "json", **q}
    url = f"{API}/{path}?" + "&".join(f"{a}={b}" for a, b in q.items())
    for n in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT, "X-Api-Key": k})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 400:  # (the request itself is wrong: asking again won't help, so the log says why)
                print(f"Congress.gov API: {path} refused: {e.read()[:200].decode('utf-8', 'replace')!r}")
                return None
        except Exception:  # noqa: BLE001
            pass
        time.sleep(5 * (n + 1))
    return None


def api_all(path, field, k):
    """Every item of a list answer (250 a page), or None if a page failed."""
    out, off = [], 0
    while True:
        a = api_get(path, k, limit=250, offset=off)
        if a is None:
            return None
        items = a.get(field, [])
        out += items
        if len(items) < 250:
            return out
        off += 250
        time.sleep(0.4)


def recent(congress):
    """Actions GovInfo's files don't have yet (2026-12-02). GovInfo adds a day's actions the next day, and over a weekend
    up to four days later (H.R. 2347 of the 119th: the House's final vote of Dec 1 was missing the next day), while the
    Congress.gov API (the Library of Congress's, the same records) has them within hours. Each run lists the bills the API
    changed since the last run (`apiSince`), and for each whose latest action is new and under API_DAYS old reads its
    actions into data/us/<congress>/api/<BILLSTATUS file>.json, and for each whose updateDate changed (a cosponsor, a CRS
    summary) its cosponsors and summaries; convert.py's newer_actions() uses the actions while they reach a later day than
    the file's, and the cosponsors and summaries while they were read after the file's own updateDate. Files over 60 days old are removed. Never holds the run back."""
    from states.us import meetings  # its key(): CONGRESS_API_KEY or ~/.congress_api_key
    k = meetings.key()
    if not k:
        print("recent actions: no Congress.gov API key (CONGRESS_API_KEY or ~/.congress_api_key); skipped")
        return
    folder = os.path.join(DATA, str(congress), "api")
    os.makedirs(folder, exist_ok=True)
    st = state(congress)
    start = datetime.now(timezone.utc)
    since = st.get("apiSince") or (start - timedelta(days=API_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    cutoff = (start.date() - timedelta(days=API_DAYS)).isoformat()
    if "T" not in since:  # (the API refuses a day without a time: below, and docs/data-traps.md, 2027-01-02)
        since += "T00:00:00Z"
    seen = st.setdefault("apiLatest", {})
    listed = fetched = 0
    offset = 0
    stopped, last_done = False, ""
    budget = time.time() + API_MINUTES * 60
    while True:
        d = api_get(f"bill/{congress}", k, fromDateTime=since, sort="updateDate+asc", limit=250, offset=offset)
        if d is None:
            print(f"recent actions: the bill list failed at {offset}; next run starts from {since} again")
            save_state(congress, st)
            return
        page = d.get("bills", [])
        for b in page:
            t = (b.get("type") or "").lower()
            la = b.get("latestAction") or {}
            if t not in TYPES:
                continue
            if time.time() > budget:  # the rest next run, from the last bill read (the list is in updateDate order)
                stopped = True
                break
            listed += 1
            last_done = b.get("updateDate") or last_done
            f = f"BILLSTATUS-{congress}{t}{b['number']}.xml"
            mark = f"{la.get('actionDate')} {la.get('actionTime', '')} {la.get('text', '')}"
            path = os.path.join(folder, f[:-4] + ".json")
            have = {}
            if os.path.exists(path):
                try:
                    have = json.load(open(path))
                except ValueError:
                    have = {}
            # Actions only for a recent latest action (an old bill's cosponsor or summary doesn't need them).
            new_action = (la.get("actionDate") or "") >= cutoff and (seen.get(f) != mark or "actions" not in have)
            new_details = (have.get("updateDate") or "") != (b.get("updateDate") or "") or "cosponsors" not in have
            if not new_action and not new_details:
                continue
            rec = dict(have)
            base = f"bill/{congress}/{t}/{b['number']}"
            parts = (["actions"] if new_action else []) + (["cosponsors", "summaries"] if new_details else [])
            ok = True
            for part in parts:
                got = api_all(f"{base}/{part}", part, k)
                if got is None:
                    ok = False
                    break
                rec[part] = got
            if not ok:
                continue
            rec.update(fetched=start.isoformat(), latest=la, updateDate=b.get("updateDate") or "")
            save(path, json.dumps(rec).encode())
            if new_action:
                seen[f] = mark
            fetched += 1
            time.sleep(0.4)
        if stopped or len(page) < 250:
            break
        offset += 250
        time.sleep(0.4)
    # Read from a little before this run started, so a bill changed while the list was read isn't missed; or, when the
    # run's time ran out, from the last bill read.
    # (A bill's updateDate is often a day alone; the day is read again from its start, its bills already read skipped.)
    if last_done and "T" not in last_done:
        last_done += "T00:00:00Z"
    st["apiSince"] = last_done.replace("+00:00", "Z") if stopped and last_done else \
        (start - timedelta(minutes=15)).strftime("%Y-%m-%dT%H:%M:%SZ")
    old = time.time() - 60 * 86400
    for p in glob.glob(os.path.join(folder, "*.json")):
        if os.path.getmtime(p) < old:
            os.remove(p)
            seen.pop(os.path.basename(p)[:-5] + ".xml", None)
    save_state(congress, st)
    print(f"{congress}: recent actions from the Congress.gov API: {listed} bills changed since {since}, {fetched} read"
          + (" (time's up: the rest next run)" if stopped else ""))


def votes(deadline):
    """Each bill's own roll calls, member by member, one request a second, until the deadline."""
    n = left = 0
    for congress in CONGRESSES:
        folder = os.path.join(DATA, str(congress), "votes")
        os.makedirs(folder, exist_ok=True)
        absent = state(congress).get("absentVotes", [])
        wanted = sorted({(name, url) for _, (name, url) in C.wanted_votes(congress).items()})
        todo = [(name, url) for name, url in wanted if not os.path.exists(os.path.join(folder, name)) and name not in absent]
        for name, url in todo:
            if time.time() > deadline:
                left += 1
                continue
            data, _ = get(url)
            time.sleep(1)
            if data and b"<" in data[:200] and (b"rollcall-vote" in data[:400] or b"roll_call_vote" in data[:400]):
                save(os.path.join(folder, name), data)
                n += 1
            elif data is None:
                st = state(congress)
                st.setdefault("absentVotes", []).append(name)
                save_state(congress, st)
        print(f"{congress}: {len(wanted)} roll calls wanted, {len(wanted) - len(todo)} already here")
    print(f"roll calls: {n} read this run, {left} left for later runs")


def vetoes():
    """The President's veto messages the House printed as documents (BILLSTATUS names each: "printed as a House document
    (118-26)"), from GovInfo, https://www.govinfo.gov/content/pkg/CDOC-<congress>hdoc<n>/html/CDOC-<congress>hdoc<n>.htm
    (allowed: robots.txt bars only /core/, /profiles/ ...), each once, into data/us/<congress>/vetoes/hdoc<n>.htm. A few a
    Congress; one a second. A message that fails is tried again next run and never holds the copy back."""
    for congress in CONGRESSES:
        docs = C.veto_docs(congress)
        n = 0
        for doc in sorted(docs):
            path = C.veto_file(congress, doc)
            if os.path.exists(path):
                continue
            pkg = f"CDOC-{congress}hdoc{doc}"
            data, _ = get(f"https://www.govinfo.gov/content/pkg/{pkg}/html/{pkg}.htm")
            time.sleep(1)
            if data and b"VETO MESSAGE" in data.upper():
                os.makedirs(os.path.dirname(path), exist_ok=True)
                save(path, data)
                n += 1
        print(f"{congress}: {len(docs)} veto messages printed as House documents, {n} read this run")


def committee_reports(deadline):
    """The Senate committees' reports on the bills (S. Rept. 119-109; BILLSTATUS's committeeReports), from GovInfo,
    https://www.govinfo.gov/content/pkg/CRPT-<congress>srpt<n>/html/CRPT-<congress>srpt<n>.htm (allowed: robots.txt bars
    only /core/, /profiles/ ...), each once, into data/us/<congress>/committee_votes/srpt<n>.htm, one a second. Senate Rule
    XXVI(7) has a report print each roll call taken on ordering the bill reported, member by member (most say "by voice
    vote"); convert.py's report_votes() reads them. About 150 a Congress; a report not yet posted (404) is tried again
    after a week. Never holds the run back.
    The House committees' reports too (2026-12-02; H. Rept. 119-7, a part CRPT-119hrpt108-pt1, into hrpt<key>.htm): House
    Rule XIII clause 3(b) has them print each record vote on reporting the bill with the members' names, which
    convert.py's house_report_votes() reads where a committee prints them as a text table. About 800 a Congress; some
    answer 502 for weeks (tried again after a week, as a 404)."""
    n = left = 0
    for congress in CONGRESSES:
        if congress < 118:
            continue
        st = state(congress)
        today = NOW.date().isoformat()
        for house, reports, absent, path_of in (
                ("Senate", C.senate_reports(congress), st.setdefault("absentReports", {}), C.report_file),
                ("House", C.house_reports(congress), st.setdefault("absentHouseReports", {}), C.house_report_file)):
            n = 0
            for num in sorted(reports, key=lambda k: [int(x) if x.isdigit() else x for x in re.split(r"-pt", str(k))]):
                path = path_of(congress, num)
                if os.path.exists(path) or (absent.get(str(num), "") > (NOW.date() - timedelta(days=7)).isoformat()):
                    continue
                if time.time() > deadline:
                    left += 1
                    continue
                pkg = f"CRPT-{congress}{house[0].lower()}rpt{num}"
                data, _ = get(f"https://www.govinfo.gov/content/pkg/{pkg}/html/{pkg}.htm", tries=2)
                time.sleep(1)
                if data and house.encode() in data[:3000] and b"<pre>" in data.lower()[:5000]:
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    save(path, data)
                    absent.pop(str(num), None)
                    n += 1
                else:
                    absent[str(num)] = today
            print(f"{congress}: {len(reports)} {house} committee reports on bills, {n} read this run")
        save_state(congress, st)
    if left:
        print(f"committee reports: {left} left for later runs")


def differ_texts(deadline):
    """The two houses' versions of each bill both passed in different versions (states/us/differ.py, 2026-12-05): the
    engrossed bill and the engrossed amendments from GovInfo, each once, a second apart, into data/us/<congress>/differ/;
    only bills with an engrossed amendment and no enrolled bill (17 in 2021-26). Never holds the run back."""
    from states.us import differ as DF
    n = left = 0
    for congress in CONGRESSES:
        os.makedirs(DF.folder(congress), exist_ok=True)
        for p, b in C.raw_bills(congress):
            if not DF.wanted(b):
                continue
            for t in b.findall("textVersions/item"):
                kind = t.findtext("type") or ""
                url = next((u.findtext("url") for u in t.findall("formats/item") if (u.findtext("url") or "").endswith(".xml")), "")
                if not url or not kind.startswith("Engrossed"):  # (the engrossed bill and each engrossed amendment)
                    continue
                path = DF.path_of(congress, url)
                if os.path.exists(path):
                    continue
                if time.time() > deadline:
                    left += 1
                    continue
                data, _ = get(url, tries=2)
                time.sleep(1)
                if data and data.lstrip().startswith(b"<?xml"):
                    save(path, __import__("gzip").compress(data))
                    n += 1
    print(f"the houses' versions of bills passed in different versions: {n} read this run" + (f", {left} left for later" if left else ""))


def members():
    os.makedirs(os.path.join(DATA, "members"), exist_ok=True)
    for name, days in (("legislators-current", 0), ("committees-current", 0), ("committee-membership-current", 0),
                       ("legislators-historical", 6)):
        path = os.path.join(DATA, "members", f"{name}.json")
        if os.path.exists(path) and (time.time() - os.path.getmtime(path)) / 86400 < days:
            continue
        data, _ = get(f"{MEMBERS}/{name}.json")
        try:
            ok = data and len(json.loads(data)) > 10
        except ValueError:
            ok = False
        if ok:
            save(path, data)
        elif not os.path.exists(path):
            missing.append(f"members/{name}.json")
        time.sleep(1)


FLOOR_URL = "https://docs.house.gov/floor/Download.aspx?file=/billsthisweek/{d}/{d}.xml"


def floor_items(xml):
    """A House weekly floor schedule's bills: [{"num": "H.R. 7254", "category": ..., "removed": bool}], or None when the
    answer isn't a schedule (a week not posted answers 200 with a "File Not Found" page)."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return None
    if root.tag != "floorschedule":
        return None
    return [{"num": " ".join((it.findtext("legis-num") or "").split()), "category": cat.get("type", ""),
             "removed": bool(it.get("remove-date"))}
            for cat in root.iter("category") for it in cat.iter("floor-item")]


def floor():
    """The House floor schedule for this week and next (docs.house.gov's weekly "bills this week" XML, posted about five
    days ahead and revised through the week; two small requests a run; its 39 MB RSS index is never read), into
    data/us/floor.json: {"weeks": {"2026-11-16": [items]}, "fetched"}. Weeks already over are dropped; a week that isn't
    posted (or fails) keeps its last copy."""
    from datetime import timedelta
    today = datetime.now(timezone.utc).astimezone(__import__("zoneinfo").ZoneInfo("America/New_York")).date()
    monday = today - timedelta(days=today.weekday())
    path = os.path.join(DATA, "floor.json")
    try:
        old = json.load(open(path)).get("weeks", {})
    except (OSError, ValueError):
        old = {}
    weeks = {w: items for w, items in old.items() if w >= monday.isoformat()}
    for wk in (monday, monday + timedelta(days=7)):
        body, _ = get(FLOOR_URL.format(d=wk.strftime("%Y%m%d")))
        items = floor_items(body) if body else None
        if items is not None:
            weeks[wk.isoformat()] = items
        time.sleep(1)
    tmp = path + ".tmp"
    json.dump({"weeks": weeks, "fetched": NOW.strftime("%Y-%m-%dT%H:%M:%SZ")}, open(tmp, "w"), indent=0)
    os.replace(tmp, path)
    print(f"House floor schedule: {', '.join(f'{w} ({len(i)} items)' for w, i in sorted(weeks.items())) or 'none posted'}")


# The Senate's unanimous-consent orders (states/floorcal.py): the Calendar of Business's "Cover and Special Orders" part
# on govinfo (www.govinfo.gov/content/pkg/CCAL-119scal-2026-05-12/html/CCAL-119scal-2026-05-12-pt0.htm; robots.txt bars
# only govinfo's search and app paths), printed early each session day, lists the standing UNANIMOUS CONSENT AGREEMENTS,
# each under its measure ("S. 4344 (ORDER NO. 373)" / "1.--Ordered, That on Wednesday, May 13, 2026, ... the Senate vote
# on passage of the bill ..."). An order naming a day ahead and a vote is a vote set for that day; most name no day, or a
# day past, or are about cloture timing "to be determined by the Majority Leader".
SENATE_CAL = "https://www.govinfo.gov/content/pkg/CCAL-{c}scal-{d}/html/CCAL-{c}scal-{d}-pt0.htm"
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
               "November", "December"]


def senate_orders_in(page, today):
    """{measure: day} from a Calendar of Business's cover: each agreement's measure ("S. 4344", "H.R. 4016", "S.J. RES.
    163") and the latest day from `today` on that its order names along with a vote."""
    import html as H
    t = H.unescape(re.sub(r"<[^>]+>", " ", page or ""))
    part = t.split("UNANIMOUS CONSENT AGREEMENTS", 1)[-1] if "UNANIMOUS CONSENT AGREEMENTS" in t else ""
    out = {}
    pieces = re.split(r"^\s*((?:S|H\.R|S\.J\. ?RES|H\.J\. ?RES)\. ?\d+)\s*\(ORDER NO\. \d+\)\s*$", part, flags=re.M | re.I)
    for i in range(1, len(pieces) - 1, 2):
        m = re.fullmatch(r"(S|H\.R|S\.J\. ?RES|H\.J\. ?RES)\. ?(\d+)", pieces[i].strip(), re.I)
        body = re.sub(r"\s+", " ", pieces[i + 1])
        body = re.split(r"\(\w{3,5}\.? \d{1,2}, \d{4}\.\)", body)[0]  # (the order's own date, after its text)
        if not m or not re.search(r"\bvote\b", body, re.I):
            continue
        kind = {"S": "S", "H.R": "HR"}.get(m.group(1).upper(), "SJRES" if m.group(1).upper().startswith("S") else "HJRES")
        for mon, dd, yy in re.findall(r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),? (" + "|".join(MONTH_NAMES)
                                      + r") (\d{1,2}),? (\d{4})", body):
            day = f"{yy}-{MONTH_NAMES.index(mon) + 1:02d}-{int(dd):02d}"
            if day >= today:
                out[f"{kind}{m.group(2)}"] = max(day, out.get(f"{kind}{m.group(2)}", ""))
    return out


def senate_orders():
    """Today's Calendar of Business cover (or the last few days', newest first, until one answers; a day the Senate
    doesn't sit has none), at most every 3 hours, into data/us/senate_floor.json {"orders": {measure: day}, "read"}."""
    from datetime import timedelta
    from zoneinfo import ZoneInfo
    path = os.path.join(DATA, "senate_floor.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    if time.time() - have.get("read", 0) < 3 * 3600:
        return
    today = datetime.now(ZoneInfo("America/New_York")).date()
    congress = max(C.CONGRESSES)
    for back in range(4):
        d = (today - timedelta(days=back)).isoformat()
        body, _ = get(SENATE_CAL.format(c=congress, d=d))
        time.sleep(1)
        if body and b"UNANIMOUS CONSENT" in body:
            have = {"orders": senate_orders_in(body.decode("utf-8", "replace"), today.isoformat()), "read": time.time(), "from": d}
            break
    else:
        have["read"] = time.time()
        have["orders"] = {k: v for k, v in (have.get("orders") or {}).items() if v >= today.isoformat()}
    json.dump(have, open(path + ".tmp", "w"), indent=0)
    os.replace(path + ".tmp", path)
    print(f"Senate orders: {len(have.get('orders') or {})} votes set ({have.get('from', 'no calendar')})")


def main():
    sys.stdout.reconfigure(line_buffering=True)
    start = time.time()
    os.makedirs(DATA, exist_ok=True)
    for congress in CONGRESSES:
        bills(congress)
    try:  # never holds the run back
        if max(C.CONGRESSES) in CONGRESSES:
            recent(max(C.CONGRESSES))
    except Exception as e:  # noqa: BLE001
        print(f"recent actions: failed ({type(e).__name__}: {e})")
    members()
    try:  # never holds the run back
        vetoes()
    except Exception as e:  # noqa: BLE001
        print(f"veto messages: failed ({type(e).__name__}: {e})")
    try:  # never holds the run back: veto override votes from the House Clerk and the Senate, before Congress.gov
        from states.us import fastvotes
        fastvotes.fetch(max(C.CONGRESSES), C.folder, AGENT)
    except Exception as e:  # noqa: BLE001
        print(f"Newest roll calls: failed ({type(e).__name__}: {e})")
    try:  # never holds the run back: the President's signings and vetoes from the White House's statements
        from states.us import whitehouse
        # (The Congress just ended too, until March 1: the President acts on its last bills in January. The statements don't
        # say which Congress; convert.py's white_house() takes one only for a bill sent to the President by that day.)
        newest = max(C.CONGRESSES)
        for c in [newest] + ([newest - 1] if NOW.date() < date(P.session_of_congress(newest), 3, 1) else []):
            whitehouse.fetch(os.path.join(DATA, str(c)), AGENT)
    except Exception as e:  # noqa: BLE001
        print(f"White House statements: failed ({type(e).__name__}: {e})")
    try:  # never holds the run back
        floor()
    except Exception as e:  # noqa: BLE001
        print(f"House floor schedule: failed ({type(e).__name__}: {e})")
    try:  # never holds the run back
        senate_orders()
    except Exception as e:  # noqa: BLE001
        print(f"Senate orders: failed ({type(e).__name__}: {e})")
    try:  # never holds the run back
        committee_reports(time.time() + 8 * 60)  # (the first copy: about 450 Senate reports, then 1,630 House ones over about six runs)
    except Exception as e:  # noqa: BLE001
        print(f"committee reports: failed ({type(e).__name__}: {e})")
    try:  # never holds the run back
        differ_texts(time.time() + 3 * 60)
    except Exception as e:  # noqa: BLE001
        print(f"the houses' versions: failed ({type(e).__name__}: {e})")
    votes(start + VOTE_MINUTES * 60 + (time.time() - start))
    marker = os.path.join(DATA, "incomplete")
    if missing:
        open(marker, "w").write("\n".join(missing) + "\n")
        print("never downloaded:", ", ".join(missing))
    elif os.path.exists(marker):
        os.remove(marker)


if __name__ == "__main__":
    main()

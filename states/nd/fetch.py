#!/usr/bin/env python3
"""Download North Dakota's bills from the Legislative Council's API (https://ndlegis.gov/legislative-api-documentation):
static JSON files, one set per Legislative Assembly, no key. ndlegis.gov's robots.txt (checked 2026-11-08) is Drupal's
stock one: it bars /admin/, /search/, /user/ and the like, nothing read here, and sets no crawl delay; www.ndlegis.gov
and legis.nd.gov only redirect to it. One request at a time, a second apart (counted from the end of the last answer).

North Dakota's Legislative Assembly meets in odd years (the 69th's regular session was 2025; the 68th's, 2023), after an
organizational session the December before, and the Legislative Management can call it back for special sessions
(the 69th met in January and September 2026, the 68th in October 2023). Each assembly goes in data/nd/<first year>/
(from FIRST_YEAR, the first with member votes; the next assembly once its files exist, with prefiled bills from
December):
- sessions.json, members.json, committees.json, bills.json, roll_call.json: the API's files as served
  (/api/assembly/69-2025/data/<name>.json), read again when their Last-Modified changes (If-Modified-Since: a 304 when
  unchanged; even a finished assembly's files are regenerated now and then, 68-2023's in July 2026).
  - bills.json ({"bills": {"1012": {...}}}, keyed by number): every bill and resolution of the assembly, special
    sessions' included (session_id "202502"; their numbers follow the regular session's, HB 1621 on): HB, SB, HCR and
    SCR (concurrent resolutions; those amending the Constitution of North Dakota say so in the title, "A concurrent
    resolution to amend and reenact section 9 of article V of the Constitution of North Dakota"; the others are
    requests and memorials), HR, HMR, SMR. Telling amendments from the rest is the converter's job. Each has its
    title, its "Relating to ..." summary (the title's subject clause: there is no plain-language summary), chamber,
    status ("Governor signed", "Governor signed (Item veto)", "Veto sustained", "Failed in House", "Withdrawn"),
    passed, the requesting agency, sponsors in order (members or committees, by id, primary flag), versions (LC
    numbers: "25.0156.02000" the first engrossment) and actions with dates and a category ("Committee report",
    "Passed", "Concurred", "Filed with Secretary of State", "Vetoed by Governor", "Veto sustained") and, for a floor
    vote, its roll call (id and totals). Committee reports carry their tally in the wording ("Reported back, do pass,
    place on calendar 13 0 1") but no names: committee votes by member are only in the minutes, in each bill's
    Legislative History (histories(), below).
    Hearings name their committee.
  - roll_call.json: every floor roll call member by member (member_votes: member id, "Last, First", Yea/Nay/Absent),
    with the bill, version, motion ("Final Passage", "Consideration of Amendments", "Reconsider") and totals. Every
    action's roll call id is in it (checked 2023 and 2025).
  - members.json: every member who served (id, name, chamber, party, district, biography page, active); committees.json:
    standing, procedural and interim committees with members (is_chair, is_vice_chair).
- chapters.json: {"HB 1012": {"chapter": "11", "veto": ""}} from the Session Laws' bill index
  (/assembly/69-2025/session-laws/bill-index.html; veto "Vetoed" or "Item Vetoed"), published some months after the
  regular session (special sessions' laws aren't in it: they are only a PDF, sl2023ss.pdf; every other bill filed
  with the Secretary of State has a chapter, 2023 and 2025). The actions say "Filed with Secretary Of State" without the
  chapter. Read when missing, and weekly while the assembly is live.
- leaders.json: the leadership page (/assembly/69-2025/regular/members/leadership): each house's leaders with their
  biography slug and positions ("Majority Leader", "Majority Caucus Leader Effective 1/7/25 - 4/29/25"). Read when
  missing, and weekly while the assembly is live.
- minutes/HB1001.txt, minutes.json: the committees' minutes from each bill's Legislative History (histories()).
- roster.json (and leaders.json) for the next assembly, before the API serves it: its members, who take office December 1
  of the election year, from the "Members by District" page (next_assembly(), roster(); daily from November 1).
And into data/nd/members/<slug>.json, one per member of any assembly read (the slug is the members.json url's,
/biography/bert-anderson): the biography page's contact fields (Home, Work, Cell phones; Email) and photo. Read when
missing, and weekly for the newest assembly's active members; a page that answers 404 is noted in data/nd/bios.json
and not asked again. Members who have left keep their page without contact fields (32 of 177 in November 2026). Member
ids differ between assemblies, and so can slugs and names for the same person ("Hoverson, Jeff A." jeff-a-hoverson in
2023, "Hoverson, Jeff" jeff-hoverson in 2025: both pages are served, with the same phones).

What it does: the data has no plain-language summary, and the bills have none either (the Legislative Council staff's
statements of purpose of amendment, /assembly/69-2025/regular/documents/25-0156-01018s.pdf, exist only for budget
amendments and are tables of dollars). The one plain account is the Legislative Council's Title Summaries, "Summary of
Bills Enacted by the 2023 Legislative Assembly", a PDF per session listed on /research-and-archives/title-summaries
(/sites/default/files/resource/title-summaries/2023-title-summaries.pdf; a separate one for a special session, as
2021's): a paragraph on each bill passed, laws and vetoed bills ("would have ..."), under each Century Code title it
changes, so a bill can have several. Budget bills that change no section of the Century Code aren't in it. It comes out
some months after the session (2023's in August 2023; 2025's not yet listed in November 2026). The listing is read
weekly and each PDF when new, then weekly with If-Modified-Since; its text (pdftotext -layout; poppler-utils) goes in
data/nd/<year>/title_summaries/<name>.txt, and texts_<year>.json ({"HB1012": {"statement", "label"}}) is written from
those files every run. Never part of what's missing: without pdftotext, or with the PDF not yet published, there are
just no summaries. For bills the Title Summaries don't cover (bills that didn't pass; every bill until a session's
edition is out), the summary in the bill's latest fiscal note ("3 - Bill and Fiscal Impact Summary", a sentence or two
on what the bill does): fiscal_notes() reads each bill's versions page and its last fiscal note, 2 s apart, 8 minutes a
run, into data/nd/<year>/fiscal/<HB1145>.json.

A first copy of two assemblies is about 10 requests for the files (about 36 MB) and about 190 for the members' pages:
about 5 minutes. After that a run is about 14 requests (mostly 304s), plus the weekly members' pages: under a minute,
about 4 minutes once a week.

data/nd/incomplete says "running" during a first copy, then lists what was never downloaded (an assembly's file, its
leaders or chapters while the server has them, a member's page); it is removed when nothing is missing. A request that
fails where a last copy exists keeps that copy and doesn't count; a 404 for a page not yet published doesn't count.
Usage: python3 states/nd/fetch.py [first year]   (default: every assembly from FIRST_YEAR; one leaves the marker alone)
"""
import glob, html, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
from collections import Counter
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W
from states.nd import fiscal

SITE = "https://ndlegis.gov"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "nd"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
TODAY = date.today()
ONLY = int(sys.argv[1]) if len(sys.argv) > 1 else None
# The shared window (states/window.py): the 68th Legislative Assembly (2023) until 2029; never earlier, since
# roll_call.json starts with it.
FIRST_YEAR = W.first_session()
DELAY = 1
FILES = ("sessions", "members", "committees", "bills", "roll_call")  # each file's top key is its name
WEEKLY = 7
MEMBERS = os.path.join(DATA, "members")
BIOS = os.path.join(DATA, "bios.json")
MARKER = os.path.join(DATA, "incomplete")
SUMMARIES = os.path.join(DATA, "summaries.json")  # the Title Summaries listing and files: {"listed": day, "files": {name: {...}}}
PDFTOTEXT = shutil.which("pdftotext")
HISTORY_MB = float(os.environ.get("ND_HISTORY_MB") or 1500)  # bill histories read a run, at most (histories())
TEXT_MAX = 3500  # characters of "What it does" at most (a budget bill's paragraphs run to 5,000)

# The run's own time limit (FETCH_MINUTES, set by the workflow): stop a few minutes early, with everything read so far
# saved and a summary printed, rather than be cut off silently mid-request.
START = time.time()
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
FAILS = Counter()  # why requests failed, for the summary
STATS = {"requests": 0, "unchanged": 0}
LAST = [0.0]  # when the last answer ended
NOT_MODIFIED = object()  # a 304
GONE = object()  # a 404


class Refused(Exception):
    """The server turned us away (401/403/429, or a JSON file answered with a web page): stop the run."""


def out_of_time():
    return BUDGET and time.time() - START > BUDGET


def request(url, label, since=None, json_wanted=False):
    """GET url: (body bytes, Last-Modified); (NOT_MODIFIED, since) for a 304; (GONE, None) for a 404; (None, None) after
    three tries. Refused on 401/403/429, or when a JSON file comes back as something else (a challenge page)."""
    for attempt in range(3):
        if out_of_time():
            return None, None
        wait = LAST[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        STATS["requests"] += 1
        if STATS["requests"] % 100 == 0:
            print(f"  {STATS['requests']} requests, {round((time.time() - START) / 60)} min"
                  + (f"; failures {dict(FAILS)}" if FAILS else ""), flush=True)
        headers = {"User-Agent": AGENT}
        if since:
            headers["If-Modified-Since"] = since
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=180) as r:
                body = r.read()
                kind = r.headers.get("Content-Type") or ""
                modified = r.headers.get("Last-Modified")
                length = r.headers.get("Content-Length")
            LAST[0] = time.time()
            if json_wanted and "json" not in kind:
                raise Refused(f"{label}: answered {kind or 'no type'}, not JSON (a challenge page?)")
            if length and int(length) != len(body):
                FAILS["cut off"] += 1
            else:
                return body, modified
        except Refused:
            raise
        except urllib.error.HTTPError as e:
            LAST[0] = time.time()
            if e.code == 304:
                STATS["unchanged"] += 1
                return NOT_MODIFIED, since
            FAILS[f"HTTP {e.code}"] += 1
            if e.code in (401, 403, 429):
                raise Refused(f"{label}: HTTP {e.code}")
            if e.code == 404:
                return GONE, None
        except Exception as e:
            LAST[0] = time.time()
            FAILS[type(e).__name__] += 1
        time.sleep(10 * (attempt + 1))
    print(f"{label}: failed three times", flush=True)
    return None, None


def save(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


def save_bytes(body, path):
    with open(path + ".tmp", "wb") as f:
        f.write(body)
    os.replace(path + ".tmp", path)


def load(path, default=None):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def text(fragment):
    """Plain text of an HTML fragment, whitespace collapsed."""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def stale(day, days=WEEKLY):
    return not day or day < (TODAY - timedelta(days=days)).isoformat()


def assemblies():
    """The assemblies from FIRST_YEAR on, newest first: [{"year", "key" ("69-2025"), "number", "sessions", "live"}].
    An assembly is live until July of the year after its biennium (special sessions, session laws, members' changes)."""
    path = os.path.join(DATA, "assemblies.json")
    body, _ = request(f"{SITE}/api/data/assemblies.json", "assemblies", json_wanted=True)
    try:
        found = json.loads(body) if isinstance(body, bytes) else None
    except ValueError:
        found = None
    if isinstance(found, dict) and found:
        save(found, path)
    else:
        print("assemblies: unreadable; kept the last copy", flush=True)
        found = load(path, {})
    out = []
    for a in found.values():
        year = int(a.get("biennium_start") or 0)
        if year < FIRST_YEAR or (ONLY and year != ONLY):
            continue
        live = TODAY < date(int(a.get("biennium_end") or year + 2), 7, 1)
        out.append({"year": year, "key": a["assembly_year"], "number": a["assembly"], "live": live,
                    "sessions": a.get("sessions") or []})
    return sorted(out, key=lambda a: -a["year"])


def data_files(a, folder, state):
    """The API's five files, each when new or changed. False when the assembly has no bills file yet (nothing to read)."""
    modified = state.setdefault("modified", {})
    absent = state.setdefault("absent", {})
    for name in ("bills",) + tuple(f for f in FILES if f != "bills"):
        path = os.path.join(folder, f"{name}.json")
        have = os.path.exists(path)
        body, stamp = request(f"{SITE}/api/assembly/{a['key']}/data/{name}.json", f"{a['year']} {name}",
                              since=modified.get(name) if have else None, json_wanted=True)
        if body is NOT_MODIFIED:
            continue
        if body is GONE:
            if not have:
                absent[name] = TODAY.isoformat()  # not published (yet): not missing
                if name == "bills":
                    print(f"{a['year']}: no bills file yet", flush=True)
                    return False
            else:
                print(f"{a['year']} {name}: answered 404; kept the last copy", flush=True)
            continue
        try:
            d = json.loads(body) if body else None
        except ValueError:
            d = None
        if not isinstance(d, dict) or not d.get(name):
            print(f"{a['year']} {name}: unreadable" + ("; kept the last copy" if have else ""), flush=True)
            continue
        os.makedirs(folder, exist_ok=True)
        save_bytes(body, path)
        modified[name] = stamp
        absent.pop(name, None)
        print(f"{a['year']} {name}: {len(d[name])}", flush=True)
    return True


def leaders(a, folder, state):
    """leaders.json from the leadership page: when missing, and weekly while the assembly is live."""
    path = os.path.join(folder, "leaders.json")
    if os.path.exists(path) and not (a["live"] and stale(state.get("leaders"))):
        return
    body, _ = request(f"{SITE}/assembly/{a['key']}/regular/members/leadership", f"{a['year']} leaders")
    if body is GONE:
        state["leaders_absent"] = TODAY.isoformat()
        return
    if not isinstance(body, bytes):
        return
    page = body.decode("utf-8", "replace")
    out, house = [], None
    for m in re.finditer(r'<h3 class="title">\s*(House|Senate)\s*</h3>|<li\s+class="member-item[^"]*">(.*?)</li>', page, re.S):
        if m.group(1):
            house = m.group(1)
            continue
        item = m.group(2)
        slug = re.search(r'href="/biography/([^"]+)"', item)
        name = re.search(r'member-name">(.*?)</div>', item, re.S)
        district = re.search(r'>District (\w+)</a>', item)
        party = re.search(r'<figure class="hidden">(.*?)</figure>', item)
        pos = item.find('class="member-position"')
        out.append({"slug": slug.group(1) if slug else None, "name": text(name.group(1)) if name else "",
                    "chamber": house, "district": district.group(1) if district else None,
                    "party": text(party.group(1)) if party else None,
                    "position": text(item[pos:].split(">", 1)[1]) if pos >= 0 else "",
                    "new": "legislator-is-new" in item})
    if not out:
        print(f"{a['year']} leaders: no leaders on the page" + ("; kept the last copy" if os.path.exists(path) else ""),
              flush=True)
        return
    save(out, path)
    state["leaders"] = TODAY.isoformat()
    state.pop("leaders_absent", None)
    print(f"{a['year']} leaders: {len(out)}", flush=True)


def chapters(a, folder, state):
    """chapters.json from the Session Laws' bill index: when missing, and weekly while the assembly is live."""
    path = os.path.join(folder, "chapters.json")
    if os.path.exists(path) and not (a["live"] and stale(state.get("chapters"))):
        return
    if not os.path.exists(path) and state.get("chapters_absent") and not stale(state["chapters_absent"]):
        return  # not published when last asked, this week
    body, _ = request(f"{SITE}/assembly/{a['key']}/session-laws/bill-index.html", f"{a['year']} chapters")
    if body is GONE:
        state["chapters_absent"] = TODAY.isoformat()
        return
    if not isinstance(body, bytes):
        return
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", body.decode("utf-8", "replace"), re.S):
        cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) >= 3 and re.fullmatch(r"[HS][A-Z]* \d+", cells[0]) and cells[2].isdigit():
            out[cells[0]] = {"chapter": cells[2], "veto": cells[1]}
    if not out:
        state["chapters_absent"] = TODAY.isoformat()  # a page without its table yet
        print(f"{a['year']} chapters: none on the page yet", flush=True)
        return
    save(out, path)
    state["chapters"] = TODAY.isoformat()
    state.pop("chapters_absent", None)
    print(f"{a['year']} chapters: {len(out)} ({sum(1 for v in out.values() if v['veto'])} with a veto)", flush=True)


def next_assembly(found, read):
    """The assembly elected in November of an even year, before the API serves its bills: its members take office
    December 1 (N.D. Const. art. IV, sec. 7) and its regular session opens in January. The newest assembly listed
    without bills, else (from November 1 of the newest's second year) the one after it, named as the site names it
    ("70-2027"). None otherwise."""
    if not found:
        return None
    newest = found[0]
    if newest not in read:
        return newest
    if TODAY >= date(newest["year"] + 1, 11, 1):
        y = newest["year"] + 2
        return {"year": y, "key": f"{newest['number'] + 1}-{y}", "number": newest["number"] + 1, "live": True,
                "sessions": []}
    return None


def roster(a, folder, state):
    """roster.json: the assembly's members as its "Members by District" page lists them
    (/assembly/70-2027/regular/members/members-by-district, all 141 on one page: biography slug, name, chamber,
    district ("4A" for a subdistrict), party, list photo, the "NEW" mark), for an assembly whose members aren't in the API
    yet (members.json comes with its bills file). Read daily until then; at least 100 members or the last copy stays.
    (2026-12-02: the 70th Assembly's, sitting since December 1, 29 of them new.)"""
    path = os.path.join(folder, "roster.json")
    if os.path.exists(path) and not stale(state.get("roster"), 1):
        return load(path, {}).get("members") or []
    body, _ = request(f"{SITE}/assembly/{a['key']}/regular/members/members-by-district", f"{a['year']} members list")
    if not isinstance(body, bytes):
        return load(path, {}).get("members") or []
    page = body.decode("utf-8", "replace")
    out = []
    for m in re.finditer(r'<li\s+class="member-item[^"]*">(.*?)</li>', page, re.S):
        item = m.group(1)
        slug = re.search(r'href="/biography/([^"/?#]+)"', item)
        name = re.search(r'member-name">(.*?)</div>', item, re.S)
        chamber = re.search(r'member-chamber">(.*?)</div>', item, re.S)
        district = re.search(r'District\s+(\d+[AB]?)\s*\|\s*<span class="sr-only">([^<]*)</span>', item)
        photo = re.search(r'src="(/sites/default/files/styles/member_list_photo/[^"]+)"', item)
        if not (slug and name and chamber and district):
            continue
        house = {"Representative": "House", "Senator": "Senate"}.get(text(chamber.group(1)))
        if not house:
            continue
        out.append({"slug": slug.group(1), "url": f"{SITE}/biography/{slug.group(1)}", "name": text(name.group(1)),
                    "chamber": house, "district": district.group(1), "party": text(district.group(2)),
                    "photo": SITE + html.unescape(photo.group(1)).split("?")[0] if photo else None,
                    "new": "legislator-is-new" in item})
    if len(out) < 100:
        print(f"{a['year']} members list: {len(out)} members read" + ("; kept the last copy" if os.path.exists(path) else ""),
              flush=True)
        return load(path, {}).get("members") or []
    os.makedirs(folder, exist_ok=True)
    save({"read": TODAY.isoformat(), "members": out}, path)
    state["roster"] = TODAY.isoformat()
    print(f"{a['year']} members list: {len(out)} ({sum(1 for x in out if x['new'])} new)", flush=True)
    return out


def slug_of(member):
    m = re.search(r"/biography/([^/?#]+)", member.get("url") or "")
    return m.group(1) if m else None


def bio_page(page):
    """A biography page's contact fields: {"phones": {"Home": ...}, "email", "photo"}; None if it isn't one."""
    if "node--type-person" not in page:
        return None
    out = {"phones": {}, "email": None, "photo": None}
    box = page.find("biography-contact-information-wrapper")
    if box >= 0:
        end = page.find("print__wrapper", box)
        for name, label, value in re.findall(r'field--name-field-([\w-]+)[^>]*>\s*<div class="field__label">(.*?)</div>'
                                             r'\s*<div class="field__item">(.*?)</div>', page[box:end if end > 0 else None], re.S):
            value = text(value)
            if "email" in name:
                # (Since December 2026 the site hides addresses from programs: "[email\u00a0protected]". Not decoded; contacts.py
                # keeps the ones read before.)
                out["email"] = value if re.fullmatch(r"[^\s@]+@[^\s@]+\.\w+", value) else None
            elif value:
                out["phones"][text(label)] = value
    photo = re.search(r'src="(/sites/default/files/styles/biography_image/[^"]+)"', page)
    if photo:
        out["photo"] = SITE + html.unescape(photo.group(1)).split("?")[0]
    return out


def bios(found, sitting=()):
    """Each member's biography page: when missing, and weekly for the newest assembly's active members and the members
    of the next assembly's list (`sitting`, roster())."""
    os.makedirs(MEMBERS, exist_ok=True)
    seen = load(BIOS, {})  # slug -> {"read": day} or {"gone": day}
    want, current = {}, set()
    for m in sitting:
        want.setdefault(m["slug"], m)
        current.add(m["slug"])
    for i, a in enumerate(found):
        for m in (load(os.path.join(DATA, str(a["year"]), "members.json"), {}) or {}).get("members") or []:
            slug = slug_of(m)
            if slug:
                want.setdefault(slug, m)
                if i == 0 and m.get("active"):
                    current.add(slug)
    todo = [s for s in want if not seen.get(s, {}).get("gone")
            and (not os.path.exists(os.path.join(MEMBERS, f"{s}.json")) or (s in current and stale(seen.get(s, {}).get("read"))))]
    got = 0
    for slug in todo:
        if out_of_time():
            break
        body, _ = request(f"{SITE}/biography/{slug}", f"member {slug}")
        if body is GONE:
            seen[slug] = {"gone": TODAY.isoformat()}
        elif isinstance(body, bytes):
            info = bio_page(body.decode("utf-8", "replace"))
            if info is None:
                print(f"member {slug}: not a biography page" + ("; kept the last copy" if os.path.exists(
                    os.path.join(MEMBERS, f"{slug}.json")) else ""), flush=True)
                continue
            m = want[slug]
            save({"slug": slug, "url": m.get("url"), "name": m.get("name"), **info}, os.path.join(MEMBERS, f"{slug}.json"))
            seen[slug] = {"read": TODAY.isoformat()}
            got += 1
            if got % 25 == 0:
                save(seen, BIOS)
    save(seen, BIOS)
    print(f"members' pages: {got} of {len(todo)} read ({len(want)} members)", flush=True)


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


def title_summaries(found):
    """The Legislative Council's Title Summaries: the listing weekly, each session's PDF when new (then weekly, If-Modified-
    Since), its text into <year>/title_summaries/. Extras: nothing here counts as missing."""
    if not PDFTOTEXT:
        print("title summaries: no pdftotext (poppler-utils); skipped", flush=True)
        return
    seen = load(SUMMARIES, {})
    files = seen.setdefault("files", {})
    by_year = {}
    for a in found:
        by_year[a["year"]] = by_year[a["year"] + 1] = a
    if stale(seen.get("listed")) or not files:
        body, _ = request(f"{SITE}/research-and-archives/title-summaries", "title summaries list")
        if isinstance(body, bytes):
            for href in re.findall(r'href="([^"]*/title-summaries/[^"/]+\.pdf)"', body.decode("utf-8", "replace")):
                name = href.rsplit("/", 1)[1]
                year = re.match(r"(?:ts)?(\d{4})", name)
                if year and name not in files:
                    files[name] = {"url": href if href.startswith("http") else SITE + href, "year": int(year.group(1))}
                elif year and href.startswith("/sites/"):
                    files[name]["url"] = SITE + href  # the listing's own address over the menu's short one
            seen["listed"] = TODAY.isoformat()
    for name, f in sorted(files.items()):
        a = by_year.get(f["year"])
        if not a or out_of_time():
            continue
        path = os.path.join(DATA, str(a["year"]), "title_summaries", name[:-4] + ".txt")
        have = os.path.exists(path)
        if have and not stale(f.get("read")):
            continue
        body, stamp = request(f["url"], f"title summaries {name}", since=f.get("modified") if have else None)
        if body is NOT_MODIFIED:
            f["read"] = TODAY.isoformat()
            continue
        txt = pdf_text(body) if isinstance(body, bytes) else None
        if not txt or not BILL_PARA.search(txt):
            print(f"title summaries {name}: " + ("not found" if body is GONE else "unreadable")
                  + ("; kept the last copy" if have else ""), flush=True)
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w") as out:
            out.write(txt)
        os.replace(path + ".tmp", path)
        f.update(read=TODAY.isoformat(), modified=stamp)
        print(f"title summaries {name}: {len(summary_paragraphs(txt))} bills", flush=True)
    save(seen, SUMMARIES)


BILL_PARA = re.compile(r"^(House|Senate) Bill No\. (\d+)\b", re.M)


def summary_paragraphs(txt):
    """{"HB1012": [paragraph, ...]} from a Title Summaries text (pdftotext -layout), in the document's order. Each bill's
    paragraph opens with its name ("House Bill No. 1361 clarifies ...") after a line that ended a sentence or a heading;
    headings are centered (indented), in capitals or "TITLE 15.1"; page footers ("North Dakota Legislative Council  1-1
    August 2023", or the page number "15-3" alone) are skipped within a paragraph."""
    out = {}
    cur, buf, prev = None, [], ""

    def flush():
        if cur and buf:
            p = " ".join(buf)
            p = re.sub(r"(?<=\w)- (?=\w)", "-", p)  # a hyphen at a line's end is the word's own ("ranked-choice")
            p = re.sub(r"\b(\d+) (st|nd|rd|th)\b", r"\1\2", p)  # superscripts: "21 st century"
            p = re.sub(r"\s+", " ", p.replace("--", "\u2014").replace("\ufffd", "")).strip()
            if p not in out.setdefault(cur, []):
                out[cur].append(p)

    for raw in txt.replace("\f", "\n").split("\n"):
        raw = raw.rstrip()
        line = raw.strip()
        if not line or re.fullmatch(r"\d+(\.\d+)?-\d+", line) or re.fullmatch(
                r"North Dakota Legislative Council\s+\S+\s+\w+ \d{4}", line):
            continue
        m = BILL_PARA.match(line)
        if m and (not prev or re.search(r"[.:;)\"\u201d]$", prev)):
            flush()
            cur, buf = ("HB" if m.group(1) == "House" else "SB") + m.group(2), [line]
        elif (re.match(r" {5,}", raw) or re.fullmatch(r"TITLE [\d.]+", line)
              or (line.upper() == line and re.search(r"[A-Z]{3}", line))
              or line.startswith(("Summary of Bills Enacted", "This memorandum summarizes", "There was no "))):
            flush()
            cur, buf, line = None, [], ""
        elif cur:
            buf.append(line)
        prev = line
    flush()
    return out


FISCAL_MINUTES = 8  # a run's time for bills' version pages and fiscal notes (2 s apart: about 200 requests)


def fiscal_notes(found, minutes=FISCAL_MINUTES):
    """Each bill's latest fiscal note's "Bill and Fiscal Impact Summary" into <year>/fiscal/<HB1145>.json: {"versions":
    the number of versions the bill had when read, "note": the fiscal note's file or "", "summary", "read"}. The bill's
    versions page (/assembly/69-2025/regular/bill-index/bi1145.html; special sessions' under /special/) links each
    version's fiscal note (../fiscal-notes/25-0359-05000-fn.pdf), when one was prepared: about one bill in five. A bill
    is read again when bills.json lists a new version. Two seconds apart (ndlegis.gov sets no crawl delay), at most
    `minutes` a run, the newest assembly first, bills that got furthest first. Extras: nothing here counts as missing."""
    if not PDFTOTEXT:
        print("fiscal notes: no pdftotext (poppler-utils); skipped", flush=True)
        return
    stop_at = time.time() + minutes * 60

    def get(url, label):
        time.sleep(max(0.0, LAST[0] + 2 - time.time()))
        return request(url, label)[0]

    for a in found:
        folder = os.path.join(DATA, str(a["year"]))
        bills = (load(os.path.join(folder, "bills.json"), {}) or {}).get("bills") or {}
        out = os.path.join(folder, "fiscal")
        queue = []
        for b in bills.values():
            key = re.sub(r"\s+", "", b.get("name") or "")
            if not re.fullmatch(r"(?:HB|SB|HCR|SCR)\d+", key) or "/bill-overview/bo" not in (b.get("url") or ""):
                continue
            have = load(os.path.join(out, f"{key}.json"), {})
            n = len(b.get("versions") or [])
            # (A note read before its table was kept, 2026-12-03: its PDF alone is read again, once.)
            again = have.get("versions") == n and have.get("note") and "money" not in have
            if have.get("versions") == n and not again:
                continue
            queue.append((-len(b.get("actions") or []), key, n, b["url"].replace("/bill-overview/bo", "/bill-index/bi"),
                          have if again else None))
        queue.sort(key=lambda q: q[:3])
        got = done = 0
        for _, key, n, url, old in queue:
            if time.time() > stop_at or out_of_time():
                break
            if old:
                pdf = get(url.rsplit("/bill-index/", 1)[0] + "/fiscal-notes/" + old["note"], f"{a['year']} {key} fiscal note")
                if isinstance(pdf, bytes) and pdf.startswith(b"%PDF"):
                    old["money"] = fiscal.read(pdf)
                    save(old, os.path.join(out, f"{key}.json"))
                    done += 1
                continue
            body = get(url, f"{a['year']} {key} versions page")
            if not isinstance(body, bytes):
                continue
            notes = sorted(set(re.findall(r'href="(?:\.\./)?fiscal-notes/([\w.-]+-fn\.pdf)"', body.decode("utf-8", "replace"))))
            rec = {"versions": n, "note": "", "summary": "", "read": TODAY.isoformat()}
            if notes:
                pdf = get(url.rsplit("/bill-index/", 1)[0] + "/fiscal-notes/" + notes[-1], f"{a['year']} {key} fiscal note")
                summary = fiscal_summary(pdf_text(pdf) or "") if isinstance(pdf, bytes) else None
                if summary is None:
                    continue  # unreadable: asked again next run
                rec.update(note=notes[-1], summary=summary)
                try:  # the note's section 1 table, for its headline (states/nd/fiscal.py)
                    rec["money"] = fiscal.read(pdf)
                except Exception as e:  # noqa: BLE001
                    print(f"  {key} fiscal note table: {type(e).__name__}", flush=True)
                got += bool(summary)
            os.makedirs(out, exist_ok=True)
            save(rec, os.path.join(out, f"{key}.json"))
            done += 1
        print(f"{a['year']} fiscal notes: {done} bills read now ({got} with a summary), {len(queue) - done} still to read",
              flush=True)


def fiscal_summary(txt):
    """The "3 - Bill and Fiscal Impact Summary" of a fiscal note (pdftotext -layout): "" when the section is empty,
    None when the text isn't a fiscal note. The bill's name and version open it ("HB1145 version 25.0359.05000
    requires ...", "HB 1158 modifies ...") and become "The bill"."""
    m = re.search(r"Bill and Fiscal Impact Summary(.*?)(?:\n\s*\d+\s*-\s*Fiscal Impact Sections|\Z)", txt, re.S | re.I)
    if not m:
        return None
    s = re.sub(r"^.*?limited to\s+300\s+characters\)\.?", "", m.group(1), flags=re.S | re.I)
    s = re.sub(r"(?<=\w)- +(?=\w)", "-", re.sub(r"\s+", " ", s)).strip()
    s = re.sub(r"^(?:Engrossed |Reengrossed )?(?:H|S)(?:B|CR) ?\d+(?: version (?:\d{2}\.\d{4}\.\d{5}|LC# ?[\d.]+))?,?(?= [a-z])",
               "The bill", s)
    s = s.replace("�", "")
    if len(s) < 25 or not re.search(r"[a-z]{3}", s):
        return ""
    return s


def texts(a):
    """texts_<year>.json from the assembly's Title Summaries texts (each bill's paragraphs, joined) and, for bills they
    don't cover, the summary in the bill's latest fiscal note."""
    paras = {}
    for path in sorted(glob.glob(os.path.join(DATA, str(a["year"]), "title_summaries", "*.txt"))):
        with open(path) as f:
            for bill, ps in summary_paragraphs(f.read()).items():
                for p in ps:
                    if p not in paras.setdefault(bill, []):
                        paras[bill].append(p)
    out = {}
    for path in sorted(glob.glob(os.path.join(DATA, str(a["year"]), "fiscal", "*.json"))):
        rec = load(path, {}) or {}
        if rec.get("summary"):
            out[os.path.basename(path)[:-5]] = {"statement": rec["summary"][:TEXT_MAX],
                                                "label": "From the summary in the bill's latest fiscal note."}
    if not paras and not out:
        return
    for bill, ps in paras.items():
        kept, said = [], set()
        for p in ps:
            # "House Bill No. 1361 clarifies ..." -> "The bill clarifies ..." (the page is the bill's own).
            p = re.sub(r"^(House|Senate) Bill No\. \d+(?= [a-z]|, (?:as|which|in) )", "The bill", p)
            # Each title's paragraph repeats the veto or the emergency clause ("This bill was vetoed by the Governor on
            # April 6, 2023, ..."): once is enough.
            parts = []
            for sentence in re.split(r"(?<=\.) (?=[A-Z])", p):
                key = re.sub(r"^This bill", "The bill", sentence)
                if key.startswith("The bill was ") and key in said:
                    continue
                said.add(key)
                parts.append(sentence)
            p = " ".join(parts)
            if not p:
                continue
            if kept and len("\n".join(kept + [p])) > TEXT_MAX:
                break
            kept.append(p)
        statement = "\n".join(kept)
        if len(statement) > TEXT_MAX:  # one long paragraph: cut at a sentence
            cut = statement.rfind(". ", 0, TEXT_MAX)
            statement = statement[:cut + 1] if cut > 0 else statement
        out[bill] = {"statement": statement, "label": "From the Legislative Council's summary of the bill as passed."}
    # A special session's bill is shown as "HBXA1621" (convert.py's special(); 2026-12-10).
    bills = (load(os.path.join(DATA, str(a["year"]), "bills.json"), {}) or {}).get("bills") or {}
    for b in bills.values():
        m = re.fullmatch(r"(HB|SB|HCR|SCR) (\d+)", b.get("name") or "")
        s = re.fullmatch(r"\d{4}(\d\d)", str(b.get("session_id") or ""))
        if m and s and int(s.group(1)) > 1 and m.group(1) + m.group(2) in out:
            out[f"{m.group(1)}X{chr(63 + int(s.group(1)))}{m.group(2)}"] = out.pop(m.group(1) + m.group(2))
    save(out, os.path.join(DATA, f"texts_{a['year']}.json"))
    print(f"{a['year']} texts: {len(out)} bills", flush=True)


MINUTES_HEAD = re.compile(r"^\s*\d{4} (?:HOUSE|SENATE|JOINT) (?:STANDING|CONFERENCE) COMMITTEE MINUTES\s*$")
SECTION_MAX = 1500  # lines of one meeting's minutes kept, at most (a budget division's long meetings)


def minutes_sections(txt):
    """The committee minutes in a bill history's text (pdftotext -layout): each meeting's lines from its heading ("2025
    SENATE STANDING COMMITTEE MINUTES") to its clerk's line ("Audrey Oswald, Committee Clerk"), the next heading or
    SECTION_MAX lines. The rest (testimony, amendments, the bill's versions, reports) is left out."""
    out, keep = [], 0
    for line in txt.replace("\f", "\n").split("\n"):
        if MINUTES_HEAD.match(line):
            keep = SECTION_MAX
        if keep:
            out.append(line.rstrip())
            keep -= 1
            if re.search(r"\bCommittee Clerk\b", line):
                keep = 0
    return "\n".join(out) + "\n" if out else ""


def history_wanted(b):
    """Whether a bill's history is worth reading for its committees' votes: a committee report the tally alone can't
    name everyone in (a no, someone absent, or a do-not-pass recommendation, whose yes votes were against the bill). A
    report "do pass ... 13 0 0" says every member voted yes."""
    for x in b.get("actions") or []:
        t = x.get("description") or ""
        if x.get("category") != "Committee report" or re.match(r"Reported back from conference|Conference committee", t):
            continue
        m = re.search(r"(\d+) (\d+) (\d+)\s*$", t)
        if m and (int(m.group(2)) or int(m.group(3)) or "do not pass" in t):
            return True
    return False


def histories(found):
    """Each bill's Legislative History (the Legislative Council library's PDF, /sites/default/files/resource/69-2025/
    library/hb1001.pdf: the committees' minutes with their roll calls, testimony, amendments, versions; compiled after
    the session) for the committee votes by member: each bill once, its minutes' text into <year>/minutes/HB1001.txt.
    Not yet compiled (a 404): asked again weekly while the assembly is live, monthly after. Extras: nothing here counts as
    missing. At most HISTORY_MB a run: the files are large (median 3.5 MB, budgets to 56 MB; about 7 GB an assembly)."""
    if not PDFTOTEXT:
        print("histories: no pdftotext (poppler-utils); skipped", flush=True)
        return
    got = size = 0
    for a in found:
        folder = os.path.join(DATA, str(a["year"]))
        path = os.path.join(folder, "minutes.json")
        seen = load(path, {})  # "HB1001" -> {"read": day, "meetings": n} or {"gone": day}
        bills = (load(os.path.join(folder, "bills.json"), {}) or {}).get("bills") or {}
        todo = []
        for b in bills.values():
            m = re.fullmatch(r"(HB|SB|HCR|SCR) (\d+)", (b.get("name") or "").strip())
            if not m or not history_wanted(b):
                continue
            key = m.group(1) + m.group(2)
            s = seen.get(key) or {}
            if s.get("read") and os.path.exists(os.path.join(folder, "minutes", f"{key}.txt")):
                continue
            if s.get("gone") and not stale(s["gone"], WEEKLY if a["live"] else 30):
                continue
            todo.append(key)
        done = 0
        for key in todo:
            if out_of_time() or size > HISTORY_MB * 1e6:
                break
            body, _ = request(f"{SITE}/sites/default/files/resource/{a['key']}/library/{key.lower()}.pdf", f"history {key}")
            if body is GONE:
                seen[key] = {"gone": TODAY.isoformat()}
                continue
            if not isinstance(body, bytes):
                continue
            size += len(body)
            txt = pdf_text(body)
            if txt is None:
                print(f"history {key}: unreadable", flush=True)
                continue
            mins = minutes_sections(txt)
            os.makedirs(os.path.join(folder, "minutes"), exist_ok=True)
            with open(os.path.join(folder, "minutes", f"{key}.txt.tmp"), "w") as f:
                f.write(mins)
            os.replace(os.path.join(folder, "minutes", f"{key}.txt.tmp"), os.path.join(folder, "minutes", f"{key}.txt"))
            seen[key] = {"read": TODAY.isoformat(), "meetings": sum(1 for x in mins.split("\n") if MINUTES_HEAD.match(x))}
            got += 1
            done += 1
            if done % 25 == 0:
                save(seen, path)
        if os.path.isdir(folder):
            save(seen, path)
        left = len(todo) - done
        if todo:
            print(f"{a['year']} histories: {done} read, {left} to go", flush=True)
    print(f"histories: {got} read, {round(size / 1e6)} MB", flush=True)


VIDEO_PAGES = int(os.environ.get("ND_VIDEO_PAGES") or 150)  # bills' video pages read a run, at most (bill_videos())


def video_rows(page):
    """A bill's video page (/assembly/69-2025/regular/bill-video/bv1001.html) -> [["2025-01-17", "House Appropriations -
    Education and Environment Division", clip address]]: each row a clip that starts at the bill (its date, time,
    legislative day, chamber or committee, description, and a "Watch video" button whose data-source-url is the clip on
    video.ndlegis.gov: ...Dispatcher.aspx?...&ContentEntityId=32263&MediaStart=2025-01-17T08:33:28-06:00). A floor day has a
    clip for each speaker: only the first of each day and chamber or committee is kept."""
    out, seen = [], set()
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page or "", re.S):
        u = re.search(r'data-source-url="(https?://video\.ndlegis\.gov/[^"]+)"', row)
        cells = [text(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        day = re.search(r"MediaStart=(\d{4}-\d\d-\d\d)", html.unescape(u.group(1))) if u else None
        if not u or not day or len(cells) < 4 or not re.match(r"(House|Senate|Joint)\b", cells[3]):
            continue
        key = (day.group(1), cells[3])
        if key not in seen:
            seen.add(key)
            out.append([day.group(1), cells[3], html.unescape(u.group(1))])
    return out


def bill_videos(found):
    """Each bill's video page (2026-12-03: the bills' "Video" links), read when its actions changed since the last read
    (or never read), into <year>/videos.json: {"HB1001": {"sig": its actions' count and last day, "rows": video_rows()}}.
    The page's address is the one the API names (`video_url`, written without the "/" after ndlegis.gov). At most
    VIDEO_PAGES a run, the newest assembly first; a 404 (no page) is kept as no rows."""
    got = 0
    for a in found:
        folder = os.path.join(DATA, str(a["year"]))
        path = os.path.join(folder, "videos.json")
        seen = load(path, {}) or {}
        bills = (load(os.path.join(folder, "bills.json"), {}) or {}).get("bills") or {}
        changed = False
        for b in bills.values():
            m = re.fullmatch(r"(HB|SB|HCR|SCR) (\d+)", (b.get("name") or "").strip())
            acts = b.get("actions") or []
            if not m or not acts:
                continue
            key, sig = m.group(1) + m.group(2), f"{len(acts)}:{max((x.get('date') or '') for x in acts)}"
            if (seen.get(key) or {}).get("sig") == sig:
                continue
            if got >= VIDEO_PAGES or out_of_time():
                break
            url = (b.get("video_url") or "").replace("ndlegis.govassembly", "ndlegis.gov/assembly")
            if not re.match(r"https://ndlegis\.gov/assembly/[\w-]+/\w+/bill-video/bv\d+\.html$", url):
                url = f"{SITE}/assembly/{a['key']}/regular/bill-video/bv{m.group(2)}.html"
            body, _ = request(url, f"video {key}")
            got += 1
            if body is GONE:
                seen[key] = {"sig": sig, "rows": []}
            elif isinstance(body, bytes):
                seen[key] = {"sig": sig, "rows": video_rows(body.decode("utf-8", "replace"))}
            else:
                continue
            changed = True
        if changed:
            save(seen, path)
    print(f"bill videos: {got} pages read", flush=True)


# Floor calendars (states/floorcal.py): the Legislative Council posts each house's "Today's Calendar" for every
# legislative day as a text PDF, listed on /assembly/69-2025/regular/calendar-reports/calendar-reports.html
# (hr-calendar-report-35.pdf, sr-...; robots.txt is Drupal's stock file, no crawl delay): "House Calendar  Day 35 /
# Today's Calendar / March 7, 2025", then orders of business ("6th Order • Consideration of Amendments", "14th Order •
# Second Reading of Other Chamber Bills", "10th Order • Consent Calendar" ...), each a table of bills ("A    SB 2057
# 25.8031.02001 ...").
def calendar_report(text):
    """(house, day, [[order, [bills]]]) of a calendar report's text, or None."""
    m = re.search(r"\b(House|Senate) Calendar\b.*?Today's Calendar\s*\n\s*(\w+ \d{1,2}, \d{4})", text or "", re.S)
    if not m:
        return None
    try:
        day = datetime.strptime(m.group(2), "%B %d, %Y").date().isoformat()
    except ValueError:
        return None
    out, cur = [], None
    for ln in text[m.end():].splitlines():
        o = re.match(r"\s*(\d+\w\w Order\s*\W\s*.+?)\s*$", ln)
        if o:
            name = re.sub(r"\s+", " ", o.group(1))
            cur = next((x for x in out if x[0] == name), None)  # (the report prints its orders twice)
            if cur is None:
                cur = [name, []]
                out.append(cur)
            continue
        b = re.match(r"^\s*(?:A\s+)?(HB|SB)\s+(\d{4})\b", ln)
        if b and cur is not None and f"{b.group(1)}{b.group(2)}" not in cur[1]:
            cur[1].append(f"{b.group(1)}{b.group(2)}")
    return m.group(1), day, [x for x in out if x[1]]


def calendar_reports(a, folder):
    """In an odd year's session (January to May), the assembly's list of calendar reports (one request) and each listed
    report not read yet, into <folder>/floor.json {file: [house, day, orders]} (a report's day is its own; kept a week)."""
    if a["year"] % 2 == 0 or a["year"] != TODAY.year or not 1 <= TODAY.month <= 5:
        return
    base = f"{SITE}/assembly/{a['key']}/regular/calendar-reports/"
    body, _ = request(base + "calendar-reports.html", f"{a['year']} calendar reports")
    if not isinstance(body, bytes):
        return
    path = os.path.join(folder, "floor.json")
    have = {k: v for k, v in (load(path, {}) or {}).items() if v[1] >= (TODAY - timedelta(days=7)).isoformat()}
    names = list(dict.fromkeys(re.findall(r'href="\./([hs]r-calendar-report-\d+\.pdf)"', body.decode("utf-8", "replace"))))
    known = set(have) | set((load(path + ".seen", []) or []))
    for name in sorted(names, key=lambda n: -int(re.sub(r"\D", "", n)))[:6]:  # the newest
        if name in known:
            continue
        pdf, _ = request(base + name, f"{a['year']} {name}")
        if not isinstance(pdf, bytes):
            continue
        got = calendar_report(pdf_text(pdf) or "")
        if got:
            have[name] = list(got)
        known.add(name)
    save(have, path)
    save(sorted(known), path + ".seen")


def begun(a):
    """Whether an assembly has convened (the first Tuesday after January 3 of its first year). One listed earlier, with
    prefiled bills, is read when it's there but never holds North Dakota off the site."""
    y = a["year"]
    return TODAY >= date(y, 1, 4 + (1 - date(y, 1, 4).weekday()) % 7)


def missing(a, seen):
    """What of this assembly was never downloaded (a failed re-read with a last copy, or a 404 for something not
    published yet, doesn't count)."""
    folder = os.path.join(DATA, str(a["year"]))
    state = load(os.path.join(folder, "state.json"), {})
    absent = state.get("absent") or {}
    if not os.path.exists(os.path.join(folder, "bills.json")):
        return [] if "bills" in absent else [f"{a['year']}:bills"]
    out = [f"{a['year']}:{f}" for f in FILES if not os.path.exists(os.path.join(folder, f"{f}.json")) and f not in absent]
    if not os.path.exists(os.path.join(folder, "leaders.json")) and not state.get("leaders_absent"):
        out.append(f"{a['year']}:leaders")
    if not os.path.exists(os.path.join(folder, "chapters.json")) and not state.get("chapters_absent"):
        out.append(f"{a['year']}:chapters")
    members = (load(os.path.join(folder, "members.json"), {}) or {}).get("members") or []
    if any(slug_of(m) and not seen.get(slug_of(m), {}).get("gone")
           and not os.path.exists(os.path.join(MEMBERS, f"{slug_of(m)}.json")) for m in members):
        out.append(f"{a['year']}:contacts")
    return out


def main():
    os.makedirs(DATA, exist_ok=True)
    # Before the first copy, a run cut off without its summary leaves this, so a partial copy isn't published.
    if not ONLY and not any(name.isdigit() for name in os.listdir(DATA)):
        with open(MARKER, "w") as f:
            f.write("running\n")
    refused = False
    found = []
    try:
        found = assemblies()
        read = []
        for a in found:  # the newest first
            if out_of_time():
                break
            folder = os.path.join(DATA, str(a["year"]))
            state = load(os.path.join(folder, "state.json"), {})
            has_bills = data_files(a, folder, state)
            if has_bills:
                leaders(a, folder, state)
                chapters(a, folder, state)
                read.append(a)
            if os.path.isdir(folder):
                save(state, os.path.join(folder, "state.json"))
        # The next assembly's members, sitting from December 1 of the election year, before the API lists them
        # (roster(); states/nd/contacts.py makes them the contacts of that assembly).
        sitting = []
        nxt = None if ONLY else next_assembly(found, read)
        if nxt and not out_of_time():
            folder = os.path.join(DATA, str(nxt["year"]))
            state = load(os.path.join(folder, "state.json"), {})
            sitting = roster(nxt, folder, state)
            if sitting:
                leaders(nxt, folder, state)
            if os.path.isdir(folder):
                save(state, os.path.join(folder, "state.json"))
        bios(read, sitting)
        title_summaries(read)
        try:
            fiscal_notes(read)
        except Refused:
            raise
        except Exception as e:  # never holds North Dakota back
            print(f"fiscal notes: failed ({type(e).__name__}: {e})", flush=True)
        histories(read)
        try:  # each bill's video page (never holds North Dakota back)
            bill_videos(read)
        except Refused:
            raise
        except Exception as e:
            print(f"bill videos: failed ({type(e).__name__}: {e})", flush=True)
        try:  # the floor's daily calendars (never holds North Dakota back)
            for a in read[:1]:
                calendar_reports(a, os.path.join(DATA, str(a["year"])))
        except Refused:
            raise
        except Exception as e:
            print(f"calendar reports: failed ({type(e).__name__}: {e})", flush=True)
        try:  # the governor's veto messages in the Session Laws' Vetoed Measures (states/nd/vetoes.py)
            from states.nd import vetoes
            vetoes.fetch(found, request, GONE, NOT_MODIFIED)
        except Refused:
            raise
        except Exception as e:  # never holds North Dakota back
            print(f"vetoed measures: failed ({type(e).__name__}: {e})", flush=True)
    except Refused as e:
        print(f"Stopped: the server refused a request ({e})", flush=True)
        refused = True
    for a in found:
        texts(a)
    gaps = [g for a in found if begun(a) for g in missing(a, load(BIOS, {}))]
    if not found:
        gaps.append("assemblies")
    sizes = []
    for a in found:
        folder = os.path.join(DATA, str(a["year"]))
        bills = (load(os.path.join(folder, "bills.json"), {}) or {}).get("bills") or {}
        votes = (load(os.path.join(folder, "roll_call.json"), {}) or {}).get("roll_call") or []
        if bills:
            sizes.append(f"{a['year']} {len(bills)} bills, {len(votes)} roll calls")
    print(f"run: {STATS['requests']} requests ({STATS['unchanged']} unchanged), {round((time.time() - START) / 60, 1)} min"
          + (f"; {'; '.join(sizes)}" if sizes else "")
          + ("; stopped at the time limit" if out_of_time() else "")
          + ("; refused" if refused else "")
          + (f"; request failures {dict(FAILS)}" if FAILS else "; no request failures")
          + (f"; still missing: {' '.join(gaps)}" if gaps else "; nothing missing"), flush=True)
    if ONLY:
        return
    # Left while data that was never downloaded is missing, so a partial first copy isn't published (not for a new
    # Assembly with nothing listed yet: states/window.py).
    gaps = W.not_yet(gaps, DATA)
    if gaps:
        with open(MARKER, "w") as f:
            f.write(" ".join(gaps) + "\n")
    elif os.path.exists(MARKER):
        os.remove(MARKER)


if __name__ == "__main__":
    main()

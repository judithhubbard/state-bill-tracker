#!/usr/bin/env python3
"""Download Ohio's bills from the Legislative Service Commission's API (https://search-prod.lis.state.oh.us/api/v2/; see
the oh-data-sources memory: in October 2026 the legislature's, House's and Senate's websites turned automated requests
away; the House's and Senate's answer the project's agent since, below).

- Each General Assembly's legislation list (one call: every bill with its sponsors, co-sponsors and subjects); House
  and Senate bills, and the joint resolutions that propose constitutional amendments (short titles "CA: ..."; not the
  ones applying to Congress for a convention or confirming an appointment). Other resolutions are left out.
- For each bill, into data/oh/<session>/bills/<HB1>.json: its versions (as introduced, as reported, as passed, as
  enrolled: titles, dates sent to and signed by the governor) and its actions (each with its votes, member by member).
  Versions are read again when the bill's entry in the list changes, its actions change, or it waits on enrollment or
  the governor (the entry's revno doesn't change for either); the current General Assembly's actions every run
  (an action like a referral doesn't change the list); a finished one's once. Three requests at a time.
- The legislators, committees with their members, the next three weeks' committee meetings (agendas) and the House and
  Senate floor calendars dated today or later (floor_calendars(): two index requests a run, a PDF when one is new).
- Legislators' emails aren't in the API: Open States' public-domain file (data.openstates.org, copied from the
  official sites), decided 2026-10-31. Their office phones and addresses: each member's page on ohiohouse.gov or
  ohiosenate.gov (`member_pages()`, approved by the owner 2026-11-22), each read once a week at most. Their photos and
  those pages' addresses: the House and Senate directories on www.legislature.ohio.gov (`directory()`, two pages a run,
  2026-12-29).
- The Legislative Service Commission's bill analyses on www.legislature.ohio.gov, for "What it does"
  (states/oh/analyses.py; a bounded number each run).
- The governor's veto messages, the "Veto Message" PDFs on vetoed bills' documents pages, read once by OCR
  (states/oh/vetoes.py).
- The texts as introduced of bills whose long title one bill of the other house shares, hashed, for joining identical
  House and Senate bills (states/oh/twintext.py; at most 4 minutes a run).
- The texts of each version of the bills with more than one, for "What changed since it was introduced"
  (states/oh/version_diffs.py; at most 8 minutes a run).
Usage: python3 states/oh/fetch.py [first_year]   (default 2021)
"""
import html, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.oh import profile as P
from states import window as W
import openstates_people as OP

API = "https://search-prod.lis.state.oh.us/api/v2"
FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 2021
TODAY = datetime.now(ZoneInfo(P.TIMEZONE)).date()
CURRENT = P.session_of(TODAY.year)
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
INCOMPLETE = set()
START = time.time()
# Light history (states/oh/light.py) sets LIGHT: the 131st-133rd's API answers some records with an empty body (HTTP 200,
# no JSON: HB 157 of the 131st's versions, HB 556's versions and actions), read as "none" (EMPTY) instead of a failure
# (the converter then takes the title and sponsors from the list's entry); and the 132nd's legislation list answers 500
# every time (2026-11-25), so its bills are found by number (enumerate_bills()).
LIGHT = False
EMPTY = ""
PREFETCHED = {}


def get(url, raw=False):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            if LIGHT and not raw and not body.strip():
                return EMPTY
            return body if raw else json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(5 * (attempt + 1))
        except Exception:
            time.sleep(5 * (attempt + 1))
    return False  # failed


def save(path, data):
    json.dump(data, open(path + ".tmp", "w"), ensure_ascii=False)
    os.replace(path + ".tmp", path)


def wanted(i):
    """A House or Senate bill, or a joint resolution proposing a constitutional amendment ("CA: Require 60% vote ...")."""
    num = i.get("number", "")
    if num[:2] in ("hb", "sb") and num[2:].isdigit():
        return True
    return num[:3] in ("hjr", "sjr") and num[3:].isdigit() and bool(re.match(r"CA\s*:", i.get("short_title") or ""))


def waiting(versions, actions):
    """Whether a bill has passed both houses (or one house agreed to the other's changes) and the governor's decision
    isn't in yet: no signing or effective date on the enrolled version, no veto receipt."""
    acts = [a.get("action") or "" for a in actions]
    if any(re.search(r"veto receipt", a, re.I) for a in acts):
        return False
    en = next((v for v in versions if v.get("version_id") == "EN"), None)
    if en and (en.get("governor_signed_date") or en.get("effective_date")):
        return False
    houses = {a.get("chamber") for a in actions if re.match(r"Passed", a.get("action") or "")}
    return bool(en) or len(houses) == 2 or any(re.match(r"Concurred|Conference report agreed", a) for a in acts)


def enumerate_bills(base, gap=25):
    """The General Assembly's bills found by number (HB 1, 2, ... until `gap` numbers in a row don't exist: "[]"), when its
    list fails: list entries made from each bill's latest version, which session() then uses (PREFETCHED)."""
    items = []
    for kind in ("hb", "sb", "hjr", "sjr"):
        n, misses = 0, 0
        while misses < gap:
            n += 1
            d = get(f"{base}/legislation/{kind}{n}/")
            if d == [] or d is None or d is False:
                misses += 1
                continue
            misses = 0
            top = d[-1] if isinstance(d, list) and d else {}
            num = f"{kind}{n}"
            items.append({"number": num, "short_title": top.get("short_title") or "", "sponsors": top.get("sponsors") or [],
                          "cosponsors": top.get("cosponsors") or [], "revno": top.get("revno") or "found by number"})
            PREFETCHED[num.upper()] = d if isinstance(d, list) else []
    print(f"{base.rsplit('_', 1)[-1]}: no legislation list; {len(items)} bills found by number", flush=True)
    return items


def session(session):
    ga = P.assembly_of(session)
    base = f"{API}/general_assembly_{ga}"
    folder = os.path.join(P.DATA, str(session))
    os.makedirs(os.path.join(folder, "bills"), exist_ok=True)
    items = get(f"{base}/legislation/")
    if not items and LIGHT:
        listed = os.path.join(folder, "legislation.json")
        items = json.load(open(listed)) if os.path.exists(listed) else enumerate_bills(base)
    if not items:
        print(f"{session}: no legislation list (the API didn't answer, or no bills yet); kept the last copy")
        # Only a list never read holds the state off, and not a new General Assembly's in its first two months (the
        # API answers 500 for one it hasn't set up, and bills are introduced only after it convenes).
        if not os.path.exists(os.path.join(folder, "legislation.json")) \
                and not (session == CURRENT and TODAY < TODAY.replace(year=session, month=3, day=1)):
            INCOMPLETE.add(session)
        return
    bills = {i["number"].upper(): i for i in items if wanted(i)}
    save(os.path.join(folder, "legislation.json"), list(bills.values()))
    path = os.path.join(folder, "revs.json")
    try:
        revs = json.load(open(path))
    except (OSError, ValueError):
        revs = {}
    live = session >= CURRENT
    # The General Assembly just ended, until April: its last bills reach the governor in January, and the list's revno
    # may not change for that, so bills still waiting on enrollment or the governor are read again.
    ending = session == CURRENT - 2 and TODAY < TODAY.replace(year=CURRENT, month=4, day=1)

    def one(b):
        f = os.path.join(folder, "bills", f"{b}.json")
        old = json.load(open(f)) if os.path.exists(f) else None
        rev = str(bills[b].get("revno"))
        if old and not live and revs.get(b) == rev \
                and not (ending and waiting(old["versions"], old.get("actions") or [])):
            return b, True  # a finished General Assembly's bill, unchanged
        actions = get(f"{base}/legislation/{b.lower()}/actions/")
        if b in PREFETCHED and actions is not False:  # (the 132nd's: versions read while finding the bills by number)
            save(f, {"versions": PREFETCHED.pop(b) or [], "actions": actions if isinstance(actions, list) else []})
            return b, True
        # The list's revno doesn't change when a bill is enrolled or sent to the governor (HB 13 of the 136th: enrolled
        # and sent 2026-11-17, revno unchanged since its Senate committee report), so versions are read again when the
        # entry changes, when the actions changed, or while the bill waits on enrollment or the governor.
        fresh = old and revs.get(b) == rev and actions is not False and actions == old.get("actions") \
            and not waiting(old["versions"], old.get("actions") or [])
        versions = old["versions"] if fresh else get(f"{base}/legislation/{b.lower()}/")
        if versions is False:
            if not (LIGHT and actions is not False):
                return b, False
            # Light history: a few of the 131st's bills fail on their versions every time (999 of 1,003 read, three
            # passes, 2026-11-29); kept like an empty answer (title and sponsors from the list's entry), marked.
            print(f"{session}: {b}: versions failed; kept with the list's entry", flush=True)
            save(f, {"versions": [], "actions": actions or [], "versionsMissing": True})
            return b, True
        if actions is False:
            # The server fails on a few bills' actions every time (HB 178 of the 134th): keep the last copy, else the
            # versions alone, marked, so one broken record doesn't hold up the whole download.
            if old and old.get("actions"):
                actions = old["actions"]
            else:
                save(f, {"versions": versions or [], "actions": [], "actionsMissing": True})
                return b, True
        save(f, {"versions": versions or [], "actions": actions or []})
        return b, True

    got = 0
    with ThreadPoolExecutor(3) as pool:
        for k, (b, ok) in enumerate(pool.map(one, sorted(bills))):
            if ok:
                revs[b] = str(bills[b].get("revno"))
                got += 1
            if k % 300 == 299:
                save(path, revs)
    save(path, revs)
    # A bill whose refresh failed keeps its last copy (and is asked again next run); only bills never read count.
    if any(not os.path.exists(os.path.join(folder, "bills", f"{b}.json")) for b in bills):
        INCOMPLETE.add(session)
    print(f"{session}: {got} of {len(bills)} bills read")

    # Legislators and committees (with members for the current General Assembly).
    for name in ("legislators", "committees"):
        data = get(f"{base}/{name}/")
        if data:
            save(os.path.join(folder, f"{name}.json"), data)
    if live and os.path.exists(os.path.join(folder, "committees.json")):  # a new General Assembly's may not be listed yet
        members = {}
        for c in json.load(open(os.path.join(folder, "committees.json"))):
            m = get(f"https://search-prod.lis.state.oh.us{c['link']}members/") if c.get("link") else None
            if m:
                members[c["lpid"]] = m
        save(os.path.join(folder, "committee_members.json"), members)


def specials():
    """The special sessions the API lists ("general_assembly_135_special_1", May 2024; its bills numbered from HB 1 again),
    each into data/oh/2023-s1/ (legislation.json, bills/, special.json). One request a run; a session is read until 60 days
    after its last step, then not again. Nothing here holds Ohio back."""
    for s in get(f"{API}/") or []:
        m = re.fullmatch(r"general_assembly_(\d+)_special_(\d)", s.get("id") or "")
        if not m or 2 * int(m[1]) + 1753 < FIRST:
            continue
        session, k = 2 * int(m[1]) + 1753, int(m[2])
        folder = os.path.join(P.DATA, f"{session}-s{k}")
        mark = os.path.join(folder, "special.json")
        if os.path.exists(mark) and json.load(open(mark)).get("done"):
            continue
        base = f"{API}/{s['id']}/legislation"
        bills = {i["number"].upper(): i for i in get(f"{base}/") or [] if wanted(i)}
        # (Not a regular session's bill the special session took up: HB 271 of the 135th, passed by the Senate in May 2024.)
        try:
            regular = {i["number"].upper() for i in json.load(open(os.path.join(P.DATA, str(session), "legislation.json")))
                       if int(re.sub(r"[^0-9]", "", i["number"])) > 50}
        except (OSError, ValueError):
            regular = set()
        bills = {b: i for b, i in bills.items() if b not in regular}
        if not bills:
            continue
        os.makedirs(os.path.join(folder, "bills"), exist_ok=True)
        save(os.path.join(folder, "legislation.json"), list(bills.values()))
        last, missed = "", 0
        for b in bills:
            versions, actions = get(f"{base}/{b.lower()}/"), get(f"{base}/{b.lower()}/actions/")
            if not isinstance(versions, list) or not isinstance(actions, list):
                missed += 1  # the last copy stays
                continue
            save(os.path.join(folder, "bills", f"{b}.json"), {"versions": versions, "actions": actions})
            last = max([last] + [(a.get("occurred") or "")[:10] for a in actions])
        save(mark, {"id": s["id"], "k": k, "done": not missed and "" < last < (TODAY - timedelta(days=60)).isoformat()})
        print(f"{session}: special session {k}: {len(bills)} bills ({missed} not read), the last step {last}", flush=True)


def agendas(session):
    """Bills on committee agendas from yesterday to three weeks ahead: bill -> [["House Finance", "2026-01-20T09:30"], ...].
    Each meeting's agenda summary lists its bills ("H. R. No. 14, H. B. No. 148")."""
    base = f"{API}/general_assembly_{P.assembly_of(session)}"
    try:
        names = {c["lpid"]: f"{c['chamber']} {c['name']}" for c in json.load(open(os.path.join(P.DATA, str(session), "committees.json")))}
    except (OSError, ValueError):
        names = {}
    out, n, last = {}, 0, (TODAY + timedelta(days=21)).isoformat()
    for house in ("house", "senate"):
        meets = get(f"{base}/committees/meetings/{house}/{(TODAY - timedelta(days=1)).isoformat()}") or []
        for m in meets:
            when = m.get("meeting_date") or ""
            if m.get("canceled") or not when or when > last:
                continue
            n += 1
            name = names.get(m.get("committee_lpid"), house.title())
            for kind, jr, num in re.findall(r"\b([HS])\. (B|J\. R)\. No\. (\d+)", m.get("agenda_summary") or ""):
                key = f"{kind}{'JR' if jr != 'B' else 'B'}{num}"
                entry = [name, f"{when}T{m.get('meeting_time') or '00:00'}"]
                if entry not in out.setdefault(key, []):
                    out[key].append(entry)
    save(os.path.join(P.DATA, str(session), "agendas.json"), out)
    print(f"agendas: {len(out)} bills on {n} meetings")


def floor_calendars(session, since=None, folder=None):
    """Floor calendars (the House and Senate calendars' "Bills for Third Consideration"), into <session>/floor.json:
    {calendar name ("house_calendar_11182026_02"): {"revno", "house", "when", "bills": ["HB391", ...]}}. Each house's
    index is one request a run; a calendar (a PDF, read with pdftotext) is downloaded only when it's dated today or later
    and its revno is new (a reissue is a new name, _02). Calendars over a month old are dropped from the file. The Senate
    Rules calendar isn't a floor calendar."""
    since = since or TODAY.isoformat()
    folder = folder or os.path.join(P.DATA, str(session))
    path = os.path.join(folder, "floor.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    base = f"{API}/general_assembly_{P.assembly_of(session)}/calendars"
    cut = (TODAY - timedelta(days=30)).isoformat()
    out = {k: v for k, v in have.items() if v["when"][:10] >= min(cut, since)}
    for house in ("house", "senate"):
        index = get(f"{base}/{house}/")
        if not isinstance(index, list):
            print(f"floor calendars: no {house} index; kept the last copy")
            continue
        # The newest version of each day's calendar (house_calendar_11182026_01, then _02).
        newest = {}
        for c in index:
            m = re.match(r".*/((house|senate)_calendar_(\d\d)(\d\d)(\d{4})_(\d+))\.html$", c.get("apn") or "")
            if not m or c.get("date", "") < since:
                continue
            day = f"{m[5]}-{m[3]}-{m[4]}"
            if day not in newest or int(m[6]) > int(newest[day][0].rsplit("_", 1)[1]):
                newest[day] = (m[1], c)
        for day, (name, c) in newest.items():
            for k in [k for k in out if k.rsplit("_", 1)[0] == name.rsplit("_", 1)[0] and k != name]:
                del out[k]  # (an earlier version of the same day's calendar)
            if name in out and out[name]["revno"] == c.get("revno"):
                continue
            pdf = get(f"{base}/{name}/", raw=True)
            if not pdf:
                continue
            open(path + ".pdf", "wb").write(pdf)
            text = subprocess.run(["pdftotext", "-layout", path + ".pdf", "-"], capture_output=True, text=True).stdout
            os.remove(path + ".pdf")
            m = re.search(r"\b[A-Z]+DAY\s*-\s*([A-Z]+ \d+, \d{4})(?:\s*-\s*(\d+:\d\d [AP]M))?", text)
            when = f"{day}T00:00"
            if m and m[2]:
                when = f"{day}T{datetime.strptime(m[2], '%I:%M %p').strftime('%H:%M')}"
            bills = []
            for kind, jr, num in re.findall(r"(?m)^\s*(?:(?:Am|Sub)\.\s+)*([HS])\.\s+(B|J\.\s*R)\.\s+No\.\s+(\d+)\s+[–-]", text):
                b = f"{kind}{'JR' if jr != 'B' else 'B'}{num}"
                if b not in bills:
                    bills.append(b)
            out[name] = {"revno": c.get("revno"), "house": "House" if house == "house" else "Senate", "when": when, "bills": bills}
            print(f"floor calendar {name}: {len(bills)} bills")
            time.sleep(1)
    save(path, out)


def people():
    body = OP.download("oh")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
    if body and body.startswith(b"id,"):
        open(os.path.join(P.DATA, "openstates_people.csv"), "wb").write(body)


DIRECTORY = os.path.join(P.DATA, "directory.json")
SITE = "https://www.legislature.ohio.gov"


def directory():
    """The House's and Senate's member directories on www.legislature.ohio.gov (members/house-directory and
    members/senate-directory; robots.txt allows everything), as {"H:70": {"name", "url", "image"}}: each member's page and
    photo, two requests a run. (2026-12-29: Open States' photo and page addresses for 11 members had moved, from
    "brian-e-lampton" to "brian-lampton", and answered 404 and an error page.) The last copy stands when either fails."""
    out = {}
    for h, page, least in (("H", "house-directory", 80), ("S", "senate-directory", 25)):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{SITE}/members/{page}", headers={"User-Agent": AGENT}), timeout=60) as r:
                body = r.read().decode("utf-8", "replace")
        except Exception as e:
            print(f"directory: {page}: {e}; the last copy stands")
            return
        n = 0
        for card in body.split('class="media-container')[1:]:
            a = re.search(r'href="(https?://[^"]+/members/[a-z0-9-]+)/?"\s+aria-label="([^"]+)"', card)
            d = re.search(r"District (\d+)", card)
            img = re.search(r"background-image:url\(['\"]?(/assets/people/[^)'\"]+)", card)  # (not a stand-in picture)
            if a and d:
                out[f"{h}:{int(d.group(1))}"] = {"name": html.unescape(a.group(2)), "url": re.sub(r"^https?://(?:www\.)?", "https://www.", a.group(1)),
                                                 "image": urllib.parse.urljoin(SITE + "/", img.group(1)) if img else None}
                n += 1
        if n < least:
            print(f"directory: {page}: only {n} members read; the last copy stands")
            return
    save(DIRECTORY, out)
    print(f"directory: {len(out)} members, {sum(1 for v in out.values() if v['image'])} with a photo")


PAGES = os.path.join(P.DATA, "member_pages.json")
PAGES_PER_RUN, PAGE_GAP, PAGE_DAYS = 50, 3, 7


def read_page(body):
    """The Columbus office's phones and address from a member page's info bar (House: "Phone: (614) 644-6034" and a
    "Fax:" line; Senate: a "Phone" label above the number)."""
    bar = body.split("member-info-bar", 1)[-1].split("</section>", 1)[0]
    text = lambda h: [x for x in (re.sub(r"\s+", " ", y).strip() for y in re.split(r"<[^>]+>", h.replace("&nbsp;", " "))) if re.search(r"\w", x)]
    lines = text(bar)
    phones, office = [], ""
    for i, line in enumerate(lines):
        for n in re.findall(r"\(\d{3}\)\s*\d{3}-\d{4}", line):
            n = re.sub(r"\s+", " ", n)
            if "fax" not in line.lower() and not (i and lines[i - 1].lower() == "fax") and n not in phones:
                phones.append(n)
    for module in bar.split("member-info-bar-module")[1:]:  # the address: its module's lines up to the city
        ls = text(module.rsplit("<", 1)[0])  # less the next module's "<div class='"
        end = next((i for i, x in enumerate(ls) if re.match(r"Columbus,? O(hio|H)\.? +432\d\d", x)), None)
        if end is not None:
            office = ", ".join(x for x in ls[:end + 1] if x != "Address")
            break
        if ls[:1] == ["Address"] and len(ls) > 1:  # some senators' list no city: "Senate Building, 1 Capitol Square, ..."
            office = ", ".join(ls[1:] + ["Columbus, OH 43215"])
            break
    return {"phones": phones, "office": office}


def member_pages():
    """Each current member's page on ohiohouse.gov or ohiosenate.gov, for the office phone the API and Open States lack
    (robots.txt allows everything; checked from a GitHub runner 2026-11-22 with AGENT). One page per member, read again
    after PAGE_DAYS days, at most PAGES_PER_RUN a run, PAGE_GAP seconds apart. A refusal (403, 429) stops the run's
    reading, and the last copies stand."""
    import csv
    from states.oh.contacts import page_of
    try:
        rows = list(csv.DictReader(open(os.path.join(P.DATA, "openstates_people.csv"), encoding="utf-8")))
    except OSError:
        return
    try:
        pages = json.load(open(PAGES))
    except (OSError, ValueError):
        pages = {}
    try:  # (the directory's addresses, else Open States')
        urls = {v["url"] for v in json.load(open(DIRECTORY)).values()}
    except (OSError, ValueError):
        urls = {u for u in map(page_of, rows) if u}
    due = sorted((u for u in urls if (pages.get(u) or {}).get("read", "") <= str(TODAY - timedelta(days=PAGE_DAYS))),
                 key=lambda u: (pages.get(u) or {}).get("read", ""))[:PAGES_PER_RUN]
    got = 0
    for u in due:
        time.sleep(PAGE_GAP)
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT}), timeout=60) as r:
                body = r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            print(f"member pages: {u} answered {e.code}" + ("; stopping" if e.code in (403, 429) else ""))
            if e.code in (403, 429):
                break
            continue
        except Exception as e:
            print(f"member pages: {u}: {e}")
            continue
        pages[u] = {"read": str(TODAY), **read_page(body)}
        got += 1
    pages = {u: v for u, v in pages.items() if u in urls}  # members who left
    save(PAGES, pages)
    print(f"member pages: {got} read, {len(pages)} of {len(urls)} on file, "
          f"{sum(1 for v in pages.values() if v['phones'])} with a phone")


def begun(session):
    """Whether a General Assembly has convened (the first Monday of January of its first year)."""
    jan = TODAY.replace(year=session, month=1, day=1)
    return TODAY >= jan.replace(day=1 + (0 - jan.weekday()) % 7)


def main():
    os.makedirs(P.DATA, exist_ok=True)
    for s in range(FIRST, CURRENT + 1, 2):
        session(s)
    try:
        specials()
    except Exception as e:  # never fails the run
        print(f"special sessions: not read ({type(e).__name__}: {e})")
    agendas(CURRENT)
    floor_calendars(CURRENT)
    people()
    directory()
    member_pages()
    try:  # the Legislative Service Commission's analyses, for "What it does" (bounded each run; never fails the run)
        from states.oh import analyses
        analyses.fetch([s for s in range(CURRENT, FIRST - 1, -2) if os.path.isdir(os.path.join(P.DATA, str(s), "bills"))],
                       TODAY)
    except Exception as e:
        print(f"analyses: {type(e).__name__}: {e}")
    try:  # the governor's veto messages, each read once by OCR (states/oh/vetoes.py; never fails the run)
        from states.oh import vetoes
        vetoes.fetch([s for s in range(CURRENT, FIRST - 1, -2) if os.path.isdir(os.path.join(P.DATA, str(s), "bills"))])
    except Exception as e:
        print(f"veto messages: not read ({type(e).__name__}: {e})")
    try:  # possible identical House and Senate bills' texts as introduced, hashed (states/oh/twintext.py; never fails the run)
        from states.oh import twintext
        twintext.fetch([s for s in range(CURRENT, FIRST - 1, -2) if os.path.isdir(os.path.join(P.DATA, str(s), "bills"))],
                       4, get)
    except Exception as e:
        print(f"possible twins' texts: not read ({type(e).__name__}: {e})")
    try:  # what each amendment changed (states/oh/version_diffs.py, 2026-12-10): each version's text read once, at most 8
        # minutes a run, and not in the last 10 of the run's time; never fails the run
        from states.oh import version_diffs
        limit = float(os.environ.get("FETCH_MINUTES") or 0) * 60
        late = lambda: bool(limit) and time.time() - START > limit - 600
        for s in (CURRENT, CURRENT - 2):
            if s >= max(FIRST, version_diffs.FIRST) and not late():
                version_diffs.run(s, 8 if s == CURRENT else 4, late)
    except Exception as e:
        print(f"version diffs: failed ({type(e).__name__}: {e})")
    marker = os.path.join(P.DATA, "incomplete")
    # A General Assembly not yet begun (no bills listed yet) is read when it's there but never holds Ohio back.
    undone = {s for s in INCOMPLETE if begun(s)}
    undone = set(W.not_yet(undone, P.DATA))  # (nor a new one, while the last one is saved: states/window.py)
    if undone:
        open(marker, "w").write(" ".join(map(str, sorted(undone))) + "\n")
        print(f"not complete yet: {sorted(undone)}")
    elif os.path.exists(marker):
        os.remove(marker)


if __name__ == "__main__":
    main()
    from states.oh import contacts  # the legislators, committees and Open States' emails just downloaded
    # A new General Assembly's contacts once its legislators and committees are listed (until then the last file stands).
    if all(os.path.exists(os.path.join(P.DATA, str(CURRENT), f"{n}.json")) for n in ("legislators", "committees")):
        contacts.main(CURRENT)
    from states.oh import texts  # "What it does", from the analyses or the long titles
    texts.main()

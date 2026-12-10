#!/usr/bin/env python3
"""Arizona's committees and legislators' phones from www.azleg.gov, the pages its robots.txt allows, at its crawl delay of
one request every 120 seconds (apps.azleg.gov, which the site's own pages read their data from, is "Disallow: /").
Fills what Open States lacks (the owner's decision 2026-10-31): committee chairs and members, and Capitol phones.

Saves each page as it was into data/az/azleg/ (the standing committees list, each committee's page, the member rosters),
re-read weekly; states/az/contacts.py parses them. About 40 pages, so a full pass takes about 80 minutes.

First, from the Legislature's web service (states/az/legservice.py, credentials from the webmaster, 2026-12-05; 10
seconds a request): the committee agendas, one request a run (agendas(); the agenda PDFs only when the service fails),
and weekly the members and each standing committee's members with chairs and vice-chairs (service_members()).

Then each concurrent resolution's official title, from its text (/legtext/<57leg>/<1R>/bills/HCR2001P.htm), into
data/az/azleg/resolutions.json, to tell the ones proposing constitutional amendments ("proposing an amendment to the
Constitution of Arizona") from referred laws ("enacting and ordering the submission to the people of a measure") and
the rest; Open States has only the short titles. Each is read once, and again after a strike-everything amendment
(DPA/SE), from the version the amending house passed, and once its own house passes it, from the version it passed (at
most RELOOK a run: a floor amendment turned SCR 1021 of 2024 from an amendment into a referred law). About 100 a year, so the first pass builds up over several runs
(it stops after RUN_LIMIT seconds, leaving time for the next step), those that went furthest first.

Last, the governor's veto letters (/govlettr/57leg/1R/hb2091.pdf; the governor's own copies are on mcusercontent.com,
whose robots.txt bars every program), for each bill Open States shows vetoed, read once into data/az/<year>/vetoes/
<HB2091>.json by OCR (states/letters.py's scanned(): the letters are scans). At most VETO_LIMIT seconds a run (about ten
letters at the crawl delay), the newest year first; a letter not there (404) is asked for again after a month.
Then each year's Summary of Legislation, House and Senate (`books()`; states/az/books.py reads them), two PDFs a year, once.
Last, the House's bill summaries and the Senate's fact sheets of bills the books don't cover (`summaries_step()`,
states/az/summaries.py), one a request, until SUMMARY_UNTIL seconds after the run began; then, in the same window, the
introduced text of bills no summary covers (`texts_step()`, states/az/billtext.py): only once no staff summary is left
to read, except TEXT_SHARE a run for the newest session's bills.
Usage: python3 states/az/azleg.py
"""
import glob, html, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.az import billtext as BT, books as B, legservice as LS, summaries as SUM
from datetime import date, timedelta

SITE = "https://www.azleg.gov"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "az", "azleg"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DELAY = 120  # robots.txt: Crawl-delay: 120
WEEK = 7 * 86400
RUN_LIMIT = 75 * 60  # GitHub gives this step 90 minutes
VETO_LIMIT = 22 * 60  # veto letters, a run
# Bill summaries stop this long after the run began, so Arizona's job stays under download.yml's 30 minutes for its quick
# lane (about 11 summaries a run when nothing else is read; fewer in session, when the agendas come first).
SUMMARY_UNTIL = int(os.environ.get("AZ_SUMMARY_MINUTES") or 24) * 60
# Bill texts (billtext.py) share that window: while staff summaries are left to read, the summaries stop this many
# requests early for the newest session's texts (its bills are the ones people look at, and a prefiled bill has no
# summary at all until a committee hears it); once none is left, the texts take the whole window, newest year first.
TEXT_SHARE = int(os.environ.get("AZ_TEXT_SHARE") or 2)
RELOOK = 4  # resolutions' titles read again after their house passed them, a run (about 75 on 2026-12-10)
_status = [0]  # the last HTTP error's code (get_bytes)
START = time.time()
_last = [0.0]
# Ceremonial resolutions, plain from their short titles; their texts aren't read.
CEREMONIAL = re.compile(r"death resolution|\bsupport(ing)?\b|recogniz|\bday$|anniversary|article v|ratification; equal rights|"
                        r"\bhonoring\b|commend|congratulat|\bweek$|\bmonth$|\bdesignat(ing|ion)\b.*\bday\b", re.I)


def get(path, missing=None):
    wait = _last[0] + DELAY - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": AGENT}), timeout=120) as r:
            return r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code == 404 and missing is not None:
            missing.append(path)
        print(f"{path}: {e}", flush=True)
        return None
    except Exception as e:
        print(f"{path}: {e}", flush=True)
        return None


def keep(name, path, fresh=WEEK):
    """The page at `path`, saved as data/az/azleg/<name>.html; read again when older than `fresh`."""
    out = os.path.join(DATA, f"{name}.html")
    if os.path.exists(out) and time.time() - os.path.getmtime(out) < fresh:
        return open(out, encoding="utf-8").read()
    body = get(path)
    if body:
        open(out + ".tmp", "w", encoding="utf-8").write(body)
        os.replace(out + ".tmp", out)
        return body
    return open(out, encoding="utf-8").read() if os.path.exists(out) else ""


def official_title(body):
    """The resolution's title sentence ("A Concurrent Resolution proposing an amendment ..."), from its text page."""
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", body)))
    # A few are drafted "AN ACT proposing an amendment ..." (SCR 1016 of 2026).
    m = re.search(r"\b((?:A Concurrent Resolution|AN ACT)\b.*?)(?:\(TEXT OF BILL BEGINS|Be it resolved\b)", t, re.I)
    return m.group(1).strip() if m else ""


def kind_of(title):
    if re.search(r"proposing (an )?amendments? to the Constitution of Arizona", title, re.I):
        return "amendment"
    if re.search(r"submission to the people (of )?a measure", title, re.I):
        return "measure"
    return "other"


def resolutions():
    path = os.path.join(DATA, "resolutions.json")
    try:
        known = json.load(open(path))
    except (OSError, ValueError):
        known = {}
    todo = []
    bills = os.path.join(os.path.dirname(DATA), "[0-9]" * 4, "bills")
    for f in glob.glob(os.path.join(bills, "[HS]CR*.json")):
        year = int(f.split(os.sep)[-3])
        b = json.load(open(f))
        num = b["identifier"].replace(" ", "")
        acts = b.get("actions") or []
        ses = sum(1 for a in acts if (a.get("description") or "").startswith("DPA/SE"))
        k = known.get(str(year), {}).get(num)
        # Read again after a strike-everything amendment, and a week after a read that found no title.
        retry = k and k.get("kind") == "unread" and time.time() - k.get("checked", 0) > 7 * 86400
        # (The title can change on the floor, with no DPA/SE: SCR 1021 of 2024. A read from before that is taken again once
        # the resolution's own house has passed it; "other" ones too, "measure" and "amendment" above all.)
        own = {"H": "lower", "S": "upper"}[num[0]]
        passed = any("passage" in (a.get("classification") or []) and (a.get("description") or "").upper().startswith("PASSED")
                     and (a.get("organization") or {}).get("classification") == own for a in acts)
        again = bool(k) and k.get("kind") in ("amendment", "measure") and passed and not ses and not k.get("passed")
        if (k and k.get("se", 0) == ses and not retry and not again) or CEREMONIAL.search(b.get("title") or ""):
            continue
        # The version to read: as filed, or after a strike-everything amendment the one the amending house passed
        # (House engrossed "H", Senate engrossed "S").
        org = next((a["organization"]["classification"] for a in reversed(acts) if (a.get("description") or "").startswith("DPA/SE")), None)
        ver = {"lower": "H", "upper": "S"}.get(org, "P") if ses else num[0] if passed else "P"
        went = 2 if any("passage" in (a.get("classification") or []) for a in acts) else 1 if len(acts) > 2 else 0
        todo.append((again, -went, -year, num, year, ver, ses, passed))
    todo.sort()  # (the ones never read first)
    todo = [t for t in todo if not t[0]] + [t for t in todo if t[0]][:RELOOK]
    done = 0
    for again, _, _, num, year, ver, ses, passed in todo:
        if time.time() - START > RUN_LIMIT:
            break
        leg, reg = (year - 1913) // 2 + 1, "1R" if year % 2 else "2R"
        missing = []
        body = get(f"/legtext/{leg}leg/{reg}/bills/{num}{ver}.htm", missing)
        if body is None and missing and ver != "P":
            ver, missing = "P", []  # an amended version not posted (or named otherwise): the one as filed
            body = get(f"/legtext/{leg}leg/{reg}/bills/{num}{ver}.htm", missing)
        if body is None and not missing:
            continue  # a failed request: try again next run
        title = official_title(body or "")
        if again and not title:
            # (Its passed version isn't posted or has no title: the read we have stands.)
            known[str(year)][num]["passed"] = passed
            json.dump(known, open(path + ".tmp", "w"), indent=0, sort_keys=True)
            os.replace(path + ".tmp", path)
            continue
        known.setdefault(str(year), {})[num] = {"title": title, "kind": kind_of(title) if title else "unread", "version": ver, "se": ses, "passed": passed,
                                                "checked": int(time.time())}
        json.dump(known, open(path + ".tmp", "w"), indent=0, sort_keys=True)
        os.replace(path + ".tmp", path)
        done += 1
    print(f"azleg.gov: {done} resolution titles read, {len(todo) - done} left", flush=True)


AGENDA_LIMIT = 14 * 60  # agenda PDFs read in one run: about 7 (the listing takes one request too)


def agenda_rows(listing):
    """The standing committees' agendas (/standing-committee) -> [{"day", "committee", "id", "revised", "cancelled",
    "time", "pdf"}], one row per meeting: "03 - 24 - 2026", the committee's name and id, the Revised and Cancelled
    check boxes, "2:00 P.M. or upon recess or adjournment of Floor" (or "CANCELLED"), /agendas/0324012170130.pdf."""
    out = []
    for row in re.findall(r"<tr[^>]*>(<td>\d\d - \d\d - \d{4}</td\s*>.*?)</tr>", listing, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td\s*>", row, re.S)
        pdf = re.search(r"href=\"?(/agendas/[\w.-]+\.pdf)", row, re.I)
        if len(cells) < 7 or not pdf:
            continue
        m, d, y = re.findall(r"\d+", cells[0])[:3]
        name = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cells[1]))).strip()
        cid = re.search(r"committeeId=(\d+)", cells[1])
        when = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", cells[4]))).strip()
        out.append({"day": f"{y}-{m}-{d}", "committee": name, "id": cid.group(1) if cid else "",
                    "revised": "Revised" in cells[2], "cancelled": "Cancelled" in cells[3] or when.upper().startswith("CANCEL"),
                    "time": when, "pdf": pdf.group(1)})
    return out


def agenda_bills(text):
    """An agenda PDF's text (pdftotext -layout) -> (house, [bill numbers]). The heading names the house ("ARIZONA HOUSE OF
    REPRESENTATIVES", "ARIZONA STATE SENATE"); each bill heads its row ("HB2313", "SCR1001")."""
    head = text[:1500].upper()
    house = "House" if "HOUSE OF REPRESENTATIVES" in head else "Senate" if "SENATE" in head else ""
    bills = []
    for kind, n in re.findall(r"(?m)^\s*(HB|SB|HCR|SCR|HJR|SJR|HCM|SCM|HR|SR)\s?(\d{4})\b", text):
        if f"{kind}{n}" not in bills:
            bills.append(f"{kind}{n}")
    return house, bills


def clock(when):
    """"2:00 P.M. or upon recess ..." -> "14:00:00"; no time -> "00:00:00"."""
    t = re.match(r"(\d+):(\d\d)\s*([AP])\.?\s*M", when or "", re.I)
    if not t:
        return "00:00:00"
    return f"{int(t.group(1)) % 12 + (12 if t.group(3).upper() == 'P' else 0):02d}:{t.group(2)}:00"


def pdf_agendas():
    """(The fallback when the Legislature's web service fails: agendas() below.) Bills on standing committee agendas from
    yesterday to three weeks ahead, into data/az/<year>/agendas.json: bill ->
    [["House Education", "2026-02-17T14:00:00"], ...]. The list of every standing committee's agendas
    (/standing-committee, one request a run) names each meeting's day, time, Cancelled box and agenda PDF
    (/agendas/<...>.pdf, on www.azleg.gov, which robots.txt allows; apps.azleg.gov isn't read). Each PDF is read with
    pdftotext and kept as text in data/az/azleg/agendas/: once, again when the list shows it revised or with a new time,
    and again after twelve hours while the meeting is ahead (revisions keep the address). At the crawl delay only a few
    PDFs fit in a run (AGENDA_LIMIT), the soonest unread first. A failure keeps the last files."""
    started = time.time()
    folder = os.path.join(DATA, "agendas")
    os.makedirs(folder, exist_ok=True)
    seen_path = os.path.join(folder, "read.json")
    try:
        seen = json.load(open(seen_path))
    except (OSError, ValueError):
        seen = {}
    listing = get("/standing-committee")
    if not listing:
        print("azleg.gov: agenda list unreadable; kept the last agendas", flush=True)
        return
    today = date.today()
    first, last = (today - timedelta(days=1)).isoformat(), (today + timedelta(days=21)).isoformat()
    rows = [r for r in agenda_rows(listing) if first <= r["day"] <= last and not r["cancelled"]]

    def text_path(r):
        return os.path.join(folder, os.path.basename(r["pdf"]) + ".txt")

    def need(r):
        k = seen.get(r["pdf"])
        if not k or not os.path.exists(text_path(r)):
            return (0, r["day"])
        if k.get("revised") != r["revised"] or k.get("time") != r["time"]:
            return (1, r["day"])
        if r["day"] >= today.isoformat() and time.time() - k.get("read", 0) > 12 * 3600:
            return (2, str(k.get("read", 0)))
        return None

    todo = []
    if shutil.which("pdftotext"):
        todo = sorted((need(r), r["pdf"], r) for r in rows if need(r))
    else:
        print("azleg.gov: no pdftotext; agendas not read", flush=True)
    read = 0
    for _, _, r in todo:
        if time.time() - started + DELAY > AGENDA_LIMIT:
            break
        wait = _last[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(SITE + r["pdf"], headers={"User-Agent": AGENT}), timeout=120) as resp:
                body = resp.read()
            txt = subprocess.run(["pdftotext", "-layout", "-", "-"], input=body, capture_output=True, timeout=60).stdout
            txt = txt.decode("utf-8", "replace")
        except Exception as e:
            print(f"{r['pdf']}: {e}", flush=True)
            continue
        if not txt.strip():
            continue
        open(text_path(r) + ".tmp", "w", encoding="utf-8").write(txt)
        os.replace(text_path(r) + ".tmp", text_path(r))
        seen[r["pdf"]] = {"read": int(time.time()), "revised": r["revised"], "time": r["time"]}
        read += 1
    seen = {k: v for k, v in seen.items() if time.time() - v.get("read", 0) < 60 * 86400}
    json.dump(seen, open(seen_path + ".tmp", "w"), indent=0, sort_keys=True)
    os.replace(seen_path + ".tmp", seen_path)
    for f in glob.glob(os.path.join(folder, "*.pdf.txt")):  # texts of agendas no longer listed or read
        if time.time() - os.path.getmtime(f) > 60 * 86400:
            os.remove(f)
    by_year, n = {}, 0
    for r in rows:
        if not os.path.exists(text_path(r)):
            continue
        house, bills = agenda_bills(open(text_path(r), encoding="utf-8").read())
        name = r["committee"] if r["committee"].startswith("Joint") else f"{house or 'Joint'} {r['committee']}"
        entry = [name, f"{r['day']}T{clock(r['time'])}"]
        n += 1
        out = by_year.setdefault(int(r["day"][:4]), {})
        for b in bills:
            if entry not in out.setdefault(b, []):
                out[b].append(entry)
    for y in sorted(set(by_year) | {today.year}):
        ydir = os.path.join(os.path.dirname(DATA), str(y))
        os.makedirs(ydir, exist_ok=True)
        path = os.path.join(ydir, "agendas.json")
        json.dump(by_year.get(y, {}), open(path + ".tmp", "w"), ensure_ascii=False)
        os.replace(path + ".tmp", path)
    left = len(todo) - read
    print(f"azleg.gov: agendas: {sum(len(v) for v in by_year.values())} bills on {n} of {len(rows)} meetings ahead; "
          f"{read} PDFs read now" + (f", {left} left for later runs" if left > 0 else ""), flush=True)


SERVICE_AGENDAS = os.path.join(DATA, "agendas_service.json")
# Hearing rooms as the service writes them ("HHR 1", "SHR 109"), in plain words for the calendar files.
ROOMS = {"HHR": "House Hearing Room", "SHR": "Senate Hearing Room"}


def meeting(a):
    """One <AGENDA> of the service's answer -> a meeting: {"id", "day", "number", "time" (as written: "CANCELLED", "6:30
    P.M. or upon recess of Floor*"), "cancelled", "room", "cid" (www.azleg.gov's committee id), "body" ("H", "S", or "B"
    for a joint meeting posted by one house's committee), "committee", "revised", "link" (the agenda's HTML), "bills":
    [["HB2001", "strike-everything subject" or ""], ...] in the agenda's order}."""
    bills = sorted(a.findall("BILL"), key=lambda b: int(b.get("Display_Order") or 0))
    when = " ".join((a.get("Time") or "").split())
    return {"id": a.get("ID") or "", "day": (a.get("Date") or "")[:10], "number": a.get("Number") or "1", "time": when,
            "cancelled": when.upper().startswith("CANCEL"), "room": " ".join((a.get("Room") or "").split()),
            "cid": a.get("Committee_ID") or "", "body": a.get("Post_Body") or "",
            "committee": " ".join(html.unescape(a.get("Committee_Name") or "").split()), "revised": a.get("Revised") == "1",
            "link": SITE + a.get("Filename") if (a.get("Filename") or "").startswith("/") else "",
            "bills": [[b.get("Bill_Number"), (b.get("Strike_Everything") or "").strip()] for b in bills
                      if re.fullmatch(r"(HB|SB|HCR|SCR|HJR|SJR|HCM|SCM|HR|SR)\d{4}", b.get("Bill_Number") or "")]}


def meeting_name(m, houses):
    """"House Education": the house and the committee's name. A committee renamed during the session keeps its old name
    with a note ("Federalism-Archived and Renamed Federalism and Family Law as of 03/10/2026"): the name before the note.
    A joint meeting ("B": Senate Finance and House Ways & Means on 2026-01-14, posted as Ways & Means) takes the posting
    committee's house (`houses`, its id's house from the other agendas), else "Joint"."""
    name = re.sub(r"\s*-\s*Archived\b.*$", "", m["committee"]).strip()
    if name.startswith("Joint"):
        return name
    body = m["body"] if m["body"] in ("H", "S") else houses.get(m["cid"], "")
    return f"{ {'H': 'House', 'S': 'Senate'}.get(body, 'Joint')} {name}"


def room_name(room):
    m = re.fullmatch(r"(HHR|SHR)\s*(\w+)", room or "")
    return f"{ROOMS[m.group(1)]} {m.group(2)}" if m else room


def service_agendas():
    """Bills on standing committee agendas from yesterday on, from the Legislature's web service (states/az/legservice.py):
    AgendaBySessionIDFromDate, one request a run (two around New Year: each regular session's agendas are asked for by its
    id), every meeting from yesterday with its time, room, committee, Revised flag, agenda link and bills in order, the
    strike-everything subjects too. Kept whole in data/az/azleg/agendas_service.json; written as before into
    data/az/<year>/agendas.json: bill -> [["House Education", "2026-02-17T14:00:00", {"room": "House Hearing Room 1"}],
    ...], cancelled meetings left out. Raises LS.Stop when the service fails (agendas() then reads the PDFs)."""
    today = date.today()
    first = (today - timedelta(days=1)).isoformat()
    try:
        kept = json.load(open(SERVICE_AGENDAS))
    except (OSError, ValueError):
        kept = {}
    houses = dict(kept.get("houses") or {})
    meetings = []
    for y in sorted({today.year, (today + timedelta(days=21)).year}):
        el = LS.call("AgendaBySessionIDFromDate", SessionID=LS.session_id(y), StartDate=first)
        meetings += [meeting(a) for a in (el.findall("AGENDA") if el is not None else [])]
    meetings = sorted((m for m in meetings if m["day"] >= first), key=lambda m: (m["day"], m["time"], m["id"]))
    houses.update({m["cid"]: m["body"] for m in meetings if m["body"] in ("H", "S") and m["cid"]})
    by_year, n = {}, 0
    for m in meetings:
        # (Besides "CANCELLED", "NOT MEETING": 91 of 2026's 388 posted meetings, none with bills.)
        if m["cancelled"] or not m["bills"] or m["time"].upper().startswith("NOT MEETING"):
            continue
        name = meeting_name(m, houses)
        entry = [name, f"{m['day']}T{clock(m['time'])}"] + ([{"room": room_name(m["room"])}] if m["room"] else [])
        n += 1
        out = by_year.setdefault(int(m["day"][:4]), {})
        for b, _ in m["bills"]:
            if entry not in out.setdefault(b, []):
                out[b].append(entry)
    for y in sorted(set(by_year) | {today.year}):
        ydir = os.path.join(os.path.dirname(DATA), str(y))
        os.makedirs(ydir, exist_ok=True)
        path = os.path.join(ydir, "agendas.json")
        json.dump(by_year.get(y, {}), open(path + ".tmp", "w"), ensure_ascii=False)
        os.replace(path + ".tmp", path)
    kept.update(read=time.strftime("%Y-%m-%dT%H:%M:%S"), meetings=meetings, houses=houses)
    json.dump(kept, open(SERVICE_AGENDAS + ".tmp", "w"), ensure_ascii=False, indent=0)
    os.replace(SERVICE_AGENDAS + ".tmp", SERVICE_AGENDAS)
    print(f"legservice: agendas: {sum(len(v) for v in by_year.values())} bills on {n} meetings from yesterday on "
          f"({sum(1 for m in meetings if m['cancelled'])} cancelled, {sum(1 for m in meetings if not m['bills'])} with no bills)",
          flush=True)
    return kept


def listing_check(kept):
    """Once a day, www.azleg.gov's own list of agendas (/standing-committee, one request at the crawl delay) against the
    service's answer: a meeting the list shows from yesterday on that the service lacks, or shows otherwise (time,
    cancelled, revised), is printed as a LOOK line (states/az/NOTES.md asks this checked on 2027's first hearings)."""
    if (kept.get("listed") or "") >= date.today().isoformat():
        return
    listing = get("/standing-committee")
    if not listing:
        return
    first = (date.today() - timedelta(days=1)).isoformat()
    have = {(m["day"], m["cid"], m["link"].rsplit("/", 1)[-1].split(".")[0]): m for m in kept.get("meetings") or []}
    rows = [r for r in agenda_rows(listing) if r["day"] >= first]
    odd = []
    for r in rows:
        m = have.get((r["day"], r["id"], os.path.basename(r["pdf"]).split(".")[0]))
        if not m:
            odd.append(f"{r['day']} {r['committee']} ({r['pdf']}): not in the service's answer")
        elif (" ".join(r["time"].split()), r["cancelled"], r["revised"]) != (m["time"], m["cancelled"], m["revised"]):
            odd.append(f"{r['day']} {r['committee']}: list {r['time']!r} cancelled={r['cancelled']} revised={r['revised']}, "
                       f"service {m['time']!r} cancelled={m['cancelled']} revised={m['revised']}")
    for line in odd[:10]:
        print(f"LOOK legservice: agendas: {line}", flush=True)
    print(f"legservice: agendas: www.azleg.gov's list has {len(rows)} meetings from yesterday on; "
          f"{len(odd)} differ from the service", flush=True)
    kept["listed"] = date.today().isoformat()
    json.dump(kept, open(SERVICE_AGENDAS + ".tmp", "w"), ensure_ascii=False, indent=0)
    os.replace(SERVICE_AGENDAS + ".tmp", SERVICE_AGENDAS)


def agendas():
    """The committee agendas: from the Legislature's web service (service_agendas()), else, when it fails or there are
    no credentials, from www.azleg.gov's agenda PDFs as before 2026-12-05 (pdf_agendas())."""
    try:
        kept = service_agendas()
    except LS.Stop as e:
        print(f"legservice: agendas not read ({e}); reading the agenda PDFs instead", flush=True)
        pdf_agendas()
        return
    try:
        listing_check(kept)
    except Exception as e:  # never breaks the run
        print(f"legservice: agendas: list check failed ({type(e).__name__})", flush=True)


SERVICE_MEMBERS = os.path.join(DATA, "members_service.json")
SERVICE_COMMITTEES = os.path.join(DATA, "committees_service.json")


def service_members():
    """Weekly, from the Legislature's web service: every member of the session (MembersBySessionID, one request: id,
    name, house, district, party, Status and the date a seat fell vacant, email, phone, room, leader and whip flags) into
    data/az/azleg/members_service.json; and each standing committee's members in order with their posts ("Chairman",
    "Vice-Chairman", "Member") and the day any left it (CommitteeByLegislature, then CommitteeMembers for each committee
    not marked archived: about 35 requests, six minutes at the service's pace) into committees_service.json. Read by
    states/az/contacts.py. A failure keeps the last copies; an empty answer (a new session before its members or
    committees are entered) keeps them too."""
    today = date.today()
    sid = LS.session_id(today.year)
    fresh = lambda p: os.path.exists(p) and time.time() - os.path.getmtime(p) < WEEK
    if not fresh(SERVICE_MEMBERS):
        el = LS.call("MembersBySessionID", SessionID=sid)
        members = [dict(m.attrib) for m in (el.findall("MEMBER") if el is not None else [])]
        if len(members) >= 80:
            json.dump({"session": sid, "read": today.isoformat(), "members": members},
                      open(SERVICE_MEMBERS + ".tmp", "w"), ensure_ascii=False, indent=0)
            os.replace(SERVICE_MEMBERS + ".tmp", SERVICE_MEMBERS)
        else:
            os.utime(SERVICE_MEMBERS) if os.path.exists(SERVICE_MEMBERS) else None
        print(f"legservice: members of session {sid}: {len(members)}" + ("" if len(members) >= 80 else "; kept the last copy"),
              flush=True)
    tried = SERVICE_COMMITTEES + ".tried"  # (a pass that failed part way is tried again the next day, not every run)
    if fresh(SERVICE_COMMITTEES) or (os.path.exists(tried) and time.time() - os.path.getmtime(tried) < 86400):
        return
    open(tried, "w").close()
    leg = (today.year - 1913) // 2 + 1  # 57 = 2025-26
    el = LS.call("CommitteeByLegislature", Legislature=leg)
    comms = []
    for t in (el.findall("type") if el is not None else []):
        if t.get("Committee_Type") != "S":
            continue
        for body in t.findall("body"):
            for c in body.findall("committee"):
                # (House Appropriations is committee 0, which CommitteeMembers refuses with a SOAP fault, "Invalid
                # Committee ID value", 2026-12-05: left out; contacts.py takes its members from its roll calls.)
                if ("archived" not in (c.get("Committee_Name") or "").lower() and c.get("Sub_Committee") != "1"
                        and c.get("Committee_ID") not in ("", "0")):
                    comms.append({"id": c.get("Committee_ID"), "house": body.get("Body"),
                                  "name": " ".join(html.unescape(c.get("Committee_Name") or "").split()),
                                  "short": c.get("Committee_Short_Name") or ""})
    for c in comms:
        el = LS.call("CommitteeMembers", SessionID=sid, CommitteeID=c["id"])
        c["members"] = [{"id": m.get("Member_ID"), "name": " ".join((m.get("Member_Name") or "").split()),
                         "post": m.get("Member_Position") or "", "left": (m.get("Inactive_Date") or "")[:10]}
                        for m in (el.iter("MEMBER") if el is not None else [])]
    filled = [c for c in comms if c["members"]]
    if len(filled) >= 20:
        json.dump({"session": sid, "legislature": leg, "read": today.isoformat(), "committees": filled},
                  open(SERVICE_COMMITTEES + ".tmp", "w"), ensure_ascii=False, indent=0)
        os.replace(SERVICE_COMMITTEES + ".tmp", SERVICE_COMMITTEES)
    elif os.path.exists(SERVICE_COMMITTEES):
        os.utime(SERVICE_COMMITTEES)
    print(f"legservice: {len(comms)} standing committees of the {leg}th Legislature, {len(filled)} with members"
          + ("" if len(filled) >= 20 else "; kept the last copy"), flush=True)


def archived_rows(page):
    """/archivedmeetings/ -> [["2026-02-17", "House Education", "2026021012"], ...]: each row's description ("02/17/2026 -
    House Education") and its video's eventID (the Legislature's own player, /videoplayer/?eventID=...)."""
    out = []
    for desc, ev in re.findall(r"<tr[^>]*><td>(.*?)</td>.*?/videoplayer/\?eventID=(\d+)", page, re.S):
        m = re.match(r"\s*(\d\d)/(\d\d)/(\d{4}) - (.+)", html.unescape(re.sub(r"<[^>]+>", "", desc)))
        if m:
            out.append([f"{m[3]}-{m[1]}-{m[2]}", " ".join(m[4].split()), ev])
    return out


def videos():
    """Recordings of committee meetings (2026-12-03: the bills' "Video" links). Once a day, /archivedmeetings/ (robots.txt
    allows it; one request at the crawl delay): its default view lists the 50 newest recordings, enough for a day of
    meetings; kept, added to, in data/az/azleg/videos.json {"rows": [[day, name, eventID], ...], "read": day}. And the
    meetings whose agenda listed each bill (agendas.json, yesterday on), kept once past in data/az/<year>/met.json
    {bill: [["House Education", "2026-02-17T14:00:00"], ...]} (agenda PDFs' texts are dropped after 60 days, so this
    keeps them). convert.py's videos() ties the two by committee and day."""
    today = date.today().isoformat()
    for y in (int(today[:4]) - 1, int(today[:4])):
        ydir = os.path.join(os.path.dirname(DATA), str(y))
        try:
            ag = json.load(open(os.path.join(ydir, "agendas.json")))
        except (OSError, ValueError):
            continue
        path = os.path.join(ydir, "met.json")
        try:
            met = json.load(open(path))
        except (OSError, ValueError):
            met = {}
        for bill, meets in ag.items():
            for name, when in [m[:2] for m in meets]:
                if when[:10] < today and [name, when] not in met.setdefault(bill, []):
                    met[bill].append([name, when])
        json.dump({k: v for k, v in met.items() if v}, open(path + ".tmp", "w"), ensure_ascii=False)
        os.replace(path + ".tmp", path)
    path = os.path.join(DATA, "videos.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    if have.get("read") == today:
        return
    page = get("/archivedmeetings/")
    rows = archived_rows(page or "")
    if not rows:
        print("azleg.gov: archived meetings unreadable; kept the last list", flush=True)
        return
    got = {r[2]: r for r in have.get("rows") or []}
    new = sum(1 for r in rows if r[2] not in got)
    got.update({r[2]: r for r in rows})
    json.dump({"rows": sorted(got.values()), "read": today}, open(path + ".tmp", "w"), ensure_ascii=False)
    os.replace(path + ".tmp", path)
    print(f"azleg.gov: archived meetings: {new} new, {len(got)} kept" + (" (the 50 shown are all new: some may have been"
          " missed)" if new == len(rows) and have.get("rows") else ""), flush=True)


def get_bytes(path):
    """A file's bytes at the crawl delay; None when it can't be read (MISSING_LETTER for a 404)."""
    wait = _last[0] + DELAY - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    _status[0] = 0
    try:
        with urllib.request.urlopen(urllib.request.Request(SITE + path, headers={"User-Agent": AGENT}), timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        print(f"{path}: {e}", flush=True)
        _status[0] = e.code
        return MISSING_LETTER if e.code == 404 else None
    except Exception as e:
        print(f"{path}: {e}", flush=True)
        return None


MISSING_LETTER = b""


def veto_letters():
    """Each vetoed bill's letter (see the top), read once by OCR. Never holds Arizona back."""
    if not L.ocr_ready():
        print("azleg.gov: veto letters: pdftoppm or tesseract isn't installed", flush=True)
        return
    started = time.time()
    root = os.path.dirname(DATA)
    missing_path = os.path.join(DATA, "veto_letters_missing.json")
    try:
        missing = json.load(open(missing_path))
    except (OSError, ValueError):
        missing = {}
    month_ago = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 30 * 86400))
    todo = []
    for year in sorted((int(os.path.basename(f)) for f in glob.glob(os.path.join(root, "[0-9]" * 4))), reverse=True):
        leg, part = 56 + (year - 2023) // 2, "1R" if year % 2 else "2R"
        for f in sorted(glob.glob(os.path.join(root, str(year), "bills", "*.json"))):
            n = os.path.basename(f)[:-5]
            if os.path.exists(os.path.join(root, str(year), "vetoes", f"{n}.json")) or missing.get(f"{year}/{n}", "") > month_ago:
                continue
            try:
                b = json.load(open(f))
            except (OSError, ValueError):
                continue
            if any("executive-veto" in (a.get("classification") or []) for a in b.get("actions") or []):
                todo.append((year, n, f"/govlettr/{leg}leg/{part}/{n.lower()}.pdf"))
    got = 0
    for year, n, path in todo:
        if time.time() - started + DELAY > VETO_LIMIT or time.time() - START + DELAY > RUN_LIMIT:
            break
        def fetch(url, n=n, year=year):
            data = get_bytes(path)
            if data is MISSING_LETTER:
                missing[f"{year}/{n}"] = time.strftime("%Y-%m-%d", time.gmtime())
                return None
            return data
        if L.scanned(os.path.join(root, str(year), "vetoes"), n, SITE + path, fetch):
            got += 1
    with open(missing_path + ".tmp", "w") as f:
        json.dump(missing, f, indent=0, sort_keys=True)
    os.replace(missing_path + ".tmp", missing_path)
    print(f"azleg.gov: veto letters: {got} of {len(todo)} read now", flush=True)


def books():
    """Each year's Summary of Legislation from both research staffs (states/az/books.py), two PDFs a year, read once
    into data/az/azleg/books/<year>-House.txt and -Senate.txt (pdftotext, without -layout). A year's books appear about
    two and a half months after its session (Last-Modified 2026-08-27 and 2026-09-25 for a session that ended June 13):
    the current year's are asked for from August on; one not there (404, or not a PDF) is asked for again after a month
    (books_missing.json). Never holds Arizona back."""
    out = os.path.join(DATA, "books")
    os.makedirs(out, exist_ok=True)
    missing_path = os.path.join(DATA, "books_missing.json")
    try:
        missing = json.load(open(missing_path))
    except (OSError, ValueError):
        missing = {}
    month_ago = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 30 * 86400))
    today = date.today()
    root = os.path.dirname(DATA)
    years = sorted((int(os.path.basename(f)) for f in glob.glob(os.path.join(root, "[0-9]" * 4))), reverse=True)
    for year in years:
        if year > today.year or (year == today.year and today.month < 8):
            continue
        leg, part = 56 + (year - 2023) // 2, "1R" if year % 2 else "2R"
        for house in ("House", "Senate"):
            name = f"{year}-{house}"
            if os.path.exists(os.path.join(out, name + ".txt")) or missing.get(name, "") > month_ago:
                continue
            if time.time() - START + DELAY > RUN_LIMIT:
                break
            body = get_bytes(f"/alispdfs/{leg}leg/{part}/{house}/SummaryComplete.pdf")
            if body is None:
                continue  # (a failed request: tried again next run)
            if not body.startswith(b"%PDF-"):
                missing[name] = time.strftime("%Y-%m-%d", time.gmtime())
                continue
            with open(os.path.join(out, name + ".pdf"), "wb") as f:
                f.write(body)
            r = subprocess.run(["pdftotext", os.path.join(out, name + ".pdf"), os.path.join(out, name + ".txt")], capture_output=True)
            os.remove(os.path.join(out, name + ".pdf"))
            print(f"azleg.gov: {name} Summary of Legislation {'saved' if r.returncode == 0 else 'unreadable'}", flush=True)
    with open(missing_path + ".tmp", "w") as f:
        json.dump(missing, f, indent=0, sort_keys=True)
    os.replace(missing_path + ".tmp", missing_path)


def summaries_step(reserve=0):
    """The bill summaries and fact sheets (states/az/summaries.py) of bills without a Summary of Legislation entry, in
    summaries.todo()'s order, each saved as its paragraphs' text. A 404 is noted (the next document is picked next run);
    a 403 or 429 stops the step (azleg.gov refusing: the log says so). Never holds Arizona back. Stops `reserve` seconds
    before SUMMARY_UNTIL (time left for bill texts). Returns (how many are left, refused)."""
    root = os.path.dirname(DATA)
    try:
        official = json.load(open(os.path.join(DATA, "resolutions.json")))
    except (OSError, ValueError):
        official = {}
    skip = {}
    for f in glob.glob(os.path.join(root, "[0-9]" * 4)):
        year = int(os.path.basename(f))
        kinds = official.get(str(year)) or {}
        # Bills the yearly books cover, and resolutions that don't go to the voters (not shown) or not read yet.
        skip[year] = set(B.summaries(os.path.join(DATA, "books"), year)) | {
            os.path.basename(p)[:-5] for p in glob.glob(os.path.join(f, "bills", "[HS]CR*.json"))
            if (kinds.get(os.path.basename(p)[:-5]) or {}).get("kind") not in ("amendment", "measure")}
    todo = SUM.todo(skip)
    try:
        missing = json.load(open(SUM.MISSING))
    except (OSError, ValueError):
        missing = {}
    got, refused = 0, False
    for year, num, note, url in todo:
        if time.time() - START + DELAY > min(SUMMARY_UNTIL - reserve, RUN_LIMIT):
            break
        if num[1:3] == "CR" and ((official.get(str(year)) or {}).get(num) or {}).get("kind") not in ("amendment", "measure"):
            continue  # (only the resolutions that go to the voters are shown)
        body = get_bytes(urllib.parse.quote(urllib.parse.urlsplit(url).path))
        if body is MISSING_LETTER:
            missing[url] = time.strftime("%Y-%m-%d", time.gmtime())
            continue
        if body is None:
            if _status[0] in (403, 429):
                print(f"azleg.gov: bill summaries: refused ({_status[0]}); stopped for this run", flush=True)
                refused = True
                break
            continue
        SUM._save({"url": url, "note": note, "lines": SUM.lines_of(body), "read": int(time.time())}, SUM.saved_path(year, num))
        got += 1
    with open(SUM.MISSING + ".tmp", "w") as f:
        json.dump(missing, f, indent=0, sort_keys=True)
    os.replace(SUM.MISSING + ".tmp", SUM.MISSING)
    print(f"azleg.gov: bill summaries: {got} read now, {len(todo) - got} left", flush=True)
    return len(todo) - got, refused


def texts_step(newest_only):
    """Bills' introduced texts (states/az/billtext.py) for bills no Summary of Legislation entry or staff document
    covers, in billtext.todo()'s order, until SUMMARY_UNTIL; newest_only while staff summaries are still to read. Each is
    kept as its sections in data/az/<year>/leads.json; a 404 is noted (asked again after a month); a 403 or 429 stops the
    step. Never holds Arizona back."""
    todo = BT.todo(newest_only)
    got = 0
    for year, num, path in todo:
        if time.time() - START + DELAY > min(SUMMARY_UNTIL, RUN_LIMIT):
            break
        body = get_bytes(path)
        if body is MISSING_LETTER:
            BT.note_missing(path)
            continue
        if body is None:
            if _status[0] in (403, 429):
                print(f"azleg.gov: bill texts: refused ({_status[0]}); stopped for this run", flush=True)
                break
            continue
        BT.keep(year, num, path, body)
        got += 1
    left = len(BT.todo()) if newest_only else len(todo) - got
    per_run = max(1, SUMMARY_UNTIL // DELAY - 1)
    print(f"azleg.gov: bill texts: {got} read now, {left} left" + (f" (about {-(-left // per_run)} runs at {per_run} a run once "
          "the staff summaries are read)" if left else "") + ("; this run only the newest session's" if newest_only else ""), flush=True)


def main():
    os.makedirs(DATA, exist_ok=True)
    try:  # the agendas first: they change daily in session, and the weekly committee pages could use up the run
        agendas()
    except Exception as e:  # never breaks the run
        print(f"azleg.gov: agendas failed ({type(e).__name__}); kept the last files", flush=True)
    try:  # meeting recordings, once a day (videos())
        videos()
    except Exception as e:  # never breaks the run
        print(f"azleg.gov: archived meetings failed ({type(e).__name__}); kept the last list", flush=True)
    try:  # members and committee posts from the web service, weekly (contacts.py reads them)
        service_members()
    except LS.Stop as e:
        print(f"legservice: members not read ({e}); kept the last copies", flush=True)
    except Exception as e:  # never breaks the run
        print(f"legservice: members failed ({type(e).__name__}); kept the last copies", flush=True)
    for body in ("H", "S"):
        keep(f"roster_{body}", f"/memberroster/?body={body}")
    listing = keep("standing_committees", "/standing-committees/")
    ids = sorted(set(re.findall(r"standing-committee/\?committeeId=(\d+)", listing)))
    for i in ids:
        keep(f"committee_{i}", f"/standing-committee/?committeeId={i}")
    print(f"azleg.gov: {len(ids)} committees, rosters saved", flush=True)
    resolutions()
    try:
        books()
    except Exception as e:  # never breaks the run
        print(f"azleg.gov: Summary of Legislation failed ({type(e).__name__})", flush=True)
    try:
        veto_letters()
    except Exception as e:  # never breaks the run
        print(f"azleg.gov: veto letters failed ({type(e).__name__})", flush=True)
    left, refused = 1, False
    try:
        share = BT.todo(newest_only=True)
        left, refused = summaries_step(min(len(share), TEXT_SHARE) * DELAY)
    except Exception as e:  # never breaks the run
        print(f"azleg.gov: bill summaries failed ({type(e).__name__}: {e})", flush=True)
    if not refused:
        try:
            texts_step(newest_only=left > 0)
        except Exception as e:  # never breaks the run
            print(f"azleg.gov: bill texts failed ({type(e).__name__}: {e})", flush=True)


if __name__ == "__main__":
    main()

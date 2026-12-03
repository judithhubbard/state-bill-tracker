#!/usr/bin/env python3
"""Download Washington's bills from the Legislature's web services (https://wslwebservices.leg.wa.gov/), which it
offers free "to all interested parties ... for their in-house applications" (see the wa-data-sources memory).

- Each biennium's bill list (LegislationService GetLegislationByYear, both years): bills (House 1000s-4000s, Senate
  5000s-8000s of type "B") and joint resolutions (type "JR", HJR 4200s and SJR 8200s), which propose constitutional
  amendments; not other resolutions, memorials or the governor's appointments.
- For each bill, into data/wa/<session>/bills/<HB1003>.json: every version's record (GetLegislation), its history
  (GetLegislativeStatusChangesByBillNumber) and, when the history shows a vote, its roll calls (GetRollCalls).
- A finished biennium is downloaded once. The current one asks which bills changed since the last run
  (GetLegislativeStatusChangesByDateRange) and downloads only those and new ones. Three requests at a time.
- The members (SponsorService GetSponsors) and committees, every run.
- The House and Senate floor calendars posted since yesterday (floor_calendars(): two folder listings a run on
  lawfilesext.leg.wa.gov, and a PDF when one is new).
Usage: python3 states/wa/fetch.py [first_year]   (default 2021)
"""
import json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.wa import profile as P

API = "https://wslwebservices.leg.wa.gov"
NS = "{http://WSLWebServices.leg.wa.gov/}"
FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 2021
TODAY = datetime.now(ZoneInfo(P.TIMEZONE)).date()
CURRENT = P.session_of(TODAY.year)
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"


def call(service, op, **params):
    """One web service call, as parsed XML; None after four failures."""
    url = f"{API}/{service}.asmx/{op}?{urllib.parse.urlencode(params)}"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=120) as r:
                return ET.fromstring(r.read())
        except Exception:
            time.sleep(5 * (attempt + 1))
    return None


def plain(el):
    """XML element -> dict/list/str, without the namespace."""
    kids = list(el)
    if not kids:
        return (el.text or "").strip()
    out = {}
    for k in kids:
        name = k.tag.replace(NS, "")
        val = plain(k)
        if name in out:
            out[name] = out[name] if isinstance(out[name], list) else [out[name]]
            out[name].append(val)
        else:
            out[name] = val
    return out


def rows(el):
    return [plain(k) for k in el] if el is not None else []


KINDS = {"B": "B", "JR": "JR"}  # the legislation types downloaded: bills and joint resolutions
BILL_ID = re.compile(r"(?:\d?E?\d?S?)(HB|SB|HJR|SJR) (\d+)")  # "E2SHB 1003", "SSJR 8201" -> HB1003, SJR8201


def key(info):
    """A bill's key, "HB1003", "SB5001" or "SJR8201", from its record."""
    kind = KINDS[info["ShortLegislationType"]["ShortLegislationType"]]
    return ("H" if info["OriginalAgency"] == "House" else "S") + kind + info["BillNumber"]


def bill_list(session):
    ids = {}
    bien = P.biennium(session)
    lists = [rows(call("LegislationService", "GetLegislationByYear", year=year)) for year in (session, session + 1)
             if year <= TODAY.year]
    if not begun(session):
        # Bills prefiled for a biennium not yet convened (from the first Monday of December, RCW 44.04 / Joint Rules).
        lists.append(rows(call("LegislationService", "GetPreFiledLegislationInfo")))
    for info in (i for l in lists for i in l):
        if info.get("Biennium", bien) != bien:
            continue
        if info.get("ShortLegislationType", {}).get("ShortLegislationType") in KINDS and info.get("BillNumber", "").isdigit():
            ids[key(info)] = info["BillNumber"]
    return ids


def sponsors(session, bill):
    """A bill's sponsors in order (the prime sponsor first), with member ids; None when the service didn't answer."""
    el = call("LegislationService", "GetSponsors", biennium=P.biennium(session), billId=re.sub(r"^([A-Z]+)", r"\1 ", bill))
    return None if el is None else rows(el)


def one(session, bill, number):
    """Download one bill's versions, history, sponsors and roll calls; True when done."""
    bien = P.biennium(session)
    leg = call("LegislationService", "GetLegislation", biennium=bien, billNumber=number)
    hist = call("LegislationService", "GetLegislativeStatusChangesByBillNumber", biennium=bien, billNumber=number,
                beginDate=f"{session - 1}-11-01", endDate=f"{session + 2}-01-31")
    if leg is None or hist is None:
        return False
    history = rows(hist)
    rolls = []
    if any("yeas" in (h.get("HistoryLine") or "").lower() for h in history):
        rc = call("LegislationService", "GetRollCalls", biennium=bien, billNumber=number)
        if rc is None:
            return False
        rolls = rows(rc)
    spons = sponsors(session, bill)
    if spons is None:
        return False
    out = {"versions": rows(leg), "history": history, "sponsors": spons, "rollCalls": rolls}
    path = os.path.join(P.DATA, str(session), "bills", f"{bill}.json")
    json.dump(out, open(path + ".tmp", "w"), ensure_ascii=False)
    os.replace(path + ".tmp", path)
    return True


def session(session):
    folder = os.path.join(P.DATA, str(session))
    ids = bill_list(session)
    if not ids:
        if session > CURRENT and not os.path.isdir(os.path.join(folder, "bills")):
            print(f"{session}: no bills prefiled yet")  # no folder until there's a bill, so no empty session shows
        else:
            print(f"{session}: no bill list (the service didn't answer); kept the last copy")
        return
    os.makedirs(os.path.join(folder, "bills"), exist_ok=True)
    state_path = os.path.join(folder, "state.json")
    try:
        state = json.load(open(state_path))
    except (OSError, ValueError):
        state = {}
    have = {f[:-5] for f in os.listdir(os.path.join(folder, "bills")) if f.endswith(".json")}
    todo = set(ids) - have
    started = TODAY.isoformat()
    if session >= CURRENT - 2 and state.get("synced"):
        # Bills whose status changed since the last run (a day's overlap), plus any new ones.
        since = (date.fromisoformat(state["synced"]) - timedelta(days=1)).isoformat()
        changes = rows(call("LegislationService", "GetLegislativeStatusChangesByDateRange", biennium=P.biennium(session),
                            beginDate=since, endDate=(TODAY + timedelta(days=1)).isoformat()))
        for c in changes:
            m = BILL_ID.match(c.get("BillId", ""))
            if m and m.group(1) + m.group(2) in ids:
                todo.add(m.group(1) + m.group(2))
    elif session >= CURRENT - 2:
        # The first copy may take several runs: only the missing bills, then the change feed from the day it began.
        state.setdefault("began", started)
        started = state["began"]
    todo = sorted(todo)
    # Files from before sponsor lists were kept: add just those.
    folder_b = os.path.join(folder, "bills")
    for b in sorted(have - set(todo)):
        path = os.path.join(folder_b, f"{b}.json")
        d = json.load(open(path))
        if "sponsors" not in d:
            spons = sponsors(session, b)
            if spons is not None:
                d["sponsors"] = spons
                json.dump(d, open(path + ".tmp", "w"), ensure_ascii=False)
                os.replace(path + ".tmp", path)
    got = 0
    with ThreadPoolExecutor(3) as pool:
        for ok in pool.map(lambda b: one(session, b, ids[b]), todo):
            got += ok
    if got == len(todo):
        state["synced"] = started
    json.dump(state, open(state_path, "w"))
    missing = len(set(ids) - {f[:-5] for f in os.listdir(os.path.join(folder, "bills")) if f.endswith(".json")})
    if missing:
        INCOMPLETE.add(session)
    print(f"{session}: {got} of {len(todo)} bills downloaded, {len(ids)} listed")


def members(session):
    folder = os.path.join(P.DATA, str(session))
    os.makedirs(folder, exist_ok=True)
    bien = P.biennium(session)
    for name, (service, op, params) in {
        "sponsors.json": ("SponsorService", "GetSponsors", {"biennium": bien}),
        "committees.json": ("CommitteeService", "GetCommittees", {"biennium": bien}),
    }.items():
        el = call(service, op, **params)
        if el is not None and len(el):
            json.dump(rows(el), open(os.path.join(folder, name), "w"), ensure_ascii=False)


def agendas(session):
    """Bills on committee agendas from yesterday to three weeks ahead, into data/wa/<session>/agendas.json:
    bill -> [["House Housing", "2026-01-20T08:00:00"], ...]."""
    meets = rows(call("CommitteeMeetingService", "GetCommitteeMeetings", beginDate=(TODAY - timedelta(days=1)).isoformat(),
                      endDate=(TODAY + timedelta(days=21)).isoformat()))
    out = {}
    for m in meets:
        if m.get("Cancelled") == "true" or not m.get("AgendaId"):
            continue
        cs = (m.get("Committees") or {}).get("Committee") or []
        c = (cs if isinstance(cs, list) else [cs])[0] if cs else {}
        name = f"{m.get('Agency', '')} {c.get('Name', '')}".strip()
        # (A third item "hearing" when the meeting holds a public hearing on the bill, from the item's
        # HearingTypeDescription, as against an executive session or work session: the bill panel's link to the
        # Committee Sign In shows only for hearings, profile.js's testify. 2026-12-02.)
        for item in rows(call("CommitteeMeetingService", "GetCommitteeMeetingItems", agendaId=m["AgendaId"])):
            b = BILL_ID.match(item.get("BillId") or "")
            if not b:
                continue
            got = out.setdefault(b.group(1) + b.group(2), [])
            e = next((x for x in got if x[:2] == [name, m.get("Date")]), None)
            if e is None:
                e = [name, m.get("Date")]
                got.append(e)
            if re.search(r"public hearing", item.get("HearingTypeDescription") or "", re.I) and e[2:] != ["hearing"]:
                e[2:] = ["hearing"]
    json.dump(out, open(os.path.join(P.DATA, str(session), "agendas.json"), "w"))
    print(f"agendas: {len(out)} bills on {len(meets)} meetings' agendas")


# Floor calendars: the Workroom Reports folders on lawfilesext.leg.wa.gov (no robots.txt; folder listings on), the House
# Floor Calendar ("FLR CAL 2026-052.pdf", by session day, posted the evening before, with supplements "... SUP 1") and the
# Senate Flash Calendar ("FLASH CALENDAR 2026-03-11.pdf", posted the morning of the day).
LAWFILES = "https://lawfilesext.leg.wa.gov"
FLOOR_FOLDERS = {"House": "House Floor Calendar", "Senate": "Senate Flash Calendar"}
FLOOR_BILL = re.compile(r"(?m)^\s*[0-9ES]{0,5}(HB|SB|HJR|SJR)\s+(\d{4})\b")


def floor_calendars(session, since=None, folder=None):
    """Each house's floor calendars for today or later, into data/wa/<session>/floor.json: {file name: {"stamp" (the
    listing's date, time and size), "house", "day", "bills"}}. Two folder listings a run, and a PDF (read with
    pdftotext) only when it's new or changed (listing_dates.same()) and was posted since yesterday; a month kept."""
    import subprocess
    import listing_dates
    since = since or TODAY.isoformat()
    path = os.path.join(folder or os.path.join(P.DATA, str(session)), "floor.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    cut = min((TODAY - timedelta(days=30)).isoformat(), since)
    out = {k: v for k, v in have.items() if v["day"] >= cut}
    posted_since = (date.fromisoformat(since) - timedelta(days=1)).isoformat()
    bien = f"{session}-{(session + 1) % 100:02d}"
    for house, name in FLOOR_FOLDERS.items():
        url = f"{LAWFILES}/biennium/{bien}/Pdf/Workroom%20Reports/{urllib.parse.quote(name)}/"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
                listing = r.read().decode("utf-8", "replace")
        except Exception as e:
            print(f"floor calendars: {name} listing failed ({e}); kept the last copy")
            continue
        for when, size, href, fname in re.findall(r"(\d+/\d+/\d{4}\s+\d+:\d\d [AP]M)\s+(\d+)\s+<A HREF=\"([^\"]+\.pdf)\">([^<]+)</A>", listing, re.I):
            stamp = f"{' '.join(when.split())} {size}"
            posted = datetime.strptime(" ".join(when.split()), "%m/%d/%Y %I:%M %p").date().isoformat()
            if posted < posted_since or (fname in out and listing_dates.same(out[fname]["stamp"], stamp)):
                continue
            try:
                with urllib.request.urlopen(urllib.request.Request(LAWFILES + href, headers={"User-Agent": AGENT}), timeout=60) as r:
                    pdf = r.read()
            except Exception as e:
                print(f"floor calendars: {fname} failed ({e})")
                continue
            text = subprocess.run(["pdftotext", "-layout", "-", "-"], input=pdf, capture_output=True).stdout.decode("utf-8", "replace")
            m = re.search(r"(?:FLOOR CALENDAR|CALENDAR FOR)\s+([A-Z][a-z]+ \d+, \d{4})", text)
            if not m:
                print(f"floor calendars: {fname}: no day found")
                continue
            day = datetime.strptime(m.group(1), "%B %d, %Y").date().isoformat()
            bills = []
            for kind, num in FLOOR_BILL.findall(text):
                if kind + num not in bills:
                    bills.append(kind + num)
            out[fname] = {"stamp": stamp, "house": house, "day": day, "bills": bills}
            print(f"floor calendar {fname}: {day}, {len(bills)} bills")
            time.sleep(1)
    json.dump(out, open(path + ".tmp", "w"))
    os.replace(path + ".tmp", path)


INCOMPLETE = set()


def begun(session):
    """Whether a biennium's Legislature has convened (the second Monday of January of its first year)."""
    return TODAY >= date(session, 1, 1 + (0 - date(session, 1, 1).weekday()) % 7 + 7)


def main():
    for s in range(FIRST, CURRENT + 1, 2):
        members(s)
        session(s)
    # From November of a biennium's second year, the next biennium's prefiled bills (one request until there are some).
    nxt = CURRENT + 2
    if TODAY.month >= 11 and TODAY.year + 1 == nxt:
        session(nxt)
        if os.path.isdir(os.path.join(P.DATA, str(nxt), "bills")):
            members(nxt)
    agendas(CURRENT)
    floor_calendars(CURRENT)
    # Until every biennium is fully downloaded, data/wa/incomplete tells build_site.sh and the checks to wait.
    marker = os.path.join(P.DATA, "incomplete")
    # A biennium not yet begun (bills prefiled from December) is read when it's there but never holds Washington back.
    undone = {s for s in INCOMPLETE if begun(s)}
    if undone:
        open(marker, "w").write(" ".join(map(str, sorted(undone))) + "\n")
        print(f"not complete yet: {sorted(undone)}")
    elif os.path.exists(marker):
        os.remove(marker)


if __name__ == "__main__":
    main()
    from states.wa import vetoes  # the governor's veto letters (the archive page daily, each letter once)
    try:
        vetoes.fetch()
    except Exception as e:  # noqa: BLE001  (never holds the run back)
        print(f"veto messages: failed ({type(e).__name__}: {e})")
    from states.wa import budget  # the operating budgets' provisos naming bills (each PDF once; states/wa/budget.py)
    try:
        for y in sorted(budget.DOCS):
            budget.provisos(y)
    except Exception as e:  # noqa: BLE001  (never holds the run back)
        print(f"budget provisos: failed ({type(e).__name__}: {e})")
    from states.wa import contacts  # the legislator list and committee pages, with the member list just downloaded
    contacts.main(CURRENT)
    from states.wa import texts, billtext  # "What it does": the current biennium's bill reports
    # Bills with no report: a lead from the bill's own text (five minutes a run; the next biennium's prefiled bills after).
    billtext.main(CURRENT, billtext.wanted(CURRENT, texts.reports(CURRENT)))
    texts.main(CURRENT)
    if os.path.isdir(os.path.join(P.DATA, str(CURRENT + 2), "bills")):
        billtext.main(CURRENT + 2, billtext.wanted(CURRENT + 2, texts.reports(CURRENT + 2)), 2)
        texts.main(CURRENT + 2)
    from states.wa import version_diffs  # what each amendment changed (2026-12-03): each version read once, 8 minutes a run
    try:
        version_diffs.run(CURRENT, minutes=8)
    except Exception as e:  # noqa: BLE001  (never holds the run back)
        print(f"version diffs {CURRENT}: failed ({type(e).__name__}: {e})")
    texts.all_signatures(CURRENT)  # committee reports' signatures, ten minutes a run until every biennium's are read
    from states.wa import fiscal  # OFM's fiscal notes: each biennium's list, then the newest notes, ten minutes a run
    try:
        fiscal.main([s for s in range(FIRST, CURRENT + 3, 2) if os.path.isdir(os.path.join(P.DATA, str(s), "bills"))])
    except Exception as e:  # noqa: BLE001  (never holds the run back)
        print(f"fiscal notes: failed ({type(e).__name__}: {e})")

"""Alabama's bills from the Legislature's open REST API, "ALISON 3rd Party Access" (https://alaleg.gov/api; its
Swagger page alaleg.gov/api/docs/, the spec inside swagger-ui-init.js). The Legislature pointed us to it on 2026-12-21
in answer to the data request of 2026-12-02 (notes/data-requests.md): no key, JSON, GET only. One request at a time, a
second apart, with fetch.py's User-Agent (statebilltracker.org).

What it has, and what each part becomes (the shape fetch.py saved from the old GraphQL endpoint, so convert.py reads both
alike):
- /sessions: every session ("2027RS", "2027OS", "2026SS1"), with its dates.
- /instruments/{session}?page=N, 500 a page until a short page (bills, resolutions, confirmations): the House and
  Senate bills (instrumentType "B") -> bills.json's records. Field names are the GraphQL's, except sponsorName and
  cosponsorNames ("Boyd (B)"; "Chestnut (P); England (C)") where GraphQL had member ids: kept as `sponsor` and
  `cosponsorNames`. No enrolled or re-enrolled PDF link: made from the introduced one's pattern when the record has an
  enrolled date (".../2026RS/HB1-int.pdf" -> "HB1-enr.pdf", as the files are named). The new fields
  isLocalLegislation, isConstitutionalAmendment, passedHouse/passedSenate, currentBody and the reading dates are kept.
- /histories/{session}?page=N: every instrument's history lines -> history.json's lines (bills only), in id order as
  GraphQL gave them; sortOrder is kept. The roll call's number is on the line (rollCallNbr, voteTitle "R 223"), but not
  its tally or members: those come from Open States' copy of the roll call (openstates_source.official_votes()).
- /birs/{session}?page=N: the budget isolation resolutions with their roll call numbers -> birs.json.
- /fiscal-notes/{session}?page=N: each fiscal note's PDF, description ("Introduced", "Enacted") and dates ->
  fiscal_notes.json (not read by the converter yet).
- /meetings (recent and upcoming) and /agendas?page=N (their agenda items: meetingId, instrumentNbr, and once voted the
  committee's recommendation and tally) -> agendas.json, as fetch.py's GraphQL agendas() wrote it.
- No members, no committees, no member votes, no bill texts (only PDF links): members and committees stay as last read
  from GraphQL (data/al/members/, with the 2026 winners from elected_2026.json); member votes from Open States.

The API takes no "changed since" filter: a session's lists are read whole (2026: about 6 instrument pages, 28 history
pages, 2 BIR pages, 3 fiscal-note pages, about 40 requests and 13 MB). A run skips the histories, BIRs and fiscal notes
when the bill list is the same as the last one read and those were read in the last 20 hours.
"""
import gzip, hashlib, json, os, re, time, urllib.error, urllib.request

BASE = "https://alaleg.gov/api"
PAGE = 500
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DELAY = 1.0
BILL = re.compile(r"^(HB|SB)\d+$")
LAST = [0.0]
STATS = {"requests": 0, "failures": 0}


class Refused(Exception):
    """The server turned us away (401/403/429, a redirect, or an answer that isn't JSON)."""


def get(path, params=None, out_of_time=lambda: False):
    """The JSON answer to GET BASE+path, or None after three tries. Raises Refused when turned away."""
    url = BASE + path + (("?" + "&".join(f"{k}={v}" for k, v in params.items())) if params else "")
    for attempt in range(3):
        if out_of_time():
            return None
        wait = LAST[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        STATS["requests"] += 1
        req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json",
                                                   "Accept-Encoding": "gzip"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw, kind, enc = r.read(), r.headers.get("Content-Type") or "", r.headers.get("Content-Encoding")
            LAST[0] = time.time()
            if enc == "gzip":
                raw = gzip.decompress(raw)
            if "json" not in kind:
                raise Refused(f"{path}: answered {kind or 'no type'}, not JSON")
            return json.loads(raw)
        except Refused:
            raise
        except urllib.error.HTTPError as e:
            LAST[0] = time.time()
            STATS["failures"] += 1
            if e.code in (401, 403, 429) or 300 <= e.code < 400:
                raise Refused(f"{path}: HTTP {e.code}" + (f", moved to {e.headers.get('Location')}" if 300 <= e.code < 400 else ""))
            if e.code == 404:
                return None
        except Exception:  # noqa: BLE001 (a passing failure: tried again)
            LAST[0] = time.time()
            STATS["failures"] += 1
        time.sleep(10 * (attempt + 1))
    print(f"{path}: failed three times", flush=True)
    return None


def pages(path, out_of_time=lambda: False):
    """Every row of a paged list, or None when a page couldn't be read (never a part list)."""
    out, page = [], 1
    while True:
        rows = get(path, {"page": page}, out_of_time)
        if rows is None or not isinstance(rows, list):
            return None
        out += rows
        if len(rows) < PAGE:
            return out
        page += 1


def sessions(out_of_time=lambda: False):
    return get("/sessions", None, out_of_time) or []


ENROLLED = (("enrolledFileUrl", "enrolledDate", "-enr.pdf"), ("reenrolledFileUrl", "reenrolledDate", "-reenr.pdf"))


def bill_record(x, year):
    """An instrument in the GraphQL era's shape (fetch.py's BILL_FIELDS), with the API's own extra fields."""
    b = {**x, "id": str(x.get("id") or ""), "sessionYear": year, "sponsor": x.get("sponsorName") or "",
         "sponsorId": None, "cosponsorIds": "", "companionOid": None}
    intro = x.get("introducedFileUrl") or ""
    for field, day, end in ENROLLED:
        if not b.get(field):
            b[field] = re.sub(r"-int\.pdf$", end, intro) if intro.endswith("-int.pdf") and x.get(day) else None
    return b


def line_record(x):
    """A history line in the GraphQL era's shape: tallies left empty (Open States' roll calls fill them)."""
    return {**x, "id": str(x.get("id") or ""), "yeas": None, "nays": None}


def digest(rows):
    keep = [(r.get("instrumentNbr"), r.get("updatedAt"), r.get("lastActionDate"), r.get("currentStatus")) for r in rows]
    return hashlib.sha1(json.dumps(sorted(keep, key=str)).encode()).hexdigest()


def read_session(year, folder, state, save, load, today, out_of_time=lambda: False):
    """The year's bills, history lines and BIRs (and fiscal notes) into folder, in fetch.py's files. Returns (bills,
    lines, birs); a list that couldn't be read keeps its last copy. state: the year's state.json, updated in place."""
    s = f"{year}RS"
    rows = pages(f"/instruments/{s}", out_of_time)
    path = os.path.join(folder, "bills.json")
    if rows is None:
        last = load(path) or {}
        print(f"{s} bills: unreadable; kept the last copy", flush=True)
        bills = last.get("bills") or []
        same = True
    else:
        bills = [bill_record(x, year) for x in rows if x.get("instrumentType") == "B" and BILL.match(x.get("instrumentNbr") or "")]
        d = digest(bills)
        same = d == state.get("api_digest")
        if bills:
            save({"read": today, "source": "alaleg.gov/api", "bills": bills}, path)
            state["bills"] = today
            state["api_digest"] = d
    recent = (time.time() - float(state.get("api_lists_at") or 0)) < 20 * 3600
    lines_path, birs_path = os.path.join(folder, "history.json"), os.path.join(folder, "birs.json")
    if same and recent and os.path.exists(lines_path) and os.path.exists(birs_path):
        print(f"{s}: bill list unchanged; histories and BIRs read {round((time.time() - float(state['api_lists_at'])) / 3600)} h ago",
              flush=True)
        return bills, (load(lines_path) or {}).get("lines", []), (load(birs_path) or {}).get("birs", [])
    ok = True
    lines = pages(f"/histories/{s}", out_of_time) if bills else []
    if lines is None:
        ok = False
        print(f"{s} history: unreadable; kept the last copy", flush=True)
        lines = (load(lines_path) or {}).get("lines", [])
    else:
        ids = [x.get("id") for x in lines]
        if len(set(ids)) != len(ids):
            ok = False
            print(f"{s} history: {len(ids) - len(set(ids))} lines twice (changed while read?); kept the last copy", flush=True)
            lines = (load(lines_path) or {}).get("lines", [])
        else:
            lines = [line_record(x) for x in sorted(lines, key=lambda x: int(x.get("id") or 0))
                     if BILL.match(x.get("instrumentNbr") or "")]
            if lines or not os.path.exists(lines_path):
                save({"read": today, "source": "alaleg.gov/api", "lines": lines}, lines_path)
                state["history"] = today
    birs = pages(f"/birs/{s}", out_of_time) if bills else []
    if birs is None:
        ok = False
        birs = (load(birs_path) or {}).get("birs", [])
    else:
        birs = [x for x in birs if BILL.match(x.get("instrumentNbr") or "")]
        save({"read": today, "source": "alaleg.gov/api", "birs": birs}, birs_path)
        state["birs"] = today
    notes = pages(f"/fiscal-notes/{s}", out_of_time) if bills else []
    if notes is not None:
        save({"read": today, "notes": [x for x in notes if BILL.match(x.get("instrumentNbr") or "")]},
             os.path.join(folder, "fiscal_notes.json"))
    if ok and bills:
        state["api_lists_at"] = time.time()
    return bills, lines, birs


def agendas(save, folder, today, days, out_of_time=lambda: False):
    """Upcoming committee meetings with the bills on their agendas: {"HB61": [["House Economic Development and Tourism",
    "2026-02-04T14:30:00"]]} into folder/agendas.json, as fetch.py's GraphQL agendas() wrote it (two or three requests:
    /meetings, then /agendas's pages). A failure keeps the last file."""
    from datetime import date, datetime, timedelta
    from zoneinfo import ZoneInfo
    zone = ZoneInfo("America/Chicago")
    meets = get("/meetings", None, out_of_time)
    items = pages("/agendas", out_of_time) if meets is not None else None
    if meets is None or items is None:
        print("agendas: no answer; the last copy is kept", flush=True)
        return
    lo, hi = (date.fromisoformat(today) - timedelta(days=1)).isoformat(), (date.fromisoformat(today) + timedelta(days=days + 1)).isoformat()
    by_meeting = {}
    for a in items:
        if BILL.match(a.get("instrumentNbr") or ""):
            by_meeting.setdefault(a.get("meetingId"), []).append(a["instrumentNbr"])
    out, n = {}, 0
    for m in meets:
        if re.search(r"cancel", " ".join(m.get(k) or "" for k in ("title", "description", "locationName", "locationDetails")), re.I):
            continue
        bills = by_meeting.get(m.get("id")) or []
        if not bills or not m.get("startDate") or not lo <= m["startDate"][:10] <= hi:
            continue
        try:
            when = datetime.fromisoformat(m["startDate"].replace("Z", "+00:00")).astimezone(zone)
        except ValueError:
            continue
        name = re.sub(r"\s+", " ", m.get("committeeName") or "").strip()
        c = re.fullmatch(r"(.+?) \((House|Senate|Joint)\)", name)
        if c:
            name = f"{c.group(2)} {c.group(1)}"
        else:
            house = m.get("body") if m.get("body") in ("House", "Senate", "Joint") else "Joint"
            name = name or re.sub(r"\s+(Standing\s+)?Meeting$", "", (m.get("title") or "").strip())
            name = name if name.startswith(house) else f"{house} {name}"
        n += 1
        entry = [name, when.strftime("%Y-%m-%dT%H:%M:00")]
        for b in bills:
            if entry not in out.setdefault(b, []):
                out[b].append(entry)
    os.makedirs(folder, exist_ok=True)
    save(out, os.path.join(folder, "agendas.json"))
    print(f"agendas: {len(out)} bills on {n} meetings (of {len(meets)} meetings, {len(items)} agenda items)", flush=True)

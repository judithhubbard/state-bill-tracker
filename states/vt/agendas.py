#!/usr/bin/env python3
"""Vermont's committee agendas, from the Legislature's own site (2026-12-18, the owner's approval; replacing LegiScan's
calendar of each bill).

- /committee/loadAllMeetings/<biennium> (JSON, "data"): the meetings to come, each with CommitteeMeetingID, CommName
  ("House Committee on Judiciary", "Joint Information Technology Oversight Committee"), MeetingDate ("Friday, December
  18, 2026"), TimeSlot ("10:00 AM"), BuildingName, RoomNbr, Room, Published ("1" when the agenda is posted). A meeting
  called off leaves the list (and an agenda can say "Canceled"): only meetings still listed count. Read every run (one
  request); the next biennium's answers 404 until it convenes.
- /committee/agenda/<biennium>/<CommitteeMeetingID> (HTML): the posted agenda: "Room 10 and Zoom", the day, "Last
  Updated 12/17/2026 3:09 PM", the livestream page, then each time ("10:00 AM") with its business ("H.141 An act
  relating to ...", "Walk-through", "Committee Discussion") and witnesses. Read when the meeting is first listed with
  its agenda posted, when its list entry changes, and again once a day for meetings in the next two days (agendas are
  updated the day before), one request every 30.5 seconds (states/vt/site.py) within --minutes, soonest first.

Into data/vt/agendas/<biennium>/: meetings.json (the last list, rewritten only when it changes), <id>.json (an agenda as
read: {"listed": its list entry, "updated": "Last Updated", "items": [[time, text]], "canceled", "live"}) and
file_times.json (when each was read). Agendas of past meetings are dropped after 30 days.

for_bills(biennium, number) -> {record number: [[committee, "2027-01-14T10:00:00", {"room", "live"}]]}: the bills
on upcoming meetings (today's and later), as convert.py's agendas() returns them; number("H.141") -> "H141".
Usage: python3 states/vt/agendas.py [--minutes 6]
"""
import glob, html, json, os, re, sys, time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.vt import profile as P
from states.vt import site as SITE

FOLDER = os.path.join(P.DATA, "agendas")
DAY = 86400
TIME = re.compile(r"^(\d{1,2}:\d\d\s*[AP]\.?M\.?)\b\s*(.*)$", re.I)
BILL = re.compile(r"(?<![A-Za-z.])([HS])\.\s?(\d{1,4})\b")


def _read(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(path + ".tmp", path)


def day_of(m):
    """A meeting's day, "2026-12-18", from "Friday, December 18, 2026"."""
    try:
        return datetime.strptime(re.sub(r"^\w+,\s*", "", (m.get("MeetingDate") or "").strip()), "%B %d, %Y").date().isoformat()
    except ValueError:
        return ""


def clock(t):
    """"10:00 AM" -> "10:00"; anything else -> ""."""
    m = re.match(r"(\d{1,2}):(\d\d)\s*([AP])\.?M", (t or "").strip(), re.I)
    if not m:
        return ""
    h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "P" else 0)
    return f"{h:02d}:{m.group(2)}"


def committee(name):
    """"House Committee on Judiciary" -> "House Judiciary"; "Senate Committee on Health and Welfare" -> "Senate Health and
    Welfare"; a joint committee as named."""
    n = re.sub(r"\s+", " ", (name or "").strip())
    m = re.match(r"(House|Senate) Committee on (?:the )?(.+)$", n)
    return f"{m.group(1)} {m.group(2)}" if m else n


DAY_LINE = re.compile(r"^(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), ([A-Z][a-z]+ \d{1,2}, \d{4})$")


def page_facts(body):
    """An agenda page as {"updated", "items": [[time, text, day]], "canceled", "live"}: each line of the agenda's own
    part (after "AGENDA"), with the time slot and day it falls under. A committee's agenda is its week's ("February 3,
    2026 - February 6, 2026", then each day's heading, "Wednesday, February 4, 2026"): every meeting of the week opens
    the same page, so for_bills() takes only the items under the meeting's own day."""
    t = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    live = re.search(r"href=\"(https://legislature\.vermont\.gov/committee/streaming/[^\"]+)\"", t)
    t = re.sub(r"(?is)<(script|style|head).*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</tr>|</h\d>", "\n", t)
    lines = [re.sub(r"\s+", " ", html.unescape(x)).strip() for x in re.sub(r"<[^>]+>", " ", t).split("\n")]
    lines = [x for x in lines if x]
    start = next((i for i, x in enumerate(lines) if x == "AGENDA"), None)
    body_lines = lines[start + 1:] if start is not None else lines
    upd = next((re.sub(r"^Last Updated\s*", "", x) for x in body_lines if x.startswith("Last Updated")), None)
    items, at, day = [], "", ""
    for x in body_lines:
        d = DAY_LINE.match(x)
        if d:
            try:
                day, at = datetime.strptime(d.group(1), "%B %d, %Y").date().isoformat(), ""
                continue
            except ValueError:
                pass
        m = TIME.match(x)
        if m:
            at = clock(m.group(1))
            x = m.group(2).strip()
            if not x:
                continue
        if x.startswith("Last Updated") or x.startswith("If you have any questions"):
            continue
        items.append([at, x, day])
    canceled = any(re.search(r"\bcancel+ed\b", x, re.I) for x in body_lines[:8])
    return {"updated": upd, "items": items, "canceled": canceled, "live": live.group(1) if live else None}


def bienniums(today=None):
    """The running biennium and, from November of an even year, the next (which answers 404 until it convenes)."""
    today = today or date.today()
    y = today.year
    out = [str(y + 1 if y % 2 else y)]
    if y % 2 == 0 and today.month >= 11:
        out.insert(0, str(y + 2))
    return out


def fetch(minutes=6):
    stop = time.time() + minutes * 60
    now = time.time()
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    soon = (datetime.now(ZoneInfo(P.TIMEZONE)).date() + timedelta(days=2)).isoformat()
    read = changed = 0
    try:
        for bien in bienniums():
            folder = os.path.join(FOLDER, bien)
            times = _read(os.path.join(folder, "file_times.json"), {}) or {}
            if not SITE.left(stop):
                break
            status, body, _ = SITE.get(f"/committee/loadAllMeetings/{bien}")
            try:
                data = json.loads(body.decode("utf-8")) if status == 200 and body else None
            except ValueError:
                data = None
            if not data or not isinstance(data.get("data"), list):
                if status != 404:
                    print(f"vt agendas {bien}: meetings not read (HTTP {status})", file=sys.stderr)
                continue
            if data != _read(os.path.join(folder, "meetings.json")):
                _write(os.path.join(folder, "meetings.json"), data)
            times["meetings"] = int(time.time())
            todo = []
            for m in data["data"]:
                mid, day = str(m.get("CommitteeMeetingID") or ""), day_of(m)
                if not mid.isdigit() or not day or day < today or str(m.get("Published")) != "1":
                    continue
                saved = _read(os.path.join(folder, f"{mid}.json"))
                last = times.get(mid) or 0
                if not saved:
                    todo.append((0, day, mid, m))
                elif saved.get("listed") != m:
                    todo.append((1, day, mid, m))
                elif day <= soon and now - last > DAY:
                    todo.append((2, day, mid, m))
            for _, day, mid, m in sorted(todo, key=lambda x: (x[0], x[1])):
                if not SITE.left(stop):
                    break
                status, body, _ = SITE.get(f"/committee/agenda/{bien}/{mid}")
                times[mid] = int(time.time())
                if status == 200 and body:
                    facts = dict(page_facts(body), listed=m)
                    path = os.path.join(folder, f"{mid}.json")
                    old = _read(path)
                    if facts != old:
                        _write(path, facts)
                        changed += 1
                    read += 1
                _write(os.path.join(folder, "file_times.json"), times)
            # Agendas of meetings over a month ago go.
            listed = {str(m.get("CommitteeMeetingID")) for m in data["data"]}
            for f in glob.glob(os.path.join(folder, "[0-9]*.json")):
                x = _read(f) or {}
                if os.path.basename(f)[:-5] not in listed and day_of(x.get("listed") or {}) < \
                        (date.today() - timedelta(days=30)).isoformat():
                    os.remove(f)
            _write(os.path.join(folder, "file_times.json"), times)
    except SITE.Refused as e:
        print(f"vt agendas: {e}; stopping for this run", file=sys.stderr)
    print(f"vt agendas: {read} agendas read, {changed} new or changed", file=sys.stderr)


def meetings(biennium, today=None):
    """The upcoming meetings still listed, with their agendas: [(list entry, agenda or None)]."""
    today = today or datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    folder = os.path.join(FOLDER, str(biennium))
    out = []
    for m in (_read(os.path.join(folder, "meetings.json"), {}) or {}).get("data") or []:
        mid = str(m.get("CommitteeMeetingID") or "")
        if day_of(m) >= today:
            out.append((m, _read(os.path.join(folder, f"{mid}.json"))))
    return out


def for_bills(biennium, number, today=None):
    """{record number: [[committee, when, {"room", "live"}]]} for the bills on upcoming agendas (see the docstring)."""
    out = {}
    for m, ag in meetings(biennium, today):
        if not ag or ag.get("canceled"):
            continue
        day = day_of(m)
        name = committee(m.get("CommName") or m.get("LongName"))
        room = " ".join(x for x in (m.get("Room") or "", f"(Room {m['RoomNbr']})" if m.get("RoomNbr") and m.get("Room") else "") if x).strip() \
            or (f"Room {m['RoomNbr']}" if m.get("RoomNbr") else "")
        where = ", ".join(x for x in (room, (m.get("BuildingName") or "").strip()) if x)
        extra = {k: v for k, v in (("room", where), ("live", ag.get("live"))) if v}
        start = clock(m.get("TimeSlot") or m.get("StartTime"))
        seen = {}
        items = ag.get("items") or []
        dated = any(len(i) > 2 and i[2] for i in items)
        for i in items:
            at, text = i[0], i[1]
            if dated and (len(i) < 3 or i[2] != day):
                continue  # (another day of the week's agenda: its own meeting gives it)
            for h, num in BILL.findall(text):
                rec = number(f"{h}.{int(num)}")
                if rec and rec not in seen:
                    seen[rec] = at or start
        for rec, at in seen.items():
            e = [name, f"{day}T{at or '00:00'}:00"] + ([dict(extra)] if extra else [])
            if e not in out.setdefault(rec, []):
                out[rec].append(e)
    for v in out.values():
        v.sort(key=lambda e: e[1])
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    fetch(float(args[args.index("--minutes") + 1]) if "--minutes" in args else 6)

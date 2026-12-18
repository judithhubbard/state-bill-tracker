#!/usr/bin/env python3
"""Maine's committee meetings ahead (public hearings and work sessions) from the Legislature's own calendar (2026-12-18,
the owner's approval; legislature.maine.gov/backend/, which robots.txt allows), for the bills' "Next:" lines, agenda tags
and calendar files. Maine had no agendas from 2026-12-17, when it left LegiScan (whose calendar for Maine was thin), until
this.

Two requests a run, in Maine's own job (the JSON the Legislature's calendar page reads):
- getCalendarEventsRawByDayLocation?startDate=2026-03-09&endDate=2026-03-14&OnlyPHWS=true: each committee meeting
  ("EventType" PH, a public hearing, or WS, a work session; "Host" the joint committee; "FromDateTime" local time;
  "Location"; "Cancelled", "Postponed");
- getCalendarEventsBills?startDate=...&endDate=...: the papers on each meeting (EventId, LD, PaperNumber "HP1492",
  Legislature). Nominations (SC papers, LD 0) are left out.
endDate is exclusive (the week of 2026-03-09 to 03-13 needs endDate=2026-03-14). The window: three days back to four weeks
ahead. Kept whole in data/me/meetings.json (a failed read keeps the last copy); convert.py's agendas() reads it at build
time, from today on, leaving out cancelled and postponed meetings.
Usage: python3 states/me/meetings.py
"""
import json, os, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states.me import profile as P

BASE = "https://legislature.maine.gov/backend/breeze/data/"
EVENTS = BASE + "getCalendarEventsRawByDayLocation?startDate={a}&endDate={b}&OnlyPHWS=true"
BILLS = BASE + "getCalendarEventsBills?startDate={a}&endDate={b}"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
PATH = os.path.join(P.DATA, "meetings.json")


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"}), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def read_file():
    try:
        return json.load(open(PATH, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def fetch():
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date()
    a, b = (today - timedelta(days=3)).isoformat(), (today + timedelta(days=29)).isoformat()
    try:
        events = get(EVENTS.format(a=a, b=b))
        time.sleep(2)
        papers = get(BILLS.format(a=a, b=b))
    except (urllib.error.URLError, OSError, ValueError) as e:
        print(f"me meetings: the Legislature's calendar didn't answer ({type(e).__name__}); the last copy stays", flush=True)
        return
    if not isinstance(events, list) or not isinstance(papers, list):
        print("me meetings: an unexpected answer; the last copy stays", flush=True)
        return
    keep = ("Id", "EventType", "FromDateTime", "ToDateTime", "Location", "Host", "CommitteeName", "CommitteeCode", "Cancelled",
            "Postponed", "Description")
    out = {"read": datetime.now(ZoneInfo(P.TIMEZONE)).isoformat(timespec="seconds"), "from": a, "to": b,
           "events": sorted(({k: e.get(k) for k in keep} for e in events if isinstance(e, dict) and e.get("Id")), key=lambda e: (e["FromDateTime"] or "", e["Id"])),
           "bills": sorted(([p.get("EventId"), p.get("Legislature"), p.get("PaperNumber"), p.get("LD")] for p in papers
                            if isinstance(p, dict) and (p.get("LD") or 0) > 0), key=lambda x: (x[0] or 0, x[2] or ""))}
    old = read_file()
    if {k: v for k, v in old.items() if k != "read"} != {k: v for k, v in out.items() if k != "read"}:
        os.makedirs(P.DATA, exist_ok=True)
        with open(PATH + ".tmp", "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=0)
        os.replace(PATH + ".tmp", PATH)
    ahead = [e for e in out["events"] if (e["FromDateTime"] or "")[:10] >= today.isoformat()]
    print(f"me meetings: {len(ahead)} committee meetings from today ({sum(1 for e in ahead if e['Cancelled'] or e['Postponed'])} "
          f"cancelled or postponed), {len(out['bills'])} bills on them in {a}..{b}", flush=True)


def agendas(session, today=None):
    """Bills on committee meetings from today on: {"HLD2213": [["Joint Transportation", "2026-03-09T10:00:00", "hearing",
    {"room": "State House, Room 126"}], ...]} for the Legislature starting in `session` (a work session has no kind: "On
    the committee's agenda"). Cancelled and postponed meetings are left out."""
    d = read_file()
    if not d.get("events"):
        return {}
    today = today or datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    leg = P.legislature(session)
    ev = {e["Id"]: e for e in d["events"] if (e.get("FromDateTime") or "")[:10] >= today and not e.get("Cancelled")
          and not e.get("Postponed") and e.get("EventType") in ("PH", "WS") and (e.get("CommitteeName") or e.get("Host"))}
    out = {}
    for eid, l, paper, ld in d.get("bills") or []:
        e = ev.get(eid)
        if not e or l != leg or not paper or paper[:1] not in "HS":
            continue
        entry = [f"Joint {(e.get('CommitteeName') or e.get('Host')).strip()}".replace(" And ", " and "), e["FromDateTime"][:19]]
        if e["EventType"] == "PH":
            entry.append("hearing")
        if (e.get("Location") or "").strip():
            entry.append({"room": e["Location"].strip()})
        num = f"{paper[0]}LD{int(ld)}"
        if entry not in out.setdefault(num, []):
            out[num].append(entry)
    for v in out.values():
        v.sort(key=lambda x: x[1])
    return out


if __name__ == "__main__":
    fetch()

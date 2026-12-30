#!/usr/bin/env python3
"""Maine's committee steps the same day, from each bill's page on the Legislature's site (2026-12-27, the owner: Pro's
alerts within hours; Open States' bulk file, the source, is rebuilt about once a day). The page's "Committee Docket" has
the joint committee's lines with their dates: "Work Session Held" (with "TABLED" when tabled), "Voted" with the vote
("OTP-AM", "ONTP", "REFERRED"), "Reported Out" with the report. Open States' file has the same lines, written the same
way ("Voted: OTP-AM", chamber "J"), a day later: openstates_source.py's build() adds each line the file doesn't have yet
(`merge()` below), and once the file has it, the file's copy is the only one.

The floor's lines aren't on the bill page (its "Chamber Status" is LawMakerWeb, which robots.txt bars): those still come
from Open States, and the floor's roll calls from the Legislature's PDFs (rollcalls.py).

Which pages, each run (legislature.maine.gov/legis/bills/display_ps.asp; robots.txt bars only the search pages and
LawMakerWeb), at least 1.5 s apart, at most --minutes:
1. each bill on a work session of the last three days (data/me/meetings.json, meetings.py's copy of the Legislature's
   calendar) once the meeting is two hours old and the page wasn't read since; then again, at most every 12 hours,
   until the page shows a line of the meeting's day or later;
2. each bill whose committee voted to report it (a "Voted" line, from the page or Open States) and isn't reported out
   yet, once a day.
Only the sitting Legislature (the current session). A refusal (403, 429, 503), three failed requests or ten slow answers
in a row stop the run; the next goes on. Kept in data/me/docket_<session>.json: {"rows": {"1": [["2025-03-18", "Voted",
"OTP-AM"], ...]}, "read": {"1": "2026-03-18T15:02:11-04:00"}}.
Usage: python3 states/me/docket.py [--minutes 5] [--session 2025] [--test LD ...]
"""
import html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states.me import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
PAGE = "https://legislature.maine.gov/legis/bills/display_ps.asp?LD={ld}&snum={snum}"
GAP = 1.5
MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
TZ = ZoneInfo(P.TIMEZONE)


def path(session):
    return os.path.join(P.DATA, f"docket_{session}.json")


def load(session):
    try:
        d = json.load(open(path(session), encoding="utf-8"))
        return {"rows": d.get("rows") or {}, "read": d.get("read") or {}}
    except (OSError, ValueError):
        return {"rows": {}, "read": {}}


def save(session, d):
    tmp = path(session) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=0, sort_keys=True)
    os.replace(tmp, path(session))


def day(s):
    """"Mar 18, 2025" -> "2025-03-18"."""
    m = re.match(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (\d{4})", (s or "").strip())
    return f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}" if m and m.group(1) in MONTHS else ""


def parse(page):
    """A bill page -> its committee docket, [["2025-03-18", "Voted", "OTP-AM"], ...] in the page's order, or None when
    the page has no docket table at all (not a bill page)."""
    m = re.search(r"Committee Docket</span>(.*?)</TABLE>", page, re.S | re.I)
    if not m:
        return None
    out = []
    for row in re.findall(r"<tr>(.*?)(?=<tr>|$)", m.group(1), re.S | re.I):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip()
                 for c in re.findall(r"<td[^>]*>(.*?)(?=<td|</tr>|$)", row, re.S | re.I)]
        if len(cells) >= 2 and day(cells[0]) and cells[1]:
            out.append([day(cells[0]), cells[1], cells[2] if len(cells) > 2 else ""])
    return out


def line(row):
    """A docket row as Open States writes the line: "Voted: OTP-AM", "Work Session Held"."""
    return f"{row[1]}: {row[2]}" if row[2] else row[1]


def same(a, b):
    return re.sub(r"\s+", " ", a).strip().upper() == re.sub(r"\s+", " ", b).strip().upper()


def session_now():
    """The sitting Legislature's first year: the newest with saved records, up to next year (the new Legislature
    convenes in early December after the election: the 133rd's work sessions of December 2026 are 2027's)."""
    year = datetime.now(TZ).year
    keys = [int(k) for base in (os.path.join(P.DATA, "openstates"), os.path.join(P.DATA, "official"))
            for k in (os.listdir(base) if os.path.isdir(base) else []) if k.isdigit() and int(k) <= year + 1]
    return max(keys + [P.session_of(year)])


def wanted(session, d, now, history):
    """The LDs to read this run, most urgent first: [(ld, why)]. history: {ld: [(date, text), ...]} of the committee's
    lines the saved records have (Open States' and this file's)."""
    leg = P.legislature(session)
    try:
        cal = json.load(open(os.path.join(P.DATA, "meetings.json"), encoding="utf-8"))
    except (OSError, ValueError):
        cal = {}
    events = {e["Id"]: e for e in cal.get("events") or [] if e.get("EventType") == "WS" and not e.get("Cancelled")
              and not e.get("Postponed") and e.get("FromDateTime")}
    out, seen = [], set()
    for eid, l, paper, ld in cal.get("bills") or []:
        e = events.get(eid)
        if not e or l != leg or not ld:
            continue
        start = datetime.fromisoformat(e["FromDateTime"][:19]).replace(tzinfo=TZ)
        if not (now - timedelta(days=3) <= start <= now - timedelta(hours=2)):
            continue
        ld = str(int(ld))
        read = d["read"].get(ld)
        read = datetime.fromisoformat(read) if read else None
        shown = any(r[0] >= start.date().isoformat() for r in d["rows"].get(ld) or []) or \
            any(dt >= start.date().isoformat() for dt, _ in history.get(ld) or [])
        if read is None or read < start + timedelta(hours=2) or (not shown and now - read >= timedelta(hours=12)):
            if ld not in seen:
                seen.add(ld)
                out.append((ld, f"work session {start:%b %-d}"))
    today = now.date().isoformat()
    for ld, lines in sorted(history.items(), key=lambda kv: int(kv[0])):
        voted = [dt for dt, t in lines if re.match(r"Voted:\s*(?![\s]|REFER)", t, re.I)]
        if not voted or ld in seen:
            continue
        if any(dt >= max(voted) and re.match(r"Reported Out", t, re.I) for dt, t in lines):
            continue
        read = d["read"].get(ld)
        if read and read[:10] == today:
            continue
        seen.add(ld)
        out.append((ld, "voted, not reported out yet"))
    return out


def committee_lines(session):
    """{ld: [(date, text), ...]}: the committee's lines in the session's saved records (the Legislature's own services'
    as official_source.py built them, else Open States' tables as openstates_source.py built them) and in this file."""
    out = {}
    folder = os.path.join(P.DATA, "official", str(session), "bill")
    if P.SOURCE != "official" or not os.path.isdir(folder):
        folder = os.path.join(P.DATA, "openstates", str(session), "bill")
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            m = re.fullmatch(r"LD(\d+)\.json", f)
            if not m:
                continue
            try:
                b = json.load(open(os.path.join(folder, f), encoding="utf-8")).get("bill") or {}
            except (OSError, ValueError):
                continue
            out[m.group(1)] = [((a.get("date") or "")[:10], a.get("action") or "") for a in b.get("history") or []
                               if a.get("chamber") == "J"]
    for ld, rows in load(session)["rows"].items():
        out.setdefault(ld, []).extend((r[0], line(r)) for r in rows)
    return out


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def fetch(minutes, only=None, session=None):
    session = session or session_now()
    snum = P.legislature(session)
    now = datetime.now(TZ)
    d = load(session)
    todo = [(ld, "asked") for ld in only] if only else wanted(session, d, now, committee_lines(session))
    print(f"me docket: {len(todo)} bill pages to read (Legislature {snum})", flush=True)
    stop = time.time() + minutes * 60
    last, wait, slow, errors, n, new = 0.0, GAP, 0, 0, 0, 0
    for ld, why in todo:
        if time.time() > stop:
            print(f"me docket: out of time; {len(todo) - n} left for the next run", flush=True)
            break
        time.sleep(max(0.0, last + wait - time.time()))
        last = time.time()
        try:
            page = get(PAGE.format(ld=ld, snum=snum))
        except urllib.error.HTTPError as e:
            print(f"me docket: LD {ld}: HTTP {e.code}", flush=True)
            errors += 1
            if e.code in (403, 429, 503) or errors >= 3:
                break
            continue
        except Exception as e:
            print(f"me docket: LD {ld}: {type(e).__name__}", flush=True)
            errors += 1
            if errors >= 3:
                break
            continue
        took = time.time() - last
        wait = max(GAP, took)
        slow = slow + 1 if took > 10 else 0
        n += 1
        rows = parse(page)
        if rows is None:
            print(f"me docket: LD {ld}: no committee docket on the page", flush=True)
            continue
        old = d["rows"].get(ld) or []
        new += sum(1 for r in rows if r not in old)
        d["rows"][ld] = rows
        d["read"][ld] = datetime.now(TZ).isoformat(timespec="seconds")
        if n % 20 == 0:
            save(session, d)
        if slow >= 10:
            print("me docket: the site is answering slowly; stopping for this run", flush=True)
            break
    if n:
        save(session, d)
    print(f"me docket: read {n} pages, {new} committee lines new to this file", flush=True)


def merge(key, bills):
    """Adds the saved docket lines of the Legislature starting in `key` that the records (bills: {"LD2116": record}, as
    openstates_source.py's build() makes them) don't have yet, each as the committee's line ("J"), before the floor's
    lines of its day. Returns the number added."""
    n = 0
    for ld, rows in load(key)["rows"].items():
        b = bills.get(f"LD{ld}")
        if not b:
            continue
        hist = b.setdefault("history", [])
        have = [((a.get("date") or "")[:10], a.get("action") or "") for a in hist if a.get("chamber") == "J"]
        added = False
        for r in rows:
            text = line(r)
            if any(dt == r[0] and same(t, text) for dt, t in have):
                continue
            hist.append({"date": r[0], "action": text, "chamber": "J", "chamber_id": 0, "importance": 0})
            have.append((r[0], text))
            added = True
            n += 1
        if added:
            # (Stable: the day's committee lines first, as Open States' lines are put; each keeps its order.)
            hist.sort(key=lambda a: ((a.get("date") or "")[:10], a.get("chamber") != "J"))
            b["status_date"] = max(b.get("status_date") or "", max(r[0] for r in rows))
    return n


def main(argv):
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 5
    only = [str(int(x)) for x in argv[argv.index("--test") + 1:] if x.isdigit()] if "--test" in argv else None
    session = int(argv[argv.index("--session") + 1]) if "--session" in argv else None
    fetch(minutes, only, session)


if __name__ == "__main__":
    main(sys.argv[1:])

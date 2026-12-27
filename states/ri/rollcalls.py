#!/usr/bin/env python3
"""Rhode Island's floor roll calls from the General Assembly's own vote reports (webserver.rilegislature.gov, which has no
robots.txt; read 2026-12-27): the official source for each member's vote, which Open States' file lacks for about a fifth
of the floor votes (most of the House's in 2024) and LegiScan's copy has with tallies that sometimes differ.

- Days: each house's index (HVotes/ and SVotes/, "House Session Days": every day with a roll call since 2023), and each
  day's list (votes.asp, POST votedate=5/26/2026): one entry a roll call, with its report's id (votereport.asp?id=22594).
- Reports: the sequence number, the day and time, the caption's lines ("CALENDAR", "ITEM 6   2026-H 7183", "Kislak
  Environ Nat Res", "BENCHMARKING/REPORTING ACT 2026", "PASSAGE"), the tally (yeas, nays, not voting, recused) and each
  member's vote ("Y Abney", "NV Azzinaro", "N Brien"; the presiding officer as "Mr. Speaker", "Madam President").
  Kinds: a bill's roll call (its number in the caption, with "SUB A" when a substitute), the "CONSENT CALENDAR" (one roll
  call passing every bill on that day's consent calendar: the report names none; states/ri/openstates_source.py ties it to
  the bills the histories place on that day's consent calendar and pass that day), the attendance "ROLL CALL", and
  appointments (left out).
- Kept in data/ri/rollcalls.json: {"days": {"H": {"2026-05-26": [ids]}}, "reports": {"H22594": {...}}}. A day is read
  once, and again while it's within the last 10 days (the clerks post a day's reports within a day or two); a report once.
  Requests 2 seconds apart, as statebilltracker.org. A failed request leaves that day or report for the next run.

Usage: python3 states/ri/rollcalls.py [--minutes N] [--years 2026]
"""
import html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, timedelta

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import window as W
from states.ri import profile as P

SITE = "https://webserver.rilegislature.gov/"
FOLDER = {"H": "HVotes", "S": "SVotes"}
PATH = os.path.join(P.DATA, "rollcalls.json")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
PAUSE = 2.0
FRESH = 10  # days a day's list is read again
_last = [0.0]


class Blocked(Exception):
    pass


def get(url, data=None):
    wait = PAUSE - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers={"User-Agent": AGENT})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode("latin-1")
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise Blocked(f"{e.code} from {url}")
        raise
    finally:
        _last[0] = time.time()


def load():
    try:
        with open(PATH, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"days": {"H": {}, "S": {}}, "reports": {}}


def save(db):
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    os.replace(tmp, PATH)


def iso(mdy):
    m, d, y = (int(x) for x in mdy.split("/"))
    return f"{y:04d}-{m:02d}-{d:02d}"


def days_listed(h):
    """The house's session days with roll calls, as ISO days."""
    page = get(SITE + FOLDER[h] + "/")
    return sorted({iso(x) for x in re.findall(r"<option[^>]*>\s*(\d{1,2}/\d{1,2}/\d{4})", page, re.I)})


def day_ids(h, day):
    y, m, d = day.split("-")
    page = get(SITE + FOLDER[h] + "/votes.asp", {"votedate": f"{int(m)}/{int(d)}/{y}"})
    return [int(x) for x in re.findall(r"votereport\.asp\?id=(\d+)", page, re.I)]


BILL = re.compile(r"\b(\d{4})-([HS])\s*0*(\d+)\b(\s+SUB\s+[A-Z])?")
MONTHS = {m: i for i, m in enumerate("JANUARY FEBRUARY MARCH APRIL MAY JUNE JULY AUGUST SEPTEMBER OCTOBER NOVEMBER DECEMBER".split(), 1)}


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def parse_report(page):
    """One report's fields, or None when the page isn't one."""
    seq = re.search(r"SEQUENCE NO\.\s*(\d+)", page)
    when = re.search(r"(?:MONDAY|TUESDAY|WEDNESDAY|THURSDAY|FRIDAY|SATURDAY|SUNDAY),\s+([A-Z]+)\s+(\d{1,2}),\s+(\d{4})\s*(?:<br\s*/?>)?\s*([\d:]+\s*[AP]M)?", page)
    pre = re.search(r"<pre>(.*?)</pre>", page, re.S | re.I)
    if not (when and pre):
        return None
    lines = [text(x) for x in re.split(r"<br\s*/?>", pre.group(1), flags=re.I)]
    lines = [x for x in lines if x]
    tally = {}
    for k, rx in (("yea", r"YEAS\s*-\s*(\d+)"), ("nay", r"NAYS\s*-\s*(\d+)"), ("nv", r"NOT VOTING\s*-\s*(\d+)"), ("recused", r"RECUSED\s*-\s*(\d+)")):
        m = re.search(rx, page)
        tally[k] = int(m.group(1)) if m else 0
    votes = [[v, text(n)] for v, n in re.findall(r'<span[^>]*display:\s*inline-block;?"?>\s*(Y|N|NV|R)\s*</span>(?:&nbsp;|\s)*([^<\r\n]+)', page)]
    bills = []
    for m in BILL.finditer(" ".join(lines)):
        bills.append([f"{m.group(2)}{int(m.group(3))}", int(m.group(1)), bool(m.group(4))])
    return {"seq": int(seq.group(1)) if seq else 0, "date": f"{when.group(3)}-{MONTHS.get(when.group(1), 0):02d}-{int(when.group(2)):02d}",
            "time": (when.group(4) or "").strip(), "lines": lines, "bills": bills, "votes": votes, **tally}


def fetch(minutes=10, years=None):
    db = load()
    deadline = time.time() + minutes * 60
    today = date.today()
    years = years or W.years(today)
    first, recent = f"{min(years)}-01-01", (today - timedelta(days=FRESH)).isoformat()
    n_days = n_reports = 0
    try:
        for h in ("H", "S"):
            have = db["days"].setdefault(h, {})
            for day in days_listed(h):
                if day < first or int(day[:4]) not in years or (day in have and day < recent):
                    continue
                if time.time() > deadline:
                    raise TimeoutError
                have[day] = day_ids(h, day)
                n_days += 1
        todo = [(h, i) for h in ("H", "S") for day, ids in sorted(db["days"].get(h, {}).items()) if int(day[:4]) in years
                for i in ids if f"{h}{i}" not in db["reports"]]
        for h, i in todo:
            if time.time() > deadline:
                raise TimeoutError
            r = parse_report(get(f"{SITE}{FOLDER[h]}/votereport.asp?id={i}"))
            if r:
                db["reports"][f"{h}{i}"] = r
                n_reports += 1
                if n_reports % 100 == 0:
                    save(db)
                    print(f"ri roll calls: {n_reports} reports read", flush=True)
    except TimeoutError:
        print("ri roll calls: out of time; the rest next run", flush=True)
    except Blocked as e:
        print(f"ri roll calls: STOPPED, the site refused us ({e}); nothing more is asked until someone looks", flush=True)
    except (urllib.error.URLError, OSError) as e:
        print(f"ri roll calls: the site didn't answer ({type(e).__name__}); the rest next run", flush=True)
    save(db)
    left = sum(1 for h in ("H", "S") for ids in db["days"].get(h, {}).values() for i in ids if f"{h}{i}" not in db["reports"])
    print(f"ri roll calls: {n_days} days and {n_reports} reports read; {len(db['reports'])} kept, {left} still to read", flush=True)


# ---------------------------------------------------------------- into the records (states/ri/openstates_source.py)

# The presiding officer, listed by title: the Speaker (Joseph Shekarchi since 2021), the Senate President (Dominick
# Ruggerio until he died in April 2025, Valarie Lawson since).
PRESIDING = {"mr. speaker": ("H", ("shekarchi",)), "madam speaker": ("H", ()), "mr. president": ("S", ("ruggerio",)),
             "madam president": ("S", ("lawson",))}
CONSENT = re.compile(r"Placed on (?:the )?(House|Senate) Consent Calendar \((\d\d)/(\d\d)/(\d{4})\)", re.I)
PASSED = re.compile(r"(House|Senate) (?:read and passed|passed\b)", re.I)
MOTION = re.compile(r"passage|concurrence|amend|veto|overrid|reconsider|ruling|adopt", re.I)


def desc_of(r):
    """The motion as LegiScan's desc: the caption's last line ("PASSAGE", "IN CONCURRENCE", "AS AMENDED", "PASSAGE OF
    AMENDMENT"), with the one before it when that one is a motion too (the Senate's "Approval of Amendment" / "Passage")."""
    lines = [x for x in r["lines"] if not BILL.search(x)]
    t = " ".join(x for x in lines[-2:] if MOTION.search(x)).lower() if lines else ""
    if re.search(r"overrid|veto", t):
        return "Override Of The Governor's Veto"
    if "amendment" in t and "as amended" not in t:
        return "Approval Of Amendment"
    if "concurrence" in t:
        return "Passage In Concurrence"
    if "as amended" in t:
        return "Passage As Amended"
    if "reconsider" in t:
        return "Reconsideration"
    return "Passage"


def complete_days(db, key):
    """(house, day) of the session whose every listed report has been read."""
    return {(h, d) for h in ("H", "S") for d, ids in (db.get("days") or {}).get(h, {}).items()
            if d.startswith(str(key)) and ids and all(f"{h}{i}" in db["reports"] for i in ids)}


def merge(key, rolls, bid_of, hist_of, sat, persons, match, person, db=None):
    """Open States' roll calls [(order, roll, members)] with the official ones in place of theirs on each day read whole:
    a bill's roll call (its number in the caption), and the consent calendar's for each bill the history places on that
    day's consent calendar and passes that day (when the house held two consent calendar votes that day, each bill takes
    the later: the second is the calendar as amended). match(name, house) -> an Open States id or None; person(id, house,
    name) records the member."""
    db = db if db is not None else load()
    done = complete_days(db, key)
    if not done:
        return rolls
    out = [x for x in rolls if (x[1]["chamber"], x[1]["date"]) not in done]
    consent = {}
    for bid, hist in hist_of.items():
        placed = set()
        for a in hist:
            m = CONSENT.match(a["action"])
            if m:
                placed.add(({"House": "H", "Senate": "S"}[m.group(1).capitalize()], f"{m.group(4)}-{m.group(2)}-{m.group(3)}"))
            m = PASSED.match(a["action"])
            if m and ({"House": "H", "Senate": "S"}[m.group(1).capitalize()], a["date"]) in placed:
                consent.setdefault(({"House": "H", "Senate": "S"}[m.group(1).capitalize()], a["date"]), []).append(bid)
    last_consent = {}
    for k, r in db["reports"].items():
        if (k[0], r["date"]) in done and r["lines"] and r["lines"][0].upper().startswith("CONSENT CALENDAR"):
            if r["seq"] >= last_consent.get((k[0], r["date"]), ("", -1))[1]:
                last_consent[(k[0], r["date"])] = (k, r["seq"])
    presiding = {}
    for title, (h, fams) in PRESIDING.items():
        hits = [pid for pid, hs in sat.items() if h in hs and (persons[pid].get("family") or "").lower() in fams]
        if len(hits) == 1:
            presiding[title] = hits[0]
    for k, r in db["reports"].items():
        h = k[0]
        if (h, r["date"]) not in done:
            continue
        if r["lines"] and r["lines"][0].upper().startswith("CONSENT CALENDAR"):
            targets = consent.get((h, r["date"]), []) if last_consent.get((h, r["date"]), ("",))[0] == k else []
        else:
            targets = [bid_of[n] for n, y, sub in r["bills"] if y == key and n in bid_of]
        if not targets:
            continue
        members = []
        for v, name in r["votes"]:
            if name.lower() == "vacant":  # (an empty seat, listed "NV Vacant")
                continue
            pid = presiding.get(name.lower()) or match(name, h) or f"ri:{h}:{name}"
            person(pid, h, name)
            members.append({"people_id": pid, "vote_id": {"Y": 1, "N": 2}.get(v, 3),
                            "vote_text": {"Y": "Yea", "N": "Nay"}.get(v, "NV")})
        vac = sum(1 for _, name in r["votes"] if name.lower() == "vacant")
        roll = {"date": r["date"], "desc": desc_of(r), "yea": r["yea"], "nay": r["nay"], "nv": r["nv"] + r["recused"] - vac,
                "absent": 0, "total": r["yea"] + r["nay"] + r["nv"] + r["recused"] - vac, "passed": int(r["yea"] > r["nay"]),
                "chamber": h, "chamber_id": 0, "official": f"{SITE}{FOLDER[h]}/votereport.asp?id={k[1:]}"}
        for bid in dict.fromkeys(targets):
            out.append(((r["date"], h, r["seq"], k), dict(roll, bill_id=bid), members))
    return out


def main(argv):
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 10
    years = [int(y) for y in argv[argv.index("--years") + 1].split(",")] if "--years" in argv else None
    fetch(minutes, years)


if __name__ == "__main__":
    main(sys.argv[1:])

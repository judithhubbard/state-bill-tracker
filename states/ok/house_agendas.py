#!/usr/bin/env python3
"""Oklahoma House committee meetings and their agendas, from the House site's own data service (cms.okhouse.gov/graphql,
the "events" that www.okhouse.gov's calendar draws; its robots.txt is the stock file with every line commented out,
checked 2026-12-30), into data/ok/house_agendas.json: [{"title", "start" (local, "2026-04-06T09:30"), "location",
"cancelled", "bills": ["SB1427", ...]}], the meetings from yesterday to WINDOW days ahead, sorted. Read every run (one
or two requests: 100 meetings a page, 2 s apart); the file is written only when what it holds changes. A failure keeps
the last file and never holds the run back. convert.py's agendas() puts these on LegiScan's calendar entries (states/ok/
NOTES.md: cancellations, times, agendas revised).

Checked on February to May 2026 (288 meetings, 96 cancelled): every bill on a House agenda was on LegiScan's calendar for
that day too; 15 of LegiScan's entries were for meetings the House had cancelled; February's first 49 meetings had no
agenda items in the service (posted only as documents), so an empty agenda says nothing about a bill.
Usage: python3 states/ok/house_agendas.py [--from YYYY-MM-DD --to YYYY-MM-DD --out file]   (a test window)
"""
import json, os, re, sys, time, urllib.request, urllib.robotparser
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ok"))
PATH = os.path.join(DATA, "house_agendas.json")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
URL = "https://cms.okhouse.gov/graphql"
WINDOW = 45  # days ahead
TZ = ZoneInfo("America/Chicago")
QUERY = ('query { events(filters:{startDatetime:{gte:"%s",lte:"%s"}}, pagination:{start:%d,limit:100}, '
         'sort:["startDatetime:asc"]) { meta { pagination { total } } data { attributes { title startDatetime location '
         'isCancelled agenda { info } } } } }')
BILL = re.compile(r">\s*(HB|SB|HJR|SJR)\s*0*(\d{1,4})\s*<")


def allowed():
    rp = urllib.robotparser.RobotFileParser()
    try:
        with urllib.request.urlopen(urllib.request.Request("https://cms.okhouse.gov/robots.txt", headers={"User-Agent": AGENT}), timeout=30) as r:
            rp.parse(r.read().decode("utf-8", "replace").splitlines())
    except urllib.error.HTTPError as e:
        return e.code == 404  # (no robots.txt: nothing barred)
    return rp.can_fetch(AGENT, URL)


def fetch(start, end):
    out, n = [], 0
    while True:
        body = json.dumps({"query": QUERY % (start, end, n)}).encode()
        req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json", "User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.load(r)
        ev = d["data"]["events"]
        out += [e["attributes"] for e in ev["data"]]
        n += 100
        if n >= ev["meta"]["pagination"]["total"] or not ev["data"]:
            return out
        time.sleep(2)


def meetings(events):
    out = []
    for a in events:
        t = datetime.fromisoformat(a["startDatetime"].replace("Z", "+00:00")).astimezone(TZ)
        bills = []
        for item in a.get("agenda") or []:
            for kind, num in BILL.findall(item.get("info") or ""):
                if f"{kind}{num}" not in bills:
                    bills.append(f"{kind}{num}")
        out.append({"title": re.sub(r"\s+", " ", a.get("title") or "").strip(), "start": t.strftime("%Y-%m-%dT%H:%M"),
                    "location": (a.get("location") or "").strip(), "cancelled": bool(a.get("isCancelled")), "bills": bills})
    return sorted(out, key=lambda m: (m["start"], m["title"]))


def main(argv):
    opt = dict(zip(argv[::2], argv[1::2]))
    first = opt.get("--from") or (date.today() - timedelta(days=1)).isoformat()
    last = opt.get("--to") or (date.today() + timedelta(days=WINDOW)).isoformat()
    path = opt.get("--out") or PATH
    try:
        if not allowed():
            print("House agendas: robots.txt now bars the data service; not read (ask the owner)")
            return
        got = meetings(fetch(f"{first}T00:00:00Z", f"{last}T23:59:59Z"))
    except Exception as e:  # noqa: BLE001 (kept the last file)
        print(f"House agendas: not read ({type(e).__name__}: {str(e)[:120]}); kept the last file")
        return
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = None
    n = sum(len(m["bills"]) for m in got)
    if got == have:
        print(f"House agendas: {len(got)} meetings, {n} bills, unchanged")
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(got, f, indent=0)
    os.replace(path + ".tmp", path)
    print(f"House agendas: {len(got)} meetings ({sum(m['cancelled'] for m in got)} cancelled), {n} bills")


if __name__ == "__main__":
    main(sys.argv[1:])

#!/usr/bin/env python3
"""The House's recordings of its committee meetings and floor sessions (2026-12-03: the bills' "Video" links), from
its Video Archive page (www.house.mi.gov/VideoArchive; robots.txt allows everything). The page lists the current year's
recordings grouped by committee ("Agriculture", "Appropriations - Human Services", "Session" for the floor), each a link
to the House's own player named by committee code and day: /VideoArchivePlayer?video=HAGRI-022626.mp4 (a second
recording that day ends "-2": HAPPR-042026-2.mp4, Session-091526-2.mp4). Earlier years come from the same page's year
filter (/VideoArchive?handler=ArchiveVideoPartial&Year=2025&Type=All, the request its Filter button makes), read once
each after the year ends. The site leaves out an intermediate certificate: contacts.py's ca_bundle() supplies it.

The bills each committee meeting took up: the meetings fetch.py's agendas() reads (legislature.mi.gov's meeting pages:
committee, time and the bills on the agenda) are kept here once they're past (met.json), so meetings from 2026-12-03 on.
The Senate's video is on a separate host (Castus) with no list of its own here: not linked.

Kept: data/mi/videos.json {"files": [["2026-02-26", "Agriculture", "HAGRI-022626.mp4"], ...], "done": [years],
"read": day}; data/mi/<session>/met.json {bill: [["House Agriculture", "2026-02-26T09:00:00"], ...]}. One or two
requests a day. convert.py's videos() ties them to bills.

Usage: python3 states/mi/videos.py
"""
import html, json, os, re, subprocess, sys, time
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.mi import profile as P
from states import window as W

SITE = "https://www.house.mi.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"


def page(url, ca):
    time.sleep(1)
    r = subprocess.run(["curl", "-sSfL", "--max-time", "90", "-A", AGENT, "--cacert", ca, url], capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else None


def files(page):
    """The archive's list -> [["2026-02-26", "Agriculture", "HAGRI-022626.mp4"], ...]."""
    out = []
    for group, body in re.findall(r"<strong>\s*(.*?)\s*\|\s*<span[^>]*>\s*\d+ Videos?\s*</span>\s*</strong>(.*?)(?=<strong>|\Z)",
                                  page, re.S):
        group = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", group)).split())
        for name in re.findall(r'VideoArchivePlayer\?video=([A-Za-z]+-\d{6}(?:-\d+)?\.mp4)"', body):
            m = re.search(r"-(\d\d)(\d\d)(\d\d)(?:-\d+)?\.mp4$", name)
            out.append([f"20{m[3]}-{m[1]}-{m[2]}", group, name])
    return out


def keep_meetings(session):
    """Past meetings from fetch.py's agendas.json (yesterday to three weeks ahead) into met.json."""
    folder = os.path.join(P.DATA, f"{session}-{session + 1}")
    try:
        ag = json.load(open(os.path.join(folder, "agendas.json")))
    except (OSError, ValueError):
        return
    path = os.path.join(folder, "met.json")
    try:
        met = json.load(open(path))
    except (OSError, ValueError):
        met = {}
    today, n = date.today().isoformat(), 0
    for bill, meets in ag.items():
        for name, when in [m[:2] for m in meets]:
            if when[:10] < today and name.startswith("House ") and [name, when] not in met.setdefault(bill, []):
                met[bill].append([name, when])
                n += 1
    with open(path + ".tmp", "w") as f:
        json.dump(met, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    if n:
        print(f"videos: {n} past House meetings' bills kept", flush=True)


def main(session):
    keep_meetings(session)
    path = os.path.join(P.DATA, "videos.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    today = date.today()
    if have.get("read") == today.isoformat():
        return
    from states.mi.contacts import ca_bundle
    ca = ca_bundle()
    got = {e[2]: e for e in have.get("files") or []}
    done = set(have.get("done") or [])
    for y in range(max(W.first_session(), 2023), today.year + 1):
        if str(y) in done:
            continue
        body = page(f"{SITE}/VideoArchive" if y == today.year else
                    f"{SITE}/VideoArchive?handler=ArchiveVideoPartial&Year={y}&Type=All", ca)
        rows = files(body or "")
        if not rows:
            print(f"videos {y}: the House's archive not read; kept the last list", flush=True)
            continue
        for e in rows:
            got[e[2]] = e
        if y < today.year:
            done.add(str(y))
    have = {"files": sorted(got.values()), "done": sorted(done), "read": today.isoformat()}
    with open(path + ".tmp", "w") as f:
        json.dump(have, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    print(f"videos: {len(have['files'])} House recordings ({', '.join(sorted(done))} done)", flush=True)


if __name__ == "__main__":
    y = date.today().year
    main(y if y % 2 else y - 1)

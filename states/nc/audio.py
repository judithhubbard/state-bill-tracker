#!/usr/bin/env python3
"""The House's floor sessions as sound recordings (2026-12-03: the bills' "Audio" links), from the House's document
site on www.ncleg.gov: /Documents/9 (House Documents) has a folder per session ("2025-2026 Session"), each with an
"Audio Archives" folder of years ("2025", "2026"), each listing one file per day the House sat ("07-02-2026.mp3",
"08-05-2026 (Part 1 - Capitol).mp3", "10-07-2026 Extra Session.mp3"), each a link to
https://webservices.ncleg.gov/ViewDocSiteFile/<id>. The Senate keeps no such archive, and the committee rooms' audio
is live only (www.ncleg.gov/Audio). We read only the folder pages (robots.txt allows them, crawl-delay 2: fetch.py's
get()), never the recordings.

Kept in data/nc/audio.json: {"files": [["2026-07-02", "07-02-2026.mp3", url], ...], "folders": {year: folder id},
"done": [years read after they ended], "read": day}. Read once a day: the session folders, then each year's folder
that isn't done (a past year's once more after it ends). About ten requests. convert.py's videos() ties a bill's
House floor votes to the day's file, only when the House has one file that day (a day in parts can't say which part).

Usage: python3 states/nc/audio.py
"""
import html, json, os, re, sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.nc import profile as P
from states import window as W

ROOT = "/Documents/9"


def folders(page):
    """A folder page's subfolders: {name: id} (navigateToFolder(9, 17897, 'Audio Archives'))."""
    return {html.unescape(n): int(i) for i, n in re.findall(r"navigateToFolder\(9, (\d+), (?:'|&#x27;)([^'&]+)(?:'|&#x27;)\)", page)}


def files(page):
    """A folder page's files: [["2026-07-02", "07-02-2026.mp3", url], ...]."""
    out = []
    for url, name in re.findall(r'<a href="(https://webservices\.ncleg\.gov/ViewDocSiteFile/\d+)"[^>]*>\s*<i [^>]*></i>([^<]+)</a>', page):
        name = html.unescape(name).strip()
        m = re.match(r"(\d\d)-(\d\d)-(\d{4})\b", name)
        if m and name.lower().endswith(".mp3"):
            out.append([f"{m[3]}-{m[1]}-{m[2]}", name, url])
    return out


def main(get):
    """get(path) is fetch.py's (the page's text, fetch.MISSING or None)."""
    path = os.path.join(P.DATA, "audio.json")
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    today = date.today()
    if have.get("read") == today.isoformat():
        return
    years = {str(y) for y in range(W.first_session(), today.year + 1)}
    known, done = dict(have.get("folders") or {}), set(have.get("done") or [])
    if years - done - set(known):  # a year whose folder isn't known yet: the session folders again
        root = get(ROOT)
        if not isinstance(root, str):
            print("audio: House documents not read; kept the last list", flush=True)
            return
        for name, fid in folders(root).items():
            m = re.match(r"(\d{4})-(\d{4}) Session$", name)
            if not m or not ({m[1], m[2]} & years) or {m[1], m[2]} <= done | set(known):
                continue
            session = get(f"{ROOT}/{fid}")
            arch = folders(session).get("Audio Archives") if isinstance(session, str) else None
            page = get(f"{ROOT}/{arch}") if arch else None
            if isinstance(page, str):
                known.update({y: i for y, i in folders(page).items() if y in years})
    got = {e[2]: e for e in have.get("files") or []}
    for y, fid in sorted(known.items()):
        if y in done or y not in years:
            continue
        page = get(f"{ROOT}/{fid}")
        if not isinstance(page, str):
            print(f"audio {y}: not read; kept the last list", flush=True)
            continue
        for e in files(page):
            got[e[2]] = e
        if int(y) < today.year:
            done.add(y)
    have = {"files": sorted(got.values()), "folders": known, "done": sorted(done), "read": today.isoformat()}
    with open(path + ".tmp", "w") as f:
        json.dump(have, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    print(f"audio: {len(have['files'])} House floor recordings ({', '.join(sorted(known))})", flush=True)


if __name__ == "__main__":
    from states.nc import fetch
    main(fetch.get)

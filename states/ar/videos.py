#!/usr/bin/env python3
"""Which meetings took up a bill, with their video (2026-12-03: the bills' "Video" links), from each bill's own page on
arkleg.state.ar.us (/Bills/Detail?id=HB1050&ddBienniumSession=2025%2F2025R). The page's "Meetings" list names every
committee meeting and floor session the bill was in, each with its day and time, its name ("Senate City, County -
Local Affairs", "House Meeting" for the House's daily session, "Senate Floor Session") and its room, and a "Video" link
to the Legislature's video service (sg001-harmony.sliq.net, its PowerBrowser at the meeting, with mediaStartTime at
the bill: "...PowerBrowserV2/20250128/-1/30567?mediaStartTime=20250128100399&viewMode=1"). We read only the bill
pages (robots.txt allows everything but ChatGPT's agents), never the video service, which bars robots.

Kept in data/ar/<biennium>/videos_<2025R>.json: {"HB1050": {"sig": the bill's history when read, "read": day,
"m": [["2025-01-28T10:00", "Senate City, County - Local Affairs", url or ""], ...]}}. A bill is read when its history
(ChamberActions.txt or the page copy: the count and last time of its actions) changed since, and, while its session is
this year's, again when a meeting it was listed for without a video is now past (videos are posted after the meeting).
Bills with the newest actions first; at most `minutes` a run, through fetch.py's request() (one a second). A finished
session's bills are read once (about 2,000 a regular session).

Usage (a test): python3 states/ar/videos.py HB1050 2025
"""
import html, json, os, re, sys, time
from datetime import date, datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

SITE = "https://arkleg.state.ar.us"


def path_of(session):
    from states.ar import convert as C
    return os.path.join(C.folder(session), f"videos_{C.P.session_id(session)}.json")


def load(session):
    try:
        with open(path_of(session)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(session, got):
    p = path_of(session)
    with open(p + ".tmp", "w") as f:
        json.dump(got, f, separators=(",", ":"))
    os.replace(p + ".tmp", p)


def meetings(page):
    """A bill page's "Meetings" rows -> [["2025-01-28T10:00", "Senate City, County - Local Affairs", video url or ""]]."""
    i = page.find("<h3>Meetings</h3>")
    if i < 0:
        return []
    j = page.find("<h3>", i + 10)
    out = []
    for r in re.split(r'role="row"', page[i:j if j > 0 else len(page)])[2:]:
        when = re.search(r"(\d{1,2})/(\d{1,2})/(\d{4})(?:&nbsp;|\s)+(\d{1,2}):(\d\d) ([AP])M", r)
        name = re.search(r"<b>(.*?)</b>", r, re.S)
        if not when or not name:
            continue
        mo, d, y, hh, mm, ap = when.groups()
        hour = int(hh) % 12 + (12 if ap == "P" else 0)
        video = re.search(r'href="(https://sg001-harmony\.sliq\.net/[^"]*PowerBrowserV2/[^"]+)"', r)
        out.append([f"{y}-{int(mo):02d}-{int(d):02d}T{hour:02d}:{mm}",
                    " ".join(html.unescape(re.sub(r"<[^>]+>", " ", name.group(1))).split()),
                    html.unescape(video.group(1)) if video else ""])
    return out


def sig(bill):
    acts = bill.get("actions") or []
    return f"{len(acts)}:{max((a.get('Action Datetime') or '' for a in acts), default='')}"


def run(request, sessions, minutes=8):
    """Reads the pages of bills that are new or changed since read, newest session first, within minutes. request(url,
    label) is fetch.py's. Never raises (but fetch.py's Refused passes through)."""
    from states.ar import convert as C
    stop = time.time() + minutes * 60
    today = date.today().isoformat()
    for s in sorted(sessions, reverse=True):
        sid = C.P.session_id(s)
        try:
            bills = C.all_bills(s)
        except Exception as e:  # noqa: BLE001
            print(f"videos {sid}: no bills ({e.__class__.__name__})", flush=True)
            continue
        got = load(s)
        live = s >= date.today().year

        def due(n):
            g = got.get(n)
            if not g or g.get("sig") != sig(bills[n]):
                return True
            return live and any(not u and g.get("read", "") <= w[:10] < today for w, _, u in g.get("m") or [])
        todo = [n for n in bills if due(n)]
        todo.sort(key=lambda n: sig(bills[n]).split(":", 1)[1], reverse=True)
        read = 0
        for n in todo:
            if time.time() > stop:
                break
            body = request(f"{SITE}/Bills/Detail?id={n}&ddBienniumSession={C.biennium(s)}%2F{sid}", f"videos {sid} {n}")
            if body is None:
                continue
            page = body.decode("utf-8", "replace")
            if "<h1" not in page:
                continue
            got[n] = {"sig": sig(bills[n]), "read": today, "m": meetings(page)}
            read += 1
            if read % 50 == 0:
                save(s, got)
        if read:
            save(s, got)
        with_video = sum(1 for g in got.values() if any(u for _, _, u in g.get("m") or []))
        print(f"videos {sid}: {read} bill pages read, {len(todo) - read} left; {with_video} of {len(got)} bills have a "
              f"meeting video", flush=True)
        if time.time() > stop:
            return


if __name__ == "__main__":
    import urllib.request
    req = urllib.request.Request(f"{SITE}/Bills/Detail?id={sys.argv[1]}&ddBienniumSession="
                                 f"{int(sys.argv[2]) - (int(sys.argv[2]) + 1) % 2}%2F{sys.argv[2]}{'R' if int(sys.argv[2]) % 2 else 'F'}",
                                 headers={"User-Agent": "statebilltracker.org (a free, nonpartisan bill tracker)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        for m in meetings(r.read().decode("utf-8", "replace")):
            print(m)

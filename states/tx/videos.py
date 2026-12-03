#!/usr/bin/env python3
"""Which House and Senate meetings have a recording (2026-12-03: the bills' "Video" links), into
data/tx/<code>/videos.json. robots.txt allows both (house.texas.gov: "User-agent: *  Allow: /"; senate.texas.gov bars
only /_assets, /bin, /kids, /hola, /tsn); we read their lists, never the videos.

- The House's video list, house.texas.gov/api/GetVideoEvents/<89>/R/published/committee and .../floor (what the
  House's video pages read): every recorded meeting of the session, {"id": 22757, "date": "10/05/26", "time": "9:00AM",
  "name": "Insurance", "EventUrl": "https://house.texas.gov/videos/22757", ...}; the floor's are named "89th Legislative
  Session". Two requests.
- The Senate's archive, senate.texas.gov/av-archive.php?sess=89&yr=2025&mo=04: a month's broadcasts, a row each
  ("04/08/2025", "Senate Committee on Education K-16 (Part II)", videoplayer.php?vid=21650). January to June of the
  session's year (the regular session; July's are the special sessions'): six requests, a second apart.

Kept as {"house": [[day, time, name, url], ...], "house_floor": [[day, time, url], ...], "senate": [[day, title, url],
...], "_read": when, "_whole": read after the session ended}. The current session's once a day while it meets, an
earlier one once. A failed request keeps the last copy. convert.py's videos() ties a bill's hearings and floor days to
them (only where one recording of that committee or house is listed that day).

Usage: python3 states/tx/videos.py [year]   (default: the current session)
"""
import html, json, os, re, sys, time, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.tx import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"


def get(url):
    time.sleep(1)
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def day(s):
    """"10/05/26", "5/25/23", "04/08/2025" -> "2026-10-05"."""
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$", (s or "").strip())
    if not m:
        return ""
    y = int(m.group(3))
    return f"{y + 2000 if y < 100 else y}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"


def house(leg, kind):
    rows = json.loads(get(f"https://house.texas.gov/api/GetVideoEvents/{leg}/R/published/{kind}"))
    out = []
    for x in rows if isinstance(rows, list) else []:
        d, url = day(x.get("date")), x.get("EventUrl") or ""
        if not d or not re.match(r"https://house\.texas\.gov/videos/\d+$", url) or x.get("status") != "published":
            continue
        e = [d, (x.get("time") or "").strip(), re.sub(r"\s+", " ", x.get("name") or "").strip(), url]
        out.append(e if kind == "committee" else [e[0], e[1], e[3]])
    return sorted(out)


def senate(leg, year):
    out = []
    for mo in range(1, 7):
        page = get(f"https://senate.texas.gov/av-archive.php?sess={leg}&yr={year}&mo={mo:02d}&lang=en")
        for d, title, vid in re.findall(r'<tr><td>(\d\d/\d\d/\d{4})</td><td class="av-prog">(.*?)</td>.*?videoplayer\.php\?vid=(\d+)', page, re.S):
            title = html.unescape(re.sub(r"\s+", " ", re.sub(r"(?s)<div>.*", "", title))).strip()
            out.append([day(d), title, f"https://senate.texas.gov/videoplayer.php?vid={vid}&lang=en"])
    return sorted(out)


def main(year):
    code = P.code_of(year)
    path = os.path.join(P.DATA, code, "videos.json")
    now = datetime.now(ZoneInfo(P.TIMEZONE))
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    if have.get("_whole") or have.get("_read", "")[:10] == now.date().isoformat():
        return
    # Only while the session can hold hearings on its bills (January to June of its year), and once after.
    if now.year < year or (now.year == year and now.month == 1 and now.day < 8):
        return
    leg = code[:-1]
    got = dict(have)
    for key, read in (("house", lambda: house(leg, "committee")), ("house_floor", lambda: house(leg, "floor")),
                      ("senate", lambda: senate(leg, year))):
        try:
            rows = read()
        except Exception as e:  # noqa: BLE001  (a failed list keeps the last copy)
            print(f"videos {code} {key}: {e.__class__.__name__}: {e}", file=sys.stderr)
            got["_failed"] = True
            continue
        if rows or key not in have:
            got[key] = rows
    failed = got.pop("_failed", False)
    got["_read"] = now.isoformat(timespec="minutes")
    if not failed and (now.year, now.month) > (year, 7):
        got["_whole"] = True
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(got, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    print(f"videos {code}: {len(got.get('house', []))} House meetings, {len(got.get('house_floor', []))} House floor days, "
          f"{len(got.get('senate', []))} Senate broadcasts")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))

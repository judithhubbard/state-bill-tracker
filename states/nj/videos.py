#!/usr/bin/env python3
"""Which committee meetings have a recording (2026-12-03: the bills' "Video" links), from the Legislature's media
archive: www.njleg.gov/api/videoRetrieval/getCommitteeParams/<committee code>/<year> lists the year's meetings of one
committee, each {"Agenda_Date_Parameter": "2026-10-05-10:00:00", "Agenda_Type": "M", "Audio_Video": "V" (video) or "A"
(audio only), "Archive_Name": "2026/SBA/1005-1000AM-M0-1.mp4" (none: no recording yet), ...}: the same committee, day and
time as the session's BAGENDA.TXT, which names the bills. Into data/nj/videos_<session>.json: {code: [[date parameter,
type, "V"/"A", archive name], ...]}. Once a day, one request a second, for the committees that met this year (a past
year once). robots.txt allows all; a failed request keeps that committee's last list. convert.videos() links each bill
to the meeting's player page, www.njleg.gov/archived-media/<year>/<code>-meeting-list/media-player?..."""
import json, os, sys, time, urllib.request, zipfile
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.nj import profile as P

API = "https://www.njleg.gov/api/videoRetrieval/getCommitteeParams"


def main(session):
    path = os.path.join(P.DATA, f"videos_{session}.json")
    now = datetime.now(ZoneInfo(P.TIMEZONE))
    try:
        have = json.load(open(path))
    except (OSError, ValueError):
        have = {}
    if have.get("_read", "")[:10] == now.date().isoformat():
        print(f"videos_{session}.json: already read today")
        return
    from states.nj import convert as C
    try:
        z = zipfile.ZipFile(os.path.join(P.DATA, f"DB{session}_TEXT.zip"))
    except (OSError, zipfile.BadZipFile):
        return
    met = {}
    for r in C._rows(z, "BAGENDA.TXT"):
        if r["Type"] != "Session" and r["Date"][-4:].isdigit():
            met.setdefault(r["CommHouse"], set()).add(int(r["Date"][-4:]))
    got = 0
    for code, years in sorted(met.items()):
        for year in sorted(y for y in years if y <= now.year):
            key = f"{code}/{year}"
            if year < now.year and key in have.get("_done", []):
                continue
            try:
                req = urllib.request.Request(f"{API}/{code}/{year}", headers={"User-Agent": "statebilltracker.org data fetch"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    body = json.loads(r.read().decode("utf-8"))
            except Exception as e:
                print(f"  videos {key}: {e}", file=sys.stderr)
                continue
            finally:
                time.sleep(1)
            rows = [x for part in body if isinstance(part, list) for x in part if isinstance(x, dict) and x.get("Agenda_Date_Parameter")]
            keep = [[x["Agenda_Date_Parameter"], x.get("Agenda_Type") or "", x.get("Audio_Video") or "", x.get("Archive_Name") or ""] for x in rows]
            old = [e for e in have.get(code, []) if not e[0].startswith(str(year))]
            have[code] = sorted(old + keep)
            if year < now.year:
                have.setdefault("_done", []).append(key)
            got += 1
    have["_read"] = now.isoformat(timespec="minutes")
    with open(path + ".tmp", "w") as f:
        json.dump(have, f, separators=(",", ":"))
    os.replace(path + ".tmp", path)
    print(f"videos_{session}.json: {got} committee lists read")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))

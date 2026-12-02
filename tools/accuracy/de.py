"""Delaware: legis.delaware.gov's own JSON endpoint for a bill's action history (states/de/fetch.py's
GetRecentReportsByLegislationId, POSTed as a Kendo grid read; twenty rows a page, so one to three requests a bill). The
endpoint wants the site's LegislationId, which only the bill list gives (about 50 pages): it's taken from the download's
saved list (data/de/<year>/list.json; ids never change). A base bill's log carries its substitute's lines ("HS 1 for HB 1
- Signed by Governor"), as our record does. No robots.txt; the download keeps one request a second."""
import json, os, re, threading

PACE = 1.0
SITE = "https://legis.delaware.gov"
ROUTINE = re.compile(r"Amendment [HS]A \d+ .*(?:Introduced and Placed With Bill|Stricken|Defeated|Adopted)|"
                     r"^(?:[HS]S \d+ for [HS]B \d+ - +)?(?:-  )?Passed In (?:House|Senate) by Voice Vote", re.I)
_IDS, _LOCK = {}, threading.Lock()


def ids(session, ctx):
    with _LOCK:
        if session not in _IDS:
            out = {}
            try:
                rows = json.load(open(ctx.path(str(session), "list.json")))
            except (OSError, ValueError):
                rows = []
            for r in rows:
                if str(r.get("LegislationTypeId")) == "1":
                    out[re.sub(r"\s+", "", r.get("LegislationNumber") or "")] = r["LegislationId"]
            _IDS[session] = out
        return _IDS[session]


def official(session, num, ctx):
    lid = ids(session, ctx).get(num)
    if not lid:
        raise LookupError(f"{num} isn't in the saved bill list (data/de/{session}/list.json), so its id is unknown")
    rows, page = [], 1
    while page <= 5:
        d = json.loads(ctx.get(f"{SITE}/json/BillDetail/GetRecentReportsByLegislationId?legislationId={lid}",
                               data={"sort": "", "page": page, "pageSize": 100, "group": "", "filter": "",
                                     "legislationId": lid}) or "{}")
        got = d.get("Data") or []
        rows += got
        if not got or len(rows) >= (d.get("Total") or 0):
            break
        page += 1
    if not rows:
        return None
    lines = []
    for a in rows:
        m = re.match(r"(\d+)/(\d+)/(\d+)", a.get("OccuredAtDateTime") or "")
        if m:
            lines.append([f"20{int(m.group(3)) % 100:02d}-{int(m.group(1)):02d}-{int(m.group(2)):02d}",
                          re.sub(r"\s+", " ", a.get("ActionDescription") or "").strip()])
    return {"lines": lines, "url": f"{SITE}/BillDetail?LegislationId={lid}"}

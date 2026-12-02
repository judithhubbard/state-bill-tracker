"""Wyoming: the Legislative Service Office's JSON API (states/wy/fetch.py's server, lsoservice.wyoleg.gov; no key, no
robots.txt), one request a bill: /api/BillInformation/<year>/<HB0010>, its actions (billActions), chapter and vetoes.
recent(): one request, the year's bill list with each bill's last action date (the download reads it every run)."""
import re

PACE = 2.0  # (the download: a second apart)
LSO = "https://lsoservice.wyoleg.gov/api"
# Paperwork states/wy/convert.py keeps but that isn't a step of the bill's progress.
ROUTINE = re.compile(r"^(?:H|S)?\s*See Mirror Bill|Assigned (?:Chapter|Enrolled) Number|Bill Number Assigned|"
                     r"Received for Introduction|^(?:H|S) Received for", re.I)


def code(num):
    m = re.match(r"([A-Z]+)(\d+)$", num)
    return f"{m.group(1)}{int(m.group(2)):04d}" if m else None


def official(session, num, ctx):
    c = code(num)
    if not c:
        return None
    import urllib.error
    try:
        d = ctx.json(f"{LSO}/BillInformation/{int(session)}/{c}", headers={"Accept": "application/json"})
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    if not isinstance(d, dict) or not d.get("bill"):
        return None
    lines = [[(a.get("statusDate") or "")[:10], a.get("statusMessage") or ""] for a in d.get("billActions") or []]
    for r in d.get("rollCalls") or []:  # veto override votes are only among the roll calls (convert.py adds them)
        if re.search(r"Override", r.get("action") or ""):
            lines.append([(r.get("voteDate") or "")[:10], r.get("action") or ""])
    stage = None
    if re.search(r"\d", str(d.get("chapter") or "")):
        stage = 5
    elif d.get("vetoes"):
        stage = 6
    return {"lines": lines, "stage": stage, "last": (d.get("lastActionDate") or "")[:10] if not lines else "",
            "words": d.get("lastAction") or "",
            "url": f"https://wyoleg.gov/Legislation/{int(session)}/{c}"}


def recent(session, ctx, since):
    rows = ctx.json(f"{LSO}/BillInformation/{int(session)}", headers={"Accept": "application/json"})
    out = []
    for x in rows or []:
        if x.get("specialSessionValue") or (x.get("lastActionDate") or "")[:10] < since:
            continue
        m = re.match(r"([A-Z]+)0*(\d+)$", x.get("bill") or "")
        if m:
            out.append(m.group(1) + m.group(2))
    return out

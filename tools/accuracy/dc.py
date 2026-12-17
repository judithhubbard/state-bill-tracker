"""The District of Columbia: the Council's LIMS API (states/dc/fetch_lims.py's server and key, DC_LIMS_KEY or
~/.dc_lims_key, sent as the Authorization header, never printed), one request every 3 seconds or slower.

bulk(): one request, the same POST /BulkData/1/<period> every download run makes: every bill of the Council Period with
its whole history and status, so every permanent bill is compared (about 480 for the 26th Council). official() (one
request, LegislationDetails/<B26-0164>) is only used if the list doesn't answer."""
import json, re
from datetime import date, datetime

PACE = 4.0
API = "https://lims.dccouncil.gov/api/v2/PublicData"
STATUS = {"Official Law": 5, "Enacted": 5, "Under Congressional Review": 5, "Under Mayoral Review": 4, "Vetoed": 6}


def period(session):
    return (int(session) - 1975) // 2 + 1  # 2025 -> 26


def headers(ctx):
    k = ctx.key("DC_LIMS_KEY", "~/.dc_lims_key")
    if not k:
        raise RuntimeError("no LIMS key (DC_LIMS_KEY)")
    return {"Authorization": k, "Accept": "application/json"}


def ours(lims_number):
    """"B26-0164" -> "B164"."""
    m = re.match(r"B\d+-0*(\d+)$", lims_number or "")
    return f"B{m.group(1)}" if m else None


def record(b):
    hist = b.get("legislationHistory") or []
    lines = [[h.get("actionDate") or "", (h.get("actionDescription") or "").strip()] for h in hist]
    out = {"lines": lines, "status": b.get("status"),
           "url": f"https://lims.dccouncil.gov/Legislation/{b.get('legislationNumber')}"}
    if b.get("status") in STATUS:
        out["stage"] = STATUS[b["status"]]
        # An act the Mayor returned unsigned has status "Enacted" and its line ("Enacted without Mayor's Signature with
        # Act Number A26-0507") dated the day the Mayor's ten days run out, a week ahead (B26-0594, 2026-12-16): until
        # that day it's still on the Mayor's desk, as the site shows it.
        acts = [day(d) for d, w in lines if re.match(r"Signed by the Mayor|Enacted without Mayor|Law L\d|Override", w)]
        if out["stage"] == 5 and acts and min(acts) > date.today().isoformat():
            out["stage"] = 4
    return out


def day(s):
    """"Dec 23, 2026" -> "2026-12-23" ("" if not a date)."""
    try:
        return datetime.strptime(re.sub(r"\s+", " ", s or "").strip()[:12], "%b %d, %Y").date().isoformat()
    except ValueError:
        return (s or "")[:10] if re.match(r"\d{4}-\d\d-\d\d", s or "") else ""


def bulk(session, ctx):
    raw = ctx.get(f"{API}/BulkData/1/{period(session)}", data=b"", method="POST", headers=headers(ctx), timeout=180)
    out = {}
    for b in json.loads(raw):
        if b.get("legislationSubCategory") == "Permanent Bill" and ours(b.get("legislationNumber")):
            out[ours(b["legislationNumber"])] = record(b)
    return out


def official(session, num, ctx):
    m = re.match(r"B(\d+)$", num)
    if not m:
        return None
    n = f"B{period(session)}-{int(m.group(1)):04d}"
    try:
        d = json.loads(ctx.get(f"{API}/LegislationDetails/{n}", headers=headers(ctx), timeout=120))
    except Exception as e:
        if getattr(e, "code", None) == 404:
            return None
        raise
    if not isinstance(d, dict) or d.get("legislationNumber") != n:
        return None
    return record(d)

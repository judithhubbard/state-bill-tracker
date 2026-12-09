"""Georgia: the General Assembly's SOAP web services (states/ga/fetch.py's server, webservices.legis.ga.gov, plain
HTTP; www.legis.ga.gov's documents are out of GitHub's reach, so not used), one request a bill: Legislation's
GetLegislationDetail(LegislationId), the same call the download makes. The id comes from the session's legislation list
the download saved (data/ga/<year>/legislation.json), so no list is requested. Stages from the status codes, as
states/ga/convert.py's decode() reads them: "Signed Gov" with "Veto N" vetoed, else HDSG/SDSG (the day the governor
acted) signed, HSG/SSG sent to the governor."""
import json, os, re
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

PACE = 1.0  # (the download: three at a time)
BASE = "http://webservices.legis.ga.gov/GGAServices"
NS = "http://www.legis.ga.gov/2009/01/01/services/"
ROUTINE = re.compile(r"^House Hopper|^Senate Hopper|Withdrawn.*Recommitted$", re.I)
_IDS = {}


def ids(session, ctx):
    if session not in _IDS:
        path = ctx.path(str(session), "legislation.json")
        out = {}
        for x in json.load(open(path)):
            m = re.match(r"([A-Z]+) (\d+)$", x.get("Description") or "")
            if m:
                out[f"{m.group(1)}{int(m.group(2))}"] = x["Id"]
        _IDS[session] = out
    return _IDS[session]


def plain(el):
    kids = list(el)
    if el.get("{http://www.w3.org/2001/XMLSchema-instance}nil") == "true":
        return None
    if el.tag.rsplit("}", 1)[-1] == "StatusHistory":
        return [plain(k) for k in kids]
    if not kids:
        return (el.text or "").strip()
    return {k.tag.rsplit("}", 1)[-1]: plain(k) for k in kids}


def official(session, num, ctx):
    lid = ids(session, ctx).get(num)
    if not lid:
        return None
    env = (f'<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/"><s:Body>'
           f'<GetLegislationDetail xmlns="{NS}"><LegislationId>{escape(str(lid))}</LegislationId>'
           f'</GetLegislationDetail></s:Body></s:Envelope>').encode()
    xml = ctx.get(f"{BASE}/Legislation/Service.svc", data=env, timeout=120, headers={
        "Content-Type": "text/xml; charset=utf-8", "SOAPAction": f'"{NS}LegislationSearch/GetLegislationDetail"'})
    res = ET.fromstring(xml).find(f".//{{{NS}}}GetLegislationDetailResult")
    if res is None:
        return None
    d = plain(res)
    hist = d.get("StatusHistory") or []
    lines = [[(h.get("Date") or "")[:10], h.get("Description") or "", h.get("Code") or ""] for h in hist]
    codes = [(x[0], x[2], x[1]) for x in sorted(lines, key=lambda x: x[0])]
    stage = None
    # (A veto first: HDSG/SDSG, "Date Signed by Governor", is the day the governor acted, on a vetoed bill too: HB 1192
    # of 2025-26, HDSG and "Veto V6" both 2026-05-12, was read as a law.)
    if any(c == "Signed Gov" and w.startswith("Veto") for _, c, w in codes):
        stage = 6
    elif any(c in ("HDSG", "SDSG") or c == "Signed Gov" for _, c, w in codes):
        stage = 5
    elif any(c in ("HSG", "SSG") for _, c, w in codes):
        stage = 4
    out = {"lines": [x[:2] for x in lines],
           "url": f"https://www.legis.ga.gov/legislation/{lid}"}
    if stage is not None:
        out["stage"] = stage
    return out

"""North Carolina: the bill's own page on www.ncleg.gov (states/nc/fetch.py's server; robots.txt asks for 2 seconds
between requests, this waits 4), one request a bill: /BillLookup/<year>/<H4>, read by the download's own parse_bill():
its history (oldest first) and the session law in its heading ("House Bill 3 / SL 2025-13"). A session law is a law
(signed, without signature, over a veto); a veto line without one, a veto. recent(): the "All Bills" feed the download
reads every run (/Legislation/Bills/LastActionByYear/<year>/All/RSS: one request, every bill's last action and day)."""
import re
from states.nc import fetch as F
from accuracy import _retry as R

PACE = 4.0
ROUTINE = re.compile(r"^Sponsor (?:Added|Removed)|^Added to Calendar|^Removed From Cal|^Cal Pursuant|^Placed On Cal|"
                     r"^Postponed To|^Withdrawn From Cal|^Fiscal Note|^Ruled Material|^Corrected", re.I)


def official(session, num, ctx):
    if not re.match(r"[HS]\d+$", num):
        return None
    url = f"{F.SITE}/BillLookup/{int(session)}/{num}"
    page = R.get(ctx, url, missing=(404, 500), timeout=120, tries=3)
    if page is None:
        return None
    if "cf-chl" in page[:20000] or "<title>Just a moment" in page[:2000]:
        raise RuntimeError("Cloudflare challenge")
    b = F.parse_bill(page, num, int(session))
    if not b.get("history"):
        return None
    lines = [[h["date"], h["action"]] for h in b["history"] if h.get("date")]
    text = " ".join(t for _, t in lines)
    stage = None
    if (b.get("law") or "").startswith("SL"):
        stage = 5
    elif re.search(r"\bVetoed\b|\bVet\.", text, re.I) and not re.search(r"Veto Overridden|Override", text, re.I):
        stage = 6
    out = {"lines": lines, "url": url}
    if stage is not None:
        out["stage"] = stage
    return out


def recent(session, ctx, since):
    import xml.etree.ElementTree as ET
    from datetime import datetime
    body = ctx.get(f"{F.SITE}/Legislation/Bills/LastActionByYear/{int(session)}/All/RSS", timeout=120)
    root = ET.fromstring(body.lstrip("﻿").encode("utf-8"))
    out = []
    for item in root.iter("item"):
        m = re.search(rf"/{int(session)}/([HS]\d+)$", (item.findtext("guid") or "").strip())
        if not m:
            continue
        try:
            d = datetime.strptime(" ".join((item.findtext("pubDate") or "").split()[1:4]), "%d %b %Y").date().isoformat()
        except ValueError:
            continue
        if d >= since:
            out.append(m.group(1))
    return out

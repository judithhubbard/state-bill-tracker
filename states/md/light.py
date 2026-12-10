"""Light history for MD (states/light.py, states/LIGHT.md): the 2017 to 2022 regular sessions. From Open States' bulk
session files (states/openstates_records.py; public domain), one download a session, named by the owner in
states/md/light_bulk.json: the General Assembly's own bill list has no governor's actions (the converter reads each
passed bill's page for them: about 900 a session).

"What it does" (2026-11-29): the Department of Legislative Services' synopsis from that session's bill list,
mgaleg.maryland.gov/<year>RS/misc/billsmasterlist/legislation.json (one request a session; there for 2017RS-2022RS with
a synopsis on nearly every bill; the site has no robots.txt), joined by bill number: what(), which states/light.py calls
when it writes a session, and `python3 states/light.py --what md` for the files already written."""
import json, re
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015, 2016}
SESSIONS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("md", session, data)
    return O.fetch("md", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("md", session, data, P)
    return O.records("md", session, data, P)


def what(session, data):
    """{bill number ("HB1"): the DLS synopsis} from the session's legislation.json; {} if it can't be read."""
    if session in LEGISCAN:
        return {}  # (LegiScan's description is the record's own "What it does")
    from states.md import fetch as F
    body = F.get(f"{F.SITE}/{session}RS/misc/billsmasterlist/legislation.json")
    if not body:
        return {}
    out = {}
    for b in json.loads(body.lstrip("﻿")):
        m = re.match(r"([A-Z]+)0*(\d+)$", b.get("BillNumber") or "")
        if m and (b.get("Synopsis") or "").strip():
            out[m.group(1) + m.group(2)] = b["Synopsis"].strip()
    return out


# Special sessions (2026-12-10): the General Assembly's own list ("2021S1") and, for each bill passed, its page (the
# governor's action).
SPECIALS = [2021]
SPECIALS_SOURCE = "mgaleg.maryland.gov (Maryland General Assembly: bill list and bill pages)"


def specials(session, data):
    import os
    from states import special as SP
    from states.md import fetch as F
    F.DATA = data
    codes = F.specials(session)
    for code in codes:
        path = os.path.join(data, f"legislation_{code}.json")
        bills = json.load(open(path))
        F.governor(code, bills)
        # (The list was last saved a week after the session; laws made since are named only on the bill's page: HB 3 and HB 4
        # of 2021, "Enacted under Article II, Section 17(c) ... - Chapter 33".)
        pages = os.path.join(data, f"governor_{code}.json")
        pages = json.load(open(pages)) if os.path.exists(pages) else {}
        for b in bills:
            status = (pages.get(b.get("BillNumber")) or {}).get("status") or ""
            m = re.search(r"^(?:Enacted|Approved).* - Chapter (\d+)$", status)
            if m and not b.get("ChapterNumber"):
                b["ChapterNumber"], b["Status"] = f"CH{int(m.group(1)):04d}", status
        with open(path, "w") as f:
            json.dump(bills, f)
    return [SP.Special(session, int(c[-1]), c) for c in codes] or None

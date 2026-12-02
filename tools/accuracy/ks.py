"""Kansas: the Legislature's REST API (states/ks/fetch.py's server, kslegislature.gov/api/v1), one request a bill:
/bill_status/<BILLNO>/?biennium=b2025_26, its HISTORY (each line dated as states/ks/convert.py's line_day() dates it)
and measure_state ("enacted"). Without a key the API allows 30 requests a minute: 2.1 s apart, as the download."""
import re, sys, os
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ks.convert import line_day  # noqa: E402

PACE = 2.2
API = "https://kslegislature.gov/api/v1"
# Lines the converter leaves out or files as paperwork.
ROUTINE = re.compile(r"^Prefiled|^Introduced$|Received and Introduced|consent calendar|Committee of the Whole - Be passed|"
                     r"Hearing|Committee Report recommending|Law effective|Enrolled and presented|Engrossed", re.I)


def biennium(session):
    s = int(session) - (1 - int(session) % 2)  # 2026 -> 2025
    return f"b{s}_{str(s + 1)[2:]}"


def official(session, num, ctx):
    if not re.match(r"(HB|SB|HCR|SCR)\d+$", num):
        return None
    headers = {"Accept": "application/json"}
    k = ctx.key("KANSAS_API_KEY", "~/.kansas_api_key")
    if k:
        headers["Authorization"] = "Api-Key " + k
    try:
        d = ctx.json(f"{API}/bill_status/{num}/?biennium={biennium(session)}", headers=headers)
    except Exception as e:
        if getattr(e, "code", 0) == 404:
            return None
        raise
    res = d.get("results") or []
    if not res:
        return None
    b = res[0]
    today = date.today().isoformat()
    lines = [[line_day(x, today), x.get("status") or ""] for x in b.get("HISTORY") or []
             if x.get("status") and x.get("status") != x.get("action_code")]
    codes = [x.get("action_code") or "" for x in sorted(b.get("HISTORY") or [], key=lambda x: line_day(x, today))]
    stage = None
    if (b.get("measure_state") or "") == "enacted" or any(c in ("gov_mg_150", "gov_mg_151", "gov_mg_378", "gov_avm_885") for c in codes):
        stage = 5
    elif "gov_mg_154" in codes:
        stage = 6
    return {"lines": lines, "stage": stage, "status": b.get("STATUS"),
            "url": f"https://kslegislature.gov/{biennium(session)}/measures/{num.lower()}/"}

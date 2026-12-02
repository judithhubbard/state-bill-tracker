"""Montana: the Bill Explorer's JSON API on api.legmt.gov (states/mt/fetch.py's server and request: POST
bills/v1/bills/filter, a page of 100 bills of one type sorted by number, each with its whole history, billStatuses). The
API has no per-bill address the download uses, so the page that should hold the bill is asked (numbers run nearly
without gaps: page (n - 1) // 100), and the page before or after when it isn't there; pages are kept for the run, so
bills on one page cost one request. api.legmt.gov's robots.txt sets a 10-second crawl delay: 20 seconds here.

Each history step carries its progress category ("Became Law", "Governor's Veto Process", "Bill or Draft Died" ...):
the newest step's gives the stage where it's decisive.

(2026-12-02: api.legmt.gov and bills.legmt.gov drop the TLS connection from the owner's computer; GitHub's runners
download from it every run. This reader was written from the saved records' format and runs on GitHub.)"""
import json, re, threading

PACE = 20.0
API = "https://api.legmt.gov"
TYPES = {"HB": 1, "SB": 4, "HJ": 3, "SJ": 6}
PAGE = 100
# Drafting steps, fiscal notes and printing: the converter shows them only as a prefiled bill's first days.
ROUTINE = re.compile(r"^\(LC\)|Fiscal Note|Printed|Transmitted to Governor's Office for Fiscal|Rebuttal|"
                     r"Clerical Corrections|Sponsor Rebuttal", re.I)
_PAGES, _LOCK = {}, threading.Lock()


def session_id(session, ctx):
    try:
        for s in json.load(open(ctx.path("sessions.json"))).get("current") or []:
            if str(s.get("ordinals") or "") == f"{session}1":
                return s["id"]
    except (OSError, ValueError, KeyError):
        pass
    return (int(session) - 2021) // 2  # 2025 is 2, 2027 is 3


def page(sid, code, p, ctx):
    key = (sid, code, p)
    with _LOCK:
        if key not in _PAGES:
            d = json.loads(ctx.get(f"{API}/bills/v1/bills/filter?limit={PAGE}&offset={p}&sort=billNumber,asc",
                                   data=json.dumps([{"sessionIds": [sid], "billTypeIds": [TYPES[code]]}]).encode(),
                                   headers={"Accept": "application/json", "Content-Type": "application/json"},
                                   timeout=180))
            _PAGES[key] = (d.get("content") or [], d.get("totalElements") or 0)
        return _PAGES[key]


def category(x):
    return ((x.get("billProgressCategory") or (x.get("billStatusCode") or {}).get("billProgressCategory") or {})
            .get("description") or "")


def official(session, num, ctx):
    m = re.fullmatch(r"(HB|SB|HJ|SJ)(\d+)", num)
    if not m:
        return None
    code, n = m.group(1), int(m.group(2))
    sid = session_id(session, ctx)
    p, tried, bill = (n - 1) // PAGE, set(), None
    while p >= 0 and p not in tried and len(tried) < 3:
        tried.add(p)
        rows, total = page(sid, code, p, ctx)
        nums = [int(b.get("billNumber") or 0) for b in rows]
        bill = next((b for b in rows if int(b.get("billNumber") or 0) == n), None)
        if bill or not rows:
            break
        p = p - 1 if min(nums) > n else p + 1 if max(nums) < n and (p + 1) * PAGE < total else -1
    if not bill:
        return None
    steps = (bill.get("draft") or {}).get("billStatuses") or []
    lines = [[(x.get("timeStamp") or "")[:10], (x.get("billStatusCode") or {}).get("name") or ""] for x in steps]
    newest = max(steps, key=lambda x: x.get("timeStamp") or "", default=None)
    cat = category(newest) if newest else ""
    stage = 5 if cat == "Became Law" else 6 if cat == "Governor's Veto Process" else None
    return {"lines": lines, "stage": stage, "category": cat,
            "url": f"https://bills.legmt.gov/#/laws/bill/{sid}/LC{((bill.get('draft') or {}).get('draftNumber') or '')}"}

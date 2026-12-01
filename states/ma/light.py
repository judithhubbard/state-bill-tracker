"""Light history for MA (states/light.py, states/LIGHT.md): the 190th to 192nd General Courts (2017-18 to 2021-22); Open States has no 189th (2015-16). The Legislature's API needs each bill's history for "passed one house". From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ma/light_bulk.json."""
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
import json, os
LEGISCAN = {2015}
SESSIONS = [2015, 2017, 2019, 2021]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("ma", session, data)
    return O.fetch("ma", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ma", session, data, P)  # (settle() runs after it: states/light.py)
    return O.records("ma", session, data, P)


# ---- What LegiScan leaves at the governor's desk (2026-11-30, the owner: not "no decision recorded" when the state's own
# record says): 21 bills of the 189th General Court (2015-16) "laid before the Governor" with no outcome in LegiScan. The
# Legislature's own API gives the session laws (GET /api/SessionLaws/<year>: each chapter with its original bill, approval
# and day) and, for a bill not among them, its history (/GeneralCourts/<n>/Documents/<bill>/DocumentHistoryActions:
# "Governor returned with veto", "Pocket vetoed", "returned ... with recommendation of amendment"). Checked by hand that
# day: 14 laws, 3 vetoes (S 1951, S 1963, S 2073), a pocket veto (H 4750), one returned with amendments and never acted on
# again (H 3183). Saved into states/ma/light_outcomes_<session>.json, so later rewrites ask nothing.
API = "https://malegislature.gov/api"
# (The governor's amendments, returned for the General Court to take up: "returned with recommendation of amendment", "returned
# to the House an amendment", "returned to Senate with amendment, see S3106" (2021-22). A bill the court never acted on again
# died there.)
AMEND = r"recommendation of amendment|Governor returned\b.*\bamendment"
AGENT = "statebilltracker.org (a nonprofit bill tracker; contact via github.com/judithhubbard)"


def _get(url):
    import time, urllib.request
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "application/json"})
            return json.loads(urllib.request.urlopen(req, timeout=300).read())
        except Exception as e:
            print(f"ma: {url}: {e}", flush=True)
            time.sleep(15 * (attempt + 1))
    return None


def settle(session, recs, data):
    import re
    # (Kept in the repository, not the run's scratch folder: the API often drops connections, 2026-11-30.)
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"light_outcomes_{session}.json")
    try:
        known = json.load(open(path))
    except (OSError, ValueError):
        known = {}
    waiting = [r for r in recs or [] if r.get("stage") == 4]
    if not waiting:
        return
    court = 189 + (session - 2015) // 2
    laws = known.get("laws")
    if laws is None:
        laws = {}
        for y in (session, session + 1):
            got = _get(f"{API}/SessionLaws/{y}")
            if got is None:
                print(f"ma {session}: session laws {y} unreadable; bills stay at the governor's desk", flush=True)
                return
            for c in got:
                ob = c.get("OriginBill") or {}
                num = ob.get("BillNumber") if isinstance(ob, dict) else None
                if num:
                    m = re.search(r"(\w+ \d{1,2}, \d{4})", c.get("Status") or "")
                    laws[num] = [c.get("ChapterNumber"), c.get("ApprovedDate") or (m.group(1) if m else ""), c.get("ApprovalType") or ""]
        known["laws"] = laws
    hist = known.setdefault("history", {})
    from datetime import datetime
    def iso(s):
        for f in ("%b %d %Y", "%B %d, %Y"):
            try:
                return datetime.strptime(" ".join((s or "").replace(",", ", ").split()).replace(", ,", ","), f).date().isoformat()
            except ValueError:
                pass
        return ""
    n = 0
    for r in waiting:
        num = next((k for k in r.get("nums") or [] if k in laws), None)
        kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
        if num:
            ch, day, _ = laws[num]
            r["stage"], kd[5] = 5, iso(day) or kd[5]
            if str(ch or "").isdigit():
                r["chapter"] = int(ch)
        else:
            b = (r.get("nums") or [""])[0]
            if b not in hist:
                got = _get(f"{API}/GeneralCourts/{court}/Documents/{b}/DocumentHistoryActions")
                if got is None:
                    continue
                hist[b] = [[(x.get("Date") or "")[:10], " ".join((x.get("Action") or "").split())] for x in got]
            last = next(((d, a) for d, a in reversed(hist[b]) if re.search(r"veto|" + AMEND, a, re.I)), None)
            if not last:
                continue
            d, a = last
            if re.search(AMEND, a, re.I):
                r["stage"] = 3  # returned with amendments, never acted on again: it died there, not on the desk
            else:
                r["stage"], kd[6] = 6, d or kd[6]
        r["keyDates"] = kd
        n += 1
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(known, open(path, "w"))
    left = sum(1 for r in recs or [] if r.get("stage") == 4)
    print(f"ma {session}: {n} outcomes from the session laws and histories; {left} still with none", flush=True)

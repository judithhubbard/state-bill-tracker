"""The District of Columbia's light history (states/light.py, states/LIGHT.md): the Council Periods before the shared
window (the 21st to 24th, 2015-2022, named by their first year), each from its LegiScan dataset (states/legiscan_light.py:
one getDataset each, CC BY 4.0), plus the period's acts and laws from the Council's law library on GitHub (laws.py's
refresh() and table(): two listings, then each act's and law's file, a quarter of a second apart; about 600-1,000 files
a period), which give laws their numbers and effective dates. Contacts are left out."""
import json, os
from states import legiscan_light as LL
from states import window as W

SOURCE = "LegiScan datasets (api.legiscan.com, CC BY 4.0) and the DC Council's law library (github.com/DCCouncil/law-xml)"
SESSIONS = LL.sessions_from(2015, W.first_year(), 2)


def fetch(session, data):
    if not LL.fetch("dc", session, data):
        return False
    from states.dc import laws as LW
    from states.dc import profile as P
    LW.FOLDER = os.path.join(data, "lawxml")
    period = P.period_of(session)
    n = LW.refresh(period)
    t = LW.table(period)
    if t:
        json.dump(t, open(os.path.join(data, f"laws_{session}.json"), "w"), indent=0, ensure_ascii=False, sort_keys=True)
    print(f"dc {session}: Council Period {period}: {n if n is not None else 'no'} law-library files read; "
          f"{sum(1 for e in t.values() if e.get('law'))} laws, {sum(1 for e in t.values() if e.get('act'))} acts", flush=True)
    return n is not None


# ---- Bills LegiScan leaves "on the Mayor's desk" (2026-11-30, states/light_settle.py): 25 in 2015-22, acts the law
# library doesn't hold (emergency acts, and laws of a period's last weeks). The Council's own LIMS (the owner's key, as
# states/dc/fetch_lims.py: ~/.dc_lims_key or DC_LIMS_KEY) answers one request a Council Period with every bill's history
# (POST /api/v2/PublicData/BulkData/1/<period>): "Signed by the Mayor and Enacted with Act Number A22-0535", "Enacted
# without Mayor's Signature ...", "Vetoed by the Mayor", the act and law numbers.
def _iso(s):
    from datetime import datetime
    try:
        return datetime.strptime((s or "").strip(), "%b %d, %Y").date().isoformat()
    except ValueError:
        return ""


def settle(session, recs, data):
    import re, time, urllib.request
    from states import light_settle as LS
    from states.dc import profile as P
    from states.dc import fetch_lims as FL
    wait = LS.waiting(recs)
    if not wait:
        return
    known = LS.load("dc", session)
    period = P.period_of(session)
    if not all(r["nums"][0] in known["bills"] for r in wait):
        items = None
        for attempt in range(3):
            try:
                req = urllib.request.Request(f"{FL.API}/BulkData/1/{period}", data=b"", method="POST",
                                             headers={"Authorization": FL.key(), "User-Agent": FL.AGENT, "Accept": "application/json"})
                items = json.loads(urllib.request.urlopen(req, timeout=300).read())
                break
            except (OSError, ValueError) as e:
                print(f"dc {session}: LIMS bulk data unreadable ({e.__class__.__name__})", flush=True)
                time.sleep(FL.DELAY * 5)
        if items is None:
            return
        by = {i.get("legislationNumber"): i for i in items}
        for r in wait:
            b = r["nums"][0]
            i = by.get(f"B{period}-{int(b[1:]):04d}")
            if not i:
                continue
            hist = [(_iso(h.get("actionDate")), " ".join((h.get("actionDescription") or "").split()))
                    for h in i.get("legislationHistory") or []]
            o = None
            for d, a in hist:
                if re.search(r"\bEnacted\b", a) and "Act Number" in a:
                    o = {"stage": 5, "day": d, "why": a}
                elif re.search(r"\bVetoed\b", a, re.I) and not re.search(r"override", a, re.I):
                    o = {"stage": 6, "day": d, "why": a}
                elif re.search(r"\boverrid", a, re.I) and o and o["stage"] == 6 and not re.search(r"fail|sustain", a, re.I):
                    o = {"stage": 5, "day": d, "why": a}
            if o is None and (i.get("actResNumber") or i.get("lawNumber")):
                o = {"stage": 5, "day": "", "why": f"act {i.get('actResNumber')}, law {i.get('lawNumber')}"}
            known["bills"][b] = o or {"stage": 4, "why": "LIMS: no Mayor's action"}
        known["source"] = "the DC Council's LIMS (lims.dccouncil.gov, BulkData)"
        LS.save("dc", session, known)
    LS.report("dc", session, recs, LS.apply("dc", session, recs, known))

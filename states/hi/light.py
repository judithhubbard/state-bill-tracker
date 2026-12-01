"""Hawaii's light history (states/light.py, states/LIGHT.md): the two-year Legislatures before the shared window
(2015-16 to 2021-22), from Open States' bulk session files (states/openstates_light.py; public domain), one download a
year: a Legislature's page needs both years (a bill's second-year record holds its whole history), read as the site's
own 2023-26 bulk imports are. The owner names each year's file in states/hi/light_bulk.json ("HI_2015_json_<id>.zip"
... "HI_2022_json_<id>.zip"; 2023's was named "HI_2023 Regular Session_json_<id>.zip"). capitol.hawaii.gov turns
automated readers away (a request to the Legislature is open, 2026-11-24), so nothing is read there."""
from states import openstates_light as O
from states import legiscan_records as LR
from states import window as W

SOURCE = "Open States bulk session files (open.pluralpolicy.com/data/session-json/, public domain)"
SESSIONS = list(range(2015, W.first_session(), 2))
# 2015-16 from LegiScan's datasets, both years (states/legiscan_records.py, CC BY 4.0; 2026-11-30): Open States has no bulk
# file for 2015. LegiScan's description is the Legislature's own, kept as the summary as Open States' abstracts are.
LEGISCAN = {2015}


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("hi", session, data)
    return O.fetch_years("hi", [session, session + 1], data)


def records(session, data, P):
    """LegiScan's years; None for the others (the converter's Open States path)."""
    return LR.records("hi", session, data, P) if session in LEGISCAN else None


# Hawaii proposes constitutional amendments as bills (states/hi/convert.py's is_const()); LegiScan's 2015-16 titles are
# the Legislature's short titles, which mark them "(ConAm)" or begin "Constitutional Amendment;". They go to the voters,
# never to the governor (SB 143 and SB 2554, "Delivered to governor" in LegiScan, read as on the governor's desk until
# 2026-11-30): tagged "const", stopping at stage 3, as every state's amendments are.
CONAM = r"\(\$?,?\s*ConAm\)|^Constitutional Amendment;"


def settle(session, recs, data):
    import re
    if session not in LEGISCAN:
        return
    n = 0
    for r in recs or []:
        if re.search(CONAM, r.get("title") or "") and "const" not in (r.get("topics") or []):
            r["topics"] = ["const"] + [t for t in r.get("topics") or [] if t != "const"]
            r["mainTopic"] = "const"
            if (r.get("stage") or 0) > 3:
                r["stage"] = 3
                kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
                kd[4] = kd[5] = kd[6] = ""
                r["keyDates"] = kd
                r["chapter"] = None
            n += 1
    print(f"hi {session}: {n} constitutional amendments tagged", flush=True)

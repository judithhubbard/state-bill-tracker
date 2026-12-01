"""Arizona's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window (2015,
the 52nd Legislature's first, to 2022, the 55th's second), from Open States' bulk session files (states/
openstates_light.py; public domain), one download a session, read as the site's own 2023 bulk import is (the
converter's Open States path). The owner names each file in states/az/light_bulk.json: "AZ_52nd-1st-regular_json_<id>
.zip" for 2015 ... "AZ_55th-2nd-regular_json_<id>.zip" for 2022. Not from apps.azleg.gov: the webmaster's permission
(2026-11-24) covers the current sessions' bills, not a back catalogue. Sponsors before 2023 aren't in states/az/
people.json's roles, so the light records name them without parties; no chapter numbers (Open States has none)."""
import re

from states import openstates_light as O
from states import legiscan_records as LR
from states import window as W

SOURCE = "Open States bulk session files (open.pluralpolicy.com/data/session-json/, public domain)"
SESSIONS = list(range(2015, W.first_year()))
# 2015 and 2016 from LegiScan's datasets (states/legiscan_records.py, CC BY 4.0; 2026-11-30): Open States has no bulk file
# for them. Their records name sponsors with parties and the session laws' chapters.
LEGISCAN = {2015, 2016}


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("az", session, data)
    return O.fetch_years("az", [session], data)


def records(session, data, P):
    """LegiScan's years; None for the others (the converter's Open States path)."""
    if session not in LEGISCAN:
        return None
    recs, parties = LR.records("az", session, data, P)
    history_topics(session, recs, data)
    return recs, parties


# Topics from committees (2026-12-01). Neither LegiScan's Arizona datasets (no referrals) nor Open States' files (2017-22)
# name committees, but each LegiScan history names them by code ("Assigned to House WM Committee"). A bill whose title gave
# no topic takes its first committee's (after Rules), only for the committees whose bills read as one subject, read on
# samples for each Legislature (codes and committees change with each one: Judiciary took election bills in the 53rd-55th,
# Commerce took labor and vital records). The datasets for 2017-22 were downloaded for this alone (7 queries, the owner's
# approval, 2026-12-01); those years' records stay Open States'. Left out after reading: Government (GOV), Government and
# Higher Education (GHE), Government and Elections (GE), the money committees (APPROP, FIN, WM), Health and Human Services
# (HHS: health and child welfare alike), the natural resources committees (NR, NREW, NRE, AWL, LARA, LAG, WAG, WE: ag and
# env alike), Judiciary and Commerce after 2016, Commerce and Public Safety (COMPS), Transportation and Public Safety (TPS),
# Transportation and Technology (TAT), Military Affairs and Public Safety after 2016 (MAPS), Public Safety (PS), Technology
# (TECH), Regulatory Affairs (RA), Federalism (FSR, FMFR, FPRPP, FR), and the rest.
HISTORY_TOPICS = {
    2015: {  # 52nd Legislature (2015-16)
        "JUD": "safety",                                   # Judiciary (each house): crimes, courts, civil procedure
        "MAPS": "safety", "PSMT": "safety",                # Military Affairs and Public Safety; Public Safety, Military and Technology
        "ED": "edu",                                       # Education (each house)
        "HEALTH": "health",                                # House Health
        "TRANS": "transp", "TI": "transp",                 # Senate Transportation; House Transportation and Infrastructure
        "ELECT": "gov",                                    # House Elections
        "BFS": "biz", "INS": "biz", "FI": "biz", "COM": "biz",  # Banking and Financial Services, Insurance, Financial Institutions, Commerce
        "EENR": "env",                                     # House Energy, Environment and Natural Resources
    },
    2017: {  # 53rd (2017-18)
        "JPS": "safety",                                   # House Judiciary and Public Safety
        "HEALTH": "health", "ED": "edu",
        "TRANSIT": "transp", "TI": "transp",               # Senate Transportation and Technology; House Transportation and Infrastructure
        "BI": "biz",                                       # House Banking and Insurance
        "EENR": "env",
    },
    2019: {  # 54th (2019-20)
        "ED": "edu", "TRANS": "transp", "ELECT": "gov",
    },
    2021: {  # 55th (2021-22)
        "ED": "edu", "TRANS": "transp",
        "CJR": "safety",                                   # House Criminal Justice Reform
    },
}
_ASSIGNED = re.compile(r"^(?:Assigned|Referred) to (?:House|Senate) ([A-Z]+) Committee\b")


def history_topics(session, recs, data):
    """Topics for records with none, from their bills' history lines in the dataset unpacked under `data` (above). The
    number given one."""
    table = HISTORY_TOPICS.get(session - (session - 1) % 2, {})  # (the Legislature's first year)
    raw = {LR.number("az", b, session): b for b in LR._bills(data)}
    n = 0
    for r in recs:
        if r.get("topics"):
            continue
        b = raw.get(r["nums"][0])
        codes = [m.group(1) for h in (b or {}).get("history") or [] if (m := _ASSIGNED.match(h.get("action") or ""))]
        first = next((c for c in codes if c != "RULES"), None)
        if first in table:
            r["topics"] = [table[first]]
            r["mainTopic"] = r["topics"][0]
            r["local"] = False
            n += 1
    return n


def topics(session, recs, data):
    """--topics (states/light.py): history_topics() on a light file already written, from LegiScan's dataset's kept zip (no
    query; 2017-22's records are Open States', so rewriting one of those needs --topics again). None when the zip isn't
    there."""
    from states import legiscan_light as LL
    if not LL.unpack_saved("az", [session], data):
        return None
    return history_topics(session, recs, data)


# Four laws Open States leaves at the governor's desk (HB 2005 of 2018, HB 2053 of 2021, HB 2156 and HB 2862 of 2022): the
# Legislature's own data service (apps.azleg.gov, with the webmaster's permission) gives each one's governor's action, day and
# chapter; read once, by hand, into states/az/light_outcomes_<session>.json (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("az")

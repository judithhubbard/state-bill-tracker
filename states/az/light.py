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


# Topics from committees for LegiScan's years (2026-12-01). LegiScan's Arizona datasets list no referrals, but each history
# names the committees by the 52nd Legislature's codes ("Assigned to House WM Committee"). A bill whose title gave no topic
# takes its first committee's (after Rules), only for the committees whose bills read as one subject: on a sample of 30
# such bills, 28 right. Left out, their bills read: Senate Government (GOV) and House Government and Higher Education
# (GHE), which take anything; Appropriations, Finance and Ways and Means (APPROP, FIN, WM: scholarships, bonds); Commerce
# and Workforce Development (CWD: job training, pest control); Water and Energy (WE: university paper, wolves); County and
# Municipal Affairs (CMA), Natural Resources (NR), Health and Human Services (HHS: adoption, public assistance), Children
# and Family Affairs (CFA), Federalism (FSR, FMFR), Agriculture, Water and Lands (AWL), Rural Affairs (RAE, RED, SDBR).
HISTORY_TOPICS = {
    "JUD": "safety",                                   # Judiciary (each house): crimes, courts, civil procedure
    "MAPS": "safety", "PSMT": "safety",                # Military Affairs and Public Safety; Public Safety, Military and Technology
    "ED": "edu",                                       # Education (each house)
    "HEALTH": "health",                                # House Health
    "TRANS": "transp", "TI": "transp",                 # Senate Transportation; House Transportation and Infrastructure
    "ELECT": "gov",                                    # House Elections
    "BFS": "biz", "INS": "biz", "FI": "biz", "COM": "biz",  # Banking and Financial Services, Insurance, Financial Institutions, Commerce
    "EENR": "env",                                     # House Energy, Environment and Natural Resources
}
_ASSIGNED = re.compile(r"^(?:Assigned|Referred) to (?:House|Senate) ([A-Z]+) Committee\b")


def history_topics(session, recs, data):
    """Topics for records with none, from their bills' history lines in the dataset unpacked under `data` (above). The
    number given one."""
    raw = {LR.number("az", b, session): b for b in LR._bills(data)}
    n = 0
    for r in recs:
        if r.get("topics"):
            continue
        b = raw.get(r["nums"][0])
        codes = [m.group(1) for h in (b or {}).get("history") or [] if (m := _ASSIGNED.match(h.get("action") or ""))]
        first = next((c for c in codes if c != "RULES"), None)
        if first in HISTORY_TOPICS:
            r["topics"] = [HISTORY_TOPICS[first]]
            r["mainTopic"] = r["topics"][0]
            r["local"] = False
            n += 1
    return n


def topics(session, recs, data):
    """--topics (states/light.py): history_topics() on a light file already written, from the dataset's kept zip (no
    query). None when the zip isn't there."""
    if session not in LEGISCAN:
        return 0
    from states import legiscan_light as LL
    if not LL.unpack_saved("az", [session], data):
        return None
    return history_topics(session, recs, data)


# Four laws Open States leaves at the governor's desk (HB 2005 of 2018, HB 2053 of 2021, HB 2156 and HB 2862 of 2022): the
# Legislature's own data service (apps.azleg.gov, with the webmaster's permission) gives each one's governor's action, day and
# chapter; read once, by hand, into states/az/light_outcomes_<session>.json (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("az")

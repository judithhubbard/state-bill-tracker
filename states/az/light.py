"""Arizona's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window (2015,
the 52nd Legislature's first, to 2022, the 55th's second), from Open States' bulk session files (states/
openstates_light.py; public domain), one download a session, read as the site's own 2023 bulk import is (the
converter's Open States path). The owner names each file in states/az/light_bulk.json: "AZ_52nd-1st-regular_json_<id>
.zip" for 2015 ... "AZ_55th-2nd-regular_json_<id>.zip" for 2022. Not from apps.azleg.gov: the webmaster's permission
(2026-11-24) covers the current sessions' bills, not a back catalogue. Sponsors before 2023 aren't in states/az/
people.json's roles, so the light records name them without parties; no chapter numbers (Open States has none)."""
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
    return LR.records("az", session, data, P) if session in LEGISCAN else None


# Four laws Open States leaves at the governor's desk (HB 2005 of 2018, HB 2053 of 2021, HB 2156 and HB 2862 of 2022): the
# Legislature's own data service (apps.azleg.gov, with the webmaster's permission) gives each one's governor's action, day and
# chapter; read once, by hand, into states/az/light_outcomes_<session>.json (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("az")

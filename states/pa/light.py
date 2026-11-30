"""Light history for PA (states/light.py, states/LIGHT.md): the 2017-18, 2019-20 and 2021-22 sessions, from Open States'
bulk session files (states/openstates_records.py; public domain), one download a session, named by the owner in
states/pa/light_bulk.json ({"2021": "PA_2021-2022_json_<id>.zip", ...}; 2017-18 and 2019-20 exist only as CSV exports,
"PA_2017-2018_csv_<id>.zip", which states/openstates_bulk.py's csv_bills() reads). Open States has no file for 2015-16."""
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015}
SESSIONS = [2015, 2017, 2019, 2021]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("pa", session, data)
    return O.fetch("pa", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("pa", session, data, P)
    return O.records("pa", session, data, P)

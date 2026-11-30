"""Light history for KS (states/light.py, states/LIGHT.md): 2017-18 to 2021-22. The Legislature's API holds only 2023-24 on; older years are HTML archives (a page a bill). From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ks/light_bulk.json."""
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
        return LR.fetch("ks", session, data)
    return O.fetch("ks", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ks", session, data, P)
    return O.records("ks", session, data, P)

"""Light history for NE (states/light.py, states/LIGHT.md): the 105th to 107th Legislatures (2017-18 to 2021-22). Unicameral: passing the Legislature is "passed both". The Legislature's pages are one a bill at a 3-second crawl delay. From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ne/light_bulk.json."""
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
        return LR.fetch("ne", session, data)
    return O.fetch("ne", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ne", session, data, P)
    return O.records("ne", session, data, P)

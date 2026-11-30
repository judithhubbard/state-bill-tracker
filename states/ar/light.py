"""Light history for AR (states/light.py, states/LIGHT.md): the 2019 to 2022 regular and fiscal sessions (Open States has no 2017 regular session). Whether the Bureau of Legislative Research's files reach back is unverified. From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ar/light_bulk.json."""
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015, 2016, 2017, 2018}
SESSIONS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("ar", session, data)
    return O.fetch("ar", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ar", session, data, P)
    return O.records("ar", session, data, P)

"""Light history for CO (states/light.py, states/LIGHT.md): 2017-2022 regular sessions. leg.colorado.gov rate-limits at
3 seconds a request (about 17 hours for one session's first copy), so the older sessions come from Open States' bulk
session files (states/openstates_records.py; public domain), one download a session, named by the owner in
states/co/light_bulk.json ({"2017": "CO_2017A_json_<id>.zip", ...}). Open States has no files for 2015-2016."""
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015, 2016}
SESSIONS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("co", session, data)
    return O.fetch("co", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("co", session, data, P)
    return O.records("co", session, data, P)


# Bills LegiScan leaves at the governor's desk in 2015 (SB15-067, SB15-290): leg.colorado.gov has no 2015 pages; the
# Legislative Council's Digest of Bills 2015 (State Publications Library) lists both as law without the governor's
# signature, read by hand into states/co/light_outcomes_2015.json (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("co")

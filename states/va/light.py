"""Virginia's light history (states/light.py, states/LIGHT.md): the 2015 to 2022 sessions. 2017-2021 from Open States'
bulk session files (states/openstates_records.py; public domain), named by the owner in states/va/light_bulk.json;
2015, 2016 and 2022 from LegiScan's datasets (states/legiscan_records.py, CC BY 4.0; 2026-11-30): Open States lists no
2015 or 2016 regular session for Virginia, and the legacy LIS's 2022 CSVs (legacylis.virginia.gov/SiteInformation/csv/
221/, the same files and converter as 2023's first copy: fetch.py's one()) hold only part of the session (BILLS.CSV: 363
rows of about 2,800 bills; the file written from them had 49 bills). The legacy site has no older years (2015-2021
answer 404, checked 2026-11-25). OFFICIAL names the sessions read from the legacy LIS (none now)."""
import importlib, sys

from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = "Open States bulk session files (open.pluralpolicy.com/data/session-json/, public domain)"
SESSIONS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]
LEGISCAN = {2015, 2016, 2018, 2019, 2022}
OFFICIAL = set()


def source(session):
    if session in LEGISCAN:
        return LR.SOURCE
    return "the legacy LIS's CSVs" if session in OFFICIAL else SOURCE


def _fetch_module():
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its first year from the command line when loaded)
    try:
        return importlib.import_module("states.va.fetch")
    finally:
        sys.argv = saved


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("va", session, data)
    if session not in OFFICIAL:
        return O.fetch("va", session, data)
    F = _fetch_module()
    real = F.P.DATA
    F.P.DATA = data
    try:
        F.one(session)
    finally:
        F.P.DATA = real
    import os
    return os.path.exists(os.path.join(data, f"{session}1", "BILLS.CSV"))


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("va", session, data, P)
    if session not in OFFICIAL:
        return O.records("va", session, data, P)
    C = importlib.import_module("states.va.convert")
    recs = C.load_session(session)[0]
    return recs, (C.parties(session, recs) if hasattr(C, "parties") else {})

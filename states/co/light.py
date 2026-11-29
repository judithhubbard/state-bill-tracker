"""Light history for CO (states/light.py, states/LIGHT.md): 2017-2022 regular sessions. leg.colorado.gov rate-limits at
3 seconds a request (about 17 hours for one session's first copy), so the older sessions come from Open States' bulk
session files (states/openstates_records.py; public domain), one download a session, named by the owner in
states/co/light_bulk.json ({"2017": "CO_2017A_json_<id>.zip", ...}). Open States has no files for 2015-2016."""
from states import openstates_records as O

SOURCE = O.SOURCE
SESSIONS = [2017, 2018, 2019, 2020, 2021, 2022]


def fetch(session, data):
    return O.fetch("co", session, data)


def records(session, data, P):
    return O.records("co", session, data, P)

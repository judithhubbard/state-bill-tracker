"""Light history for PA (states/light.py, states/LIGHT.md): the 2017-18, 2019-20 and 2021-22 sessions, from Open States'
bulk session files (states/openstates_records.py; public domain), one download a session, named by the owner in
states/pa/light_bulk.json ({"2017": "PA_2017-2018_json_<id>.zip", ...}). Open States has no file for 2015-16."""
from states import openstates_records as O

SOURCE = O.SOURCE
SESSIONS = [2017, 2019, 2021]


def fetch(session, data):
    return O.fetch("pa", session, data)


def records(session, data, P):
    return O.records("pa", session, data, P)

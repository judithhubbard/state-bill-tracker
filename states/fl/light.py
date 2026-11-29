"""Light history for FL (states/light.py, states/LIGHT.md): 2018-2022 regular sessions, from Open States' bulk session
files (states/openstates_records.py; public domain), one download a session, named by the owner in
states/fl/light_bulk.json ({"2018": "FL_2018_json_<id>.zip", ...}). flsenate.gov is a page a bill; Open States has no
files for 2015-2017."""
from states import openstates_records as O

SOURCE = O.SOURCE
SESSIONS = [2018, 2019, 2020, 2021, 2022]


def fetch(session, data):
    return O.fetch("fl", session, data)


def records(session, data, P):
    return O.records("fl", session, data, P)

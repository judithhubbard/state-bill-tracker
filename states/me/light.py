"""Maine's light history (states/light.py, states/LIGHT.md): the Legislatures before the shared window (the 127th to
130th, 2015-2022, named by their first year), each from its LegiScan dataset (states/legiscan_light.py: one getDataset
each, CC BY 4.0), read by Maine's own converter. Without laws.json (the law pages are read only for the current
Legislature), a law's date is its final enactment and it has no chapter; a bill held by the governor when the
Legislature ended, with no chaptered text, is a pocket veto, as now. Contacts and committee report signers are left out."""
from states import legiscan_light as LL
from states import window as W

SOURCE = "LegiScan datasets (api.legiscan.com, CC BY 4.0)"
SESSIONS = LL.sessions_from(2015, W.first_year(), 2)


def fetch(session, data):
    return LL.fetch("me", session, data)

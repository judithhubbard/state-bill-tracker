"""Maine's light history (states/light.py, states/LIGHT.md): the Legislatures before the shared window (the 127th to
130th, 2015-2022, named by their first year), each from its LegiScan dataset (states/legiscan_light.py: one getDataset
each, CC BY 4.0), read by Maine's own converter. Without laws.json (the law pages are read only for the current
Legislature), a law's date is its final enactment and it has no chapter; a bill held by the governor when the
Legislature ended, with no chaptered text, is a pocket veto, as now. Contacts and committee report signers are left out.
LegiScan's older histories miss lines (Senate enactments, overrides, whole records), so each outcome is then checked
against the bill's own page on legislature.maine.gov, kept in data/me/light_pages.json.gz (states/me/light_fix.py,
which also gives each law its chapter and the governor's action's day)."""
from states import legiscan_light as LL
from states import window as W

SOURCE = "LegiScan datasets (api.legiscan.com, CC BY 4.0)"
SESSIONS = LL.sessions_from(2015, W.first_year(), 2)


def fetch(session, data):
    return LL.fetch("me", session, data)


def correct(session, recs):
    """The outcomes and chapters the bill pages settle (pages read beforehand: light_fix.py --read SESSION)."""
    from states.me import light_fix
    changed, _ = light_fix.correct(session, recs)
    if changed:
        print(f"me {session}: {len(changed)} records corrected from the bill pages", flush=True)

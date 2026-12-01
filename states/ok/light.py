"""Oklahoma's light history (states/light.py, states/LIGHT.md): the Legislatures before the shared window (2015-2022,
named by their first, odd year), from LegiScan's datasets (states/legiscan_light.py, CC BY 4.0). LegiScan has a session a
year; both years' datasets are read, and the converter keeps the even year's, which holds the whole Legislature, once it
is as large (convert.py's session_folders()). The staff summaries (supplements), the governor's veto pages and contacts
are left out."""
from states import legiscan_light as LL
from states import window as W

SOURCE = "LegiScan datasets (api.legiscan.com, CC BY 4.0)"
SESSIONS = LL.sessions_from(2015, W.first_year(), 2)


def fetch(session, data):
    return LL.fetch("ok", session, data, years=[session, session + 1])


def what(session, data=None):
    """{bill number: its long title} from data/ok/light_texts.json, which legiscan.py's read_old_texts() fills in
    December 2026 (states/ok/light_texts.py); no queries here. `python3 states/light.py --what ok` adds them."""
    from states.ok import light_texts as T
    return T.what(session)


# HB 4160 of 2020, which LegiScan leaves at the governor's desk after a line-item veto: the governor's own list of overridden
# vetoes names it (57th Legislature); by hand into states/ok/light_outcomes_2019.json (states/light_settle.py's kept()).
# oklegislature.gov's robots.txt bars every agent ("Disallow: /"), so its pages aren't read.
from states import light_settle as _LS
settle = _LS.kept("ok")

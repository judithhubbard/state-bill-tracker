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
_kept = _LS.kept("ok")


def settle(session, recs, data):
    """The kept outcomes, then each law's chapter from the Secretary of State's file of enrolled measures
    (states/ok/sos.py, data/ok/sos/legislation.json; 2026-12-18): `python3 states/light.py --settle ok` writes them
    in, no download. Checked then: the laws and vetoes of 2015-2021 match the file's (794, 715, 683, 1,000 laws; one veto
    the file lacks, HB 1608 of 2018)."""
    _kept(session, recs, data)
    from states.ok import sos as SOS
    by = {}
    for (y, c, n), xs in SOS.index().items():
        if y in (session, session + 1) and c.endswith("R"):
            by.setdefault(n, []).extend(xs)
    for r in recs:
        if r.get("stage") == 5 and not r.get("chapter") and not r.get("xs"):
            c = next((SOS.chapter(x) for n in r.get("nums") or [] for x in by.get(n, []) if SOS.chapter(x)), None)
            if c:
                r["chapter"] = c

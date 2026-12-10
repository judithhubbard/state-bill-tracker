"""West Virginia's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window
(2015-2022), from www.wvlegislature.gov's bill status pages (robots.txt allows /Bill_Status/) with fetch.py's own
session() and members(): the session's lists (all bills, joint resolutions, completed legislation with its Acts
chapters, the governor's actions, the roll-call list: about 9 pages) and each bill's history page (about 1,800-2,300 a
year, a second apart: 30-45 minutes), and today's members (the converter reads sponsors' parties from them, as it does
for the window's past years; a name no longer sitting has none). The roll-call PDFs and the drafters' notes ("What it
does", one request per text version) are left out: the history lines carry each floor vote's tally, and the light
records keep the short titles. Not tried from the owner's computer (the server didn't answer it on 2026-11-24, while
GitHub's runners read it daily): the first run is the check that 2015's pages have today's shape."""
import importlib, os, sys
from states import window as W
from states import openstates_records as O

SOURCE = "www.wvlegislature.gov/Bill_Status (West Virginia Legislature: lists and bill histories)"
# One regular session a year, 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


# (Open States' bulk files where the owner named one, states/wv/light_bulk.json, 2018-2022: wvlegislature.gov stopped
# answering on 2026-11-23. Without a file, the Legislature's own pages, as before.)
def bulk(session):
    return str(session) in O.names("wv")


# 2015-2017 from LegiScan's datasets (states/legiscan_records.py, CC BY 4.0; 2026-11-30): Open States has no file for them
# and www.wvlegislature.gov refuses GitHub's runners. LegiScan's description is the bill's purpose statement, kept as
# "What it does".
LEGISCAN = {2015, 2016, 2017}


def source(session):
    from states import legiscan_records as LR
    return LR.SOURCE if session in LEGISCAN else O.SOURCE if bulk(session) else SOURCE


def records(session, data, P):
    if session in LEGISCAN:
        from states import legiscan_records as LR
        return LR.records("wv", session, data, P)
    if bulk(session):
        return O.records("wv", session, data, P)
    for m in [k for k in sys.modules if k == "states.wv.convert"]:
        del sys.modules[m]
    C = importlib.import_module("states.wv.convert")
    recs = C.load_session(session)[0]
    return recs, (C.parties(session, recs) if hasattr(C, "parties") else {})


def fetch(session, data):
    if session in LEGISCAN:
        from states import legiscan_records as LR
        return LR.fetch("wv", session, data)
    if bulk(session):
        return O.fetch("wv", session, data)
    saved = sys.argv
    sys.argv = [saved[0], str(session)]  # (fetch.py reads ONLY, a single year, from the command line when loaded)
    try:
        from states.wv import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.MARKER = data, os.path.join(data, "incomplete")
    try:
        F.members()
        if not F.session(session):
            print(f"wv {session}: no bills listed", flush=True)
            return False
    except F.Refused as e:
        print(f"wv {session}: the server refused a request ({e})", flush=True)
        return False
    missing = [m for m in F.never_downloaded([session]) if m not in ("members", "committees")]
    if missing:
        print(f"wv {session}: not downloaded: {' '.join(missing)}", flush=True)
    return not missing


def what(session, scratch):
    """"What it does" for 2018-2022: LegiScan's description, the drafters' purpose statement ("The purpose of this bill
    is ...") that 2015-17's records carry (states/legiscan_records.py's whats(); one getDataset a year, on GitHub, since
    www.wvlegislature.gov refuses GitHub's runners; 2026-12-02). 2015-17 already have it and ask for nothing."""
    from states import legiscan_records as LR
    return LR.whats("wv", session, scratch, LEGISCAN)


# Special sessions (2026-12-10): the site's "1X", "2X" ...; each one's lists and bill pages, a second apart. From any
# machine but GitHub's, which wvlegislature.gov refuses. (The sponsors' parties come from the file's own header.)
SPECIALS = [2016, 2017, 2018, 2019, 2021, 2022]
SPECIALS_SOURCE = "www.wvlegislature.gov/Bill_Status (West Virginia Legislature: lists and bill histories)"


def specials(session, data):
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0], str(session)]
    try:
        from states.wv import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.MARKER = data, os.path.join(data, "incomplete")
    out = []
    for code in F.specials(session):
        if not F.session(code):
            return None
        folder = os.path.join(data, code)
        listing, state = F.load(os.path.join(folder, "list.json")) or {}, F.load(os.path.join(folder, "state.json")) or {}
        if any(not os.path.exists(os.path.join(folder, "bills", f"{k}.html")) and k not in (state.get("absent") or {})
               for k in listing.get("bills") or {}):
            return None
        out.append(SP.Special(session, int(code[4]), code))
    return out or None

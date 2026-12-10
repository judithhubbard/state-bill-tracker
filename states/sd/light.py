"""South Dakota's light history (states/light.py, states/LIGHT.md): the sessions before the shared window, from the
Legislature's JSON API (sdlegislature.gov/api, no key), with fetch.py's own session(): the bill list and every action
log (two answers), each House and Senate bill and joint resolution's detail and versions (two requests a bill, about
900-1,100 a session), the members, committees and the BillLogs lists. Members' votes (Votes/<id>, two to three thousand
a session) are left out: the converter reads the action logs' results and tallies without them. Then the LRC's Title
Summaries where the session list names one. A second apart, as fetch.py: about 20 minutes a session."""
import os, sys
from states import window as W

SOURCE = "sdlegislature.gov/api (South Dakota Legislative Research Council)"
# One regular session a year, 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its first year from the command line when loaded)
    try:
        from states.sd import fetch as F
        from states.sd import summaries as S
    finally:
        sys.argv = saved
    F.DATA = S.DATA = data
    ids = F.session_ids()
    if session not in ids:
        print(f"sd {session}: no regular session listed", flush=True)
        return False
    real_get = F.get
    # (Member votes aren't kept in a light file: their requests are skipped, and the converter reads none.)
    F.get = lambda path, *a, **k: None if path.startswith("Votes/") else real_get(path, *a, **k)
    try:
        F.session(session, ids[session])
        S.run(real_get, [session])
    finally:
        F.get = real_get
    folder = os.path.join(data, str(session))
    return all(os.path.exists(os.path.join(folder, n)) for n in ("bills.json", "status.json", "members.json")) \
        and not any(g.startswith(f"{session}:bills") or g.startswith(f"{session}:list") for g in F.INCOMPLETE)


# Bills the record leaves at the governor's desk (2016 SB 64 and SB 65, 2017 SB 179, 2020 SB 20, 2021 HB 1217): style-and-form
# vetoes ("Vetoed for Style and Form", then each house's "Approval of style and form veto") that convert.py doesn't read, and
# SB 179 of 2017, whose lines are out of order. Settled from the same API's Session Laws (chapters) and action logs, by
# hand, into states/sd/light_outcomes_<session>.json (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("sd")


# Special sessions (2026-12-10): the session list names them ("2021s", "2021t"); read as a regular one, without votes.
SPECIALS = [2017, 2018, 2020, 2021]


def specials(session, data):
    import json, re
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.sd import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    F.session_ids()
    real_get, out = F.get, []
    F.get = lambda path, *a, **k: None if path.startswith("Votes/") else real_get(path, *a, **k)
    try:
        found = sorted((s for s in F.LISTED if re.fullmatch(rf"{session}[a-z]", str(s.get("Year") or ""))), key=lambda s: s.get("StartDate") or "")
        for k, s in enumerate(found, 1):
            code = s["Year"]
            os.makedirs(os.path.join(data, code), exist_ok=True)
            F.session(session, int(s["SessionId"]), code, False)
            folder = os.path.join(data, code)
            if not all(os.path.exists(os.path.join(folder, n)) for n in ("bills.json", "status.json", "members.json")):
                return None
            # (2021's second, the attorney general's impeachment, had no bills.)
            if any(b.get("BillType") in ("HB", "SB") for b in json.load(open(os.path.join(folder, "bills.json")))):
                out.append(SP.Special(session, k, code))
    finally:
        F.get = real_get
    return out if F.LISTED else None

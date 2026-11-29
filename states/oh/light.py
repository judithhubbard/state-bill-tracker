"""Ohio's light history (states/light.py, states/LIGHT.md): the General Assemblies before the site's first full one
(the 134th, 2021-22), from the Legislative Service Commission's API with fetch.py's own session(): the Assembly's
legislation list (one call), each House and Senate bill's (and amendment resolution's) versions and actions (two calls
a bill, three at a time: about 2,800 calls an Assembly, 20-40 minutes), its legislators and committees. The 131st's
answers have the same shape as the 136th's (checked 2026-11-24: HB 64's list entry and actions). The LSC's analyses
and the members' pages are left out; "What it does" is each bill's long title from its purpose on (texts(), as
states/oh/texts.py writes it for the full sessions), kept as the light records' `what` (2026-11-29)."""
import os, sys

SOURCE = "search-prod.lis.state.oh.us/api/v2 (Ohio Legislative Service Commission)"
# The 131st (2015-16), 132nd (2017-18) and 133rd (2019-20); the site keeps the 134th on.
SESSIONS = [2015, 2017, 2019]


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0], str(session)]  # (fetch.py reads its first year from the command line when loaded)
    try:
        from states.oh import fetch as F
        from states.oh import profile as P
    finally:
        sys.argv = saved
    P.DATA = data  # (fetch.py writes under P.DATA: the scratch folder; states/light.py puts the real one back after)
    F.LIGHT = True  # (empty answers read as "none"; the 132nd's failing list replaced by finding its bills by number)
    # Bills whose requests failed are asked again (the pass reads only those, the others being on disk), up to 3 passes.
    for attempt in range(3):
        F.INCOMPLETE.discard(session)
        F.session(session)
        if session not in F.INCOMPLETE:
            break
    folder = os.path.join(data, str(session))
    ok = session not in F.INCOMPLETE and all(os.path.exists(os.path.join(folder, n))
                                             for n in ("legislation.json", "legislators.json"))
    if not ok:
        print(f"oh {session}: not downloaded completely", flush=True)
    return ok


def texts(session, data):
    """texts_<session>.json from the versions just downloaded (no requests): the long titles' purpose clauses, which
    states/light.py keeps as each record's "What it does"."""
    from states.oh import texts as T
    T.write(session)

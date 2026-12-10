"""Mississippi's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window, from
billstatus.ls.state.ms.us with fetch.py's own session(): the year's lists (all measures, committees, author lists) and
each House and Senate bill and concurrent resolution's history file (about 3,500-4,000 a year, a second apart: about 80
minutes a session), then the current members (fetch.py's members(), about 180 files; the converter takes parties from
them, as it does for the window's past years). Roll-call PDFs and veto messages are left out."""
import os, sys
from states import window as W

SOURCE = "billstatus.ls.state.ms.us (Mississippi Legislature bill status XML)"
# One regular session a year, 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0], str(session)]  # (fetch.py reads ONLY, a single year, from the command line when loaded)
    try:
        from states.ms import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.ONLY = data, session
    F.MARKER, F.CA = os.path.join(data, "incomplete"), os.path.join(data, "ca.pem")
    F.CONTEXT = F.ca_bundle()
    F.members()
    F.session(session)
    missing = [m for m in F.never_downloaded([session]) if not m.startswith("members:")]
    if missing:
        print(f"ms {session}: not downloaded: {' '.join(missing)}", flush=True)
    return not missing


# Identical House and Senate bills as one record in files already written (`python3 states/light.py --twins ms`;
# 2026-12-01): the converter's rule (convert.py's twins(), states/twins.py's same_words(): the long titles the same word
# for word, the only two, introduced within 60 days) on the light records' summary, which is the long title (with the
# converter's note on a three-fifths or two-thirds vote). The light files cut it at 600 characters, so only uncut ones
# count: on 2024-26 the uncut rule found 138 of the converter's 207 pairs and no other, while the cut text made 33 more
# pairs whose long titles differ after the cut (HB 1302 and SB 2379 of 2025, two mobile sports betting bills). A redo
# through the converter (light-history.yml with redo) would pair the rest.
def twins(session, recs):
    from states import twins as TW
    from states import light as L
    # (And whole: a few of these years' long titles stop mid-sentence in the source, "An act to authorize the governing
    # authorities of the town of", "... to facilitate a victim-centered, collaborative,": only one ending in a period.)
    whole = lambda t: len(t) < L.SUMMARY_MAX and t.rstrip().endswith(".")
    texts = {r["nums"][0]: r["summary"] if whole(r.get("summary") or "") else None for r in recs}
    index = {n: i for i, r in enumerate(recs) for n in r["nums"]}
    return TW.same_words("ms", f"light {session}", recs, index, texts)[0]


# Special ("extraordinary") sessions (2026-12-10): the site's "20181E" folders, read as a regular session.
SPECIALS = [2016, 2017, 2018, 2022]


def special_records(session, data, P):
    saved = sys.argv
    sys.argv = [saved[0], str(session)]
    try:
        from states.ms import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.ONLY = data, session
    F.MARKER, F.CA = os.path.join(data, "incomplete"), os.path.join(data, "ca.pem")
    F.CONTEXT = F.ca_bundle()
    codes = F.specials(session)
    for code in codes:
        F.session(code)
        if any(not os.path.exists(os.path.join(data, code, "history", f"{k}.xml")) for k in F.measures(code) or {}):
            return None
    os.makedirs(os.path.join(data, str(session)), exist_ok=True)
    with open(os.path.join(data, str(session), "allmsrs.xml"), "w") as f:
        f.write("<LASTACTION></LASTACTION>")  # (the regular session's list, empty: the converter reads them together)
    from states.ms import convert as C
    recs = C.load_session(session)[0]
    return recs, C._PARTIES.get(session) or {}, codes

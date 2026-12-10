"""Kentucky's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window, from the
LRC's static bill record (apps.legislature.ky.gov/record/<yy>rs/, no robots.txt) with fetch.py's own session(): the
record page, the index and status lists (about 15 pages) and each bill's and joint resolution's page (about 800-1,300 a
session), one a second, so about 15-25 minutes a session. Left out: members and committees (the site lists only today's,
so old sponsors are matched to today's members where they still serve, as the converter does), vote-history and veto
PDFs, agendas. Checked 2026-11-24: 15rs's record (last regenerated 2019-01-16) and HB 1's page have today's layout. The
record goes back to 2012 (06rs answers 404)."""
import os, sys
from states import window as W

SOURCE = "apps.legislature.ky.gov/record/<yy>rs/ (Kentucky Legislative Research Commission)"
# One regular session a year, 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its arguments when loaded)
    try:
        from states.ky import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    F.REFRESH_MAX = 10 ** 6
    F.BUDGET = 0  # (no time limit inside a session: the workflow's own limit applies)
    F.session(session)
    state = F.load(os.path.join(data, str(session), "state.json"), {}) or {}
    return bool(state.get("complete"))


# HB 306 of 2016 (the Judicial Branch budget): its record ends "line items vetoed" with no chapter, which convert.py needs to
# make a law of a partly vetoed bill; the 2016 Acts give chapter 134, read by hand into states/ky/light_outcomes_2016.json
# (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("ky")


# "What it does" (2026-12-02, notes/older-summaries-survey.md): the LRC's summary of the bill as enacted, else as
# introduced (convert.py's record()), beside the long title the records keep as their summary, as the full sessions show
# them. The files were written before states/light.py's add_what() kept the converter's
# texts_<session>.json, so --what downloads each session again with fetch() above (the same requests and pace as the
# first run) and takes only that text; outcomes stay as written.
WHAT_BESIDE = True


def what(session, scratch):
    from states import light as L
    return L.rerun_texts("ky", session, scratch)


# Special ("extraordinary") sessions (2026-12-10): each has a record of its own, "21ss", laid out as a regular session's.
SPECIALS = [2018, 2019, 2021, 2022]


def specials(session, data):
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.ky import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.REFRESH_MAX, F.BUDGET = data, 10 ** 6, 0
    sp = SP.Special(session, 1, f"{session % 100:02d}ss")
    F.session(sp)
    state = F.load(os.path.join(data, sp.code, "state.json"), {}) or {}
    return [sp] if state.get("complete") else None


def correct_special(sp, recs):
    for r in recs:
        for v in r.get("vers") or []:
            v["link"] = f"https://apps.legislature.ky.gov/record/{sp.code}/{v['p'].lower()}.html"

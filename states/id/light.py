"""Idaho's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window, from
legislature.idaho.gov (robots.txt bars only /wp-admin/ and the committee calendar's views) with fetch.py's own session():
the year's legislation page (every bill's status, the Enacted Legislation table with chapters and signing dates, the
vetoed bills) and each House and Senate bill's and joint resolution's page (about 550-700 a year), plus the year's
standing committees' pages (about 25), one a second, so about 12-15 minutes a session. Left out: statements of purpose
(PDFs), member pages, agendas."""
import os, sys
from states import window as W

SOURCE = "legislature.idaho.gov /sessioninfo/<year>/ (Idaho Legislature)"
# One regular session a year, 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its arguments when loaded)
    try:
        from states.id import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    F.BUDGET = 0  # (no time limit inside a session: the workflow's own limit applies)
    F.session(session)
    folder = os.path.join(data, str(session))
    listing = F.load(os.path.join(folder, "list.json")) or {}
    want = [k for k in listing.get("bills") or {} if F.KIND.match(k)]
    return bool(want) and all(os.path.exists(os.path.join(folder, "bills", f"{k}.html")) for k in want)


# "What it does" (2026-12-02, notes/older-summaries-survey.md): the sponsor's Statement of Purpose, as the full sessions
# show it (states/id/texts.py), beside the one-line description the records keep as their summary. --what reads the year
# again with fetch() above (the bill pages name each statement) and then each statement (fetch.py's statements(): one PDF
# a bill, a second apart, as text by pdftotext), about 20-25 minutes a session; outcomes stay as written.
WHAT_BESIDE = True


def what(session, scratch):
    from states import light as L
    if not fetch(session, scratch):
        return None
    from states.id import fetch as F  # (loaded by fetch() above, with its arguments set aside)
    F.DATA = scratch
    real = F.texts_module

    def texts_here():
        # (texts.py writes texts_<year>.json beside the statements it reads: the scratch folder, not data/id.)
        mod = real()
        mod.DATA = scratch
        return mod
    F.texts_module = texts_here
    try:
        F.statements(session)
    finally:
        F.texts_module = real
    index = F.load(os.path.join(scratch, str(session), "sop.json"), {}) or {}
    listing = F.load(os.path.join(scratch, str(session), "list.json")) or {}
    want = [k for k in listing.get("bills") or {} if F.KIND.match(k)]
    # (Not finished while a bill page names a statement not yet asked for: F.out_of_time() stopped it.)
    if any(k not in index and os.path.exists(os.path.join(scratch, str(session), "bills", f"{k}.html")) and
           f"{k}SOP.pdf" in open(os.path.join(scratch, str(session), "bills", f"{k}.html"), encoding="utf-8").read()
           for k in want):
        return None
    return L.texts_file(scratch, session)


# Special ("extraordinary") sessions (2026-12-10): the site's own section for each ("/sessioninfo/2022extra1/"), read as a
# year's.
SPECIALS = [2015, 2020, 2022]


def specials(session, data):
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.id import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.BUDGET = data, 0
    code = f"{session}extra1"
    F.committees = lambda *a, **k: None
    F.session(code)
    if not os.path.exists(os.path.join(data, code, "list.json")):
        return None
    os.makedirs(os.path.join(data, str(session)), exist_ok=True)
    for n in ("list.json", "bills"):  # (the converter reads the year's folder)
        os.rename(os.path.join(data, code, n), os.path.join(data, str(session), n))
    return [SP.Special(session, 1, code)]


def correct_special(sp, recs):
    for r in recs:
        for v in r["vers"]:
            v["link"] = v["link"].replace(f"/sessioninfo/{int(sp)}/", f"/sessioninfo/{sp.code}/")

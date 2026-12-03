"""Louisiana's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window, from
legis.la.gov (no robots.txt; fetch.py's pace, one request a second) with fetch.py's own session(): the bill lists (a page
per 100 numbers), the vetoed list and the constitutional amendments' list (about 15-30 pages), then each bill's page
(BillInfo.aspx: authors, status, the history with tallies and the governor's actions), about 1,000-2,300 a session, so
about 20-40 minutes. Left out: the documents (floor-vote, digest and veto-message PDFs: the converter's stages come from
the history lines), members, committees, agendas. Regular sessions only ("15RS"), as now."""
import os, sys
from states import window as W

SOURCE = "legis.la.gov bill lists and BillInfo pages (Louisiana State Legislature)"
# One regular session a year (general in even years, fiscal in odd), 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its arguments when loaded)
    try:
        from states.la import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    F.BUDGET = 0  # (no time limit inside a session: the workflow's own limit applies)
    F.session(session)
    folder = os.path.join(data, str(session))
    listing = F.load(os.path.join(folder, "list.json")) or {}
    rows = listing.get("bills") or {}
    state = F.load(os.path.join(folder, "state.json"), {}) or {}
    absent = state.get("absent") or {}
    return bool(rows) and all(os.path.exists(os.path.join(folder, "bills", f"{k}.json")) or k in absent for k in rows)


# "What it does" (2026-12-02, notes/older-summaries-survey.md): each bill's digest (the résumé digest of the act as
# passed, else the newest digest), as the full sessions show it (convert.py's what_it_does()), beside the subject label
# the records keep as their summary ("Criminal/procedure"). --what reads the session's bill pages again with fetch() above,
# then only the digests their document menus link (fetch.py's documents() with the votes and veto messages left out: one
# PDF a bill that has one, a second apart, as text by pdftotext), about 1,000-2,300 a session; outcomes stay as written.
WHAT_BESIDE = True
# (Matched as a long "What it does" (states/LIGHT.md, "Long `what` texts"), as the full sessions match the whole digest: the
# digests open with what the bill does but go on into present law, and read as a summary they added 47 issue matches to
# 2015's records, 16 of 30 read right; as a long text 28, 17 of 28 right. 2026-12-02.)
WHAT_LONG = True


def what(session, scratch):
    import importlib, re
    if not fetch(session, scratch):
        return None
    from states.la import fetch as F  # (loaded by fetch() above, with its arguments set aside)
    if not F.PDFTOTEXT:
        print(f"la {session}: pdftotext isn't installed; no digests read", flush=True)
        return None
    real_wanted = F.wanted_docs

    def digests_only(b):
        return [d for d in real_wanted(b) if "doc" in d and re.match(r"(?:Resume Digest|Digest of)", d.get("label") or "")]
    F.DATA, F.wanted_docs = scratch, digests_only
    try:
        F.documents(session)
    finally:
        F.wanted_docs = real_wanted
    P = importlib.import_module("states.la.profile")
    real = P.DATA
    P.DATA = scratch
    try:
        C = importlib.import_module("states.la.convert")
        out = {}
        bills = os.path.join(scratch, str(session), "bills")
        for name in sorted(os.listdir(bills)):
            b = F.load(os.path.join(bills, name)) or {}
            w = C.what_it_does(session, {"key": name[:-5], **b}) if b else None
            if w:
                out[name[:-5]] = w["statement"]
    finally:
        P.DATA = real
    return out

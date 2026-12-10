"""North Carolina's light history (states/light.py, states/LIGHT.md): the two-year sessions before the shared window, from
ncleg.gov with fetch.py's own session(): the session's All Bills feed (one request) and each bill's page
(/BillLookup/<year>/<num>, about 2,000-2,300 a session), at robots.txt's 2-second crawl delay, so about 70-80 minutes a
session. Left out: the roll-call transcripts (the converter reads stages from each bill's history; its votes only list
names), so a past session's members.json (made from the roll calls' names) isn't written and sponsors carry no party;
member biographies, veto letters and agendas. Checked 2026-11-24: 2015's feed (2,053 entries) and bill pages
(H97, S2) read with today's parse_bill().

"What it does" (2026-11-29, `texts()`): the Legislative Analysis Division's bill summaries, as the full sessions read
them (fetch.py's summaries(), texts.py's text_of()): each heard bill's list of summaries
(/Legislation/Bills/Summaries/<year>/<H4>; 2015's are there) and the chosen PDF (dashboard.ncleg.gov, the same 2-second
delay), into the scratch folder's summaries/ and texts_<session>.json, which states/light.py reads as each record's
`what`. Local bills (the page's attributes say "Local") are skipped: the issue pages leave them out. About 1,000-1,300
lists and as many PDFs a session (heard public bills, a law's parts up to 8), so about 70-90 minutes more; with the bill
pages, about 2.5-3 hours a session (a run reads one or two; the next resumes from LIGHT_KEEP). There's no session-wide
listing of summaries (/Legislation/Bills/Summaries/2015 answers 400), so --what can't add them without the bill pages:
rewrite the sessions (light-history.yml with redo), which also corrects the local flag of files written before
2026-11-29 (about 700 public bills a session read as local: "Public; Contains Local Appropriations")."""
import os, sys
from states import window as W

SOURCE = "ncleg.gov All Bills feed, bill pages and Legislative Analysis Division bill summaries (North Carolina General Assembly)"
# Two-year sessions, named by their first year.
SESSIONS = [y for y in range(2015, W.first_session()) if y % 2]


def _fetch_module():
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its first year and flags from the command line when loaded)
    try:
        from states.nc import fetch as F
    finally:
        sys.argv = saved
    return F


def fetch(session, data):
    F = _fetch_module()
    F.DATA = data
    F.INCOMPLETE.clear()
    real_get = F.get
    # (No roll-call transcripts or biographies: a light file keeps no votes, and these would double the requests.)
    F.get = lambda url, *a, **k: None if ("/RollCallVoteTranscript/" in url or "/Members/Biography/" in url) \
        else real_get(url, *a, **k)
    try:
        F.session(session)
    finally:
        F.get = real_get
    folder = os.path.join(data, str(session))
    return os.path.exists(os.path.join(folder, "list.json")) and \
        not any(g in (f"{session}:list", f"{session}:bills") for g in F.INCOMPLETE)


def is_local(bill):
    return "Local" in [a.strip() for a in (bill.get("attributes") or "").split(";")]


def texts(session, data):
    """The session's bill summaries (fetch.py's summaries(), public bills only) and texts_<session>.json, both in the
    scratch folder `data`. A summary that can't be read now is left out; a refusal ends the summaries, not the run."""
    F = _fetch_module()
    T = F.texts_module()
    F.DATA, T.DATA = data, data
    real_module, real_due = F.texts_module, F.summaries_due
    F.texts_module = lambda: T  # (the one whose DATA is the scratch folder: texts_<session>.json is written there)
    F.summaries_due = lambda bill, entry, today: not is_local(bill) and real_due(bill, entry, today)
    try:
        F.summaries([session])
    finally:
        F.texts_module, F.summaries_due = real_module, real_due


# Extra sessions (2026-12-10): the site files each as a session of its own ("2015E1"); feed and bill pages, without roll
# calls (the sponsors have no party, as in the rest of the file) or bill texts.
SPECIALS = [2015, 2017]


def specials(session, data):
    import sys as _sys
    from states import special as SP
    F = _fetch_module()
    F.DATA = data
    from states.nc import billtext
    real_get, real_main = F.get, billtext.main
    F.get = lambda url, *a, **k: None if "/RollCallVoteTranscript/" in url else real_get(url, *a, **k)
    billtext.main = lambda *a, **k: 0
    try:
        F.special(session)
    finally:
        F.get, billtext.main = real_get, real_main
    out = []
    for code in sorted(f for f in os.listdir(data) if f.startswith(f"{session}E")):
        listing = F.load(os.path.join(data, code, "list.json"), {}) or {}
        if any(not os.path.exists(os.path.join(data, code, "bills", f"{n}.json")) for n in listing):
            return None
        out.append(SP.Special(session, int(code[-1]), code))
    return out or None

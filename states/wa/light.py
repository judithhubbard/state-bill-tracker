"""Light history for WA (states/light.py, states/LIGHT.md): 2017-18 and 2019-20 (Open States has no 2015-16; the site keeps 2021-22 on). The Legislature's web services are one request a bill. From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/wa/light_bulk.json.

"What it does" (2026-11-29, `what()`): the House or Senate staff's bill reports, as the full sessions read them
(states/wa/texts.py: the web services' list of a biennium's reports, six requests, then the Final Bill Report, else the
latest report, else the latest analysis of each bill, from lawfilesext.leg.wa.gov, which has no robots.txt; its summary,
not the background). About 2,800 reports a biennium (2,785 for 2019-20), three at a time as texts.py: 450 took about 4 minutes
here; allow 1-4 hours on GitHub. Each report is kept as it's read (states/light_cache.py), so a run that stops resumes.
    python3 states/light.py --what wa 2017 2019"""
import sys, urllib.parse
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015}
SESSIONS = [2015, 2017, 2019]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE
# `what` is the opening of a long document (the bill report), so the issue pages match it as the full
# sessions match "What it does" (twice, or the issue's own "body"), not once as a summary (build_data.py, 2026-11-30).
WHAT_LONG = True


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("wa", session, data)
    return O.fetch("wa", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("wa", session, data, P)
    return O.records("wa", session, data, P)


def what(session, scratch, only=None):
    """{bill ("HB1003"): its report's summary} for the biennium (`only`: a set of bills, for a sample)."""
    # (LegiScan's sessions too, 2026-12-01: their description is the title again, or close to it; states/light.py's
    # add_what() replaces a `what` that only restates the title.)
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py, which texts.py imports, reads its first year from the command line when loaded)
    try:
        from states.wa import texts as T
    finally:
        sys.argv = saved
    pick = T.reports(session)
    if only is not None:
        pick = {k: v for k, v in pick.items() if k in only}
    if not pick:
        print(f"wa {session}: the web services' list of reports couldn't be read", flush=True)
        return None

    def one(item):
        name, date, url = item
        page = T.get(urllib.parse.quote(url, safe=":/"))
        return None if page is None else T.summary(page)

    from states import light_cache
    items = {n: (n, dt, u) for _, dt, n, u in pick.values()}
    got = light_cache.read(scratch, f"wa-{session}-reports", items, one, threads=3, label=f"wa {session} bill reports")
    if got is None:
        return None
    cache = {n: {"date": items[n][1], "text": t} for n, t in got.items() if t}
    return {k: v["statement"] for k, v in T.statements(cache, pick).items()}

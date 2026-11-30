"""Light history for WA (states/light.py, states/LIGHT.md): 2017-18 and 2019-20 (Open States has no 2015-16; the site keeps 2021-22 on). The Legislature's web services are one request a bill. From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/wa/light_bulk.json.

"What it does" (2026-11-29, `what()`): the House or Senate staff's bill reports, as the full sessions read them
(states/wa/texts.py: the web services' list of a biennium's reports, six requests, then the Final Bill Report, else the
latest report, else the latest analysis of each bill, from lawfilesext.leg.wa.gov, which has no robots.txt; its summary,
not the background). About 2,000-2,500 reports a biennium, three at a time as texts.py: about 15-25 minutes.
    python3 states/light.py --what wa 2017 2019"""
import sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from states import openstates_records as O

SOURCE = O.SOURCE
SESSIONS = [2017, 2019]


def fetch(session, data):
    return O.fetch("wa", session, data)


def records(session, data, P):
    return O.records("wa", session, data, P)


def what(session, scratch, only=None):
    """{bill ("HB1003"): its report's summary} for the biennium (`only`: a set of bills, for a sample)."""
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py, which texts.py imports, reads its first year from the command line when loaded)
    try:
        from states.wa import texts as T
    finally:
        sys.argv = saved
    pick = T.reports(session)
    if only is not None:
        pick = {k: v for k, v in pick.items() if k in only}
    print(f"wa {session}: {len(pick)} bills with a report", flush=True)

    def one(item):
        name, date, url = item
        page = T.get(urllib.parse.quote(url, safe=":/"))
        return name, date, (T.summary(page) if page else None)

    cache = {}
    with ThreadPoolExecutor(3) as pool:
        for k, (name, date, text) in enumerate(pool.map(one, sorted({(n, dt, u) for _, dt, n, u in pick.values()}))):
            if text:
                cache[name] = {"date": date, "text": text}
            if k % 500 == 499:
                print(f"wa {session}: {k + 1} of {len(pick)} read", flush=True)
    return {k: v["statement"] for k, v in T.statements(cache, pick).items()}

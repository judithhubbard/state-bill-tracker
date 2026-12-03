"""California: the Appropriations Committees' analyses, link only (2026-12-03, notes/fiscal-notes-survey.md). California
has no separate fiscal note: a bill that costs money goes to the Assembly's or the Senate's Appropriations Committee,
whose staff write an analysis of its costs ("Fiscal Effect"). The Legislature's BILL_ANALYSIS table (already downloaded
by fetch.py, data/ca/<session>/BILL_ANALYSIS_TBL.dat) names every analysis with its committee; a bill with one from
"Assembly Appropriations" or "Senate Appropriations" links its leginfo "Bill Analysis" page, which lists them all (the
documents themselves open from that page only). The newest one says which committee's staff wrote it. No headline: the
analyses are prose, and leginfo.legislature.ca.gov answers scripts with a Cloudflare challenge (even /robots.txt), so
nothing is read.
"""
from states import fiscal_common as F
from states.ca import convert as C

COMMS = {"Assembly Appropriations": "Assembly Appropriations Committee staff",
         "Senate Appropriations": "Senate Appropriations Committee staff"}


def notes(session):
    newest = {}
    for r in C.rows(session, "BILL_ANALYSIS") or ():
        if len(r) < 8 or r[5] not in COMMS or not r[1] or len(r[1]) < 10 or r[1][8] != "0":
            continue   # (regular-session bills only, as convert.py keeps)
        when = (r[8] or r[7] or "")[:10]
        if r[1] not in newest or when >= newest[r[1]][0]:
            newest[r[1]] = (when, r[5])
    out = {}
    for bid, (when, comm) in newest.items():
        url = f"https://leginfo.legislature.ca.gov/faces/billAnalysisClient.xhtml?bill_id={bid}"
        out[bid[9:]] = F.note(url, COMMS[comm], kind="Committee analysis")
    return out

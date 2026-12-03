"""Arkansas: actuarial cost studies of retirement bills, link only (2026-12-03, notes/fiscal-notes-survey.md).

Arkansas's cost notes come from three writers: for a bill changing a public retirement plan, an actuarial cost study by
the actuary of the Joint Committee on Public Retirement and Social Security Programs ("Committee Actuary", files
<bill>-C<n>.pdf) and one by the retirement system's own actuary ("System Actuary", <bill>-R<n>.pdf); for a few tax
bills, the Department of Finance and Administration's fiscal impact statement (<bill>-DFA<n>.pdf, "Fiscal Impacts").
The BLR's file server lists the studies in one folder a session (/Assembly/2025/2025R/Actuarials; robots.txt: none,
webftp.blr.arkansas.gov, the server fetch.py already reads): fetch() lists it once a run (one request a session) into
data/ar/<biennium>/<session code>/actuarials.json, {file name: listing entry}. The DFA's statements aren't listed
anywhere in bulk (the "Fiscal Impacts" folders on the file server are empty; BillsInCommitteesWithFiscalImpacts.txt
holds only bills in committee now), so they aren't linked.

Linked: the committee actuary's newest study (the Legislature's own), else the system actuary's, at the bill pages'
own address (arkleg.state.ar.us/Home/FTPDocument?path=...; robots.txt allows every agent but ChatGPT's). 2025: about
35 bills. No headline: the studies are letters, and a cost is often "not expected to be significant" in prose.
"""
import json, os, re, urllib.parse

from states import fiscal_common as F
from states.ar import profile as P

WHO = {"C": "Joint Committee on Public Retirement's actuary", "R": "The retirement system's actuary"}
FILE = re.compile(r"([A-Z]+\d+)-([CR])(\d+)\.pdf$", re.I)


def folder(session):
    return f"/Assembly/{session}/{P.session_id(session)}/Actuarials"


def path(session):
    b = session if session % 2 else session - 1
    return os.path.join(P.DATA, str(b), P.session_id(session), "actuarials.json")


def notes(session):
    try:
        files = json.load(open(path(session)))
    except (OSError, ValueError):
        return {}
    best = {}
    for name in files:
        m = FILE.match(name)
        if not m:
            continue
        bill, who, n = m[1].upper(), m[2].upper(), int(m[3])
        rank = (who == "C", n)
        if bill not in best or rank > best[bill][0]:
            best[bill] = (rank, name, who)
    out = {}
    for bill, (_, name, who) in best.items():
        url = "https://arkleg.state.ar.us/Home/FTPDocument?path=" + urllib.parse.quote(f"{folder(session)}/{name}", safe="")
        out[bill] = F.note(url, WHO[who], kind="Actuarial cost study")
    return out


def fetch(listing, sessions):
    """Lists each session's Actuarials folder (fetch.py's listing(): one request each) and keeps the file names; a
    listing that fails keeps the last copy."""
    for s in sessions:
        got = listing(folder(s))
        if got is None:
            continue
        p = path(s)
        if not os.path.isdir(os.path.dirname(os.path.dirname(p))):
            continue  # (no biennium folder yet: not made here)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        json.dump(got[0], open(p + ".tmp", "w"))
        os.replace(p + ".tmp", p)
        print(f"actuarial cost studies {s}: {len(got[0])} files", flush=True)

#!/usr/bin/env python3
"""Nevada: each bill's fiscal notes on NELIS (2026-12-03, notes/fiscal-notes-survey.md). Nothing new is downloaded.

The link is the bill's Fiscal Notes tab, https://www.leg.state.nv.us/App/NELIS/REL/<83rd2025>/Bill/<key>/FiscalNotes
(the key from list.json; the tab lists the state agencies' and local governments' notes, "State Agencies (As
Introduced)", "Local Government (As Introduced)"). robots.txt bars only two old fiscal-note folders
(/AppCF/FiscalNote/29th2015Special and /79th2017), not these pages; the bill texts (/Session/...) redirect to
archive.leg.state.nv.us, which has the same robots.txt.

The headline is the bill's own printed fiscal note line (NRS 218D.415), which each bill's Overview (already downloaded:
data/nv/<year>/bills/<AB10>.html; convert.py's page()["fiscal"]) shows under "Fiscal Notes": "Effect on the State: No."
-> "No effect on the state budget". "Yes" (from 2027 "May have Fiscal Impact", AB 249 of 2025) and "Contains
Appropriation ..." get the link alone. 2023: 337 of 1,056 bills "No"; 2025: 347 of 1,134. Read by hand against the bills'
newest printed texts (2025, 20 bills, 12 of them amended and reprinted, 2 enrolled without a reprint): 20 of 20 said
"Effect on the State: No."
"""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.nv import convert as C
from states.nv import profile as P

BY = "State agencies and local governments"
TIP = ("Printed on the bill itself, beside the summary: “Effect on the State: No.” Notes from local governments, if any, "
       "are on the same page.")


def notes(session):
    """The session's, and its special sessions' bills' under their own numbers ("ABXA1")."""
    out = _notes(session)
    for sp in C.specials(session):
        out.update({C.SP.number(p, sp.k): x for p, x in _notes(sp).items()})
    return out


def _notes(session):
    try:
        lst = json.load(open(os.path.join(C.folder(session), "list.json")))
    except (OSError, ValueError):
        return {}
    code = lst.get("session") or P.session_code(session)
    out = {}
    for p, row in (lst.get("bills") or {}).items():
        pg = C.page(session, p)
        if not row.get("key") or not pg or not pg.get("fiscal"):
            continue
        url = f"https://www.leg.state.nv.us/App/NELIS/REL/{code}/Bill/{row['key']}/FiscalNotes"
        no = pg["fiscal"] == "No"
        out[p] = F.note(url, BY, "No effect on the state budget" if no else "", tip=TIP if no else "", kind="Fiscal notes")
    return out

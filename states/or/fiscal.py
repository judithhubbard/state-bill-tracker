"""Oregon: each measure's fiscal impact statement from the Legislative Fiscal Office (2026-12-03,
notes/fiscal-notes-survey.md). Nothing new is downloaded: OLIS's MeasureAnalysisDocuments.json lists every statement
(DocumentType "Fiscal Impact Statement", one per version, with its address), and Measures.json's FiscalImpact says what
the latest one found: "No fiscal impact", "Has minimal fiscal impact", "Fiscal impact issued" (a table of costs),
"Budget report issued", or "May have fiscal impact, but no statement yet issued". The first two are the headline, in
the statement's own words; the rest get the link alone (the cost tables are in the PDF and aren't read).

2025R1: 1,121 bills with a statement. Read against 20 statements by hand: the field agreed with each one's heading
(10 "MINIMAL FISCAL IMPACT", 1 "NO FISCAL IMPACT", the others a cost table, an indeterminate cost or a referral to
Ways and Means).
"""
import importlib, json, os

from states import fiscal_common as F

P = importlib.import_module("states.or.profile")
BY = "Legislative Fiscal Office"
SAYS = {"No fiscal impact": "none", "Has minimal fiscal impact": "minimal_or"}
# The version a statement is on: "INTRO", then each engrossed version "A", "B" ...
VERSION = lambda v: "as introduced" if v == "INTRO" else "as amended" if v else ""


def _table(session, name):
    try:
        return json.load(open(os.path.join(P.DATA, P.session_key(session), f"{name}.json")))
    except (OSError, ValueError):
        return []


def notes(session):
    """The session's, and its special sessions' bills' under their own numbers ("HBXA3991")."""
    C = importlib.import_module("states.or.convert")
    out = _notes(session)
    for sp in C.specials(session):
        out.update({C.SP.number(k, sp.k): v for k, v in _notes(sp).items()})
    return out


def _notes(session):
    latest = {}
    for a in _table(session, "MeasureAnalysisDocuments"):
        if a.get("DocumentType") != "Fiscal Impact Statement" or a.get("IsMinority") or not a.get("DocumentUrl"):
            continue
        k = f"{a['MeasurePrefix']}{a['MeasureNumber']}"
        if k not in latest or int(a["MeasureAnalysisId"]) > int(latest[k]["MeasureAnalysisId"]):
            latest[k] = a
    said = {f"{m['MeasurePrefix']}{m['MeasureNumber']}": m.get("FiscalImpact") for m in _table(session, "Measures")}
    out = {}
    for k, a in latest.items():
        kind = SAYS.get(said.get(k) or "")
        c = "No cost to the state" if kind == "none" else "Minimal cost to the state" if kind else ""
        out[k] = F.note(a["DocumentUrl"], BY, c, VERSION(a.get("Version")) if c else "")
    return out

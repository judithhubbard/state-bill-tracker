"""Florida: each bill's newest staff analysis (2026-12-03, notes/fiscal-notes-survey.md). Florida has no separate fiscal
note: the Senate's committee staff write a "Bill Analysis and Fiscal Impact Statement", the House's a "Bill Analysis"
with a "Fiscal or Economic Impact" section, for each committee stop. fetch.py's bill_extras() already keeps the newest
one per bill (data/fl/<year>/state.json "analysis": {bill: {"path", "type", "author": the committee, "posted"}}); 2026:
877 of 1,758 bills. Special Masters' reports on claim bills are left out. The fiscal sections are past the 3 pages
fetch.py reads, so no headline yet (the survey's rules: only a "None" government-sector impact is plain enough).
"""
import json, os, re

from states import fiscal_common as F
from states.fl import profile as P


def notes(session):
    try:
        A = json.load(open(os.path.join(P.DATA, str(session), "state.json"))).get("analysis") or {}
    except (OSError, ValueError):
        return {}
    out = {}
    for bill, a in A.items():
        if a.get("type") != "Bill Analysis" or not a.get("path"):
            continue
        house = "House" if re.search(r"/Analyses/h", a["path"]) else "Senate"
        comm = re.sub(r"\s*\(.*?\)\s*$", "", a.get("author") or "").strip()
        comm = comm if not comm or re.search(r"Committee|Subcommittee", comm) else comm + " Committee"
        by = f"{house} staff, {comm}" if comm else f"{house} committee staff"
        out[bill] = F.note("https://www.flsenate.gov" + a["path"], by, kind="Staff analysis")
    return out

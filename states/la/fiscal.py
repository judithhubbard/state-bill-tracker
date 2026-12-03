"""Louisiana: each bill's newest fiscal note from the Legislative Fiscal Office (2026-12-03,
notes/fiscal-notes-survey.md). The bill pages fetch.py reads list the bill's documents (data/la/<year>/bills/<HB111>.json
"docs": [{"group": "Notes", "label": "Fiscal Note - HB111 Enrolled", "doc": 1465915}, ...], newest first); actuarial
notes are left out. 2026: 41% of bills. The notes' tables aren't read yet (the survey's rules).
"""
import glob, json, os, re

from states import fiscal_common as F
from states.la import profile as P


def notes(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        n = next((x for x in d.get("docs") or [] if x.get("group") == "Notes" and x.get("doc")
                  and re.match(r"Fiscal Note\b", x.get("label") or "")), None)
        if n:
            out[os.path.basename(f)[:-5]] = F.note(f"https://legis.la.gov/legis/ViewDocument.aspx?d={n['doc']}",
                                                   "Legislative Fiscal Office")
    return out

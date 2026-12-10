"""Virginia: each bill's newest fiscal impact statement from the Department of Planning and Budget (2026-12-03,
notes/fiscal-notes-survey.md): FiscalImpactStatements.csv, already downloaded, by fis.py's newest() (refids ending
"F122"; the PDFs on lis.blob.core.windows.net). 2026: 1,579 of 2,366 bills. fis.py reads each statement once on GitHub
and keeps its headline ("fn", fis.py's headline(): the Fiscal Summary and its one TOTAL row, or a no-cost sentence).
"""
from states import fiscal_common as F
from states.va import fis

BY = "Department of Planning and Budget"


def notes(session):
    have = fis.load(session)
    # (A headline only from a statement read since fis.py's fixes of 2026-12-10, which also keep the version it's on, "v".)
    got = {u: r for u, r in have.items() if r.get("v") is not None}
    return {bill: F.note(url.replace("http://", "https://"), BY, (got.get(url) or {}).get("fn", ""),
                         version=(got.get(url) or {}).get("v", "") if (got.get(url) or {}).get("fn") else "",
                         kind="Fiscal impact statement")
            for bill, url in fis.newest(session).items()}

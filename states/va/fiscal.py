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
    return {bill: F.note(url.replace("http://", "https://"), BY, (have.get(url) or {}).get("fn", ""),
                         kind="Fiscal impact statement")
            for bill, url in fis.newest(session).items()}

"""Virginia: each bill's newest fiscal impact statement from the Department of Planning and Budget (2026-12-03,
notes/fiscal-notes-survey.md): FiscalImpactStatements.csv, already downloaded, by fis.py's newest() (refids ending
"F122"; the PDFs on lis.blob.core.windows.net). 2026: 1,579 of 2,366 bills. The statements' "Fiscal Summary" and
tables aren't read yet (fis.py keeps only "Budget Amendment Necessary"); the survey's rules for a headline are written
down for later.
"""
from states import fiscal_common as F
from states.va import fis

BY = "Department of Planning and Budget"


def notes(session):
    return {bill: F.note(url.replace("http://", "https://"), BY, kind="Fiscal impact statement")
            for bill, url in fis.newest(session).items()}

"""Missouri: each House bill's newest fiscal note from the Oversight Division (Committee on Legislative Research)
(2026-12-03, notes/fiscal-notes-survey.md). The House's bill files fetch.py reads list them
(data/mo/<year>/house/bills/<HB1609>.xml, <FiscalNote><FiscalNoteLink>, one per version, newest last; on
documents.house.mo.gov). 2026: 774 of 2,037 House bills. Senate bills' notes aren't in our files. The notes' FISCAL
SUMMARY tables aren't read yet (the survey's rules; documents.house.mo.gov asks for 20 s between requests).
"""
import glob, os, re

from states import fiscal_common as F
from states.mo import profile as P


def notes(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "house", "bills", "*.xml")):
        try:
            links = re.findall(r"<FiscalNoteLink>\s*(https?://[^<\s]+)\s*</FiscalNoteLink>", open(f, encoding="utf-8", errors="replace").read())
        except OSError:
            continue
        if links:
            out[os.path.basename(f)[:-4]] = F.note(links[-1].replace("http://", "https://"), "Oversight Division")
    return out

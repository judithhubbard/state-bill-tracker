"""North Carolina: each bill's fiscal note from the Fiscal Research Division (2026-12-03, notes/fiscal-notes-survey.md).
The bill pages fetch.py already reads list a note beside each edition that has one (data/nc/<year>/bills/<H546>.json,
editions[].fiscalNote: {"label": "Fiscal Note" | "Incarceration" | "Actuarial Retirement" | "Actuarial Health", "href":
"/Sessions/2025/FiscalNotes/House/PDF/HFN546v3.pdf"}); the newest edition's is linked. 2025: 180 of 2,338 bills (55 of
158 laws). The notes' tables aren't read yet (a headline needs their PDFs: about 200 a session; the survey's rules).
"""
import glob, json, os

from states import fiscal_common as F
from states.nc import profile as P

# (The division writes all four kinds; the link says which.)
KIND = {"Incarceration": "Incarceration note", "Actuarial Retirement": "Actuarial note", "Actuarial Health": "Actuarial note"}


def notes(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        fns = [e["fiscalNote"] for e in d.get("editions") or [] if (e.get("fiscalNote") or {}).get("href")]
        if fns:
            # (A "Fiscal Note" over another kind on the same bill; else the newest.)
            fn = next((x for x in reversed(fns) if x.get("label") == "Fiscal Note"), fns[-1])
            href = fn["href"] if fn["href"].startswith("http") else "https://www.ncleg.gov" + fn["href"]
            out[os.path.basename(f)[:-5]] = F.note(href, "Fiscal Research Division", kind=KIND.get(fn.get("label"), ""))
    return out

"""Ohio: the Legislative Service Commission's fiscal notes, link only (2026-12-03, notes/fiscal-notes-survey.md). The
LSC's Legislative Budget Office writes a "Fiscal Note & Local Impact Statement" for each version of a bill (as
introduced, as reported, as passed ...). Each bill's documents page on www.legislature.ohio.gov lists them under
"Fiscal Notes", newest first, each a PDF at /download?key=<n>; states/oh/analyses.py, which already reads that page for
the bill analysis, keeps the list ("fn" in data/oh/<session>/analyses.json). The newest note is linked, with its
version. No headline: the notes' findings are prose ("The bill has no direct fiscal effect on the state or political
subdivisions"), not read here.
"""
import json, os, re

from states import fiscal_common as F
from states.oh import profile as P

BY = "Legislative Service Commission"
SITE = "https://www.legislature.ohio.gov"


def version(label):
    """"As Passed By Senate" -> "as passed by the Senate"; "As Reported By House Committee" -> "as reported by the
    House committee"."""
    v = re.sub(r"\s+", " ", label or "").strip()
    if re.match(r"Final\b", v, re.I):
        return "final"  # ("Final Fiscal Note & Local Impact Statement", on the bill as passed)
    v = re.sub(r"\b(Introduced|Passed|Reported|Enrolled|Enacted|Re-referred|Pending|By|In)\b", lambda m: m[1].lower(), v)
    v = re.sub(r"\b(by|in) (House|Senate)\b", r"\1 the \2", v)
    v = re.sub(r"\bCommittee\b", "committee", v)
    return re.sub(r"^As\b", "as", v)


def notes(session):
    try:
        store = json.load(open(os.path.join(P.DATA, str(session), "analyses.json")))
    except (OSError, ValueError):
        return {}
    out = {}
    for bill, rec in store.items():
        fn = rec.get("fn") or []
        if fn and str(fn[0][0]).isdigit():
            out[bill] = F.note(f"{SITE}/download?key={fn[0][0]}", BY, version=version(fn[0][1]))
    return out

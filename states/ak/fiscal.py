#!/usr/bin/env python3
"""Alaska: each bill's fiscal notes from the state agencies (2026-12-03, notes/fiscal-notes-survey.md).

The bill records fetch.py already keeps list every note (data/ak/<first year>/bills/<HB133>.json, FiscalNotes: Name
"Fiscal Note 14", Preparer "Administration", PublishedDate "01/30/2026", FiscalImpact "N" | "Y", Url
https://www.akleg.gov/PDF/34/F/HB0133-14-2-013026-ADM-N.PDF: one note per agency, or per budget component, for each
version of the bill; the file name ends in the same flag). The link is the bill's BASIS page at its Fiscal Notes tab
(/basis/Bill/Detail/34?Root=HB%20133#tab2_4: every note, its date, flag and committee).

The headline is "No cost to the state" when every note the bill has had says "N" (a zero note: 52 of 52 such notes read
on GitHub had every total 0.0, or were OMB's "Statement of Zero Fiscal Impact") AND none of those notes' analyses calls
the cost uncertain (UNSURE: "The fiscal impact of this legislation is indeterminate ... the division submits a zero
fiscal note", HB 324 of 2025). Any "Y" note, older ones too (which notes belong to the current version can't be told
from the list), gets the link alone, as does a bill whose notes aren't all read yet. The analyses are the ones
states/ak/analysis.py keeps (data/ak/<first year>/analyses.json, {note: its Analysis section}): `main()` (fetch.py, on
GitHub only, as akleg.gov answers 403 to the owner's computer though robots.txt allows /PDF/) reads, with analysis.py's
own reader and into its file, the notes of the all-"N" bills it hasn't read, 3 s apart, so each note is read once for
both. 2023-24: 162 of 402 bills with notes all "N"; 2025-26: 194 of 420.
"""
import json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.ak import analysis as A
from states.ak import convert as C
from states.ak import profile as P

BY = "State agencies"
TIP = ("Every fiscal note on this bill, from each state agency it affects, is a zero note: the agency expects no added "
       "cost and no change in revenue.")
LINK = "https://www.akleg.gov/basis/Bill/Detail/{leg}?Root={root}#tab2_4"
UNSURE = re.compile(r"indetermin\w*|\bunknown\b|cannot (?:yet )?be (?:estimated|determined|quantified)|not (?:yet )?known|"
                    r"unable to (?:estimate|determine|quantify)|\bcould\b|\bup to \$|\bat least \$|\bpartial\b", re.I)


def bills(session):
    """{bill: [its notes' addresses]} for the bills with notes, and the set of those whose notes are all "N"."""
    d = os.path.join(P.DATA, str(session), "bills")
    out, zero = {}, set()
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        try:
            rec = json.load(open(os.path.join(d, f)))
        except (OSError, ValueError):
            continue
        p, fn = C.shown(C.number(rec)), rec.get("FiscalNotes") or []
        if not p or not fn:
            continue
        out[p] = [n.get("Url") or "" for n in fn]
        if all(n.get("FiscalImpact") == "N" and str(n.get("Url", "")).upper().endswith("-N.PDF") for n in fn):
            zero.add(p)
    return out, zero


def notes(session):
    have = F.load(A.cache_path(session))
    leg = P.legislature_of(session)
    found, zero = bills(session)
    out = {}
    for p, urls in found.items():
        ok = p in zero and all(u in have and not UNSURE.search(have[u] or "") for u in urls)
        url = LINK.format(leg=leg, root=C.official(p).replace(" ", "%20"))
        out[p] = F.note(url, BY, F.line("none") if ok else "", tip=TIP if ok else "", kind="Fiscal notes")
    return out


def main(session, minutes=5):
    """The all-"N" bills' notes not read yet (newest bills first), with analysis.py's reader, 3 s apart."""
    have = F.load(A.cache_path(session))
    found, zero = bills(session)
    todo = [u for p in sorted(zero, key=lambda p: (p[:2], -int(re.sub(r"\D", "", p) or 0))) for u in found[p] if u not in have]
    if todo:
        F.read_pdfs(todo, A.cache_path(session), A.section, minutes, 3.0, f"{session} fiscal notes (zero notes' analyses)")


if __name__ == "__main__":
    main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 5)

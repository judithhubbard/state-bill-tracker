"""New Mexico: each bill's newest fiscal impact report from the Legislative Finance Committee (2026-12-03,
notes/fiscal-notes-survey.md). fetch.py keeps each report's first part (data/nm/<year>/firs/<HB0005.PDF>.txt: the header,
the APPROPRIATION, REVENUE and ESTIMATED ADDITIONAL OPERATING BUDGET IMPACT tables, the SUMMARY); convert.py's
fir_files() and fir_text() pick the newest. 2025: 1,053 of 1,182 bills; 2026: 462 of 686.

The headline only where the tables say "No fiscal impact" in words and hold no figure and nothing indeterminate (12% of
2025's reports): "No cost to the state". Figures are left for later: the tables' cells wrap over lines, so they need
reading by column (the survey's rules: 12 of 12 right by hand, but the parser is the risk).
"""
import os, re

from states import fiscal_common as F
from states.nm import convert as C

BY = "Legislative Finance Committee"


def tables(t):
    i = t.find("SHORT TITLE")
    head = t[i:].split("SUMMARY")[0] if i >= 0 else ""
    head = re.sub(r"Sources of Information.*", "", head, flags=re.S)
    head = re.sub(r"Parentheses \( \) indicate.*|\*Amounts reflect.*|Relates to.*|Conflicts with.*|Duplicates.*", "", head)
    return head


def headline(t):
    h = tables(t)
    if not any(k in h for k in ("APPROPRIATION", "REVENUE", "ESTIMATED ADDITIONAL OPERATING BUDGET IMPACT")):
        return ""
    body = h.split("ANALYST", 1)[-1]
    body = re.sub(r"\(dollars in thousands\)|FY\d\d|3 Year", " ", body)
    if re.search(r"\d|Indetermin|Up to|At least|See |unknown|minimal", body, re.I):
        return ""
    return F.line("none") if re.search(r"No\s+fiscal\s+impact", body, re.I) else ""


def notes(session):
    """The session's, and its special sessions' bills' under their own numbers ("HBXA1")."""
    out = _notes(session)
    for sp in C.specials(session):
        out.update({C.SP.number(p, sp.k): x for p, x in _notes(sp).items()})
    return out


def _notes(session):
    base = f"https://www.nmlegis.gov/Sessions/{C.site_folder(session)}/firs/"
    out = {}
    for p, files in C.fir_files(session).items():
        best, when, name = "", "", ""
        for f in files:
            t = C.read_text(os.path.join(C.folder(session), "firs", f))
            m = re.search(r"LAST UPDATED\s+(\d{1,2})/(\d{1,2})/(\d{4})", t)
            w = f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""
            if t.strip() and (not best or w > when):
                best, when, name = t, w, f
        if name:
            c = headline(best)
            out[p] = F.note(base + name[:-4].replace(" ", "%20").replace("(", "%28").replace(")", "%29"), BY, c)
    return out

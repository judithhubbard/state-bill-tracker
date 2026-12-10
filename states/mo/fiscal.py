#!/usr/bin/env python3
"""Missouri: each House bill's newest fiscal note from the Oversight Division (Committee on Legislative Research)
(2026-12-03, notes/fiscal-notes-survey.md). The House's bill files fetch.py reads list them
(data/mo/<year>/house/bills/<HB1609>.xml, <FiscalNote><FiscalNoteLink>, one per version, newest last; on
documents.house.mo.gov). 2026: 774 of 2,037 House bills. Senate bills' notes aren't in our files.

The headline is the note's FISCAL SUMMARY: the "Total Estimated Net Effect on General Revenue / Other State Funds / All
Federal Funds" rows, three fiscal years each. All $0 -> "No cost to the state"; one state row non-zero, the same each
year to two figures and one sign -> "Costs the state about $116,000 a year from general revenue". No line when the
summary says Unknown, "to", "or", could, exceed, less or more than, up to, or marks a figure with "*" (HB 79 of 2025:
"$0 to (Unknown, could exceed $250,000)"), or when two funds or federal funds change. `main()` (fetch.py, on GitHub;
robots.txt asks 20 s between requests) reads each note once into data/mo/<year>/fiscalnotes.json. Read by hand against
26 notes of 2025-26: 13 lines, all right.
"""
import glob, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.mo import profile as P

BY = "Oversight Division"
SKIP = re.compile(r"^\s*(L\.R\. No\.|Bill No\.|Page \d+ of \d+|[A-Z][a-z]+ \d{1,2}, \d{4}|Numbers within parentheses|FUND AFFECTED|"
                  r"ESTIMATED NET EFFECT ON|\s*$)")
VAGUE = re.compile(r"Unknown|\bto\b|\bor\b|could|exceed|Less than|More than|Up to|\*|\$\d[\d,]*\s*-", re.I)
MONEY = re.compile(r"\(?\$[\d,]+\)?")


def headline(t):
    blk = re.search(r"FISCAL SUMMARY(.*?)ESTIMATED NET EFFECT ON FULL TIME EQUIVALENT", t, re.S)
    if not blk:
        return ""
    body = "\n".join(l for l in blk.group(1).splitlines() if not SKIP.match(l))
    if VAGUE.search(body):
        return ""
    rows = {}
    for name, key in ((r"General\s+Revenue", "GR"), (r"Other\s+State\s+Funds", "OS"), (r"All\s+Federal\s+Funds", "FED")):
        m = re.search(r"Total\s+Estimated\s+Net\s+Effect\s+on\s+" + name + r"\s+(.*)", body)
        vals = MONEY.findall(m.group(1)) if m else []
        if len(vals) < 3:
            return ""
        rows[key] = [(-1 if v.startswith("(") else 1) * int(re.sub(r"[^\d]", "", v)) for v in vals[:3]]
    nz = [k for k in rows if any(rows[k])]
    if not nz:
        return F.line("none")
    if len(nz) > 1 or nz[0] == "FED":
        return ""
    v = rows[nz[0]]
    r2 = lambda x: float(f"{abs(x):.2g}")
    if len({r2(x) for x in v}) != 1 or len({x > 0 for x in v}) != 1:
        return ""
    fund = "general revenue" if nz[0] == "GR" else "other state funds"
    return (f"Costs the state about {F.dollars(v[2])} a year from {fund}" if v[0] < 0
            else f"Adds about {F.dollars(v[2])} a year to the state's {fund}")


def _newest(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "house", "bills", "*.xml")):
        try:
            links = re.findall(r"<FiscalNoteLink>\s*(https?://[^<\s]+)\s*</FiscalNoteLink>", open(f, encoding="utf-8", errors="replace").read())
        except OSError:
            continue
        if links:
            # (Listed by file name, so a Senate committee's "6162S.05C" follows the final "6162H.09T": the version
            # number, which rises with each version, decides.)
            ver = lambda u: int((re.search(r"\.(\d+)[A-Z]\.[A-Z]+\.pdf$", u) or [0, 0])[1])
            out[os.path.basename(f)[:-4]] = max(enumerate(links), key=lambda x: (ver(x[1]), x[0]))[1].replace("http://", "https://")
    return out


def cache_path(session):
    return os.path.join(P.DATA, str(session), "fiscalnotes.json")


def notes(session):
    have = F.load(cache_path(session))
    return {b: F.note(u, BY, have.get(u) or "", version=version(u) if have.get(u) else "") for b, u in _newest(session).items()}


def version(url):
    """"0220H.01I.ORG.pdf" -> "as introduced"; "5996H.04T" (truly agreed) -> "as passed by both houses"."""
    m = re.search(r"\.\d+([A-Z])\.[A-Z]+\.pdf$", url)
    return {"I": "as introduced", "C": "committee’s version", "T": "as passed by both houses"}.get(m.group(1), "") if m else ""


def main(session, minutes=8):
    F.read_pdfs(list(_newest(session).values()), cache_path(session), headline, minutes, 20.0, f"fiscal notes {session}")


if __name__ == "__main__":
    main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 8)

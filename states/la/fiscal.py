#!/usr/bin/env python3
"""Louisiana: each bill's newest fiscal note from the Legislative Fiscal Office (2026-12-03,
notes/fiscal-notes-survey.md). The bill pages fetch.py reads list the bill's documents (data/la/<year>/bills/<HB111>.json
"docs": [{"group": "Notes", "label": "Fiscal Note - HB111 Enrolled", "doc": 1465915}, ...], newest first); actuarial
notes are left out. 2026: 716 bills (41%).

The headline is the note's table: EXPENDITURES and REVENUES, rows State Gen. Fd., Agy. Self-Gen., Ded./Other, Federal
Funds, Local Funds and Annual Total, five fiscal years and a 5-year total. Every cell a dollar figure (a "SEE BELOW", a
blank cell or an explanation saying "indeterminable" gets no line: HB 593 of 2026's table shows $1.54 million a year
but its note calls the cost indeterminable). All $0 with the LFO's "There is no anticipated direct material effect on
governmental expenditures / revenues" sentences, and the code line above the page number saying "NO IMPACT" -> "No
cost to the state"; one row, the same each year, agreeing with the code line's figure ("+$139,994 SG RV") -> "Raises the
state's revenue by about $140,000 a year (agency fees)". `main()` (fetch.py, on GitHub, 2 s apart) reads each note once
into data/la/<year>/fiscalnotes.json. No figure the note calls "up to" (HB 559 of 2026) or says fades out (HB 1085:
"neutral after approximately four years"). The line names the note's version (its label). Read by hand against 40 notes of 2025-26: 10 lines, all right.
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.la import profile as P

BY = "Legislative Fiscal Office"
ROWS = ["State Gen. Fd.", "Agy. Self-Gen.", "Ded./Other", "Federal Funds", "Local Funds", "Annual Total"]
FUND = {"State Gen. Fd.": "general fund", "Agy. Self-Gen.": "agency fees", "Ded./Other": "dedicated funds",
        "Federal Funds": "federal funds", "Local Funds": "local"}
NOEFF = r"There is no anticipated direct material effect on governmental (expenditures|revenues) as a result of this measure\."


def _money(c):
    m = re.fullmatch(r"(\()?\$([\d,]+)\)?", c.strip())
    if not m:
        return None
    v = int(m.group(2).replace(",", ""))
    return -v if m.group(1) else v


def _table(txt, head, end):
    blk = re.search(rf"^{head}\s.*?$(.*?)^{end}", txt, re.S | re.M)
    if not blk:
        return None
    out = {}
    for line in blk.group(1).splitlines():
        for r in ROWS:
            if line.strip().startswith(r):
                rest = line.strip()[len(r):].strip()
                cells = re.split(r"\s{2,}", rest) if rest else []
                out[r] = [_money(c) for c in cells] if len(cells) == 6 else None
    return out


def headline(txt):
    ex, rv = _table(txt, "EXPENDITURES", "REVENUES"), _table(txt, "REVENUES", "EXPENDITURE EXPLANATION")
    if not ex or not rv or any(t.get(r) is None or None in t[r] for t in (ex, rv) for r in ROWS):
        return ""
    expl = re.search(r"EXPENDITURE EXPLANATION(.*?)(Senate\s+Dual Referral|$)", txt, re.S)
    if not expl or re.search(r"indetermin", expl.group(1), re.I):
        return ""
    code = re.search(r"^(.*)Page 1 of", txt, re.M)
    code = re.sub(r"\s+", " ", code.group(1)) if code else ""
    nz = [(k, r) for k, t in (("EX", ex), ("RV", rv)) for r in ROWS[:-1] if any(t[r])]
    if not nz:
        e = re.search(r"EXPENDITURE EXPLANATION\s+(.*?)\n", txt)
        v = re.search(r"REVENUE EXPLANATION\s+(.*?)\n", txt)
        if e and v and re.match(NOEFF, e.group(1)) and re.match(NOEFF, v.group(1)) and "NO IMPACT" in code:
            return F.line("none")
        return ""
    if len(nz) > 1:
        return ""
    k, r = nz[0]
    vals = (ex if k == "EX" else rv)[r][:5]
    if len(set(vals)) != 1:
        return ""
    v = vals[0]
    # (The code line names the same figure: "+$139,994 SG RV".)
    if re.search(r"\bup to\s+(a maximum of\s+)?\$|neutral after", expl.group(1), re.I):
        return ""
    c = re.search(r"([+-])\$([\d,]+) [A-Z]{2} (EX|RV)\b", code)
    if not c or int(c.group(2).replace(",", "")) != abs(v) or (c.group(1) == "-") != (v < 0) or c.group(3) != k:
        return ""
    d = F.dollars(v)
    if r == "Local Funds":
        return {("EX", 1): f"Costs local governments about {d} a year", ("EX", -1): f"Saves local governments about {d} a year",
                ("RV", 1): f"Raises local revenue by about {d} a year", ("RV", -1): f"Lowers local revenue by about {d} a year"}[(k, 1 if v > 0 else -1)]
    w = {("EX", 1): "Costs the state about {} a year", ("EX", -1): "Saves the state about {} a year",
         ("RV", 1): "Raises the state's revenue by about {} a year", ("RV", -1): "Lowers the state's revenue by about {} a year"}
    return w[(k, 1 if v > 0 else -1)].format(d) + f" ({FUND[r]})"


def _newest(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        n = next((x for x in d.get("docs") or [] if x.get("group") == "Notes" and x.get("doc")
                  and re.match(r"Fiscal Note\b", x.get("label") or "")), None)
        if n:
            out[os.path.basename(f)[:-5]] = (f"https://legis.la.gov/legis/ViewDocument.aspx?d={n['doc']}", n.get("label") or "")
    return out


def cache_path(session):
    return os.path.join(P.DATA, str(session), "fiscalnotes.json")


def notes(session):
    have = F.load(cache_path(session))
    # (The notes on local governments' money are the Legislative Auditor's.)
    return {b: F.note(u, "Legislative Auditor" if re.search(r"\blocal\b", have.get(u) or "") else BY, have.get(u) or "",
                      version=version(label) if have.get(u) else "")
            for b, (u, label) in _newest(session).items()}


def version(label):
    """"Fiscal Note - HB838 Original" -> "as introduced"."""
    m = re.search(r"Fiscal Note - \w+ (\S+)(.*)", label)
    if not m:
        return ""
    v = {"Original": "as introduced", "Enrolled": "as passed by both houses"}.get(m.group(1), "as amended" if "ngrossed" in m.group(1) else "")
    return v + (", with proposed amendments" if "Proposed" in m.group(2) else ", with amendments" if m.group(2).strip() else "")


def main(session, minutes=5):
    F.reread(cache_path(session), 2, lambda v: isinstance(v, str) and v not in ("", F.line("none")))
    F.read_pdfs([u for u, _ in _newest(session).values()], cache_path(session), headline, minutes, 2.0, f"fiscal notes {session}")


if __name__ == "__main__":
    main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 5)

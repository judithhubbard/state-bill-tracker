#!/usr/bin/env python3
"""North Carolina: each bill's fiscal note from the Fiscal Research Division (2026-12-03, notes/fiscal-notes-survey.md).
The bill pages fetch.py already reads list a note beside each edition that has one (data/nc/<year>/bills/<H546>.json,
editions[].fiscalNote: {"label": "Fiscal Note" | "Incarceration" | "Actuarial Retirement" | "Actuarial Health", "href":
"/Sessions/2025/FiscalNotes/House/PDF/HFN546v3.pdf"}); the newest edition's is linked. 2025: 180 of 2,338 bills (55 of
158 laws).

The headline is the note's SUMMARY TABLE, its "NET STATE IMPACT" row (five fiscal years; "($ in millions)"; parentheses
a cost): "No Fiscal Impact" -> "No net effect on the state budget" (the General Fund's: a university's receipts can pay,
HB 1123 of 2025); five equal figures -> "Costs the state about $6.2 million a year"; otherwise one sign -> "... about $2.2
million in 2025-26 and $3.4 million in 2029-30". No line for a partial estimate, "No Estimate Available", local-only
notes, mixed signs, or incarceration and actuarial notes without the table. `main()` (fetch.py, on GitHub, 2 s apart:
the robots.txt crawl delay) reads each note once into data/nc/<year>/fiscalnotes.json. Read by hand against 20 notes of
2025: 9 lines, all right.
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.nc import profile as P

BY = "Fiscal Research Division"
# (The division writes all four kinds; the link says which.)
KIND = {"Incarceration": "Incarceration note", "Actuarial Retirement": "Actuarial note", "Actuarial Health": "Actuarial note"}


def _num(s, unit):
    v = float(s.strip("()").replace(",", "")) * unit
    return -v if s.startswith("(") else v


def headline(t):
    if re.search(r"Legislative (Incarceration|Actuarial)", t[:800]) and "NET STATE IMPACT" not in t:
        return ""
    top = t[:t.find("FISCAL IMPACT SUMMARY")] if "FISCAL IMPACT SUMMARY" in t else t[:3000]
    if re.search(r"PARTIAL|Partial Estimate|No Estimate Available|Refer to Fiscal Analysis", top, re.I):
        return ""
    m = re.search(r"\(\$ in (thousands|millions|billions)\)", top)
    unit = {"thousands": 1e3, "millions": 1e6, "billions": 1e9}[m.group(1)] if m else 1
    row = re.search(r"NET STATE IMPACT\s*\n?\s*(.*)", top)
    if not row:
        return ""
    line = row.group(1).strip()
    if re.match(r"No (Net )?Fiscal Impact\s*$", line):
        return "No net effect on the state budget"
    vals = re.findall(r"\(?[\d,]+(?:\.\d+)?\)?|(?<!\S)-(?!\S)", line)
    if len(vals) != 5:
        return ""
    v = [0.0 if x == "-" else _num(x, unit) for x in vals]
    nz = [x for x in v if x]
    if not nz:
        return "No net effect on the state budget"
    if any(x > 0 for x in nz) and any(x < 0 for x in nz):
        return ""
    yrs = re.findall(r"FY (\d{4}-\d{2})", top)[:5]
    cost = nz[0] < 0
    a = [abs(x) for x in nz]
    if len(nz) == 5 and max(a) - min(a) <= 0.05 * max(a):
        return f"Costs the state about {F.dollars(a[0])} a year" if cost else f"Adds about {F.dollars(a[0])} a year to the state budget"
    if len(yrs) != 5:
        return ""
    i = next(k for k, x in enumerate(v) if x)
    span = f"{F.dollars(v[i])} in {yrs[i].replace('-', '–')} and {F.dollars(v[-1])} in {yrs[-1].replace('-', '–')}" if v[-1] else ""
    if not span:
        return ""
    return f"Costs the state about {span}" if cost else f"Adds to the state budget about {span}"


def _newest(session):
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
            out[os.path.basename(f)[:-5]] = (href, KIND.get(fn.get("label"), ""))
    return out


def cache_path(session):
    return os.path.join(P.DATA, str(session), "fiscalnotes.json")


def notes(session):
    have = F.load(cache_path(session))
    return {b: F.note(u, BY, have.get(u) or "", kind=k) for b, (u, k) in _newest(session).items()}


def main(session, minutes=4):
    F.read_pdfs([u for u, _ in _newest(session).values()], cache_path(session), headline, minutes, 2.0, f"fiscal notes {session}")


if __name__ == "__main__":
    main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 4)

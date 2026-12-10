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
notes, mixed signs, or incarceration notes without the table. Checked against 16 more notes 2026-12-10 (the
figures matched but for a sign, H 48, and a unit, H 1138; what misled was dropped): no line from an actuarial note (two actuaries can differ: H 820's table says "-", one
of them $0.5-0.7 million a year), for a gain outside the General Fund or net of new spending (H 697: a licensing
board's own fees; H 386: $42 million in fees less $40 million in raises), for years that jump about, or from a note on
an earlier edition than the bill's newest (the link says which). `main()` (fetch.py, on GitHub, 2 s apart:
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
    if re.search(r"Legislative Actuarial", t[:800]) or ("Legislative Incarceration" in t[:800] and "NET STATE IMPACT" not in t):
        return ""
    summ = re.search(r"FISCAL IMPACT SUMMARY(.*?)(?:FISCAL ANALYSIS|$)", t, re.S)
    if summ and re.search(r"\bunknown\b|indetermina|(cannot|can't|could not) be (determined|estimated)", summ.group(1), re.I):
        return ""
    top = t[:t.find("FISCAL IMPACT SUMMARY")] if "FISCAL IMPACT SUMMARY" in t else t[:3000]
    if re.search(r"PARTIAL|Partial Estimate|No Estimate Available|Refer to Fiscal Analysis", top, re.I):
        return ""
    m = re.search(r"\(\$ in (thousands|millions|billions)\)", top)
    unit = {"thousands": 1e3, "millions": 1e6, "billions": 1e9}[m.group(1)] if m else 1
    row = re.search(r"NET STATE IMPACT\s*\n?\s*(.*)", top)
    if not row:
        return ""
    # ("($135.0)" is a cost: H 48 of 2025 read as a gain, 2026-12-10.)
    line = re.sub(r"\$\s*", "", row.group(1)).strip()
    if re.match(r"No (Net )?Fiscal Impact\s*$", line):
        return "No net effect on the state budget"
    vals = re.findall(r"\(?[\d,]+(?:\.\d+)?\)?|(?<!\S)-(?!\S)", line)
    if len(vals) != 5:
        return ""
    # (A table headed "$ in thousands" but written in dollars: H 1138 of 2025, "$148 billion".)
    if unit > 1 and any(len(re.sub(r"\D", "", x.split(".")[0])) > 6 for x in vals):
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
    # (A gain only when it's all the General Fund's and nothing is spent against it.)
    if not cost and (re.search(r"Special Fund|Highway|Trust Fund", top) or re.search(r"^[ \t]*Less\b.*\s\d", top, re.M)):
        return ""
    if len(nz) == 5 and max(a) - min(a) <= 0.05 * max(a):
        return f"Costs the state about {F.dollars(a[0])} a year" if cost else f"Adds about {F.dollars(a[0])} a year to the state budget"
    if len(yrs) != 5:
        return ""
    i = next(k for k, x in enumerate(v) if x)
    span = f"{F.dollars(v[i])} in {yrs[i].replace('-', '–')} and {F.dollars(v[-1])} in {yrs[-1].replace('-', '–')}" if v[-1] else ""
    # (The two years named stand for the ones between.)
    if not span or max(a) > 1.25 * max(a[0], a[-1]) or min(a) < 0.75 * min(a[0], a[-1]):
        return ""
    return f"Costs the state about {span}" if cost else f"Adds to the state budget about {span}"


def _newest(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        eds = d.get("editions") or []
        last = max((i for i, e in enumerate(eds) if re.match(r"Edition|Filed", e.get("label") or "")), default=0)
        fns = [{**e["fiscalNote"], "now": i >= last, "ed": e.get("label") or ""}
               for i, e in enumerate(eds) if (e.get("fiscalNote") or {}).get("href")]
        if fns:
            # (A "Fiscal Note" over another kind on the same bill; else the newest.)
            fn = next((x for x in reversed(fns) if x.get("label") == "Fiscal Note"), fns[-1])
            href = fn["href"] if fn["href"].startswith("http") else "https://www.ncleg.gov" + fn["href"]
            out[os.path.basename(f)[:-5]] = (href, KIND.get(fn.get("label"), ""),
                                                fn["now"], "" if fn["now"] else f"on the bill’s {fn['ed'].lower()}, since changed".replace("’s filed,", " as filed,"))
    return out


def cache_path(session):
    return os.path.join(P.DATA, str(session), "fiscalnotes.json")


def notes(session):
    have = F.load(cache_path(session))
    return {b: F.note(u, BY, (have.get(u) or "") if now else "", version=v, kind=k)
            for b, (u, k, now, v) in _newest(session).items()}


def main(session, minutes=4):
    F.reread(cache_path(session), 2, bool)
    F.read_pdfs([x[0] for x in _newest(session).values()], cache_path(session), headline, minutes, 2.0, f"fiscal notes {session}")


if __name__ == "__main__":
    main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 4)

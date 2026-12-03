"""Washington's funding line and asks (2026-12-02, the owner; tracker.html's moneyAhead() and fundStep()):
which of the year's operating budgets (the governor's, each house's, the final one) set money aside for a bill by number,
from the budgets' provisos (states/wa/budget.py, data/wa/budget/provisos_<year>.json).

money_facts() -> {"budget": {year: {"gov", "S", "H", "final"}} (each document's day), "docs": {year: {stage: {"day",
"url", "bill"}}}, "bills": {index: {"w": {year: [[stage, total dollars, agencies, cites it as a law already], ...]}}}}.
The governor's 2025 request bill names bills by drafting request ("House/ Senate Bill No. . . . (H-0201.1/25)"): matched
to the bill whose version has that "Request" (requests()).
"""
import json, os, re

from states.wa import profile as P


_REQ = {}


def requests(session):
    """{drafting request ("H-0201"): bill number ("HB1234")} from each bill file's versions (data/wa/<session>/bills/)."""
    if session not in _REQ:
        out, folder = {}, os.path.join(P.DATA, str(session), "bills")
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            try:
                vers = json.load(open(os.path.join(folder, f))).get("versions") or []
            except (OSError, ValueError):
                continue
            for v in vers:
                m = re.match(r"([A-Z])-(\d{4})", v.get("Request") or "")
                if m:
                    out.setdefault(f"{m.group(1)}-{m.group(2)}", f[:-5])
        _REQ[session] = out
    return _REQ[session]


def money_facts(recs, session):
    years = [str(session), str(session + 1)]
    budget, docs, by = {}, {}, {}
    for y in years:
        path = os.path.join(P.DATA, "budget", f"provisos_{y}.json")
        if not os.path.exists(path):
            continue
        d = json.load(open(path))
        docs[y] = d["docs"]
        budget[y] = {stage: x["day"] for stage, x in d["docs"].items()}
        for num, rows in d["bills"].items():
            # (The governor's request bill names bills not yet introduced by their drafting request, "req:H-0201": the bill
            # whose version has that request, from its file's "Request" field.)
            if num.startswith("req:"):
                num = requests(session).get(num[4:])
                if not num:
                    continue
            by.setdefault(num, {}).setdefault(y, []).extend(rows)
    bills = {}
    for i, r in enumerate(recs):
        w = {}
        for n in r["nums"]:
            for y, rows in by.get(n, {}).items():
                w.setdefault(y, []).extend(rows)
        if w:
            bills[str(i)] = {"w": w}
    return {"budget": budget, "docs": docs, "bills": bills}

"""Washington's funding line and asks (2026-12-02, the owner; tracker.html's moneyAhead() and fundStep(), behind ?money=b):
which of the year's operating budgets (the governor's, each house's, the final one) set money aside for a bill by number,
from the budgets' provisos (states/wa/budget.py, data/wa/budget/provisos_<year>.json).

money_facts() -> {"budget": {year: {"gov", "S", "H", "final"}} (each document's day), "docs": {year: {stage: {"day",
"url", "bill"}}}, "bills": {index: {"w": {year: [[stage, total dollars, agencies, cites it as a law already], ...]}}}}.
The governor's 2025 request bill names most bills by drafting request ("House/ Senate Bill No. . . . (H-0201.1/25)"):
those six are left out (budget.py keeps them as "req:H-0201").
"""
import json, os

from states.wa import profile as P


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
            if not num.startswith("req:"):
                by.setdefault(num, {})[y] = rows
    bills = {}
    for i, r in enumerate(recs):
        w = {}
        for n in r["nums"]:
            for y, rows in by.get(n, {}).items():
                w.setdefault(y, []).extend(rows)
        if w:
            bills[str(i)] = {"w": w}
    return {"budget": budget, "docs": docs, "bills": bills}

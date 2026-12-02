"""Nevada's early money line and funding asks (2026-12-02, the owner; tracker.html's moneyAhead() and fundStep(), behind
?money=b). Two facts the Legislature prints on each bill (convert.py's rec["fiscal"]): the Fiscal Analysis Division's
fiscal note line ("Effect on the State: Yes", "No", "Contains Appropriation (not) included in Executive Budget") and its
"Notice of eligibility for exemption" (Joint Standing Rule 14.6: a bill that may affect the budget is exempt from the
committee deadlines, so it can go to Ways and Means or Finance later), usually two or three weeks after introduction.

Measured on the last finished session (bills whose first committee isn't a money committee and that got out of it; went
on to Assembly Ways and Means or Senate Finance in that house): 2023: with the notice 226 of 259, without it 8 of 366;
"Contains Appropriation not included in Executive Budget" 19 of 19; "Yes" 196 of 368; "No" 17 of 233. 2025: notice 241
of 286, none 6 of 404, not included 29 of 33.

money_facts() -> {"budget": {year: {"A", "S", "final"}} (the Appropriations Act and the Authorized Expenditures Act:
each house passes them once, at the session's end), "bills": {index: {"f": [fiscal note line, notice day]}}, "route":
{"notice": [got out, went on], "none": [...], "notIn": [...], "years": [first, last]}}.
"""
import re

from states import money_common as M

BUDGET = re.compile(r"support of the civil government|^Authorizes expenditures by agencies of the State Government", re.I)
MONEY = ("Ways and Means", "Finance")


def money_facts(recs, session, past=None):
    pick = lambda r: bool(BUDGET.search(f"{r['title']} {r.get('summary') or ''}"))
    route, years = {"notice": [0, 0], "none": [0, 0], "notIn": [0, 0]}, []
    for s, prs in sorted((past or {}).items()):
        years.append(s)
        for r in prs:
            if not r.get("firstComms") or not r.get("fiscal"):
                continue
            h0, c0, out = r["firstComms"][0]
            if c0 in MONEY or not out:
                continue
            note, elig, went = r["fiscal"]
            for k in ("notice" if elig else "none",) + (("notIn",) if re.search(r"not included in Executive Budget", note) else ()):
                route[k][0] += 1
                route[k][1] += h0 in went
    bills = {str(i): {"f": r["fiscal"][:2]} for i, r in enumerate(recs) if r.get("fiscal") and (r["fiscal"][0] or r["fiscal"][1])}
    return {"budget": M.budget_days(recs, pick, "A"), "bills": bills,
            "route": {**route, "years": [years[0], years[-1]]} if years else {}}

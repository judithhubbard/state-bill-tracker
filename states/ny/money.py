"""New York's budget calendar, read from the budget bills themselves (2026-11-30, the owner: notes/budget-and-bills.md).

money_facts(recs) -> {"budget": {year: {"exec", "amend", "house", "passed"}}, "after": {year: [after, all]}}, put in the
current session's page as DATA.moneyFacts (build_data.py); tracker.html's budgetStep() picks the ask that fits the day.

- exec: the day the governor's budget bills were introduced (the executive budget: 2025-01-22, 2026-01-21).
- amend: the 30-day amendments, the first day three or more of those bills were amended (2025-02-21, 2026-02-20).
- house: the one-house budgets, the next such day before the budget passed (2025-03-10, 2026-03-09: each house's "B"
  prints).
- passed: the day by which most of those bills had passed both houses (2025-05-08, 2026-05-27). (A deficiency bill
  that passes in March, S9002 of 2026, doesn't count: it's one of many.)
- after: of the bills that left Finance or Ways and Means that year, how many did so on or after that day, and all.

"vetoCost": {year: [n, all]}: of the governor's vetoes that year (by the veto's day, this session's and the one before's
bills), how many messages give as a reason that the bill's cost isn't in the budget or the financial plan ("None of these
costs are accounted for in the State Financial Plan", "must be addressed ... in the context of the annual budget
negotiations", "unbudgeted costs", "best addressed in the State Budget"). Read 2026-11-30: 2023 64 of 115, 2024 60 of 124,
2025 57 of 140; every match read in 2025 gave that reason. (A cost alone, "$10 million annually", isn't counted.)
"""
import re
from collections import Counter, defaultdict

from .convert import read_session, veto_text

# A veto message saying the bill's cost isn't in the budget (above).
NOT_BUDGETED = re.compile(r"financial plan|budget process|budget negotiations|outside (?:of )?the budget|unbudgeted"
                          r"|not (?:been )?(?:accounted|included|provided|budgeted)[^.]{0,80}budget|in the (?:enacted |state )?budget", re.I)

MONEY = ("FINANCE", "WAYS AND MEANS")
SENT = re.compile(r"^(?:REPORTED (?:AND )?|COMMITTEE DISCHARGED AND )?(?:REFERRED|COMMITTED|RECOMMITTED|AMEND(?: \(T\))? AND RECOMMIT) TO (.+?)(?: \d+[A-Z]?)?$")
LEFT = re.compile(r"^(REPORTED|1ST REPORT CAL|COMMITTEE DISCHARGED|ADVANCED|ORDERED)")


def _passed(r, year):
    """The day a bill had passed both houses in that year, or ""."""
    s = [d for d in r["keyDates"][1].split(";") if d.startswith(year)]
    a = [d for d in r["keyDates"][2].split(";") if d.startswith(year)]
    return max(s[-1], a[-1]) if s and a else ""


def money_facts(recs, session=None):
    budget = {}
    years = sorted({r["first"][:4] for r in recs if r.get("budget") and r.get("first")})
    for y in years:
        mine = [r for r in recs if r.get("budget") and (r.get("first") or "").startswith(y)]
        exec_day = min(r["first"] for r in mine)
        core = [r for r in mine if r["first"] == exec_day]
        f = {"exec": exec_day}
        n = Counter()
        for r in core:
            for d in {d for v in r["vers"] for d, t in v["actions"] if t.startswith("AMEND") and d.startswith(y)}:
                n[d] += 1
        days = sorted(d for d, k in n.items() if k >= 3)
        done = sorted(d for d in (_passed(r, y) for r in core) if d)
        if len(done) * 2 > len(core):
            f["passed"] = done[len(core) // 2]
        if days:
            f["amend"] = days[0]
        if len(days) > 1 and days[1] < f.get("passed", "9999"):
            f["house"] = days[1]
        budget[y] = f
    # Bills leaving the money committees, before and after the budget passed, by year.
    after = defaultdict(lambda: [0, 0])
    for r in recs:
        if r.get("budget"):
            continue
        for v in r["vers"]:
            comm = None
            for d, t in v["actions"]:
                m = SENT.match(t)
                if m:
                    comm = m.group(1)
                    continue
                if comm in MONEY and LEFT.match(t):
                    y = d[:4]
                    if budget.get(y, {}).get("passed"):
                        after[y][1] += 1
                        after[y][0] += d >= budget[y]["passed"]
                    comm = None
                elif LEFT.match(t) or t.startswith("PASSED"):
                    comm = None
    return {"budget": budget, "after": {y: v for y, v in after.items() if v[1] >= 100}, "vetoCost": veto_cost(session)}


def veto_cost(session):
    """{year: [vetoes giving the budget as a reason, all vetoes with a message]}, years with 20 or more."""
    out = defaultdict(lambda: [0, 0])
    for s in (session - 2, session) if session else ():
        try:
            bills = read_session(s)["bills"]
        except (OSError, ValueError):
            continue
        for b in (bills.values() if isinstance(bills, dict) else bills):
            text = veto_text((b.get("vetoMemo") or {}).get("text"))
            acts = b["actions"]["items"] if isinstance(b["actions"], dict) else b["actions"]
            day = next((a["date"] for a in acts if re.match(r"VETOED|POCKET VETO", a["text"])), "")
            if text and day:
                out[day[:4]][1] += 1
                out[day[:4]][0] += bool(NOT_BUDGETED.search(text))
    return {y: v for y, v in sorted(out.items()) if v[1] >= 20}

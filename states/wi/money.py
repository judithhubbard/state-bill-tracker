"""Wisconsin's money line and funding asks (2026-12-03, the owner's order of 2026-12-01: budget calendars for Wisconsin and
Ohio by early February; tracker.html's moneyAhead() and fundStep(); states/wi/NOTES.md "The money step").

The rules (Wisconsin Statutes, read 2026-12-03 on docs.legis.wisconsin.gov): the governor delivers the budget message "on
or before the last Tuesday in January of the odd-numbered year", unless a later date is approved by joint resolution
(s. 16.45); the budget bill is then introduced by the Joint Committee on Finance and referred to it (s. 16.47(1m)); "All
bills introduced in either house of the legislature for the appropriation of money, providing for revenue or relating to
taxation shall be referred to the joint committee on finance before being passed" (s. 13.093(1)); and "No bill containing
an appropriation or increasing the cost of state government or decreasing state revenues in an annual amount exceeding
$10,000 shall be passed by either house until the budget bill has passed both houses", unless the governor or the Joint
Committee on Finance recommends it as an emergency bill (s. 16.47(2); the histories' "with emergency statement attached,
pursuant to s. 16.47(2)"). The Legislative Fiscal Bureau's Informational Paper 80, "State Budget Process" (January 2025):
for 19 of the last 20 budgets the governor asked for a later date (2023: February 15; 2025's came February 18); Joint
Finance's agency briefings and public hearings around the state (April 5-26, 2023), then its executive sessions (eleven,
May 2 to June 22, 2023), whose first motion in 2023 deleted 545 items of the governor's budget, among them all 143
"non-fiscal policy items"; then each house passes it, and the governor may veto parts of it (Art. V, Sec. 10).

What the records show (the bills, not the budget, measured on the finished sessions): bills sent to the Joint Committee on
Finance (by either house, at introduction or later; the budget bills left out), how many became law, and of those laws how
many passed both houses after that session's budget did: 2023-24: 76 sent, 55 laws, 51 after the budget (most in February
and March 2024, the last floor periods); 2025-26 (finished in March 2026, counted from January 2027): 81, 54, 49.

money_facts() -> {"budget": {year: {"gov": the budget bill's introduction, "S", "A": each house's first passage, "final":
both had passed it}} (this session's and the finished ones', whose days the asks cite), "bills": {}, "route": {"sent":
[sent, laws, laws after the budget], "years": [first year, last year]}}.
"""
import re

BUDGET = re.compile(r"constituting the executive budget act", re.I)
# A referral to the Joint Committee on Finance in the converted histories ("REFERRED TO FINANCE", "REFERRED TO ORGANIZATION
# AND REREFERRED TO JOINT COMMITTEE ON FINANCE", "Withdrawn from committee on Rules and referred to joint committee on
# Finance ..."); not "Withdrawn from joint committee on Finance and referred to ...".
JFC = re.compile(r"^REFERRED TO FINANCE\b|(?<!from )JOINT COMMITTEE ON FINANCE(?! and)", re.I)


def _days(r, i):
    return [d for d in (r["keyDates"][i] or "").split(";") if d]


def is_budget(r):
    return bool(BUDGET.search(r["title"] or ""))


def budget(recs):
    """Each odd year's executive budget bill (introduced in both houses alike, AB 43/SB 70 of 2023: one record)."""
    out = {}
    for r in recs:
        if not is_budget(r) or not r.get("first"):
            continue
        y = r["first"][:4]
        f = out.setdefault(y, {})
        f["gov"] = min(f.get("gov", "9999"), r["first"])
        s, a = _days(r, 1), _days(r, 2)
        if s:
            f["S"] = s[0]
        if a:
            f["A"] = a[0]
        if s and a and r["stage"] >= 3:
            f["final"] = max(s[-1], a[-1])
    return out


def sent_to_jfc(r):
    return not is_budget(r) and any(JFC.search(t or "") for v in r["vers"] for _, t in v["actions"])


def measure(past):
    sent, years = [0, 0, 0], []
    for s, recs in sorted((past or {}).items()):
        b = budget(recs)
        fin = (b.get(str(s)) or {}).get("final")
        n = 0
        for r in recs:
            if not sent_to_jfc(r):
                continue
            n += 1
            sent[0] += 1
            if r["stage"] == 5:
                sent[1] += 1
                last = max(_days(r, 1) + _days(r, 2) or [""])
                sent[2] += bool(fin and last >= fin)
        if n:
            years += [s, s + 1]
    return {"sent": sent, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    return {"budget": days, "bills": {}, "route": measure(past)}

"""Michigan's money line and funding asks (2026-12-03, notes/todo.md item 19(a); tracker.html's moneyAhead() and
fundStep(); states/mi/NOTES.md "The money step").

The rules, read 2026-12-03 on legislature.mi.gov: "Any bill requiring an appropriation to carry out its purpose shall be
considered an appropriation bill", and a house must pass or reject the general appropriation bills before it passes an
appropriation bill for items not in the budget, except supplements for the current year (Const. 1963 art. IV, sec. 31).
Senate Rule 3.602 (S.R. 2 of 2025): appropriation bills reported favorably by another committee go to the Committee on
Appropriations; the House's rules (H.R. 1 of 2025) have no such rule: the Speaker refers each bill (Rule 40(4)). The governor
transmits the budget within 30 days after the Legislature convenes, or 60 in a year a newly elected governor takes office
(MCL 18.1363(1)): February 8, 2023; February 7, 2024; February 5, 2025; February 11, 2026 (the governor's releases). The
Legislature "shall pass and present general appropriation bills for the upcoming fiscal year to the governor on or before
July 1" (MCL 18.1365); the fiscal year starts October 1 (MCL 18.1491). Each house writes its own set of budget bills at the
same time (the Senate Fiscal Agency's Appropriations Process handbook, 2023); conference committees settle two omnibus bills
on targets the governor and the leaders agree.

What the records show (finished sessions; the budget bills aside): bills sent to each house's Appropriations Committee,
nearly all as their first committee, and what became of them: 2023-24 House 80 sent, 38 laws; Senate 69, 21. Many are about
fees, funds and state property, not spending. Bills whose title says they provide funding ("Funding for the Lake Mitchell
Sewer Authority; provide for"): 36 in 2023-24, 2 laws. The budget's days from the general appropriation bills ("...
appropriations for fiscal year 2025-2026 ..."): each house's first passage in the year, and the day both houses adopted
the conference reports (June 28, 2023; June 27, 2024; October 3, 2025; July 3, 2026).

money_facts() -> {"budget": {year: {"S", "H", "final"}}, "bills": {index: {"fu": 1}}, "route": {"sent": {house: [sent,
laws]}, "fund": [bills, laws], "years": [first, last]}}.
"""
import re

FY = re.compile(r"\bfiscal years? (\d{4})-(\d{4})\b(?! and)", re.I)
FUND = re.compile(r"^(?:Funding|Allocation)s? (?:for|to)\b.*;\s*provide for\.?$", re.I)


def _days(r, i):
    return [d for d in (r["keyDates"][i] or "").split(";") if d]


def is_budget(r):
    t = r["title"] or ""
    return bool(r.get("budget") or re.search(r"\bappropriations?\b", t, re.I) and re.search(r"fiscal year|provide for$", t, re.I))


def funding(r):
    """The title says it provides money for one purpose (not a change to a fund's rules)."""
    return bool(FUND.match(r["title"] or "")) and not is_budget(r)


def budget(recs):
    out = {}
    for r in recs:
        t = r["title"] or ""
        m = FY.search(t)
        if not m or re.search(r"supplemental", t, re.I) or not re.search(r"appropriation", t, re.I):
            continue
        y = m.group(1)
        f = out.setdefault(y, {})
        for k, i in (("S", 1), ("H", 2)):
            ds = [d for d in _days(r, i) if d[:4] == y]
            if ds:
                f[k] = min(f.get(k, "9999"), ds[0])
        conf = sorted({d for v in r["vers"] for d, x in v["actions"] if re.search(r"conference (?:report )?adopted", x or "", re.I) and d[:4] == y})
        if conf and r["stage"] >= 3:
            f["final"] = min(f.get("final", "9999"), conf[0])
    return out


def referrals(r):
    """The houses whose Appropriations Committee the bill was sent to (its own house until it passes there)."""
    h, got = r["nums"][0][0], set()
    for v in r["vers"]:
        for _, t in v["actions"]:
            if t in ("REFERRED TO APPROPRIATIONS", "REASSIGNED TO COMMITTEE ON APPROPRIATIONS"):
                got.add(h)
            if t in ("PASSED HOUSE", "PASSED SENATE") and t[7] == h:
                h = "S" if h == "H" else "H"
    return got


def measure(past):
    sent, fund, years = {"H": [0, 0], "S": [0, 0]}, [0, 0], []
    for s, recs in sorted((past or {}).items()):
        years += [s, s + 1]
        for r in recs:
            if is_budget(r):
                continue
            if funding(r):
                fund[0] += 1
                fund[1] += r["stage"] == 5
            for h in referrals(r):
                sent[h][0] += 1
                sent[h][1] += r["stage"] == 5
    return {"sent": sent, "fund": fund, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        for y, f in budget(rs).items():
            days.setdefault(y, {}).update(f)
    for y, f in budget(recs).items():
        days.setdefault(y, {}).update(f)
    bills = {str(i): {"fu": 1} for i, r in enumerate(recs) if funding(r) and r["stage"] <= 2}
    return {"budget": days, "bills": bills, "route": measure(past)}

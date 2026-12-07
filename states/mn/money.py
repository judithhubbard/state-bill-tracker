"""Minnesota's money line and funding asks (2026-12-05, notes/todo.md item 19(a); tracker.html's moneyAhead() through
STATE.moneyLine, and fundStep(); states/mn/NOTES.md "The money step").

The rules and the calendar (read 2026-12-05): Minn. Stat. 16A.11, subd. 1: the governor's budget ("the budget message and
detailed operating budget") is due "by the fourth Tuesday in January" of each odd-numbered year, or "by the third Tuesday
in February" in a year after the election of a governor "who had not been governor the previous year" (2027: February 16);
the governor's capital budget recommendations by January 15 of each even-numbered year. House Research's "Making Laws:
Making the Budget" (house.mn.gov/hrd/pubs/ML9_Budget.pdf): the budget runs two years from July 1 of the odd year and must be
enacted by June 30 (the constitution); MMB's forecasts come in late November and late February; the fiscal committees
(each area's finance committee in the House, the Senate's committees for each area, Taxes, Capital Investment) hold
hearings, and "usually set them [bills] aside for later consideration and possible inclusion in the committee's omnibus
budget bill"; each house sets its total and each committee's "target" in mid-to-late March, after the February forecast;
the committees write their omnibus bills by the third committee deadline (April); in the House, budget bills go to Ways and
Means, in the Senate to Finance; a conference committee settles each omnibus bill, usually in May; the bonding bill needs
three-fifths of each house; the governor may veto items of appropriation. In even years the governor proposes a
supplemental budget after the February forecast (March 18, 2024; March 17, 2026, MMB) and the capital budget (bonding)
in January.

What the records show: Minnesota's bill titles (the Revisor's) end "and money appropriated" when the bill itself
appropriates, and "bonds issued" when it asks for state bonds (nearly all building projects for one place). Of such bills
(the budget bills aside), how many became law on their own and how many are known to have become law inside an omnibus bill
(build_data.py's part_of(), from House Research's and the Senate's summaries: an undercount): 2023-24, money appropriated
1,268 bills, 17 laws on their own, 10 more inside an omnibus law; bonds issued 591, 1 law on its own. 2025-26 (read
2026-12-05): 1,025, 10 and 5; 445, 1. The budget's days from the omnibus budget bills ("... finance bill", "... supplemental
budget bill", "... finance and policy bill"): the middle of each house's first passages of them that year (the day it had
passed most of its omnibus bills; the special sessions' bills aside), and the last final passage (2025: the First Special
Session, June 9): 2023 House April 20, Senate April 19, final May 22; 2024 May 1, May 6, May 19; 2025 April 29, April 30,
June 9; 2026 May 4, May 11, May 17.

money_facts() -> {"budget": {year: {"S", "H", "final"}}, "bills": {index: {"t": "app" | "bond"}}, "route": {"app": [bills,
laws], "bond": [bills, laws], "years": [first, last]}}.
"""
import re

APP = re.compile(r"money appropriated|appropriating money", re.I)
BOND = re.compile(r"\bbonds? issued\b", re.I)
OMNI = re.compile(r"\b(?:finance|budget) bill\b|finance and policy bill|policy and finance bill", re.I)


def kind(r):
    if r.get("budget"):
        return None
    t = r["title"] or ""
    return "bond" if BOND.search(t) else "app" if APP.search(t) else None


def _days(s):
    return [d for d in (s or "").split(";") if d]


def budget(recs):
    """Each year's {"S", "H": the day each house had passed most of its omnibus budget bills (the middle one of their first
    passages; the special sessions' bills aside), "final": the last day one passed both houses in its final form}."""
    first, out = {}, {}
    for r in recs:
        if not (r.get("budget") and OMNI.search(r["title"] or "")):
            continue
        s, h = _days(r["keyDates"][1]), _days(r["keyDates"][2])
        special = any(re.match(r"^[HS]F[S-Z]\d", n) for n in r["nums"])
        for k, ds in (("S", s), ("H", h)):
            if ds and not special:
                first.setdefault((ds[0][:4], k), []).append(ds[0])
        if s and h and r["stage"] >= 3:
            y = max(s[-1], h[-1])
            f = out.setdefault(y[:4], {})
            f["final"] = max(f.get("final", ""), y)
    for (y, k), ds in first.items():
        ds.sort()
        out.setdefault(y, {})[k] = ds[(len(ds) - 1) // 2]
    return out


def measure(past):
    out, years = {"app": [0, 0], "bond": [0, 0]}, []
    for s, recs in sorted((past or {}).items()):
        years += [s, s + 1]
        for r in recs:
            k = kind(r)
            if k:
                out[k][0] += 1
                out[k][1] += r["stage"] == 5
    return {**out, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    bills = {str(i): {"t": kind(r)} for i, r in enumerate(recs) if kind(r)}
    return {"budget": days, "bills": bills, "route": measure(past)}

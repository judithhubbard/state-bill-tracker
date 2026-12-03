"""Georgia's money line and funding asks (2026-12-03, notes/todo.md item 19(a); tracker.html's moneyAhead() and fundStep();
states/ga/NOTES.md "The money step").

The rules (the Official Code of Georgia, read 2026-12-03 in FindLaw's copy, current as of 2024; the Office of Planning and
Budget's pages): the governor, through the Office of Planning and Budget, submits the budget report "within five days after"
the General Assembly organizes (O.C.G.A. § 45-12-74; Const. Art. III, Sec. IX, Para. II), with two bills: the amended budget
for the fiscal year under way and the general budget for the next one (July 1 to June 30). Both start in the House: the
House Appropriations Committee reports them, the House passes them, then the Senate, and a conference committee settles
each. In the records, the House and Senate Appropriations Committees take little but the budget bills (2023-24: 21
referrals, 12 of them budget bills, the rest mostly constitutional amendments): bills with a cost go through the policy
committees, so a referral says nothing here.

Two documents do: a retirement bill with a cost gets an actuarial investigation from the state auditor, due November 1 of
the year it's requested and printed with the bill (§ 47-20-36), and it takes effect only if it's "concurrently funded": for
a system the state pays into, the first year's appropriations must include the amount the investigation found (§ 47-20-50;
otherwise it is "null, void, and of no force and effect"); and a bill with a significant effect on state revenue or spending
gets a fiscal note from the state auditor and the Office of Planning and Budget (§ 28-5-42). Both are among a bill's
documents on legis.ga.gov (convert.py's `fiscal`).

What the records show: bills with an actuarial investigation: 2023-24 10, 5 became law (2025-26: 12, 5); bills with a
fiscal note (mostly tax bills): 16, 7 (2025-26: 27, 13). Too few for a rate on the page (40 or more), so the line says the
rule, not a share.

The general budget's days (its history): 2023 House March 9, Senate March 23, conference report adopted March 29; 2024
March 7, March 26, March 28; 2025 March 11, March 28, April 4; 2026 March 10, March 27, April 2; introduced (the
governor's budget report) January 12, 2023; January 11, 2024; January 16, 2025; January 15, 2026. In the records, the
Appropriations Committees took 21 referrals in 2023-24: 12 budget bills, 9 others (constitutional amendments about
appropriations and a few bills).

money_facts() -> {"budget": {year: {"gov", "H", "S", "final"}}, "bills": {index: {"act": 1, "n": fiscal note link}} (not
"a": Virginia's amendments; nor "d", "e", "p": New York's, read by tracker.html outside moneyAhead()), "route": {"act":
[bills, laws], "note": [bills, laws], "approps": [referrals, of them budget bills], "years"}}.
"""
import re

from states.money_common import budget_days

GENERAL = re.compile(r"^General appropriations;", re.I)


def budget(recs):
    """Each year's general budget: its introduction (the governor's budget report), each house's first passage, and the
    day both houses had adopted the conference report ("CONCURRED" twice; the passage lists don't hold it)."""
    out = budget_days(recs, lambda r: bool(GENERAL.match(r["title"] or "")), "H")
    for r in recs:
        if GENERAL.match(r["title"] or "") and r.get("first"):
            f = out.setdefault(r["first"][:4], {})
            f["gov"] = min(f.get("gov", "9999"), r["first"])
            conc = sorted(d for v in r["vers"] for d, t in v["actions"] if t == "CONCURRED" and d)
            if r["stage"] >= 3 and len(conc) >= 2:
                f["final"] = conc[-1]
    return out


def measure(past):
    act, note, ap, years = [0, 0], [0, 0], [0, 0], []
    for s, recs in sorted((past or {}).items()):
        years += [s, s + 1]
        for r in recs:
            f = r.get("fiscal") or {}
            if f.get("act"):
                act[0] += 1
                act[1] += r["stage"] == 5
            if f.get("note"):
                note[0] += 1
                note[1] += r["stage"] == 5
            if any(c.endswith(" · Appropriations") for c in r["comms"]):
                ap[0] += 1
                ap[1] += bool(r.get("budget"))
    return {"act": act, "note": note, "approps": ap, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    bills = {}
    for i, r in enumerate(recs):
        f = r.get("fiscal") or {}
        if r["stage"] <= 2 and f:
            bills[str(i)] = {**({"act": 1} if f.get("act") else {}), **({"n": f["note"]} if f.get("note") else {})}
    return {"budget": days, "bills": bills, "route": measure(past)}

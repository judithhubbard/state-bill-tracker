"""Florida's early money line and funding asks (2026-12-02, the owner; tracker.html's moneyAhead() and fundStep(), behind
?money=b). A bill's filing-day references name every committee it goes to, the money ones included (the Senate's
Appropriations subcommittees and Fiscal Policy, the House's Budget subcommittees: convert.py's is_money_comm(),
rec["moneyRef"]): not a prediction but the route. Measured on the finished sessions: of bills whose references named one
behind a policy committee and that got out of that first committee, 2024: 307 of 360 reached it, 2025: 230 of 287.

money_facts() -> {"budget": {year: {"S", "H", "final"}} (the General Appropriations Act's passages: each house passes its
own, then the conference's), "bills": {index: {"r": moneyRef}}, "route": {"named": [got out, reached], "years"}}.
"""
from states import money_common as M


def money_facts(recs, session, past=None):
    gaa = lambda r: (r["title"] or "").strip() == "General Appropriations Act"
    return {"budget": M.budget_days(recs, gaa, "H"), "bills": M.ref_bills(recs), "route": M.referral_rate(past)}

"""Hawaii's early money line and funding asks (2026-12-02, the owner; tracker.html's moneyAhead() and fundStep(), behind
?money=b). The referral at introduction lists every committee in order, House Finance (FIN) and Senate Ways and Means
(WAM) among them ("Referred to HLT, CPC, FIN."): convert.py's rec["moneyRef"]. Measured on the finished sessions: of
bills whose referral named it behind a policy committee and that got out of that first committee, 2023: 1,714 of 1,831,
2024: 1,661 of 1,780, 2025: 1,588 of 1,729 reached it (reported, deferred or still in it).

money_facts() -> {"budget": {year: {"H", "S", "final"}} (the state budget bill's passages: the House passes it first,
the Senate amends it, then the conference), "bills": {index: {"r": moneyRef}}, "route": {"named": [got out, reached],
"years"}}.
"""
import re

from states import money_common as M

BUDGET = re.compile(r"^(?:Adjusts and requests appropriations for fiscal biennium|Appropriates funds for the operating and "
                    r"capital improvement budget of the Executive Branch)", re.I)


def money_facts(recs, session, past=None):
    pick = lambda r: bool(BUDGET.search(r["title"] or "")) and r["nums"][0].startswith("HB")
    return {"budget": M.budget_days(recs, pick, "H"), "bills": M.ref_bills(recs), "route": M.referral_rate(past)}

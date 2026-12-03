"""Utah's money line and funding asks (2026-12-02, the owner's order for the January-March sessions; tracker.html's
moneyAhead() and fundStep(); states/ut/NOTES.md "The money step").

A "fiscal note bill" is one whose fiscal note (the Office of the Legislative Fiscal Analyst's, Joint Rule JR4-2-403) shows
a cost of $20,000 or more to the General Fund, the Income Tax Fund or the Uniform School Fund. Once it has passed its own
house, the other house holds it: the House sends a Senate fiscal note bill to its Rules Committee before third reading,
the Senate tables a House one on third reading; before adjourning on the 43rd day each legislator ranks the fiscal note
bills "according to the process established by leadership", and by noon on the 44th day the Legislature must pass or
defeat each one (JR4-4-101, as amended by 2nd Sub. H.J.R. 6, 2025; le.utah.gov/xcode/TitleJR4/JR4.html). The Executive
Appropriations Committee completes the final budget decisions by the last Friday before the 45th day (JR3-2-402), and an
"Appropriations Adjustments" bill "provides funds for the bills with fiscal impact passed" (H.B. 3 of 2026). Convert.py's
rec["fiscalHold"] is the house and day a bill was held (codes HRETRULFIS and SON3TBL).

The record shows the hold only, not the fiscal note's amount (the notes aren't downloaded), so a bill gets the line once
it's held. Measured here on the finished sessions: "held": [bills held, of which became law] (2025: 87 and 76; 2026: 106
and 91 when first measured).

money_facts() -> {"budget": {}, "bills": {index: {"h": [house, day]}}, "route": {"held", "years"}}.
"""


def _passes(r):
    return [d for i in (1, 2) for d in (r["keyDates"][i] or "").split(";") if d]


def measure(past):
    """"held": [bills held, became law, of those laws passed in the session's last 3 days (from the last day any bill
    passed a house)]."""
    held, years = [0, 0, 0], []
    for s, recs in sorted((past or {}).items()):
        n = [r for r in recs if r.get("fiscalHold")]
        if not n:
            continue
        last3 = sorted({d for r in recs for d in _passes(r)})[-3:]
        years.append(s)
        held[0] += len(n)
        for r in n:
            if r["stage"] == 5:
                held[1] += 1
                held[2] += max(_passes(r) or [""]) >= last3[0]
    return {"held": held, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    bills = {str(i): {"h": r["fiscalHold"]} for i, r in enumerate(recs) if r.get("fiscalHold")}
    return {"budget": {}, "bills": bills, "route": measure(past)}

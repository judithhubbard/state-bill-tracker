"""Nebraska's early money line and funding asks (2026-12-02, the owner's order for the January-March sessions;
tracker.html's moneyAhead() and fundStep(); states/ne/NOTES.md "The money step").

A bill that needs money to run a new or changed program gets an "A bill" (LB 13A) carrying the appropriation, prepared
from the fiscal note at the direction of the Appropriations Committee's chair, placed straight on General File, and
"shall accompany the original bill through all stages"; the main bill is held on Final Reading until its A bill reaches
Final Reading, and is voted on first, then the A bill (Rules of the Nebraska Unicameral Legislature, 109th Legislature,
Rule 5, Sec. 7(f) and (g); A bills "may be introduced at any time", Sec. 4(c)(1); nebraskalegislature.gov/FloorDocs/
Current/PDF/Rules/RuleBook.pdf). In a 90-day session, A bills that cost the General Fund money "shall not be read on
Final Reading until the appropriations bills are passed by the Legislature" (Rule 8, Sec. 5); in a 60-day one, not before
the 45th day. The Appropriations Committee puts the budget bills on General File by the 70th day (40th in a 60-day
session) and they're to pass by the 80th (50th) (Rule 8, Sec. 5). The governor presents the budget on or before January
15 of each odd year (Neb. Rev. Stat. 81-125; February 1 in a new governor's first year).

Measured here on the finished Legislatures (each two-year Legislature is one session here: 2023 is the 108th, 2023-24):
- "abill": [bills with an A bill, of which became law] (108th: 106 and 73; 109th: 74 and 60 when first measured);
- "after": [those laws passed in a year whose budget passed, of which on or after the budget's day] (the "mainline"
  budget bill: LB 814 May 18, 2023; LB 261 May 15, 2025).
A law whose A bill didn't pass is counted as a law (6 in the 108th, 16 in the 109th: the money came another way).

money_facts() -> {"budget": {year: {"L": day, "final": day}} (the mainline budget bill's passage), "bills": {index:
{"a": [A bill's number, its stage]}}, "route": {"abill", "after", "years"}}.
"""
import re

# The mainline budget bill ("Appropriate funds for the expenses of Nebraska State Government for the biennium ...", LB 814
# of 2023, LB 261 of 2025; the even year's adjustments, "Provide, change, and eliminate provisions related to
# appropriations for the expenses of Nebraska State Government ...", LB 1071 of 2026).
MAINLINE = re.compile(r"(?:Appropriate funds|appropriations) for the expenses of Nebraska State Government", re.I)


def _days(r):
    return [d for d in (r["keyDates"][2] or "").split(";") if d]


def budget(recs):
    out = {}
    for r in recs:
        if r.get("shell") or not MAINLINE.search(r["title"] or "") or r["stage"] < 3:
            continue
        for d in _days(r)[-1:]:
            y = d[:4]
            out[y] = {"L": min(out.get(y, {}).get("L", "9999"), d)}
            out[y]["final"] = out[y]["L"]
    return out


def pairs(recs):
    """(main record, A record) for each A bill whose main bill is a record."""
    by = {r["nums"][0]: r for r in recs}
    return [(by[r["nums"][0][:-1]], r) for r in recs if re.fullmatch(r"LB\d+A", r["nums"][0]) and r["nums"][0][:-1] in by]


def measure(past):
    abill, after, years = [0, 0], [0, 0], []
    for s, recs in sorted((past or {}).items()):
        b = budget(recs)
        ps = pairs(recs)
        if not ps:
            continue
        years += [s, s + 1]
        for m, a in ps:
            abill[0] += 1
            law = m["stage"] == 5
            abill[1] += law
            d = (_days(m) or [""])[-1]
            if law and d and d[:4] in b:
                after[0] += 1
                after[1] += d >= b[d[:4]]["L"]
    return {"abill": abill, "after": after, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    index = {id(r): i for i, r in enumerate(recs)}
    bills = {str(index[id(m)]): {"a": [a["nums"][0], a["stage"]]} for m, a in pairs(recs)}
    return {"budget": budget(recs), "bills": bills, "route": measure(past)}

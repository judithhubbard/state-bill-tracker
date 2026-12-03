"""Illinois's money line and funding asks (2026-12-03, notes/todo.md item 19(a); tracker.html's moneyAhead() and fundStep();
states/il/NOTES.md "The money step").

The rules (read 2026-12-03; ilga.gov bars robots, so the texts were read in FindLaw's copies): the governor submits the
budget "the third Wednesday in February of each year" (15 ILCS 20/50-5(a); the years it names run out in 2022); "A bill
passed after May 31 shall not become effective prior to June 1 of the next calendar year unless the General Assembly by the
vote of three-fifths of the members elected to each house provides for an earlier effective date" (Ill. Const. art. IV,
sec. 10), so the budget is passed by May 31 by a simple majority, or later by three-fifths. The fiscal year starts July 1.
The Fiscal Note Act (25 ILCS 50/1): a bill that affects state funds or revenues, or local governments' and school
districts' spending or revenue, needs a note with "a reliable estimate" of the change before second reading in its first
house; members request one ("Fiscal Note Requested by Rep. ..."; withdrawn, filed, or ruled inapplicable).

What the records show (the finished General Assemblies, 2021-22 and 2023-24; budget bills and shells left out):
- Appropriation bills, whose short title starts with "$" (the General Assembly's mark for them, "$DCEO-GRANTS"): 917, of
  which 6 became law, most of those the budget vehicles themselves (2023-24's "$DOR", SB 251, was the FY25 budget). The
  money they ask for is decided in the budget bills.
- Bills sent to an appropriations committee (the House has several, "Appropriations-Health & Human Services"; the Senate,
  Appropriations and its "Appropriations- Education" and others): House 621 sent, 45 laws; Senate 422, 18.
- Bills with a fiscal note requested: 113, 40 laws (59 notes filed).
The budget's last day each year: the latest day from April to June a "$" bill passed both houses (its last house's
vote, in a year its history says "Passed Both Houses" in those months):
May 31, 2021; April 9, 2022; May 27, 2023; May 29, 2024; May 31, 2025; June 1, 2026 (HB 111, "$FY 2027 Budget").

money_facts() -> {"budget": {year: {"final"}}, "bills": {index: {"ap": 1 (an appropriation bill), "f": [requested, filed]
(a fiscal note)}}, "route": {"own": [sent, laws], "comm": {house: [sent, laws]}, "fn": [requested, laws], "years"}}.
"""
import re

AP = re.compile(r"^Appropriations")
REQ = re.compile(r"^Fiscal Note Requested by ")
FILED = re.compile(r"^Fiscal Note Filed$")
GONE = re.compile(r"^Fiscal Note Requested - Withdrawn|^Fiscal Note Request is Inapplicable|^Note / Motion Filed - Note Act Does Not Apply")


def _acts(r):
    return sorted((d, t) for v in r["vers"] for d, t in v["actions"] if d)


def is_dollar(r):
    return (r["title"] or "").startswith("$") and not r.get("shell")


def budget(recs):
    out = {}
    for r in recs:
        if not is_dollar(r) or r["stage"] < 3:
            continue
        # (The day of the last house's vote, the later of the passage lists' last days: "Passed Both Houses" can be days
        # later, when a motion to reconsider is withdrawn: SB 251, passed May 29, 2024, "Passed Both Houses" June 3.)
        last = max([d for i in (1, 2) for d in (r["keyDates"][i] or "").split(";") if d] or [""])
        for d, t in _acts(r):
            if t == "Passed Both Houses" and "04-01" <= d[5:] <= "06-30" and last[:4] == d[:4]:
                f = out.setdefault(d[:4], {})
                f["final"] = max(f.get("final", ""), last)
    return out


def fiscal_note(r):
    """[the latest request's day, the day a note was filed after it or ""], or None when there's none, or it was withdrawn or
    ruled inapplicable since."""
    req = filed = None
    for d, t in _acts(r):
        if REQ.match(t):
            req, filed = d, None
        elif req and FILED.match(t):
            filed = d
        elif req and GONE.match(t):
            req = filed = None
    return [req, filed or ""] if req else None


def measure(past):
    own, comm, fn, years = [0, 0], {"H": [0, 0], "S": [0, 0]}, [0, 0], []
    for s, recs in sorted((past or {}).items()):
        years += [s, s + 1]
        for r in recs:
            if r.get("budget") or r.get("shell"):
                continue
            law = r["stage"] == 5
            if is_dollar(r):
                own[0] += 1
                own[1] += law
            for h in {c.split(" · ")[0] for c in r["comms"] if AP.match(c.split(" · ", 1)[1])}:
                comm[h][0] += 1
                comm[h][1] += law
            if any(REQ.match(t) for _, t in _acts(r)):
                fn[0] += 1
                fn[1] += law
    return {"own": own, "comm": comm, "fn": fn, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    for y, f in budget(recs).items():
        days.setdefault(y, {}).update(f)
    bills = {}
    for i, r in enumerate(recs):
        if r["stage"] > 2 or r.get("budget"):
            continue
        e = {**({"ap": 1} if is_dollar(r) else {}), **({"f": f} if (f := fiscal_note(r)) else {})}
        if e:
            bills[str(i)] = e
    return {"budget": days, "bills": bills, "route": measure(past)}

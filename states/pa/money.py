"""Pennsylvania's money line and funding asks (2026-12-03, notes/todo.md item 19(a); tracker.html's moneyAhead() and
fundStep(); states/pa/NOTES.md "The money step").

The rules, read 2026-12-03 on palegis.us: House Rule 19(a) (House Resolution 1 of 2025): "No bill, except a General
Appropriation bill ..., which may require an expenditure of Commonwealth funds or funds of any political subdivision or
which may entail a loss of revenues ... shall be given third consideration reading on the calendar until it has first been
referred to the Appropriations Committee for a fiscal note" (the Rules Committee may waive it by a three-quarters vote), and
the committee "shall be limited in its consideration of any such bill which has received second consideration to the fiscal
aspects of the bill". Senate Rule 12(p)(1)(ii) (Senate Resolution 3 of 2025): no such bill "shall be given third
consideration on the Calendar until it has been referred to the Appropriations Committee and a fiscal note attached
thereto"; (iv): bills "appropriating money for charitable or benevolent purposes" aren't considered finally until the
general appropriation bill has been reported from committee. The governor submits the budget "not later than the first
full week in February", or the first full week in March when a governor has been elected for a first term (71 P.S. § 233,
Administrative Code § 613; the addresses: March 7, 2023, February 6, 2024, February 4, 2025, February 3, 2026: each the
Tuesday of that week). The fiscal year starts July 1.

What the records show (finished sessions): bills a policy committee reported and that were then sent to Appropriations in
that house (re-referred, "REFERRED TO APPROPRIATIONS" after "REPORTED"), and how many then passed that house: 2023-24 House
545 sent, 516 passed (and every House bill that passed went through Appropriations first); Senate 404 sent, 314 passed (50
passed without it). So in Pennsylvania the step is a fiscal note, not a sign of cost: nearly every bill goes. A bill whose
official title says it makes an appropriation of its own ("...; and making an appropriation") is the one the funding asks
are for (2023-24: 23 such bills, none became law; the budget bills left out).

The General Appropriation bill ("To provide appropriations from the General Fund for the expenses of the Executive,
Legislative and Judicial Departments"): each year's first House and Senate passage of one, and the day the enacted one was
presented to the governor (keyDates[4]; the concurrence isn't in the passage lists): 2023 House June 5, Senate June 30,
final August 3; 2024 June 25 (S), July 11; 2025 August 12 (S), October 8 (H), November 12; 2026 April 14 (H), July 12.

money_facts() -> {"budget": {year: {"H", "S", "final"}}, "bills": {index: {"o": 1}}, "route": {"sent": {house: [sent,
passed that house]}, "own": [bills making an appropriation, laws], "years": [first, last]}}.
"""
import re

GA = re.compile(r"^To provide appropriations from the General Fund for the expenses of the Executive, Legislative and Judicial", re.I)
# The annual budget bills besides the general one (special funds, the capital budget, State-related universities, supplements):
# not bills asking for money of their own.
BUDGETS = re.compile(r"^(?:To provide appropriations|Making (?:an )?appropriations?|Providing for the capital budget|Providing for funding for|A Supplement to|General Appropriation Act)", re.I)
OWN = re.compile(r"\bmaking (?:an )?appropriations?\b|\bappropriating\b", re.I)


def _days(r, i):
    return [d for d in (r["keyDates"][i] or "").split(";") if d]


def official(r):
    """The official title (the summary where the title is the co-sponsorship memo's)."""
    return r.get("summary") or r["title"] or ""


def makes_own(r):
    """The official title says the bill makes an appropriation itself (not inside a quoted title of the act it amends: HB 336
    of 2025's "... and making an appropriation therefor," is the 1907 flag act's)."""
    t = official(r)
    bare = re.sub(r"[\"“][^\"”]*[\"”]", "", t)
    return bool(OWN.search(bare)) and not BUDGETS.match(t) and not BUDGETS.match(r["title"] or "")


def budget(recs):
    out = {}
    for r in recs:
        if not (GA.match(r["title"] or "") or GA.match(official(r))):
            continue
        for k, i in (("S", 1), ("H", 2)):
            for d in _days(r, i):
                f = out.setdefault(d[:4], {})
                f[k] = min(f.get(k, "9999"), d)
        fin = _days(r, 4)
        if r["stage"] >= 4 and fin:
            f = out.setdefault(fin[0][:4], {})
            f["final"] = min(f.get("final", "9999"), fin[0])
    return out


def segments(r):
    """[(house, actions)]: a bill's actions split at the "In the Senate" / "In the House" lines."""
    out = []
    for v in r["vers"]:
        h, cur = v["p"][0], []
        for d, t in v["actions"]:
            m = re.match(r"In the (Senate|House) \[", t or "")
            if m and not d:
                if cur:
                    out.append((h, cur))
                h, cur = ("S" if m.group(1) == "Senate" else "H"), []
                continue
            cur.append((d, t))
        if cur:
            out.append((h, cur))
    return out


def measure(past):
    sent, own, years = {"H": [0, 0], "S": [0, 0]}, [0, 0], []
    for s, recs in sorted((past or {}).items()):
        n = 0
        for r in recs:
            if r.get("budget") and BUDGETS.match(official(r)):
                continue
            if makes_own(r):
                own[0] += 1
                own[1] += r["stage"] == 5
            for h, acts in segments(r):
                refs = [i for i, (d, t) in enumerate(acts) if (t or "").startswith("REFERRED TO ")]
                # (Re-referred after a policy committee reported it: the fiscal note step, not a first referral.)
                if not refs or acts[refs[0]][1] == "REFERRED TO APPROPRIATIONS":
                    continue
                ap = next((i for i in refs[1:] if acts[i][1] == "REFERRED TO APPROPRIATIONS"), None)
                if ap is None:
                    continue
                n += 1
                sent[h][0] += 1
                sent[h][1] += any((t or "").startswith("PASSED") for d, t in acts[ap + 1:])
        if n:
            years += [s, s + 1]
    return {"sent": sent, "own": own, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    for y, f in budget(recs).items():
        days.setdefault(y, {}).update(f)
    bills = {str(i): {"o": 1} for i, r in enumerate(recs) if makes_own(r) and r["stage"] <= 2}
    return {"budget": days, "bills": bills, "route": measure(past)}

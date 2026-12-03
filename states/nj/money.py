"""New Jersey's money line and funding asks (2026-12-03, notes/todo.md item 19(a); tracker.html's moneyAhead() and
fundStep(); states/nj/NOTES.md "The money step").

The rules, read 2026-12-03 (the 2026-27 rules, adopted January 13, 2026, pub.njleg.gov/publications/pdf/SenRules.pdf and
AsmRules.pdf): Senate Rule 12:11: "Any bill which appropriates or involves an actual or potential appropriation or increased
expenditure of $100,000 or more of State or other public funds, shall upon being reported by committee be referred to the
Budget and Appropriations Committee for further fiscal study, evaluation and report." General Assembly Rule 10:18a: the same
bills, "upon being reported by the committee and prior to second reading", go to the Appropriations Committee, one of its
subcommittees or the Budget Committee (unless no fiscal note or estimate reached the Speaker and the bill has no express
appropriation of $100,000 or more). The governor's budget message comes "on or before the fourth Tuesday in February"
(N.J.S.A. 52:27B-20; a new governor's first one later by law: March 10, 2026). All the year's money goes in "one general
appropriation law", and no law appropriating money may push the year's appropriations past the revenue the governor
certifies (N.J. Const. art. VIII, sec. II, para. 2). The fiscal year starts July 1; the Appropriations Act passed both houses
June 30, 2023, June 28, 2024, June 30, 2025 and June 30, 2026, each the day the governor signed it.

What the records show (each version's own history, the last two finished sessions; the budget bills aside): versions sent
to a money committee after another committee reported them (the second reference), and first to one; how many became law,
and how many of those laws passed both houses in June, the budget's month. Counted in money_facts()'s route.

money_facts() -> {"budget": {year: {"S", "A", "final"}}, "bills": {index: {"nj": [[house, committee, "2nd"|"first"]]}},
"route": {"A"|"S": {"2nd": [versions, laws, laws passed in June], "first": [...]}, "years": [first, last]}}.
"""
import re

MAIN = re.compile(r"^Appropriates \$[\d,]+ in State funds and \$[\d,]+ in federal funds for the State (?:budget for )?fiscal year", re.I)
MONEY = {"BUDGET AND APPROPRIATIONS": "S", "APPROPRIATIONS": "A", "BUDGET": "A"}
REF = re.compile(r"^(?:REPORTED )?(?:REFERRED|COMMITTED|RECOMMITTED) TO (.+)$")


def _days(r, i):
    return [d for d in (r["keyDates"][i] or "").split(";") if d]


def is_budget(r):
    return bool(r.get("budget") or MAIN.match(r["title"] or "") or re.search(r"\b(?:FY ?\d{4}|Fiscal Year \d{4})\b.*\bappropriations? act\b|appropriations act\b", r["title"] or "", re.I))


def budget(recs):
    out = {}
    for r in recs:
        if not MAIN.match(r["title"] or "") or r["stage"] < 3:
            continue
        s, a = _days(r, 1), _days(r, 2)
        if s and a:
            fin = max(s[-1], a[-1])
            f = out.setdefault(fin[:4], {})
            f["S"], f["A"] = s[0], a[0]
            f["final"] = fin
    return out


def money_refs(v):
    """The version's referrals to its house's money committee: [(committee, "2nd"|"first", index)]."""
    h, out, prev = v["p"][0], [], None
    for i, (d, t) in enumerate(v["actions"]):
        m = REF.match(t or "")
        if not m:
            continue
        c = m.group(1)
        if MONEY.get(c) == h:
            out.append((c, "2nd" if prev and MONEY.get(prev) != h else "first", i))
        prev = c
    return out


def measure(past):
    route, years = {"A": {"2nd": [0, 0, 0], "first": [0, 0, 0]}, "S": {"2nd": [0, 0, 0], "first": [0, 0, 0]}}, []
    for s in sorted(past or {})[-2:]:
        years += [s, s + 1]
        for r in past[s]:
            if is_budget(r):
                continue
            fin = (r["keyDates"][4] or "")
            for v in r["vers"]:
                refs = money_refs(v)
                if not refs:
                    continue
                x = route[v["p"][0]][refs[0][1]]
                x[0] += 1
                if r["stage"] == 5:
                    x[1] += 1
                    x[2] += fin[5:7] == "06"
    return {**route, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    bills = {}
    for i, r in enumerate(recs):
        if is_budget(r) or r["stage"] > 2:
            continue
        now = []
        for v in r["vers"]:
            refs = money_refs(v)
            # (Still there: nothing reported or passed after its last referral there.)
            if refs and not any(re.match(r"REPORTED|PASSED|ADVANCED|REFERRED|COMMITTED", t or "") for d, t in v["actions"][refs[-1][2] + 1:]):
                now.append([v["p"][0], refs[-1][0], refs[-1][1]])
        if now:
            bills[str(i)] = {"nj": now}
    return {"budget": days, "bills": bills, "route": measure(past)}

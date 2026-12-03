"""Massachusetts's money line and funding asks (2026-12-03, notes/todo.md item 19(a); tracker.html's moneyAhead() and
fundStep(); states/ma/NOTES.md "The money step").

The rules, read 2026-12-03 on malegislature.gov (the 194th General Court's rules): House Rule 33: "Bills involving an
expenditure of public money or grant of public property, or otherwise affecting the state finances, unless the subject
matter has been acted upon by the joint committee on Ways and Means, shall, after their first reading, be referred to the
committee on Ways and Means, for report on their relation to the finances of the Commonwealth"; Senate Rule 27 the same
for the Senate Committee on Ways and Means. The governor files the budget (House 1 or 2) within three weeks after the
General Court convenes, or eight in a new governor's first year (Amendment art. 107; G.L. c. 29, sec. 7H): March 1, 2023;
January 24, 2024; January 22, 2025; January 28, 2026. House Ways and Means reports its budget by the second Wednesday of
May (House Rule 27); the House passed its budget April 26, 2023, April 26, 2024, April 30, 2025, April 29, 2026; the Senate
May 25, 2023, May 23, 2024, May 22, 2025, May 21, 2026; a conference committee's report was enacted July 31, 2023, July 19,
2024, June 30, 2025, July 1, 2026 (interim budgets in between). Before final action on the general appropriation bill no
other appropriation bill may be enacted except on the governor's recommendation (Amendment art. 63, secs. 3-4). The fiscal
year starts July 1. Formal sessions of the second year end July 31 (Joint Rule 12A).

What the records show (finished sessions; the budget bills aside): bills sent to House or Senate Ways and Means (nearly all
after a joint committee reported them favorably), and how many became law: 2023-24 House 811 sent, 20 laws; Senate 727,
32. The budget's days from the general appropriation bill ("Making appropriations for the fiscal year 2026 for the
maintenance of the departments ..."): each house's first passage, the day it was enacted; the governor's from House 1 or
2's first day (its referral, a day after the filing).

money_facts() -> {"budget": {year: {"gov", "H", "S", "final"}}, "bills": {}, "route": {"sent": {house: [sent, laws]},
"years": [first, last]}}.
"""
import re

GAA = re.compile(r"^Making appropriations for the fiscal year (\d{4}) for the maintenance of the departments", re.I)
WM = re.compile(r"^REFERRED TO (HOUSE|SENATE) WAYS AND MEANS$")


def budget(recs):
    out = {}
    for r in recs:
        m = GAA.match(r["title"] or "")
        if not m:
            continue
        y = str(int(m.group(1)) - 1)
        f = out.setdefault(y, {})
        # (House 1 or 2, the governor's bill, filed a day before its first day here.)
        if any(n in ("H1", "H2") for n in r["nums"]) and r.get("first", "")[:4] == y:
            f["gov"] = min(f.get("gov", "9999"), r["first"])
        acts = sorted((d, t) for v in r["vers"] for d, t in v["actions"] if d[:4] == y)
        for k, t0 in (("H", "PASSED HOUSE"), ("S", "PASSED SENATE")):
            ds = [d for d, t in acts if t == t0]
            if ds:
                f[k] = min(f.get(k, "9999"), ds[0])
        enacted = [d for d, t in acts if t == "ENACTED"]
        if enacted and r["stage"] >= 3:
            f["final"] = min(f.get("final", "9999"), enacted[0])
    return out


def measure(past):
    sent, years = {"H": [0, 0], "S": [0, 0]}, []
    for s, recs in sorted((past or {}).items()):
        years += [s, s + 1]
        for r in recs:
            if r.get("budget"):
                continue
            hs = {WM.match(t).group(1)[0] for v in r["vers"] for d, t in v["actions"] if WM.match(t or "")}
            for h in hs:
                sent[h][0] += 1
                sent[h][1] += r["stage"] == 5
    return {"sent": sent, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        for y, f in budget(rs).items():
            days.setdefault(y, {}).update(f)
    for y, f in budget(recs).items():
        days.setdefault(y, {}).update(f)
    return {"budget": days, "bills": {}, "route": measure(past)}

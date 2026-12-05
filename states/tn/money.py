"""Tennessee's money line and funding asks (2026-12-05, notes/todo.md item 19(a); tracker.html's moneyAhead() through
STATE.moneyLine, and fundStep(); states/tn/NOTES.md "The money step").

The rules: capitol.tn.gov and wapp.capitol.tn.gov (the rules, the Fiscal Review Committee, the committee pages) bar every
robot but named search engines, and sos.tn.gov turns automated requests away, so the rules weren't read there; what follows
is what the bills' own histories show (LegiScan's copies of the General Assembly's histories). Bills that would cost the
state money or change its revenue go, after their policy committee, to the Finance, Ways and Means Committee of each house
("REFERRED TO FINANCE, WAYS AND MEANS"); in the House first to its Finance, Ways and Means Subcommittee ("Assigned to s/c
Finance, Ways, and Means Subcommittee"). The House subcommittee (and now and then the Senate committee: "Action deferred in
Senate Finance, Ways, and Means Committee / Behind Budget") sets a bill with a cost aside until the budget is settled:
"Placed behind the budget". The budget is one bill a year, the general appropriations bill ("Makes appropriations for the
fiscal years beginning July 1, 2025, and July 1, 2026": HB 1545 of 2023, HB 2973 of 2024, HB 1409 of 2025, HB 2631 of 2026),
filed for the governor a week or two after the State of the State address (February 13, 2023; February 8, 2024; February
14, 2025; February 9, 2026), and passed by both houses in the session's last week (House April 19 and Senate April 20, 2023;
both April 18, 2024; both April 16, 2025; both April 16, 2026). The subcommittee then meets once more ("Final Calendar") for
the bills behind the budget: those it approves move on in the last days; the rest are taken off notice.

What the records show (the 113th General Assembly, 2023-24; one record holds a bill's House and Senate numbers): bills placed
behind the budget, 272; 130 became law, 121 of them in the session's last days, on or after the day the budget passed both
houses. Versions sent to Finance, Ways and Means: House 573 (340 became law), Senate 402 (186). (The 114th, 2025-26: behind
the budget 317, 160 laws, 152 on or after the budget's day; House 594 / 344, Senate 428 / 196.) The `budget` flag of the shared LegiScan converter marks bills
whose title mentions a budget, not the appropriations bill: the appropriations bill is found by its title (APPROP).

money_facts() -> {"budget": {year: {"gov", "H", "S", "final"}}, "bills": {record index: {"bb": [house, day, still]}},
"route": {"bb": [placed, laws, laws after the budget], "sent": {house: [versions, laws]}, "years": [first, last]}}.
"""
import re

APPROP = re.compile(r"^Makes appropriations for the fiscal years beginning July 1, \d{4}, and July 1, (\d{4})", re.I)
BEHIND = re.compile(r"behind the budget|/ Behind Budget", re.I)
SENT = re.compile(r"^(?:REFERRED TO|Re-ref\.) FINANCE, WAYS,? AND MEANS(?: COMMITTEE)?$", re.I)
# (After a placement behind the budget, the subcommittee or committee acted on it again: no longer waiting.)
MOVED = re.compile(r"^(?:Approved by the subcommittee|Taken off notice|Failed|REPORTED|Re-ref|Recalled|Returned to the Clerk|"
                   r"Withdrawn|Recommended for passage|Passed|Subst\.|Senate substituted)", re.I)


def _days(r, i):
    return [d for d in (r["keyDates"][i] or "").split(";") if d]


def budget(recs):
    out = {}
    for r in recs:
        m = APPROP.match(r["title"] or "")
        if not m or not r.get("first"):
            continue
        y = r["first"][:4]
        f = out.setdefault(y, {"gov": r["first"]})
        s, h = [d for d in _days(r, 1) if d[:4] == y], [d for d in _days(r, 2) if d[:4] == y]
        if s:
            f["S"] = s[0]
        if h:
            f["H"] = h[0]
        if s and h and r["stage"] >= 3:
            f["final"] = max(s[-1], h[-1])
    return out


def behind(r):
    """[house, day, still waiting] for the latest placement behind the budget in either house, or None."""
    best = None
    for v in r["vers"]:
        acts = v["actions"]
        for i, (d, t) in enumerate(acts):
            if BEHIND.search(t or "") and (not best or d >= best[1]):
                still = not any(MOVED.match(x or "") for _, x in acts[i + 1:])
                best = [v["p"][0], d, still]
    return best


def measure(past):
    bb, sent, years = [0, 0, 0], {"H": [0, 0], "S": [0, 0]}, []
    for s, recs in sorted((past or {}).items()):
        days = budget(recs)
        years += [s, s + 1]
        for r in recs:
            if APPROP.match(r["title"] or ""):
                continue
            law = r["stage"] == 5
            if behind(r):
                bb[0] += 1
                if law:
                    bb[1] += 1
                    last = max(_days(r, 1) + _days(r, 2) or [""])
                    fin = (days.get(last[:4]) or {}).get("final")
                    bb[2] += bool(fin and last >= fin)
            for v in r["vers"]:
                h = v["p"][0]
                if h in sent and any(SENT.match(t or "") for _, t in v["actions"]):
                    sent[h][0] += 1
                    sent[h][1] += law
    return {"bb": bb, "sent": sent, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    bills = {}
    for i, r in enumerate(recs):
        b = behind(r)
        if b:
            bills[str(i)] = {"bb": b}
    return {"budget": days, "bills": bills, "route": measure(past)}

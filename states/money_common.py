"""Shared by the states' money.py files for the early money line and the funding asks (2026-12-02, the owner approved
building them for New York, Florida, Nevada, Hawaii and Washington together; tracker.html's moneyAhead() and fundStep(),
live since the owner saw the mock, 2026-12-02).

budget_days(recs, pick): each year's budget calendar from the state's main budget bill(s) (pick(rec) says which): {year:
{"S": the day the Senate first passed it that year, "<lower house letter>": the other house's, "final": the day both
had passed it in its last form}}; the governor's proposal ("gov") is the state's own (a profile setting or a document).

referral_rate(past): of the finished sessions' bills whose referral named a money committee behind a policy committee
(rec["moneyRef"], states/fl and states/hi's converters) and that got out of that first committee, how many reached the
money committee: {"named": [bills that got out, reached it], "years": [first, last]}.
"""


def _days(s):
    return [d for d in (s or "").split(";") if d]


def budget_days(recs, pick, lower):
    out = {}
    for r in recs:
        if not pick(r):
            continue
        s, o = _days(r["keyDates"][1]), _days(r["keyDates"][2])
        for y in sorted({d[:4] for d in s + o}):
            f = out.setdefault(y, {})
            sy, oy = [d for d in s if d[:4] == y], [d for d in o if d[:4] == y]
            if sy:
                f["S"] = min(f.get("S", "9999"), sy[0])
            if oy:
                f[lower] = min(f.get(lower, "9999"), oy[0])
            # (Passed both houses in its last form: the later of each house's last passage, once the record is past both.)
            if sy and oy and r["stage"] >= 3:
                f["final"] = max(f.get("final", ""), max(sy[-1], oy[-1]))
    return out


def referral_rate(past):
    left = went = 0
    years = []
    for s, recs in sorted((past or {}).items()):
        n = 0
        for r in recs:
            if not r.get("firstComms"):
                continue
            h0, _, out = r["firstComms"][0]
            for h, c, d, reached, still in r.get("moneyRef") or []:
                if h == h0 and out:
                    left += 1
                    went += bool(reached)
                    n += 1
        if n:
            years.append(s)
    return {"named": [left, went], "years": [years[0], years[-1]]} if years else {}


def ref_bills(recs):
    """{record index: {"r": rec["moneyRef"]}} for the shards."""
    return {str(i): {"r": r["moneyRef"]} for i, r in enumerate(recs) if r.get("moneyRef")}

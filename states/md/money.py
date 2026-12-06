"""Maryland's money line and funding asks (2026-12-05, notes/todo.md item 19(a); tracker.html's moneyAhead() through
STATE.moneyLine, and fundStep(); states/md/NOTES.md "The money step").

The rules (the Maryland Constitution, Art. III, sec. 52, read 2026-12-05 on msa.maryland.gov's Maryland Manual): every
appropriation is in the Budget Bill or a Supplementary Appropriation Bill (52(2)). The governor submits the budget on the
third Wednesday in January, or for a newly elected governor within ten days after the General Assembly convenes (52(3)),
and may amend it before final action with the General Assembly's consent, among other things "to provide funds contingent
on passage of pending legislation" (52(5): the supplemental budgets). For fiscal year 2024 on, the General Assembly may
cut, add or move items for the executive department as long as their total doesn't exceed the governor's (52(6b), ratified
2020); passed by both houses, the Budget Bill is law without the governor (52(6b)). A Supplementary Appropriation Bill must
pay for itself with a tax and can't be finally passed before the Budget Bill (52(8)). If the Budget Bill isn't passed seven
days before the session ends, the governor extends the session for it alone (52(10)). A program whose funding a law
prescribes, enacted before July 1 of the year before, must be funded at that level (52(11), (12)): a "mandated
appropriation".

Which bills cost money: Maryland's committees are by subject (Budget and Taxation also takes every Senate tax bill, House
Appropriations pensions, higher education and state personnel), so a referral there says nothing about cost (2024-25,
bills sent first to House Appropriations: 170, 50 laws; Senate Budget and Taxation 281, 116; the state's bills overall
about 4 in 10 became law). The sign the records do carry is the Department of Legislative Services' synopsis (simText:
the title and synopsis): a clause naming the Governor and the budget bill, either "requiring the Governor to include in the
annual budget bill an appropriation of $50,000 for the Program" (a mandated appropriation), "altering the fiscal years
during which the Governor is required to include ..." (a change to one), or "authorizing the Governor to include ..." (an
allowed one, which the governor may leave out; also "the Governor may include", and "it is the intent of the General
Assembly that the Governor include", which binds no one). Read 2026-12-05 on every such clause of 2025 and 2026 (48 and 39
bills): all sorted right, with three left out on purpose (SB 1034 of 2025, repealing the governor's item veto; HB 865 of
2025, a transfer by budget amendment; SB 764 of 2024, a report to the Governor). Repealing or extending a requirement is
"chg" (HB 882 and HB 1540 of 2026). What
became of them (2024-25, `measure()`): required 65, 20 laws; allowed 30, 21 laws; changed 9, 3. No rate is shown: the
synopsis is the bill's last version's, and a committee may amend a requirement into an allowance before passing it, so
the shares mix the bills' first and last forms.

The budget's days: the Budget Bill ("Budget Bill (Fiscal Year 2026)"), introduced in both houses the day the governor
submits it; one house passes it first (the Senate in even years, the House in odd ones lately), the other second, and both
adopt a conference report. The bill list dates each reading by the house's legislative day, which runs two to three weeks
behind the calendar by March (HB 350 of 2025: passed the House March 26, listed March 11), so the days come from the roll
calls' "Calendar Date" (data/md/votes/<year>/<house>.json, fetch.py's roll_calls()) where they're in, else from KNOWN (read
off the bills' pages on mgaleg.maryland.gov, 2026-12-05), else from the bill list (late by weeks: said in NOTES.md).

money_facts() -> {"budget": {year: {"gov", "S", "H", "final"}}, "bills": {index: {"md": "req" | "chg" | "auth"}}} (measure(past), for the
notes: {"kind": {kind: [bills, laws]}, "years": [first, last]}).
"""
import json, os, re

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "md"))
BUDGET = re.compile(r"^Budget Bill \(Fiscal Year (\d{4})\)")
# The budget's calendar days, from each Budget Bill's page (Calendar Date, not Legislative Date): the governor's
# (first reading), each house's third reading, the conference report adopted by both.
KNOWN = {
    "2024": {"gov": "2024-01-17", "S": "2024-03-14", "H": "2024-03-21", "final": "2024-04-05"},
    "2025": {"gov": "2025-01-15", "H": "2025-03-26", "S": "2025-04-01", "final": "2025-04-07"},
    "2026": {"gov": "2026-01-21", "S": "2026-03-18", "H": "2026-03-26", "final": "2026-03-30"},
}
# A clause of the synopsis naming the Governor and the budget.
CLAUSE = re.compile(r"[^;]*\bGovernor\b[^;]*\bbudget\b[^;]*", re.I)
MON = {m: i + 1 for i, m in enumerate(("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}


def kind(r):
    """"req" (requires an amount in the budget), "chg" (changes one the law requires), "auth" (allows one), or None."""
    for m in CLAUSE.finditer(r.get("simText") or ""):
        c = m.group(0)
        # (The Governor's own act: "the Governor to include", "the Governor is required to make"; not "a report to the
        # Governor ... including", SB 764 of 2024.)
        if not re.search(r"\bGovernor\b[^;]*?\b(?:include|appropriate|make|provide)\b", c, re.I):
            continue
        if re.search(r"\brequir", c, re.I):
            # ("Altering the fiscal years during which the Governor is required to include ...", "Increasing the
            # appropriation that the Governor is required to make ...", "Repealing the requirement that ...")
            return "chg" if re.search(r"\b(?:alter|increas|decreas|reduc|extend|adjust|modif|repeal)\w*\b[^;]*\brequir", c, re.I) else "req"
        if re.search(r"\bauthoriz|\bGovernor may include|\bintent of the General Assembly that the Governor", c, re.I):
            return "auth"
    return None


def _roll_days(year, nums):
    """{house: [calendar days of the Budget Bill's roll calls]} from the floor roll calls, where they're in."""
    out = {}
    want = {re.sub(r"^([HS]B)0*", r"\1", n) for n in nums}
    for h, house in (("S", "senate"), ("H", "house")):
        try:
            texts = json.load(open(os.path.join(DATA, "votes", str(year), f"{house}.json")))
        except (OSError, ValueError):
            continue
        for t in texts.values():
            b = re.search(r"(?m)^\s*([HS])B\s+(\d+)\b", t or "")
            d = re.search(r"Calendar Date:\s*([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (\d{4})", t or "")
            if b and d and f"{b.group(1)}B{int(b.group(2))}" in want and d.group(1) in MON \
                    and re.search(r"Third Reading|Conference Committee", t):
                out.setdefault(h, []).append(f"{d.group(3)}-{MON[d.group(1)]:02d}-{int(d.group(2)):02d}")
    return {h: sorted(v) for h, v in out.items()}


def budget(recs):
    out = {}
    for r in recs:
        m = BUDGET.match(r["title"] or "")
        if not m or not r.get("first"):
            continue
        y = str(int(m.group(1)) - 1)
        f = {"gov": r["first"]}
        rolls = _roll_days(y, r["nums"])
        if rolls:
            for h, ds in rolls.items():
                f[h] = ds[0]
            if r["stage"] >= 3 and len(rolls) == 2:
                f["final"] = max(ds[-1] for ds in rolls.values())
        else:
            # (The bill list's legislative days: weeks behind the calendar late in the session.)
            s, h = [d for d in (r["keyDates"][1] or "").split(";") if d], [d for d in (r["keyDates"][2] or "").split(";") if d]
            if s:
                f["S"] = s[0]
            if h:
                f["H"] = h[0]
            if s and h and r["stage"] >= 3:
                f["final"] = r.get("last") or max(s[-1], h[-1])
        out[y] = {**f, **KNOWN.get(y, {})}
    return out


def measure(past):
    got, years = {"req": [0, 0], "chg": [0, 0], "auth": [0, 0]}, []
    for s, recs in sorted((past or {}).items()):
        years.append(s)
        for r in recs:
            k = kind(r)
            if k:
                got[k][0] += 1
                got[k][1] += r["stage"] == 5
    return {"kind": got, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    bills = {str(i): {"md": k} for i, r in enumerate(recs) if (k := kind(r))}
    return {"budget": days, "bills": bills}

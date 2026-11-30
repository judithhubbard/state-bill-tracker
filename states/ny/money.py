"""New York's budget calendar, read from the budget bills themselves (2026-11-30, the owner: notes/budget-and-bills.md).

money_facts(recs) -> {"budget": {year: {"exec", "amend", "house", "passed"}}, "after": {year: [after, all]}}, put in the
current session's page as DATA.moneyFacts (build_data.py); tracker.html's budgetStep() picks the ask that fits the day.

- exec: the day the governor's budget bills were introduced (the executive budget: 2025-01-22, 2026-01-21).
- amend: the 30-day amendments, the first day three or more of those bills were amended (2025-02-21, 2026-02-20).
- house: the one-house budgets, the next such day before the budget passed (2025-03-10, 2026-03-09: each house's "B"
  prints).
- passed: the day by which most of those bills had passed both houses (2025-05-08, 2026-05-27). (A deficiency bill
  that passes in March, S9002 of 2026, doesn't count: it's one of many.)
- after: of the bills that left Finance or Ways and Means that year, how many did so on or after that day, and all.

"vetoCost": {year: [n, all]}: of the governor's vetoes that year (by the veto's day, this session's and the one before's
bills), how many messages give as a reason that the bill's cost isn't in the budget or the financial plan ("None of these
costs are accounted for in the State Financial Plan", "must be addressed ... in the context of the annual budget
negotiations", "unbudgeted costs", "best addressed in the State Budget"). Read 2026-11-30: 2023 64 of 115, 2024 60 of 124,
2025 57 of 140; every match read in 2025 gave that reason. (A cost alone, "$10 million annually", isn't counted.)
"""
import re
from collections import Counter, defaultdict

from .convert import read_session, veto_text

# A veto message saying the bill's cost isn't in the budget (above).
NOT_BUDGETED = re.compile(r"financial plan|budget process|budget negotiations|outside (?:of )?the budget|unbudgeted"
                          r"|not (?:been )?(?:accounted|included|provided|budgeted)[^.]{0,80}budget|in the (?:enacted |state )?budget", re.I)

MONEY = ("FINANCE", "WAYS AND MEANS")
SENT = re.compile(r"^(?:REPORTED (?:AND )?|COMMITTEE DISCHARGED AND )?(?:REFERRED|COMMITTED|RECOMMITTED|AMEND(?: \(T\))? AND RECOMMIT) TO (.+?)(?: \d+[A-Z]?)?$")
LEFT = re.compile(r"^(REPORTED|1ST REPORT CAL|COMMITTEE DISCHARGED|ADVANCED|ORDERED)")


def _passed(r, year):
    """The day a bill had passed both houses in that year, or ""."""
    s = [d for d in r["keyDates"][1].split(";") if d.startswith(year)]
    a = [d for d in r["keyDates"][2].split(";") if d.startswith(year)]
    return max(s[-1], a[-1]) if s and a else ""


def money_facts(recs, session=None):
    budget = {}
    years = sorted({r["first"][:4] for r in recs if r.get("budget") and r.get("first")})
    for y in years:
        mine = [r for r in recs if r.get("budget") and (r.get("first") or "").startswith(y)]
        exec_day = min(r["first"] for r in mine)
        core = [r for r in mine if r["first"] == exec_day]
        f = {"exec": exec_day}
        n = Counter()
        for r in core:
            for d in {d for v in r["vers"] for d, t in v["actions"] if t.startswith("AMEND") and d.startswith(y)}:
                n[d] += 1
        days = sorted(d for d, k in n.items() if k >= 3)
        done = sorted(d for d in (_passed(r, y) for r in core) if d)
        if len(done) * 2 > len(core):
            f["passed"] = done[len(core) // 2]
        if days:
            f["amend"] = days[0]
        if len(days) > 1 and days[1] < f.get("passed", "9999"):
            f["house"] = days[1]
        budget[y] = f
    # Bills leaving the money committees, before and after the budget passed, by year.
    after = defaultdict(lambda: [0, 0])
    for r in recs:
        if r.get("budget"):
            continue
        for v in r["vers"]:
            comm = None
            for d, t in v["actions"]:
                m = SENT.match(t)
                if m:
                    comm = m.group(1)
                    continue
                if comm in MONEY and LEFT.match(t):
                    y = d[:4]
                    if budget.get(y, {}).get("passed"):
                        after[y][1] += 1
                        after[y][0] += d >= budget[y]["passed"]
                    comm = None
                elif LEFT.match(t) or t.startswith("PASSED"):
                    comm = None
    return {"budget": budget, "after": {y: v for y, v in after.items() if v[1] >= 100}, "vetoCost": veto_cost(session),
            "inBudget": in_budget(recs)}


# ---- Standalone bills whose idea is in an enacted budget bill (2026-11-30, notes/budget-and-bills.md's recommendation 3).
# Each enacted Article VII bill's act clause names its Parts' subjects ("to amend the public housing law, in relation to
# establishing the housing access voucher pilot program (Part HH)"), drafted by the same office as the standalone bills. A
# standalone bill matches a Part when:
#   - one of its act clause's subjects ("in relation to ...") is word for word one of the Part's (stop words aside, three
#     words or more);
#   - at least 40% of the words of its title, or of its summary's opening, are in the Part's line in the budget bill's
#     summary (this drops "electronic communications" bills matched on a shared clause to Part U's health information);
#   - the Part names no more than 5 subjects (Part A of the education bill, with 20, matches bills on any school-aid topic);
#   - it was introduced before the budget passed, and isn't a law itself (stage 0-2).
# Measured on 2023-26 in states/ny/NOTES.md.
STOP = set("a an the of to in for and or on by with its their from as at relation relating certain provisions thereof "
           "such which be is are other".split())
VAGUE = {"relat", "provi", "estab", "requi", "certa"}


def _words(t):
    return [w for w in re.findall(r"[a-z0-9]+", (t or "").lower()) if w not in STOP and len(w) > 1]


def _stems(t):
    return {w[:5] for w in _words(t)} - VAGUE


def _subjects(act):
    # (Not boilerplate: "making conforming changes" matched bills on motor vehicle registration to Part D's scholarships.)
    return [s for s in (m.group(1).strip() for m in re.finditer(r"in relation to ([^;()]+)", act or "", re.I))
            if not re.search(r"\b(?:conforming|technical) (?:changes|corrections|amendments)\b|\beffectiveness\b", s, re.I)]


def _cover(text, line):
    a = _stems(text)
    return len(a & _stems(line)) / max(1, len(a))


def in_budget(recs):
    """{bill number: [budget bill, Part, the Part's line, the day the budget bill was signed]} (this session's bills)."""
    out, stand = {}, defaultdict(list)
    for i, r in enumerate(recs):
        if r.get("budget") or r["stage"] > 2:
            continue
        for subj in _subjects(r.get("act")):
            w = frozenset(_words(subj))
            if len(w) >= 3:
                stand[w].append(i)
    for bb in recs:
        if not bb.get("budget") or bb["stage"] != 5 or "(Part " not in (bb.get("act") or ""):
            continue
        signed = bb["keyDates"][5].split(";")[0]
        passed = max([d for k in (1, 2) for d in bb["keyDates"][k].split(";") if d] or [signed])
        lines = dict(zip(re.findall(r"\(Part ([A-Z]+)\)", bb["summary"]), re.split(r"\(Part [A-Z]+\);?", bb["summary"])))
        start = 0
        for m in re.finditer(r"\(Part ([A-Z]+)\)", bb["act"]):
            subs, start = _subjects(bb["act"][start:m.start()]), m.end()
            line = re.sub(r"^.*?state fiscal year; ", "", (lines.get(m.group(1)) or "").strip(" ;"))
            if len(subs) > 5 or not line:
                continue
            for subj in subs:
                for i in stand.get(frozenset(_words(subj)), ()):
                    r = recs[i]
                    if (r.get("first") or "9999") > passed:
                        continue
                    if max(_cover(r["title"], line), _cover((r["summary"] or "")[:250], line)) < 0.4:
                        continue
                    # (The opposite: S203 of 2025 repeals the mobility tax whose rates Part VV raises.)
                    if re.match(r"(?i)repeals\b", r["title"]) and not re.search(r"(?i)\brepeal", line):
                        continue
                    for n in r["nums"]:
                        out.setdefault(n, [bb["nums"][0], m.group(1), line[:300], signed])
    return out


def veto_cost(session):
    """{year: [vetoes giving the budget as a reason, all vetoes with a message]}, years with 20 or more."""
    out = defaultdict(lambda: [0, 0])
    for s in (session - 2, session) if session else ():
        try:
            bills = read_session(s)["bills"]
        except (OSError, ValueError):
            continue
        for b in (bills.values() if isinstance(bills, dict) else bills):
            text = veto_text((b.get("vetoMemo") or {}).get("text"))
            acts = b["actions"]["items"] if isinstance(b["actions"], dict) else b["actions"]
            day = next((a["date"] for a in acts if re.match(r"VETOED|POCKET VETO", a["text"])), "")
            if text and day:
                out[day[:4]][1] += 1
                out[day[:4]][0] += bool(NOT_BUDGETED.search(text))
    return {y: v for y, v in sorted(out.items()) if v[1] >= 20}

"""New York's budget calendar, read from the budget bills themselves (2026-11-30, the owner: notes/budget-and-bills.md).

money_facts(recs) -> {"budget": {year: {"exec", "amend", "house", "passed"}}, "after": {year: [after, all]}, "vetoCost",
"bills" (by_bill(): each bill's matches with the budget's Parts)}, put in the current session's page as DATA.moneyFacts
(build_data.py; "bills" goes in the shards); tracker.html's budgetStep() picks the ask that fits the day.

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
import gzip, json, os, re
from collections import Counter, defaultdict

from .convert import read_session, veto_text
from . import route as R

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
    bills = by_bill(recs, (ib := in_budget(recs)), earlier(recs, session, budget, ib))
    # Each bill's money signal by house (states/ny/route.py; the early money line, tracker.html's moneyAhead()), and
    # whether a law sets up something that needs money to start ("p": a program, fund, grant, credit, reimbursement or
    # state aid by its title or summary's opening, notes/ny-money-routing.md's Part 3).
    for i, sig in R.bill_signals(recs).items():
        bills.setdefault(str(i), {})["s"] = sig
    for i, r in enumerate(recs):
        if r["stage"] == 5 and not r.get("budget") and STARTS.search(f"{r['title']} {(r['summary'] or '')[:200]}"):
            bills.setdefault(str(i), {})["p"] = 1
    return {"budget": budget, "after": {y: v for y, v in after.items() if v[1] >= 100}, "vetoCost": veto_cost(session),
            "bills": bills, "route": R.route_facts(session) if session else {}}


# A law that sets up something that needs money in a budget to start (notes/ny-money-routing.md, Part 3: about 111 laws of
# 2023-26 by their title or summary's opening).
STARTS = re.compile(r"\b(?:establish|creat)\w*\b[^.;]{0,80}\b(?:program|fund|grants?|tax credit|reimbursement|state aid)\b", re.I)


def by_bill(recs, enacted, early):
    """{record index (as a string): {"e": [budget bill, Part, the Part's line, signed] (in_budget()), "d": [[stage, year,
    print, Part, day, the Part's words], ...] (earlier()), "x": [years it was dropped from the final budget]}}. Only an
    opened bill reads these, so the public pages carry them in each bill's shard (build_data.py's split_payload()), not
    in the list part: about 75 KB a session."""
    out = {}
    for i, r in enumerate(recs):
        e = next((enacted[n] for n in r["nums"] if n in enacted), None)
        d, seen = [], set()
        for n in r["nums"]:
            for x in early["bills"].get(n, []):
                if (x[0], x[1]) not in seen:
                    seen.add((x[0], x[1]))
                    d.append(x + [early["parts"].get(f"{x[2]}:{x[3]}", "")])
        x = sorted({y for n in r["nums"] for y in early["dropped"].get(n, [])})
        m = {k: v for k, v in (("e", e), ("d", d), ("x", x)) if v}
        if m:
            out[str(i)] = m
    return out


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


def _standalone(recs):
    """{frozenset of a subject's words: [record index]} for the standalone bills that can match (not budget bills, not laws)."""
    stand = defaultdict(list)
    for i, r in enumerate(recs):
        if r.get("budget") or r["stage"] > 2:
            continue
        for subj in _subjects(r.get("act")):
            w = frozenset(_words(subj))
            if len(w) >= 3:
                stand[w].append(i)
    return stand


def _match(recs, stand, subs, line, passed):
    """The standalone bills (record indexes) matching one Part: its subjects and its line (above)."""
    out = []
    if len(subs) > 5 or not line:
        return out
    for subj in subs:
        for i in stand.get(frozenset(_words(subj)), ()):
            r = recs[i]
            if i in out or (r.get("first") or "9999") > passed:
                continue
            if max(_cover(r["title"], line), _cover((r["summary"] or "")[:250], line)) < 0.4:
                continue
            # (The opposite: S203 of 2025 repeals the mobility tax whose rates Part VV raises.)
            if re.match(r"(?i)repeals\b", r["title"]) and not re.search(r"(?i)\brepeal", line):
                continue
            out.append(i)
    return out


def _act_parts(act):
    """[(Part, its subjects, its words in the act clause)] of a budget print's act clause."""
    # (The clause is wrapped at 80 characters: "(Part\nK)" too.)
    out, start, act = [], 0, re.sub(r"\s+", " ", act or "")
    for m in re.finditer(r"\(Part ([A-Z]+)\)", act):
        seg = act[start:m.start()]
        start = m.end()
        text = re.sub(r"^\s*(?:AN ACT\s+)?(?:;\s*)?(?:and\s+)?", "", seg).strip(" ;")
        out.append((m.group(1), _subjects(seg), text))
    return out


def in_budget(recs):
    """{bill number: [budget bill, Part, the Part's line, the day the budget bill was signed]} (this session's bills)."""
    out, stand = {}, _standalone(recs)
    for bb in recs:
        if not bb.get("budget") or bb["stage"] != 5 or "(Part " not in (bb.get("act") or ""):
            continue
        signed = bb["keyDates"][5].split(";")[0]
        passed = max([d for k in (1, 2) for d in bb["keyDates"][k].split(";") if d] or [signed])
        lines = dict(zip(re.findall(r"\(Part ([A-Z]+)\)", bb["summary"]), re.split(r"\(Part [A-Z]+\);?", bb["summary"])))
        for part, subs, _ in _act_parts(bb["act"]):
            line = re.sub(r"^.*?state fiscal year; ", "", (lines.get(part) or "").strip(" ;"))
            for i in _match(recs, stand, subs, line, passed):
                for n in recs[i]["nums"]:
                    out.setdefault(n, [bb["nums"][0], part, line[:300], signed])
    return out


# ---- The earlier prints (2026-11-30, the owner): the governor's budget (the bills as introduced and the 30-day
# amendments) and each house's one-house budget, from data/ny/budget_prints_<session>.json.gz (states/ny/budget_prints.py).
# A print has no summary of its own, so a Part's line is its words in the print's act clause ("to amend the labor law, in
# relation to ..."); otherwise the rules are in_budget()'s. Measured in states/ny/NOTES.md.


def budget_prints(session):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ny", f"budget_prints_{session}.json.gz")
    return json.load(gzip.open(path, "rt"))["bills"] if os.path.exists(path) else {}


def print_stages(prints, budget):
    """[(stage, year, print number, its day, act clause)] of the earlier prints: "gov" before the one-house budgets' day
    (money_facts()'s "house"; all of them until it's known), else the house's own ("S", "A"). A bill's last print is left
    out once its year's budget has passed (the final text: in_budget()'s)."""
    out = []
    for num, b in prints.items():
        vers = sorted(b["prints"].items(), key=lambda x: (x[1][0] or "", x[0]))
        for k, (v, (day, act)) in enumerate(vers):
            act = re.sub(r"\s+", " ", act or "")
            f = budget.get((day or "")[:4])
            if not f or "(Part " not in act or (k == len(vers) - 1 and f.get("passed")):
                continue
            stage = "gov" if not f.get("house") or day < f["house"] else num[0]
            # (The governor's prints are the same in both houses: the Senate's stands for them.)
            if stage == "gov" and num[0] != "S":
                continue
            out.append((stage, day[:4], num + v, day, act))
    return out


def final_subjects(prints, year):
    """Every subject (as a set of words) in the act clauses of a year's last prints (the enacted budget's text)."""
    out = set()
    for b in prints.values():
        vers = sorted(b["prints"].values(), key=lambda x: x[0] or "")
        if vers and (vers[-1][0] or "").startswith(year):
            out |= {frozenset(_words(x)) for x in _subjects(re.sub(r"\s+", " ", vers[-1][1]))}
    return out


def final_lines(recs, year, _cache={}):
    """The Parts' lines in the summaries of a year's budget bills as they passed (their active prints)."""
    key = (id(recs), year)
    if key not in _cache:
        out = []
        for bb in recs:
            if bb.get("budget") and "(Part " in (bb.get("act") or "") and (bb.get("first") or "").startswith(year):
                summ = re.sub(r"^.*?state fiscal year; ", "", bb["summary"] or "")
                out += [x.strip(" ;") for x in re.split(r"\(Part [A-Z]+\);?", summ) if x.strip(" ;")]
        _cache[key] = out
    return _cache[key]


def earlier(recs, session, budget, enacted):
    """{"bills": {bill number: [[stage, year, budget print, Part, day], ...]}, "parts": {"<print>:<Part>": the Part's words in
    the act clause}, "dropped": {bill number: [year, ...]}}: the earlier prints whose Part the bill matches, each stage's first
    print per year (the governor's: the bills as introduced, else the 30-day amendments). "dropped": the year's budget passed
    and none of the bill's subjects is in its final text, word for word (so not only in_budget()'s miss)."""
    prints = budget_prints(session)
    stand, out, parts, hit = _standalone(recs), defaultdict(list), {}, defaultdict(set)
    for stage, year, num, day, act in sorted(print_stages(prints, budget), key=lambda x: x[3]):
        passed = budget.get(year, {}).get("passed") or "9999"
        for part, subs, line in _act_parts(act):
            for i in _match(recs, stand, subs, line, passed):
                hit[i].add(year)
                for n in recs[i]["nums"]:
                    if not any(e[0] == stage and e[1] == year for e in out[n]):
                        out[n].append([stage, year, num, part, day])
                        parts[f"{num}:{part}"] = line[:300]
    dropped = defaultdict(list)
    for i, years in hit.items():
        r = recs[i]
        mine = {frozenset(_words(x)) for x in _subjects(r.get("act"))}
        for y in sorted(years):
            if not budget.get(y, {}).get("passed") or any((enacted.get(n) or [""] * 4)[3][:4] == y for n in r["nums"]):
                continue
            # (Not when a final subject holds most of a subject's words: "the housing access voucher pilot program" in
            # 2025's final budget for S72's "the housing access voucher program". Nor when 40% of its title's words are
            # in a final Part's line, the matching rule's share: the governor's "certain crimes of interference with
            # health care services or religious worship" of 2026 became Part QQ of A10008C's "the crime of criminal
            # interference with access to a place of religious worship"; 2025's weigh-in-motion enforcement, a
            # demonstration program.)
            fin = final_subjects(prints, y)
            if not any(len(w & f) >= 0.6 * len(w) for w in mine if len(w) >= 3 for f in fin) \
                    and max([_cover(r["title"], line) for line in final_lines(recs, y)] or [0]) < 0.4:
                for n in r["nums"]:
                    dropped[n].append(y)
    return {"bills": dict(out), "parts": parts, "dropped": dict(dropped)}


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

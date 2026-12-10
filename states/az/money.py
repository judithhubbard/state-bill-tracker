"""Arizona's money line and funding asks (2026-12-05, notes/todo.md item 19(a); tracker.html's moneyAhead() through the
profile's STATE.moneyLine, and fundStep(); states/az/NOTES.md "The money step").

The rules (read 2026-12-05 on azleg.gov): the governor submits the budget "not later than five days after the regular
session of the legislature convenes" (A.R.S. 35-111), which is the second Monday of January; the fiscal year starts July 1.
The general appropriation bill embraces nothing but appropriations; all other appropriations are made by separate bills,
each embracing one subject (Ariz. Const. art. IV, pt. 2, sec. 20). The Speaker and the President assign each bill to its
committees at first reading; a bill that spends money is usually assigned to Appropriations after its policy committee
(the House's Appropriations Committee; the Senate's Appropriations Committee, in 2026 "Appropriations, Transportation and
Technology"). The budget (the general appropriations act and its budget reconciliation bills) is worked out by the leaders
and the governor and passed in a few days: the general appropriations act that became law passed both houses June 15,
2024, June 27, 2025, and June 11, 2026 (a budget the governor vetoed came first in 2025 and 2026).

What the records show (only sessions whose records name the committees: 2025, from apps.azleg.gov; 2024's Open States
records say only "Referred to committee"; budget bills left out):
- Bills whose short title says they make an appropriation ("Appropriation; Woolford Road extension", "DPS; ballistic
  shield fund; appropriation"): 2024-25, 285 bills, 5 laws (almost none on their own); in 2025, of
  those that got out of a first committee other than Appropriations, nearly all (40 of 41) went on to Appropriations.
- Bills sent to each house's Appropriations Committee, 2025: House 186, 10 laws (about 30 vetoed); Senate 149, 24 laws.
A referral's house is the version's own until that house passes it, then the other's.

money_facts() -> {"budget": {year: {"final"}}, "bills": {index: {"ap": 1}}, "route": {"sent": {house: [sent, laws]},
"sentYears": [first, last], "ap": [bills, laws, got out of a first committee, went on to Appropriations], "apYears"}}.
"""
import re

GAA = re.compile(r"general appropriations act", re.I)
BUDGET = re.compile(r"general appropriations|budget implementation|budget reconciliation|capital outlay", re.I)
# "Appropriation; ...", "...; appropriation", "Appropriations; health innovation trust fund" (not a constitutional
# amendment about appropriations).
AP = re.compile(r"(?:^|;\s*)appropriations?\s*(?:;|\.?$)", re.I)
APPROP = re.compile(r"^REFERRED TO APPROPRIATIONS\b")
REFERRED = re.compile(r"^REFERRED TO ")


def is_budget(r):
    return bool(r.get("budget") or BUDGET.search(r.get("title") or ""))


def is_ap(r):
    t = r.get("title") or ""
    return bool(AP.search(t)) and not is_budget(r) and not r.get("ballot") and not t.startswith("Constitutional amendment")


def budget(recs):
    """{year: {"final": the day both houses had passed the general appropriations act that became law}}."""
    out = {}
    for r in recs:
        if r["stage"] != 5 or not GAA.search(r.get("title") or ""):
            continue
        acts = [(d, t) for v in r["vers"] for d, t in v["actions"]]
        h = [d for d, t in acts if t == "PASSED HOUSE"]
        s = [d for d, t in acts if t == "PASSED SENATE"]
        if h and s:
            day = max(h[-1], s[-1])
            y = day[:4]
            f = out.setdefault(y, {})
            f["final"] = min(f.get("final", "9999"), day)
    return out


def referrals(r):
    """The houses whose Appropriations Committee the bill was sent to."""
    got = set()
    for v in r["vers"]:
        h = v["p"][0]
        for _, t in v["actions"]:
            if APPROP.match(t or ""):
                got.add(h)
            if t == ("PASSED HOUSE" if h == "H" else "PASSED SENATE"):
                h = "S" if h == "H" else "H"
    return got


def named(recs):
    """Whether these records name the committees (apps.azleg.gov's), not Open States' bare "Referred to committee"."""
    return any(REFERRED.match(t or "") for r in recs for v in r["vers"] for _, t in v["actions"])


def measure(past):
    sent, sy, ap, ay = {"H": [0, 0], "S": [0, 0]}, [], [0, 0, 0, 0], []
    for s, recs in sorted((past or {}).items()):
        ay.append(s)
        has = named(recs)
        if has:
            sy.append(s)
        for r in recs:
            if is_budget(r):
                continue
            if has:
                for h in referrals(r):
                    sent[h][0] += 1
                    sent[h][1] += r["stage"] == 5
            if is_ap(r):
                ap[0] += 1
                ap[1] += r["stage"] == 5
                if has:
                    acts = r["vers"][0]["actions"]
                    refs = [t for _, t in acts if REFERRED.match(t or "")]
                    if refs and not APPROP.match(refs[0]) and any(t == "REPORTED" or (t or "").startswith("REPORTED|") for _, t in acts):
                        ap[2] += 1
                        ap[3] += any(APPROP.match(t) for t in refs)
    out = {}
    if sy:
        out.update(sent=sent, sentYears=[sy[0], sy[-1]])
    if ay:
        out.update(ap=ap, apYears=[ay[0], ay[-1]])
    return out


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    bills = {str(i): {"ap": 1} for i, r in enumerate(recs) if is_ap(r)}
    return {"budget": days, "bills": bills, "route": measure(past)}

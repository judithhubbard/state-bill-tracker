"""Colorado's money line and funding asks (2026-12-05, notes/todo.md item 19(a); tracker.html's moneyAhead() through the
profile's STATE.moneyLine, and fundStep(); states/co/NOTES.md "The money step").

The rules and the calendar (read 2026-12-05 on leg.colorado.gov): House Rule 25(e)(1)(E.3): a measure referred to the
Appropriations Committee after another committee of reference has considered it on its merits is considered there for
its "fiscal impact", which "includes ... the necessity of appropriations to implement the measure and the amount and source
of such appropriations" (the Senate's committee works the same way). Legislative Council Staff writes a fiscal note for
each bill and, during the session, lists the bills pending in each Appropriations Committee with their costs ("Bills
Pending in Appropriations Committees", e.g. April 22, 2025: 42 in the House). Legislative Council Staff's "Understanding
the State Budget" (R24-1030): the governor's consolidated request (OSPB) is presented to the Joint Budget Committee in
early November (October 31 in 2025); the JBC holds briefings and hearings November to January, sets figures in February
and March, and introduces the Long Bill (the general appropriations act) after the mid-March revenue forecasts;
"Appropriations in the Long Bill must be based on current state law", so a bill that costs money carries its own
appropriation clause. The Appropriations Committee in each house is the Long Bill's committee of reference; the JBC
usually serves as its conference committee. The fiscal year starts July 1; the regular session lasts 120 days (Colo.
Const. art. V, sec. 7), into early May.

The Long Bill's days, from its history: 2024 (HB 1430) introduced March 25, House April 1, Senate April 5, conference report
adopted April 12 and 14; 2025 (SB 206) March 31, Senate April 3, House April 10, April 21; 2026 (HB 1410) April 6, House
April 11, Senate April 16, April 28.

What the records show (finished sessions; the Long Bill and other budget bills aside): bills sent to each house's
Appropriations Committee (a bill's house is its own until it passes there, then the other), how many became law, how many
it never reported (held, postponed indefinitely or left there when the session ended), and of the laws, how many it
reported only after the Long Bill had passed both houses. Numbers: NOTES.md "The money step".

money_facts() -> {"budget": {year: {"gov", "intro", "final"}}, "bills": {}, "route": {"sent": {house: [sent, laws, laws
reported after the Long Bill, held]}, "years": [first, last]}}.
"""
import re

LONG = re.compile(r"\bLong Appropriations Bill\b", re.I)


def _days(r, i):
    return [d for d in (r["keyDates"][i] or "").split(";") if d]


def budget(recs):
    out = {}
    for r in recs:
        if not LONG.search(r["title"] or "") or not r.get("first"):
            continue
        y = r["first"][:4]
        # (The governor's request goes to the Joint Budget Committee in early November of the year before.)
        f = out.setdefault(y, {"gov": f"{int(y) - 1}-11-01"})
        # (Each house's passage isn't given as "S"/"H": fundStep() would then ask for money "in the final budget", which
        # isn't where a bill's money is; the asks stay the Appropriations Committees' until the budget has passed.)
        s, h = _days(r, 1), _days(r, 2)
        f["intro"] = r["first"]
        acts = [(d, t) for v in r["vers"] for d, t in v["actions"]]
        conf = [d for d, t in acts if t == "CONFERENCE REPORT ADOPTED"]
        if len(conf) >= 2:
            f["final"] = max(conf)
        elif s and h and r["stage"] >= 3:
            f["final"] = max(s[-1], h[-1])
    return out


def referrals(r):
    """[(house, reported day or "")] for each time the bill was sent to an Appropriations Committee."""
    h, out = r["nums"][0][0], []
    for v in r["vers"]:
        acts = v["actions"]
        for i, (d, t) in enumerate(acts):
            if t == "REFERRED TO APPROPRIATIONS":
                nx = acts[i + 1] if i + 1 < len(acts) else ("", "")
                out.append((h, nx[0] if nx[1] == "REPORTED" else ""))
            if t in ("PASSED HOUSE", "PASSED SENATE") and t[7] == h:
                h = "S" if h == "H" else "H"
    return out


def measure(past):
    sent, years = {"H": [0, 0, 0, 0], "S": [0, 0, 0, 0]}, []
    for s, recs in sorted((past or {}).items()):
        fin = (budget(recs).get(str(s)) or {}).get("final")
        years.append(s)
        for r in recs:
            if r.get("budget") or LONG.search(r["title"] or ""):
                continue
            seen = {}
            for h, rep in referrals(r):
                seen[h] = max(seen.get(h, ""), rep)
            for h, rep in seen.items():
                x = sent[h]
                x[0] += 1
                x[3] += not rep
                if r["stage"] == 5:
                    x[1] += 1
                    x[2] += bool(fin and rep and rep >= fin)
    return {"sent": sent, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    return {"budget": days, "bills": {}, "route": measure(past)}

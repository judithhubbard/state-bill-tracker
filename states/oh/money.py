"""Ohio's money line and funding asks (2026-12-03, the owner's order of 2026-12-01: budget calendars for Wisconsin and Ohio
by early February; tracker.html's moneyAhead() and fundStep(); states/oh/NOTES.md "The money step").

The rules (the Legislative Service Commission's "A Guidebook for Ohio Legislators", 2025 edition, Chapter 8, "The Ohio
Budget Process", read 2026-12-03; codes.ohio.gov's robots.txt bars all robots, so R.C. 107.03 itself wasn't read): the
fiscal year starts July 1 and the budget runs two years; "The Governor must present the executive budget proposal to the
General Assembly within four weeks after its organization early in January of every odd-numbered year. However, in years
in which a new Governor takes office, the main operating budget may be presented as late as March 15." The bills are
introduced in the House; the House Finance Committee and its subcommittees hear the main operating bill, then a
substitute bill is reported and passed; the Senate Finance Committee "ordinarily begins its hearings ... while the bill is
still in the House Committee", the Senate passes a substitute, the House rarely agrees, and a committee of conference
settles it; the governor signs it with line-item vetoes. Bills with an appropriation that aren't budget bills get a fiscal
note from the Legislative Budget Office.

The main operating budget's days, from its history (each house's passage, the conference report agreed to by both):
2021 (HB 110) House April 21, Senate June 9, conference June 28-29; 2023 (HB 33) April 26, June 15, June 30-July 1; 2025
(HB 96) April 9, June 11, June 25. Introduced February 16, 2021, February 16, 2023, February 11, 2025.

What the records show: bills sent to the House or Senate Finance Committee (the budget bills left out), and what became
of them, by house, on the finished General Assemblies: 2021-22 House 54 sent, 10 laws; Senate 29, 11; 2023-24 House 46, 5;
Senate 20, 5. Ohio's histories don't name the house of a referral: a bill's own house until it passes there, then the
other.

money_facts() -> {"budget": {year: {"gov", "S", "H", "final"}}, "bills": {}, "route": {"sent": {house: [sent, laws, laws
after the budget]}, "years"}}.
"""
import re

# The main operating budget: "Creates appropriations for FY 2022-2023" (HB 110, 2021), "Establishes operating appropriations
# for fiscal years 2024-2025" (HB 33), "Make state operating appropriations for FY 2026-27" (HB 96); not the transportation,
# workers' compensation or Industrial Commission budgets, nor "supplemental" or capital ones.
MAIN = re.compile(r"\bappropriations for (?:FY|fiscal years?)\b", re.I)


def _days(r, i):
    return [d for d in (r["keyDates"][i] or "").split(";") if d]


def is_main(r):
    t = r["title"] or ""
    return bool(r.get("budget") and MAIN.search(t) and not re.search(r"supplemental|capital|transportation|workers|industrial", t, re.I))


def budget(recs):
    out = {}
    for r in recs:
        if not is_main(r) or not r.get("first") or int(r["first"][:4]) % 2 == 0:
            continue
        y = r["first"][:4]
        f = out.setdefault(y, {"gov": r["first"]})
        s, h = _days(r, 1), _days(r, 2)
        if s:
            f["S"] = s[0]
        if h:
            f["H"] = h[0]
        acts = [(d, t) for v in r["vers"] for d, t in v["actions"]]
        agreed = [d for d, t in acts if t in ("AGREED SENATE", "AGREED HOUSE")]
        signed = [d for d, t in acts if t == "SIGNED"]
        # (Both houses agreed to the conference report; 2021's history dates the signing a day before the agreements, so the
        # earlier of the two.)
        if len(agreed) >= 2:
            f["final"] = min([max(agreed)] + signed)
        elif s and h and r["stage"] >= 3:
            f["final"] = max(s[-1], h[-1])
    return out


def referrals(r):
    """The houses whose Finance Committee the bill was sent to."""
    h, got = r["nums"][0][0], set()
    for v in r["vers"]:
        for _, t in v["actions"]:
            if t == "REFERRED TO FINANCE":
                got.add(h)
            if t in ("PASSED HOUSE", "PASSED SENATE") and t[7] == h:
                h = "S" if h == "H" else "H"
    return got


def measure(past):
    sent, years = {"H": [0, 0, 0], "S": [0, 0, 0]}, []
    for s, recs in sorted((past or {}).items()):
        fin = (budget(recs).get(str(s)) or {}).get("final")
        years += [s, s + 1]
        for r in recs:
            if r.get("budget"):
                continue
            for h in referrals(r):
                x = sent[h]
                x[0] += 1
                if r["stage"] == 5:
                    x[1] += 1
                    last = max(_days(r, 1) + _days(r, 2) or [""])
                    x[2] += bool(fin and last >= fin)
    return {"sent": sent, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        days.update(budget(rs))
    days.update(budget(recs))
    return {"budget": days, "bills": {}, "route": measure(past)}

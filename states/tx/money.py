"""Texas's money line and funding asks (2026-12-02, the owner's order for the January-March sessions; tracker.html's
moneyAhead() and fundStep(); states/tx/NOTES.md "The money step").

The General Appropriations Act starts from the Legislative Budget Board's bills, filed in both houses in January (89R: HB 1
and SB 1, January 22, 2025); House Appropriations and Senate Finance each write their house's version, each house passes
one (2023: House April 6, Senate April 17; 2025: Senate March 25, House April 11), and a conference committee settles the
final budget, adopted in the session's last week (May 26-27, 2023; May 31, 2025; the FTP bill histories). Bills with a cost
get a fiscal note from the LBB before a committee's final vote (Senate Rule 7.09(b)); those notes aren't downloaded
(the FTP and capitol.texas.gov don't answer this computer, and house.texas.gov's robots.txt bars Claude's crawlers), so
nothing is said from them yet.

What the records show: the bills sent to House Appropriations or Senate Finance as a committee (the budget bills left
out), and what became of them. Measured here on the finished sessions, by house: "sent": {house: [sent, became law, of
those laws passed both houses in May]} (2021: House 67, 11 laws, 11 in May; Senate 175, 63, 55; 2023: 57, 8, 7 and 188,
53, 51; 2025: 65, 7, 7 and 198, 54, 48).

money_facts() -> {"budget": {year: {"S", "H", "final"}}, "bills": {}, "route": {"sent", "years"}}.
"""
import re

from states.tx import gaa

GAA = re.compile(r"^General Appropriations")
MONEY = {"H": "APPROPRIATIONS", "S": "FINANCE"}


def budget(recs):
    """Each odd year's General Appropriations Act: each house's first passage and the day both had adopted the conference
    report (or passed it alike)."""
    out = {}
    for r in recs:
        if not GAA.match(r["title"] or "") or r["stage"] < 3:
            continue
        s = [d for d in (r["keyDates"][1] or "").split(";") if d]
        h = [d for d in (r["keyDates"][2] or "").split(";") if d]
        if not s or not h:
            continue
        y = s[0][:4]
        conf = [d for v in r["vers"] for d, t in v["actions"] if re.search(r"adopts conference committee report", t, re.I)]
        out[y] = {"S": s[0], "H": h[0], "final": max(conf) if len(conf) >= 2 else max(s[-1], h[-1])}
    return out


def measure(past):
    sent, years = {"H": [0, 0, 0], "S": [0, 0, 0]}, []
    for s, recs in sorted((past or {}).items()):
        years.append(s)
        for r in recs:
            if r.get("budget"):
                continue
            # (A bill's actions run through both houses; the committee's name says which: the House has Appropriations,
            # the Senate Finance.)
            got = {h for v in r["vers"] for d, t in v["actions"] for h, c in MONEY.items() if t == f"REFERRED TO {c}"}
            for h in got:
                x = sent[h]
                x[0] += 1
                if r["stage"] == 5:
                    x[1] += 1
                    last = max([d for i in (1, 2) for d in (r["keyDates"][i] or "").split(";") if d] or [""])
                    x[2] += last[5:7] == "05"
    return {"sent": sent, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    # The laws the final budget sets money aside for by number (states/tx/gaa.py): tracker.html's line on an enacted bill.
    d = gaa.load(session)
    named, doc = set((d.get("found") or {}).get("F") or []), (d.get("docs") or {}).get("F")
    out = {"budget": budget(recs), "route": measure(past),
           "bills": {str(i): {"g": 1} for i, r in enumerate(recs) if r["stage"] == 5 and named & set(r["nums"])} if doc else {}}
    if doc:
        out["gaa"] = doc
    return out

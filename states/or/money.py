"""Oregon's early money line and funding asks (2026-12-02, the owner's order for the January-March sessions; tracker.html's
moneyAhead() and fundStep(); states/or/NOTES.md "The money step").

The Joint Committee on Ways and Means writes the budget for both houses (the Legislative Fiscal Office, "Joint Committee on
Ways and Means": oregonlegislature.gov/lfo/pages/jointwaysmeans.aspx). A bill that spends money is referred on to it by the
presiding officer when it's first referred ("Referred to Education with subsequent referral to Ways and Means."; House Rule
9.01(3), Senate Rule 8.40(1)), and goes there once its policy committee reports it, unless the referral is rescinded at the
committee's request (House Rule 9.01(4), Senate Rule 8.40(2)): convert.py's rec["moneyRef"], as Florida's and Hawaii's.
Ways and Means is exempt from the session's committee deadlines (HCR 15 of 2025, (2)(f)-(i)); its seven subcommittees go
through the bills it takes up ("Assigned to Subcommittee On Education.": rec["wmSub"]), then the full committee votes.

Measured here on the finished sessions of the same kind (long odd-year sessions for an odd year, short even-year ones for
an even year: Art. IV §10, 160 and 35 days), policy bills only (the budget bills, numbered 5000-5999, left out):
- "named": of bills whose referral named Ways and Means behind a policy committee and that got out of that committee, how
  many reached it (2023 211 of 233, 2025 299 of 354 when first measured);
- "wm": [bills that went to Ways and Means, became law, left it in the session's last 30 days, left it] (2023: 420
  sent, 103 laws, 94 of 106 left it in June; 2025: 498 sent, 108 laws, 105 of 112 in June; LFO's 2025-27 Budget Highlights: "494 policy bills were referred to
  the Committee. Of these policy bills, 108 were passed out" (its count leaves out bills passed out in the other chamber));
- "sub": [bills assigned to a Ways and Means subcommittee, became law] (2023 200 and 192, 2025 208 and 202).

money_facts() -> {"budget": {}, "bills": {index: {"r": moneyRef, "sub": [name, day]}}, "route": {...,"years"}}. The
budget's days aren't needed: the budget bills pass in the session's last days (HB 5006, the omnibus reconciliation bill,
June 25, 2023 and June 27, 2025, the last days), so the funding asks stay "Ways and Means" all session.
"""
import re
from datetime import date

MONEY = "Ways and Means"


def _num(r):
    return int(re.sub(r"\D", "", r["nums"][0]) or 0)


def _policy(r):
    return not 5000 <= _num(r) < 6000


def _sine_die(recs):
    days = [d for r in recs for i in (1, 2) for d in (r["keyDates"][i] or "").split(";") if d]
    return max(days) if days else ""


def measure(past, odd):
    named = [0, 0]
    wm = [0, 0, 0, 0]
    sub = [0, 0]
    years = []
    for s, recs in sorted((past or {}).items()):
        if s % 2 != odd:
            continue
        end = _sine_die(recs)
        if not end:
            continue
        years.append(s)
        for r in recs:
            if not _policy(r) or r["nums"][0][:2] not in ("HB", "SB"):
                continue
            h0, _, out = (r.get("firstComms") or [[None, None, False]])[0]
            for h, c, d, reached, still in r.get("moneyRef") or []:
                # (A committee's "Do pass and be referred to Ways and Means" is a referral, not a report: getting there
                # counts as getting out.)
                if h == h0 and (out or reached):
                    named[0] += 1
                    named[1] += bool(reached)
            acts = r["vers"][0]["actions"]
            sent = [i for i, (d, t) in enumerate(acts) if t == "REFERRED TO WAYS AND MEANS"]
            if not sent:
                continue
            law = r["stage"] == 5
            wm[0] += 1
            wm[1] += law
            left = next((d for d, t in acts[sent[0] + 1:] if t in ("REPORTED", "PLACED ON FLOOR") or t.startswith("PASSED")), None)
            if left:
                wm[3] += 1
                wm[2] += (date.fromisoformat(end) - date.fromisoformat(left)).days <= 30
            if r.get("wmSub"):
                sub[0] += 1
                sub[1] += law
    return {"named": named, "wm": wm, "sub": sub, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    bills = {}
    for i, r in enumerate(recs):
        x = {}
        if r.get("moneyRef"):
            x["r"] = r["moneyRef"]
        if r.get("wmSub"):
            x["sub"] = r["wmSub"]
        if x:
            bills[str(i)] = x
    return {"budget": {}, "bills": bills, "route": measure(past, session % 2)}

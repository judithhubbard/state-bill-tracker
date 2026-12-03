"""North Carolina's money line and funding asks (2026-12-03, notes/todo.md item 19(a); tracker.html's moneyAhead() and
fundStep(); states/nc/NOTES.md "The money step").

The rules, read 2026-12-03 on ncleg.gov: House Rule 38(a) (H.R. 563 of 2025): a committee favorably reporting a bill that
"(1) Carries an appropriation from the State; or (2) Requires or will require in the future substantial additional State
monies from the General Fund or Highway Fund" says so, and the bill "shall be referred to the Standing Committees on
Appropriations for a further report before being acted upon by the House"; 38(b): a bill that raises or reduces revenue,
levies or authorizes a tax, assessment or fee, or issues bonds goes to Finance. Senate Rule 42(a)-(b) (S.R. 1 of 2025): bills
"providing for appropriations from the State" go to Appropriations/Base Budget, revenue bills to Finance. The Speaker's
serial referral at first reading names the next committee ("Ref to the Com on Health, if favorable, Appropriations, if
favorable, Rules, ...": House Rule 32(a)); the Senate's re-referrals read "Re-ref to Health Care. If fav, re-ref to
Appropriations/Base Budget." Such bills are exempt from the crossover deadline (House Rule 31(e), Senate Rule 41(b)). The
governor presents the budget "at a mutually agreeable time to be fixed by joint resolution" (G.S. 143C-3-5(a)): a two-year
budget in odd years, changes to its second year in even years; the General Assembly "shall enact the Current Operations
Appropriations Act by June 15 of odd-numbered years and by June 30 of even-numbered years" (G.S. 143C-5-4(a)), and without
one spending continues at the prior year's recurring level (143C-5-4(b)). The fiscal year starts July 1.

What the records show (this file reads each bill's own history, data/nc/<session>/bills/*.json, for the chain of
referrals the converter's actions leave out): of the 2023-24 bills (budget bills aside), in each house's first referral
to a policy committee, or straight to a money committee:
  House: sent straight to Appropriations 240, none became law (nearly all ask for money for one place or program);
         Appropriations named behind the policy committee 67, 4 laws; Finance straight 23, 4; Finance named 93, 15.
  Senate: straight to Appropriations/Base Budget 118, 1 law; named 8, 0; Finance straight 53, 19; Finance named 30, 12.
2025-26 (not yet finished when measured): House straight to Appropriations 242, none; named 64, 3.
The main budget bills ("2023 Appropriations Act", H259: House April 6, 2023, Senate May 18, conference report adopted
September 22, law without signature October 3; "2026 Appropriations Act", S257: Senate April 17, 2025, House May 22,
conference report adopted July 2, 2026, signed July 7).

money_facts() -> {"budget": {year: {"S", "H", "final", "gov"}}, "bills": {index: {"nc": [house, committee, kind]}},
"route": {"H"|"S": {"first:Appropriations": [bills, laws], "named:...": [...], ...}, "years": [first, last]}}; kind is
"first" (sent straight to the money committee and still there), "named" (behind the policy committee it's in now) or "in"
(in the money committee after another committee reported it).
"""
import glob, json, os, re

from states.nc import profile as P

MAIN = re.compile(r"^(?:\d{4} )?(?:Current Operations )?Appropriations Act(?: of \d{4})?$", re.I)
GOV = re.compile(r"^(?:\d{4} )?Governor's Budget$", re.I)
MONEY = re.compile(r"^(?:Appropriations(?:/Base Budget)?|Finance)$", re.I)
CH = {"House": "H", "Senate": "S"}


def _days(r, i):
    return [d for d in (r["keyDates"][i] or "").split(";") if d]


def chain(a):
    """"Ref to the Com on Health, if favorable, Appropriations, if favorable, Rules, ..." -> ["Health", "Appropriations",
    "Rules, ..."]; "Re-ref to Judiciary. If fav, re-ref to Finance." -> ["Judiciary", "Finance"]."""
    a = re.sub(r"\s+", " ", a or "")
    a = re.sub(r"^(?:Ref(?:erred)? to the Com(?:mittee)? on|Ref To Com On|Re-ref(?:erred)? to the Com(?:mittee)? on|Re-ref(?:erred)? Com On|Re-ref to|Ref to)\s+", "", a, flags=re.I)
    parts = re.split(r",? if favorable,\s*|\.\s*If fav, re-ref to\s+|,? if fav,? (?:re-ref to )?", a, flags=re.I)
    return [p.strip(" .") for p in parts if p.strip(" .")]


def is_ref(a):
    return bool(re.match(r"(?:re-)?ref", a or "", re.I)) and "stricken" not in (a or "").lower()


def histories(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            b = json.load(open(f))
        except (OSError, ValueError):
            continue
        out[os.path.basename(f)[:-5]] = b.get("history") or []
    return out


def first_ref(hist):
    """Each house's first referral to a committee other than Rules: {house: (kind, money committee, index)}; kind "first"
    (the money committee itself), "named" (behind the policy committee) or "" (neither)."""
    out = {}
    for i, h in enumerate(hist):
        ch, a = CH.get(h.get("chamber")), h.get("action") or ""
        if not ch or ch in out or not is_ref(a):
            continue
        c = chain(a)
        if not c or re.match(r"Rules", c[0]):
            continue
        mid = next((x for x in c[1:] if MONEY.match(x)), None)
        out[ch] = ("first", c[0], i) if MONEY.match(c[0]) else ("named", mid, i) if mid else ("", None, i)
    return out


def now(hist, num):
    """Where the bill is now, read from its last referral in the house it's in: [house, money committee, kind] or None."""
    last = None
    for i, h in enumerate(hist):
        if CH.get(h.get("chamber")) and is_ref(h.get("action")) and chain(h.get("action")):
            last = i
    if last is None:
        return None
    ch, c = CH[hist[last]["chamber"]], chain(hist[last]["action"])
    rest = [re.sub(r"\s+", " ", x.get("action") or "") for x in hist[last + 1:]]
    # (Out of committee for good: passed this house, or on the calendar.)
    if any(re.match(r"passed (?:2nd & )?3rd|placed on cal|cal pursuant|withdrawn from com|ratified|ch\. sl", x, re.I) for x in rest):
        return None
    k = sum(1 for x in rest if re.match(r"reptd fav", x, re.I))
    if k >= len(c) or re.match(r"Rules", c[k]):
        return None
    if MONEY.match(c[k]):
        # (The first referral in this house naming the money committee first: sent straight there.)
        refs = [h for h in hist if CH.get(h.get("chamber")) == ch and is_ref(h.get("action")) and chain(h.get("action")) and not re.match(r"Rules", chain(h.get("action"))[0])]
        straight = k == 0 and refs and MONEY.match(chain(refs[0]["action"])[0])
        return [ch, c[k], "first" if straight else "in"]
    mid = next((x for x in c[k + 1:] if MONEY.match(x)), None)
    return [ch, mid, "named"] if mid else None


def budget(recs):
    out = {}
    for r in recs:
        t = r["title"] or ""
        if GOV.match(t) and r.get("first"):
            y = r["first"][:4]
            out.setdefault(y, {})
            out[y]["gov"] = min(out[y].get("gov", "9999"), r["first"])
        if not MAIN.match(t):
            continue
        for k, i in (("S", 1), ("H", 2)):
            for d in _days(r, i):
                f = out.setdefault(d[:4], {})
                f[k] = min(f.get(k, "9999"), d)
        fin = _days(r, 4)
        if r["stage"] == 5 and fin:
            f = out.setdefault(fin[0][:4], {})
            f["final"] = min(f.get("final", "9999"), fin[0])
    return out


def measure(past):
    route, years = {"H": {}, "S": {}}, []
    for s, recs in sorted((past or {}).items()):
        hs = histories(s)
        n = 0
        for r in recs:
            if r.get("budget") or r["nums"][0] not in hs:
                continue
            for h, (kind, comm, _) in first_ref(hs[r["nums"][0]]).items():
                if not kind:
                    continue
                k = f"{kind}:{'Finance' if comm == 'Finance' else 'Appropriations'}"
                x = route[h].setdefault(k, [0, 0])
                x[0] += 1
                x[1] += r["stage"] == 5
                n += 1
        if n:
            years += [s, s + 1]
    return {**route, "years": [years[0], years[-1]]} if years else {}


def money_facts(recs, session, past=None):
    days = {}
    for s, rs in sorted((past or {}).items()):
        for y, f in budget(rs).items():
            days.setdefault(y, {}).update(f)
    for y, f in budget(recs).items():
        days.setdefault(y, {}).update(f)
    hs, bills = histories(session), {}
    for i, r in enumerate(recs):
        if r.get("budget") or r["stage"] > 2:
            continue
        w = now(hs.get(r["nums"][0]) or [], r["nums"][0])
        if w:
            bills[str(i)] = {"nc": w}
    return {"budget": days, "bills": bills, "route": measure(past)}

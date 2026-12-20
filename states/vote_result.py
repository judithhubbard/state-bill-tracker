"""A vote's result where the record states it and the count alone says otherwise (2026-12-06, docs/data-traps.md).

A roll call with more yeas than nays reads as carried on the page (tracker.html's voteCarried()), but some questions need
more than a majority: a constitutional amendment or veto override two-thirds, Nebraska's cloture 33 votes, a tax bill
three-fifths. The record's own line that day gives the tally and says it failed ("Failed to pass the House, 22-18";
"Cloture failed ..., 31-18 (33 votes needed)"; "House failed to override the veto, 36-21"). mark(record) gives such a
vote result "F" (vote[7]), the same test test/data_check.py makes.

A veto override is decided by its count, not by words (2026-12-18: Congress's H.R. 185, overridden 415-5 in the House, was
written "The House failed to override the veto" and shown failed). override_count() compares the count with the state's
share (states/legislatures.json: `override`, of what `overrideOf`, a larger `overrideMore` for some bills): an override
vote whose count meets it is never marked failed, one short of it is, whatever the words; only a count between what any
reading of the rule needs is left to the record's words. A majority of the members (Alabama, Arkansas, Indiana,
Kentucky, Tennessee, West Virginia) is more than more yeas than nays: 45-40 in Alabama's House of 105 fails (53 needed)."""
import json
import math
import os
import re
from fractions import Fraction

FAIL = re.compile(r"\bfail(?:ed|s)?\b|\bdefeated\b|\blost\b", re.I)
# (An override's line may say only that the veto stood: "Veto sustained Yeas-60 Nays-40".)
SUSTAINED = re.compile(r"\bsustain(?:ed|s)?\b", re.I)
# (Oklahoma's "Measure passed and Emergency failed: Ayes: 79 Nays: 4; Ayes: 58 Nays: 27", "Emergency failed: ...": the bill passed.)
NOT_THE_QUESTION = re.compile(r"amendment|reconsider|motion|emergency failed|special election failed", re.I)
# A veto override: the vote's own question, or the line that day with its tally.
OVERRIDE = re.compile(r"overr+(?:id|od)|notwithstanding the (?:objections|veto)|\bover (?:the )?(?:governor'?s |mayor'?s |president'?s )?veto\b|"
                      r"veto (?:was |of the governor )?sustained|sustain(?:ed|s)? (?:the )?(?:governor'?s? |mayor'?s? )?veto|"
                      r"reconsideration\s*-\s*veto|become (?:a )?law,? the objections", re.I)
# Not the override itself: a line-item veto's items one at a time are each the same share, but a motion about the
# override (to table it, to reconsider it, to postpone it) needs only a majority.
NOT_OVERRIDE = re.compile(r"\btable\b|tabled|reconsider|postpone|special order|refer|previous question|motion to (?:lay|suspend)", re.I)

_FACTS = None


def facts(state):
    """The state's line in states/legislatures.json ({} if none)."""
    global _FACTS
    if _FACTS is None:
        here = os.path.dirname(os.path.abspath(__file__))
        _FACTS = json.load(open(os.path.join(here, "legislatures.json"), encoding="utf-8"))["states"]
    return _FACTS.get(state) or {}


def _need(share, n):
    """Votes needed: share of n ("majority": more than half)."""
    if share == "majority":
        return n // 2 + 1
    return math.ceil(Fraction(share) * n)


def override_need(state, house, yes, no):
    """(low, high): an override vote with fewer yeas than low fell short by any reading of the state's rule, one with
    high or more carried by any reading (None: not known)."""
    f = facts(state)
    share, of, more = f.get("override"), f.get("overrideOf"), f.get("overrideMore")
    if not share:
        return None, None
    seats = f.get("seats") or {}
    of_voting = lambda s: _need(s, yes + no)  # (the share of those voting: what every reading needs at least)
    top = more or share
    if of == "joint":  # (Alaska's two houses together: 40 of 60, 45 for an appropriation)
        n = sum(seats.values())
        return _need(share, n), _need(top, n)
    n = seats.get(house)
    if of in ("present", "voting"):
        # (A member present who doesn't vote counts in "present": the record's yeas and nays are read as those present.)
        return of_voting(share), of_voting(top)
    if of == "serving":  # (Michigan: members elected and serving; a vacancy lowers it)
        return of_voting(share), _need(top, n) if n else None
    if of == "elected" and n:
        return _need(share, n), _need(top, n)
    # Unsure what the share is of (none left: Mississippi, Minnesota and Oregon settled by 2026-12-19): short of it of
    # those voting, or meeting it of every seat.
    return of_voting(share), _need(top, n) if n else None


def override_count(state, house, yes, no):
    """True: the count carried an override by any reading of the state's rule; False: it fell short; None: can't tell."""
    lo, hi = override_need(state, house, yes, no)
    if hi is not None and yes >= hi:
        return True
    if lo is not None and yes < lo:
        return False
    return None


def tally_pattern(v):
    return re.compile(rf"\b{v[4]}\s*-\s*{v[5]}\b|Ayes[,:]?\s*{v[4]}\W+(?:Nays|Noes)[,:]?\s*{v[5]}\b|Yeas?[,:]?\s*=?\s*{v[4]}\W+Nays?[,:]?\s*=?\s*{v[5]}\b|"
                      rf"\bY\s*{v[4]}\s+N\s*{v[5]}\b|\b{v[4]}-Y\s+{v[5]}-N\b", re.I)


def is_override(v, lines):
    """Whether the vote is on overriding a veto: its own question says so, or a line that day with its tally does."""
    q = str(v[2] or "")
    if OVERRIDE.search(q):
        return not NOT_OVERRIDE.search(q)
    pat = tally_pattern(v)
    return any(pat.search(t or "") and OVERRIDE.search(t or "") and not NOT_OVERRIDE.search(t or "") for t in lines)


def says_failed(v, lines, state=None):
    """The record's line that day gives this vote's tally and says it failed (and the count doesn't say it carried)."""
    over = bool(state) and is_override(v, lines)
    if over and override_count(state, v[0], v[4], v[5]) is True:
        return False
    pat = tally_pattern(v)
    return any(pat.search(t) and (FAIL.search(t) or over and SUSTAINED.search(t)) and not NOT_THE_QUESTION.search(t) for t in lines)


def day_lines(r):
    days = {}
    for x in r.get("vers") or []:
        for d, t, *_ in x.get("actions") or []:
            days.setdefault(str(d)[:10], []).append(t or "")
    return days


def veto_day(r):
    kd = r.get("keyDates") or []
    return str(kd[6])[:10] if len(kd) > 6 and kd[6] else ""


def override_votes(r, days=None):
    """The indexes of the record's floor votes on overriding a veto: the vote's own question says so, or a line that day
    with its tally does; or (a vote with no question) it is a house's last floor vote of a day after the veto whose
    lines name an override, the vote tracker.html's override road shows for that house (vetoVotes(): Virginia's "House
    sustained Governor's veto", Alaska's joint session, Kansas's)."""
    days = day_lines(r) if days is None else days
    vd, out, last = veto_day(r), set(), {}
    for i, v in enumerate(r.get("votes") or []):
        if v[1] != "F" or v[4] is None or v[5] is None or (len(v) > 7 and str(v[7] or "").startswith("V")):
            continue
        d, q = str(v[3])[:10], str(v[2] or "")
        lines = days.get(d, [])
        if q:
            if OVERRIDE.search(q) and not NOT_OVERRIDE.search(q):
                out.add(i)
            continue
        if is_override(v, lines):
            out.add(i)
        elif vd and d >= vd and any(OVERRIDE.search(t) and not NOT_OVERRIDE.search(t) for t in lines):
            last[(v[0], d)] = i
    return out | set(last.values())


LINE_TALLY = re.compile(r"\b(\d+)\s*-\s*(\d+)\b|\bY\s*(\d+)\s+N\s*(\d+)\b")


def override_results(r, state, days=None):
    """{vote index: True carried / False short} for the record's override votes the count decides (Alaska's houses
    meeting together: by the joint session's tally on its line, else both houses' votes that day added)."""
    days = day_lines(r) if days is None else days
    votes, idx = r.get("votes") or [], override_votes(r, days)
    out = {}
    if facts(state).get("overrideOf") == "joint":
        for d in {str(votes[i][3])[:10] for i in idx}:
            these = [i for i in idx if str(votes[i][3])[:10] == d]
            m = next((m for t in days.get(d, []) if OVERRIDE.search(t) and not NOT_OVERRIDE.search(t)
                      for m in [LINE_TALLY.search(t)] if m), None)
            y, n = ([int(x) for x in m.groups() if x is not None] if m
                    else [sum(votes[i][4] for i in these), sum(votes[i][5] for i in these)])
            ok = override_count(state, None, y, n)
            if ok is None and m:  # (40 to 44 of 60: an appropriation needs 45; the joint session's own line says)
                t = m.string
                ok = False if FAIL.search(t) or SUSTAINED.search(t) else True if re.search(r"overridden", t, re.I) else None
            if ok is not None:
                out.update({i: ok for i in these})
        return out
    for i in idx:
        ok = override_count(state, votes[i][0], votes[i][4], votes[i][5])
        if ok is not None:
            out[i] = ok
    return out


def mark(r, state=None):
    """Give each of the record's votes the line says failed, with more yeas than nays and no result, result "F"; and each
    override vote with no result its result from the count where the count decides it (state: its code)."""
    days = day_lines(r)
    decided = override_results(r, state, days) if state else {}
    for i, v in enumerate(r.get("votes") or []):
        if v[1] == "R" or (len(v) > 7 and v[7]) or v[4] is None or v[5] is None:
            continue
        if i in decided:
            if decided[i] != (v[4] > v[5]):  # (only where more yeas than nays would read the opposite)
                r["votes"][i] = list(v[:7]) + [("P" if decided[i] else "F")] + list(v[8:])
            continue
        if v[4] <= v[5]:
            continue
        if says_failed(v, days.get(str(v[3])[:10], []), state):
            r["votes"][i] = list(v[:7]) + ["F"] + list(v[8:])
    return r


def settle(recs, state):
    """mark() on every record of a session (build_data.py and test/data_check.py, for every state)."""
    for r in recs:
        mark(r, state)
    return recs

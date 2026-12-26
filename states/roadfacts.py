"""What a bill's road picture shows in the second house (tracker.html's roadOf()), read from its own history, and the
facts the panel tells about a stalled pair (states/twins.py's stalled(): copies each passed only their own house; the
owner, 2026-12-06). Shared by the converters that join copies (twins.py's merge_twins(), New York's, Congress's,
LegiScan's), build_data.py (the shards) and test/data_check.py (check_stalled_pairs()).

- second_report(actions, after): the line where the bill was reported out of a committee of the other house: the first
  report after its own house passed it (`after`, that passage's day), unless it was sent on to another committee there
  later (a referral not to Rules, which only schedules floor votes). The converters' own report lines ("REPORTED", New
  York's "REPORTED", Alabama's "The Local Legislation Committee reported it favorably", Congress's "Reported by ...");
  New York's "REPORTED REFERRED TO WAYS AND MEANS" is a committee sending it to another, not out.
- copy_facts(r, report=None): one copy of a stalled pair, as the panel tells it.
"""
import re

# (Congress's: "Committee on Energy and Natural Resources. Reported by Senator Lee without amendment.", "Reported
# (Amended) by the Committee on Natural Resources."; never "Ordered to be reported" alone, the committee's vote, which a
# report follows. A committee discharged didn't report it: DISCHARGED.)
REPORTED = re.compile(r"^REPORTED(?! REFERRED)\b|^Reported (?:by|favorabl|with|without|out|from)\b|\breported it favorabl|"
                      r"^(?:Committee report|Favorabl[ey] report)|\bReported by (?:Senator|Senators|Mr\.|Ms\.|Mrs\.|the Committee)\b|"
                      r"\bReported \(Amended\) by\b|\bReported (?:with|without) (?:an )?amendments?\b|"
                      # (Minnesota's "Comm report: To pass", Kentucky's "reported favorably", Utah's "Favorable
                      # Recommendation", New Hampshire's "Ought to Pass", a "do pass" recommendation.)
                      r"\bcomm(?:ittee)? report:? to pass\b|\breported favorabl|\bfavorable recommendation\b|\bought to pass\b|"
                      r"\bdo pass\b|\brecommended? (?:that it |it )?(?:do )?pass\b", re.I)
# (Michigan's "motion to discharge committee approved", Congress's "Committee on X discharged".)
DISCHARGED = re.compile(r"\bdischarged\b|\bdischarge (?:the )?committee approved", re.I)
# A report that kills or holds a bill (New Hampshire's "Committee Report: Inexpedient to Legislate", Maine's "Ought Not
# to Pass", "do not pass").
UNFAVORABLE = re.compile(r"\b(?:inexpedient to legislate|ought not to pass|do not pass|unfavorabl)", re.I)
# (Kentucky's last-day "taken from the Orders of the Day; recommitted to Appropriations & Revenue": the session's end, not
# a committee taking the bill up again; SB124 of 2026.)
ENDGAME = re.compile(r"taken from the orders of the day", re.I)
# (Not out of committee: an unfavorable report, a report sending it to another committee, Texas's "Reported engrossed",
# Arkansas's "REPORTED CORRECTLY ENGROSSED" (the clerk's), New Hampshire's "Committee Report: Rereferred to Committee",
# Maine's "Committee report: Ought Not to Pass"; Congress's "Ordered to be reported ...", the committee's vote, until the
# report itself.)
NOT_OUT = re.compile(r"ordered to be reported|\bunfavorabl|engross|enroll|re-?referred|ought not|inexpedient|do not pass|without (?:a )?recommendation.*\bfail|\btabled\b", re.I)
REFERRED = re.compile(r"^(?:REPORTED )?(?:RE-?)?REFERRED TO\s+(.+)|^Referred to (?:the )?(.+)", re.I)
RULES = re.compile(r"\brules\b", re.I)
HEARING = re.compile(r"\bhearing\b", re.I)
# (Any referral: Congress's "Received in the Senate and read twice and referred to the Committee on ...".)
# (West Virginia's "... and sent it on to Judiciary", "Sent to another committee: the Judiciary Committee"; Louisiana's
# "RECOMMITTED TO FINANCE".)
REFERRED_ANY = re.compile(r"(?:re-?)?referred to\b|committed to\b|sent (?:it )?on to\b|sent to another committee", re.I)


def day(d):
    return str(d or "")[:10]


# A passage line, to find where the other house's steps begin ("PASSED HOUSE", New York's "REPASSED SENATE").
PASSED = re.compile(r"\b(?:re)?pass(?:ed|es)?\b|\badopted\b", re.I)
NOT_PASSED = re.compile(r"\bfail|\bdefeated|\bnot passed|\bpassed (?:over|by for)|\bpassed to\b|\bpassed on (?:second|2nd)|engrossment", re.I)


def after_passage(actions, after):
    """The steps after the bill's last passage in its own house (on day `after`): from just after that day's passage
    line (a referral the same day is the other house's: Maryland's, New York's), else from the next day."""
    acts = [(day(d), str(t or "")) for d, t in actions or []]
    at = [i for i, (d, t) in enumerate(acts) if d == after and PASSED.search(t) and not NOT_PASSED.search(t)]
    return acts[at[-1] + 1:] if at else [a for a in acts if a[0] > after]


def elsewhere(t):
    """Whether a line sends the bill to a committee other than Rules (which only schedules floor votes)."""
    m = re.search(r"(?:re-?)?referred to (?:the )?(.+)|committed to (?:the )?(.+)|sent (?:it )?on to (?:the )?(.+)|"
                  r"sent to another committee:? (?:the )?(.+)", t, re.I)
    return bool(m) and not RULES.search(next((g for g in m.groups() if g), ""))


def second_report(actions, after):
    """[day, line] of the report out of the other house's committee after `after` (the bill's last passage in its own
    house), or None: a report line, after a referral there, that doesn't itself send the bill on, with no later line
    sending it to another committee there (Hawaii's "Report adopted; Passed Second Reading and referred to WAM")."""
    if not after:
        return None
    out, referred, killed = None, False, None
    for d, t in after_passage(actions, after):
        if ENDGAME.search(t):
            continue
        if referred and not out and UNFAVORABLE.search(t) and re.search(r"report|recommend", t, re.I):
            # (A report against it: [day, line, "x"], the road's committee stopped there, unless a report for it follows.)
            killed = killed or [d, t, "x"]
            continue
        # (Only after a referral there: Maryland's "REPORTED" the day after a passage, weeks before the other house's
        # committee heard the bill (HB 534 of 2026, heard April 1), isn't that committee's report.)
        if referred and REPORTED.search(t) and not NOT_OUT.search(t) and not elsewhere(t):
            out = out or [d, t]
        elif referred and DISCHARGED.search(t) and not elsewhere(t):
            # (Taken out of the committee without its report: [day, line, "d"], the road's committee skipped.)
            out = out or [d, t, "d"]
        elif REFERRED_ANY.search(t):
            referred = True
            if out and elsewhere(t):
                out = None
        elif out and d > out[0] and HEARING.search(t):
            # (A hearing after the report: the committee still has it. Maryland's ReportDate for the second house, March
            # 10, before its hearing on March 24: HB 1263 of 2026.)
            out = None
    return out or killed


SUSPENSION = re.compile(r"\bsuspend(?:ed)? the rules\b|\bunder suspension\b", re.I)
NO_COMMITTEE = re.compile(r"\(no committee\)|without reference to (?:a )?committee|for printing", re.I)


def committee_skips(r, refs_recorded=True):
    """{house ("S" or "A"): why} for each house that passed the record's lead bill with no committee of its own acting
    (2026-12-06, the owner: the road drew "Committee ✓" there): "d" its committee discharged without a report (Congress's
    HR1721, "Senate Committee on Commerce ... discharged by Unanimous Consent"), "n" no committee: passed under suspension
    of the rules with no report (HR1011), never referred there (S195, "Held at the desk."), or referred only for printing
    (Idaho's H931, "referred to JRA for Printing"). Only positive evidence counts: a house whose history names a referral
    and a passage but no report stays ✓ (many states record no report line). refs_recorded: the state's histories name
    referrals (else "never referred" isn't evidence)."""
    if not r.get("vers") or r.get("stage", 0) < 2:
        return {}
    v = r["vers"][0]
    acts = [(day(d), str(t or "")) for d, t in v.get("actions") or []]
    kd = list(r.get("keyDates") or []) + [""] * 7
    days = {"S": sorted(day(d) for d in str(kd[1] or "").split(";") if d), "A": sorted(day(d) for d in str(kd[2] or "").split(";") if d)}
    own = own_house(v["p"])
    other = "A" if own == "S" else "S"
    if not days[own]:
        return {}
    segs = {own: [a for a in acts if a[0] <= days[own][0]]}
    if days[other] and days[other][0] >= days[own][-1]:
        segs[other] = [a for a in after_passage(acts, days[own][-1]) if a[0] <= days[other][0]]
    votes = r.get("votes") or []
    out = {}
    for h, seg in segs.items():
        if not seg:
            continue
        lo, hi = seg[0][0], seg[-1][0]
        rep = any(REPORTED.search(t) and not NOT_OUT.search(t) for _, t in seg) or any(
            v_[1] not in ("F", "R") and (v_[0] == "S") == (h == "S") and lo <= day(v_[3]) <= hi and (v_[4] or 0) > (v_[5] or 0)
            for v_ in votes)
        if rep:
            continue
        refs = [t for _, t in seg if REFERRED_ANY.search(t) and not NO_COMMITTEE.search(t)]
        if any(DISCHARGED.search(t) and not re.search(r"fail|defeat|lost|withdrawn", t, re.I) for _, t in seg) and refs:
            out[h] = "d"
        elif any(NO_COMMITTEE.search(t) for _, t in seg) and not refs:
            out[h] = "n"
        elif refs_recorded and not refs and any(PASSED.search(t) and not NOT_PASSED.search(t) for _, t in seg):
            out[h] = "n"
        elif refs and any(SUSPENSION.search(t) for _, t in seg):
            out[h] = "n"
    return out


def own_house(p):
    """A copy's own house as the record's passage flags name it: "S" for the Senate's numbers, "A" for the other house
    (whatever the state calls it)."""
    return "S" if str(p).startswith("S") else "A"


def copy_facts(r, report=None):
    """[number, "S" or "A" (its own house), the days it passed its own house, the day its passage was reset ("" if
    never: New York's January return, Washington's), its report out of the other house's committee as [day, line] (0 if
    none), its floor votes in the other house as [day, yes, no, result], its referral to a committee there as [day, line]
    (0 if none)]. r: the copy's own record before the pair was
    joined (one bill: its keyDates, votes and versions' histories). report: the converter's own reading of the second
    house's report, where it has one; else second_report() on the copy's history."""
    p = r["nums"][0]
    h = own_house(p)
    kd = list(r.get("keyDates") or []) + [""] * 7
    days = sorted({day(d) for d in str(kd[1 if h == "S" else 2] or "").split(";") if d})
    reset = day(kd[3])
    other = (lambda x: x != "S") if h == "S" else (lambda x: x == "S")
    acts = sorted((a for v in r.get("vers") or [] for a in v.get("actions") or []), key=lambda a: day(a[0]))
    rep = report if report is not None else second_report(acts, days[-1] if days else "")
    votes = [[day(v[3]), v[4], v[5], (v[7] if len(v) > 7 else "") or ""] for v in r.get("votes") or []
             if v[1] == "F" and other(v[0])]
    return [p, h, days, reset, rep or 0, votes, second_referral(acts, days[-1] if days else "") or 0]


def second_referral(actions, after):
    """[day, line] of the bill's latest referral to a committee after `after` (its last passage in its own house: so, in
    the other house), or None. (The latest, the committee it's in now: Alaska's HB 17 of 2025-26, referred to "State
    Affairs, then Finance" and on to Finance after State Affairs' report, read "it never got out of the Senate State
    Affairs, then Finance Committee"; 2026-12-25.)"""
    return next(([d, t] for d, t in reversed(after_passage(actions, after)) if REFERRED_ANY.search(t)), None) if after else None


def counts(c):
    """(the copy's last passage in its own house, whether it still counts: not before its reset)."""
    last = c[2][-1] if c[2] else ""
    return last, bool(last) and not (c[3] and last <= c[3])

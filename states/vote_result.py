"""A vote's result where the record states it and the count alone says otherwise (2026-12-06, docs/data-traps.md).

A roll call with more yeas than nays reads as carried on the page (tracker.html's voteCarried()), but some questions need
more than a majority: a constitutional amendment or veto override two-thirds, Nebraska's cloture 33 votes, a tax bill
three-fifths. The record's own line that day gives the tally and says it failed ("Failed to pass the House, 22-18";
"Cloture failed ..., 31-18 (33 votes needed)"; "House failed to override the veto, 36-21"). mark(record) gives such a
vote result "F" (vote[7]), the same test test/data_check.py makes."""
import re

FAIL = re.compile(r"\bfail(?:ed|s)?\b|\bdefeated\b|\blost\b", re.I)
# (Oklahoma's "Measure passed and Emergency failed: Ayes: 79 Nays: 4; Ayes: 58 Nays: 27", "Emergency failed: ...": the bill passed.)
NOT_THE_QUESTION = re.compile(r"amendment|reconsider|motion|emergency failed|special election failed", re.I)


def says_failed(v, lines):
    pat = re.compile(rf"\b{v[4]}\s*-\s*{v[5]}\b|Ayes[,:]?\s*{v[4]}\W+(?:Nays|Noes)[,:]?\s*{v[5]}\b|Yeas[,:]?\s*{v[4]}\W+Nays[,:]?\s*{v[5]}\b", re.I)
    return any(pat.search(t) and FAIL.search(t) and not NOT_THE_QUESTION.search(t) for t in lines)


def mark(r):
    """Give each of the record's votes the line says failed, with more yeas than nays and no result, result "F"."""
    days = {}
    for x in r.get("vers") or []:
        for d, t, *_ in x.get("actions") or []:
            days.setdefault(str(d)[:10], []).append(t or "")
    for i, v in enumerate(r.get("votes") or []):
        if v[1] == "R" or v[4] <= v[5] or (len(v) > 7 and v[7]):
            continue
        if says_failed(v, days.get(str(v[3])[:10], [])):
            r["votes"][i] = list(v[:7]) + ["F"] + list(v[8:])
    return r

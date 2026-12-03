"""Laws a legislature referred to the voters: statutes, bond acts and tax questions that take effect only if the voters
approve them (2026-12-03, the owner: "mark them as sent to the voters and add their results, as Colorado does"; Nevada's
SB 428 of 2023, 2024's Question 5; New Jersey's school bond act, S2293 of 2018, 2018's Public Question 1).

They're entered by hand in states/<st>/ballot_results.json beside the constitutional amendments' results, each with
"referred": true and its official source: a result ("approved"/"rejected", as an amendment's) or, before the election,
"scheduled" with its day. mark() then treats the record as Colorado's converter treats a bill referred to the voters
(states/co/convert.py's `ballot`): `ballot` set and stage 3, "Passed both houses; goes to the voters" until the result,
then "Approved by voters (November 2024, 62% yes)", whether or not the governor signed it first (most bond acts are
signed: the history still shows the signature, and the panel's grey line says "Signed ...; sent to the voters", or
"Enacted ..." without one: tracker.html's referredWord()). They
are not counted as laws, as constitutional amendments aren't.

Called on every session's records by build_data.py (compute()) and test/data_check.py, after the converter."""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))


def entries(state):
    try:
        raw = json.load(open(os.path.join(HERE, state, "ballot_results.json")))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in raw.items() if isinstance(v, dict) and v.get("referred") and v.get("source")}


def base(n):
    return re.sub(r"(?<=\d)[A-Z]$", "", str(n).replace(" ", "").upper())


def mark(state, session, recs):
    """Sets `ballot` (and stage 3) on the session's records named in ballot_results.json as referred laws. Returns the
    numbers marked; an entry naming no record is left for data_check (missing())."""
    want = {base(k.partition(":")[2]) for k in entries(state) if k.partition(":")[0] == str(session)}
    done = []
    if not want:
        return done
    for r in recs:
        nums = {base(n) for n in list(r.get("nums") or []) + list(r.get("base") or [])}
        if not nums & want or "const" in (r.get("topics") or []):
            continue
        r["ballot"] = True
        if r.get("stage") in (4, 5):
            r["stage"] = 3
        done.append(r["nums"][0])
    return done


def missing(state, session, recs):
    """Entries for the session whose number is no record's (data_check FAILs on these)."""
    have = {base(n) for r in recs for n in list(r.get("nums") or []) + list(r.get("base") or [])}
    return sorted(k for k in entries(state) if k.partition(":")[0] == str(session) and base(k.partition(":")[2]) not in have)

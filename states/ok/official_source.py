#!/usr/bin/env python3
"""Oklahoma's bills from the Legislature's own records (2026-12-30, being built; the owner: "The more I can move off
legiscan the better"): each bill's history from the House and Senate Journals (states/ok/journal_history.py, which reads
the texts house_journal.py and senate_journal.py keep), its authors and long title from its first reading, made into
Open States' table shape and then into the folders LegiScan's downloads make by states/ok/openstates_source.py's
build(), so states/ok/convert.py reads them unchanged. The roll calls aren't put here: convert.py's house_roll_calls()
and senate_roll_calls() add every House file's and Senate Journal's vote to whichever copy it reads. The Governor's
actions after the session ends (in no journal) come from the Secretary of State's file there too (sos.py).

Kept in data/ok/official/<odd year>/ (LegiScan's folder shape). profile.py's SOURCE = "official" (or OK_SOURCE in the
environment) builds the site from it, for the Legislatures not in LEGISCAN_KEPT.

Not here yet: bill texts' links, staff summaries ("What it does": summaries.json keeps LegiScan's), the hearing calendar
(the House's own meetings come from house_agendas.py), prefiled bills before the session's first day (their first reading
is that day), special sessions.

Usage: python3 states/ok/official_source.py [odd year ...]   (builds from the kept texts; no download)
       python3 states/ok/official_source.py --compare 2025   (each bill's stage, this copy against LegiScan's)
"""
import os, re, sys
from collections import Counter

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states.ok import profile as P

BASE = os.path.join(P.DATA, "official")
# (The order of a day's steps, where the journals don't give one: a Senate vote or report has no place in the text.)
RANK = {k: i for i, k in enumerate(["first", "authors", "referred", "reassigned", "recommendation", "report", "withdrawn", "placed", "general_order",
                                    "amended", "advanced", "passed", "failed", "engrossment", "engrossed", "amendments",
                                    "conference", "returned", "passed_other", "enrollment", "enrolled", "governor_sent",
                                    "governor", "override"])}
# (Not shown: the other house's passage as a message reports it (that house's own journal has the vote), and "Advanced to
# Third Reading", which LegiScan's copy has for 55 of the Senate's 1,100 General Order steps.)
SHOWN = set(RANK) - {"passed_other", "advanced"}


def senate_vote_line(e):
    """LegiScan's words for a Senate roll call: "Measure passed: Ayes: 38 Nays: 5", "Measure and Emergency passed: ...",
    "Emergency passed: ...", "Veto overridden: ..."."""
    q, c = (e.get("question") or "").lower(), e.get("counts") or {}
    tally = f"Ayes: {c.get('aye', 0)} Nays: {c.get('nay', 0)}"
    ok = e["kind"] == "passed"
    if "notwithstanding" in q or "veto" in q:
        return f"Veto {'overridden' if ok else 'sustained'}: {tally}"
    if re.match(r"passage of the emergency", q):
        return f"Emergency {'passed' if ok else 'failed'}: {tally}"
    if "emergency" in q:
        return f"Measure and Emergency {'passed' if ok else 'failed'}: {tally}"
    return f"Measure {'passed' if ok else 'failed'}: {tally}"


def senate_report_line(e):
    how = re.sub(r",", "", (e.get("motion") or "DO PASS").strip())
    how = "Do Pass" + how[7:].lower() if how.upper().startswith("DO PASS") else how.capitalize()
    return f"Reported {how} {e.get('committee')} committee; CR filed"


def authors_of(text, own):
    """[(name, house, primary)] from a first reading's "Adams of the House and Coleman of the Senate", "Culver and Lowe
    (Dick) of the House and Kern of the Senate", "Stanley et al. of the Senate and Harris of the House", "Jett" (own
    house only): the first named of each house its principal author."""
    out = []
    parts = re.split(r"\s+of the (House|Senate)\b(?:\s+and\s+)?", text.strip().rstrip("."))
    if len(parts) == 1:
        parts = [parts[0], "Senate" if own == "S" else "House", ""]
    for i in range(0, len(parts) - 1, 2):
        names, h = parts[i], "S" if parts[i + 1] == "Senate" else "H"
        names = [n.strip() for n in re.split(r",\s*|\s+and\s+", re.sub(r"\s+et al\.?", "", names)) if n.strip()]
        for k, n in enumerate(names):
            out.append((n, h, k == 0))
    return out


def tables_of(key):
    """Open States' table shape ({"bills", "votes"}) for the Legislature whose first year is key."""
    from states.ok import journal_history as JH, journals as J, senate_journal as SJ, house_journal as HJ
    events = JH.derived(JH.journal_events(key))
    # (Each bill's long title as last printed: the other house's first reading, the bill as its own house passed it.)
    titles = {}
    for y in (key, key + 1):
        for day, d in sorted(SJ.load_texts(y).items()):
            titles.update(J.titles(d["text"]))
        for n, d in sorted(HJ.load_texts(y).items()):
            titles.update(J.titles(d["text"]))
    bills = {}
    for num, ev in events.items():
        m = re.fullmatch(r"(HB|SB|HJR|SJR)(\d+)", num)
        if not m or not any(e["kind"] == "first" for e in ev):
            continue
        own = num[0]
        # (A referral to the next committee, derived from the report before it, comes after that report.)
        ev = sorted((e for e in ev if e["kind"] in SHOWN),
                    key=lambda e: (e["date"], RANK["report"] + 0.5 if e.get("derived") and e["kind"] == "reassigned" else RANK.get(e["kind"], 99), e.get("pos", 0)))
        actions, seen = [], set()
        for e in ev:
            line = senate_vote_line(e) if e["ch"] == "S" and e["kind"] in ("passed", "failed") else \
                senate_report_line(e) if e["ch"] == "S" and e["kind"] == "report" else e["action"]
            k = (e["date"], e["ch"], line)
            if k in seen:  # (a message printed in both journals, a governor's action in two)
                continue
            seen.add(k)
            actions.append([len(actions), e["date"], {"H": "lower", "S": "upper"}[e["ch"]], line, []])
        first = next(e for e in ev if e["kind"] == "first" and e["ch"] == own) if any(e["kind"] == "first" and e["ch"] == own for e in ev) \
            else next(e for e in ev if e["kind"] == "first")
        sponsors = [[n, None, primary, "primary" if primary else "cosponsor"] for n, h, primary in authors_of(first.get("authors") or "", own)]
        # ("Authored by Senator Hamilton (principal Senate author)", later: a principal author too.)
        for e in ev:
            a = re.match(r"Authored by (?:Senator|Representative) (.+?) \(principal (?:House|Senate) author\)$", e["action"])
            if e["kind"] == "authors" and a and a.group(1) not in [s[0] for s in sponsors]:
                sponsors.append([a.group(1), None, True, "primary"])
        title = titles.get(num) or ""
        bills[f"ocd-bill/ok-{key}-{num}"] = {
            "identifier": f"{m.group(1)} {m.group(2)}", "title": title, "abstract": "", "classification": ["bill"],
            "subject": [], "org": {"H": "lower", "S": "upper"}[own], "session": str(key), "actions": actions,
            "sponsors": sponsors, "versions": []}
    return {"bills": bills, "votes": {}, "_meta": {"file": "the House and Senate Journals"}}


def build(key):
    from states.ok import openstates_source as OS
    from states import openstates_tables as OT
    tables = tables_of(key)
    if not tables["bills"]:
        return 0, tables  # (no journal yet: the Legislature's first day is in February)
    db = OT.people_db(OS.BASE)  # (Open States' people repository, public domain: the members' records)
    # (openstates_source.build() writes into its module's BASE: pointed at ours for the call, never at its own copy.)
    base = OS.BASE
    OS.BASE = BASE
    try:
        n = OS.build(key, tables, db)
    finally:
        OS.BASE = base
    return n, tables


def compare(key):
    """Each bill's stage from this copy against LegiScan's (both through convert.py, the roll calls merged into each)."""
    from states.ok import convert as C, openstates_source as OS
    P.SOURCE, P.LEGISCAN_KEPT = "legiscan", P.LEGISCAN_KEPT
    C._LOADED.clear()
    a = {r["nums"][0]: r for r in C.load_session(key)[0]}
    P.SOURCE, kept = "openstates", set(P.LEGISCAN_KEPT)
    P.LEGISCAN_KEPT = set()
    base = OS.BASE
    OS.BASE = BASE
    try:
        C._LOADED.clear()
        b = {r["nums"][0]: r for r in C.load_session(key)[0]}
    finally:
        OS.BASE, P.LEGISCAN_KEPT, P.SOURCE = base, kept, "legiscan"
    same, diff = Counter(), []
    for num, r in a.items():
        o = b.get(num)
        if not o:
            same["only LegiScan's"] += 1
            continue
        same["same stage" if o["stage"] == r["stage"] else "different stage"] += 1
        if o["stage"] != r["stage"]:
            diff.append((num, r["stage"], o["stage"]))
    same["only the journals'"] = len(set(b) - set(a))
    print(f"{key}: {len(a)} records in LegiScan's copy, {len(b)} in the journals'; {dict(same)}")
    print("  stage pairs (LegiScan's, the journals'):", Counter((x[1], x[2]) for x in diff).most_common(12))
    print("  e.g.", diff[:15])
    return a, b


if __name__ == "__main__":
    if "--compare" in sys.argv:
        compare(int(sys.argv[sys.argv.index("--compare") + 1]))
    else:
        from states import window as W
        for k in [int(x) for x in sys.argv[1:] if x.isdigit()] or sorted({y - (y % 2 == 0) for y in W.years() if y >= 2025}):
            print(k, build(k)[0], "files written")

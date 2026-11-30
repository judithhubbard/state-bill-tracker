"""California's Appropriations suspense file, from the history and version tables (2026-11-30, the owner:
notes/budget-and-bills.md). money_facts(recs, session) -> DATA.moneyFacts on the current session's page:

- "suspense": {house: {"own"|"other": {"days": {year: the suspense hearing}, "held": n, "placed": m}}}: each
  Appropriations Committee's suspense hearing by year (the day it held the most bills "under submission"), for its own
  house's bills ("own": May) and the other house's ("other": August), and of the bills placed on that suspense file in
  the last two sessions, how many it held. tracker.html's suspenseStep() reads them.
- "fiscal": bills still before a policy committee whose latest version is marked for a fiscal committee
  (BILL_VERSION_TBL's fiscal_committee): they go to Appropriations next if they pass (2023-24: 84% of such bills that
  left a committee were sent there; 2025-26: 83%). tracker.html's aheadLine() says so.
"""
import os, re
from collections import Counter, defaultdict

from .convert import rows, committees, folder, NUM


def _approps(session):
    """Location codes of each house's Appropriations Committee: {"CX25": "A", "CS61": "S"}."""
    return {code: h for code, (h, name) in committees(session).items() if name.lower() == "appropriations"}


def _suspense(sessions):
    days = defaultdict(Counter)        # (house, kind, year) -> {day: bills held}
    placed, held = defaultdict(set), defaultdict(set)
    for s in sessions:
        if not os.path.exists(os.path.join(folder(s), "BILL_HISTORY_TBL.dat")):
            continue
        appr = _approps(s)
        for r in rows(s, "BILL_HISTORY"):
            m, code, t = NUM.match(r[0] or ""), r[11] or "", r[3] or ""
            if not m or code not in appr or m[1] not in ("AB", "SB"):
                continue
            h = appr[code]
            kind = "own" if m[1][0] == h else "other"
            key = (h, kind)
            if "suspense file" in t:
                placed[key].add((s, r[0]))
            elif re.search(r"under submission", t):
                held[key].add((s, r[0]))
                days[(h, kind, (r[2] or "")[:4])][(r[2] or "")[:10]] += 1
    out = {}
    for (h, kind), bills in placed.items():
        e = out.setdefault(h, {}).setdefault(kind, {"days": {}})
        e["placed"], e["held"] = len(bills), len(held[(h, kind)] & bills)
    for (h, kind, y), c in days.items():
        day, n = c.most_common(1)[0]
        if n >= 20 and h in out and kind in out[h]:
            out[h][kind]["days"][y] = day
    return out


def money_facts(recs, session):
    sus = _suspense([session - 2, session])
    # (Days from older sessions too, for "usually mid-May".)
    for h, kinds in _suspense([session - 4]).items():
        for kind, e in kinds.items():
            if h in sus and kind in sus[h]:
                sus[h][kind]["days"] = {**e["days"], **sus[h][kind]["days"]}
    # Each bill's latest version's fiscal_committee flag (the lowest version_num is the latest).
    latest = {}
    for r in rows(session, "BILL_VERSION"):
        v = int(r[2] or 99)
        if r[1] not in latest or v < latest[r[1]][0]:
            latest[r[1]] = (v, r[9])
    fiscal = set()
    for bid, (_, flag) in latest.items():
        m = NUM.match(bid)
        if m and flag == "Yes":
            fiscal.add(m[1] + m[2])
    # Only bills not yet decided by Appropriations, still before a committee.
    keep = []
    for r in recs:
        if r["stage"] > 2 or not r["nums"] or r["nums"][0] not in fiscal:
            continue
        if any(re.search(r"\bAPPR\b|Appropriations|suspense file", t, re.I) for v in r["vers"] for _, t in v["actions"]):
            continue
        keep.append(r["nums"][0])
    return {"suspense": sus, "fiscal": sorted(keep)}

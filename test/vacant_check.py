#!/usr/bin/env python3
"""Nobody in a seat marked vacant is listed as a member, now or next year (2026-12-11, the owner: the 2027 pages had the
late Andrea Stewart-Cousins as "Sen.-elect"). A profile's VACANT is {seat: the day}; VACANT_WHO names who left,
{seat: name}. Fails when a vacant seat has no name there; when that person is among states/elected_members_2026.json's
winners for the same house or is one of the state's leaders. Run by test/check.sh and, every day, test/data_check.py."""
import importlib, json, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def problems(st, P):
    from states.seated import same_member
    out, vacant, who = [], getattr(P, "VACANT", None) or {}, getattr(P, "VACANT_WHO", None) or {}
    for extra in set(who) - set(vacant):
        out.append(f"VACANT_WHO has {extra}, which VACANT doesn't")
    winners = (json.load(open(os.path.join(HERE, "states", "elected_members_2026.json"), encoding="utf-8")).get(st) or {}).get("members", [])
    for seat in vacant:
        name = who.get(seat)
        if not name:
            out.append(f"VACANT has {seat}, with no name in VACANT_WHO")
            continue
        for row in winners:
            winner = row[3] if st == "us" else row[2]
            if row[0] == seat[0] and same_member(winner, name):
                out.append(f"{name} left {seat}, but is among 2027's members (states/elected_members_2026.json)")
        for x in list((getattr(P, "LEADERS", None) or {}).values()) + list((getattr(P, "LEADERS_NEXT", None) or {}).values()):
            if x and same_member(x[0], name):
                out.append(f"{name} left {seat}, but is listed as {x[1]}")
    return out


if __name__ == "__main__":
    bad = 0
    for st in sorted(d for d in os.listdir(os.path.join(HERE, "states")) if os.path.exists(os.path.join(HERE, "states", d, "profile.py"))):
        for m in problems(st, importlib.import_module(f"states.{st}.profile")):
            print(f"FAIL  {st}: {m}")
            bad = 1
    print("Vacant seats: " + ("see above" if bad else "ok"))
    sys.exit(bad)

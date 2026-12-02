"""New York: the Senate's Open Legislation API (fetch_bills.py's server; NYSENATE_API_KEY, or ~/.nysenate_api_key), which
carries both houses' bills: one request for the bill and one for its same-as bill in the other house, since our record
is the pair (A44 and S11 are one row): the stage is states/ny/convert.py's bill_stage() of each, the furthest wins, and
the lines are both bills' actions. recent(): one request, the API's update list for the last week (bills whose
status or actions changed)."""
import re
import urllib.parse
from datetime import date, timedelta

PACE = 1.0
API = "https://legislation.nysenate.gov/api/3/bills/"
# What the converter leaves out or the January reset (states/ny/convert.py reads it as a return, not a step).
ROUTINE = re.compile(r"^(?:print number|amend(?:ed)? and recommit|amend \(t\) and recommit|enacting clause stricken)", re.I)


def key(ctx):
    k = ctx.key("NYSENATE_API_KEY", "~/.nysenate_api_key")
    if not k:
        raise RuntimeError("no Senate API key")
    return k


def stage(b):
    """bill_stage() of the API's record (states/ny/convert.py), with the milestone types as fetch_bills.py keeps them."""
    ms = {m.get("statusType") for m in (b.get("milestones") or {}).get("items") or []}
    if b.get("signed") or "SIGNED_BY_GOV" in ms:
        return 5
    if b.get("vetoed") or "VETOED" in ms:
        return 6
    if "DELIVERED_TO_GOV" in ms:
        return 4
    if {"PASSED_SENATE", "PASSED_ASSEMBLY"} <= ms:
        return 3
    if ms & {"PASSED_SENATE", "PASSED_ASSEMBLY"}:
        return 2
    if ms & {"SENATE_FLOOR", "ASSEMBLY_FLOOR"}:
        return 1
    return 0


def one(session, num, ctx):
    d = ctx.json(f"{API}{session}/{num}?" + urllib.parse.urlencode({"key": key(ctx), "view": "no_fulltext"}))
    return (d or {}).get("result") if (d or {}).get("success") else None


def official(session, num, ctx):
    b = one(session, num, ctx)
    if not b:
        return None
    bills = [b]
    act = (b.get("amendments") or {}).get("items") or {}
    same = [s.get("basePrintNo") for v in act.values() for s in ((v.get("sameAs") or {}).get("items") or [])]
    other = next((s for s in same if s and s[0] != num[0]), None)
    if other:
        o = one(session, other, ctx)
        if o:
            bills.append(o)
    from stages import rank
    best = max((stage(x) for x in bills), key=rank)
    lines = [[a.get("date", ""), a.get("text", "")] for x in bills for a in (x.get("actions") or {}).get("items") or []]
    return {"lines": lines, "stage": best, "url": f"https://www.nysenate.gov/legislation/bills/{session}/{num}"}


def recent(session, ctx, since):
    """Bills the API updated since then (one page of up to 1,000)."""
    now = date.today() + timedelta(days=1)
    d = ctx.json(f"{API}updates/{since}T00:00:00/{now.isoformat()}T00:00:00?" +
                 urllib.parse.urlencode({"key": key(ctx), "limit": 1000, "type": "processed"}))
    out = []
    for u in ((d or {}).get("result") or {}).get("items") or []:
        bid = u.get("id") or {}
        if str(bid.get("session")) == str(session) and bid.get("basePrintNo") and bid["basePrintNo"] not in out:
            out.append(bid["basePrintNo"])
    return out

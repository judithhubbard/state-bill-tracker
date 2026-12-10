"""New Jersey: the Legislature's own website API (www.njleg.gov, robots.txt "Allow: /"), one request a bill:
/api/billDetail/billHistory/<A1234>/<session>, the same history lines as the bill's page and the download's bulk
database (pub.njleg.gov's DB<session>_TEXT.zip, too big to read for a sample). The stage is decided from the lines,
which are always worded the same way: "Approved P.L.2026, c.32.", "Absolute Veto", "Conditional Veto", "Passed Both
Houses", "Passed by the Senate"."""
import json, re

PACE = 1.0
API = "https://www.njleg.gov/api/billDetail/billHistory/"


def stage_of(lines):
    stage, houses = 0, set()
    for _, w in lines:
        if re.search(r"^Approved\b|Line Item Veto", w, re.I):
            stage = 5
        elif re.search(r"Absolute Veto|Pocket Veto", w, re.I) and stage != 5:
            stage = 6
        elif re.search(r"Conditional Veto", w, re.I):
            stage = 3
        elif re.search(r"Passed Both Houses", w, re.I) and stage in (0, 2, 3):
            stage = 4  # (our converter reads passing both houses as sent to the governor: NJ presents it at once)
        elif re.search(r"Reading on Concurrence", w, re.I) and stage == 3:
            stage = 2  # (back in its own house, to agree to the other's changes: not passed by both yet. S687 of 2026)
        elif re.search(r"^Passed (?:by )?the (Senate|Assembly)|^Passed (Senate|Assembly)", w, re.I) and stage < 3:
            m = re.search(r"(Senate|Assembly)", w)
            houses.add(m.group(1))
            stage = 3 if len(houses) == 2 else 2
    return stage


def official(session, num, ctx):
    if not re.match(r"^(A|S|ACR|SCR|AJR|SJR)\d+$", num):
        return None
    try:
        rows = json.loads(ctx.get(f"{API}{num}/{session}"))
    except Exception as e:
        if getattr(e, "code", None) == 404:
            return None
        raise
    if not rows:
        return None
    lines = [[r.get("ActionDate", ""), r.get("HistoryAction", "")] for r in rows]
    return {"lines": lines, "stage": stage_of(lines),
            "url": f"https://www.njleg.gov/bill-search/{session}/{num}"}

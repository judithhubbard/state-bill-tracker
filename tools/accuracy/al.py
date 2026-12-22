"""Alabama: the Legislature's open REST API (states/al/api.py's, since 2026-12-21: the GraphQL endpoint this read before
answers 403 since 2026-12-02, and its old address a 308), two requests a bill: /instruments/<session>/<number> for the
record (currentStatus, lastAction, actNbr) and /histories/<session>/<number> for its lines. No key; GET only; a second
between requests."""
import json, re

PACE = 1.0
API = "https://alaleg.gov/api"
# Lines states/al/convert.py doesn't show as steps (amendments' paperwork).
ROUTINE = re.compile(r"^Pending (?:third reading|Committee Action)|^Engrossed|^Enrolled$|^Ready to Enroll|"
                     r"Signature Requested|^Clerk of the House Certification|^Secretary of the Senate Certification", re.I)


def official(session, num, ctx):
    if not re.fullmatch(r"(HB|SB)\d+", num):
        return None
    s = f"{session}RS"
    head = {"Accept": "application/json"}
    rec = json.loads(ctx.get(f"{API}/instruments/{s}/{num}", headers=head) or "null")
    recs = [rec] if isinstance(rec, dict) and rec.get("instrumentNbr") else []
    hist = []
    if recs:
        h = json.loads(ctx.get(f"{API}/histories/{s}/{num}", headers=head) or "[]")
        hist = sorted(h if isinstance(h, list) else [], key=lambda x: x.get("id") or 0)  # (id order, as api.py saves them)
    if not recs:
        return None
    b = recs[0]
    lines = [[(h.get("calendarDate") or "")[:10], h.get("matter") or ""] for h in hist]
    if b.get("actNbr"):
        # (The converter's "Became law: Act 2025-403": ALISON's history ends with the act's number.)
        lines.append([(b.get("lastActionDate") or "")[:10], f"Became law: Act {b['actNbr']}"])
    return {"lines": lines, "status": b.get("currentStatus"),
            "url": f"https://alison.legislature.state.al.us/bill-search?tab=0&billNumber={num}&sessionYear={session}"}

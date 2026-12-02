"""Alabama: ALISON's GraphQL endpoint (states/al/fetch.py's: the queries its own pages send), one request a bill
asking for the bill's record (currentStatus, lastAction, actNbr) and its history lines together. No robots.txt; the
download keeps a second between requests."""
import json, re

PACE = 1.0
ENDPOINT = "https://alison.legislature.state.al.us/graphql"
# Lines states/al/convert.py doesn't show as steps (amendments' paperwork).
ROUTINE = re.compile(r"^Pending (?:third reading|Committee Action)|^Engrossed|^Enrolled$|^Ready to Enroll|"
                     r"Signature Requested|^Clerk of the House Certification|^Secretary of the Senate Certification", re.I)


def q(s):
    return json.dumps(s)


def official(session, num, ctx):
    if not re.fullmatch(r"(HB|SB)\d+", num):
        return None
    s = f"{session}RS"
    query = (f"query {{ instruments(where: {{sessionAbbreviation: {{eq: {q(s)}}}, instrumentNbr: {{eq: {q(num)}}}}}) "
             f"{{ data {{ instrumentNbr currentStatus lastAction lastActionDate actNbr }} }} "
             f"instrumentHistories(where: {{sessionAbbreviation: {{eq: {q(s)}}}, instrumentNbr: {{eq: {q(num)}}}}}, "
             f"order: [\"id\", \"ASC\"], limit: 500) {{ data {{ id calendarDate body matter rollCallNbr yeas nays }} }} }}")
    raw = ctx.get(ENDPOINT, data=json.dumps({"query": query, "variables": {}}).encode(),
                  headers={"Accept": "application/json", "Content-Type": "application/json"})
    a = (json.loads(raw).get("data") or {})
    recs = (a.get("instruments") or {}).get("data") or []
    hist = (a.get("instrumentHistories") or {}).get("data") or []
    if not recs:
        return None
    b = recs[0]
    lines = [[(h.get("calendarDate") or "")[:10], h.get("matter") or ""] for h in hist]
    if b.get("actNbr"):
        # (The converter's "Became law: Act 2025-403": ALISON's history ends with the act's number.)
        lines.append([(b.get("lastActionDate") or "")[:10], f"Became law: Act {b['actNbr']}"])
    return {"lines": lines, "status": b.get("currentStatus"),
            "url": f"https://alison.legislature.state.al.us/bill-search?tab=0&billNumber={num}&sessionYear={session}"}

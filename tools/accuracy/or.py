"""Oregon: the Legislature's OData API (api.oregonlegislature.gov/odata/odataservice.svc/, the download's source), one
request a bill: MeasureHistoryActions filtered to the session (<year>R1) and the measure. The stage is read from the
lines (generic: signed, vetoed)."""
import json, re, urllib.parse

PACE = 2.0  # (the server drops connections now and then when asked faster)
API = "https://api.oregonlegislature.gov/odata/odataservice.svc"
ROUTINE = re.compile(r"^First reading\. Referred to (?:Speaker|President)'s desk|^Recommendation:|"
                     r"^Effective date|^Chapter \d+, \(\d{4} Laws\)|^Assigned to Subcommittee|"
                     r"^Work Session (?:held|scheduled|cancelled)|^Public Hearing (?:held|scheduled|cancelled)|"
                     r"^Informational Meeting|^Possible|Rules suspended\. Carried over|^Third reading\. Carried over", re.I)


def official(session, num, ctx):
    m = re.match(r"([A-Z]+?)(\d+)$", num)
    if not m:
        return None
    flt = (f"SessionKey eq '{session}R1' and MeasurePrefix eq '{m.group(1)}' and MeasureNumber eq {int(m.group(2))}")
    url = f"{API}/MeasureHistoryActions?" + urllib.parse.urlencode({"$filter": flt, "$format": "json"})
    rows = json.loads(ctx.get(url, headers={"Accept": "application/json"}, tries=4)).get("value") or []
    if not rows:
        return None
    rows.sort(key=lambda r: (r.get("ActionDate") or "", r.get("MeasureHistoryId") or 0))
    lines = [[(r.get("ActionDate") or "")[:10], (r.get("ActionText") or "").strip()] for r in rows]
    return {"lines": lines,
            "url": f"https://olis.oregonlegislature.gov/liz/{session}R1/Measures/Overview/{m.group(1)}{int(m.group(2))}"}

"""Ohio: the Legislative Service Commission's API (search-prod.lis.state.oh.us/api/v2/, the download's server; the
legislature's websites turn programs away), two requests a bill, as the download reads it: its actions
(/general_assembly_<136>/legislation/<hb13>/actions/) and its versions (/legislation/<hb13>/), whose enrolled version
carries the days it went to the governor and was signed (the actions don't: Ohio's trap, states/oh/NOTES.md). Those
two days become lines, so the generic reading sees the delivery and the signature."""
import json, re

PACE = 1.0
API = "https://search-prod.lis.state.oh.us/api/v2"
ROUTINE = re.compile(r"^Introduced$|Co-?sponsor|Fiscal|Effective", re.I)


def official(session, num, ctx):
    m = re.match(r"(HB|SB|HJR|SJR)(\d+)$", num)
    if not m:
        return None
    base = f"{API}/general_assembly_{(int(session) - 1753) // 2}/legislation/{num.lower()}"
    hdr = {"Accept": "application/json"}
    try:
        acts = json.loads(ctx.get(f"{base}/actions/", headers=hdr))
    except Exception as e:
        if getattr(e, "code", None) == 404:
            return None
        raise
    vers = json.loads(ctx.get(f"{base}/", headers=hdr))
    if not acts and not vers:
        return None
    lines = []
    for a in acts or []:
        words = a.get("description") or a.get("action") or ""
        if a.get("committee"):
            words += f" ({a['committee']})"
        lines.append([(a.get("occurred") or "")[:10], f"{a.get('chamber') or ''}: {words}".strip(": ")])
    en = next((v for v in vers or [] if v.get("version_id") == "EN"), None)
    if en:
        if en.get("to_governor_date") not in (None, "None", ""):
            lines.append([en["to_governor_date"][:10], "Sent to the Governor"])
        if en.get("governor_signed_date") not in (None, "None", ""):
            lines.append([en["governor_signed_date"][:10], "Signed by the Governor"])
    return {"lines": lines, "url": f"https://www.legislature.ohio.gov/legislation/{(int(session) - 1753) // 2}/{num.lower()}"}

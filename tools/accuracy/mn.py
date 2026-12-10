"""Minnesota: the Revisor of Statutes' Bill Status API (states/mn/fetch.py's server and address,
api.revisor.mn.gov/bills/v1/94/<year introduced>/0/HF/10/), one request a bill: each house's actions with their dates,
and the law (chapter) number. The year in the address is the one the bill was introduced in: taken from the download's
saved list (data/mn/<year>/list.json), else the session's first year, then its second. api.revisor.mn.gov has no
robots.txt; the download keeps a second between requests.

Our record of a bill joins its companion's (HF 1 and SF 1219): only the lead file is read here, so a later step on the
companion shows as ours being ahead, never as a mismatch."""
import json, re, threading
import xml.etree.ElementTree as ET
import accuracy as A

PACE = 1.0
API = "https://api.revisor.mn.gov/bills/v1"
# Lines states/mn/convert.py doesn't show as steps: authors, journal paperwork, printing.
ROUTINE = re.compile(r"^(?:Authors? (?:added|stricken)|Author stricken|Chief author|Secretary of State|"
                     r"Effective date|Engrossed|Printed|Pursuant to|Rule 4\.20|Rule 45|Hearing|Joint rule 2\.03|"
                     r"Comm report: .*\(Rule 12\.10\)|Presentment date)", re.I)
_LISTS, _LOCK = {}, threading.Lock()


def legislature(session):
    return 94 + (int(session) - 2025) // 2


def uri(folder, num, ctx):
    with _LOCK:
        if folder not in _LISTS:
            try:
                _LISTS[folder] = json.load(open(ctx.path(folder, "list.json")))
            except (OSError, ValueError):
                _LISTS[folder] = {}
        u = (_LISTS[folder].get(num) or {}).get("uri")
    return "https://" + u if u else None


def official(session, num, ctx):
    # Special sessions' bills are in the regular session's record as "HFXA2" (HF 2 of the 1st special session; XB the
    # 2nd ...: states/mn/NOTES.md; the light files' "HFS2"), saved in data/mn/<year>-s<n>/.
    m = re.fullmatch(r"(H|S)F([S-Z]?)(\d+)", re.sub(r"X([A-H])(?=\d)", lambda x: chr(ord(x.group(1)) + 18), num))
    if not m:
        return None
    kind, sp, n = m.group(1) + "F", (ord(m.group(2)) - ord("R")) if m.group(2) else 0, m.group(3)
    found = [(f"{y}-s{sp}" if sp else str(session)) for y in (int(session), int(session) + 1)]
    u = next((x for x in (uri(f, f"{kind}{n}", ctx) for f in dict.fromkeys(found)) if x), None)
    tries = [u] if u else [f"{API}/{legislature(session)}/{y}/{sp}/{kind}/{n}/" for y in (int(session), int(session) + 1)]
    root = None
    for t in tries:
        try:
            body = ctx.get(t, binary=True)
        except Exception as e:
            if getattr(e, "code", None) == 404:
                continue
            raise
        r = ET.fromstring(body)
        if (r.findtext("FILE_NUMBER") or "").strip() == n:
            root = r
            break
    if root is None:
        return None
    lines = []
    for house in ("HOUSE", "SENATE"):
        last = ""
        for a in root.findall(f"ACTIONS/{house}/ACTION"):
            t = re.sub(r"\s+", " ", a.findtext("ACTION_TEXT") or "").strip()
            desc = (a.findtext("ACTION_DESCRIPTION") or "").strip()
            # (As states/mn/convert.py: the governor's, presentment and Secretary of State lines carry their day in the
            # description, "05/20/26", "Chapter 120 05/27/26", often with no ACTION_DATE; else the line above's.)
            d = (a.findtext("ACTION_DATE") or "")[:10]
            if not d and re.match(r"Presented to Governor|Presentment|Governor|Secretary of State|Chapter", t):
                dm = re.search(r"\d\d?/\d\d?/\d\d(?:\d\d)?", desc)
                d = A.iso(dm.group(0)) if dm else ""
            d = d or last
            last = d
            if re.match(r"Governor approval|Governor's action Approval", t):
                t = "Approved by governor"
            elif re.match(r"Governor veto|Governor's action Veto", t):
                t = "Vetoed by governor" + (" (line-item)" if re.search(r"line|item", t + desc, re.I) else "")
            elif re.match(r"Presented to Governor|Presentment date", t):
                t = "Presented to governor"
            words = " ".join(x for x in (t, (a.findtext("COMMITTEE_NAME") or "").strip(),
                                          (a.findtext("ROLL_CALL") or "").strip()) if x)
            lines.append([d, words])
    law = (root.findtext("LAW_NUMBER") or "").strip()
    return {"lines": lines, "law": law,
            "url": f"https://www.revisor.mn.gov/bills/bill.php?b={'House' if kind == 'HF' else 'Senate'}"
                   f"&f={kind}{n}&ssn={sp}&y={session}"}

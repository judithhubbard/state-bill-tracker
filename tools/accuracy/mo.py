"""Missouri: the two houses' own sources, as states/mo/fetch.py reads them.
- Senate bills (SB, SJR): the Senate's "All Actions" list (www.senate.mo.gov/BillTracking/Bills/BillInformation?...
  &handler=Actions: both houses' steps), one request a bill; the bill's id from the download's saved Senate list
  (data/mo/<year>/senate/list.json), else the list page itself (one request a run). No crawl delay; a second apart.
- House bills (HB, HJR): the House's XML export of the bill (documents.house.mo.gov/xml/261-HB2.xml), whose robots.txt
  sets a 20-second crawl delay: 40 seconds here (the download may be reading it too), and at most HOUSE_MAX House bills
  a day, so the state stays within its time; the rest are reported as not read."""
import json, os, re, sys, time
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.mo.convert import mdy, text  # noqa: E402
import accuracy as A  # noqa: E402

PACE = 1.5
HOUSE = "https://documents.house.mo.gov"
SENATE = "https://www.senate.mo.gov"
HOUSE_PACE, HOUSE_MAX = 40, 3
ROUTINE = re.compile(r"^Prefiled|^Read First Time|^Read Second Time|^Perfected|^Referred: Fiscal Review|"
                     r"^Reported to the Senate|^Placed on|^Hearing (?:Scheduled|Conducted|Cancelled)|"
                     r"^Executive Session|^Delivered to Secretary of State|^Signed by Senate President|"
                     r"^Signed by House Speaker|^Signed by Speaker|^Reported Truly Perfected|^Bill Combined|"
                     r"^Public Hearing|^Taken Up|^Laid Over|^Formal Calendar|^Informal Calendar|"
                     r"^SA \d|^SS for|^HA \d|^HCS|^SCS|^Motion|^Referred to Rules|^Rules -|"
                     r"^Second read and referred|^Offered|^Adopted|^Withdrawn", re.I)
_HOUSE = {"last": 0.0, "n": 0}
_IDS = {}


def senate_ids(year, ctx):
    if year not in _IDS:
        rows = None
        try:
            rows = json.load(open(ctx.path(str(year), "senate", "list.json")))
        except (OSError, ValueError):
            page = ctx.get(f"{SENATE}/BillTracking/Bills/BillList?year={year}&session=R")
            i = page.find("const bills = ")
            if i >= 0:
                rows, _ = json.JSONDecoder().raw_decode(page, i + len("const bills = "))
        _IDS[year] = {f"{r['billPrefix']}{r['billSuffix']}".upper(): r for r in rows or []}
    return _IDS[year]


def official(session, num, ctx):
    year = int(session)
    m = re.match(r"(HB|HJR|SB|SJR)(\d+)$", num)
    if not m:
        return None
    if num.startswith("S"):
        r = senate_ids(year, ctx).get(num)
        if not r:
            return None
        url = (f"{SENATE}/BillTracking/Bills/BillInformation?year={year}&billId={r['billId']}&billPrefix={r['billPrefix']}"
               f"&billSuffix={r['billSuffix']}&handler=Actions")
        page = ctx.get(url)
        if 'id="actionsTable"' not in page:
            raise RuntimeError("no actions table")
        lines = [[mdy(text(d)), text(a)] for d, a, j in re.findall(
            r'<td class="col--date"[^>]*>(.*?)</td>\s*<td class="col--action"[^>]*>(.*?)</td>\s*<td>(.*?)</td>', page, re.S)]
        return {"lines": lines, "url": f"{SENATE}/BillTracking/Bills/BillInformation?year={year}&billid={r['billId']}"}
    if _HOUSE["n"] >= HOUSE_MAX:
        raise A.Gap(f"not read: at most {HOUSE_MAX} House bills a day (the House's 20-second crawl delay)")
    gap = HOUSE_PACE - (time.time() - _HOUSE["last"])
    if _HOUSE["last"] and gap > 0:
        time.sleep(gap)
    _HOUSE["n"] += 1
    url = f"{HOUSE}/xml/{year % 100:02d}1-{num}.xml"
    try:
        body = ctx.get(url, tries=1)
    finally:
        _HOUSE["last"] = time.time()
    if "<ROOT" not in body:
        return None
    bi = ET.fromstring(body).find("BillInformation")
    if bi is None:
        return None
    lines = [[(a.findtext("PubDate") or "")[:10], re.sub(r"\s+", " ", a.findtext("Description") or "")]
             for a in bi.findall("Action")]
    return {"lines": lines, "url": url}

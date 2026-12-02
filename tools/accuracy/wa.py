"""Washington: the Legislature's web services (states/wa/fetch.py's server), one request a bill: its history
(GetLegislativeStatusChangesByBillNumber), each line carrying the bill's current status code ("C 44 L 25" a chapter of
the laws, a veto flag). recent(): one request, the status changes of the last week (the download's own change feed)."""
import re
import xml.etree.ElementTree as ET
from datetime import date, timedelta

PACE = 1.0
API = "https://wslwebservices.leg.wa.gov/LegislationService.asmx/"
NS = "{http://WSLWebServices.leg.wa.gov/}"
BILL_ID = re.compile(r"(?:\d?E?\d?S?)(HB|SB|HJR|SJR) (\d+)")
# What states/wa/convert.py leaves out of a history.
ROUTINE = re.compile(r"^Prefiled for introduction|^Rules suspended\. Placed on (?:second|third) reading|"
                     r"^Placed on second reading by Rules", re.I)


def biennium(session):
    s = int(session)
    return f"{s}-{str(s + 1)[2:]}"


def rows(xml):
    root = ET.fromstring(xml)
    return [{k.tag.replace(NS, ""): (k.text or "").strip() for k in el} for el in root]


def official(session, num, ctx):
    m = re.match(r"([HS])(B|JR)(\d+)$", num)
    if not m:
        return None
    s = int(session)
    hist = rows(ctx.get(API + "GetLegislativeStatusChangesByBillNumber?" +
                        f"biennium={biennium(session)}&billNumber={m.group(3)}&beginDate={s - 1}-11-01&endDate={s + 2}-01-31"))
    ids = [BILL_ID.search(h.get("BillId", "")) for h in hist]
    mine = [h for h, i in zip(hist, ids) if i and i.group(1) + i.group(2) == num]
    if not mine:
        return None
    lines = [[h["ActionDate"][:10], h.get("HistoryLine", "")] for h in mine]
    cur = mine[-1]
    status, veto, partial = cur.get("Status", "").strip(), cur.get("Veto") == "true", cur.get("PartialVeto") == "true"
    stage = None
    if re.match(r"C \d+ L \d+", status):
        stage = 5
    elif veto and not partial:
        stage = 6
    elif re.match(r"Del to Gov|Gov", status, re.I) and not veto:
        stage = 4
    return {"lines": lines, "stage": stage, "status": status,
            "url": f"https://app.leg.wa.gov/billsummary?BillNumber={m.group(3)}&Year={s}"}


def recent(session, ctx, since):
    today = date.today()
    xml = ctx.get(API + "GetLegislativeStatusChangesByDateRange?" +
                  f"biennium={biennium(session)}&beginDate={since}&endDate={(today + timedelta(days=1)).isoformat()}")
    out = []
    for h in rows(xml):
        m = BILL_ID.search(h.get("BillId", ""))
        if m:
            k = m.group(1) + m.group(2)
            if k not in out:
                out.append(k)
    return out

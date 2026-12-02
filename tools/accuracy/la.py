"""Louisiana: each bill's page on legis.la.gov (BillInfo.aspx?s=26RS&b=HB1&sbi=y, the page states/la/fetch.py reads;
no robots.txt), read with that script's own bill(). One request a bill; the download's pace is a second apart."""
import os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.la import fetch as F  # noqa: E402

PACE = 2.0
ROUTINE = re.compile(r"^Read by title|^Received in the|^Sent to the Governor|^Enrolled|^Signed by the (?:President|Speaker)|"
                     r"^Prefiled|^Under the rules, provisionally referred|^Rules suspended|^Sent to the House|"
                     r"^Sent to the Senate|^Ordered (?:engrossed|enrolled|returned|reengrossed|to the)|^Taken by the Clerk|"
                     r"^Notice|^Scheduled for floor debate|^Returned to the calendar|^Withdrawn|^Becomes Act|"
                     r"^Effective date", re.I)


def official(session, num, ctx):
    if not re.match(r"(HB|SB)\d+$", num):
        return None
    year = int(session)
    url = f"{F.LEGIS}/BillInfo.aspx?s={year % 100:02d}RS&b={num}&sbi=y"
    page = ctx.get(url)
    if "ctl00_PageBody_LabelBillID" not in page:
        return None
    b = F.bill(page, num, year)
    lines = [[h.get("day"), h.get("action") or ""] for h in b.get("history") or []]
    if not lines:
        return None
    st = b.get("status") or ""
    stage = 5 if re.search(r"Signed by the Governor|Becomes Act|Act \d+", st) and "Vetoed" not in st else \
        6 if re.match(r"Vetoed", st) else None
    return {"lines": lines, "stage": stage, "status": st, "url": url}

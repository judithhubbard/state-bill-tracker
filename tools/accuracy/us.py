"""Congress: the Government Publishing Office's BILLSTATUS file for one bill (govinfo.gov's bulk data, the same files
states/us/fetch.py reads, one at a time instead of the Congress's zip): one request a bill. Its actions are the
Library of Congress's and each chamber's floor lines (some days listed twice); its "laws" names a public law."""
import re
import xml.etree.ElementTree as ET

PACE = 1.0
BULK = "https://www.govinfo.gov/bulkdata/BILLSTATUS"
TYPES = {"HR": "hr", "S": "s", "HJRES": "hjres", "SJRES": "sjres"}
# Lines states/us/convert.py doesn't show as steps, or that come after the outcome (paperwork).
ROUTINE = re.compile(r"^Motion to reconsider laid on the table|^Message on Senate action sent to the House|"
                     r"^Message on House action received in Senate|^Held at the desk|^Received in the (?:House|Senate)|"
                     r"^Star Print ordered|^Cosponsor|^Sponsor introductory remarks|^Committee Hearings Held|"
                     r"^Ordered to be Reported|^Subcommittee Hearings Held|^Became Public Law|^Signed by President|"
                     r"^Presented to President", re.I)


def congress(session):
    return (int(session) - 1789) // 2 + 1


def official(session, num, ctx):
    m = re.match(r"(HR|S|HJRES|SJRES)(\d+)$", num)
    if not m:
        return None
    c, t, n = congress(session), TYPES[m.group(1)], m.group(2)
    url = f"{BULK}/{c}/{t}/BILLSTATUS-{c}{t}{n}.xml"
    try:
        xml = ctx.get(url, binary=True)
    except Exception as e:
        if getattr(e, "code", None) == 404:
            return None
        raise
    bill = ET.fromstring(xml).find("bill")
    if bill is None:
        return None
    lines = [[a.findtext("actionDate") or "", (a.findtext("text") or "").strip()] for a in bill.findall("actions/item")]
    stage = None
    if bill.findall("laws/item"):
        stage = 5
    elif any(re.match(r"Vetoed by President|Pocket Vetoed", w) for _, w in lines) and \
            not any("over veto" in w.lower() or "objections of the president" in w.lower() and "agreed" in w.lower() for _, w in lines):
        stage = 6
    # (The latest real step: what the converter shows is the floor or committee step, not the law's paperwork, which
    # ROUTINE leaves out; the law itself is the stage.)
    return {"lines": lines, "stage": stage,
            "url": f"https://www.congress.gov/bill/{c}th-congress/{'house' if t.startswith('h') else 'senate'}-"
                   f"{'bill' if t in ('hr', 's') else 'joint-resolution'}/{n}"}

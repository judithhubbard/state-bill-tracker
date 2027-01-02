"""Congress: the Government Publishing Office's BILLSTATUS file for one bill (govinfo.gov's bulk data, the same files
states/us/fetch.py reads, one at a time instead of the Congress's zip): one request a bill. With a Congress.gov API key
(CONGRESS_API_KEY or ~/.congress_api_key) the actions come from the API instead, a second request (2026-12-02): GovInfo's
files show an action a day or more late, so checking against them alone missed a site a day behind (H.R. 2347's final
House vote of Dec 1). Its actions are the
Library of Congress's and each chamber's floor lines (some days listed twice); its "laws" names a public law."""
import json, os, re
import xml.etree.ElementTree as ET
from datetime import date, timedelta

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


def api_key():
    k = os.environ.get("CONGRESS_API_KEY", "").strip()
    path = os.path.expanduser("~/.congress_api_key")
    if not k and os.path.exists(path):
        k = open(path).read().strip()
    return k


def api_lines(c, t, n, ctx):
    """[[date, text]] from the Congress.gov API, oldest last as the file lists them; None without a key or on failure."""
    k = api_key()
    if not k:
        return None
    out, off = [], 0
    try:
        while True:
            d = json.loads(ctx.get(f"https://api.congress.gov/v3/bill/{c}/{t}/{n}/actions?format=json&limit=250&offset={off}",
                                   headers={"X-Api-Key": k}))
            acts = d.get("actions", [])
            out += [[a.get("actionDate") or "", (a.get("text") or "").strip()] for a in acts]
            if len(acts) < 250:
                return out
            off += 250
    except Exception:  # noqa: BLE001
        return None


def white_house(c, num, sent):
    """5 or 6 for a bill the White House has announced signed or vetoed (data/us/<congress>/whitehouse.json, read from its
    statements by states/us/whitehouse.py) while Congress's record, days behind over the holidays, still ends at "Presented
    to President" (2027-01-02: three of the day's sample failed for being ahead of it). For 45 days: after that Congress's
    record should have it, and the difference counts again."""
    try:
        w = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "us", str(c), "whitehouse.json"))).get(num)
    except (OSError, ValueError):
        return None
    if not w or w["date"] < sent or w["date"] < (date.today() - timedelta(45)).isoformat():
        return None
    return 6 if w["what"] == "vetoed" else 5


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
    newer = api_lines(c, t, n, ctx)
    if newer and max(d for d, _ in newer) >= max([d for d, _ in lines] or [""]):
        lines = newer
    stage = None
    if bill.findall("laws/item"):
        stage = 5
    elif any(re.match(r"Became (?:Public|Private) Law", w) for _, w in lines):
        stage = 5
    elif any(re.match(r"Vetoed by President|Pocket Vetoed", w) for _, w in lines) and \
            not any("over veto" in w.lower() or "objections of the president" in w.lower() and "agreed" in w.lower() for _, w in lines):
        stage = 6
    if stage is None and any(w.startswith("Presented to President") for _, w in lines):
        stage = white_house(c, num, max(d for d, w in lines if w.startswith("Presented to President")))
    # (The latest real step: what the converter shows is the floor or committee step, not the law's paperwork, which
    # ROUTINE leaves out; the law itself is the stage.)
    return {"lines": lines, "stage": stage,
            "url": f"https://www.congress.gov/bill/{c}th-congress/{'house' if t.startswith('h') else 'senate'}-"
                   f"{'bill' if t in ('hr', 's') else 'joint-resolution'}/{n}"}

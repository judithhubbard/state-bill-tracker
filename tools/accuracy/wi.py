"""Wisconsin: the bill's own page on docs.legis.wisconsin.gov (states/wi/fetch.py's server), one request a bill:
/<year>/proposals/reg/<asm|sen>/<bill|joint_resolution>/<ab1>, read by the download's own parse_bill(): its history
rows and the page's "Status:" line. An Act number in the history is a law; the words give a veto or presentment.
Pace: the download waits a second between requests; this waits two."""
import re
from states.wi import fetch as F
from accuracy import _retry as R

PACE = 2.0
# Lines states/wi/convert.py doesn't date as a step a visitor sees (paperwork, journal notes).
ROUTINE = re.compile(r"^Fiscal (?:estimate|note)|^LRB correction|^Report correctly enrolled|^Published |"
                     r"^Read first time|^Printed engrossed|^Representatives? .* added as|^Senators? .* added as|"
                     r"co-?sponsor|^Report (?:approved|vetoed) by the Governor on|^Received from (?:Assembly|Senate)$|"
                     r"^Ordered immediately messaged|^Rules suspended|^Placed on calendar|^Available for scheduling|"
                     r"^Referred to calendar|^Withdrawn from calendar", re.I)


def official(session, num, ctx):
    if not re.match(r"(?:A|S)(?:B|JR)\d+$", num):
        return None
    url = F.SITE + F.page_path(int(session), num)
    page = R.get(ctx, url, timeout=60)
    if page is None:
        return None
    b = F.parse_bill(page, num, int(session))
    if not b.get("history"):
        return None
    lines = [[h["date"], h["action"]] for h in b["history"]]
    text = " ".join(t for _, t in lines)
    stage = None
    if re.search(r"Report approved by the Governor|Published .* Act \d|\bAct \d+\b", text) and \
            not re.search(r"Report vetoed by the Governor", text, re.I):
        stage = 5
    elif re.search(r"Report vetoed by the Governor", text, re.I) and not re.search(r"Report approved by the Governor", text):
        stage = 5 if re.search(r"\bpassed notwithstanding the objections|veto overridden", text, re.I) else 6
    out = {"lines": lines, "status": b.get("status"), "url": url}
    if stage is not None:
        out["stage"] = stage
    return out

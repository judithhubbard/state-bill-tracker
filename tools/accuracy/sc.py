"""South Carolina: the bill search on www.scstatehouse.gov (/billsearch?billnumbers=3020&session=126&summary=B&
headerfooter=1, as states/sc/fetch.py asks it, here for one number), read with that script's own parse_search(). One
request a bill; the download's pace is a second apart."""
import os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.sc import fetch as F  # noqa: E402

PACE = 2.0
# Lines the converter doesn't show as steps: effective dates and Act numbers listed last, journal paperwork.
ROUTINE = re.compile(r"^Effective date|^Act No\.|^Scrivener|^Member\(s\) request name|^Request for debate|"
                     r"^Debate interrupted|^Roll call|^Minority report|^Recorded vote|^Requests for debate|"
                     r"^Debate adjourned|^Carried over|^Reconsider|^Motion|^Points of order|^Recalled|"
                     r"^Ordered enrolled|^Ratified|^Committee report: Favorable", re.I)


def official(session, num, ctx):
    m = re.match(r"([HS])(\d+)$", num)
    if not m:
        return None
    sess = 126 + (int(session) - 2025) // 2
    url = f"{F.SITE}/billsearch?billnumbers={m.group(2)}&session={sess}&summary=B&headerfooter=1"
    recs = F.parse_search(ctx.get(url))
    if recs is None:
        raise RuntimeError("not a results page")
    rec = next((r for r in recs if r["chamber"] == m.group(1) and r["number"] == int(m.group(2))), None)
    if not rec:
        return None
    lines, last_ref = [], None
    for h in rec.get("history") or []:
        # A prefiled bill is referred in December and again, to the same committee, when introduced in January: the
        # converter keeps the first.
        r = re.search(r"[Rr]eferred to (?:the )?Committee on (.+)$", h["action"])
        if r:
            c = (h.get("chamber"), r.group(1).strip().lower())
            if c == last_ref:
                continue
            last_ref = c
        lines.append([h["date"], h["action"]])
    return {"lines": lines, "url": f"{F.SITE}/billsearch.php?billnumbers={m.group(2)}&session={sess}&summary=B"}

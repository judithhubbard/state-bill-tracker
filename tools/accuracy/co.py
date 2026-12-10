"""Colorado: the bill's own page on leg.colorado.gov (states/co/fetch.py's server; bill pages are allowed by its
robots.txt), one request a bill: /bills/<HB26-1001> (our "HB1001" of 2026), read by the download's own parse_bill():
its history (date, chamber, action) and session laws. A session-law chapter or "Governor Signed" makes a law, "Governor
Vetoed" a veto. Pace: the download waits 3 seconds (the site answers 429 faster); this waits 6."""
import re
from states.co import fetch as F
from accuracy import _retry as R

PACE = 6.0
ROUTINE = re.compile(r"^Signed by the (?:Speaker|President)|^Effective|^Fiscal|^Printed", re.I)


def official(session, num, ctx):
    m = re.match(r"([HS](?:B|CR))(\d+)$", num)
    if not m:
        return None
    key = f"{m.group(1)}{str(session)[2:]}-{int(m.group(2)):03d}"  # (Senate bills: "SB26-027")
    url = f"{F.SITE}/bills/{key}"
    page = R.get(ctx, url, headers={"Accept": "text/html"}, timeout=60, tries=2)
    if page is None or key not in page:
        return None
    b = F.parse_bill(page, key)
    lines = [[h["date"], h["action"] or ""] for h in b.get("history") or [] if h.get("date")]
    if not lines:
        return None
    text = " | ".join(t for _, t in lines)  # (apart: "Sent to the Governor" then "Signed by the President" isn't "Governor Signed")
    stage = None
    if any((x.get("chapter") or "").strip() for x in b.get("sessionLaws") or []) or \
            re.search(r"Governor Signed|Became Law|Veto Overridden", text, re.I):
        stage = 5
    elif re.search(r"Governor Vetoed", text, re.I):
        stage = 6
    out = {"lines": lines, "status": b.get("status"), "url": url}
    if stage is not None:
        out["stage"] = stage
    return out

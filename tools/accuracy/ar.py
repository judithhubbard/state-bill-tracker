"""Arkansas: the Legislature's bill page on arkleg.state.ar.us (/Bills/Detail?id=HB1001&ddBienniumSession=2025%2F2026F),
which states/ar/fetch.py reads for sessions with no kept copy of the Bureau's data files, parsed with its own
bill_page(); one request a bill (robots.txt allows all agents but ChatGPT's, no crawl delay; the download goes a second
apart). The daily data files (webftp.blr.arkansas.gov) are whole-session files, too big to read for a sample."""
import os, re, sys

PACE = 2.0
SITE = "https://arkleg.state.ar.us"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ar import fetch as F  # noqa: E402  (its parser only; it downloads nothing on import)

# Lines states/ar/convert.py keeps that aren't the bill's progress (or that the files time later than the step).
ROUTINE = re.compile(r"^Introduced and Filed|^Filed|^Read first time|^Placed on|"
                     r"Returned (?:From|to) (?:the )?(?:House|Senate)(?: as)?$|^Received from the", re.I)


def code(session):
    y = int(session)
    return f"{y - (y + 1) % 2}%2F{y}{'R' if y % 2 else 'F'}", f"{y}{'R' if y % 2 else 'F'}"


def official(session, num, ctx):
    q, sess = code(session)
    url = f"{SITE}/Bills/Detail?id={num}&ddBienniumSession={q}"
    rec = F.bill_page(ctx.get(url), sess, num)
    if not rec:
        return None
    lines = [[a["Action Datetime"][:10], a["Action"]] for a in rec.get("actions") or []]
    stage = 5 if rec.get("Act Number") else None
    return {"lines": lines, "stage": stage, "status": rec.get("Status"), "url": url}

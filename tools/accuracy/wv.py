"""West Virginia: each bill's history page on www.wvlegislature.gov/Bill_Status/ (states/wv/fetch.py's pages, allowed
by its robots.txt, one request at a time, at most one a second), read with states/wv/convert.py's own row pattern.
One request a bill."""
import os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.wv.convert import ROW, iso as wv_iso, text  # noqa: E402

PACE = 1.5
SITE = "https://www.wvlegislature.gov/Bill_Status/"
ROUTINE = re.compile(r"^Filed for introduction|^On (?:1st|2nd|3rd|first|second|third) reading|^Read (?:1st|2nd|3rd|first|second|third) time|"
                     r"^Laid over|^To Governor|Chapter \d+, Acts|^Effective|^Ordered to|^Communicated|^Reported by the Clerk|"
                     r"^Title amendment|^Amendment|^Committee amendment|^Request|^Motion|^Senate requests|^House requests|"
                     r"^Immediate consideration|^Unfinished business|^Special calendar|^Pending|^Reference dispensed|"
                     r"^Constitutional rule|^Read 1st", re.I)


def official(session, num, ctx):
    m = re.match(r"([HS])(B|JR)(\d+)$", num)
    if not m:
        return None
    h, kind, n = m.groups()
    if kind == "B":
        url = f"{SITE}Bills_history.cfm?input={n}&year={session}&sessiontype=RS&btype=bill"
    else:
        url = f"{SITE}Resolution_History.cfm?input={n}&year={session}&sessiontype=RS&billtype=jr&houseorig={h.lower()}"
    try:
        page = ctx.get(url)
    except Exception as e:
        if getattr(e, "code", 0) == 404:
            return None
        raise
    rows = []
    for i, (hh, com, t, d, j) in enumerate(ROW.findall(page)):
        t = text(t)
        if t and d:
            day = wv_iso(d)
            # The governor's lines carry their own day ("Vetoed by Governor 4/1/2026" on a row of 4/2), as the
            # converter's gov_date() reads them.
            g = re.search(r"Governor (\d{1,2}/\d{1,2}/\d{2,4})", t)
            if g:
                day = wv_iso(g.group(1))
            rows.append((day, -i, t))
    rows.sort()
    lines, sent = [], set()
    for day, _, t in rows:
        r = re.match(r"To (?:House |Senate )?(.+?)(?: then .*)?$", t)
        if r and not re.match(r"To (?:Governor|conference)", t, re.I):
            c = r.group(1).strip().lower()
            if c in sent:
                continue  # back from a subcommittee, or the same referral written again (the converter's refer())
            sent.add(c)
        lines.append([day, t])
    if not lines:
        return None
    return {"lines": lines, "url": url}

"""New Hampshire: the General Court's bill docket page on gc.nh.gov (/bill_status/legacy/bs2016/bill_docket.aspx?lsr=10
&sy=2026), one request a bill. Its robots.txt asks every agent for an 11-second crawl delay, which the download obeys:
here 22 seconds, since a download may be reading the server at the same time. The download itself reads only the daily
whole-session data files (dynamicdatadump), too big for a sample; the pages are keyed by LSR number, which comes from
the download's saved LSRs_<year>.txt (data/nh/<biennium's first year>/), so without the saved copy nothing is checked.
A docket line's own date ("Ought to Pass: MA VV 01/07/2026") is the step's, as states/nh/convert.py reads it; the
page's date column is when it was entered."""
import html, os, re

PACE = 22.0
PAGE = "https://gc.nh.gov/bill_status/legacy/bs2016/bill_docket.aspx"
# Announcements of meetings (dated the meeting), which aren't steps the converter shows as the bill's latest.
ROUTINE = re.compile(r"^(?:Public )?Hearing|^Subcommittee Work Session|^Executive Session|^Work Session|"
                     r"^Pending Motion|^Proposed|Amendment #?\d+[^;]*(?:filed|proposed)|^Sponsors? (?:added|withdrawn)", re.I)
_lsr = {}


def lsrs(session, ctx):
    if session not in _lsr:
        y = int(session)
        first = y - (y + 1) % 2
        out = {}
        path = ctx.path(str(first), f"LSRs_{y}.txt")
        try:
            for line in open(path, encoding="utf-8-sig", errors="replace"):
                f = line.rstrip("\r\n").split("|")
                if len(f) > 10 and f[10]:
                    out[f[10].replace(" ", "")] = str(int(f[1]))
        except OSError:
            raise RuntimeError(f"no saved {os.path.relpath(path, ctx.data)} to find LSR numbers in")
        _lsr[session] = out
    return _lsr[session]


def official(session, num, ctx):
    lsr = lsrs(session, ctx).get(num)
    if not lsr:
        return None
    url = f"{PAGE}?lsr={lsr}&sy={int(session)}&txtsessionyear={int(session)}&txtbillnumber={num}"
    t = ctx.get(url)
    if "Bill not found" in t[:3000]:
        return None
    lines = []
    for r in re.findall(r'<tr class="docket-row[^"]*"[^>]*>(.*?)</tr>', t, re.S):
        cells = [" ".join(html.unescape(re.sub(r"<span class=\"visually-hidden\">.*?</span>|<[^>]+>", "", c)).split())
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(cells) < 3:
            continue
        own = re.search(r"\b(\d{1,2}/\d{1,2}/\d{4})\b", cells[2])
        lines.append([own.group(1) if own else cells[0], cells[2]])
    return {"lines": lines, "url": url}

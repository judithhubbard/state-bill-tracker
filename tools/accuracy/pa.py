"""Pennsylvania: the bill's own page on www.palegis.us (states/pa/fetch.py's server and pace; robots.txt limits only an
accessibility scanner), one request a bill: /legislation/bills/<session>/<hb17>, whose "Actions" table is the history
("Approved by the Governor, Feb. 11, 2026", "Act No. 2 of 2026, ..."). The download reads the hourly bill history file
(a zip of every bill) instead, so this is a second reading of the same record, from the page a visitor would see."""
import html, re
from accuracy import _retry as R

PACE = 2.0  # (the download: one request a second)
SITE = "https://www.palegis.us"
MONTHS = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
# "(Remarks see House Journal ...)" lines carry the day the remarks were filed (a data trap); filed lines, signatures.
ROUTINE = re.compile(r"Remarks see|^Signed in (?:House|Senate)|^Filed with|^Laid on the table|^Removed from table", re.I)


def day(t):
    m = re.search(r",\s*([A-Z][a-z]+)\.?\s+(\d{1,2}),\s*(\d{4})\s*(?:\(|$)", t)
    if not m or m.group(1)[:3].lower() not in MONTHS:
        return "", t
    return f"{m.group(3)}-{MONTHS[m.group(1)[:3].lower()]:02d}-{int(m.group(2)):02d}", t[:m.start()].strip()


def official(session, num, ctx):
    m = re.match(r"([HS])B(\d+)$", num)
    if not m:
        return None
    url = f"{SITE}/legislation/bills/{session}/{num.lower()}"
    page = R.get(ctx, url, timeout=120)
    if page is None:
        return None
    i = page.find("Actions</strong>")
    if i < 0:
        return None
    end = page.find("</table>", i)
    lines = []
    for cell in re.findall(r'(?s)<td class="p-1" style="text-align:left">(.*?)</td>', page[i:end]):
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", cell))).strip()
        d, words = day(t)
        if d:
            lines.append([d, t])
    stage = None
    text = " ".join(t for _, t in lines)
    if re.search(r"Approved by the Governor|Act No\.|became law without|passed over (?:the )?Governor'?s veto|"
                 r"(?<!not )passed,? notwithstanding", text, re.I):
        stage = 5
    elif re.search(r"Vetoed by the Governor|Veto No\.", text, re.I):
        stage = 6
    elif re.search(r"Presented to the Governor", text, re.I):
        stage = 4
    out = {"lines": lines, "url": url}
    if stage is not None:
        out["stage"] = stage
    return out

"""Florida: each bill's page on www.flsenate.gov (/Session/Bill/2026/1205: both houses' bills, numbers unique within a
year), the page states/fl/fetch.py reads, its history read with states/fl/convert.py's own patterns. robots.txt sets a
10-second crawl delay: 20 here, since a download may be reading the site at the same time, so about 10 bills fit in a
state's time. One request a bill."""
import os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.fl.convert import iso as fl_iso, journal_free, text  # noqa: E402

PACE = 20.0
SITE = "https://www.flsenate.gov"
# What states/fl/convert.py's steps leave out ("routine" and readings, `actions` in its record).
ROUTINE = re.compile(r"^\d\w\w Reading|^(?:CS/)*CS by .* read 1st time|^Read (?:1st|2nd|3rd) time|"
                     r"^Original reference|^Remaining references corrected|^Reported out of|^Submitted for consideration|"
                     r"^Immediately certified|^Senate Message List|^In Possession List|^Pending reference review|"
                     r"^Pending withdrawal|^CS Filed|^Ordered engrossed$|^Laid on Table under Rule|^Reconsidered$", re.I)


def official(session, num, ctx):
    m = re.match(r"(HB|SB|HJR|SJR)(\d+)$", num)
    if not m:
        return None
    url = f"{SITE}/Session/Bill/{session}/{m.group(2)}"
    s = ctx.get(url)
    h2 = re.search(r"<h2>(.*?)</h2>", s, re.S)
    if not h2 or 'id="tabBodyBillHistory"' not in s:
        return None
    label = re.sub(r"[\s.]", "", text(h2.group(1)).partition(":")[0]).upper()
    if not label.endswith(num):  # "CS/CS/HB1205"
        return None
    hist = s[s.find('id="tabBodyBillHistory"'):s.find('id="tabBodyRelatedBills"')]
    lines = []
    for d, ch, body in re.findall(r'<tr>\s*<td class="centertext">([\d/]+)</td>\s*<td class="centertext">(.*?)</td>\s*'
                                  r'<td[^>]*>(.*?)</td>', hist, re.S):
        for li in re.split(r"&bull;", body):
            line = journal_free(text(li))
            if line:
                lines.append([fl_iso(d), line])
    return {"lines": lines, "url": url}

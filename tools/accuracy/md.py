"""Maryland: the bill's own page on mgaleg.maryland.gov (states/md/fetch.py's server, which reads the same page for the
governor's actions; no robots.txt), one request a bill: /mgawebsite/Legislation/Details/<hb0001>?ys=<year>RS. Its
history table has [chamber, calendar day, legislative day, action]; the legislative day is used, as the bill list's
readings (and so our record) are dated by it, weeks behind the calendar late in a session. The
download builds the rest of the record from the session's bill list (legislation.json), whose steps are the readings,
committee reports and the governor's actions: hearings, special orders and floor amendments aren't steps there."""
import html, re
from accuracy import _retry as R

PACE = 1.0  # (the download: half a second)
SITE = "https://mgaleg.maryland.gov"
ROUTINE = re.compile(r"^Hearing|^Motion |^Floor Amendment|^Favorable with Amendments \{|^Amendment|^Pre-filed|"
                     r"^Unfavorable Report .*\{|^Special Order|^Laid Over|^Returned Passed|^Senate Conference|"
                     r"^House Conference|^Conference Committee Appointed|^Withdrawn by Sponsor$|^Reconsider|^Recalled",
                     re.I)


def official(session, num, ctx):
    m = re.match(r"([HS][BJ])(\d+)$", num)
    if not m:
        return None
    url = f"{SITE}/mgawebsite/Legislation/Details/{m.group(1).lower()}{int(m.group(2)):04d}?ys={session}RS"
    page = R.get(ctx, url, timeout=120)
    if page is None:
        return None
    lines = []
    for tr in re.findall(r"(?s)<tr>(.*?)</tr>", page):
        tds = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", td))).strip()
               for td in re.findall(r"(?s)<td>(.*?)</td>", tr)]
        if len(tds) >= 4 and tds[3] and re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", tds[1]):
            # (The legislative day, which the bill list and so our record use: HB 410 of 2026 passed the House on
            # calendar day March 18, legislative day March 5.)
            mo, d, y = (tds[2] if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", tds[2]) else tds[1]).split("/")
            lines.append([f"{y}-{int(mo):02d}-{int(d):02d}", tds[3]])
    if not lines:
        return None
    st = re.search(r'(?s)<dt class="col-sm-2">Status</dt>\s*<dd class="col-sm-10">(.*?)</dd>', page)
    status = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", st.group(1)))).strip() if st else ""
    text = " ".join(t for _, t in lines)
    stage = None
    if re.search(r"Approved by the Governor|Overridden|Became law|Chapter \d+", status + " " + text, re.I) and \
            not re.search(r"^Vetoed", status, re.I) or re.search(r"Overridden \(\d|Became law", text, re.I):
        stage = 5
    elif re.search(r"Vetoed by the Governor", status + " " + text, re.I):
        stage = 6
    out = {"lines": lines, "status": status, "url": url}
    if stage is not None:
        out["stage"] = stage
    return out

"""Nebraska: each bill's page on nebraskalegislature.gov (/bills/view_bill.php?DocumentID=<id>, the page
states/ne/fetch.py reads), its history rows read with states/ne/convert.py's pattern. The DocumentID comes from the
download's saved list (data/ne/<year>/list.json), else the site's number search, which redirects to the page (one
request either way). robots.txt asks for 3 seconds between requests: 6 here, since a download may be running."""
import json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ne.convert import iso as ne_iso, text  # noqa: E402

PACE = 6.0
SITE = "https://nebraskalegislature.gov"
ROUTINE = re.compile(r"^Notice of hearing|^Date of introduction|^Referred to Enrollment and Review|^Enrollment and Review|"
                     r"^Presented to Governor|^Provisions/portions|amendment|^AM\d|^FA\d|^Chair|^Priority|^Name added|"
                     r"^Name withdrawn|^Withdrew|^Motion|^Reconsider|^Pending|^Placed on|^Advanced to Enrollment|"
                     r"^Laid over|^Bracket|^Cloture|^Correction|^Final Reading|^Speaker", re.I)
_LISTS = {}


def doc_id(session, num, ctx):
    if session not in _LISTS:
        try:
            _LISTS[session] = json.load(open(ctx.path(session, "list.json"))).get("bills") or {}
        except (OSError, ValueError):
            _LISTS[session] = {}
    return _LISTS[session].get(num)


def official(session, num, ctx):
    m = re.match(r"(LB|LR)(\d+)([A-Z]*)$", num)
    if not m:
        return None
    doc = doc_id(session, num, ctx)
    if doc:
        url = f"{SITE}/bills/view_bill.php?DocumentID={doc}"
    else:
        leg = 109 + (int(session) - 2025) // 2
        url = f"{SITE}/bills/search_by_number.php?Prefix={m.group(1)}&Number={m.group(2)}&Suffix={m.group(3)}&Legislature={leg}"
    s = ctx.get(url)
    rows = re.findall(r'<tr>\s*<td class="py-1">([A-Z][a-z]{2} \d\d, \d{4})</td>\s*<td class="py-1">(.*?)</td>', s, re.S)
    if not rows:
        return None
    heads = [text(h).replace(" ", "") for h in re.findall(r"<h2>(.*?)</h2>", s, re.S)]
    if not any(re.match(rf"{num}(?![0-9A-Z])", h) for h in heads):  # (the first <h2> is the site's name)
        return None
    lines = []
    for d, body in rows:
        t = text(body)
        # (The governor's lines carry their own day, "Approved by Governor on April 7, 2025" on a row of April 8: the
        # converter dates them by it.)
        on = re.search(r"\bon\s+([A-Z][a-z]+ \d{1,2}, \d{4})$", t)
        lines.append([(ne_iso(on.group(1)) if on else "") or ne_iso(d), t])
    stage = None
    words = " ".join(t for _, t in lines)
    if re.search(r"Approved by Governor|Passed notwithstanding|without (?:the )?Governor'?s? signature", words, re.I):
        stage = 5
    elif re.search(r"Returned by Governor without approval|Vetoed", words, re.I) and not re.search(r"notwithstanding", words, re.I):
        stage = 6
    return {"lines": lines, "stage": stage, "url": url}

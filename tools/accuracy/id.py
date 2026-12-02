"""Idaho: the bill's own page on legislature.idaho.gov (states/id/fetch.py's server and path,
/sessioninfo/<year>/legislation/H0003/), one request a bill. Its history table gives "MM/DD" (blank for more steps the
same day) and the action, floor votes followed by their name lists (cut off here). robots.txt bars only /wp-admin/ and
the calendar's views; the download keeps one request a second."""
import html, re
import accuracy as A

PACE = 1.0
SITE = "https://legislature.idaho.gov"
ROUTINE = re.compile(r"^Reported Printed|referred to JRA for (?:Printing|Engrossing)|Referred to the JRA|"
                     r"^Reported Engrossed|^Read first time as amended|^Amendments Referred", re.I)


def text(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x or ""))).strip()


def official(session, num, ctx):
    m = re.fullmatch(r"(HJR|SJR|H|S)(\d+)", num)
    if not m:
        return None
    key = f"{m.group(1)}{int(m.group(2)):0{3 if m.group(1).endswith('JR') else 4}d}"
    url = f"{SITE}/sessioninfo/{session}/legislation/{key}/"
    try:
        page = ctx.get(url)
    except Exception as e:
        if getattr(e, "code", None) == 404:
            return None
        raise
    tabs = re.findall(r'<table class="bill-table">(.*?)</table>', page, re.S)
    if len(tabs) < 2:
        return None
    lines, day = [], ""
    for t in tabs[2:]:
        for r in re.findall(r"<tr>(.*?)</tr>", t, re.S):
            c = re.findall(r"<td\b[^>]*>(.*?)</td>", r, re.S)
            if len(c) < 3:
                continue
            md = text(c[1])
            if re.fullmatch(r"\d\d/\d\d", md):
                day = f"{session}-{md[:2]}-{md[3:]}"
            if not day:
                continue
            words = text(re.split(r"<br\s*/?>", c[2])[0])
            words = re.split(r"\bAYES\b", words)[0].strip(" –-")
            # ("Reported Signed by Governor on March 31, 2026", "delivered to Governor ... on 03/19/26": the converter
            # dates these by the day the line names.)
            on = re.search(r"\bon (\d\d?/\d\d?/\d\d(?:\d\d)?|[A-Z][a-z]+ \d\d?, \d{4})", words)
            lines.append([A.iso(on.group(1)) or day if on else day, words])
    return {"lines": lines, "url": url}

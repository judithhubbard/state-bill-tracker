"""Kentucky: the bill's record page on apps.legislature.ky.gov (states/ky/fetch.py's server: /record/26rs/hb1.html),
one request a bill, its actions read as states/ky/convert.py's parse() reads them ("<th>MM/DD/YY</th>" then one <li> a
line). No robots.txt there; the download keeps one request a second."""
import html, re

PACE = 1.0
APPS = "https://apps.legislature.ky.gov"
# Lines the converter doesn't show as steps.
ROUTINE = re.compile(r"^(?:received in (?:House|Senate)|introduced in (?:House|Senate)|taken from|returned to|"
                     r"posted (?:for passage|in committee)|floor amendments?|committee substitute|"
                     r"(?:1st|2nd) reading|enrolled, signed by|recommitted|placed in the orders)", re.I)


def text(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x or ""))).strip()


def official(session, num, ctx):
    if not re.fullmatch(r"(HB|SB|HJR|SJR)\d+", num):
        return None
    url = f"{APPS}/record/{int(session) % 100:02d}rs/{num.lower()}.html"
    try:
        s = ctx.get(url)
    except Exception as e:
        if getattr(e, "code", None) == 404:
            return None
        raise
    if 'id="actions"' not in s:
        return None
    t = s[s.find('id="actions"'):].split('id="amendments"')[0]
    lines = []
    for d, body in re.findall(r"<th>(\d\d/\d\d/\d\d)</th>\s*<td>(.*?)</td>", t, re.S):
        day = f"20{d[6:8]}-{d[0:2]}-{d[3:5]}"
        for li in re.findall(r"<li>(.*?)</li>", body, re.S):
            if text(li):
                lines.append([day, text(li)])
    stage = None
    if re.search(r"Line Items? Vetoed", " ".join(w for _, w in lines), re.I):
        stage = 5  # (a line-item veto: the law stands; the converter shows it as a law)
    return {"lines": lines, "stage": stage, "url": url}

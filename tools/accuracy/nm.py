"""New Mexico: each bill's page on www.nmlegis.gov (/Legislation/Legislation?chamber=H&legType=B&legNo=5&year=26, the
page states/nm/fetch.py reads; robots.txt bars only /*.axd), its actions read with the page patterns of
states/nm/convert.py's parse() and dated by its dated() (the governor's lines from their wording). One request a bill,
a second apart as the download."""
import os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.nm import convert as C  # noqa: E402

PACE = 1.5
SITE = "https://www.nmlegis.gov"
ROUTINE = re.compile(r"^Sent to [HS]PREF|^Prefiled|^Printed|^Fiscal|^Withdrawn from|^Germane|^Not printed", re.I)


def official(session, num, ctx):
    m = re.match(r"([HS])(B|JR)(\d+)$", num)
    if not m:
        return None
    year = int(session)
    url = f"{SITE}/Legislation/Legislation?chamber={m.group(1)}&legType={m.group(2)}&legNo={m.group(3)}&year={year % 100:02d}"
    s = ctx.get(url)
    if "formViewLegislationTitle" not in s:
        return None
    actions = []
    for sp in re.findall(r'dataListActions_lblAction_\d+" class="list-group-item">(.*?)</span>', s, re.S):
        a = re.match(r"\s*Legislative Day: (\d*)\s*<br/>\s*Calendar Day: ([^<\s]*)\s*</br>\s*<strong>(.*)</strong>", sp, re.S)
        actions.append((a.group(1), a.group(2), C.text(a.group(3))) if a else ("", "", C.text(sp)))
    if not actions:
        return None
    at = C.text((re.search(r'lblActionText">(.*?)</span>', s, re.S) or [None, ""])[1])
    b = {"key": num, "actions": actions, "action_text": at}
    lines = [[d, t] for d, _, t in C.dated(year, b)]
    return {"lines": lines, "url": url}

"""Iowa: the Legislative Services Agency's fiscal notes, link only (2026-12-03, notes/fiscal-notes-survey.md). The
agency's Fiscal Services Division writes a fiscal note for a bill when asked (a version a note at a time: "Fiscal Note
Version - As amended and passed by the House"); the bill's history page, already downloaded by fetch.py
(data/ia/<first year>/bills/HF385.html), shows each as a "Fiscal note." action linking
https://www.legis.iowa.gov/docs/publications/FN/1525317.pdf (robots.txt bars only /chambers/). The newest is linked (the
latest action's, the highest document number on a day). Bills known only from Open States (whose records keep the
"Fiscal note." action but not its link) get none until fetch.py's backfill reads their official page. No headline: the
notes are prose ("Fiscal Impact" paragraphs, often with several funds and years).
"""
import glob, os, re
from datetime import datetime

from states import fiscal_common as F
from states.ia import profile as P

BY = "Legislative Services Agency"
ROW = re.compile(r"<tr>(.*?)</tr>", re.S)
DAY = re.compile(r'sorttable_customkey="[^"]*">\s*([A-Z][a-z]+ \d{1,2}, \d{4})\s*<')
NOTE = re.compile(r"href=['\"](/docs/publications/FN/(\d+)\.pdf)['\"]")


def notes(session):
    first = session if session % 2 else session - 1
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(first), "bills", "*.html")):
        page = open(f, encoding="utf-8", errors="replace").read()
        best = None
        for row in ROW.findall(page):
            m, d = NOTE.search(row), DAY.search(row)
            if not m:
                continue
            try:
                day = datetime.strptime(d[1], "%B %d, %Y").date().isoformat() if d else ""
            except ValueError:
                day = ""
            key = (day, int(m[2]))
            if best is None or key > best[0]:
                best = (key, m[1])
        if best:
            out[os.path.basename(f)[:-5]] = F.note("https://www.legis.iowa.gov" + best[1], BY)
    return out

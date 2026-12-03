"""Nebraska: the Legislative Fiscal Office's fiscal notes, link only (2026-12-03, notes/fiscal-notes-survey.md). Each
bill's page (data/ne/<first year>/bills/LB7.html, already downloaded by fetch.py) links "Fiscal Note" to
/bills/view_fiscal.php?DocumentID=<the bill's id> only when the bill has one (2025-26: 1,246 of 1,366 bills; the
others are nearly all "A" bills, the appropriation bills that ride with a bill, whose cost is in the main bill's note).
That address opens the note itself when there is one (a redirect to /FloorDocs/109/PDF/FN/LB1_20250109-140408.pdf) and
lists them, newest first, when there are several ("Fiscal Note for LB50 submitted May 13, 2025 3:29pm", "... February
18, 2025"); it's what's linked. Checked 2026-12-03 on 11 bills of 2025-26 (LB1, 50, 120, 300, 420, 650, 777, 900, 1010,
1100, 1250): every one opened a note or a list of notes. robots.txt: crawl delay 3, view_fiscal.php not disallowed.
No headline: 2026's notes are scanned images, and the earlier ones are an agency-by-agency table of estimates beside
the Fiscal Office's own, not one stated total.
"""
import glob, os, re

from states import fiscal_common as F
from states.ne import profile as P

BY = "Legislative Fiscal Office"
LINK = re.compile(r"href=['\"]/bills/view_fiscal\.php\?DocumentID=(\d+)['\"]")


def notes(session):
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.html")):
        m = LINK.search(open(f, encoding="utf-8", errors="replace").read())
        if m:
            out[os.path.basename(f)[:-5]] = F.note(f"https://nebraskalegislature.gov/bills/view_fiscal.php?DocumentID={m[1]}", BY)
    return out

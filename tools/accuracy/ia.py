"""Iowa: the bill's history page on www.legis.iowa.gov (states/ia/fetch.py's server; robots.txt bars only /chambers/),
/legislation/billTracking/billHistory?billName=HF%20100&ga=91, parsed by states/ia/convert.py's parse_page() (each
"Bill History for" section: a study bill or companion substituted for it has its own). One request a bill, 12 seconds
apart (the download's 6, doubled: a download may be reading the site at the time). The site's firewall answers with a
script challenge after about 45 requests a run on GitHub: when it appears, this state's remaining bills are skipped
("unreachable"), never retried or worked around. A page that links the bill's Iowa Acts chapter is a law."""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from states.ia import convert as CV  # noqa: E402

PACE = 12.0
HOST = "https://www.legis.iowa.gov"
REFUSED = [False]
# Lines the converter shows but that aren't steps a visitor follows, or that come after the outcome (paperwork).
ROUTINE = re.compile(r"^Fiscal note|^Explanation of vote|^Subcommittee(?: reassigned)?:|^Subcommittee recommends|"
                     r"^Subcommittee Meeting|^Withdrawn amendment|^Amendments? .*\bfiled|^Fiscal Services|"
                     r"^Committee amendment .* filed|^Reprinted\.?$|^Correction|"
                     r"^Enrolled|^Explanation|^Message from", re.I)


def ga(session):
    return (int(session) - 1845) // 2 + 1  # 2025 -> 91


def official(session, num, ctx):
    if REFUSED[0]:
        raise RuntimeError("stopped at the site's bot check earlier in this run")
    m = re.match(r"(HF|SF|HJR|SJR)(\d+)$", num)
    if not m:
        return None
    g = ga(session)
    url = f"{HOST}/legislation/billTracking/billHistory?billName={m.group(1)}%20{m.group(2)}&ga={g}"
    body = ctx.get(url, timeout=120)
    if "eval(function(p,a,c,k,e,d)" in body[:3000] and "<title" not in body[:3000]:
        REFUSED[0] = True
        raise RuntimeError("the site's bot check (a script challenge instead of the page)")
    secs = CV.parse_page(body, g)
    sec = secs.get(num) or secs.get(f"{m.group(1)}{m.group(2)}")
    if not sec:
        return None
    lines = [[d, line] for d, _, line in sec["actions"]]
    for other in secs.values():  # (a substituted companion or the study bill: their lines are this record's too)
        if other is not sec:
            lines += [[d, line] for d, _, line in other["actions"]]
    out = {"lines": lines, "url": url}
    if sec.get("chapter") and "JR" not in num:  # (a joint resolution's chapter isn't a law: it goes to the voters)
        out["stage"] = 5
    return out

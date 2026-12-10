#!/usr/bin/env python3
"""South Carolina: each bill's fiscal impact statement from the Revenue and Fiscal Affairs Office (RFA) (2026-12-03,
notes/fiscal-notes-survey.md).

Where they are. Each bill's "Fiscal Impact Statement History" page (/fiscalimpact.php?type=BILL&session=126&
bill_number=3047) lists its statements, newest first, as PDFs: /sess126_2025-2026/fiscalimpactstatements/H3047
2025-01-14 introduced.pdf (the bill's version and its date; "amended", "signed", "updated" ...). There's no list for a
whole session (the folder answers 403, and RFA's own search at rfa.sc.gov stops at 2021-22), and the bill search's
"View Fiscal Impact" link (bills.json's "fiscal") is missing on most bills that have one (7 of 10 unflagged bills with
a long history had statements, 2026-12-03), so every General Bill and Joint Resolution's page is read: about 2,300 a
session. robots.txt (2026-12-03) bars /images/, /jpeg/, /gif/, /dashboard/, /sys/, /query, /votehistory and
/pdfvotehistory.php; neither address is barred, and there is no crawl delay: read 2 s apart, on GitHub only (fetch.py's
end), each bill's page once and again when its history grows (or, in the newest session, every two weeks while the bill
is moving), each statement once. data/sc/<year>/fiscal_list.json keeps {bill: {"files", "h", "read"}};
fiscalnotes.json keeps {file: read(text)}.

The headline, from the newest statement's "Explanation of Fiscal Impact" for that version (State Expenditure, State
Revenue, Local Expenditure, Local Revenue; "Local Expenditure and Revenue" in some):
  every section but State Expenditure "N/A", and State Expenditure "N/A" or saying there is no expenditure (or fiscal)
  impact, with no hedge (undetermined, may, could, depend, up to ...) and no dollar figure anywhere
                                                        -> "No cost to the state" ("No significant cost" when "minimal")
  State Revenue "N/A", and State Expenditure stating one recurring General Fund figure ("... will increase General
  Fund expenditures by $106,000 annually", "General Fund expenses ... will increase by approximately $250,000 each
  year") with no other figure stated as a cost and no hedge                     -> "Costs the state's general fund about
                                                                                    $110,000 a year"
Everything else gets the link alone. The cost line is rare (one bill, H 3529 of 2025, when checked 2026-12-10): nearly every
statement with a cost hedges it, gives a first year and a later one, or changes revenue too.
"""
import json, os, re, subprocess, sys, tempfile, time, urllib.parse
from datetime import date, datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.sc import profile as P

SITE = "https://www.scstatehouse.gov"
BY = "Revenue and Fiscal Affairs Office"
KIND = "Fiscal impact statement"
TIP = ("The Revenue and Fiscal Affairs Office’s statement for this version of the bill. A new statement is written "
       "when the bill changes.")
HEDGE = re.compile(r"undetermined|unknown|indeterminate|cannot be (?:determined|quantified|estimated)|unable to|"
                   r"\bmay\b(?! not\b)|\bmight\b|\bcould\b|depend|\bup to\b|\bat least\b|\bpartial|potential|pending|"
                   r"significant|however|\$[\d,.]+(?: million| billion)? to \$", re.I)
NONE = re.compile(r"(?:will|would) (?:have|result in) no (?:state )?(?:expenditure |fiscal )?impact|"
                  r"there is no (?:state )?(?:expenditure |fiscal )?impact|no (?:state )?expenditure impact", re.I)
# One recurring General Fund cost, said one of a few plain ways.
AMT = r"\$([\d,]+(?:\.\d+)?)( million| billion)?"
COST = [re.compile(p, re.I) for p in (
    r"increase (?:the )?General Funds? (?:expenditures|expenses)(?: of [^.$]{1,80}?)? by (?:approximately |about )?" + AMT
    + r" (?:annually|each year|per year|a year)",
    r"General Funds? (?:expenditures|expenses)(?: of [^.$]{1,80}?)? (?:will|would) increase by (?:approximately |about )?"
    + AMT + r" (?:annually|each year|per year|a year)",
    r"increase in General Funds? (?:expenditures|expenses) of (?:approximately |about )?" + AMT
    + r" (?:annually|each year|per year|a year)")]
# A hedge counts in a sentence about money ("The nomination process for these judges may not begin until ..." doesn't).
MONEY = re.compile(r"\$|expend|expense|cost|impact|increase|decrease|appropriat|revenue|fund", re.I)


def hedged(words):
    return any(MONEY.search(x) and HEDGE.search(x) for x in re.split(r"(?<=[.;])\s+", words or ""))
SECTION = re.compile(r"^(State Expenditure|State Revenue|Local Expenditure|Local Revenue|Local Expenditure (?:and|&) "
                     r"Revenue|Federal (?:and|&) Other Funds?|Federal Revenue|Other Funds?)\s*$", re.M)
VERSION_LINE = re.compile(r"^(?:Introduced|Prefiled|Amended|Signed|Ratified|Vetoed|Enrolled|Committee|Updated|Engrossed|"
                          r"Adopted|Passed|Reported|As )[^\n]{0,120}\d{4}\s*$", re.M)


def read(text):
    """What a statement says: {"ver": its version line, "sec": {section: words}} or {} when it isn't one."""
    if "Explanation of Fiscal Impact" not in text:
        return {}
    text = text.replace("\f", "\n")
    text = re.sub(r"\n[ \t]*Page \d+ of \d+[ \t]*\n[ \t]*[HS]\. \d+[ \t]*\n", "\n", text)
    head = re.search(r"Bill Number:\s*[HS]\.\s*\d+\s+(.+)", text)
    body = text.split("Explanation of Fiscal Impact", 1)[1]
    end = re.search(r"_{10,}|Executive Director", body)
    body = body[:end.start()] if end else body
    # The newest version's block only: it opens with its version line ("Amended by the Senate on ..."); an "Updated
    # for ..." line can sit above it; the next version line starts the block for an earlier version.
    lines = [m for m in VERSION_LINE.finditer(body)]
    starts = [m.start() for m in lines if SECTION.search(body[m.end():m.end() + 40] or "")]
    if len(starts) > 1:
        body = body[:starts[1]]
    parts = list(SECTION.finditer(body))
    sec = {}
    for i, m in enumerate(parts):
        words = re.sub(r"\s+", " ", body[m.end():parts[i + 1].start() if i + 1 < len(parts) else len(body)]).strip()
        if m.group(1) in sec:
            return {}  # a section twice in one block: read by hand
        sec[m.group(1)] = words
    summary = re.search(r"Fiscal Impact Summary(.*?)Explanation of Fiscal Impact", text, re.S)
    return {"ver": re.sub(r"\s+", " ", head.group(1)).strip() if head else "", "sec": sec,
            "sum": re.sub(r"\s+", " ", summary.group(1)).strip() if summary else ""}


def headline(r):
    sec = (r or {}).get("sec") or {}
    if "State Expenditure" not in sec:
        return ""
    exp = sec["State Expenditure"]
    others = {k: v for k, v in sec.items() if k != "State Expenditure"}
    na = lambda v: v in ("N/A", "N/A.")
    if sec.get("State Revenue") is None or not na(sec["State Revenue"]):
        return ""
    if all(na(v) for v in others.values()) and (na(exp) or (NONE.search(exp) and not hedged(exp)
                                                          and not hedged(r.get("sum", "")))):
        # A dollar figure means some agency's cost, whatever another says ("DSS ... no fiscal impact on the agency", then
        # $126,353 for DPH: S 717 of 2025; 7 bills read "No cost" with a cost stated, 2026-12-10).
        if "$" in exp or "$" in r.get("sum", ""):
            return ""
        return F.line("minimal" if re.search(r"\bminimal\b", exp) else "none")
    if hedged(exp) or hedged(r.get("sum", "")) or re.search(r"Other Funds|Federal Funds|non-?recurring|one-time|first year|FY \d{4}-\d{2} and \$", exp, re.I):
        return ""
    hits = {(m.group(1), m.group(2) or "") for p in COST for m in p.finditer(exp)}
    if len(hits) != 1:
        return ""
    n, unit = hits.pop()
    v = float(n.replace(",", "")) * {"": 1, " million": 1e6, " billion": 1e9}[unit]
    return f"Costs the state's general fund about {F.dollars(v)} a year" if v else ""


def version(r):
    """"Amended by the House of Representatives on April 23, 2026" -> "as amended by the House of Representatives"."""
    v = (r or {}).get("ver") or ""
    v = re.sub(r"\s+on [A-Z][a-z]+ \d{1,2}, \d{4}$", "", v)
    m = re.match(r"Amended by (?:the )?(House|Senate)\b(?! of Representatives(?: on\b|$)|$| on\b)", v)
    if m:  # (a committee, its name often cut off at the line's end)
        return f"as amended by a {m.group(1)} committee"
    return ("as " + v[0].lower() + v[1:]) if v else ""


def url(session, name):
    return f"{SITE}/sess{session}_{P_YEARS(session)}/fiscalimpactstatements/{urllib.parse.quote(name)}"


def P_YEARS(session):
    y = 2025 + 2 * (int(session) - 126)
    return f"{y}-{y + 1}"


def number(year):
    return 126 + (int(year) - 2025) // 2


def paths(year):
    folder = os.path.join(P.DATA, str(year))
    return folder, os.path.join(folder, "fiscal_list.json"), os.path.join(folder, "fiscalnotes.json")


def notes(year):
    folder, lst, cache = paths(year)
    files, have = F.load(lst), F.load(cache)
    out = {}
    for bill, rec in files.items():
        if not rec.get("files"):
            continue
        name = rec["files"][0]
        r = have.get(name) or {}
        c = headline(r)
        out[bill] = F.note(url(number(year), name), BY, c, version(r) if c else "", TIP if c else "", KIND)
    return out


def main(year, fetch, minutes=4, delay=2.0):
    """Each bill's statement list (fiscalimpact.php) and its newest statement, read with fetch.py's request() (which
    stops the run on a refusal), `delay` seconds apart. On GitHub only."""
    folder, lst, cache = paths(year)
    bills = F.load(os.path.join(folder, "bills.json"))
    if not bills or not shutil_which("pdftotext"):
        return
    session = number(year)
    files, have = F.load(lst), F.load(cache)
    today = date.today()
    newest = year + 1 >= today.year

    def stale(k, b):
        r = files.get(k)
        if not r:
            return True
        if r.get("h") != len(b.get("history") or []):
            return True
        if not newest:
            return False
        # (A statement comes days or weeks after a version: while a bill moves, its list is asked for again.)
        last = max((d for d in (_date(h.get("date")) for h in b.get("history") or []) if d), default=None)
        return (last and (today - last).days < 120 and (today - date.fromisoformat(r["read"])).days >= 14)

    queue = [k for k, b in bills.items() if stale(k, b)]
    queue.sort(key=lambda k: (k in files, not bills[k].get("fiscal"), -len(bills[k].get("history") or [])))
    stop, done, read_now = time.time() + minutes * 60, 0, 0

    def get(path, label, binary=False):
        time.sleep(max(0.0, fetch.LAST[0] + delay - time.time()))
        return fetch.request(path, label, binary=binary)

    for k in queue:
        if time.time() > stop or fetch.out_of_time():
            break
        page = get(f"/fiscalimpact.php?type=BILL&session={session}&bill_number={int(k[1:])}", f"{k} fiscal impact list")
        if page is None or "Fiscal Impact" not in page:
            continue
        names = [n for n in re.findall(r'href="/sess\d+_[\d-]+/fiscalimpactstatements/([^"]+\.pdf)"', page)]
        files[k] = {"files": list(dict.fromkeys(names)), "h": len(bills[k].get("history") or []), "read": today.isoformat()}
        done += 1
        if names and names[0] not in have and time.time() < stop:
            pdf = get(f"/sess{session}_{P_YEARS(session)}/fiscalimpactstatements/{urllib.parse.quote(names[0])}",
                      f"{k} fiscal impact statement", binary=True)
            if pdf and pdf.startswith(b"%PDF"):
                have[names[0]] = read(pdf_text(pdf))
                read_now += 1
        if done % 50 == 0:
            F._save(lst, files)
            F._save(cache, have)
    F._save(lst, files)
    F._save(cache, have)
    left = len(queue) - done
    print(f"fiscal impact statements {year}: {done} bills' lists read now, {left} left; {read_now} statements read; "
          f"{sum(1 for v in files.values() if v.get('files'))} bills with one", flush=True)
    if os.environ.get("BRANCH_RUN"):  # (for hand-checking a test run: each headline and the words it came from)
        F._save(os.path.join(folder, "fiscal_check.json"),
                {n: {"c": headline(r), "r": r} for n, r in have.items()})


def _date(s):
    try:
        return datetime.strptime(s or "", "%m/%d/%y").date()
    except ValueError:
        return None


def shutil_which(name):
    import shutil
    return shutil.which(name)


def pdf_text(pdf):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
        tmp.write(pdf)
        tmp.flush()
        return subprocess.run(["pdftotext", "-layout", tmp.name, "-"], capture_output=True, text=True, timeout=120).stdout


if __name__ == "__main__":  # python3 states/sc/fiscal.py statement.pdf ...: what a statement says and its headline
    for p in sys.argv[1:]:
        r = read(pdf_text(open(p, "rb").read()))
        print(p, "|", headline(r), "|", version(r), "|", {k: v[:70] for k, v in (r.get("sec") or {}).items()})

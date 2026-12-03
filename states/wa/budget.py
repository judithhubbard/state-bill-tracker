#!/usr/bin/env python3
"""Washington's operating budgets name the bills they pay for (2026-12-02, the owner: notes/fiscal-signals-survey.md's
fourth item). Each budget section's provisos say "$250,000 of the general fund--state appropriation for fiscal year 2026
is provided solely for implementation of Engrossed Second Substitute House Bill No. 1234 (housing). If the bill is not
enacted by June 30, 2025, the amount provided in this subsection shall lapse." The governor's budget (the request bill as
introduced, by request of the Office of Financial Management), each house's (as it passed that house) and the final one
(the session law) each say it, by bill number, so no matching is needed.

The documents, a few a year, are listed by hand below (from fiscal.wa.gov's "Prior Budget Proposals" pages and the
Legislature's bill files; the days are the budget bill's own history: the governor's bill's first reading, each house's
passage, final passage). fiscal.wa.gov and lawfilesext.leg.wa.gov have no robots.txt (both answer 404, read 2026-12-02).
Each PDF is downloaded once into data/wa/budget/ and read with pdftotext; `provisos()` writes
data/wa/budget/provisos_<year>.json: {"docs": {stage: {"day", "url", "bill"}}, "bills": {"HB1234": [[stage, total in
dollars, [agencies], 1 if it cites the bill as a law already ("chapter 12, Laws of 2025 (... Bill No. 1234)")], ...],
"req:H-0201": [...] (the governor's, by drafting request)}}, stage "gov", "S", "H" or "final". states/wa/money.py puts each bill's into its shard.

Usage: python3 states/wa/budget.py [year ...]   (default: every year below)
Each January, add the year's governor's request bill; each house's and the final document as they come out (fiscal.wa.gov's
"House"/"Senate" proposal pages for the year: the bill as passed by each house, the House's striking amendment).
"""
import json, os, re, subprocess, sys, time, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.wa import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FISCAL = "https://fiscal.wa.gov/statebudgets/"
LAW = "https://lawfilesext.leg.wa.gov/biennium/"
DOCS = {
    "2025": {
        "gov": {"day": "2025-01-13", "bill": "SB 5167", "url": LAW + "2025-26/Pdf/Bills/Senate%20Bills/5167.pdf"},
        "S": {"day": "2025-03-29", "bill": "ESSB 5167", "url": FISCAL + "2025proposals/Documents/so/soESSB5167.pdf"},
        "H": {"day": "2025-03-31", "bill": "ESSB 5167 (House amendment)", "url": FISCAL + "2025proposals/Documents/ho/hoESSB5167PassedHouseAmd.pdf"},
        "final": {"day": "2025-04-27", "bill": "ESSB 5167", "url": LAW + "2025-26/Pdf/Bills/Session%20Laws/Senate/5167-S.SL.pdf"},
    },
    "2026": {
        "gov": {"day": "2026-01-12", "bill": "SB 5998", "url": LAW + "2025-26/Pdf/Bills/Senate%20Bills/5998.pdf"},
        "S": {"day": "2026-02-27", "bill": "ESSB 5998", "url": FISCAL + "2026proposals/Documents/so/Feb27ESSB5998.pdf"},
        "H": {"day": "2026-02-28", "bill": "ESSB 5998 (House amendment)", "url": FISCAL + "2026proposals/Documents/ho/Feb28Striker.pdf"},
        "final": {"day": "2026-03-12", "bill": "ESSB 5998", "url": LAW + "2025-26/Pdf/Bills/Session%20Laws/Senate/5998-S.SL.pdf"},
    },
}
OUT = os.path.join(P.DATA, "budget")

# "$1,234,000 of the general fund--state appropriation for fiscal year 2026 is provided solely for implementation of
# Engrossed Second Substitute House Bill No. 1234 (housing)" (also "chapter 12, Laws of 2025 (Substitute Senate Bill No.
# 5123)", "the amounts ... are provided solely for implementation of ..."). The amount is the first "$" in the sentence.
PROVISO = re.compile(r"provided\s+solely\s+for\s+(?:the\s+)?implementation\s+of\s+(.{0,400}?)\b(House|Senate)\s+Bill\s+No\.\s*(\d{4})", re.S)
# The governor's request bill names bills not yet introduced by their drafting request: "House/ Senate Bill No. . . .
# (H-0201.1/25)", matched to a bill by its versions' "Request" field (states/wa/money.py).
DRAFT = re.compile(r"provided\s+solely\s+for\s+(?:the\s+)?implementation\s+of\s+(?:[A-Za-z ]{0,60})?House/\s*Senate\s+Bill\s+No\.[ .]*\(([A-Z])-(\d{4})\.\d+/\d\d\)")
SECTION = re.compile(r"(?:NEW SECTION\.\s+)?Sec\.\s+(\d+)\.\s+(?:\d{4} c \d+ s \d+ \(uncodified\) is amended to read as follows:\s+)?FOR THE ([A-Z][A-Z ,'&\-—–]+?)(?=\s{2,}|\s*\n|\s+[A-Z][a-z]|\s+\()")


def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 10000:
        return True
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=180) as r:
            data = r.read()
    except OSError as e:
        # (fiscal.wa.gov's TLS sometimes ends early for Python's client; curl reads it.)
        r = subprocess.run(["curl", "-s", "-f", "-L", "--max-time", "180", "-A", AGENT, "-o", path, url])
        if r.returncode or not os.path.exists(path):
            print("Failed:", url, e)
            return False
        data = open(path, "rb").read()
    if not data.startswith(b"%PDF"):
        print("Not a PDF:", url)
        return False
    with open(path, "wb") as f:
        f.write(data)
    time.sleep(3)
    return True


def text_of(pdf):
    t = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True).stdout
    # Line numbers and page footers ("p. 12 ESSB 5998.SL") out; lines joined.
    t = re.sub(r"(?m)^\s*\d{1,2}\s+", "", t)
    t = re.sub(r"(?m)^\s*p\.\s*\d+\s+.*$", "", t)
    return t


def amount(sentence):
    m = re.search(r"\$\s?([\d,]+)", sentence)
    return int(m.group(1).replace(",", "")) if m else 0


def read(year, stage, pdf):
    t = text_of(pdf)
    flat = re.sub(r"\s+", " ", t)
    heads = [(m.start(), m.group(2).strip(" ,").title()) for m in SECTION.finditer(flat)]
    out = {}
    for m in PROVISO.finditer(flat):
        # (Not "... Bill No. 1234 (2025)" of an earlier session's law: those are laws already.)
        sentence = flat[max(0, flat.rfind(". ", 0, m.start()) + 1):m.end()]
        if re.search(r"Laws of (\d{4})", m.group(1)) and re.search(r"Laws of (\d{4})", m.group(1)).group(1) < str(int(year) - 1):
            continue
        num = ("HB" if m.group(2) == "House" else "SB") + m.group(3)
        out.setdefault(num, []).append([stage, amount(sentence), agency_at(heads, m.start()), int("Laws of" in m.group(1))])
    for m in DRAFT.finditer(flat):
        sentence = flat[max(0, flat.rfind(". ", 0, m.start()) + 1):m.end()]
        out.setdefault(f"req:{m.group(1)}-{m.group(2)}", []).append([stage, amount(sentence), agency_at(heads, m.start()), 0])
    return out


def agency_at(heads, pos):
    a = next((h for p, h in reversed(heads) if p < pos), "")
    return re.sub(r"\b(Of|And|The|For|On|In)\b", lambda m: m.group(1).lower(), a).replace("office of the Governor", "Office of the Governor")


def provisos(year):
    os.makedirs(OUT, exist_ok=True)
    docs, bills = {}, {}
    for stage, d in DOCS[year].items():
        pdf = os.path.join(OUT, f"{year}_{stage}.pdf")
        if not get(d["url"], pdf):
            continue
        docs[stage] = d
        for num, rows in read(year, stage, pdf).items():
            # Each budget's total for the bill, and the agencies it goes to.
            total = sum(r[1] for r in rows)
            agencies = sorted({r[2] for r in rows if r[2]})
            bills.setdefault(num, []).append([stage, total, agencies, max(r[3] for r in rows)])
    with open(os.path.join(OUT, f"provisos_{year}.json"), "w") as f:
        json.dump({"docs": docs, "bills": bills}, f, indent=0)
    print(year, {s: sum(1 for v in bills.values() if any(x[0] == s for x in v)) for s in DOCS[year]})


if __name__ == "__main__":
    for y in sys.argv[1:] or sorted(DOCS):
        provisos(y)

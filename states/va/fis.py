#!/usr/bin/env python3
"""Virginia's fiscal impact statements (2026-12-01): whether the Department of Planning and Budget says a bill needs a
budget amendment. Each DPB statement (FiscalImpactStatements.csv's refids ending "F122"; the State Corporation
Commission's are F171, the Sentencing Commission's F160, Taxation's F161) opens with "Budget Amendment Necessary: Yes"
or "No" and "Items Impacted: 60, 62 (Compensation Board), 291 (DMAS) in HB30". The statements are PDFs on the LIS's
file store (lis.blob.core.windows.net/files/<n>.PDF); each is read once (pdftotext) and kept in
data/va/<session>1/FIS.json: {url: {"need": "Yes" | "No" | other words, "items": "...", "published": "1/20/2026"}}.

Only each bill's newest DPB statement is read (a later version's statement has a new address). 2026: 1,578 bills had
one; the first came 1-8 weeks after the bill was filed (107 by the members' budget amendment deadline of January 16).

Usage: python3 states/va/fis.py [session ...]   (fetch.py runs it for the current and next sessions)
"""
import csv, json, os, re, subprocess, sys, tempfile, time, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.va import profile as P

DPB = "F122"


def path(session):
    return os.path.join(P.DATA, f"{session}1", "FIS.json")


def load(session):
    try:
        return json.load(open(path(session)))
    except (OSError, ValueError):
        return {}


def newest(session):
    """{bill: the URL of its newest DPB statement}, from FiscalImpactStatements.csv (the file store numbers files in
    order, so the highest is the newest)."""
    f = os.path.join(P.DATA, f"{session}1", "FiscalImpactStatements.csv")
    if not os.path.exists(f):
        return {}
    out = {}
    with open(f, encoding="utf-8", errors="replace") as fh:
        for r in csv.reader(fh, skipinitialspace=True):
            if len(r) < 3 or not r[1].strip().endswith(DPB):
                continue
            bill, url = re.sub(r"^([A-Z]+)0*(\d+)$", r"\1\2", r[0].strip()), r[2].strip()
            n = int(re.sub(r"\D", "", url.rsplit("/", 1)[-1]) or 0)
            if bill not in out or n > out[bill][0]:
                out[bill] = (n, url)
    return {b: u for b, (n, u) in out.items()}


def read(text):
    t = re.sub(r"[ \t]+", " ", text)
    need = re.search(r"Budget Amendment Necessary:\s*([A-Za-z][^\n]*?)(?:\s{2,}|\s+Items Impacted|\n|$)", text)
    items = re.search(r"Items Impacted:\s*(.*?)(?:\n\s*Explanation:|\n\s*\n|\n\s*Fiscal Summary)", t, re.S)
    pub = re.search(r"PUBLISHED:\s*(\d+/\d+/\d{4})", t)
    word = (need[1].strip() if need else "")
    word = "Yes" if re.match(r"Yes\b", word) else "No" if re.match(r"No\b", word) else word
    return {"need": word, "items": re.sub(r"\s+", " ", items[1]).strip() if items else "",
            "published": pub[1] if pub else ""}


# ---- The statement's headline (2026-12-03, notes/fiscal-notes-survey.md; states/va/fiscal.py shows it) --------------
# From the "Fiscal Summary" and its tables ("General Fund Expenditure Impact:", "Nongeneral Fund Revenue Impact:" ...,
# FY columns and a TOTAL row): one table whose TOTAL is one year's figure or the same each year (within 5%); no line for
# several tables, a "/mtg"-style cell, an empty TOTAL, figures that vary by year, or savings. With no table: "no
# anticipated fiscal impact" sentences, "Minimal fiscal impact.", costs absorbed within existing resources. A summary
# saying indeterminate or unknown gets no line. Read by hand against 20 statements of 2026: 12 lines, all right.
# Checked again 2026-12-10: "$89,778.65" read as $65 (HB 741: fixed); no line for the $50,000 a bill that could lengthen
# sentences must carry when its cost can't be worked out ("minimum Woodrum impact funding", § 30-19.1:4: most of the
# "$50,000 once" lines), for "no impact if the budget keeps ..." (HB 23), or when the analysis calls part of the state's
# cost indeterminate (HB 793). "v" is the version the statement is on.
NO_COST = re.compile(r"\b(there is no anticipated (state )?fiscal impact|(is|are) not (expected|anticipated) to (create|have) (a|any) "
                     r"(state )?fiscal impact|will not have a (state )?fiscal impact|does not expect this proposal to have a fiscal "
                     r"impact|no (anticipated |expected )?fiscal impact (on|to|from|is)|no anticipated fiscal impact from the bill)"
                     r"(?!\s+(if|provided|assuming|unless)\b)", re.I)
ABSORB = re.compile(r"(absorbed|supported|accommodated|handled) (with|within) (the )?existing resources", re.I)
MINIMAL = re.compile(r"^\s*Minimal fiscal impact\.?\s*$", re.I | re.M)


def _tables(t):
    """[(table name, {FY: total})], or None when a cell isn't a plain figure ("$14,600 /mtg")."""
    out = []
    for m in re.finditer(r"^\s*((?:Nongeneral|General) Fund (?:Expenditure|Revenue) Impact):\s*\n(.*?)^\s*TOTAL([^\n]*)", t, re.M | re.S):
        hdr = re.search(r"^.*FY20\d\d.*$", m.group(2), re.M)
        if not hdr:
            continue
        if re.search(r"\bImpact:", m.group(2)):
            return None  # (no TOTAL of its own: the next table's)
        if "/" in m.group(2).split(hdr.group(0), 1)[-1] + m.group(3):
            return None
        cols = [(x.start(), x.end(), x.group()) for x in re.finditer(r"FY20\d\d", hdr.group())]
        line = m.group(0).splitlines()[-1]
        off = line.find("TOTAL") + 5
        got = {}
        for v in re.finditer(r"\(?\$?[\d,]+(?:\.\d+)?\)?|-", m.group(3)):
            s = v.group()
            centre = off + v.start() + len(s) / 2
            yr = min(cols, key=lambda c: abs((c[0] + c[1]) / 2 - centre))[2]
            got[yr] = 0 if s == "-" else float(re.sub(r"[^\d.]", "", s)) * (-1 if s.startswith("(") else 1)
        out.append((m.group(1), got))
    return out


def headline(t):
    """The statement's headline in the panel's words, or "" (fiscal_common's wording)."""
    from states import fiscal_common as F
    fs = re.search(r"Fiscal Summary:(.*?)(?:Fiscal Analysis:|General Fund|Nongeneral Fund|$)", t, re.S)
    ex = re.search(r"Explanation:(.*?)Fiscal Summary:", t, re.S)
    summ = fs.group(1) if fs else ""
    first = " ".join(summ.split())[:400]
    body = t[fs.start():] if fs else t
    if (re.search(r"minimum\W+Woodrum|Woodrum\W+impact", body, re.I)
            # (Local governments' and schools' costs aside: the headline is the state's.)
            or any(re.search(r"indeterminate|cannot be (determined|estimated)", x, re.I) and not re.search(r"\blocal", x, re.I)
                   for x in re.split(r"(?<=\.)\s", " ".join(body.split())))):
        return ""
    tb = _tables(t)
    if tb is None:
        return ""
    if tb:
        if len(tb) > 1:
            return ""
        kind, got = tb[0]
        nz = [(y, v) for y, v in sorted(got.items()) if v]
        if not nz or re.search(r"indeterminate|unknown|cannot be (determined|estimated)", first, re.I):
            return ""
        gf = kind.startswith("General")  # (else other funds: fees, federal money, trust funds)
        tail = "" if gf else ", outside the general fund"
        g = "general fund " if gf else ""
        vs = [abs(v) for _, v in nz]
        if "Expenditure" in kind:
            if any(v < 0 for _, v in nz):
                return ""  # (savings: not plain enough)
            what = f"Costs the state's {g}about {{}}" if gf else "Costs the state about {}"
        else:
            what = (f"Raises the state's {g}revenue by about {{}}" if all(v > 0 for _, v in nz)
                    else f"Lowers the state's {g}revenue by about {{}}" if all(v < 0 for _, v in nz) else "")
            if not what:
                return ""
        fy = lambda y: "FY" + y[2:]
        if len(nz) == 1:
            return what.format(F.dollars(vs[0])) + f" once, in {fy(nz[0][0])}{tail}"
        if max(vs) - min(vs) <= 0.05 * max(vs):
            if nz[-1][0] < max(got):  # (HB 203 of 2026: three years, then none)
                return what.format(F.dollars(vs[0])) + f" a year, {fy(nz[0][0])}–{fy(nz[-1][0])}{tail}"
            return what.format(F.dollars(vs[0])) + f" a year from {fy(nz[0][0])}{tail}"
        return ""
    if re.search(r"indeterminate|unknown|cannot be (determined|estimated)", first, re.I):
        return ""
    exp = " ".join(ex.group(1).split()) if ex else ""
    if NO_COST.search(first) or NO_COST.search(exp):
        return F.line("none")
    if MINIMAL.search(summ):
        return "Minimal cost to the state"
    if ABSORB.search(first):
        return "Its costs can be covered within existing budgets"
    return ""


def version(text):
    """"Bill Number: HB1015ER" -> "as passed by both houses"; "HB741" -> "as introduced"; "HB1278S1" -> "substitute"."""
    m = re.search(r"Bill Number:\s*[A-Z]+[ \t]*\d+([A-Z]*)", text)
    if not m:
        return ""
    return {"": "as introduced", "ER": "as passed by both houses", "S": "substitute", "H": "substitute",
            "EH": "as passed by the House", "ES": "as passed by the Senate", "E": "as amended"}.get(m.group(1), "")


def main(session, minutes=10):
    have, want = load(session), newest(session)
    # (Statements read before their version was kept, 2026-12-10, are read again.)
    todo = [u for u in want.values() if u not in have or "v" not in have[u]]
    stop = time.time() + minutes * 60
    got = 0
    for url in todo:
        if time.time() > stop:
            break
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org data fetch"})
            with urllib.request.urlopen(req, timeout=60) as r:
                pdf = r.read()
        except Exception as e:
            print(f"  {url}: {e}", file=sys.stderr)
            continue
        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
            tmp.write(pdf)
            tmp.flush()
            try:
                text = subprocess.run(["pdftotext", "-layout", tmp.name, "-"], capture_output=True, text=True, timeout=60).stdout
            except (OSError, subprocess.SubprocessError) as e:
                print(f"  pdftotext: {e}", file=sys.stderr)
                break
        have[url] = {**read(text), "fn": headline(text), "v": version(text)}
        got += 1
        if got % 200 == 0:
            _save(session, have)
        time.sleep(0.3)
    if got:
        _save(session, have)
    print(f"fiscal impact statements {session}: {len(want)} bills, {got} read, {len(todo) - got} left")


def _save(session, have):
    os.makedirs(os.path.dirname(path(session)), exist_ok=True)
    json.dump(have, open(path(session) + ".tmp", "w"))
    os.replace(path(session) + ".tmp", path(session))


def needs(session):
    """{bill: {"need", "items", "published"}} for bills whose newest DPB statement has been read."""
    have = load(session)
    return {b: have[u] for b, u in newest(session).items() if u in have}


if __name__ == "__main__":
    for s in map(int, sys.argv[1:]):
        main(s, minutes=600)

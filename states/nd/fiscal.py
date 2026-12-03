#!/usr/bin/env python3
"""North Dakota: each bill's fiscal note (2026-12-03, notes/fiscal-notes-survey.md).

The notes are written by the agency a bill affects (the Office of Management and Budget's form, filed with the
Legislative Council) for a version of the bill; each bill's versions page links them
(/assembly/69-2025/regular/bill-index/bi1145.html -> ../fiscal-notes/25-0359-05000-fn.pdf). fetch.py's fiscal_notes()
already reads each HB, SB, HCR and SCR's versions page and its last note (2 s apart; ndlegis.gov's robots.txt is Drupal's
stock one with no crawl delay) into data/nd/<year>/fiscal/<HB1145>.json; since 2026-12-03 it also keeps the note's
section 1 table there ("money", from `table()`), read with pdftotext -bbox so each figure lands in its column.

Section 1, "State Fiscal Effect", is a table: Revenues, Expenditures and Appropriations, by General Fund and Other Funds,
for three bienniums (the one ending, the one the session budgets for, the next): "$(2,000,000)" is a loss. The headline
reads only the session's biennium (the one beginning July 1 of the assembly's first year: 2025-2027 for the 69th):
  the whole table empty or $0, and the agency's words empty
  or saying there's no fiscal impact ("minimal": "No
  significant cost to the state"; "See attached": none)      -> "No cost to the state"
  one expenditure (general fund, other funds, or both)       -> "Costs the state's general fund about $1.9 million over
                                                                two years" / "Costs the state about $500,000 over two
                                                                years, outside the general fund" / "Costs the state ..."
  one revenue change, one sign                               -> "Raises (Lowers) the state's general fund revenue by
                                                                about $X over two years" (or the state's revenue)
  anything else (revenues and expenditures both, signs that differ, a figure only in another biennium, a note saying its
  effect can't be determined) gets the link alone. The biennium is named beside the line ("2025–27").
"""
import glob, html, json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.nd import profile as P

BY = "State agency"
COUNCIL = "Legislative Council"
TIP_COUNCIL = ("The Legislative Council’s note that the bill, as amended, no longer has a fiscal impact (Joint Rule 501).")
TIP = ("North Dakota’s fiscal notes are written by the state agency a bill affects and filed with the Legislative "
       "Council. The figure is the note’s own table for the two-year budget period that begins July 1 after the "
       "session. A new note is written when the bill changes.")
# A note that says its effect can't be pinned down gets the link alone (the survey's rule).
HEDGE = re.compile(r"indeterminable|indeterminate|undetermined|unknown|cannot be (?:determined|estimated|quantified)|"
                   r"can ?not be (?:determined|estimated|quantified)|unable to (?:determine|estimate|quantify)|"
                   r"not (?:able to|possible to) (?:determine|estimate|quantify)|difficult to (?:predict|determine|estimate)|"
                   r"\bup to\b|\bat least\b|\bpartial\b|\bcould\b|\bpotential", re.I)


def _num(s):
    """"$(2,000,000)" -> -2000000.0; "$0" -> 0.0; None when it isn't a figure."""
    m = re.fullmatch(r"-?\$?\s*(\()?\$?([\d,]+(?:\.\d+)?)\)?", s.strip())
    if not m:
        return None
    n = float(m.group(2).replace(",", ""))
    return -n if m.group(1) or s.strip().startswith("-") else n


def table(bbox):
    """Section 1's table from `pdftotext -bbox -f 1 -l 1` output: {"years": ["2023-2025", "2025-2027", "2027-2029"],
    "rows": {"Revenues": [six cells or None], "Expenditures": [...], "Appropriations": [...]}} (cells: general fund and
    other funds for each biennium, in that order), or None when the table isn't there as expected."""
    words = [(float(a), float(b), float(c), html.unescape(w)) for a, b, c, w in
             re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="[\d.]+">(.*?)</word>', bbox)]
    try:
        top = next(y for i, (x, y, _, w) in enumerate(words) if w == "State" and i + 2 < len(words)
                   and words[i + 1][3] == "Fiscal" and words[i + 2][3] == "Effect")
        end = next(y for i, (x, y, _, w) in enumerate(words) if y > top and w == "County," and words[i - 1][3] == "-")
    except StopIteration:
        return None
    sec = [w for w in words if top < w[1] < end]
    years = sorted((x, w) for x, y, _, w in sec if re.fullmatch(r"\d{4}-\d{4}", w))
    heads = sorted(x for x, y, _, w in sec if w in ("General", "Other"))
    kinds = [next(w for x2, y, _, w in sec if x2 == x and w in ("General", "Other")) for x in heads]
    if len(years) != 3 or len(heads) != 6 or kinds != ["General", "Other"] * 3:
        return None
    rows = {}
    for label in ("Revenues", "Expenditures", "Appropriations"):
        ys = [y for x, y, _, w in sec if w == label and x < heads[0]]
        if len(ys) != 1:
            return None
        cells = [None] * 6
        for x, y, x2, w in sec:
            if abs(y - ys[0]) < 3 and x > heads[0] - 40 and w not in (label,):
                v = _num(w)
                if v is None:
                    return None  # a word in the table that isn't a figure: read by hand
                col = max((i for i, h in enumerate(heads) if h <= x + 15), default=0)
                if cells[col] is not None:
                    return None
                cells[col] = v
        rows[label] = cells
    return {"years": [w for _, w in years], "rows": rows}


def read(pdf):
    """What `notes()` needs from a note's PDF bytes: {"table": table() or None, "hedge": the hedge words found, "lc"}."""
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in.pdf")
        with open(src, "wb") as f:
            f.write(pdf)
        bbox = subprocess.run(["pdftotext", "-bbox", "-f", "1", "-l", "1", src, "-"], capture_output=True, timeout=120)
        text = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", src, "-"], capture_output=True, timeout=120)
    t = text.stdout.decode("utf-8", "replace")
    if re.search(r"FISCAL NOTE SUBSTITUTE", t[:400]) and re.search(r"no\s+longer\s+has\s+a\s+fiscal\s+impact", t):
        return {"none": 1}  # (the Legislative Council's substitute: amended, no fiscal impact now, Joint Rule 501)
    agency = re.search(r"^\s*Agency:\s*(.+?)\s*$", t, re.M)
    return {"table": table(bbox.stdout.decode("utf-8", "replace")), "said": said(t),
            "hedge": sorted({m.group(0).lower() for m in HEDGE.finditer(said(t))}), "agency": agency.group(1) if agency else ""}


# The form's own prompts under sections 4-7, left out of what the agency said.
PROMPTS = [r"Identify and provide a brief description of the sections of the measure which have fiscal impact\. Include any "
           r"assumptions and comments relevant to the analysis\.",
           r"For information shown under state fiscal effect in 1 or 2, please explain the (?:revenue|expenditure|appropriation) "
           r"amounts\. Provide detail, when appropriate, for each [^.]*?(?:affected|executive budget)[^.]*\.",
           r"Explain the relationship between the amounts shown for expenditures and appropriations\.",
           r"Indicate whether the appropriation or a part of the appropriation is included in the executive budget or relates "
           r"to a continuing appropriation\.",
           r"\d - (?:Fiscal Impact Sections Detail|Revenues Detail|Expenditures Detail|Appropriations Detail)",
           r"\bN/?A\b\.?"]


def said(t):
    """Sections 4-7 of a note, in the agency's own words (the form's prompts and "N/A" left out)."""
    i, j = t.find("4 - Fiscal Impact Sections"), t.find("Contact Information")
    body = re.sub(r"\s+", " ", t[i:j] if i >= 0 and j > i else t[i:] if i >= 0 else "")
    for p in PROMPTS:
        body = re.sub(p, " ", body, flags=re.I)
    return re.sub(r"\s+", " ", body).strip()


NO_IMPACT = re.compile(r"(?:does|will|would) not have (?:a|any) fiscal (?:impact|effect)|no fiscal (?:impact|effect)|"
                       r"there (?:is|are|will be) no (?:fiscal |expenditures? |revenue )?impact", re.I)


def headline(money, session):
    """(line, biennium) or ("", "")."""
    if money and money.get("none"):
        return F.line("none"), ""
    if not money or not money.get("table") or money.get("hedge"):
        return "", ""
    t = money["table"]
    want = f"{session}-{session + 2}"
    if want not in t["years"]:
        return "", ""
    i = t["years"].index(want)
    rows = t["rows"]
    if all(not v for r in rows.values() for v in r):
        # (An empty table: "No cost" only when the agency's words say so, or there are none; "See attached" (an
        # actuary's letter) or a note on something else gets the link alone.)
        words = money.get("said", "")
        if "$" in words or re.search(r"attach", words, re.I):
            return "", ""
        if re.search(r"\bminimal\b", words, re.I):
            return F.line("minimal"), ""
        if not words or NO_IMPACT.search(words):
            return F.line("none"), ""
        return "", ""
    others = [v for r in rows.values() for k, v in enumerate(r) if k // 2 != i and v]
    if others and not any(rows[r][2 * i] or rows[r][2 * i + 1] for r in rows):
        return "", ""  # (only another biennium: a note on the budget period ending, or one after)
    rev = [rows["Revenues"][2 * i] or 0, rows["Revenues"][2 * i + 1] or 0]
    exp = [rows["Expenditures"][2 * i] or 0, rows["Expenditures"][2 * i + 1] or 0]
    span = f"{session}–{str(session + 2)[2:]}"
    apr = [rows["Appropriations"][2 * i] or 0, rows["Appropriations"][2 * i + 1] or 0]
    if any(a and not e for a, e in zip(apr, exp)):
        return "", ""  # (money appropriated from a fund the table shows no spending from: HB 1575 of 2025)
    if any(rev) and any(exp):
        return "", ""
    if any(exp):
        if min(exp) < 0:
            return "", ""  # (a saving written as a negative expenditure: rare, read by hand)
        if exp[0] and not exp[1]:
            return f"Costs the state's general fund about {F.dollars(exp[0])} over two years", span
        if exp[1] and not exp[0]:
            return f"Costs the state about {F.dollars(exp[1])} over two years, outside the general fund", span
        return f"Costs the state about {F.dollars(sum(exp))} over two years", span
    if any(rev):
        if rev[0] and rev[1] and (rev[0] > 0) != (rev[1] > 0):
            return "", ""  # (money moved between funds: a loss to one, a gain to another)
        total = sum(rev)
        whose = ("the state's general fund revenue" if rev[0] and not rev[1]
                 else "the state's revenue outside the general fund" if rev[1] and not rev[0] else "the state's revenue")
        return f"{'Raises' if total > 0 else 'Lowers'} {whose} by about {F.dollars(total)} over two years", span
    return "", ""  # (only appropriations: read by hand)


def notes(session):
    """{"HB1145": note(...)} for every bill whose versions page links a fiscal note (fetch.py's fiscal/<bill>.json)."""
    bills = ((json.load(open(os.path.join(P.DATA, str(session), "bills.json"))) if os.path.exists(
        os.path.join(P.DATA, str(session), "bills.json")) else {}) or {}).get("bills") or {}
    pages = {re.sub(r"\s+", "", b.get("name") or ""): b.get("url") or "" for b in bills.values()}
    out = {}
    for path in glob.glob(os.path.join(P.DATA, str(session), "fiscal", "*.json")):
        rec = F.load(path)
        key = os.path.basename(path)[:-5]
        page = pages.get(key, "")
        if not rec.get("note") or "/bill-overview/bo" not in page:
            continue
        url = page.rsplit("/bill-overview/", 1)[0] + "/fiscal-notes/" + rec["note"]
        c, span = headline(rec.get("money"), int(session))
        m = rec.get("money") or {}
        council = bool(m.get("none"))
        by = COUNCIL if council else (m.get("agency") or BY)  # ("Office of the Adjutant General", "NDUS" as written)
        out[key] = F.note(url, by, c, span if c else "", (TIP_COUNCIL if council else TIP) if c else "")
    return out


if __name__ == "__main__":  # python3 states/nd/fiscal.py <session> note.pdf ...: a note's table and headline
    for p in sys.argv[2:]:
        r = read(open(p, "rb").read())
        print(p, json.dumps(r), headline(r, int(sys.argv[1])))

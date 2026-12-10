#!/usr/bin/env python3
"""Delaware: each bill's fiscal note from the Office of the Controller General (2026-12-03, notes/fiscal-notes-survey.md).

The bill pages fetch.py already reads list the notes under "Fiscal Note/Fee Impact" (data/de/<year>/bills/<HB404>.json,
detail.fields: "F/N (Complete) View PDF", "F/I (Complete) View PDF", "F/N (Incomplete)", "Not Required"; detail.links:
/json/BillDetail/GetPdfDocument?fileAttachmentId=654576, in the field's order). The bill's own note is linked: the
current substitute's (HS 1 for HB 449) when it has one, else the bill's ("on the original bill" when a substitute holds
its place); a fee impact statement (F/I, 29 Del. C. § 913) only when there's no fiscal note. "Not Required" and
"Incomplete" link nothing and say nothing (not required isn't "no cost"). 2023-24: 217 of 921 bills and substitutes with
a fiscal note; 2025-26: 209 of 1,017 (linked, with fee impact statements: 185 of 785 bills, 187 of 833).

The headline reads the note's "Cost:" table (rows "Fiscal Year 2027:", three years), only when its columns are plain
costs: none named, or "Ongoing"/"Recurring/Operating" and "One-Time", or a "Total" column beside costs (not revenue,
losses, local or school costs, named funds, GHIP or Medicaid), and every cell a dollar figure, blank, "-", "None" or "N/A":
  the same ongoing figure each year      -> "Costs the state about $400,000 a year" (", plus $2 million once")
  one year only                          -> "Costs the state about $3,200 in fiscal 2027"
  otherwise, the years summed            -> "Costs the state about $3.1 million over three years (fiscal 2027-2029)"
  every cell $0                          -> "No cost to the state"
Ranges ("$5.0 - $7.7 million"), "Indeterminable", a note saying a cost is unknown, and anything else get the link alone, as do notes giving only a revenue
change ("General Fund Revenue Loss:"). `main()` (fetch.py, on GitHub, 2 s apart; legis.delaware.gov has no robots.txt:
the address redirects to its "not found" page) reads each note once into data/de/<year>/fiscalnotes.json, {address:
{"c": headline, "b": the Cost block's lines}}. Read by hand against 61 notes of 2023-26 (fetched 3 s apart, 2026-12-03): 24 headlines, all right.
"""
import glob, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.de import convert as C
from states.de import profile as P

BY = "Office of the Controller General"
SITE = "https://legis.delaware.gov"
TIP = ("The Controller General’s estimate of what the bill costs the state, from the note’s cost table (the state’s "
       "fiscal years end June 30).")
GENERIC = re.compile(r"(?:State\s+)?(?:Ongoing|Recurring|Operating|Recurring/Operating|Operating/Recurring|One-Time|One Time|"
                     r"Recurring\s+Operating|Total)(?:\s+Costs?)?|Costs?", re.I)
BAD = re.compile(r"revenue|loss|local|school|county|federal|saving|GHIP|Medicaid|DOI|TTF|Transportation|ASF|Special|"
                 r"Fund|Unit|Share|Indetermin|range|up to|at least|partial", re.I)
WORDS = {2: "two", 3: "three", 4: "four", 5: "five"}
CELL = re.compile(r"\$\s?[\d,]+(?:\.\d+)?(?:\s*(?:million|billion))?|(?<!\S)(?:-|–|None|N/A|Not in Effect|Not applicable)(?!\S)", re.I)


def _amount(c):
    m = re.fullmatch(r"\$\s?([\d,]+(?:\.\d+)?)(?:\s*(million|billion))?", c.strip(), re.I)
    if not m:
        return 0.0  # (blank, "-", "None", "N/A", "Not in Effect": nothing that year)
    return float(m.group(1).replace(",", "")) * {"million": 1e6, "billion": 1e9}.get((m.group(2) or "").lower(), 1)


def _labels(line):
    """A header line's labels and where each starts: [(start, label)]."""
    return [(m.start(), m.group(0).strip()) for m in re.finditer(r"\S+(?: \S+)*", line)]


def block(t):
    """The lines of the note's "Cost:" table: from "Cost:" to "Prepared by" (or the page's foot), or []."""
    t = t.replace("\f", "\n")  # (a page break just before "Cost:")
    m = re.search(r"(?m)^[ \t]*Cost:[ \t]*$", t)
    if not m:
        return []
    out = []
    for ln in t[m.end():].split("\n"):
        if re.search(r"Prepared by|Page \d+ of \d+|Office of the Controller", ln):
            break
        if ln.strip():
            out.append(ln.rstrip())
    return out


def headline(lines):
    if not lines or len(lines) > 12:
        return ""
    rows = [(i, ln) for i, ln in enumerate(lines) if re.match(r"\s*Fiscal Year \d{4}:?", ln)]
    if len(rows) < 2 or rows[0][0] + len(rows) != len(lines) or any(b - a != 1 for (a, _), (b, _) in zip(rows, rows[1:])):
        return ""  # (a cell wrapped onto a second line, a note under the table: the link alone)
    head = lines[:rows[0][0]]
    if any(BAD.search(h) for h in head):
        return ""
    years = [int(re.match(r"\s*Fiscal Year (\d{4})", ln).group(1)) for _, ln in rows]
    cells = []
    for _, ln in rows:
        rest = re.sub(r"^\s*Fiscal Year \d{4}:?", lambda m: " " * len(m.group(0)), ln)
        found = [(m.start(), m.group(0)) for m in CELL.finditer(rest)]
        left = CELL.sub("", rest).strip()
        if left:  # ("Indeterminable", "$70,000 - $134,000", a word the reader doesn't know)
            return ""
        cells.append(found)
    if re.search(r"\$[\d,.]+\s*[-–]\s*\$?[\d,.]+", "\n".join(lines)):
        return ""
    labels = [l for h in head for l in _labels(h)]
    if any(not GENERIC.fullmatch(l) for _, l in labels):
        return ""
    names = [l.lower() for _, l in labels]
    width = max(len(c) for c in cells)
    if width == 0:
        return ""
    if all(_amount(v) == 0 for c in cells for _, v in c):
        return F.line("none") if all(re.fullmatch(r"\$\s?0", v.strip()) for c in cells for _, v in c) else ""
    n = len(years)

    def over(per_year):
        """Each year's cost, as one line: a single year's ("in fiscal 2027"), else the years' sum."""
        nz = [(y, v) for y, v in zip(years, per_year) if v]
        if len(nz) == 1:
            return f"Costs the state about {F.dollars(nz[0][1])} in fiscal {nz[0][0]}"
        return f"Costs the state about {F.dollars(sum(per_year))} over {WORDS.get(n, n)} years (fiscal {years[0]}–{years[-1]})"
    if any(x.startswith("total") for x in names):
        # The Total column: the last cell of every row.
        if not names[-1].startswith("total") or any(len(c) != width for c in cells):
            return ""
        tot = [_amount(c[-1][1]) for c in cells]
        return over(tot)
    if width == 1 and len(labels) <= 1:
        v = [_amount(c[0][1]) if c else 0.0 for c in cells]
        one = bool(labels) and re.match(r"one", names[0])
        if one:
            return f"Costs the state about {F.dollars(sum(v))} once" if sum(v) else ""
        if len(set(v)) == 1:
            return f"Costs the state about {F.dollars(v[0])} a year"
        return over(v)
    if len(labels) != 2 or width > 2:
        return ""
    kinds = ["one" if re.match(r"one", x) else "on" for x in names]
    if sorted(kinds) != ["on", "one"]:
        return ""
    starts = [s for s, _ in labels] if len({h for h in head if _labels(h)}) == 1 else None
    if starts is None:
        # (Two header lines: the columns from the line with both labels' first words.)
        two = [h for h in head if len(_labels(h)) == 2]
        if not two:
            return ""
        starts = [s for s, _ in _labels(two[0])]
    on, one, every = [], 0.0, []
    for c in cells:
        yr, row = 0.0, 0.0
        for pos, v in c:
            k = kinds[min(range(2), key=lambda j: abs(starts[j] - pos))]
            row += _amount(v)
            if k == "one":
                one += _amount(v)
            else:
                yr += _amount(v)
        on.append(yr)
        every.append(row)
    if len(set(on)) == 1 and on[0]:
        return f"Costs the state about {F.dollars(on[0])} a year" + (f", plus {F.dollars(one)} once" if one else "")
    return over(every)


# A cost the note itself can't put a figure on, said in its assumptions, not its table ("These costs are unknown": HB 387 of
# 2025).
UNKNOWN = re.compile(r"\b(?:unknown|indeterminable|indeterminate|undetermined)\b|(?:cannot|can not|unable to) be (?:determined|"
                     r"estimated|quantified|projected)|unable to (?:determine|estimate|quantify|project)", re.I)
READER = 2  # (2, 2026-12-10: UNKNOWN; the notes with a headline are read again)


def read(text):
    b = block(text)
    return {"c": "" if UNKNOWN.search(text) else headline(b), "b": b}


def _fn_links(d):
    """{"F/N": url, "F/I": url} from a bill file's "Fiscal Note/Fee Impact" field and links."""
    det = (d or {}).get("detail") or {}
    field = (det.get("fields") or {}).get("Fiscal Note/Fee Impact") or ""
    links = [l["href"] for l in (det.get("links") or {}).get("Fiscal Note/Fee Impact") or [] if l.get("href")]
    kinds = [k for k, has in re.findall(r"(F/[NI]) \(Complete\)( View PDF)?", field) if has]
    if len(kinds) != len(links):
        return {}
    return {k: (u if u.startswith("http") else SITE + u) for k, u in zip(kinds, links)}


def _newest(session):
    """Bill -> (address, "F/N" | "F/I", version words)."""
    rows = C.load(session, "list")
    subs = {}
    for r in rows:
        if r.get("LegislationTypeId") == 6:
            parent = C.number(r.get("SubstituteParentLegislationDisplayCode"))
            if parent:
                subs.setdefault(parent, []).append(r)
    out = {}
    for r in rows:
        if r.get("LegislationTypeId") != 1:
            continue
        p = C.number(re.sub(r"\s*(?:w/|-[HS]A).*$", "", C.text(r.get("LegislationNumber") or r.get("LegislationDisplayCode"))))
        if not p or p in out:
            continue
        sr = sorted(subs.get(p, []), key=lambda x: x.get("SubstituteLegislationNumberOrdering") or 0)
        live = next((x for x in reversed(sr) if x.get("StatusName") != "Lieu/Substituted"), sr[-1] if sr else None)
        cur = _fn_links(C.bill_file(session, C.sub_key(live))) if live else {}
        orig = _fn_links(C.bill_file(session, p))
        if live and cur:
            name = C.text(live.get("LegislationDisplayCode") or "").split(" w/")[0]
            ver = re.sub(r"^([HS])S (\d+) for .*", lambda m: f"on {'House' if m.group(1) == 'H' else 'Senate'} Substitute {m.group(2)}", name)
            pick, tag = cur, ver if ver != name else ""
        elif orig:
            pick, tag = orig, "on the original bill" if live else ""
        else:
            continue
        k = "F/N" if "F/N" in pick else "F/I"
        out[p] = (pick[k], k, tag, bool(live) and pick is orig)
    return out


def cache_path(session):
    return os.path.join(P.DATA, str(session), "fiscalnotes.json")


def notes(session):
    have = F.load(cache_path(session))
    out = {}
    for p, (u, k, tag, stale) in _newest(session).items():
        c = "" if k != "F/N" or stale else (have.get(u) or {}).get("c") or ""
        out[p] = F.note(u, BY, c, tag, TIP if c and c.startswith("Costs") else "",
                        "" if k == "F/N" else "Fee impact statement")
    return out


def main(session, minutes=3):
    urls = [u for u, k, _, stale in _newest(session).values() if k == "F/N" and not stale]
    F.reread(cache_path(session), READER, lambda v: bool((v or {}).get("c")))
    F.read_pdfs(urls, cache_path(session), read, minutes, 2.0, f"fiscal notes {session}")


if __name__ == "__main__":
    main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 3)

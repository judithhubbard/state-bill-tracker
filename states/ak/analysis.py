#!/usr/bin/env python3
""""What it does" for Alaska's bills that have no lead from their own text (2026-12-03, the owner's decision: "fiscal
notes"): the "Analysis" section of the state agencies' fiscal notes, which describes the bill before it turns to the
cost ("This bill elevates the offense of failing to report a violent crime against an adult from a violation to a class B
misdemeanor."). About 140 bills a Legislature have no lead: bills that only change wording inside existing sections,
whose lead would be only "Amends AS ..." (states/ak/billtext.py; NOTES.md).

Each bill's notes are listed in its BASIS record (FiscalNotes: Preparer, PublishedDate, Url, e.g.
https://www.akleg.gov/PDF/34/F/HB0170-3-2-050925-DPS-N.PDF: bill, note number, the agency's code). The PDFs (robots.txt
allows /PDF/ since 2026-12-02) are read only on GitHub (akleg.gov answers 403 to the owner's computer), by
fiscal_common.read_pdfs(): each note once, three seconds apart, in the run's minutes, resumable. The newest note first
(PublishedDate, then the note number); when its analysis only discusses the cost ("The Division of Finance is submitting a
zero dollar fiscal note ..."), the next newest, up to four notes a bill. The analysis's text is kept, so a change to the
rules below needs no download: data/ak/<first year>/analyses.json, {note's address: its analysis section, or "" when the
note has none (the Legislature's own and the committees' notes)}.

statements(first) gives billtext.write_texts() each bill's "What it does": the analysis's paragraphs that describe the bill
(a paragraph naming "this bill", "the legislation", "HB 170" ...), up to about 600 characters, without the sentences
about cost, staff, budgets and the note itself; labelled "From the Department of Public Safety's fiscal note analysis."
Usage: python3 states/ak/analysis.py <first year> [minutes]   (on GitHub; fetch.py calls main())
       python3 states/ak/analysis.py --show <first year> [bill ...]   (what each bill would show, from the kept analyses)
"""
import json, os, re, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as FC
from states.ak import convert as C, profile as P

TRIES = 4  # notes read a bill at most
MAX = 600  # characters shown, about
AGENCY = {"ADM": "Department of Administration", "AJS": "Alaska Court System",
          "CED": "Department of Commerce, Community, and Economic Development", "COR": "Department of Corrections",
          "DEC": "Department of Environmental Conservation", "DFC": "Department of Family and Community Services",
          "DFG": "Department of Fish and Game", "DNR": "Department of Natural Resources", "DOH": "Department of Health",
          "DOT": "Department of Transportation and Public Facilities", "DPS": "Department of Public Safety",
          "EED": "Department of Education and Early Development", "GOV": "Office of the Governor",
          "LAW": "Department of Law", "LWF": "Department of Labor and Workforce Development",
          "MVA": "Department of Military and Veterans' Affairs", "REV": "Department of Revenue",
          "UA": "University of Alaska"}
# (The Legislature's own notes and the committees' (LEG, CCS, FIN, ...) have no analysis section: not read.)
CODE = re.compile(r"-([A-Z]{2,3})-[YN]\.PDF$", re.I)


def folder(first):
    return os.path.join(P.DATA, str(first))


def cache_path(first):
    return os.path.join(folder(first), "analyses.json")


def agency(url):
    m = CODE.search(url or "")
    return AGENCY.get(m.group(1).upper()) if m else None


def notes_of(rec):
    """The bill's agencies' notes, newest first."""
    def key(n):
        d = n.get("PublishedDate") or ""  # "03/10/2025"
        m = re.match(r"(\d\d)/(\d\d)/(\d{4})", d)
        num = re.search(r"-(\d+)-\d-\d{6}-", n.get("Url") or "")
        return (f"{m.group(3)}{m.group(1)}{m.group(2)}" if m else "", int(num.group(1)) if num else 0)
    return [n["Url"] for n in sorted(rec.get("FiscalNotes") or [], key=key, reverse=True) if agency(n.get("Url"))]


def records(first):
    """{bill: (its record's StatusDate, [its agencies' notes, newest first])}."""
    out = {}
    d = os.path.join(folder(first), "bills")
    for f in os.listdir(d) if os.path.isdir(d) else []:
        try:
            rec = json.load(open(os.path.join(d, f)))
        except (OSError, ValueError):
            continue
        k = C.number(rec)
        if k:
            out[k] = (rec.get("StatusDate") or "", notes_of(rec))
    return out


# What a note's analysis says about cost, staff and the note itself, not the bill.
COST = re.compile(r"fiscal (?:note|impact|effect)|\babsorb|\bzero\b|\bimpacts?\b|\bcosts?\b(?! Charge)|\bpositions?\b|personnel|"
                  r"range \d+,? step|expenditure|\bFY ?\d{2}|\bestimat|\bprojects?\b|budget authority|operating budget|"
                  r"appropriation request|existing (?:resources|authority|budget)|workload|\bstaff(?:ing)?\b|funded by|"
                  r"fund source|revenues? (?:reported|collect)|change in revenue|reduced revenue|"
                  r"Official Election Pamphlet|would require a constitutional amendment to appear|placed on the general election ballot|"
                  # (what the agency itself will do: "The Department of Public Safety, through the Alaska State Troopers, is
                  # already responsible ...", "Troopers will enforce the offense as part of routine investigative work.")
                  r"^(?:The |This )?(?:department|division|agency|office|court system|commission|troopers)\b|"
                  r"new duties|routine (?:investigative|work|duties)|\bdoes not (?:create|require|expand|impose|change the)|\bfunded\b|"
                  r"currently performed", re.I)
NAMES = re.compile(r"\b(?:this|the|proposed) (?:bill|legislation|resolution|act|amendment|proposal|change)s?\b|"
                   r"\b(?:[HS]B|[HS]JR|CS[HS]B) ?\d+|\b(?:House|Senate) (?:Bill|Joint Resolution) \d+", re.I)
HEADING = re.compile(r"^(?:Background|Analysis|Revenue Impact|Fiscal Impact|Implementation Costs?|Summary|Overview|"
                     r"Bill Summary|Purpose|Discussion|Assumptions?)\s*:?$", re.I)


def section(text):
    """A note's Analysis section (pdftotext -layout's text): from the "Analysis" heading on page 2 to the end, without
    page footers; "" when there's none."""
    m = re.search(r"(?m)^\s*Analysis\s*$", text)
    if not m:
        return ""
    a = text[m.end():]
    a = re.sub(r"(?m)^.*(?:Page \d+ of \d+|Control Code:|\(Revised \d|FISCAL NOTE ANALYSIS|LEGISLATIVE SESSION|BILL NO\.).*$", "", a)
    a = a.replace("‐", "-").replace("‑", "-").replace(" ", " ")
    return re.sub(r"\n\s*\n+", "\n\n", a).strip()[:6000]


def sentences(p):
    # (Also after an abbreviation in capitals: "... for RAPA. This legislation ...".)
    return [x for x in re.split(r"(?:(?<=[a-z0-9)\"”%])|(?<=[A-Z]{2}))\.\s+(?=[A-Z(\"“])", p) if x.strip()]


def end(x):
    """A sentence with its full stop (once: '... "Alcohol use can cause cancer."')."""
    x = x.strip()
    return x if re.search(r"[.!?][\"”’']?$", x) else x + "."


def describe(a):
    """The analysis's account of the bill, or "" when it only discusses the cost (or names no bill)."""
    paras = []
    for block in a.split("\n\n"):
        lines = [l.strip() for l in block.split("\n") if l.strip()]
        # (A table, columns of figures: the end of the account. A heading alone: skipped.)
        if any(re.search(r"\S {3,}\S", l) for l in lines):
            if paras:
                break
            continue
        if len(lines) == 1 and HEADING.match(lines[0]):
            continue
        if lines and HEADING.match(lines[0]):
            lines = lines[1:]
        if lines:
            paras.append(re.sub(r"\s+", " ", " ".join(lines)))
    out, started = [], False
    for p in paras:
        names = bool(NAMES.search(p))
        keep = [end(x) for x in sentences(p) if not COST.search(x)]
        if not started:
            # The first sentence that names the bill and says something other than the cost starts the account (the
            # background before it is left out: "State of Alaska overtime pay requirements begin ...").
            k = next((i for i, x in enumerate(keep) if NAMES.search(x)), None)
            if not names or k is None:
                continue
            keep, started = keep[k:], True
        elif not keep or len(keep) < len(sentences(p)) / 2:
            break  # (a paragraph mostly about the cost: the account is over)
        out.append(" ".join(keep))
        if sum(map(len, out)) >= MAX * 0.6:
            break
    text = "\n".join(out)
    if len(text) > MAX:
        cut, n = [], 0
        for x in sentences(text.replace("\n", " \n")):
            if cut and n + len(x) > MAX:
                break
            cut.append(end(x.strip()))
            n += len(x)
        text = " ".join(cut)
        if len(text) > MAX + 200:
            text = text[:MAX].rsplit(" ", 1)[0].rstrip(",;:") + " …"
    # (Nothing left but a phrase: "This bill would not have an impact on the court system.")
    return text if len(text) >= 25 else ""


def statements(first):
    """{bill: {"statement", "label"}} from the analyses kept, for every bill whose notes have one."""
    have = FC.load(cache_path(first))
    out = {}
    for bill, (_, urls) in records(first).items():
        for u in urls[:TRIES]:
            t = describe(have.get(u) or "")
            if t:
                out[bill] = {"statement": t, "label": f"From the {agency(u)}'s fiscal note analysis."}
                break
    return out


def wanted(first, skip):
    """The notes to read next: for each bill without a lead (not in skip), its newest note not read yet, when every newer
    one was read and says nothing of the bill. The bills acted on latest first."""
    have = FC.load(cache_path(first))
    out = []
    for bill, (day, urls) in sorted(records(first).items(), key=lambda x: x[1][0], reverse=True):
        if bill in skip:
            continue
        for u in urls[:TRIES]:
            if u not in have:
                out.append(u)
                break
            if describe(have[u]):
                break
    return out


def main(first, minutes=10):
    """Reads the notes still wanted for the Legislature's bills whose text was read and gave no lead. Returns how many
    are left."""
    from states.ak import billtext
    try:
        cache = json.load(open(os.path.join(folder(first), "leads.json")))
    except (OSError, ValueError):
        cache = {}
    lead = billtext.leads(cache)
    skip = set(lead) | {b for b in records(first) if b not in cache}
    stop = time.time() + minutes * 60
    left = 0
    while time.time() < stop:
        todo = wanted(first, skip)
        left = len(todo)
        if not todo:
            break
        FC.read_pdfs(todo, cache_path(first), section, minutes=max(0.5, (stop - time.time()) / 60), delay=3.0,
                     label=f"{first} fiscal note analyses")
    billtext.write_texts(first, cache)
    print(f"{first} analyses: {len(statements(first))} bills with one; {left} notes wanted at the last pass", flush=True)
    return left


def show(first, bills):
    s = statements(first)
    for b in bills or sorted(s):
        print(f"== {b}: {s.get(b, {}).get('label', '(none)')}\n{s.get(b, {}).get('statement', '')}\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--show"]:
        show(int(sys.argv[2]), sys.argv[3:])
    else:
        main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 10)

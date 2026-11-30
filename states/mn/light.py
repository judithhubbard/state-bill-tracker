"""Light history for MN (states/light.py, states/LIGHT.md): the 90th to 92nd Legislatures (2017-18 to 2021-22). The Revisor's API is one request a bill (about 8,000 a Legislature). From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/mn/light_bulk.json.

"What it does" (2026-11-29, `what()`): House Research's bill summaries, as the full sessions read them (fetch.py's
hrd_summaries(), convert.py's hrd_text()): its two lists for the Legislature (www.house.mn.gov/hrd/billsum.aspx?ls=91
&filter=AllHF and AllSF; robots.txt bars only /Fiscal2/) and each summary's PDF (/hrd/bs/91/hf0001.pdf), a second apart:
about 1,700-2,000 a Legislature (1,674 House files listed for the 91st), 200 took 8 minutes here, so about 1.5
hours a Legislature; allow up to 7 hours on GitHub (each kept as it's read, states/light_cache.py: runs resume). The Senate's own summaries
(www.mnsenate.gov/api/billsummary/year/bill/<year>) list almost nothing before 2023 (15 for 2019, all of a special
session), so they're left out.
    python3 states/light.py --what mn 2017 2019 2021"""
import os, re, sys
from collections import defaultdict
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015}
SESSIONS = [2015, 2017, 2019, 2021]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("mn", session, data)
    return O.fetch("mn", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("mn", session, data, P)
    return O.records("mn", session, data, P)


def what(session, scratch, only=None):
    """{bill ("HF10"): House Research's newest summary of it} for the Legislature that began in `session` (`only`: a
    set of bills, for a sample)."""
    if session in LEGISCAN:
        return {}  # (LegiScan's description is the record's own "What it does")
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads a state filter from the command line when loaded)
    try:
        from states.mn import fetch as F, convert as C
    finally:
        sys.argv = saved
    if not F.PDFTOTEXT:
        print("mn: pdftotext isn't installed; no summaries read", flush=True)
        return None
    ls = (session - 1837) // 2  # 2019 -> the 91st Legislature
    pdfs = {}
    for which in ("AllHF", "AllSF"):
        page = F.text_of(F.request(f"{F.HOUSE}/hrd/billsum.aspx?ls={ls}&filter={which}", f"{session} House Research {which}"))
        for href in re.findall(r'href="([^"]*/hrd/bs/[^"]+\.pdf)"', page or "", re.I):
            name = os.path.splitext(href.rsplit("/", 1)[-1])[0].lower()
            m = re.match(r"(hf|sf)0*(\d+)", name)
            if m:
                pdfs[name] = (f"{m.group(1).upper()}{m.group(2)}", F.urllib.parse.urljoin(F.HOUSE, href))
    if not pdfs:
        print(f"mn {session}: House Research's lists couldn't be read", flush=True)
        return None
    if only is not None:
        pdfs = {k: v for k, v in pdfs.items() if v[0] in only}

    def one(item):
        bill, url = item
        try:
            raw = F.pdf_text(F.request(url, f"{session} House Research {bill}"))
        except F.Refused:
            return None
        if raw is None:
            return None
        body, _, when = C.hrd_text(raw)
        return [bill, when, body]

    from states import light_cache
    got = light_cache.read(scratch, f"mn-{session}-hrd", pdfs, one, label=f"mn {session} House Research")
    if got is None:
        return None
    # (Ligatures the PDFs lost, put back from the summaries' own words, as convert.py's summaries().)
    vocab = {w.lower() for _, _, t in got.values() for w in re.findall(r"[A-Za-z]+", t)}
    best = defaultdict(list)
    for bill, when, body in got.values():
        if body:
            best[bill].append((when, C.ligatures(body, vocab)))
    return {b: max(v)[1] for b, v in best.items()}

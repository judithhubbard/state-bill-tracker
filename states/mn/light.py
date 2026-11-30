"""Light history for MN (states/light.py, states/LIGHT.md): the 90th to 92nd Legislatures (2017-18 to 2021-22). The Revisor's API is one request a bill (about 8,000 a Legislature). From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/mn/light_bulk.json.

"What it does" (2026-11-29, `what()`): House Research's bill summaries, as the full sessions read them (fetch.py's
hrd_summaries(), convert.py's hrd_text()): its two lists for the Legislature (www.house.mn.gov/hrd/billsum.aspx?ls=91
&filter=AllHF and AllSF; robots.txt bars only /Fiscal2/) and each summary's PDF (/hrd/bs/91/hf0001.pdf), a second apart:
about 1,700-2,000 a Legislature (1,674 House files listed for the 91st), so about 35-40 minutes. The Senate's own summaries
(www.mnsenate.gov/api/billsummary/year/bill/<year>) list almost nothing before 2023 (15 for 2019, all of a special
session), so they're left out.
    python3 states/light.py --what mn 2017 2019 2021"""
import os, re, sys
from collections import defaultdict
from states import openstates_records as O

SOURCE = O.SOURCE
SESSIONS = [2017, 2019, 2021]


def fetch(session, data):
    return O.fetch("mn", session, data)


def records(session, data, P):
    return O.records("mn", session, data, P)


def what(session, scratch, only=None):
    """{bill ("HF10"): House Research's newest summary of it} for the Legislature that began in `session` (`only`: a
    set of bills, for a sample)."""
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads a state filter from the command line when loaded)
    try:
        from states.mn import fetch as F, convert as C
    finally:
        sys.argv = saved
    if not F.PDFTOTEXT:
        print("mn: pdftotext isn't installed; no summaries read", flush=True)
        return {}
    ls = (session - 1837) // 2  # 2019 -> the 91st Legislature
    pdfs = {}
    for which in ("AllHF", "AllSF"):
        page = F.text_of(F.request(f"{F.HOUSE}/hrd/billsum.aspx?ls={ls}&filter={which}", f"{session} House Research {which}"))
        for href in re.findall(r'href="([^"]*/hrd/bs/[^"]+\.pdf)"', page or "", re.I):
            name = os.path.splitext(href.rsplit("/", 1)[-1])[0].lower()
            m = re.match(r"(hf|sf)0*(\d+)", name)
            if m:
                pdfs[name] = (f"{m.group(1).upper()}{m.group(2)}", F.urllib.parse.urljoin(F.HOUSE, href))
    if only is not None:
        pdfs = {k: v for k, v in pdfs.items() if v[0] in only}
    print(f"mn {session}: {len(pdfs)} House Research summaries listed", flush=True)
    raws = {}
    for k, (name, (bill, url)) in enumerate(sorted(pdfs.items())):
        try:
            t = F.pdf_text(F.request(url, f"{session} House Research {name}"))
        except F.Refused as e:
            print(f"mn {session}: stopped ({e})", flush=True)
            break
        if t:
            raws[name] = (bill, t)
        if k % 250 == 249:
            print(f"mn {session}: {k + 1} of {len(pdfs)} read", flush=True)
    # (Ligatures the PDFs lost, put back from the summaries' own words, as convert.py's summaries().)
    vocab = {w.lower() for _, t in raws.values() for w in re.findall(r"[A-Za-z]+", t)}
    best = defaultdict(list)
    for name, (bill, raw) in raws.items():
        body, _, when = C.hrd_text(raw)
        body = C.ligatures(body, vocab)
        if body:
            best[bill].append((when, body))
    return {b: max(v)[1] for b, v in best.items()}

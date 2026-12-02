"""Virginia's light history (states/light.py, states/LIGHT.md): the 2015 to 2022 sessions. 2017-2021 from Open States'
bulk session files (states/openstates_records.py; public domain), named by the owner in states/va/light_bulk.json;
2015, 2016 and 2022 from LegiScan's datasets (states/legiscan_records.py, CC BY 4.0; 2026-11-30): Open States lists no
2015 or 2016 regular session for Virginia, and the legacy LIS's 2022 CSVs (legacylis.virginia.gov/SiteInformation/csv/
221/, the same files and converter as 2023's first copy: fetch.py's one()) hold only part of the session (BILLS.CSV: 363
rows of about 2,800 bills; the file written from them had 49 bills). The legacy site has no older years (2015-2021
answer 404, checked 2026-11-25). OFFICIAL names the sessions read from the legacy LIS (none now)."""
import importlib, sys

from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = "Open States bulk session files (open.pluralpolicy.com/data/session-json/, public domain)"
SESSIONS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]
LEGISCAN = {2015, 2016, 2018, 2019, 2022}
OFFICIAL = set()


def source(session):
    if session in LEGISCAN:
        return LR.SOURCE
    return "the legacy LIS's CSVs" if session in OFFICIAL else SOURCE


def _fetch_module():
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its first year from the command line when loaded)
    try:
        return importlib.import_module("states.va.fetch")
    finally:
        sys.argv = saved


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("va", session, data)
    if session not in OFFICIAL:
        return O.fetch("va", session, data)
    F = _fetch_module()
    real = F.P.DATA
    F.P.DATA = data
    try:
        F.one(session)
    finally:
        F.P.DATA = real
    import os
    return os.path.exists(os.path.join(data, f"{session}1", "BILLS.CSV"))


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("va", session, data, P)
    if session not in OFFICIAL:
        return O.records("va", session, data, P)
    C = importlib.import_module("states.va.convert")
    recs = C.load_session(session)[0]
    return recs, (C.parties(session, recs) if hasattr(C, "parties") else {})


# ---- Bills the sources leave at the governor's desk (2026-11-30, states/light_settle.py): 2017's 63 laws "Enacted,
# Chapter N" (the governor's amendments accepted: Open States classifies no governor's action on that line), 2021's 8
# whose Open States history stops at the deadline line (February 11), 2022's SB 591 (LegiScan). The legacy LIS still
# answers each bill's page for these sessions (legacylis.virginia.gov/cgi-bin/legp604.exe?211+sum+HB1927; robots.txt
# allows all; a request a second): "Approved by Governor-Chapter 7 (effective 7/1/21)", "Enacted, Chapter 246",
# "Vetoed by Governor".
def _lis_outcome(page):
    import html, re
    lines = []
    for m in re.finditer(r"(\d\d)/(\d\d)/(\d\d)\s*(?:&nbsp;|\s)*([A-Za-z]+):\s*(.*?)(?=<br|</|\n)", page):
        text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", m.group(5))).split())
        lines.append((f"20{m.group(3)}-{m.group(1)}-{m.group(2)}", m.group(4), text))
    out = None
    for day, who, a in lines:
        ch = re.search(r"\bChapter (\d+)\b", a)
        if re.search(r"^(?:Approved by Governor|Enacted, Chapter|Became law without)", a, re.I):
            out = {"stage": 5, "day": day, "why": a, **({"chapter": int(ch.group(1))} if ch else {})}
        elif re.search(r"^Vetoed by Governor\b", a, re.I) and not (out and out["stage"] == 5):
            out = {"stage": 6, "day": day, "why": a}
        elif re.search(r"veto (?:overridden|override)\b", a, re.I) and not re.search(r"fail|reject", a, re.I) and out and out["stage"] == 6:
            out = {"stage": 5, "day": day, "why": a, **({"chapter": int(ch.group(1))} if ch else {})}
    if out is None and any(re.search(r"^Governor's (?:recommendation|substitute)", a, re.I) for _, _, a in lines):
        # (The governor returned it with amendments and it was never sent again: SB 591 of 2022, rereferred and "Left in
        # Rehabilitation and Social Services". It died after both houses passed it.)
        out = {"stage": 3, "passedS": True, "passedA": True, "why": lines[-1][2]}
    return out, lines


def settle(session, recs, data):
    from states import light_settle as LS
    wait = LS.waiting(recs)
    if not wait:
        return
    known = LS.load("va", session)
    known["source"] = "the legacy LIS's bill pages (legacylis.virginia.gov/cgi-bin/legp604.exe?<yy>1+sum+<bill>)"
    code = f"{session % 100:02d}1"
    for r in wait:
        b = r["nums"][0]
        if b in known["bills"]:
            continue
        page = LS.get(f"https://legacylis.virginia.gov/cgi-bin/legp604.exe?{code}+sum+{b}", pause=1)
        if not page or "does not exist" in page:
            print(f"va {session}: {b}: no LIS page", flush=True)
            continue
        out, lines = _lis_outcome(page)
        known["bills"][b] = out or {"stage": 4, "why": "LIS: no governor's action; last line " + (lines[-1][2] if lines else "")}
    LS.save("va", session, known)
    LS.report("va", session, recs, LS.apply("va", session, recs, known))


def what(session, scratch):
    """"What it does" for the Open States years' bills with no abstract (2017: 937 of 1,951): LegiScan's description, the
    LIS summary (states/legiscan_records.py's whats(); one getDataset, on GitHub; 2026-12-02). The LegiScan years have
    it as their summary already and ask for nothing."""
    return LR.whats("va", session, scratch, LEGISCAN)

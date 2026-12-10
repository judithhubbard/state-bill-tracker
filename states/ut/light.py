"""Light history for UT (states/light.py, states/LIGHT.md): the 2017 to 2022 General Sessions. The Legislature's API keys only recent sessions, and its floor roll calls are barred since 2026-11-23. From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ut/light_bulk.json.

"What it does" (2026-11-29, `what()`): the General Description and Highlighted Provisions the Office of Legislative
Research and General Counsel writes into each bill, as the full sessions show them (convert.py's what_it_does()), from
the Legislature's developer API (glen.le.utah.gov, the UTAH_API_TOKEN key fetch.py uses): it serves the 2017-2022 General
Sessions' bill lists and bills in the older layout ("generalprovisions", "hilightedprovisions"; 2015 and 2016 answer
"Invalid request"). One request a bill, a second apart (fetch.py's pace): about 700-800 a session, 15-30 minutes
(allow up to 3 hours on GitHub; each kept as it's read, states/light_cache.py, so a run that stops resumes). Never
le.utah.gov's own pages (Crawl-delay 10).
    python3 states/light.py --what ut 2017 2018 2019 2020 2021 2022"""
import json, re, sys
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015, 2016}
SESSIONS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("ut", session, data)
    return O.fetch("ut", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ut", session, data, P)
    return O.records("ut", session, data, P)


def light_num(num):
    """The API's "HB0109" as the light records write it (Open States'): "H.B.109"; "SJR0004" -> "S.J.R.4"."""
    m = re.fullmatch(r"([A-Z]+)0*(\d+)", num or "")
    return f"{'.'.join(m.group(1))}.{m.group(2)}" if m else num


def what(session, scratch, only=None):
    """{bill ("H.B.109"): its General Description and Highlighted Provisions} for the year's General Session (`only`: a
    set of the API's numbers, for a sample)."""
    # (LegiScan's 2015-16 too, 2026-12-01, where the API has the session: 2016GS, not 2015GS.)
    from states.ut import fetch as F, convert as C
    if not F.token():
        print("ut: no UTAH_API_TOKEN; nothing read", flush=True)
        return None
    sid = f"{session}GS"
    listing = F.api(f"bills/{sid}/billlist")
    if isinstance(listing, dict):
        listing = listing.get("bills")
    if not isinstance(listing, list):
        print(f"ut {session}: no bill list", flush=True)
        return {} if session in LEGISCAN else None
    # Bills and joint resolutions (the light records' kinds), not other resolutions.
    nums = [b["number"] for b in listing if re.fullmatch(r"(HB|SB|HJR|SJR)\d+", b.get("number") or "")]
    if only is not None:
        nums = [n for n in nums if n in only]

    def one(num):
        try:
            b = F.api(f"bills/{sid}/{num}")
        except F.Refused:
            return None
        return C.what_it_does(b) if isinstance(b, dict) else None

    from states import light_cache
    got = light_cache.read(scratch, f"ut-{session}-bills", {n: n for n in nums}, one, label=f"ut {session} bills")
    if got is None:
        return None
    # (Both ways of writing a number: Open States' 2017-20 files "H.B.109", its 2021-22 files "HB109", 2026-12-01;
    # 2021 and 2022 had matched none.)
    out = {}
    for n, t in got.items():
        if t:
            out[light_num(n)] = t
            out[re.sub(r"^([A-Z]+)0*", r"\1", n)] = t
    return out


# Special sessions (2026-12-10): the Legislature's developer API has them from 2017 ("2018S3": a Legislature's are numbered
# through its two years), one request a bill; the older layout's bills take their status page too (le.utah.gov, ten
# seconds apart: fetch.py's status_pages()). Nothing for 2016 (the API answers "Invalid request").
SPECIALS = [2017, 2018, 2019, 2020, 2021, 2022]
SPECIALS_SOURCE = "glen.le.utah.gov developer API and le.utah.gov bill status pages (Utah Legislature)"


_SPONSORS = {}  # legislator id -> name, as the light files have it


def specials(session, data):
    import os
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.ut import fetch as F
    finally:
        sys.argv = saved
    if not F.token():
        print("ut: no UTAH_API_TOKEN; nothing read", flush=True)
        return None
    F.DATA = data
    out = []
    for n in range(1, 10):
        code = f"{session}S{n}"
        listing = F.special_list(code)
        if listing is None:
            print(f"{code}: not answering", flush=True)
            return None
        # (Bills and the resolutions proposing amendments, the kinds the light records hold.)
        listing = [b for b in listing if re.fullmatch(r"(HB|SB|HJR|SJR)\d+", b.get("number") or "")]
        if not listing:
            continue
        folder = os.path.join(data, code)
        os.makedirs(os.path.join(folder, "bills"), exist_ok=True)
        for b in listing:
            path = os.path.join(folder, "bills", f"{b['number']}.json")
            if not os.path.exists(path):
                bill = F.api(f"bills/{code}/{b['number']}")
                if not isinstance(bill, dict) or not (bill.get("billNumber") or bill.get("bill")):
                    print(f"{code} {b['number']}: not read", flush=True)
                    return None
                F.save(bill, path)
        if F.status_pages(code, listing):
            return None
        out.append(SP.Special(session, n, code))
    # (The status pages' wordings have no codes; the converter learns them from the later years' bills, which the scratch
    # folder doesn't hold: states/ut/light_codes.json is that map.)
    import importlib  # (afresh for each session: add_specials() drops the converter between them)
    C = importlib.import_module("states.ut.convert")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "light_codes.json")) as f:
        C._CODES.update(json.load(f))
    # (A bill names its sponsor by id, "WILSOBR"; the file's own records have the name, "Wilson, Brad R.".)
    from states import light as L
    files = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ut")
    for s in (session, session - 1, session + 1):
        for r in (L.read(files, s) or {}).get("bills") or []:
            for v in r.get("vers") or []:
                m = re.match(r"([^,]+), (\S+)(?: (\S).*)?$", v.get("sponsor") or "")
                if m and not r.get("xs"):
                    key = re.sub(r"[^A-Z]", "", m.group(1).upper())[:5] + m.group(2)[0].upper()
                    C._NAMES.setdefault(key + (m.group(3) or "")[:1].upper(), v["sponsor"])
                    _SPONSORS.setdefault(key + (m.group(3) or "")[:1].upper(), v["sponsor"])
    C._NAMES.setdefault("HUGHEGH", "Hughes, Gregory H.")  # (the Speaker, who sponsored little else)
    return out


def correct_special(sp, recs):
    """(A sponsor's id the file's names don't give whole: "HUGHEGH" is the file's "Hughes, Greg".)"""
    for r in recs:
        for v in r.get("vers") or []:
            who = v.get("sponsor") or ""
            if re.fullmatch(r"[A-Z]{3,8}", who):
                have = {n for k, n in _SPONSORS.items() if len(k) > 2 and (who.startswith(k) or who[:-1] == k[:-1] and len(k) > 6)}
                if len(have) == 1:
                    v["sponsor"] = have.pop()

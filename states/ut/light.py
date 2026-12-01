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
import re, sys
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

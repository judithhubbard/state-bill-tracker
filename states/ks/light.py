"""Light history for KS (states/light.py, states/LIGHT.md): 2017-18 to 2021-22. The Legislature's API holds only 2023-24 on; older years are HTML archives (a page a bill). From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ks/light_bulk.json."""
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
        return LR.fetch("ks", session, data)
    return O.fetch("ks", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ks", session, data, P)
    return O.records("ks", session, data, P)


# The 2016 special session (2026-12-10; school funding): its own copy of the Legislature's site ("li_2016s"), a page a
# bill, read with fetch.py's special_bill(). Its bill lists are empty, so each kind's numbers are asked in order up to the
# first that isn't there. (2013's is before 2015; 2020's and 2021's copies of the site answer 404.)
SPECIALS = [2015]
SPECIALS_SOURCE = "kslegislature.gov/li_2016s/ (Kansas Legislature)"


def specials(session, data):
    import importlib, os, sys
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.ks import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    base = "/li_2016s/b2015_16/measures"
    folder = os.path.join(data, f"{session}-s1")
    os.makedirs(os.path.join(folder, "notes"), exist_ok=True)
    bills, votes = [], {}
    for kind, n in (("SB", 1), ("HB", 2001), ("SCR", 1601), ("HCR", 5001)):
        while True:
            key = f"{kind}{n}"
            page = F.request(f"{F.SPECIAL_SITE}{base}/{key.lower()}/", f"2016 special {key}", kind="text")
            if page is None:
                if F.CODE[0] != 404:
                    return None
                break
            bills.append(F.special_bill(page, key, base, votes))
            F.special_note(page, key, base, folder)
            n += 1
    if not bills:
        return None
    F.save({"read": F.TODAY.isoformat(), "bills": bills}, os.path.join(folder, "bill_status.json"))
    F.save({"votes": votes}, os.path.join(folder, "votes.json"))
    F.save({"year": 2016, "path": "li_2016s", "done": True}, os.path.join(folder, "special.json"))
    return importlib.import_module("states.ks.convert").specials(session)

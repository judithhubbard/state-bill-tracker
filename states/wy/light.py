"""Wyoming's light history (states/light.py, states/LIGHT.md): the sessions before the shared window, read with fetch.py's
own functions (the year's bill list, each bill in full, the members and committees) into a scratch folder, one request at
a time, a second apart. Veto letters, agendas and contacts are left out."""
import os, re, sys
from states import window as W

SOURCE = "lsoservice.wyoleg.gov /api/BillInformation (LSO)"
# One session a year (general in odd years, budget in even), 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its year from the command line when loaded)
    try:
        from states.wy import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.MARKER = data, os.path.join(data, "incomplete")
    folder = os.path.join(data, str(session))
    os.makedirs(folder, exist_ok=True)
    F.members(session, folder, False)
    F.committees(session, folder, False)
    n = F.bills(session, folder, False)
    return bool(n) and os.path.isdir(os.path.join(folder, "bills"))


# Special sessions (2026-12-10): 2020's and 2021's bills are in the year's own list, numbered from 1001 ("HB1001").
SPECIALS = [2020, 2021]


def specials(session, data):
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.wy import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.MARKER = data, os.path.join(data, "incomplete")
    F.INCOMPLETE.clear()
    folder = os.path.join(data, str(session))
    os.makedirs(folder, exist_ok=True)
    F.members(session, folder, False)
    F.committees(session, folder, False)
    real = F.get

    def only(url, *a, **k):
        # (A special session's bill answers only with its session named: ".../2020/HB1001?specialSessionValue=1".)
        got = real(url + "?specialSessionValue=1" if re.search(r"/[HS]\w1\d{3}$", url) else url, *a, **k)
        return [x for x in got if int(x["bill"][2:]) >= 1000] if isinstance(got, list) and url.endswith(f"/BillInformation/{session}") else got
    F.get = only
    try:
        F.bills(session, folder, False)
    finally:
        F.get = real
    return None if F.INCOMPLETE else [SP.Special(session, 1, f"{session} Special")]


def correct_special(sp, recs):
    for r in recs:
        for v in r["vers"]:
            v["link"] = f"https://wyoleg.gov/Legislation/{int(sp)}/{v['p']}?specialSessionValue=1"
            # (2020's SF 1003 gives the bill's whole record as its sponsor: "Management Council AN ACT relating to ...".)
            v["sponsor"] = (v.get("sponsor") or "").split(" AN ACT ")[0]

"""Connecticut's light history (states/light.py, states/LIGHT.md): the yearly sessions before the window's first (2022),
from the FTP archive's flat files with fetch.py's own flat_year() (bill_info, bill_history, introducer, subject and the
legislator spreadsheet: five files, a few MB) and texts() (the statements of purpose, the converter's summaries). The
old years have no comm_ref, committee or actions files, as for 2023. Journals (floor votes) and veto messages are left
out. A minute a session."""
import os, sys, time

SOURCE = "ftp.cga.ct.gov/pub/data/archive flat files (Connecticut General Assembly)"
# One session a year (long in odd years, short in even), 2015 up to the first year the site keeps (2022).
SESSIONS = list(range(2015, 2022))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its first year from the command line when loaded)
    try:
        from states.ct import fetch as F
        from states.ct import profile as P
    finally:
        sys.argv = saved
    # flat_year() and texts() write under P.DATA: the scratch folder (states/light.py puts the real one back after).
    P.DATA = data
    folder = os.path.join(data, str(session))
    os.makedirs(folder, exist_ok=True)
    # The FTP server often times out from GitHub's runners (2026-11-24: the archive's listing failed for 2016-2018, and
    # 2015 and 2019-2021 each lost a file or two, so nothing was written). The files are named by year, so the listing
    # isn't needed: flat_year() asks for each file, and only the missing ones again, a few rounds a minute apart.
    marker = os.path.join(data, f"incomplete_{session}")
    for attempt in range(5):
        if attempt:
            time.sleep(60)
        F.flat_year(session, folder)
        if not os.path.exists(marker):
            break
    missing = open(marker).read().split() if os.path.exists(marker) else []
    if missing and all(m.endswith(":LegislatorData") for m in missing):
        # (The legislator spreadsheet only gives sponsors' parties: without it the session is written with none.)
        print(f"ct {session}: no legislator spreadsheet after 5 tries; written without sponsors' parties", flush=True)
        os.remove(marker)
    elif missing:
        print(f"ct {session}: still missing {' '.join(missing)} after 5 tries", flush=True)
        return False
    F.texts()
    return True


def what(session, data):
    """{bill number: statement of purpose} from the session's bill_info flat file alone (one file): for
    `python3 states/light.py --what ct`, which adds "What it does" to the files written before 2026-11-29 without reading
    the session again. (A new run gets the same text through texts() above.)"""
    import csv, io
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.ct import fetch as F
    finally:
        sys.argv = saved
    raw = None
    for attempt in range(5):
        if attempt:
            time.sleep(60)
        raw = F.curl(f"{F.FTP}/archive/{session}bill_info.csv")
        if raw and len(raw) > 100:
            break
    if not raw or len(raw) <= 100:
        return {}
    try:
        body = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        body = raw.decode("cp1252", "replace")
    out = {}
    for r in csv.DictReader(io.StringIO(body)):
        r = {(k or "").strip(): (v or "").strip() for k, v in r.items()}
        num, purp = r.get("bill_num", ""), r.get("stmt_purp", "")
        if num[:2] in ("HB", "SB") and num[2:].isdigit() and purp:
            out[num[:2] + str(int(num[2:]))] = purp
    return out


# SB 105 and SB 206 of 2018, which the flat files leave at the governor's desk: the governor's own Bill Notifications say
# signed (Special Act 18-1) and left unsigned (Public Act 18-43, law without signature); read by hand into
# states/ct/light_outcomes_2018.json (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("ct")

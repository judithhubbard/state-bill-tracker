"""Virginia: the Legislative Information System's own BILLS.CSV (lis.blob.core.windows.net/lisfiles/<year>1/, the file
the download reads every run; about 1.3 MB), read once a check and kept in memory: each bill's last House, Senate,
conference and governor actions with their days, and its Passed / Approved / Vetoed flags. There's no per-bill file:
the legacy LIS's bill pages stop at 2023, and the LIS API needs a key for personal use (states/va/NOTES.md). One
request a day for the whole sample. The stage comes from the flags (stages decided from the history disagree with them
only in the cases states/va/NOTES.md lists: both flags set, or neither, in a finished session)."""
import csv, io, re, threading

PACE = 1.0
BASE = "https://lis.blob.core.windows.net/lisfiles/"
_CACHE, _LOCK = {}, threading.Lock()
ROUTINE = re.compile(r"^Continued from last session|(?:Floor|committee) offered$|^Bill text as passed|"
                     r"Printed as|^Fiscal Impact|^Impact statement|^Committee substitute printed|^Enrolled$|Signed by (?:Speaker|President)",
                     re.I)


def table(session, ctx):
    with _LOCK:
        if session not in _CACHE:
            text = ctx.get(f"{BASE}{session}1/BILLS.CSV", timeout=120)
            _CACHE[session] = {r["Bill_id"].strip().upper(): r for r in csv.DictReader(io.StringIO(text))}
        return _CACHE[session]


def official(session, num, ctx):
    rows = table(session, ctx)
    r = rows.get(num)
    if r is None:
        return None
    lines = []
    for act, day in (("Last_house_action", "Last_house_action_date"), ("Last_senate_action", "Last_senate_action_date"),
                     ("Last_conference_action", "Last_conference_action_date"),
                     ("Last_governor_action", "Last_governor_action_date")):
        if (r.get(act) or "").strip() and (r.get(day) or "").strip():
            lines.append([r[day], r[act].strip()])
    y = lambda k: (r.get(k) or "").strip() == "Y"
    if y("Approved") and not y("Vetoed"):
        stage = 5
    elif y("Vetoed") and not y("Approved"):
        stage = 6
    elif y("Approved") and y("Vetoed"):
        stage = None  # (the flags disagree: decided from the history, which this file doesn't have)
    elif y("Passed") and y("Failed"):
        stage = None  # (both set: SB 643 of 2026, "Different conference report agreed to by each chamber (failed)")
    elif y("Passed"):
        stage = 4 if any(re.search(r"communicated to Governor", w, re.I) for _, w in lines) else 3
    elif y("Passed_house") and y("Passed_senate"):
        stage = None  # (each house passed it, and Passed isn't set: in conference, or died there; the history decides)
    elif y("Passed_house") or y("Passed_senate"):
        stage = 2
    else:
        stage = 0
    return {"lines": lines, "stage": stage,
            "url": f"https://lis.virginia.gov/bill-details/{session}1/{num}"}

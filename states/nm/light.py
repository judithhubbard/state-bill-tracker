"""New Mexico's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window, from
www.nmlegis.gov with fetch.py's own functions: the session's legislation list (one page), each House and Senate bill and
joint resolution's page (about 1,000-1,700 a session), the session's database and members file (core_files()), and the
Legislative Finance Committee's fiscal impact reports (the converter's "What it does": one PDF a bill, read with
pdftotext). A second apart: about an hour a session. Floor-vote PDFs, committee reports and the governor's messages are
left out; so are the current members' and committees' pages."""
import os, sys
from states import window as W

SOURCE = "www.nmlegis.gov legislation pages and session folders (New Mexico Legislature)"
# One regular session a year (60 days in odd years, 30 in even), 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0], str(session)]  # (fetch.py reads ONLY, a single year, from the command line when loaded)
    try:
        from states.nm import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.ONLY = data, session
    F.MARKER, F.MEMBERS = os.path.join(data, "incomplete"), os.path.join(data, "members")
    F.COMMITTEES = os.path.join(data, "committees")
    F.EXTRAS = tuple(e for e in F.EXTRAS if e[0] == "firs")  # (only the fiscal impact reports: the summaries)
    found = F.sessions()
    if f"{session} Regular" not in found:
        print(f"nm {session}: not in the site's session list", flush=True)
        return False
    folder = os.path.join(data, str(session))
    os.makedirs(folder, exist_ok=True)
    state = F.load(os.path.join(folder, "state.json"), {})
    listing = F.read_list(session, folder, found, state)
    if not listing:
        return False
    F.bill_pages(session, folder, state, listing)
    F.core_files(session, folder, state)
    F.save(state, os.path.join(folder, "state.json"))
    F.extras(session, folder, state)
    F.save(state, os.path.join(folder, "state.json"))
    missing = [g for g in F.never_downloaded([session], found) if not g.startswith("members:")]
    if missing:
        print(f"nm {session}: not downloaded: {' '.join(missing)}", flush=True)
    return not any(":list" in g or ":bills" in g for g in missing)


# Bills the light files leave at the governor's desk (2015 HB 130, HB 379, SB 159 with no dated history; 2022 SB 38): each
# one's own page (Current Location, ActionText), by hand, into states/nm/light_outcomes_<session>.json
# (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("nm")


# Special sessions (2026-12-10): the list page's menu names them ("2022 3rd Special": the Legislature's own count, over
# its two years). Each one's list, bills and fiscal impact reports, and the year's members.
SPECIALS = [2015, 2016, 2017, 2020, 2021, 2022]


def specials(session, data):
    import re
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0], str(session)]
    try:
        from states.nm import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.ONLY = data, session
    F.MARKER, F.MEMBERS = os.path.join(data, "incomplete"), os.path.join(data, "members")
    F.COMMITTEES = os.path.join(data, "committees")
    F.EXTRAS = tuple(e for e in F.EXTRAS if e[0] == "firs")
    found, out = F.sessions(), []
    reg = os.path.join(data, str(session))
    os.makedirs(reg, exist_ok=True)
    F.core_files(session, reg, {})  # (the year's members, for the sponsors)
    # (The list numbers them through the two-year Legislature, "2022 3rd Special", the bill pages by the year, "22s".)
    names = [n for n in found if re.fullmatch(rf"{session} (?:\d\w\w )?Special", n)]
    for k, name in enumerate(sorted(names, key=lambda n: found[n]), 1):
        sp, state = SP.Special(session, k, f"{session}S{k}"), {}
        folder = os.path.join(data, f"{session}S{sp.k}")
        os.makedirs(folder, exist_ok=True)
        rows = F.read_list(SP.Special(session, k, name), folder, found, state)
        if not rows:
            return None
        F.bill_pages(sp, folder, state, rows)
        F.extras(sp, folder, state)
        F.save(state, os.path.join(folder, "state.json"))
        if any(not os.path.exists(os.path.join(folder, "bills", f"{k}.html")) and k not in (state.get("absent") or {}) for k in F.wanted(rows)):
            return None
        out.append(sp)
    return sorted(out, key=lambda s: s.k) if found else None

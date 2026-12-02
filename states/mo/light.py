"""Missouri's light history (states/light.py, states/LIGHT.md): the regular sessions before the shared window, with
fetch.py's own functions. The House side is the session's past-exports zip (documents.house.mo.gov/xml/<yy>1.zip, listed
on XMLPastExports.html back to 2013): every House bill's XML with both houses' actions, the members and the lists, two
requests at the House's 20-second Crawl-delay. The Senate side is senate.mo.gov: the year's bill list, then each Senate
bill's page and its actions (two requests a bill, about 1,000-1,400 a session, a second apart), and the year's
committees. Journals (member votes), the House's summary PDFs and the Senate's committee vote reports are left out, so
House bills have no summary. About 30-45 minutes a session. The current senators' list (members/senate.json) isn't read:
past senators' parties come from what the Senate's pages say."""
import os, sys
from states import window as W

SOURCE = "documents.house.mo.gov past exports (Missouri House) and senate.mo.gov bill pages (Missouri Senate)"
# One regular session a year, 2015 up to the window's first year.
SESSIONS = list(range(2015, W.first_year()))


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0], str(session)]  # (fetch.py reads ONLY, a single year, from the command line when loaded)
    try:
        from states.mo import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.MARKER, F.ONLY = data, os.path.join(data, "incomplete"), session
    zips = F.past_zips()
    if not (zips or {}).get(session):
        print(f"mo {session}: no House zip listed", flush=True)
        return False
    F.house_zip(session, zips)
    F.senate_year(session)
    # (Not "representatives": each sitting member's own page, read only for the live session; an old session's members come
    # with its House zip's MemberList.xml. Every 2015-2018 run stopped on it, 2026-11-24.)
    missing = [m for m in F.never_downloaded([session]) if m not in ("senators", f"{session}:representatives")]
    if missing == [f"{session}:senate-bills"]:
        # A Senate bill whose page or actions fail every time (2015's SB 631 and SB 796: HTTP 500, three tries a run) leaves
        # the session out for good: under 1% of the Senate's bills missing is accepted, and named.
        sb = F.folder(session, "senate")
        rows = F.load(F.folder(session, "senate", "list.json")) or []
        keys = [f"{r.get('billPrefix', '')}{r.get('billSuffix', '')}".upper() for r in rows]
        keys = [k for k in keys if F.SENATE_KIND.match(k)]
        gone = [k for k in keys if not (os.path.exists(os.path.join(sb, "bills", k + ".html"))
                                        and os.path.exists(os.path.join(sb, "actions", k + ".html")))]
        if keys and len(gone) <= 0.01 * len(keys):
            print(f"mo {session}: {len(gone)} of {len(keys)} Senate bills couldn't be read ({' '.join(gone)}); written without "
                  "their history", flush=True)
            missing = []
    if missing:
        print(f"mo {session}: not downloaded: {' '.join(missing)}", flush=True)
    return not missing


# Three laws convert.py reads as still on the governor's desk: 2015-17's abbreviated "Gov Took no Action, Sent to Sec of
# State/Article 3 Sec 31(H)" (HB 137 of 2015, HB 1194 of 2017: law without signature) and "Approved by the
# Lieutenant-Governor" (HB 612 of 2019, as acting governor): from the same House exports, by hand, into
# states/mo/light_outcomes_<session>.json (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("mo")


# "What it does" (2026-12-02, notes/older-summaries-survey.md): the Senate's bill summary, which each Senate bill's page
# above already carries (Senate bills only: the House's summary PDFs, at its 20-second delay, stay left out), beside the
# short description the records keep as their summary, as the full sessions show them. The files were written before
# states/light.py's add_what() kept the converter's texts_<session>.json, so --what downloads each session again with
# fetch() above (the same requests and pace) and takes only that text; outcomes stay as written.
WHAT_BESIDE = True


def what(session, scratch):
    from states import light as L
    return L.rerun_texts("mo", session, scratch)

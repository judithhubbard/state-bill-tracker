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


# Extraordinary sessions (2026-12-10): each has its own past-exports zip on the House side (173 is 2017's first) and its
# own Senate bill list ("session=E1"; 2017's are "S1" and "S2"), read without the journals. Every one the House's zips or
# the Senate's lists have: 2017 and 2020 two each, 2018, 2019, 2021 and 2022 one each, none in 2015-16. (2018's zip 183, the
# session of May to June the houses called themselves, holds no bills; the September one's is 184, "E1" in the Senate's.)
SPECIAL_CODES = {2017: [("173", "S1"), ("174", "S2")], 2018: [("184", "E1")], 2019: [("193", "E1")],
                 2020: [("203", "E1"), ("204", "E2")], 2021: [("213", "E1")], 2022: [("223", "E1")]}
SPECIALS = sorted(SPECIAL_CODES)


def specials(session, data):
    import importlib
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0], str(session)]
    try:
        from states.mo import fetch as F
    finally:
        sys.argv = saved
    F.DATA, F.MARKER, F.ONLY = data, os.path.join(data, "incomplete"), session
    for k, (code, senate) in enumerate(SPECIAL_CODES[session], 1):
        sp = SP.Special(session, k, code)
        os.makedirs(F.folder(sp, "state"), exist_ok=True)
        st = F.load_state(sp, "house")
        if not st.get("finished"):
            if not F.take_zip(sp, f"{F.HOUSE}/xml/{code}.zip", st):
                return None
            F.save_state(sp, "house", st)
        real_request, real_list = F.request, F.senate_list

        def senate_list(year):
            F.request = lambda url, *a, **kw: real_request(url.replace(f"&session=E{year.k}", f"&session={senate}"), *a, **kw)
            try:
                rows = real_list(year)
            finally:
                F.request = real_request
            for r in rows or []:
                r["session"] = f"E{year.k}"  # (as the converter looks for)
            if rows:
                F.save(rows, F.folder(year, "senate", "list.json"))
            return rows
        F.senate_list = senate_list
        try:
            F.senate_year(sp)
        finally:
            F.senate_list = real_list
        rows = F.load(F.folder(sp, "senate", "list.json")) or []
        sb = F.folder(sp, "senate")
        keys = [f"{r.get('billPrefix', '')}{r.get('billSuffix', '')}".upper() for r in rows]
        gone = [x for x in keys if F.SENATE_KIND.match(x) and not (os.path.exists(os.path.join(sb, "bills", x + ".html"))
                                                                  and os.path.exists(os.path.join(sb, "actions", x + ".html")))]
        listed = [(r.get("BillType", "") + r.get("BillNumber", "")).upper()
                  for r in F.xml_rows(F.read_text(F.folder(sp, "house", "BillList.xml")), "BillXML")]
        gone += [x for x in listed if F.HOUSE_KIND.match(x) and not os.path.exists(F.folder(sp, "house", "bills", x + ".xml"))]
        if gone or not (rows and listed):
            print(f"mo {session} {code}: {len(rows)} Senate and {len(listed)} House bills listed; not read: {' '.join(gone)}",
                  flush=True)
            return None
    return importlib.import_module("states.mo.convert").specials(session)


def correct_special(sp, recs):
    """The House site files September 2018's session as "S2" (May's, with no bills passed, is "S1"), and its two bills'
    last vote, the Senate's, is a line that names no house ("Truly Agreed To and Finally Passed", September 14)."""
    if int(sp) != 2018:
        return
    for r in recs:
        for v in r["vers"]:
            v["link"] = (v.get("link") or "").replace("&code=S1", "&code=S2")
        if r["stage"] == 5 and not r["keyDates"][1]:
            r["keyDates"][1] = "2018-09-14"

"""Light history for AR (states/light.py, states/LIGHT.md): the 2019 to 2022 regular and fiscal sessions (Open States has no 2017 regular session). Whether the Bureau of Legislative Research's files reach back is unverified. From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/ar/light_bulk.json."""
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015, 2016, 2017, 2018}
SESSIONS = [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("ar", session, data)
    return O.fetch("ar", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("ar", session, data, P)
    return O.records("ar", session, data, P)


# ---- Bills the sources leave at the governor's desk (2026-11-30, states/light_settle.py): 15 in 2015-21. Each bill's own
# page on arkleg.state.ar.us (/Bills/Detail?id=SB257&ddBienniumSession=2021%2F2021R; robots.txt allows all but ChatGPT's
# agents; a request a second) gives its history and act number; where the page's act number is blank (as for SB 58 of
# 2021, Act 7), the session's Acts list (/Acts/SearchByRange, 20 acts a page, each with its bill), read until the bills
# are found; vetoes from the Department of Finance and Administration's veto book linked from every bill page
# (/Bills/VetoBook.pdf: "Vetoes as utilized by Arkansas' governors", every veto since 1973). A bill recalled from the
# governor ("Returned from the Governor as requested", HB 1390 of 2021) or that never passed the second house (SB 730 of
# 2021, ruled not germane) takes the stage its own history gives.
SITE = "https://arkleg.state.ar.us"


def _code(session):
    return f"{session}%2F{session}R" if session % 2 else f"{session - 1}%2F{session}F"


def _cells(block):
    import html, re
    return [" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split())
            for c in re.findall(r'role="gridcell"[^>]*>(.*?)</div>\s*(?=<div class="col|</div>)', block, re.S)]


def _page(page):
    """(act number or None, act day, [(chamber, day, action)] oldest first) from a bill page."""
    import re
    act = re.search(r'Act Number:\s*</div>\s*<div[^>]*>\s*<a aria-label="Act(\d+)\.PDF"', page) or \
        re.search(r"is now Act (\d+)\b", page)
    d = re.search(r"Act Date:\s*(?:<[^>]+>\s*)*(\d+)/(\d+)/(\d{4})", page)
    when = f"{d.group(3)}-{int(d.group(1)):02d}-{int(d.group(2)):02d}" if d else ""
    lines = []
    start = page.find("Bill Status History")
    for block in re.split(r'role="row"', page[start:])[1:]:
        c = _cells(block)
        m = re.match(r"(\d+)/(\d+)/(\d{4})", c[1]) if len(c) >= 3 else None
        if m:
            lines.append((c[0], f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}", c[2]))
    return (int(act.group(1)) if act else None), when, lines[::-1]


def _vetoes(text):
    """{(session year, bill)} from the veto book's table of contents ("2021 – Ninety- Third General Assembly ... SB298 –")."""
    import re
    out, year = set(), None
    for line in text.splitlines():
        m = re.match(r"\s*(\d{4}) – .*General Assembly", line)
        if m:
            year = int(m.group(1))
            continue
        m = re.match(r"\s*([HS]B)\s?(\d+) – ", line)
        if m and year:
            out.add((year, f"{m.group(1)}{m.group(2)}"))
    return out


def settle(session, recs, data):
    import re, shutil, subprocess, tempfile
    from states import light_settle as LS
    wait = LS.waiting(recs)
    if not wait:
        return
    known = LS.load("ar", session)
    known["source"] = "arkleg.state.ar.us: each bill's page, the session's Acts list and the governor's veto book"
    code = _code(session)
    todo = [r["nums"][0] for r in wait if r["nums"][0] not in known["bills"]]
    if not todo:
        return LS.report("ar", session, recs, LS.apply("ar", session, recs, known))
    vetoes = set()
    if shutil.which("pdftotext"):
        body = LS.get(f"{SITE}/Home/FTPDocument?path=%2FBills%2FVetoBook.pdf&ddBienniumSession={code}", binary=True)
        if body:
            with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
                f.write(body)
                f.flush()
                vetoes = _vetoes(subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True).stdout.decode("utf-8", "replace"))
    sent = []
    for b in todo:
        page = LS.get(f"{SITE}/Bills/Detail?id={b}&ddBienniumSession={code}")
        if not page:
            print(f"ar {session}: {b}: page unreadable", flush=True)
            continue
        act, when, lines = _page(page)
        day = lambda rx: next((d for _, d, a in reversed(lines) if re.search(rx, a, re.I)), "")
        if act:
            known["bills"][b] = {"stage": 5, "chapter": act, "day": when, "why": f"Act {act}"}
            continue
        # (HB 1581 of 2017: "Returned from the Governor having been vetoed", then a failed override; the veto book's table
        # of contents lists only SB 446 that year.)
        vetoed = day(r"Returned from the Governor.{0,12} having been vetoed")
        if (session, b) in vetoes or vetoed:
            known["bills"][b] = {"stage": 6, "day": vetoed, "why": "the bill page: having been vetoed" if vetoed else "the veto book"}
            continue
        delivered = [i for i, (_, _, a) in enumerate(lines) if re.search(r"(?:delivered|transmitted) to the Governor", a, re.I)]
        # ("Returned from the Governor as requested", 2021; "Return from Governor's office as requested", 2017's HB 2065.)
        recalled = [i for i, (_, _, a) in enumerate(lines) if re.search(r"Return(?:ed)? from (?:the )?Governor.{0,10} as requested", a, re.I)]
        if delivered and not (recalled and recalled[-1] > delivered[-1]):
            sent.append(b)
            continue
        passed = {h: any(c == h and re.search(r"\bthird time and passed\b", a, re.I) for c, _, a in lines) for h in ("Senate", "House")}
        if recalled:
            who = next((c for c, _, a in reversed(lines) if re.search(r"Request to return from (?:the )?Governor", a, re.I)),
                       "House" if b.startswith("H") else "Senate")
            if who in passed:
                passed[who] = False
        if all(passed.values()):
            # (Past each house but never sent, or sent back: the second house's version was never agreed to. Its own house
            # passed it.)
            passed = {"House": b.startswith("H"), "Senate": b.startswith("S")}
        known["bills"][b] = {"stage": 2 if any(passed.values()) else 1, "passedS": passed["Senate"], "passedA": passed["House"],
                             "why": lines[-1][2] if lines else ""}
    if sent:
        # The session's Acts list, page by page, until every bill sent is found.
        want, start, seen = set(sent), 0, set()
        while want and start < 3000:
            page = LS.get(f"{SITE}/Acts/SearchByRange?startAct=1&endAct=3000&start={start}&ddBienniumSession={code}")
            if not page:
                break
            rows = re.findall(r'aria-label="Bill Number (\w+)".*?aria-label="Act(\d+)\.PDF"', page, re.S)
            # (Past the last act the list shows its last page again.)
            if not rows or set(rows) <= seen:
                break
            seen |= set(rows)
            for b, act in rows:
                if b in want:
                    known["bills"][b] = {"stage": 5, "chapter": int(act), "day": "", "why": f"Act {act} (the Acts list)"}
                    want.discard(b)
            start += 20
        for b in want:
            print(f"ar {session}: {b}: delivered to the governor, in no Acts list or veto book", flush=True)
    LS.save("ar", session, known)
    LS.report("ar", session, recs, LS.apply("ar", session, recs, known))


# Special ("extraordinary") sessions (2026-12-10): the site's session list names each ("2015/2016S2"; the number counts the
# General Assembly's, so 2016's first is S2), and its bills' pages are read with fetch.py's site_session(), as 2024S2's are.
# Sponsors are the pages' "J. Dismang", without parties. None in 2019.
SPECIALS = [2015, 2016, 2017, 2018, 2020, 2021, 2022]
SPECIALS_SOURCE = "arkleg.state.ar.us bill pages (Arkansas General Assembly)"


def specials(session, data):
    import os, sys
    from states import special as SP
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.ar import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    first = session - (session + 1) % 2
    codes = [c for c in F.site_sessions(first) or [] if c.startswith(f"{session}S")]
    out = []
    for c in codes:
        F.site_session(first, c)
        if not (F.load(os.path.join(data, str(first), c, "state.json"), {}) or {}).get("finished"):
            return None
        out.append(SP.Special(session, int(c[-1]), c))
    return out or None

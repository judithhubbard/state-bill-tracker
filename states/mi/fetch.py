#!/usr/bin/env python3
"""Download Michigan's bill and joint resolution status files from the Legislature's file server
(https://www.legislature.mi.gov/documents/<session>/status/<house|senate>/xml/; see the state-survey-2026-10-31
memory). Its Automated Data Collection Policy allows at most one request per second, so this waits a second between
requests. Then the House and Senate Fiscal Agencies' bill analyses ("What it does": `analyses()`, states/mi/texts.py),
which never hold the state off the site, then the House and Senate Journals (members' floor and committee votes:
states/mi/journals.py), which don't either. Joint resolutions ("2025-HJR-A.xml", lettered) are kept for the constitutional
amendments they propose; other resolutions are left out. A finished session's files are read once; the current
session's when the folder listing shows them newer.
Usage: python3 states/mi/fetch.py   (2023-2024 and 2025-2026)
"""
import glob, html, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from collections import Counter
from datetime import date, datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W

SITE = "https://www.legislature.mi.gov"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "mi"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
YEAR = date.today().year
CURRENT = YEAR if YEAR % 2 else YEAR - 1


# The run's own time limit (FETCH_MINUTES, set by the workflow): stop a few minutes early, with everything read so far
# saved and a summary printed, rather than be cut off silently mid-request.
START = time.time()
BUDGET = max(0.0, float(os.environ.get("FETCH_MINUTES") or 0) - 5) * 60
FAILS = Counter()  # why requests failed, for the summary


def out_of_time():
    return BUDGET and time.time() - START > BUDGET


def get(url):
    for attempt in range(3):
        if out_of_time():
            return None
        time.sleep(1)  # the Legislature's limit: one request a second
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:
            FAILS[f"HTTP {e.code}" if hasattr(e, "code") else type(e).__name__] += 1
            time.sleep(10 * (attempt + 1))
    return None


def clock(t):
    """"01:30 PM" -> "13:30:00"; no time -> "00:00:00"."""
    m = re.search(r"\b(\d{1,2}):(\d\d) ?([AP])M\b", t or "", re.I)
    return f"{int(m.group(1)) % 12 + (12 if m.group(3).upper() == 'P' else 0):02d}:{m.group(2)}:00" if m else "00:00:00"


def agenda_bills(page, session):
    """A meeting page's agenda -> its bills ("HB4001", "SB12"): the bill links (/Search/ExecuteSearch?docTypes=House
    Bill&sessions=2025-2026&number=5317) and bills named in the text ("HB 5317", "Senate Bill 878")."""
    m = re.search(r'(?s)<div class="formLeft">Agenda</div>\s*<div class="formRight">(.*?)</div>', page)
    if not m:
        return []
    part, out = m.group(1), []
    for kind, s, num in re.findall(r'docTypes=(House|Senate)(?:%20|\+| )Bill&(?:amp;)?sessions=([\d-]+)&(?:amp;)?number=(\d+)', part):
        if s == session:
            out.append(f"{kind[0]}B{int(num)}")
    words = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", part)))
    for kind, num in re.findall(r"\b(H|S|House|Senate)\.? ?B(?:\.|ill)? ?(?:No\.? ?)?0*(\d{1,4})\b", words):
        out.append(f"{kind[0]}B{int(num)}")
    # Joint resolutions, lettered ("HJR A", "H.J.R. AA", "House Joint Resolution B"; links ObjectName=2025-HJR-A or
    # docTypes=House Joint Resolution&...&number=A), kept as "HJRA" like the records (2026-12-24: left out before).
    for kind, let in re.findall(r'ObjectName=\d{4}-?(?:\d{4})?-?([HS])JR-([A-Z]{1,2})\b', part):
        out.append(f"{kind}JR{let}")
    for kind, s, let in re.findall(r'docTypes=(House|Senate)(?:%20|\+| )Joint(?:%20|\+| )Resolution&(?:amp;)?sessions=([\d-]+)&(?:amp;)?number=([A-Z]{1,2})\b', part):
        if s == session:
            out.append(f"{kind[0]}JR{let}")
    for kind, let in re.findall(r"\b(H|S|House|Senate)\.? ?J(?:\.|oint)? ?R(?:\.|esolution)? ?(?:No\.? ?)?([A-Z]{1,2})\b(?![a-z])", words):
        out.append(f"{kind[0]}JR{let}")
    return list(dict.fromkeys(out))


def agendas(start):
    """Bills on committee meetings from yesterday to three weeks ahead: the meeting list
    (https://www.legislature.mi.gov/Committees/Meetings: each chamber's meetings, canceled ones marked) and each listed
    meeting's page (its agenda) into data/mi/<session>/agendas.json: bill -> [["Senate Local Government",
    "2026-06-16T13:30:00"], ...]. If the list can't be read the last file stays; a meeting page that fails is left out."""
    session = f"{start}-{start + 1}"
    listing = get(f"{SITE}/Committees/Meetings")
    if not listing:
        print("agendas: no meeting list; kept the last file", flush=True)
        return
    listing = listing.decode("utf-8", "replace")
    today = date.today()
    first, last = date.fromordinal(today.toordinal() - 1).isoformat(), date.fromordinal(today.toordinal() + 21).isoformat()
    meets = []
    for house, part in re.findall(r"(?s)<h2>\s*(House|Senate) Committee Meetings\s*</h2>(.*?)(?=<h2>|</main>|$)", listing):
        for li in re.findall(r"(?s)<li>(.*?)</li>", part):
            m = re.search(r'href="/Committees/Meeting\?meetingID=(\d+)">([^<]+)</a>', li)
            d = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b(?:\s+(\d{1,2}:\d\d ?[AP]M))?", re.sub(r"<[^>]+>", " ", li))
            if not m or not d or re.search(r'class="struck"|\bcancel', li, re.I):
                continue
            day = f"{d.group(3)}-{int(d.group(1)):02d}-{int(d.group(2)):02d}"
            if first <= day <= last:
                meets.append((m.group(1), f"{house} {html.unescape(m.group(2)).strip()}", f"{day}T{clock(d.group(4))}"))
    out, n = {}, 0
    for mid, name, when in meets:
        page = get(f"{SITE}/Committees/Meeting?meetingID={mid}")
        if not page:
            continue
        page = page.decode("utf-8", "replace")
        if re.search(r'class="[^"]*struck', page):
            continue
        bills = agenda_bills(page, session)
        n += bool(bills)
        for b in bills:
            if [name, when] not in out.setdefault(b, []):
                out[b].append([name, when])
    folder = os.path.join(DATA, session)
    os.makedirs(folder, exist_ok=True)
    json.dump(out, open(os.path.join(folder, "agendas.json.tmp"), "w"))
    os.replace(os.path.join(folder, "agendas.json.tmp"), os.path.join(folder, "agendas.json"))
    print(f"agendas: {len(out)} bills on {n} of {len(meets)} meetings", flush=True)


def begun(year):
    """Whether a session has convened (the second Wednesday of January of its first year)."""
    return date.today() >= date(year, 1, 1 + (2 - date(year, 1, 1).weekday()) % 7 + 7)


def main():
    """Each session's house and senate folders: files the listing shows as new or changed since the last run (by the
    listing's date and size, kept in data/mi/<session>/<house>/listing.json)."""
    only = int(sys.argv[1]) if len(sys.argv) > 1 else None
    incomplete = []
    marker = os.path.join(DATA, "incomplete")
    # A run cut off by its time limit leaves this, so a partial copy isn't published (cleared after a clean run).
    if not only and not os.path.exists(marker):
        os.makedirs(DATA, exist_ok=True)
        open(marker, "w").write("running\n")
    # The legislators first: a quick step, and the site's check needs them even when a run is cut off.
    sys.path.insert(0, os.path.normpath(os.path.join(DATA, "..", "..")))
    from states.mi import contacts
    from listing_dates import same
    try:
        contacts.main(CURRENT)
    except SystemExit as e:
        print(e)
    if not only or only == CURRENT:
        try:  # quick, and never holds the run
            agendas(CURRENT)
        except Exception as e:
            print(f"agendas: failed ({type(e).__name__}: {e})", flush=True)
        try:  # the House's video archive, once a day, and past meetings' bills (states/mi/videos.py); never holds the run
            from states.mi import videos
            videos.main(CURRENT)
        except Exception as e:
            print(f"videos: failed ({type(e).__name__}: {e})", flush=True)
    # The shared window's sessions (states/window.py: from 2023-24 until 2029), the current session first.
    for start in range(CURRENT, W.first_session() - 1, -2):
        if only and start != only:
            continue
        session = f"{start}-{start + 1}"
        for house in ("house", "senate"):
            folder = os.path.join(DATA, session, house)
            os.makedirs(folder, exist_ok=True)
            listing = (get(f"{SITE}/documents/{session}/status/{house}/xml/") or b"").decode("utf-8", "replace")
            entries = {m.group(3): f"{m.group(1)} {m.group(2)}" for m in
                       re.finditer(r"(\d+/\d+/\d{4}\s+\d+:\d+ [AP]M)\s+(\d+) <A HREF=\"[^\"]*/((?:\d{4})-(?:[HS]B-\d+|[HS]JR-[A-Z]+)\.xml)\"", listing)}
            if not entries:
                print(f"{session} {house}: no listing; kept the last copies")
                if not os.path.exists(os.path.join(folder, "listing.json")):  # only a folder never read holds the state off
                    incomplete.append(f"{session}:{house}")
                continue
            seen_path = os.path.join(folder, "listing.json")
            try:
                seen = json.load(open(seen_path))
            except (OSError, ValueError):
                seen = {}
            todo = [n for n, stamp in sorted(entries.items()) if not os.path.exists(os.path.join(folder, n)) or not same(seen.get(n), stamp)]
            got = 0
            for i, n in enumerate(todo):
                if i and i % 100 == 0:
                    print(f"{session} {house}: {i} of {len(todo)} tried, {got} read, {round((time.time() - START) / 60)} min"
                          + (f"; failures {dict(FAILS)}" if FAILS else ""), flush=True)
                    json.dump(seen, open(seen_path, "w"))
                if out_of_time():
                    break
                body = get(f"{SITE}/documents/{session}/status/{house}/xml/{n}")
                if body and body.lstrip(b"\xef\xbb\xbf \r\n\t").startswith(b"<"):  # some files start with a byte-order mark
                    open(os.path.join(folder, n), "wb").write(body)
                    seen[n] = entries[n]
                    got += 1
            json.dump(seen, open(seen_path, "w"))
            # A file whose refresh failed keeps its last copy; only files never downloaded make the copy incomplete.
            if any(not os.path.exists(os.path.join(folder, n)) for n in entries):
                incomplete.append(f"{session}:{house}")
            print(f"{session} {house}: {got} of {len(todo)} read ({len(entries)} listed)", flush=True)
    print(f"status files: {round((time.time() - START) / 60)} min" + ("; stopped at the time limit" if out_of_time() else "")
          + (f"; request failures {dict(FAILS)}" if FAILS else "; no request failures"), flush=True)
    # A session not yet begun (its folders not up, or only prefiled bills) never holds Michigan off the site.
    incomplete = [g for g in incomplete if begun(int(g[:4]))]
    # Nor one that has opened with no files listed yet, while the last session's copy is saved (states/window.py).
    incomplete = W.not_yet(incomplete, DATA)
    if incomplete:
        open(marker, "w").write(" ".join(incomplete) + "\n")
    elif os.path.exists(marker) and not only:
        os.remove(marker)
    # The marker is settled before the analyses: they never hold Michigan off the site, even if the run is cut off.
    for start in range(CURRENT, W.first_session() - 1, -2):
        if not only or start == only:
            analyses(start)
    # The House and Senate Journals, for members' floor and committee votes (states/mi/journals.py): never holding
    # Michigan off the site either.
    from states.mi import journals as J
    for start in range(CURRENT, W.first_session() - 1, -2):
        if (not only or start == only) and not out_of_time() and os.path.isdir(os.path.join(DATA, f"{start}-{start + 1}")):
            try:
                J.fetch(DATA, f"{start}-{start + 1}", get_doc, out_of_time, same, say=lambda m: print(m, flush=True))
            except Exception as e:  # a journal that fails to save never stops the run
                print(f"{start}-{start + 1} journals: failed ({type(e).__name__}: {e})", flush=True)
            # The governor's veto letters as the Public and Local Acts file them (a second copy, and the only one for a
            # veto no journal prints: states/mi/journals.py's fetch_letters()).
            try:
                if not out_of_time():
                    J.fetch_letters(DATA, f"{start}-{start + 1}", get_doc, out_of_time, say=lambda m: print(m, flush=True))
            except Exception as e:  # noqa: BLE001
                print(f"{start}-{start + 1} veto letters: failed ({type(e).__name__}: {e})", flush=True)
    try:  # what each amendment changed (states/mi/version_diffs.py, 2026-12-10): each version read once, at most 8 minutes
        # a run; never holds the run
        if not only or only == CURRENT:
            from states.mi import version_diffs
            for start in (CURRENT, CURRENT - 2):
                if start >= version_diffs.FIRST and not out_of_time():
                    version_diffs.run(start, 8 if start == CURRENT else 4, get_doc, out_of_time)
    except Exception as e:  # noqa: BLE001
        print(f"version diffs: failed ({type(e).__name__}: {e})", flush=True)
    print(f"run: {round((time.time() - START) / 60)} min" + ("; stopped at the time limit" if out_of_time() else "")
          + (f"; request failures {dict(FAILS)}" if FAILS else "; no request failures"), flush=True)


PDFTOTEXT = shutil.which("pdftotext")
ANALYSIS_FOLDERS = (("house", "pdf"), ("senate", "htm"))  # the House's are PDFs only; the Senate's also as Word's HTML


def get_doc(url):
    """One document, or None (not found: no retries; other failures: one more try)."""
    for attempt in range(2):
        if out_of_time():
            return None
        time.sleep(1)  # the Legislature's limit: one request a second
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            FAILS[f"analysis HTTP {e.code}" if hasattr(e, "code") else f"analysis {type(e).__name__}"] += 1
            if getattr(e, "code", None) == 404:
                return None
            time.sleep(10)
    return None


def pdf_text(body):
    """A PDF's text by pdftotext -layout (each page's footnotes and footers stay apart from the text's indented column)."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(body)
        f.flush()
        try:
            out = subprocess.run([PDFTOTEXT, "-layout", f.name, "-"], capture_output=True, timeout=120)
        except (OSError, subprocess.SubprocessError):
            return None
    return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None


def analyses(start):
    """The House and Senate Fiscal Agencies' bill analyses for one session (see states/mi/texts.py): the folder
    listings say which exist (2025-HLA-4001-7Q3WFG05.pdf, 2025-SFA-0006-F.htm), each document is read once (again only
    when its listing entry changes), its text saved in data/mi/<session>/analyses/<name>.txt without the fiscal impact,
    positions and arguments (the fiscal impact kept apart in analyses/fiscal.json, for states/mi/fiscal.py), and
    texts_<session>.json written from them. Only documents numbered like a bill this
    session has are read (a House number under 4000 can also be a resolution's). The newest document of each bill
    first, so every bill gets a summary before older versions are read. Never marks Michigan incomplete: what isn't
    read now is read on a later run."""
    session = f"{start}-{start + 1}"
    sys.path.insert(0, os.path.normpath(os.path.join(DATA, "..", "..")))
    from states.mi import texts as T
    from listing_dates import same
    folder = os.path.join(DATA, session, "analyses")
    if not os.path.isdir(os.path.join(DATA, session)):
        return
    os.makedirs(folder, exist_ok=True)
    seen_path = os.path.join(folder, "listing.json")
    try:
        seen = json.load(open(seen_path))
    except (OSError, ValueError):
        seen = {}
    # Each document's FISCAL IMPACT section, kept apart from the saved text (states/mi/fiscal.py: "What it costs").
    fis_path = os.path.join(folder, "fiscal.json")
    try:
        fis = json.load(open(fis_path))
    except (OSError, ValueError):
        fis = {}
    # Bill numbers this session has (HB and SB), and its joint resolutions' letters (since 2026-11-30: the page tells
    # "HJRA" from "HJRB" now, texts.py): an analysis's code is the number, or a resolution's letter written "SJRF" or
    # "000F" (the document itself says which resolution).
    have = {re.sub(r"^\d{4}-([HS])B-(\d+)\.xml$", r"\1\2", os.path.basename(f))
            for f in glob.glob(os.path.join(DATA, session, "*", "*-[HS]B-*.xml"))}
    numbers = {int(k[1:]) for k in have}
    letters = {re.sub(r"^\d{4}-[HS]JR-([A-Z]+)\.xml$", r"\1", os.path.basename(f))
               for f in glob.glob(os.path.join(DATA, session, "*", "*-[HS]JR-*.xml"))}
    todo, listed = [], 0
    for house, ext in ANALYSIS_FOLDERS:
        if ext == "pdf" and not PDFTOTEXT:
            print(f"{session} analyses: pdftotext isn't installed; the House's not read", flush=True)
            continue
        if out_of_time():
            break
        listing = (get_doc(f"{SITE}/documents/{session}/billanalysis/{house}/{ext}/") or b"").decode("utf-8", "replace")
        for m in re.finditer(r"(\d+/\d+/\d{4}\s+\d+:\d+ [AP]M)\s+(\d+) <A HREF=\"([^\"]*/((\d{4})-(HLA|SFA)-(\w{4})-\w+)\."
                             + ext + r")\"", listing):
            listed += 1
            stamp, path, name, code = f"{m.group(1)} {m.group(2)}", m.group(3), m.group(4), m.group(7)
            jr = re.fullmatch(r"(?:[HS]JR|0+)([A-Z]{1,2})", code)
            if not (code.isdigit() and int(code) in numbers) and not (jr and jr.group(1) in letters):
                continue  # resolutions numbered like no bill here, and letters no joint resolution has
            if int(m.group(2)) > 20_000_000:
                continue  # budget analyses saved with their charts as pictures (27 and 48 MB): tables, no summary
            if os.path.exists(os.path.join(folder, name + ".txt")) and same((seen.get(name) or {}).get("stamp"), stamp):
                continue
            if (seen.get(name) or {}).get("unreadable") and same(seen[name].get("stamp"), stamp):
                continue
            todo.append((m.group(1), name, code, path, ext, stamp))
    # The newest document of each bill first, then the rest, newest first.
    when = lambda t: datetime.strptime(" ".join(t[0].split()), "%m/%d/%Y %I:%M %p")
    todo.sort(key=when, reverse=True)
    first, rest, codes = [], [], set()
    for t in todo:
        (rest if t[2] in codes else first).append(t)
        codes.add(t[2])
    got = 0
    for i, (_, name, code, path, ext, stamp) in enumerate(first + rest):
        if out_of_time():
            break
        if i and i % 100 == 0:
            print(f"{session} analyses: {i} of {len(todo)} tried, {got} read, {round((time.time() - START) / 60)} min", flush=True)
            json.dump(seen, open(seen_path, "w"))
            json.dump(fis, open(fis_path, "w"))
        body = get_doc(SITE + path)
        if body is None:
            continue
        text = pdf_text(body) if ext == "pdf" else T.htm_text(body)
        if not text or not text.strip():
            FAILS["unreadable analysis"] += 1
            seen[name] = {"stamp": stamp, "unreadable": True}
            continue
        tmp = os.path.join(folder, name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(T.trim(text))
        os.replace(tmp, os.path.join(folder, name + ".txt"))
        fis[name] = T.fiscal_part(text)
        seen[name] = {"stamp": stamp}
        got += 1
    json.dump(seen, open(seen_path, "w"))
    json.dump(fis, open(fis_path, "w"))
    print(f"{session} analyses: {got} of {len(todo)} read ({listed} listed)", flush=True)
    # The FISCAL IMPACT sections of documents saved before 2026-12-03 (without them), each bill's newest analysis read
    # again, a few minutes a run (states/mi/fiscal.py).
    try:
        from states.mi import fiscal
        if PDFTOTEXT:
            fiscal.main(start, AGENT, pdf_text, out_of_time, minutes=12 if os.environ.get("BRANCH_RUN") else 6)
    except Exception as e:  # never stops the run
        print(f"{session} fiscal impact: failed ({type(e).__name__}: {e})", flush=True)
    # Bills with no analysis: a lead quoted from the bill's text as introduced (states/mi/billtext.py), at most 8 minutes
    # a run, laws and passed bills first, and each text's hash for joining identical House and Senate bills (an earlier
    # session's possible twins only: 2026-12-02).
    try:
        from states.mi import billtext
        T.write(start)
        billtext.main(start, T.analysed(start), get_doc, 8, out_of_time, pairs=start != CURRENT)
    except Exception as e:  # never stops the run
        print(f"{session} bill texts: failed ({type(e).__name__}: {e})", flush=True)
    try:
        T.write(start)
    except Exception as e:  # a summary that fails to parse never stops the run
        print(f"{session} analyses: texts not written ({type(e).__name__}: {e})", flush=True)


if __name__ == "__main__":
    main()

"""Light history for MI (states/light.py, states/LIGHT.md): 2017-18 to 2021-22 (Open States has no 2015-16). The Legislature's own status files are one a bill (about 4,500 a session). From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/mi/light_bulk.json.

"What it does" (`what()`, 2026-11-29): the House and Senate Fiscal Agencies' bill analyses, as the full sessions'
(states/mi/texts.py), from www.legislature.mi.gov (no robots.txt; the Legislature's limit, a request a second): the two
folder listings of the session (documents/2017-2018/billanalysis/house/pdf/ and senate/htm/), then, for each bill
number the listings name that the light file has, its newest document (a few bills need a second or third: a House
number under 4000 can be a resolution's, and budget analyses are tables). About 1,700-2,000 requests a session. Bills
with no analysis (most of those that never left committee) keep their titles."""
import gzip, json, os, re
from datetime import datetime
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015, 2019}
SESSIONS = [2015, 2017, 2019, 2021]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE
TRIES = 3          # documents read at most per bill number, newest first
MAY_FAIL = 0.01    # documents that fail every time a session may go without


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("mi", session, data)
    return O.fetch("mi", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("mi", session, data, P)
    return O.records("mi", session, data, P)


def numbers(session):
    """The light file's bill numbers (HB, SB) when it's written, else None (a full run: every number in the listings)."""
    from states.mi import profile as P
    try:
        with gzip.open(os.path.join(P.DATA, f"light_{session}.json.gz"), "rt", encoding="utf-8") as f:
            return {n for r in json.load(f)["bills"] for n in r.get("nums") or [] if re.match(r"[HS]B\d+$", n)}
    except (OSError, ValueError, KeyError):
        return None


def what(session, data):
    """{bill: "What it does"} from the fiscal agencies' analyses, read into data/<2017-2018>/analyses/ (kept across runs
    with LIGHT_KEEP) and written into data/texts_<session>.json by texts.py's own write(); None when a listing or more
    than 1% of the documents couldn't be read."""
    if session in LEGISCAN:
        return {}  # (LegiScan's description is the record's own "What it does")
    from states.mi import fetch as F, texts as T, billtext as BT
    name_of = f"{session}-{session + 1}"
    folder = os.path.join(data, name_of, "analyses")
    os.makedirs(folder, exist_ok=True)
    seen_path = os.path.join(folder, "listing.json")
    try:
        seen = json.load(open(seen_path))
    except (OSError, ValueError):
        seen = {}
    wanted = numbers(session)
    docs = {}  # code -> [(when, name, path, ext, stamp)]
    for house, ext in F.ANALYSIS_FOLDERS:
        if ext == "pdf" and not F.PDFTOTEXT:
            print(f"mi {session}: pdftotext isn't installed; the House's analyses can't be read", flush=True)
            return None
        listing = F.get_doc(f"{F.SITE}/documents/{name_of}/billanalysis/{house}/{ext}/")
        if listing is None:
            print(f"mi {session}: the {house} analyses' listing couldn't be read", flush=True)
            return None
        for m in re.finditer(r"(\d+/\d+/\d{4}\s+\d+:\d+ [AP]M)\s+(\d+) <A HREF=\"([^\"]*/((\d{4})-(HLA|SFA)-(\w{4})-\w+)\."
                             + ext + r")\"", listing.decode("utf-8", "replace")):
            code = m.group(7)
            if not code.isdigit() or int(m.group(2)) > 20_000_000:
                continue  # joint resolutions (lettered); budget analyses saved with their charts as pictures
            when = datetime.strptime(" ".join(m.group(1).split()), "%m/%d/%Y %I:%M %p")
            docs.setdefault(int(code), []).append((when, m.group(4), m.group(3), ext, f"{m.group(1)} {m.group(2)}"))
    # (Michigan's House bills are numbered from 4001, its Senate bills from 1.)
    own = lambda code: f"HB{code}" if code >= 4000 else f"SB{code}"
    codes = sorted(c for c in docs if wanted is None or own(c) in wanted)
    read = failed = 0
    for i, code in enumerate(codes):
        if i and i % 200 == 0:
            print(f"mi {session} analyses: {i} of {len(codes)} bills, {read} documents read, {failed} failed", flush=True)
            json.dump(seen, open(seen_path, "w"))
        for when, name, path, ext, stamp in sorted(docs[code], reverse=True)[:TRIES]:
            txt = os.path.join(folder, name + ".txt")
            if os.path.exists(txt):
                text = open(txt, encoding="utf-8").read()
            elif (seen.get(name) or {}).get("unreadable"):
                continue
            else:
                body = F.get_doc(F.SITE + path)
                if body is None:
                    failed += 1
                    continue
                text = F.pdf_text(body) if ext == "pdf" else T.htm_text(body)
                read += 1
                if not text or not text.strip():
                    seen[name] = {"stamp": stamp, "unreadable": True}
                    continue
                text = T.trim(text)
                with open(txt + ".tmp", "w", encoding="utf-8") as f:
                    f.write(text)
                os.replace(txt + ".tmp", txt)
                seen[name] = {"stamp": stamp}
            d = T.parse(name, text)
            if d["paras"] and own(code) in d["bills"]:
                break
    json.dump(seen, open(seen_path, "w"))
    print(f"mi {session} analyses: {len(codes)} bills with one listed, {read} documents read, {failed} failed", flush=True)
    if failed > MAY_FAIL * max(1, len(codes)):
        return None
    T.DATA = BT.DATA = data
    T.write(session)
    try:
        raw = json.load(open(os.path.join(data, f"texts_{session}.json")))
    except (OSError, ValueError):
        return {}
    return {k: v.get("statement") or "" for k, v in raw.items()}


# ---- Bills the source leaves at the governor's desk (2026-11-30, states/light_settle.py): 38 in 2015-22 (LegiScan's
# 2015-16 and 2019-20, Open States' 2017-18 and 2021-22). Each one's status file on the Legislature's document server
# (documents/<session>/status/<house|senate>/xml/<year>-SB-0077.xml, the same files the full sessions read, in either
# layout; no robots.txt, a request a second) has the governor's lines: "APPROVED BY GOVERNOR 1/11/2017 @ 9:12 AM",
# "ASSIGNED PA 0561'16", "pocket veto 01/05/2021", "vetoed by governor 12/29/2020".
def _status_lines(xml):
    """[(day, action)] from a status file of either layout."""
    out = []
    for item in re.findall(r"<historyitems?>(.*?)</historyitems?>", xml, re.S):
        act = re.search(r"<historyaction>(.*?)</historyaction>", item, re.S)
        if not act:
            continue
        d = re.search(r"<historydate>(\d{4}-\d\d-\d\d)", item) or re.search(r"<date>(\d{4}-\d\d-\d\d)", item)
        day = d.group(1) if d else ""
        if not day:
            m = re.search(r"<date>(\d\d?)/(\d\d?)/(\d{4})</date>", item)
            day = f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""
        out.append((day, " ".join(act.group(1).split())))
    return out


def _day_in(text, day):
    m = re.search(r"(\d\d?)/(\d\d?)/(\d{4})", text)
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else day


def _outcome(lines, xml):
    """The governor's decision the status lines record, or None."""
    out, chapter = None, None
    for day, a in lines:
        m = re.search(r"\bPA\s*0*(\d+)'\d\d", a, re.I)
        if m:
            chapter = int(m.group(1))
        if re.search(r"\bapproved by (?:the )?governor\b", a, re.I):
            out = {"stage": 5, "day": _day_in(a, day), "why": a}
        elif re.search(r"\bpocket veto|\bvetoed by (?:the )?governor\b|\bgovernor vetoed\b", a, re.I):
            out = {"stage": 6, "day": _day_in(a, day), "why": a}
        elif re.search(r"\bveto overridden\b", a, re.I):
            out = {"stage": 5, "day": _day_in(a, day), "why": a}
    pa = re.search(r"<panumber>\s*0*(\d+)\s*</panumber>", xml)
    chapter = chapter or (int(pa.group(1)) if pa else None)
    if out is None and chapter:
        out = {"stage": 5, "day": "", "why": f"Public Act {chapter}"}
    if out and out["stage"] == 5 and chapter:
        out["chapter"] = chapter
    if out is None and not any(re.search(r"\b(?:presented to|passed|reported|enrolled)\b", a, re.I) for _, a in lines):
        # (Open States' HB 5977 of 2017-18 carries a stray "presented to the Governor 6/20/2018" line; its own status
        # file has it referred to committee and nothing more.)
        out = {"stage": 0, "passedS": False, "passedA": False, "why": lines[-1][1] if lines else ""}
    return out


def settle(session, recs, data):
    from states import light_settle as LS
    wait = LS.waiting(recs)
    if not wait:
        return
    known = LS.load("mi", session)
    known["source"] = "the Michigan Legislature's bill status files (www.legislature.mi.gov/documents/<session>/status/)"
    years = f"{session}-{session + 1}"
    for r in wait:
        b = r["nums"][0]
        if b in known["bills"]:
            continue
        m = re.match(r"([HS])B(\d+)$", b)
        if not m:
            continue
        house = "house" if m.group(1) == "H" else "senate"
        xml = None
        for y in (session, session + 1):
            xml = LS.get(f"https://www.legislature.mi.gov/documents/{years}/status/{house}/xml/"
                         f"{y}-{m.group(1)}B-{int(m.group(2)):04d}.xml")
            if xml:
                break
        if not xml:
            print(f"mi {session}: {b}: no status file", flush=True)
            continue
        known["bills"][b] = _outcome(_status_lines(xml), xml) or {"stage": 4, "why": "status file: no governor's decision"}
    LS.save("mi", session, known)
    LS.report("mi", session, recs, LS.apply("mi", session, recs, known))

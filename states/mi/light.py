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
from stages import STAGE_LABEL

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
    # (LegiScan's sessions too, 2026-12-01: their description is the title again, or close to it; states/light.py's
    # add_what() replaces a `what` that only restates the title.)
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
    short = []  # bills left with no summary because a document failed (not every failure: an older version may serve)
    for i, code in enumerate(codes):
        if i and i % 200 == 0:
            print(f"mi {session} analyses: {i} of {len(codes)} bills, {read} documents read, {failed} failed", flush=True)
            json.dump(seen, open(seen_path, "w"))
        missed = False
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
                    missed = True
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
                missed = False
                break
        if missed:
            short.append(own(code))
    json.dump(seen, open(seen_path, "w"))
    print(f"mi {session} analyses: {len(codes)} bills with one listed, {read} documents read, {failed} failed; "
          f"{len(short)} bills without a summary for a failed document{f', e.g. {short[:5]}' if short else ''}", flush=True)
    # (Counted by bill since 2026-12-02: 2021's run of 2026-12-01 had 40 failed requests (the server's time-outs) of 1,150,
    # over the 1%, though a bill's older version often stood in; a failed bill is asked again on the next run.)
    if len(short) > MAY_FAIL * max(1, len(codes)):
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


SITE = "https://www.legislature.mi.gov"


def _status(session, b, name=None):
    """A bill's status file (text), or None: by its name in the folder listing, else by both years' names."""
    from states import light_settle as LS
    m = re.match(r"([HS])B(\d+)$", b)
    if not m:
        return None
    house = "house" if m.group(1) == "H" else "senate"
    years = f"{session}-{session + 1}"
    names = [name] if name else [f"{y}-{m.group(1)}B-{int(m.group(2)):04d}.xml" for y in (session, session + 1)]
    for n in names:
        xml = LS.get(f"{SITE}/documents/{years}/status/{house}/xml/{n}")
        if xml:
            return xml
    return None


def _about(xml):
    """[title, sponsor, first day] from a status file, for a record of its own."""
    from html import unescape
    t = " ".join(unescape(" ".join(re.findall(r"<(?:digesttitle|amends)>(.*?)</(?:digesttitle|amends)>", xml, re.S))).split())
    s = re.search(r"<sponsor>.*?<name>(.*?)</name>", xml, re.S)
    days = sorted(d for d, _ in _status_lines(xml) if d)
    return [t, " ".join(unescape(s.group(1)).split()) if s else "", days[0] if days else ""]


# ---- Every Public Act on its bill (2026-12-01, the owner: "if something isn't easy but it is important we need to keep
# trying"). Open States' 2017-18 file had 617 laws; the Legislative Service Bureau's Public Acts Tables (documents/
# <session>/publicacttable/pdf/<year>-PAT.pdf: "Through Act 267 of 2017", "Through Act 690 of 2018") list 957, three of
# them initiated laws with no bill (2018 PA 171, 337, 338). Its histories stop short (187 laws of 2017-18 showed as passed
# one house, 87 as in committee) and 30 laws' bills aren't in the file at all. Each table row gives the act's number, the
# bill (an HB column and an SB column, told apart by the header's positions), the day the governor approved it ("No": a
# law over the veto, 2018 PA 1 and 2, SB 95 and SB 94, filed 1/18) and the day it was filed. Kept in
# states/mi/light_outcomes_<session>.json ("acts": {bill: [year, act, day]}), so a rewrite asks nothing again.
def _pat_rows(text, y):
    """{bill: [year, act, day]} from a Public Acts Table's text (pdftotext -layout). Three layouts: 2015-18 "1  0016  Yes
    3/30  3/31  6/29/17" (the approval's month and day, "No" for a law over the veto); 2019-21 "0001  0030  Yes  3/2/2021
    3/2/2021 ..."; 2022's letters spaced apart ("Ye s   2 /1 /2 0 2 2"). The bill's house is its column, told apart by the
    header's HB and SB; the day is the approval's, else the filing's."""
    acts, split = {}, 18
    for line in text.splitlines():
        if re.search(r"\bHB\s+SB\b", line):
            split = (line.index("HB") + line.index("SB")) // 2 + 1
            continue
        m = (re.match(r"^\s{0,8}(\d{1,4})\s+(\d{4})\s+(.*)$", line)
             or re.match(r"^\s{0,8}(\d(?: ?\d){3})\s+((?:\d ?){3}\d)\s{2,}(.*)$", line))  # ("0 0 11 4 3 4 8")
        if not m:
            continue
        rest = re.sub(r"(?<=[\d/]) (?=[\d/])", "", m.group(3)) if re.search(r"\d /\d", m.group(3)) else m.group(3)
        rest = re.sub(r"^Y\s?e\s?s\b|^N\s?o\b", "", rest.strip()).strip()
        d = re.match(r"(?:No\s+)?(\d\d?)/(\d\d?)\b", rest)
        if not d:
            continue
        b = ("HB" if m.start(2) < split else "SB") + str(int(m.group(2).replace(" ", "")))
        acts[b] = [y, int(m.group(1).replace(" ", "")), f"{y}-{int(d.group(1)):02d}-{int(d.group(2)):02d}"]
    return acts


def _public_acts(session, known):
    from states import light_settle as LS
    from states.mi import fetch as F
    if known.get("acts"):
        return known["acts"]
    acts = {}
    years = f"{session}-{session + 1}"
    for y in (session, session + 1):
        pdf = LS.get(f"{SITE}/documents/{years}/publicacttable/pdf/{y}-PAT.pdf", binary=True)
        text = F.pdf_text(pdf) if pdf else None
        if not text:
            print(f"mi {session}: the Public Acts Table of {y} couldn't be read", flush=True)
            return None
        through = re.search(r"(?:Through Act|Compiled through PA) (\d+) of " + str(y), text)
        acts.update(_pat_rows(text, y))
        n = sum(1 for v in acts.values() if v[0] == y)
        print(f"mi {session}: {n} Public Acts of {y} on bills" + (f" (through Act {through.group(1)})" if through else ""),
              flush=True)
    known["acts"] = acts
    return acts


# ---- Every veto (2026-12-01). The same short histories hide vetoes. Michigan publishes no list of them in its document
# server, so each bill's status file is read once, and only where the folder listing's size says the bill got far: every
# Public Act's file in 2017-18 is 4,579 bytes or more (most over 9,000), in 2021-22 10,141 or more; a bill that died in
# committee 2-3,000. Files of at least four fifths of the session's smallest Public Act's are read: 2017-18 about 700 of
# 2,980, 2021-22 about 450 of 3,802. (About one bill in twelve of 2017-18 has no status file at all: SB 16 of 2017, Public
# Act 1, answers 404.) Kept in the outcomes file ("bills": the vetoes, "swept": the files read, "titles": what a vetoed
# bill the source lacks needs for a record of its own).
SWEEP_BYTES = 5000  # (the smallest law's file, when the table names none)


def _sweep(session, known, acts, save):
    from states import light_settle as LS
    swept = set(known.get("swept") or [])
    years = f"{session}-{session + 1}"
    files = []
    for house in ("house", "senate"):
        listing = LS.get(f"{SITE}/documents/{years}/status/{house}/xml/")
        if listing is None:
            print(f"mi {session}: the {house} status listing couldn't be read; vetoes as the source left them", flush=True)
            return False
        files += [(m.group(4) + str(int(m.group(5))), m.group(2), int(m.group(1)))
                  for m in re.finditer(r"(\d+) <A HREF=\"[^\"]*/((\d{4})-([HS]B)-(\d+)\.xml)\"", listing)]
    # (The line is four fifths of the smallest Public Act's file: the files grew, 2021-22's laws' are 10,141 bytes or more.)
    least = min((n for b, _, n in files if b in acts), default=SWEEP_BYTES / 0.8)
    todo = [(b, name) for b, name, n in files
            if n >= 0.8 * least and b not in acts and b not in swept and b not in known["bills"]]
    print(f"mi {session}: reading {len(todo)} status files for vetoes", flush=True)
    for i, (b, name) in enumerate(todo):
        xml = _status(session, b, name)
        if xml is None:
            continue
        o = _outcome(_status_lines(xml), xml)
        if o and o.get("stage") == 6:
            known["bills"][b] = o
            known.setdefault("titles", {})[b] = _about(xml)
        swept.add(b)
        if i % 100 == 99:
            known["swept"] = sorted(swept)
            save()
            print(f"mi {session}: {i + 1} of {len(todo)}", flush=True)
    known["swept"] = sorted(swept)
    return True


def settle(session, recs, data):
    import importlib
    from states import light_settle as LS
    P = importlib.import_module("states.mi.profile")
    known = LS.load("mi", session)
    known["source"] = ("the Michigan Legislature's bill status files (www.legislature.mi.gov/documents/<session>/status/) "
                       "and the Legislative Service Bureau's Public Acts Tables (documents/<session>/publicacttable/)")
    save = lambda: LS.save("mi", session, known)
    for r in LS.waiting(recs):
        b = r["nums"][0]
        if b in known["bills"]:
            continue
        xml = _status(session, b)
        if not xml:
            print(f"mi {session}: {b}: no status file", flush=True)
            continue
        known["bills"][b] = _outcome(_status_lines(xml), xml) or {"stage": 4, "why": "status file: no governor's decision"}
    acts = _public_acts(session, known)
    if acts:
        for b, (y, pa, day) in acts.items():
            known["bills"][b] = {"stage": 5, "day": day, "chapter": pa, "why": f"Public Act {pa} of {y} (Public Acts Table)"}
        if session not in LEGISCAN:
            _sweep(session, known, acts, save)
        # A law the source shows that the table doesn't name isn't one (LegiScan's HB 4001 of 2015, "chapter 433": its
        # status file has it referred to committee and nothing more): its status file decides.
        for r in recs:
            b = r["nums"][0]
            if r.get("stage") != 5 or any(k in acts for k in r.get("nums") or []) or "const" in (r.get("topics") or []):
                continue
            if b not in known["bills"] or known["bills"][b].get("stage") == 5:
                xml = _status(session, b)
                o = _outcome(_status_lines(xml), xml) if xml else None
                known["bills"][b] = o or {"stage": 3, "why": "not in the Public Acts Table; no governor's decision"}
            o = known["bills"][b]
            print(f"mi {session}: {b} isn't in the Public Acts Table: {o.get('why')}", flush=True)
            if o.get("stage") == 0:
                kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
                r.update({"stage": 0, "passedS": False, "passedA": False, "passedIn": None, "chapter": None,
                          "keyDates": kd[:4] + ["", "", ""]})
                for v in r.get("vers") or []:
                    v["statusDesc"] = STAGE_LABEL[0]
    save()
    n = LS.apply("mi", session, recs, known, every=True)
    have = {k for r in recs for k in r.get("nums") or []}
    added = 0
    for r in recs:
        o = known["bills"].get(r["nums"][0]) if r.get("stage") == 5 else None
        if o and o.get("stage") == 5 and o.get("chapter"):
            r["chapter"] = int(o["chapter"])
    titles = known.setdefault("titles", {})
    for b, o in sorted(known["bills"].items()):
        if b in have or o.get("stage") not in (5, 6):
            continue
        if b not in titles:
            xml = _status(session, b)
            titles[b] = _about(xml) if xml else ["", "", ""]
        t, sponsor, first = titles[b]
        if not t:
            print(f"mi {session}: {b} ({o.get('why')}) isn't in the file and has no status file; left out", flush=True)
            continue
        recs.append(LS.record(P, b, t, o["stage"], o.get("day") or "", sponsor, o.get("chapter"), first))
        added += 1
    save()
    print(f"mi {session}: {added} records added for laws and vetoes the source lacks", flush=True)
    LS.report("mi", session, recs, n)

"""Light history for MN (states/light.py, states/LIGHT.md): the 90th to 92nd Legislatures (2017-18 to 2021-22). The Revisor's API is one request a bill (about 8,000 a Legislature). From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/mn/light_bulk.json.

"What it does" (2026-11-29, `what()`): House Research's bill summaries, as the full sessions read them (fetch.py's
hrd_summaries(), convert.py's hrd_text()): its two lists for the Legislature (www.house.mn.gov/hrd/billsum.aspx?ls=91
&filter=AllHF and AllSF; robots.txt bars only /Fiscal2/) and each summary's PDF (/hrd/bs/91/hf0001.pdf), a second apart:
about 1,700-2,000 a Legislature (1,674 House files listed for the 91st), 200 took 8 minutes here, so about 1.5
hours a Legislature; allow up to 7 hours on GitHub (each kept as it's read, states/light_cache.py: runs resume). The Senate's own summaries
(www.mnsenate.gov/api/billsummary/year/bill/<year>) list almost nothing before 2023 (15 for 2019, all of a special
session), so they're left out.
    python3 states/light.py --what mn 2017 2019 2021"""
import os, re, sys
from collections import defaultdict
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015}
SESSIONS = [2015, 2017, 2019, 2021]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("mn", session, data)
    return O.fetch("mn", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("mn", session, data, P)
    return O.records("mn", session, data, P)


def what(session, scratch, only=None):
    """{bill ("HF10"): House Research's newest summary of it} for the Legislature that began in `session` (`only`: a
    set of bills, for a sample)."""
    # (LegiScan's sessions too, 2026-12-01: their description is the title again, or close to it; states/light.py's
    # add_what() replaces a `what` that only restates the title.)
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads a state filter from the command line when loaded)
    try:
        from states.mn import fetch as F, convert as C
    finally:
        sys.argv = saved
    if not F.PDFTOTEXT:
        print("mn: pdftotext isn't installed; no summaries read", flush=True)
        return None
    ls = (session - 1837) // 2  # 2019 -> the 91st Legislature
    pdfs = {}
    for which in ("AllHF", "AllSF"):
        page = F.text_of(F.request(f"{F.HOUSE}/hrd/billsum.aspx?ls={ls}&filter={which}", f"{session} House Research {which}"))
        for href in re.findall(r'href="([^"]*/hrd/bs/[^"]+\.pdf)"', page or "", re.I):
            name = os.path.splitext(href.rsplit("/", 1)[-1])[0].lower()
            m = re.match(r"(hf|sf)0*(\d+)", name)
            if m:
                pdfs[name] = (f"{m.group(1).upper()}{m.group(2)}", F.urllib.parse.urljoin(F.HOUSE, href))
    if not pdfs:
        print(f"mn {session}: House Research's lists couldn't be read", flush=True)
        return None
    if only is not None:
        pdfs = {k: v for k, v in pdfs.items() if v[0] in only}

    def one(item):
        bill, url = item
        try:
            raw = F.pdf_text(F.request(url, f"{session} House Research {bill}"))
        except F.Refused:
            return None
        if raw is None:
            return None
        body, _, when = C.hrd_text(raw)
        return [bill, when, body]

    from states import light_cache
    got = light_cache.read(scratch, f"mn-{session}-hrd", pdfs, one, label=f"mn {session} House Research")
    if got is None:
        return None
    # (Ligatures the PDFs lost, put back from the summaries' own words, as convert.py's summaries().)
    vocab = {w.lower() for _, _, t in got.values() for w in re.findall(r"[A-Za-z]+", t)}
    best = defaultdict(list)
    for bill, when, body in got.values():
        if body:
            best[bill].append((when, C.ligatures(body, vocab)))
    return {b: max(v)[1] for b, v in best.items()}


# ---- Bills the sources leave at the governor's desk (2026-11-30, states/light_settle.py): 9 in 2015-18. Each one's
# status record from the Revisor's API (api.revisor.mn.gov/bills/v1/89/2016/0/SF/2381/, the record the full sessions read;
# robots.txt allows it; a request a second): "Governor's action Approval" with its day, the law's chapter (LAW_NUMBER),
# "Governor's action Veto" (also "Pocket veto").
def _revisor(xml):
    import html
    acts = []
    for m in re.finditer(r"<ACTION>(.*?)</ACTION>", xml, re.S):
        f = lambda tag: html.unescape(" ".join((re.search(fr"<{tag}>(.*?)</{tag}>", m.group(1), re.S) or [None, ""])[1].split()))
        acts.append((f("ACTION_TEXT"), f("ACTION_DESCRIPTION"), f("ACTION_DATE")))
    law = re.search(r"<LAW_NUMBER>\s*(\d+)\s*<", xml)
    out = None
    for text, desc, when in acts:
        d = re.search(r"(\d\d?)/(\d\d?)/(\d{2,4})", f"{desc} {when}")
        day = f"{(2000 + int(d.group(3))) if len(d.group(3)) == 2 else d.group(3)}-{int(d.group(1)):02d}-{int(d.group(2)):02d}" if d else ""
        if re.search(r"Governor'?s action Approval|Governor approval|without (?:the )?governor'?s signature", text, re.I):
            out = {"stage": 5, "day": day, "why": f"{text} {desc}".strip()}
        elif re.search(r"\bveto\b", text, re.I) and not re.search(r"line.item|overrid", text, re.I):
            out = {"stage": 6, "day": day, "why": f"{text} {desc}".strip()}
    if law and (out is None or out["stage"] == 5):
        out = {**(out or {"stage": 5, "day": "", "why": "Session Law chapter"}), "chapter": int(law.group(1))}
    return out


def settle(session, recs, data):
    import importlib
    from states import light_settle as LS
    P = importlib.import_module("states.mn.profile")
    known = LS.load("mn", session)
    known["source"] = ("the Revisor of Statutes' bill status records (api.revisor.mn.gov/bills/v1/) and session laws "
                       "(www.revisor.mn.gov/laws/<year>/<special session>/)")
    leg = 89 + (session - 2015) // 2
    for r in LS.waiting(recs):
        b = r["nums"][0]
        m = re.match(r"([HS]F)(\d+)$", b)
        if b in known["bills"] or not m:
            continue
        for y in (session, session + 1):
            xml = LS.get(f"https://api.revisor.mn.gov/bills/v1/{leg}/{y}/0/{m.group(1)}/{m.group(2)}/")
            if xml and "<ACTION>" in xml:
                known["bills"][b] = _revisor(xml) or {"stage": 4, "why": "Revisor: no governor's action"}
                break
    n = LS.apply("mn", session, recs, known)
    chapters(session, recs, known)
    added = specials(session, recs, known, P, leg)
    LS.save("mn", session, known)
    print(f"mn {session}: {added} special-session laws and vetoes added", flush=True)
    LS.report("mn", session, recs, n)


# ---- Special sessions (2026-12-01). The light files are the regular sessions (Open States' and LegiScan's), and they
# match the Revisor's session laws exactly: 2017-18's 214 chapters are 182 laws and 32 bills vetoed in full (Minnesota
# numbers a vetoed bill's chapter too: the table's Veto column, "FULL" or "LINE"; HF 234 of 2017, chapter 8, vetoed March
# 20, 2017), 2015-16 184 and 5, 2019-20 118 and 0, 2021-22 99 and 0. The special sessions' chapters come from the session
# laws' list for each (www.revisor.mn.gov/laws/2017/1/: chapter, bill, presentment day, veto) and each bill's status record
# (its description, author and the governor's action), numbered as the full sessions number them ("HFS1": the house's
# letter, S for a year's first special session; states/mn/convert.py's special_num()), titled with the session ("Labor
# standards (2017 1st Special Session)"), with no chapter (it is that special session's). Only the first year's special
# sessions: a second year's would take the same numbers and the page's links would name the first year (2020's seven
# special sessions, 20 laws, are left out of 2019-20's file).
ORD = {1: "1st", 2: "2nd", 3: "3rd"}


def _laws_page(page):
    import html
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page or "", re.S):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)]
        m = re.search(r"Chapter\s*(\d+)", cells[0] if cells else "")
        b = re.match(r"([HS]F)0*(\d+)$", cells[1] if len(cells) > 1 else "")
        if m and b:
            rows.append({"chapter": int(m.group(1)), "bill": b.group(1) + b.group(2), "veto": cells[3] if len(cells) > 3 else ""})
    return rows


def chapters(session, recs, known):
    """The regular sessions' chapters on their laws (Open States' 2017-18 file had 3 of 182), from the session laws' lists
    (www.revisor.mn.gov/laws/2017/0/), kept in the outcomes file ("chapters": {bill: chapter}); a bill vetoed in full
    keeps none."""
    from states import light_settle as LS
    ch = known.get("chapters")
    if ch is None:
        ch = {}
        for y in (session, session + 1):
            page = LS.get(f"https://www.revisor.mn.gov/laws/{y}/0/")
            if not page:
                print(f"mn {session}: the session laws of {y} couldn't be read", flush=True)
                return
            for row in _laws_page(page):
                if row["veto"] != "FULL":
                    ch[row["bill"]] = row["chapter"]
        known["chapters"] = ch
    for r in recs:
        if r.get("stage") == 5 and not r.get("chapter"):
            c = next((ch[k] for k in r.get("nums") or [] if k in ch), None)
            if c:
                r["chapter"] = c


def specials(session, recs, known, P, leg):
    from states import light_settle as LS
    sp = known.setdefault("specials", {})
    have = {k for r in recs for k in r.get("nums") or []}
    added = 0
    for k in range(1, 8):
        key = f"{session}-{k}"
        if key not in sp:
            page = LS.get(f"https://www.revisor.mn.gov/laws/{session}/{k}/")
            if page is None:
                print(f"mn {session}: the {ORD.get(k, f'{k}th')} special session's laws couldn't be read", flush=True)
                return added
            rows = _laws_page(page)
            for row in rows:
                b = re.match(r"([HS]F)(\d+)$", row["bill"])
                xml = LS.get(f"https://api.revisor.mn.gov/bills/v1/{leg}/{session}/{k}/{b.group(1)}/{b.group(2)}/")
                o = _revisor(xml or "") or {}
                desc = re.search(r"<DESCRIPTION>(.*?)</DESCRIPTION>", xml or "", re.S)
                author = re.search(r"<MEMBER_NAME>(.*?)</MEMBER_NAME>", xml or "", re.S)
                days = sorted(re.findall(r"<ACTION_DATE>(\d{4}-\d\d-\d\d)", xml or ""))
                row.update({"stage": 6 if row["veto"] == "FULL" else 5, "day": o.get("day") or "",
                            "title": " ".join((desc.group(1) if desc else "").split()),
                            "sponsor": " ".join((author.group(1) if author else "").split()), "first": days[0] if days else ""})
            sp[key] = rows
        if not sp[key]:
            break  # (no such special session: an empty list or a 404)
        label = f"{session} {ORD.get(k, f'{k}th')} Special Session"
        for row in sp[key]:
            num = f"{row['bill'][:2]}{chr(ord('S') + k - 1)}{row['bill'][2:]}"
            if num in have:
                continue
            r = LS.record(P, num, f"{row['title'] or row['bill']} ({label})", row["stage"], row["day"], row["sponsor"],
                          None, row["first"])
            r["vers"][0]["p"] = num
            recs.append(r)
            have.add(num)
            added += 1
    return added

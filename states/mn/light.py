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


# ---- Bills that became law inside an omnibus law (2026-12-01, the owner: the older years as the full sessions,
# states/mn/folded.py). Minnesota's histories never say it; House Research's and the Senate's summaries of each omnibus law
# name the bill each provision came from ("[H.F. 764]", "(SF 2393)"). cited() reads the summaries of each session's omnibus
# laws (states/omnibus.py's Minnesota rule on the file's titles) and of their companions, from the same lists the full
# sessions read (House Research's billsum.aspx for the Legislature and its first special session, "92-2021-1"; the
# Senate's summary API, which before 2023 lists PDFs only for 2022's regular session and a few special sessions), into a
# scratch folder laid out as states/mn/fetch.py leaves a session's (hrd.json, summaries/, bills/<n>.json with the light
# record's title as DESCRIPTION, its chapter (or 1 for a law or veto without one) as LAW_NUMBER, the law's day as its one
# ACTION_DATE, and the companion below), and runs folded.part_of_cited() on it unchanged: its rules decide. A special
# session's laws are read in a folder of their own, numbered as that session numbers them (HF 3), then named as the light
# file does (HFS3). The answer is kept in the outcomes file ("cited"; "citedRead": the summaries read), which the profile's
# part_of_cited() reads for a light session, so a rewrite asks nothing again; states/light.py's mark_part_of() then marks
# the records (`partOf`).
#     python3 -m states.mn.light 2015 2017 2019 2021      (--force reads the summaries again)
#
# Companions: the Revisor's status records (COMPANION_TYPE/NUMBER), which the full sessions use, didn't answer the owner's
# computer on 2026-12-01 (TLS: "bad signature"), so they're the sources' own links, for the omnibus laws only: LegiScan's
# "Similar To" (2015-16 from the kept dataset; 2017-18, 2019-20 and the 2019 First Special Session by getMasterList and
# getBill, 22 queries, LegiScan's dataset downloads being suspended that day), Open States' related bills (2021-22).
# LegiScan names none for the 2015 and 2017 special sessions' laws.
MATES = {
    2015: {"SF1191": "HF465", "SF1238": "HF1090", "SF1398": "HF1508", "SF1406": "HF1429", "SF1458": "HF1638",
           "SF1647": "HF1733", "SF2381": "HF2688", "SF455": "HF840", "HF1535": "SF1356", "HF1554": "SF1459",
           "HF2749": "SF2356", "SF5": "HF551", "SF878": "HF849", "SF888": "HF1864", "SF2760": "HF3401"},
    2017: {"SF844": "HF771", "SF2620": "HF3053", "SF1456": "HF1620", "SF514": "HF729", "SF943": "HF2080"},
    2019: {"SF13": "HF2715", "SFS7": "HFS4", "SFS8": "HFS3", "SFS12": "HFS14"},
    2021: {"SF1712": "HF1758", "HF1952": "SF1831", "SF958": "HF1524", "HF2128": "SF2360", "HF3438": "SF3701",
           "SF3540": "HF4017", "SF3008": "HF2767"},
}
# The special-session companions' descriptions (LegiScan's titles; the light files hold only the special sessions' laws).
MATE_TITLES = {2019: {"HFS4": "Special session environment and natural resources finance bill.",
                      "HFS3": "Special session public safety finance bill.",
                      "HFS14": "Special session omnibus health and human services bill."}}


# Staff slips folded.py's word test lets through, each read in the summary (2026-12-01): {session: {bill: why}}.
NOT_CITED = {
    2017: {"HF1145": "House Research's summary of H.F. 470 (2017) cites \"harassment restraining order reforms [H.F. 1145] "
                     "[S.F. 1229]\": a slip for H.F. 1148, S.F. 1229's companion (cited too); H.F. 1145 is Chisago County's "
                     "public safety center, matched only by \"provided\""},
    2019: {"HF1339": "House Research's summary of H.F. 3 (2019 First Special Session) cites \"Classifies data maintained by "
                     "the ombudsperson for corrections [H.F. 1339]\": a slip for H.F. 1399, the ombudsperson bill (cited next); "
                     "H.F. 1339 is shade tree replacement, matched only by \"provisions\""},
}


def _special(n):
    """("HF1", 1) for "HFS1" (the first special session's HF 1), (n, 0) for a regular session's number."""
    m = re.match(r"([HS]F)([S-Z])(\d+)$", n or "")
    return (m.group(1) + m.group(3), ord(m.group(2)) - ord("S") + 1) if m else (n, 0)


def _law_day(r):
    return (((r.get("keyDates") or []) + [""] * 7)[5] or "").split(";")[-1] or r.get("last") or ""


def cited(session, scratch, force=False):
    """folded.part_of_cited()'s answer for an older session ({cited bill: [the law's number, where it's said, "cited"]}),
    kept in the outcomes file; read again only with `force`. None when a list or summary couldn't be read."""
    import gzip, json
    from states import light_settle as LS, omnibus as OM
    from states.mn import folded as FD
    known = LS.load("mn", session)
    if "cited" in known and not force:
        return known["cited"]
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.mn import fetch as F
    finally:
        sys.argv = saved
    if not F.PDFTOTEXT:
        print("mn: pdftotext isn't installed; no summaries read", flush=True)
        return None
    with gzip.open(os.path.join(F.DATA, f"light_{session}.json.gz"), "rt", encoding="utf-8") as f:
        recs = json.load(f)["bills"]
    ls = 89 + (session - 2015) // 2
    mates = dict(MATES.get(session) or {})
    mates.update({v: k for k, v in list(mates.items())})
    laws = [r for r in recs if r.get("stage") == 5 and OM.is_omnibus(r, "mn")]
    by = {n: r for r in recs for n in r.get("nums") or []}
    senate = []
    for y in (session, session + 1):
        try:
            senate += json.loads(F.request(f"{F.SENATE}/api/billsummary/year/bill/{y}", f"Senate summaries {y}") or b"").get("summaries") or []
        except (ValueError, AttributeError):
            print(f"mn {session}: the Senate's summaries of {y} couldn't be listed", flush=True)
            return None
    found, read = {}, []
    for part in (0, 1):
        want = {}
        for r in laws:
            n, sp = _special(r["nums"][0])
            if sp != part:
                continue
            want[n] = r
            m = mates.get(r["nums"][0])
            if m:
                want[_special(m)[0]] = by.get(m) or {"nums": [m], "title": (MATE_TITLES.get(session) or {}).get(m, ""), "stage": 0}
        if not want:
            continue
        folder = os.path.join(scratch, f"{session}-{part}")
        for sub in ("bills", os.path.join("summaries", "house"), os.path.join("summaries", "senate")):
            os.makedirs(os.path.join(folder, sub), exist_ok=True)

        def status(r):
            mate = _special(mates.get((r.get("nums") or [""])[0]) or "")[0]
            day = _law_day(r)
            return {"DESCRIPTION": r.get("title") or "", "SESSION_YEAR": session,
                    "LAW_NUMBER": str(r.get("chapter") or (1 if r.get("stage") in (5, 6) else "")),
                    "ACTIONS": [{"ACTION_DATE": day}] if day else [], "COMPANION_TYPE": mate[:2], "COMPANION_NUMBER": mate[2:]}
        # (Every regular record, for the cited bills' descriptions; then this part's laws and their companions.)
        for r in recs:
            for n in r.get("nums") or []:
                if not _special(n)[1]:
                    F.save(status(r), os.path.join(folder, "bills", f"{n}.json"))
        for n, r in want.items():
            F.save(status(r), os.path.join(folder, "bills", f"{n}.json"))
        tag = str(ls) if not part else f"{ls}-{session}-{part}"
        hrd = {}
        for which in ("AllHF", "AllSF"):
            page = F.text_of(F.request(f"{F.HOUSE}/hrd/billsum.aspx?ls={tag}&filter={which}", f"{tag} House Research {which}"))
            if page is None:
                print(f"mn {session}: House Research's list {tag} {which} couldn't be read", flush=True)
                return None
            for href in re.findall(r'href="([^"]*/hrd/bs/[^"]+\.pdf)"', page, re.I):
                name = os.path.splitext(href.rsplit("/", 1)[-1])[0].lower()
                m = re.match(r"(hf|sf)0*(\d+)$", name)
                if m and f"{m.group(1).upper()}{m.group(2)}" in want:
                    hrd[name] = {"bill": f"{m.group(1).upper()}{m.group(2)}", "url": F.urllib.parse.urljoin(F.HOUSE, href)}
        sen = {}
        for e in senate:
            b = (e.get("bill_type") or "").replace(".", "").upper() + str(e.get("bill_number") or "").lstrip("0")
            if e.get("make_public") == "Y" and e.get("ls_year") == ls and (e.get("ss_number") or 0) == part \
                    and e.get("upload_name") and b in want and (not part or e.get("ss_year") == session):
                sen[str(e["id"])] = e
        for name, e in sorted(hrd.items()):
            text = F.pdf_text(F.request(e["url"], f"{session} House Research {name}"))
            if text is None:
                print(f"mn {session}: {e['url']} couldn't be read", flush=True)
                return None
            with open(os.path.join(folder, "summaries", "house", f"{name}.txt"), "w") as f:
                f.write(text)
            read.append(e["url"])
        for sid, e in sorted(sen.items()):
            b = (e.get("bill_type") or "").replace(".", "").upper() + str(e.get("bill_number") or "")
            path = f"chapter/{e['ss_year']}/{e['ss_number']}" if e.get("is_act") == "Y" else f"bill/{e['ss_year']}/{e['ss_number']}/{b}"
            url = f"{F.ASSETS}/summ/{path}/{F.urllib.parse.quote(e.get('upload_name') or '')}"
            text = F.pdf_text(F.request(url, f"{session} Senate summary {sid}"))
            if text is None:
                print(f"mn {session}: {url} couldn't be read", flush=True)
                return None
            with open(os.path.join(folder, "summaries", "senate", f"{sid}.txt"), "w") as f:
                f.write(text)
            read.append(url)
        F.save(hrd, os.path.join(folder, "hrd.json"))
        F.save(sen, os.path.join(folder, "senate_summaries.json"))
        lawset = {r["nums"][0] for r in want.values() if r.get("stage") == 5}
        for c, v in FD.part_of_cited(folder).items():
            # (A special session's law as the light file numbers it: the 2019 First Special Session's HF 3 is "HFS3".)
            n = f"{v[0][:2]}{chr(ord('S') + part - 1)}{v[0][2:]}" if part else v[0]
            # (A companion's summary names the companion, one record with the law in the full sessions: the law's number.)
            if n not in lawset and mates.get(n) in lawset:
                n = mates[n]
            v = [n, v[1].replace(" names it", f" ({ORD.get(part)} Special Session) names it") if part else v[1], v[2]]
            found.setdefault(c, v)  # (a regular session's law first)
    for c in NOT_CITED.get(session) or {}:
        found.pop(c, None)
    known = LS.load("mn", session)
    known["cited"] = found
    known["citedRead"] = sorted(read)
    LS.save("mn", session, known)
    print(f"mn {session}: {len(laws)} omnibus laws, {len(read)} summaries read, {len(found)} bills cited", flush=True)
    return found


if __name__ == "__main__":
    import tempfile
    for s in [int(a) for a in sys.argv[1:] if a.isdigit()] or SESSIONS:
        with tempfile.TemporaryDirectory(prefix=f"mn-cited-{s}-") as tmp:
            cited(s, tmp, force="--force" in sys.argv)


# 2020's seven special sessions (2026-12-10), the laws and vetoes of each as settle()'s specials() adds the first years':
# the session laws' list and each bill's status record. Their numbers repeat 2019's special session's, so they're
# numbered on from it (xs 2 to 8, the Legislature's second to eighth: "HFXB1", states/special.py), and their titles name
# the month. Each links its law.
SPECIALS = [2019]
SPECIALS_SOURCE = "the Revisor of Statutes' session laws and bill status records (www.revisor.mn.gov, api.revisor.mn.gov)"
MONTHS_2020 = ["June", "July", "August", "September", "October", "November", "December"]


def special_records(session, data, P):
    import html
    from states import light_settle as LS, special as SP
    recs = []
    for k in range(1, 8):
        page = LS.get(f"https://www.revisor.mn.gov/laws/2020/{k}/")
        if page is None:
            return None
        for row in _laws_page(page):
            kind, n = re.match(r"([HS]F)(\d+)$", row["bill"]).groups()
            xml = LS.get(f"https://api.revisor.mn.gov/bills/v1/91/2020/{k}/{kind}/{n}/")
            if not xml:
                return None
            o = _revisor(xml) or {}
            desc = re.search(r"<DESCRIPTION>(.*?)</DESCRIPTION>", xml, re.S)
            author = re.search(r"<MEMBER_NAME>(.*?)</MEMBER_NAME>", xml, re.S)
            days = sorted(re.findall(r"<ACTION_DATE>(\d{4}-\d\d-\d\d)", xml))
            title = html.unescape(" ".join((desc.group(1) if desc else row["bill"]).split()))
            r = LS.record(P, row["bill"], f"{title} ({MONTHS_2020[k - 1]} 2020 special session)", 6 if row["veto"] == "FULL" else 5,
                          o.get("day") or (days[-1] if days else ""), " ".join((author.group(1) if author else "").split()),
                          None, days[0] if days else "")
            r["base"], r["prev"] = list(r["nums"]), set()
            for v in r["vers"]:
                v["link"] = f"https://www.revisor.mn.gov/laws/2020/{k}/Session+Law/Chapter/{row['chapter']}/"
            SP.mark([r], k + 1)
            recs.append(r)
    return recs, {}, ["the seven special sessions of 2020"]

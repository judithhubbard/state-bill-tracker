"""Light history for TX (states/light.py, states/LIGHT.md): the 86th Legislature's regular session (2019) only: Open States lists no 85th regular session (2017), and the Legislature's FTP is one file a bill (10,000-12,000 a session). From Open States' bulk session files
(states/openstates_records.py; public domain), one download a session, named by the owner in states/tx/light_bulk.json.

"What it does" (2026-11-29, `what()`): the bill analyses on the Legislature's FTP site, as states/tx/texts.py reads them for
the full sessions (the House Research Organization's "Background and Purpose", the Senate Research Center's "Statement of
Intent"), found from the FTP's own folder listings (analysis/html/<kind>/<group>/, about 80 listings) instead of each
bill's history file: the latest analysis of each bill that has one (about 3,500 in 2019; HB00010H.htm the House
committee's, E engrossed, S the Senate committee's, F enrolled), an earlier one when the latest says nothing. Six at a
time, as texts.py: the listings and 400 bills took 8.5 minutes here, so about an hour a session; allow 1-3 hours on
GitHub. Each analysis is kept as it's read (states/light_cache.py), so a run that stops resumes.
    python3 states/light.py --what tx 2019"""
import re, subprocess, time
from states import openstates_records as O
from states import legiscan_records as LR

SOURCE = O.SOURCE
# LegiScan's datasets (states/legiscan_records.py, CC BY 4.0) for the years no Open States file has (2026-11-30).
LEGISCAN = {2015, 2017}
SESSIONS = [2015, 2017, 2019]


def source(session):
    return LR.SOURCE if session in LEGISCAN else SOURCE
FTP = "ftp://ftp.legis.state.tx.us/bills"
KINDS = ["house_bills", "senate_bills", "house_joint_resolutions", "senate_joint_resolutions"]
# A bill's analyses in the order they're written: its own house's committee, engrossed, the other house's committee,
# enrolled.
ORDER = {"H": "HESF", "S": "SEHF"}


def fetch(session, data):
    if session in LEGISCAN:
        return LR.fetch("tx", session, data)
    return O.fetch("tx", session, data)


def records(session, data, P):
    if session in LEGISCAN:
        return LR.records("tx", session, data, P)
    return O.records("tx", session, data, P)


def names(url):
    """The file and folder names of an FTP folder (curl --list-only): [] when there's no such folder, None when the
    server didn't answer."""
    for attempt in range(4):
        r = subprocess.run(["curl", "-sS", "--max-time", "300", "--list-only", url + "/"], capture_output=True)
        if r.returncode == 0:
            return [x.strip() for x in r.stdout.decode("utf-8", "replace").splitlines() if x.strip()]
        if r.returncode in (9, 19, 78):  # no such folder
            return []
        time.sleep(5 * (attempt + 1))
    return None


def analyses(session):
    """Bill ("HB10") -> the addresses of its analyses, latest first; {} when a listing couldn't be read (a partial list
    would pass for a whole one)."""
    from states.tx import profile as P
    base = f"{FTP}/{P.code_of(session)}/analysis/html"
    out = {}
    for kind in KINDS:
        groups = names(f"{base}/{kind}")
        if groups is None:
            return {}
        for group in groups:
            files = names(f"{base}/{kind}/{group}")
            if files is None:
                return {}
            for f in files:
                m = re.match(r"([HS])(B|JR)0*(\d+)([A-Z])\.htm$", f, re.I)
                if not m:
                    continue
                key = f"{m.group(1).upper()}{m.group(2).upper()}{m.group(3)}"
                out.setdefault(key, []).append((m.group(4).upper(), f"{base}/{kind}/{group}/{f}"))
    rank = lambda key, v: ORDER[key[0]].find(v) if v in ORDER[key[0]] else -1
    return {k: [u for v, u in sorted(vs, key=lambda x: rank(k, x[0]), reverse=True)] for k, vs in out.items()}


def what(session, scratch, only=None):
    """{bill: the latest analysis's statement} for the session (`only`: a set of bills, for a sample); None until all
    but a few are read (each kept in the scratch folder, so the next run goes on: states/light_cache.py)."""
    # (LegiScan's sessions too, 2026-12-01: their description is the title again, or close to it; states/light.py's
    # add_what() replaces a `what` that only restates the title.)
    from states.tx import texts as T
    from states import light_cache
    urls = analyses(session)
    if not urls:
        print(f"tx {session}: the FTP's analysis folders couldn't be listed", flush=True)
        return None
    if only is not None:
        urls = {k: v for k, v in urls.items() if k in only}

    def one(us):
        for u in us[:2]:  # the latest, else the one before when the latest says nothing
            page = T.get(u)
            if page is None:
                return None
            text = T.statement(page)
            if text:
                return text
        return ""

    got = light_cache.read(scratch, f"tx-{session}-analyses", urls, one, threads=6, label=f"tx {session} analyses")
    return None if got is None else {k: v for k, v in got.items() if v}


# ---- Bills Open States leaves at the governor's desk (2026-11-30, states/light_settle.py): 132 of 2019. Most are local
# bills whose "Transmitted to the Governor" line (S825, H8xx) is the notice the constitution requires for local bills,
# sent before the bill is even referred (SB 2498: transmitted April 1, 2019, the day it went to committee, where it died),
# which Open States reads as delivery. The Legislature's own history file for each (the FTP's billhistory/<kind>/<group>/
# "SB 2498.xml", as the full sessions read: one request a bill) is read with convert.py's own reader, and its codes decide:
# E015 sent, E020/E030 signed, E025 filed without signature, E035 vetoed.
FOLDER = {"HB": "house_bills", "SB": "senate_bills", "HJR": "house_joint_resolutions", "SJR": "senate_joint_resolutions"}


def history_url(session, bill):
    from states.tx import profile as P
    m = re.match(r"([HS](?:B|JR))(\d+)$", bill)
    kind, n = m.group(1), int(m.group(2))
    lo = n // 100 * 100
    return f"{FTP}/{P.code_of(session)}/billhistory/{FOLDER[kind]}/{kind}{max(lo, 1):05d}_{kind}{lo + 99:05d}/{kind}%20{n}.xml"


def settle(session, recs, data):
    from states import light_settle as LS
    if session in LEGISCAN:
        return
    wait = LS.waiting(recs)
    # (Every law and veto too, 2026-12-01: Open States' outcomes checked against the Legislature's own histories. The
    # 1,429 bills it shows as laws or vetoes are exactly the bills with an enrolled text on the FTP (billtext/html/.../
    # HB00001F.htm: 1,398, all of them among the 1,429; the other 31 are HB 1500-1599, a folder with no enrolled texts).)
    decided = [r for r in recs if r.get("stage") in (5, 6) and "const" not in (r.get("topics") or [])]
    if not wait and not decided:
        return
    known = LS.load("tx", session)
    known["source"] = "the Texas Legislature's bill histories (ftp.legis.state.tx.us/bills/<session>/billhistory/)"
    todo = [b for r in wait + decided for b in r.get("nums") or [] if b not in known["bills"]]
    if todo:
        import importlib, os
        from states.tx import profile as P
        folder = os.path.join(data, P.code_of(session), "billhistory")
        os.makedirs(folder, exist_ok=True)
        # (Fifty files a connection: one curl a file took about 7 seconds each, most of it the FTP login.)
        pairs = [(b, re.match(r"([HS](?:B|JR))(\d+)$", b)) for b in todo]
        pairs = [(b, m) for b, m in pairs if m]
        for i in range(0, len(pairs), 50):
            args = []
            for b, m in pairs[i:i + 50]:
                if not os.path.exists(os.path.join(folder, f"{m.group(1)} {m.group(2)}.xml")):
                    args += ["-o", os.path.join(folder, f"{m.group(1)} {m.group(2)}.xml"), history_url(session, b)]
            for attempt in range(4):
                if not args:
                    break
                subprocess.run(["curl", "-sS", "--max-time", "600"] + args, capture_output=True)
                args = [x for j in range(0, len(args), 3) for x in args[j:j + 3] if not os.path.exists(args[j + 1])]
                time.sleep(5 * (attempt + 1) if args else 0.5)
        C = importlib.import_module("states.tx.convert")
        real = P.DATA
        P.DATA = data
        try:
            hist = C.bills(session)
        finally:
            P.DATA = real
        for b, h in hist.items():
            acts = h["actions"]
            stage = C.stage_of(b, acts)
            day = lambda *codes: next((d for d, hh, n, _, _ in reversed(acts) if (hh, n) in codes), "")
            passed = {x: stage >= 3 or any(hh == x and C.decode(hh, n, desc).startswith("PASSED")
                                           for _, hh, n, desc, _ in acts) for x in ("H", "S")}
            last = acts[-1] if acts else ("", "", 0, "", "")
            known["bills"][b] = {"stage": stage, "passedS": passed["S"], "passedA": passed["H"],
                                 "day": day(("E", 20), ("E", 25), ("E", 30)) if stage == 5 else
                                        day(("E", 35)) if stage == 6 else "",
                                 "why": f"{last[0]} {last[1]}{last[2]:03d} {last[3]}".strip()}
        LS.save("tx", session, known)
    # (A record that is two companions takes the further one's outcome.)
    for r in wait:
        got = [known["bills"][b] for b in r.get("nums") or [] if b in known["bills"]]
        if got:
            known["bills"][r["nums"][0]] = max(got, key=lambda o: (o["stage"] in (5, 6), o["stage"]))
    odd = [(r["nums"][0], r["stage"], known["bills"][r["nums"][0]]["stage"]) for r in decided
           if r["nums"][0] in known["bills"] and known["bills"][r["nums"][0]]["stage"] != r["stage"]]
    if odd:
        print(f"tx {session}: {len(odd)} laws and vetoes whose own history says otherwise: {odd[:20]}", flush=True)
    LS.report("tx", session, recs, LS.apply("tx", session, recs, known, every=True))
    journal_check(session, recs, data, known)


# ---- The vetoes against the House and Senate journals (2026-12-03): every journal day of the session, read once at
# journals.py's own addresses (a second apart), for the governor's messages and proclamations ("do hereby disapprove and
# veto House Bill No. 353", convert.py's journal_vetoes()) and any other line naming a bill and a veto (the House
# Journal's list of bills vetoed after the session, without text). What was found is kept in the outcomes file
# ("journals"), so it's read once; each veto the records and the journals disagree on is printed.
_BILL = re.compile(r"\b(?:(House|Senate) (Bill|Joint Resolution)(?: No\.)? ?(\d+)|([HS])\.? ?(B|J\.? ?R)\.? ?(\d+))\b")


def _bills_in(line):
    out = []
    for m in _BILL.finditer(line):
        if m.group(1):
            out.append(f"{m.group(1)[0]}{'B' if m.group(2) == 'Bill' else 'JR'}{int(m.group(3))}")
        else:
            out.append(f"{m.group(4)}{'B' if m.group(5) == 'B' else 'JR'}{int(m.group(6))}")
    return out


def journal_check(session, recs, data, known):
    import glob, importlib, os
    from datetime import date, timedelta
    from states import light_settle as LS
    from states.tx import profile as P
    from states.tx import journals as J
    if "journals" not in known:
        code = P.code_of(session)
        folder = os.path.join(data, code, "journals")
        os.makedirs(os.path.join(folder, "senate"), exist_ok=True)
        day, misses, house = 1, 0, 0
        while misses < 6:
            if J.fetch(code, day, os.path.join(folder, f"DAY{day:02d}.HTM")):
                misses, house = 0, house + 1
            else:
                misses += 1
            day += 1
            time.sleep(1)
        senate, d = 0, date(session, 1, 1)
        while d <= date(session, 6, 30):
            md = d.isoformat()[5:]
            for extra in ("", "1", "2", "3"):
                path = os.path.join(folder, "senate", f"{md}{'-' + extra if extra else ''}.HTM")
                url = J.SURL.format(code=code.lower(), CODE=code, md=md).replace("-F.HTM", f"-F{extra}.HTM")
                r = subprocess.run(["curl", "-sS", "-w", "%{http_code}", "-o", path, "--max-time", "120", url],
                                   capture_output=True, text=True)
                time.sleep(1)
                if r.stdout.strip() != "200":
                    if os.path.exists(path):
                        os.remove(path)
                    break
                senate += 1
            d += timedelta(1)
        if house < 20 or senate < 20:
            print(f"tx {session}: journals unreadable ({house} House days, {senate} Senate days); not checked", flush=True)
            return
        C = importlib.import_module("states.tx.convert")
        real = P.DATA
        P.DATA = data
        try:
            C._VETOES.pop(session, None)
            messages = C.journal_vetoes(session)
        finally:
            P.DATA = real
        mentions = {}
        for path in sorted(glob.glob(os.path.join(folder, "*.HTM")) + glob.glob(os.path.join(folder, "senate", "*.HTM"))):
            name = os.path.relpath(path, folder)
            for line in C._journal_text(path).split("\n"):
                if re.search(r"\bveto", line, re.I) and len(line) < 600:
                    for b in _bills_in(line):
                        mentions.setdefault(b, [])
                        if len(mentions[b]) < 3:
                            mentions[b].append(f"{name}: {line[:300]}")
        known["journals"] = {"source": f"journals.house.texas.gov/hjrnl/{code.lower()}/html/, journals.senate.texas.gov/"
                                       f"sjrnl/{code.lower()}/html/", "houseDays": house, "senateDays": senate,
                             "messages": {b: m.get("day") for b, m in sorted(messages.items())},
                             "mentions": dict(sorted(mentions.items()))}
        LS.save("tx", session, known)
    j = known["journals"]
    vetoed = {b for r in recs if r.get("stage") == 6 for b in (r.get("nums") or [])[:1]}
    every = {b for r in recs if r.get("stage") == 6 for b in r.get("nums") or []}
    msgs = set(j["messages"])
    print(f"tx {session}: {len(vetoed)} vetoes in the records; {len(msgs)} veto messages in the journals "
          f"({j['houseDays']} House days, {j['senateDays']} Senate days); {len(j['mentions'])} bills named beside a veto",
          flush=True)
    print(f"   vetoed, no message in the journals: {sorted(b for b in vetoed if not (set(next(r['nums'] for r in recs if r['nums'][0] == b)) & msgs))}", flush=True)
    print(f"   a message in the journals, not vetoed in the records: {sorted(msgs - every)}", flush=True)
    for b, lines in j["mentions"].items():
        if b not in every:
            for x in lines:
                print(f"   (not vetoed) {b}: {x}", flush=True)


# The 2017 special session (2026-12-10), from the Legislature's FTP, which answers GitHub only: the histories of the
# bills and joint resolutions, about a second a file. (2021's three are full ones: states/tx/convert.py's SPECIALS_FROM.)
SPECIALS = [2017]
SPECIALS_SOURCE = "the Texas Legislature's bill histories (ftp.legis.state.tx.us/bills/<session>/billhistory/)"


def specials(session, data):
    import glob, os, sys
    from states import special as SP
    from states.tx import profile as P
    saved = sys.argv
    sys.argv = [saved[0], str(session)]
    try:
        from states.tx import fetch as F
    finally:
        sys.argv = saved
    P.DATA = data
    leg, out = (session - 1847) // 2, []
    for k in range(1, 10):
        code = f"{leg}{k}"
        if not F.listing(f"{FTP}/{code}/billhistory")[1]:
            break
        F.session(code)
        if not os.path.exists(os.path.join(data, code, "complete")) or not glob.glob(os.path.join(data, code, "billhistory", "*.xml")):
            return None
        out.append(SP.Special(session, k, code))
    return out or None

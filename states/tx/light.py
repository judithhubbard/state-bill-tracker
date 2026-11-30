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
    if session in LEGISCAN:
        return {}  # (LegiScan's description is the record's own "What it does")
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

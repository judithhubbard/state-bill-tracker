"""Rhode Island's light history (states/light.py, states/LIGHT.md): the yearly sessions before the shared window
(2015-2022), each from its LegiScan dataset (states/legiscan_light.py: one getDataset each, CC BY 4.0). Contacts are left
out.

"What it does" (2026-11-29, `what()`): each bill's text as introduced, on the General Assembly's own file server
(webserver.rilegislature.gov/BillText/BillText<yy>/HouseText<yy>/H5100.pdf; no robots.txt, as STATE.oldBillUrl()
links), ends with "EXPLANATION BY THE LEGISLATIVE COUNCIL OF AN ACT RELATING TO ... *** This act would ...": that
paragraph, without its stock last sentence ("This act would take effect upon passage."), is the record's `what`. One
request a record (its first number; the companion's only when the first has no text or no explanation), a second apart,
no LegiScan queries. Local acts (bonds, charters) and solemnization bills have no explanation. Each answer is kept in
$LIGHT_KEEP/ri-what/<session>.json (else ~/.cache/statebilltracker/), so a run stopped partway goes on from there.
`python3 states/light.py --what ri [SESSION ...]` adds it to the files already written (about 1,500 requests, 35-45
minutes a session: on GitHub, light-history.yml with what=true)."""
import gzip, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
from states import legiscan_light as LL
from states import window as W

SOURCE = "LegiScan datasets (api.legiscan.com, CC BY 4.0)"
SESSIONS = LL.sessions_from(2015, W.first_year())

REAL = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ri"))
SERVER = "https://webserver.rilegislature.gov/BillText/BillText{yy}/{house}Text{yy}/{h}{n:0>4}.pdf"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
PAUSE = 1.0
# The explanation's stock closing: when the act takes effect (it says nothing about what the bill does).
TAKES_EFFECT = re.compile(r"\s*This (?:act|article|resolution|joint resolution)(?: and the [^.]{0,60})? (?:would|shall) "
                          r"take effect[^.]*\.\s*$", re.I)


def fetch(session, data):
    return LL.fetch("ri", session, data)


def url(num, session):
    m = re.match(r"([HS])(\d+)$", num)
    if not m:
        return None
    yy = f"{session % 100:02d}"
    return SERVER.format(yy=yy, house="House" if m.group(1) == "H" else "Senate", h=m.group(1), n=m.group(2))


def explanation(text):
    """The Legislative Council's explanation from a bill's text (pdftotext's plain output), as one paragraph; "" when
    the text has none."""
    m = re.search(r"EXPLANATION\s+BY\s+THE\s+LEGISLATIVE\s+COUNCIL\b(.*)", text, re.S)
    if not m:
        return ""
    rest = m.group(1)
    star = rest.find("***")
    if star < 0:
        return ""
    lines = []
    for line in rest[star + 3:].splitlines():
        s = line.strip()
        if re.match(r"=+$", s) or re.match(r"LC\d{3,}(?:/\w+)*(?:\s|$)", s):
            break
        if not s or re.fullmatch(r"\d{1,2}", s) or re.match(r"Page \d+ of \d+$", s):
            continue
        lines.append(re.sub(r"^\d{1,2}\s+", "", s))
    out = re.sub(r"\s+", " ", " ".join(lines)).strip()
    return TAKES_EFFECT.sub("", out).strip()


def pdf_text(raw):
    """pdftotext's plain text of a PDF (bytes); "" if it can't be read."""
    d = tempfile.mkdtemp(prefix="ri-text-")
    try:
        p = os.path.join(d, "bill.pdf")
        open(p, "wb").write(raw)
        r = subprocess.run(["pdftotext", "-enc", "UTF-8", p, "-"], capture_output=True, timeout=60)
        return r.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return ""
    finally:
        shutil.rmtree(d, ignore_errors=True)


LAST = [0.0]


def get(u):
    """The file's bytes; None when the server has no such file; False after three failures."""
    for attempt in range(3):
        wait = PAUSE - (time.time() - LAST[0])
        if wait > 0:
            time.sleep(wait)
        LAST[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(10 * (attempt + 1))
        except OSError:
            time.sleep(10 * (attempt + 1))
    return False


def groups(session, scratch):
    """Each record's numbers: from the light file already written, else from the scratch folder's LegiScan bills (a
    first run: each number on its own)."""
    try:
        with gzip.open(os.path.join(REAL, f"light_{session}.json.gz"), "rt", encoding="utf-8") as f:
            return [r["nums"] for r in json.load(f)["bills"] if r.get("nums")]
    except (OSError, ValueError, KeyError):
        pass
    import glob
    out = []
    for p in sorted(glob.glob(os.path.join(scratch or "", "legiscan", "*", "bill", "*.json"))):
        n = os.path.basename(p)[:-5]
        if re.match(r"[HS]\d+$", n):
            out.append([n])
    return out


def store(session):
    base = os.environ.get("LIGHT_KEEP") or os.path.expanduser("~/.cache/statebilltracker")
    os.makedirs(os.path.join(base, "ri-what"), exist_ok=True)
    return os.path.join(base, "ri-what", f"{session}.json")


def what(session, scratch=None, sample=None):
    """{bill number: the Legislative Council's explanation} for the session's records. `sample` (a list of records'
    numbers) reads only those (test/issues: the recall measurement)."""
    if not shutil.which("pdftotext"):
        print("ri: no pdftotext; explanations not read", flush=True)
        return {}
    path = store(session)
    try:
        kept = json.load(open(path))
    except (OSError, ValueError):
        kept = {}
    todo = sample if sample is not None else groups(session, scratch)
    asked = failed = 0
    try:
        for nums in todo:
            if any(kept.get(n) for n in nums):
                continue
            for n in nums:
                if n in kept:
                    continue
                u = url(n, session)
                if not u:
                    continue
                raw = get(u)
                asked += 1
                if raw is False:
                    failed += 1
                    break
                kept[n] = explanation(pdf_text(raw)) if raw else ""
                if kept[n]:
                    break
            if asked and asked % 50 == 0:
                json.dump(kept, open(path, "w"))
                print(f"ri {session}: {asked} texts read, {sum(1 for v in kept.values() if v)} explanations", flush=True)
    finally:
        json.dump(kept, open(path, "w"))
    print(f"ri {session}: {asked} requests ({failed} failed); {sum(1 for v in kept.values() if v)} explanations kept",
          flush=True)
    return {n: t for n, t in kept.items() if t}


if __name__ == "__main__" and len(sys.argv) > 1:
    # python3 states/ri/light.py FILE.pdf: the explanation a text gives (a check of the reader; no requests).
    print(explanation(pdf_text(open(sys.argv[1], "rb").read())))

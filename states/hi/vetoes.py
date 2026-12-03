#!/usr/bin/env python3
"""Hawaii governor's veto messages, from the Legislature's own mirror, data.capitol.hawaii.gov (its IT's permission,
2026-12-01: states/hi/NOTES.md). Each veto's history line names the governor's message: "Vetoed on 07-07-23 - Returned
from the Governor without approval (Gov. Msg. No. 1371)."; a budget's "Vetoed on 06/27/2025 (Gov. Msg. No. 1345),
line-item appropriations veto." Each message is a PDF at /sessions/session<year>/bills/GM<number>_.PDF (the year of the
veto: numbers restart each year), with a text layer: a cover letter to the presiding officers, then the "STATEMENT OF
OBJECTIONS TO HOUSE BILL NO. 1088" (whole vetoes and line-item vetoes alike), then the bill itself (a budget's runs to
hundreds of pages, so only the first pages are kept).

fetch() reads each message named by a veto line of the saved histories (Open States' copy, data/hi/<year>/bills/, and
capitol.py's, data/hi/capitol/<year>/bills/) once, one request at a time, 2 seconds apart, the User-Agent naming
statebilltracker.org, stopping at a 403 or 429 (as capitol.py does), into data/hi/vetoes/<year>/GM<n>.txt (pdftotext
-layout, the first 15 pages). A message not posted yet (a 404) is asked again on later runs, so new vetoes are read as
their lines arrive. Never holds the run back. messages(year) -> {"HB1088": {"text", "url", "kind"}}: the statement's
reasons, without its opening ("Pursuant to Section 16 of Article III of the Constitution of the State of Hawai'i, I am
returning herewith, without my approval, House Bill No. 1088, entitled ...") and from there to "Respectfully,".

Usage: python3 states/hi/vetoes.py [year ...]   (states.json runs it after fetch.py)
"""
import glob, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states import letters as L

HOST = "https://data.capitol.hawaii.gov"
DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data", "hi"))
FOLDER = os.path.join(DATA, "vetoes")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
DELAY = 2.0
PAGES = 15
GM = re.compile(r"Gov\. Msg\. (?:No\.|#)\s*(\d+)")
VETO_LINE = re.compile(r"^Vetoed\b")
_last = [0.0]


class Stop(Exception):
    pass


def url(year, n):
    return f"{HOST}/sessions/session{year}/bills/GM{n}_.PDF"


def path(year, n):
    return os.path.join(FOLDER, str(year), f"GM{n}.txt")


def us_day(t, fallback):
    m = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{2}|\d{4})\b", t)
    if not m:
        return fallback
    y = int(m.group(3))
    return f"{y + 2000 if y < 100 else y}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"


def named():
    """{(year, gm)} for every veto line in the saved histories."""
    out = set()
    for f in glob.glob(os.path.join(DATA, "[0-9]" * 4, "bills", "*.json")) + \
            glob.glob(os.path.join(DATA, "capitol", "[0-9]" * 4, "bills", "*.json")):
        try:
            b = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for a in b.get("actions") or []:
            t = (a.get("description") or "").strip()
            m = GM.search(t)
            if m and VETO_LINE.match(t):
                out.add((int(us_day(t, a.get("date") or "")[:4]), int(m.group(1))))
    return out


def _get(u):
    wait = _last[0] + DELAY - time.time()
    if wait > 0:
        time.sleep(wait)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT}), timeout=120) as r:
            data = r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise Stop(f"{e.code} from the server")
        return b"" if e.code == 404 else None
    except (urllib.error.URLError, OSError):
        return None
    finally:
        _last[0] = time.time()
    return data


def fetch(minutes=8):
    if not shutil.which("pdftotext"):
        print("veto messages: no pdftotext")
        return
    stop = time.time() + minutes * 60
    todo = sorted((k for k in named() if not os.path.exists(path(*k))), reverse=True)
    got = 0
    try:
        for year, n in todo:
            if time.time() > stop:
                break
            data = _get(url(year, n))
            if not data or data[:5] != b"%PDF-":
                continue  # (not posted yet, or failed: asked again next run)
            t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-l", str(PAGES), "-", "-"], input=data,
                               capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
            os.makedirs(os.path.dirname(path(year, n)), exist_ok=True)
            with open(path(year, n) + ".tmp", "w", encoding="utf-8") as f:
                f.write(t)
            os.replace(path(year, n) + ".tmp", path(year, n))
            got += 1
    except Stop as e:
        print(f"veto messages: stopped ({e})")
    print(f"veto messages: {got} of {len(todo)} new read")


# "STATEMENT OF OBJECTIONS TO HOUSE BILL NO. 1088" (OCR'd headings sometimes space letters out: "NO . 1088").
_HEAD = re.compile(r"STATEMENT\s+OF\s+OBJECTIONS\s+TO\s+(HOUSE|SENATE)\s+BILL\s+NO\s*\.?\s*(\d+)", re.I)
_PAGE_HEAD = re.compile(r"^\s*(?:STATEMENT OF OBJECTIONS|(?:HOUSE|SENATE) BILL NO\.?\s*\d+|Page \d+)\s*$", re.I)
_CLOSE = re.compile(r"^\s*(?:Respectfully|Sincerely|Mahalo)\s*,?\s*$", re.I)
_OPENING = re.compile(r"^(?:Pursuant to|Under) (?:the notice requirement of )?Section 16 of Article (?:I(?:II|ll|Il|lI)|111|Ill|lll)\b", re.I)


def statement(raw):
    """A message's text -> (bill, [paragraphs]) of its statement of objections, or None."""
    m = _HEAD.search(raw)
    if not m:
        return None
    bill = ("HB" if m.group(1).upper() == "HOUSE" else "SB") + str(int(m.group(2)))
    lines = raw[m.end():].split("\n")
    body = []
    for ln in lines[1:]:
        if _CLOSE.match(ln):
            break
        if _PAGE_HEAD.match(ln) or "\f" in ln and not ln.replace("\f", "").strip():
            continue
        body.append(ln.replace("\f", ""))
    # The addressee ("Honorable Members / Thirty-Second Legislature / State of Hawai'i") before the first indented line.
    first = next((i for i, ln in enumerate(body) if re.match(r"\s{6,}\S", ln)), None)
    if first is None:
        return None
    body = body[first:]
    paras = L.paragraphs([(len(x) - len(x.lstrip()), x.strip()) for x in body], indent=6, blanks=False)
    if paras and _OPENING.match(paras[0]) and len(paras) > 1:
        paras = paras[1:]
    return bill, paras


def messages(year):
    """{"HB1088": {"text", "url", "gm"}} for year's saved messages (a later message on the same bill, a correction,
    wins: SB 1102 of 2025's Gov. Msg. No. 1413)."""
    out = {}
    for f in sorted(glob.glob(os.path.join(FOLDER, str(year), "GM*.txt")), key=lambda f: int(re.sub(r"\D", "", os.path.basename(f)))):
        n = int(re.sub(r"\D", "", os.path.basename(f)))
        got = statement(open(f, encoding="utf-8").read())
        if not got:
            continue
        text = L.cut(got[1])
        if text:
            out[got[0]] = {"text": text, "url": url(year, n), "gm": n}
    return out


if __name__ == "__main__":
    try:
        fetch(minutes=float(os.environ.get("HI_VETO_MINUTES") or 8))
    except Exception as e:  # noqa: BLE001  (never holds the run back)
        print(f"veto messages: failed ({type(e).__name__}: {e})")
    if sys.argv[1:]:
        for y in sys.argv[1:]:
            for b, m in messages(int(y)).items():
                print(y, b, m["gm"], m["text"][:150].replace("\n", " | "))

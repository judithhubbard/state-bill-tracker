#!/usr/bin/env python3
"""Washington governor's veto messages, from the governor's veto archive (governor.wa.gov/official-actions/bill-actions/
veto-archive; robots.txt allows it): one list a year, "2025 Veto Messages", each a link to the letter (a text PDF) whose
text is the bill's number ("5167", a "*" after it for "Signed / Partial Veto"); addresses vary
(/sites/default/files/2024-01/2023-Veto-1590.pdf, /2025-05/5167.pdf, /2026-03/VetoLetter-1903.pdf). The letter says
which bill it is ("I am returning herewith, without my approval, Substitute House Bill No. 1590 entitled: ..."; a
partial veto's "without my approval as to Sections 114(11), ..., Engrossed Substitute Senate Bill No. 5167 entitled:").

fetch() reads the archive page at most once a day, then each letter of a year kept (states/window.py's years, from the
first biennium the site shows) once, one request a second, into data/wa/vetoes/<year>/<file>.txt (pdftotext -layout),
with data/wa/vetoes/index.json ({"checked": day, "links": [[year, number, partial, url]]}). Never holds the run back.
messages(year) -> {"HB1590": {"text", "url", "kind": "absolute" | "line-item"}}: the reasons, from after the quoted title
("AN ACT Relating to ...") to "Respectfully submitted,", page headings ("ESSB 5167 / May 20, 2025 / Page 2") left out.

Usage: python3 states/wa/vetoes.py [year ...]
"""
import glob, html, json, os, re, shutil, subprocess, sys, time, urllib.error, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states import letters as L

SITE = "https://governor.wa.gov"
ARCHIVE = f"{SITE}/official-actions/bill-actions/veto-archive"
DATA = os.path.normpath(os.path.join(HERE, "..", "..", "data", "wa"))
FOLDER = os.path.join(DATA, "vetoes")
INDEX = os.path.join(FOLDER, "index.json")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FIRST = 2021  # the first biennium the site keeps for Washington
TODAY = date.today().isoformat()


def _get(u):
    time.sleep(1)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT}), timeout=90) as r:
            return r.read()
    except (urllib.error.URLError, OSError):
        return None


def links(page):
    """The archive page -> [[year, number, partial, url]]."""
    out = []
    for m in re.finditer(r"<dt>\s*(\d{4}) Veto Messages\s*</dt>\s*<dd>(.*?)</dd>", page, re.S):
        for a in re.finditer(r'<a\b[^>]*\bhref="([^"]+\.pdf)"[^>]*>(.*?)</a>\s*(\*?)', m.group(2), re.S | re.I):
            num = re.sub(r"\D", "", html.unescape(re.sub(r"<[^>]+>", "", a.group(2))))
            if num:
                u = a.group(1) if a.group(1).startswith("http") else SITE + a.group(1)
                out.append([int(m.group(1)), int(num), bool(a.group(3)), u])
    return out


def _load():
    try:
        return json.load(open(INDEX, encoding="utf-8"))
    except (OSError, ValueError):
        return {"checked": "", "links": []}


def path(year, u):
    return os.path.join(FOLDER, str(year), re.sub(r"\.pdf$", ".txt", os.path.basename(u), flags=re.I))


def fetch(minutes=6):
    if not shutil.which("pdftotext"):
        print("veto messages: no pdftotext")
        return
    stop = time.time() + minutes * 60
    d = _load()
    if d["checked"] != TODAY:
        page = _get(ARCHIVE)
        got = links(page.decode("utf-8", "replace")) if page else []
        if got:
            d = {"checked": TODAY, "links": got}
            os.makedirs(FOLDER, exist_ok=True)
            json.dump(d, open(INDEX + ".tmp", "w"), indent=0)
            os.replace(INDEX + ".tmp", INDEX)
        else:
            print("veto messages: the archive page didn't load; kept the last list")
    # A letter saved with no text (a scan: the 2022 supplemental budget's, SB 5693) is read again by OCR once the tools
    # are on the runner (states/letters.py; the owner approved OCR for scanned letters on 2026-11-22).
    todo = [x for x in d["links"] if x[0] >= FIRST and (not os.path.exists(path(x[0], x[3]))
                                                          or (L.ocr_ready() and os.path.getsize(path(x[0], x[3])) < 100))]
    n = 0
    for year, num, partial, u in todo:
        if time.time() > stop:
            break
        data = _get(u)
        if not data or data[:5] != b"%PDF-":
            continue
        t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"], input=data, capture_output=True,
                           timeout=120).stdout.decode("utf-8", "replace")
        if len(re.sub(r"\s", "", t)) < 200 and L.ocr_ready():
            got = L.ocr_pdf(data)
            if got and len(re.sub(r"\s", "", got)) >= 200:
                t = OCR_MARK + got
        os.makedirs(os.path.dirname(path(year, u)), exist_ok=True)
        with open(path(year, u) + ".tmp", "w", encoding="utf-8") as f:
            f.write(t)
        os.replace(path(year, u) + ".tmp", path(year, u))
        n += 1
    print(f"veto messages: {len(d['links'])} listed, {n} of {len(todo)} new read")


OCR_MARK = "[read from a scan by OCR]\n"  # the first line of a letter's .txt read by OCR
_BILL = re.compile(r"\b(House|Senate)\s+(?:Joint\s+Memorial\s+|Joint\s+Resolution\s+)?Bill\s+No\.\s*(\d{4})", re.I)
_CLOSE = re.compile(r"^\s*Respectfully(?: submitted)?,?\s*$", re.I)
_FOOT = re.compile(r"P\.O\. Box 40002|www\.governor\.wa\.gov|^\s*STATE OF WASHINGTON\s*$|OFFICE OF (?:THE )?GOVERNOR")
_PAGE = re.compile(r"^\s*Page \d+\s*$", re.I)


def letter(raw):
    """A letter's text -> (bill, [paragraphs]), or None."""
    m = _BILL.search(raw)
    if not m:
        return None
    bill = ("HB" if m.group(1).lower() == "house" else "SB") + m.group(2)
    # The reasons start after the quoted title ("AN ACT Relating to fiscal matters.").
    # (Older letters' quotation marks come out of their font as "³" and "´".)
    q = re.search(r"entitled:?\s*[\"“³]\s*AN ACT.*?[\"”´]", raw[m.start():], re.S | re.I)
    start = m.start() + q.end() if q else raw.find("\n", m.end()) + 1
    lines = raw[start:].replace("\f", "\n").split("\n")
    body = []
    for i, ln in enumerate(lines):
        if _CLOSE.match(ln):
            break
        if _FOOT.search(ln):
            continue
        if _PAGE.match(ln):
            # A continuation page's heading: the bill ("ESSB 5167") and the day above "Page 2".
            k = len(body)
            while k and (not body[k - 1].strip() or re.fullmatch(
                    r"\s*(?:[A-Z0-9 .-]{2,24}\d{4}(?:\s*\S*)?|(?:January|February|March|April|May|June|July|August|"
                    r"September|October|November|December) \d{1,2}, \d{4})\s*", body[k - 1])):
                k -= 1
            del body[k:]
            continue
        # A partial veto's section heading ("Section 114(11), page 11, Administrative Office of the Courts, ...")
        # starts a paragraph.
        if re.match(r"\s*Sections? \d+(?:\(|,| and)", ln) and body and body[-1].strip():
            body.append("")
        body.append(ln)
    return bill, L.wrapped(body)


def messages(year):
    """{"HB1590": {"text", "url", "kind"}} for the letters listed under year."""
    out = {}
    for y, num, partial, u in _load()["links"]:
        if y != year:
            continue
        try:
            raw = open(path(y, u), encoding="utf-8").read()
        except OSError:
            continue
        if raw.startswith(OCR_MARK):  # a scan's stray marks: "_ issues", "| have"
            raw = re.sub(r"(?<= )\|(?= )", "I", re.sub(r"(?m)^[_|]\s+", "", raw))
        got = letter(raw)
        if not got or int(got[0][2:]) != num:
            continue  # (a letter that names another bill first: left out rather than guessed)
        text = L.cut(got[1])
        # The letter's own words decide (the archive stars SB 5017 of 2022, vetoed "in its entirety"); the star when
        # neither phrase is found.
        if re.search(r"without\s+my\s+approval\s+as\s+to", raw[:4000], re.I):
            partial = True
        elif re.search(r"without\s+my\s+approval,|in\s+its\s+entirety", raw, re.I):
            partial = False
        if text:
            out[got[0]] = {"text": text, "url": u, "kind": "line-item" if partial else "absolute"}
            if raw.startswith(OCR_MARK):
                out[got[0]]["ocr"] = True
    return out


if __name__ == "__main__":
    try:
        fetch(minutes=float(os.environ.get("WA_VETO_MINUTES") or 6))
    except Exception as e:  # noqa: BLE001  (never holds the run back)
        print(f"veto messages: failed ({type(e).__name__}: {e})")
    for y in sys.argv[1:]:
        for b, m in messages(int(y)).items():
            print(y, b, m["kind"], m["text"][:150].replace("\n", " | "))

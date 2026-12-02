#!/usr/bin/env python3
"""Idaho governor's veto letters, from the Legislature's own site (legislature.idaho.gov; its robots.txt bars only
WordPress admin pages and calendar views). Each year's Vetoes page, /sessioninfo/<YEAR>/vetoes/, links each letter:
/wp-content/uploads/sessioninfo/2026/legislation/H0674-VetoLtr.pdf (an engrossed bill's "S1359E1-VetoLtr.pdf"). The
letters are scans with no text layer, read once by OCR (states/letters.py's scanned()).

A letter: "Dear Mr. Secretary, I hereby advise you that I have returned without my approval, disapproved, and vetoed the
following House bill, to wit: HOUSE BILL 674 within the time prescribed by law, the same having arrived in the Office of
the Governor at the hour of 12:31 p.m. on March 30, 2026." then the reasons, then "Sincerely, Brad Little". Only the
reasons are kept.

fetch() reads each year's Vetoes page (the current year's daily from January to June, then weekly; earlier years
monthly), then each letter it links that isn't saved yet, once, into data/id/vetoes/<year>/<H674>.json; a request a
second, a few minutes a run at most, never holding the run back. messages(year) reads them: {"H674": {"text", "url",
"ocr"}}.

Usage: python3 states/id/vetoes.py [year ...]   (FETCH=1 to read the pages first)
"""
import json, os, re, sys, time, urllib.error, urllib.request
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states import window as W
from states.id import profile as P

SITE = "https://legislature.idaho.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FOLDER = os.path.join(P.DATA, "vetoes")
INDEX = os.path.join(FOLDER, "index.json")
LINK = re.compile(r'href="(https://legislature\.idaho\.gov/wp-content/uploads/sessioninfo/(\d{4})/legislation/'
                  r'((?:HJR|SJR|H|S)0*\d+)(?:E\d+)?-VetoLtr\.pdf)"', re.I)


class Refused(Exception):
    pass


def _get(url):
    time.sleep(1)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429):
            raise Refused(f"HTTP {e.code}")
        return None
    except (urllib.error.URLError, OSError):
        return None


def _load():
    try:
        return json.load(open(INDEX, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(d):
    os.makedirs(FOLDER, exist_ok=True)
    with open(INDEX + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(INDEX + ".tmp", INDEX)


def bill(key):
    """'H0674' -> 'H674'."""
    m = re.match(r"([A-Z]+)0*(\d+)", key.upper())
    return f"{m.group(1)}{int(m.group(2))}"


def fetch(years=None, minutes=3, today=None):
    today = today or date.today()
    if not L.ocr_ready():
        print("veto letters: pdftoppm or tesseract isn't installed; skipped", flush=True)
        return
    years = years or W.years()
    stop = time.time() + minutes * 60
    index = _load()
    got = pages = 0
    try:
        for year in sorted(years, reverse=True):
            x = index.setdefault(str(year), {"letters": {}})
            every = (1 if today.month <= 6 else 7) if year == today.year else 30
            if not x.get("checked") or x["checked"] <= (today - timedelta(days=every)).isoformat():
                if time.time() > stop:
                    break
                page = _get(f"{SITE}/sessioninfo/{year}/vetoes/")
                pages += 1
                if page:
                    for url, y, key in LINK.findall(page.decode("utf-8", "replace")):
                        if int(y) == year:
                            x["letters"][bill(key)] = url
                    x["checked"] = today.isoformat()
                    _save(index)
            for b, url in sorted(x["letters"].items()):
                if time.time() > stop:
                    break
                if os.path.exists(os.path.join(FOLDER, str(year), f"{b}.json")):
                    continue
                got += L.scanned(os.path.join(FOLDER, str(year)), b, url, _get) is not None
    except Refused as e:
        print(f"veto letters: {e}; stopping for this run", flush=True)
    _save(index)
    print(f"veto letters: {pages} pages read, {got} letters read", flush=True)


_START = r"arrived in the Office of the Governor|within the time prescribed by law"


def clean(raw):
    """OCR text before ocr_letter(): the letterhead's footer ("State Capitol © Boise, IDAHO 83720 © (208) 334-2100",
    read differently on each page) dropped; a bullet (read as "e", "«" or "•") starts a paragraph of its own."""
    out = []
    for ln in raw.replace("\r", "").split("\n"):
        if re.search(r"Boise,? IDAHO 83720|\(208\) 334-2100", ln, re.I):
            continue
        m = re.match(r"\s*[e«•©]\s+(?=[A-Z\[])", ln)
        if m:
            ln = "\n• " + re.sub(r"^\[(?=[a-z])", "I ", ln[m.end():])
        # (Two bullets OCR ran into one line: "... mask mandates e [signed House Bill 59 ...".)
        ln = re.sub(r"\s+[e«•]\s+\[(?=[a-z])", "\n\n• I ", ln)
        # (A page's last word left on a line of its own, "... for their children to attend" / "" / "school".)
        if re.fullmatch(r"\s*[a-z][a-z ,]{0,30}[.;]?\s*", ln) and any(o.strip() for o in out):
            while not out[-1].strip():
                out.pop()
            out[-1] = out[-1].rstrip() + " " + ln.strip()
            continue
        out.append(ln)
    t = "\n".join(out)
    return re.sub(r"\bofldaho", "of Idaho", re.sub(r"\bldaho", "Idaho", t))


def messages(year):
    """{"H674": {"text", "url", "ocr"}}: the year's letters, the reasons only."""
    out = {}
    folder = os.path.join(FOLDER, str(year))
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        d = json.load(open(os.path.join(folder, name), encoding="utf-8"))
        paras = L.ocr_letter(clean(d.get("raw") or ""), governor=P.governor_on(f"{year}-06-30"), start=_START)
        # (A paragraph a page break cut: "Even though the" / "Legislature added ...".)
        joined = []
        for p in paras:
            if joined and not re.search(r"[.:!?][\"”)]?$", joined[-1]) and not p.startswith("•") \
                    and not (joined[-1].startswith("•") and p[:1].isupper()):
                joined[-1] += " " + p
            else:
                joined.append(p)
        text = L.cut(joined)
        if text:
            out[name[:-5]] = {"text": text, "url": d["url"], "ocr": bool(d.get("ocr"))}
    return out


if __name__ == "__main__":
    ys = [int(a) for a in sys.argv[1:]] or W.years()
    if os.environ.get("FETCH") == "1":
        fetch(ys, minutes=10)
    for y in ys:
        for b, m in sorted(messages(y).items()):
            print(y, b, len(m["text"]), m["text"][:300].replace("\n", " | "))

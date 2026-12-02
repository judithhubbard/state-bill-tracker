#!/usr/bin/env python3
"""Colorado governor's veto letters, from the General Assembly's cumulative House and Senate Journals (approved by the
owner 2026-12-02). The governor's own pages answer 403 to our User-Agent and leg.colorado.gov's robots.txt bars its
/house/journal and /senate/journal pages, but the same journals are published as text PDFs on content.leg.colorado.gov
(/sites/default/files/2025-house-cumulative-journal-accessible.pdf, 10-60 MB), whose robots.txt bars only Drupal paths.
A journal prints each veto letter in full: one read into the journal during the session, and the letters after
adjournment in its addendum ("Veto Messages - HB25-1004 - 2062" in its index). The file names vary: 2025-house-...,
2024a-house-... (2024's regular session; "b" is a special session), 2024-senate-...; a year's journals appear about
September and are sometimes reissued (Last-Modified).

fetch() checks each year of the window (2023 on) once a week, house by house: a HEAD request for each candidate name,
and the PDF downloaded only when it's new or its Last-Modified changed; pdftotext reads it, the letters are kept and the
PDF deleted. A request every 5 seconds; nothing here holds the run back. data/co/vetoes_<year>.json:
{"journals": {"house": {"name", "modified", "checked"}}, "letters": {"house": {"HB1004": {"text", "kind", "day"}}}}.
messages(year) merges the houses (a bill's own house first): {"HB1004": {"text", "kind", "day", "house"}}.

A letter: "Dear Honorable Members of the Colorado State House of Representatives:" ... "Sincerely,". It's a veto when
it says "I vetoed House Bill 25-1065" (or "SB24-150", "... is disapproved and vetoed"); the bill is the first one its
opening names, of the journal's year. Signing statements ("Today I signed into law ...") are left out, unless they veto
items of an appropriation (kind "line-item"). The opening sentence ("Today, I vetoed House Bill 25-1065, "Jury Duty
Opt-Out for Certain People" at 2:03 p.m.") and the closing formula ("For the above reasons, House Bill 25-1065 is
disapproved and vetoed.") are dropped; the reasons are kept.

Not every letter is there: the 2025 Senate Journal has no addendum, so SB25-005 (vetoed May 16, 2025, after the
session) has no letter in either house's journal (nor in the 2025 special session's).

Usage: python3 states/co/vetoes.py [year ...]          (fetch.py calls fetch() each run)
       python3 states/co/vetoes.py --pdf YEAR HOUSE FILE.pdf   (read a journal already downloaded)
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states import window as W
from states.co import profile as P

SITE = "https://content.leg.colorado.gov/sites/default/files/"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
HOUSES = ("house", "senate")
FIRST = 2023
EVERY = timedelta(days=7)
DELAY = 5


def names(year, house):
    """Candidate file names for a year's regular-session journal, most likely first."""
    return [f"{year}-{house}-cumulative-journal-accessible.pdf", f"{year}a-{house}-cumulative-journal-accessible.pdf"]


def _path(year):
    return os.path.join(P.DATA, f"vetoes_{year}.json")


def load(year):
    try:
        d = json.load(open(_path(year), encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d.setdefault("journals", {})
    d.setdefault("letters", {})
    return d


def save(year, d):
    os.makedirs(P.DATA, exist_ok=True)
    with open(_path(year) + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(_path(year) + ".tmp", _path(year))


def _request(url, method="GET"):
    time.sleep(DELAY)
    return urllib.request.urlopen(urllib.request.Request(url, method=method, headers={"User-Agent": AGENT}), timeout=600)


def head(name):
    """Last-Modified of a file, None when it isn't there (404); raises on other failures."""
    try:
        with _request(SITE + name, "HEAD") as r:
            return r.headers.get("Last-Modified") or "?"
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def download(name, dest):
    with _request(SITE + name) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    with open(dest, "rb") as f:
        if f.read(5) != b"%PDF-":
            raise ValueError("not a PDF")


# ---------------------------------------------------------------------------------------------------------------------
# Reading a journal.

_HEADER = re.compile(r"(?:\bPage \d+\b.*\bJournal\b|\bJournal\b.*\bPage \d+\b)")
_LEFT_NO = re.compile(r"^\s{0,6}\d{1,2}(?=\s|$)")   # the House's line numbers, at the left
_RIGHT_NO = re.compile(r"\s+\d{1,2}\s*$")           # the Senate's, at the right


def lines_of(text):
    """pdftotext -layout text -> its lines without line numbers and page headings ("" for blank lines). A page numbers
    its lines at the left (the House) or the right (the Senate), every line, blank ones too: the side most of its lines
    carry a number on is stripped of one number a line."""
    out = []
    for page in text.split("\f"):
        rows = [ln.rstrip() for ln in page.split("\n")]
        body = [ln for ln in rows if ln.strip()]
        left = sum(1 for ln in body if _LEFT_NO.match(ln))
        right = sum(1 for ln in body if _RIGHT_NO.search(ln))
        side = "left" if left >= max(5, len(body) * 0.6) and left >= right else \
            "right" if right >= max(5, len(body) * 0.6) else None
        page_lines = []
        for ln in rows:
            if _HEADER.search(ln) and len(ln.strip()) < 120:
                continue
            if side == "left":
                ln = _LEFT_NO.sub("", ln, count=1)
            elif side == "right":
                ln = _RIGHT_NO.sub("", ln, count=1)
            page_lines.append(ln.strip())
        while page_lines and not page_lines[0]:
            page_lines.pop(0)
        while page_lines and not page_lines[-1]:
            page_lines.pop()
        # A sentence carried over the page break goes on in the same paragraph; else the page break ends one.
        if out and page_lines and re.search(r"[.:;!?\"”)]$|^_+$", out[-1]):
            out.append("")
        out += page_lines
    return out


_DEAR = re.compile(r"^Dear .*(?:Members|Senators|Representatives|Senate|House|General Assembly)", re.I)
_END = re.compile(r"^(?:Sincerely|Respectfully(?: submitted)?|Best regards|Regards),?$", re.I)
_DAY = re.compile(r"\b(January|February|March|April|May|June|July|August|September|October|November|December) "
                  r"(\d{1,2})(?:st|nd|rd|th)?, (\d{4})\b")
_BILL = re.compile(r"\b(?:(House|Senate) Bill(?: No\.)?\s*(\d\d)\s*-\s*([\dlI][\dlI ]{0,4}\d)|\b([HS])\.?\s?B\.?\s?(\d\d)\s*-\s*([\dlI][\dlI ]{0,4}\d))\b")
_VETO = re.compile(r"\bI (?:have )?vetoed\b|\bI am vetoing\b|\bI (?:hereby )?veto\b|disapproved,? and vetoed", re.I)
_ITEMS = re.compile(r"line[- ]item veto|\bveto(?:ed|ing)? (?:the following |certain |these )?(?:line items|items of "
                    r"appropriation|appropriations? items?|footnotes?)\b|\bdisapprov\w+ (?:the following |certain )?"
                    r"(?:line items|items of appropriation|footnotes?)", re.I)
_SIGNED = re.compile(r"\bI (?:have )?signed\b|\bsign(?:ed)? into law\b|\bproud to sign\b", re.I)


def bill_of(s, year):
    """The first bill a passage names, of the journal's year: "House Bill 25-1065", "SB24-150", "HB 25-l 088"."""
    for m in _BILL.finditer(s):
        kind = (m.group(1) or m.group(4))[0]
        yy, num = (m.group(2), m.group(3)) if m.group(1) else (m.group(5), m.group(6))
        num = re.sub(r"\s", "", num).replace("l", "1").replace("I", "1")
        if int(yy) == year % 100 and num.isdigit():
            return f"{kind}B{int(num)}"
    return None


def paragraphs(lines):
    out, cur = [], []
    for t in lines:
        if not t:
            if cur:
                out.append(" ".join(cur))
                cur = []
            continue
        cur.append(t)
    if cur:
        out.append(" ".join(cur))
    return [re.sub(r"(\w)- (\w)", r"\1-\2", re.sub(r"\s+", " ", p)).strip() for p in out if p.strip()]


_OPENING = re.compile(r"^Today,? I (?:have )?(?:vetoed|am vetoing)\s+(?:(?:House|Senate) Bill(?: No\.)?\s*\d\d\s*-\s*[\dlI ]*\d|"
                      r"[HS]\.?B\.?\s?\d\d\s*-\s*[\dlI ]*\d)\s*(?:\([^)]*\))?,?\s*(?:[\"“][^\"”]*[\"”])?,?\s*"
                      r"(?:a[ts]\b\s*(?:\d{1,2}:\d\d\s*[ap]\.?\s?m\b\.?)?)?\.*\s*", re.I)
_TIME = re.compile(r"^(?:a[ts] )?\d{1,2}:\d\d\s*[ap]\.?\s?m\b\.*$", re.I)
_CLOSING = re.compile(r"(?:^|(?<=[.!?] ))(?:(?:For|Based on) (?:all )?(?:the|these|this|those) (?:above |foregoing |"
                      r"stated )?reasons?(?: stated above| above)?,?\s*)?[^.]{0,80}\b(?:is|are) (?:hereby )?disapproved,?"
                      r" and vetoed(?:\.\s*|\s*$)", re.I)


def reasons(paras):
    """The letter's paragraphs -> the reasons: without the opening sentence and the closing formula."""
    body = list(paras)
    if body:
        if _OPENING.match(body[0]):
            body[0] = _OPENING.sub("", body[0], count=1).strip()
            if not body[0] and len(body) > 1 and _TIME.match(body[1]):  # the time on a line of its own
                body[1] = ""
    out = []
    for p in body:
        p = _CLOSING.sub("", p).strip()
        if p and not re.fullmatch(r"[/(]?s[ia]ng?ed[/)]?|/s/", p, re.I):
            out.append(p)
    return out


def letters(text, year):
    """{"HB1004": {"text", "kind", "day"}} from one journal's text: its veto letters (and line-item letters)."""
    ln = lines_of(text)
    out = {}
    i = 0
    while i < len(ln):
        if not _DEAR.match(ln[i]):
            i += 1
            continue
        start = i
        # The salutation runs to its blank line; the letter to "Sincerely," (a letter is never more than a few pages).
        j = i + 1
        while j < len(ln) and ln[j]:
            j += 1
        end = next((k for k in range(j, min(len(ln), j + 1500)) if _END.match(ln[k])), None)
        if end is None:
            i = j
            continue
        i = end + 1
        paras = paragraphs(ln[j:end])
        if not paras:
            continue
        whole = " ".join(paras)
        opening = " ".join(paras[:2])
        if _VETO.search(opening) or re.search(r"disapproved,? and vetoed", whole, re.I):
            kind = "absolute"
        elif _ITEMS.search(whole) and _SIGNED.search(opening):
            kind = "line-item"
        elif re.search(r"without my signature", opening, re.I):
            kind = "nosign"
        else:
            continue  # a signing statement, an appointment, a report
        bill = bill_of(opening, year) or bill_of(whole, year)
        if not bill:
            continue
        day = ""
        for k in range(start - 1, max(-1, start - 12), -1):
            m = _DAY.search(ln[k])
            if m:
                day = datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%B %d %Y").date().isoformat()
                break
        text_ = L.cut(reasons(paras) if kind == "absolute" else paras)
        if text_ and bill not in out:
            out[bill] = {"text": text_, "kind": kind, "day": day}
    return out


def read_pdf(path, year):
    txt = path + ".txt"
    subprocess.run(["pdftotext", "-layout", path, txt], check=True, timeout=900)
    try:
        return letters(open(txt, encoding="utf-8", errors="replace").read(), year)
    finally:
        os.remove(txt)


# ---------------------------------------------------------------------------------------------------------------------

def fetch(minutes=8, years=None, today=None):
    """Each year's journals, checked weekly; a journal read again only when its Last-Modified changes."""
    if not shutil.which("pdftotext"):
        print("veto letters: pdftotext not installed; skipped", flush=True)
        return
    today = today or date.today()
    stop = time.time() + minutes * 60
    now = datetime.now(timezone.utc)
    years = years or [y for y in W.years(today) if FIRST <= y <= today.year]
    for year in sorted(years, reverse=True):
        d = load(year)
        changed = False
        for house in HOUSES:
            if time.time() > stop:
                break
            j = d["journals"].get(house) or {}
            if j.get("checked") and now - datetime.fromisoformat(j["checked"]) < EVERY:
                continue
            try:
                cands = ([j["name"]] if j.get("name") else []) + [n for n in names(year, house) if n != j.get("name")]
                found = None
                for n in cands:
                    mod = head(n)
                    if mod:
                        found = (n, mod)
                        break
                if found and (found[0] != j.get("name") or found[1] != j.get("modified")):
                    with tempfile.TemporaryDirectory() as tmp:
                        pdf = os.path.join(tmp, "journal.pdf")
                        download(found[0], pdf)
                        got = read_pdf(pdf, year)
                    d["letters"][house] = got
                    j = {"name": found[0], "modified": found[1]}
                    print(f"veto letters: {year} {house} journal read, {len(got)} letters", flush=True)
                j["checked"] = now.strftime("%Y-%m-%dT%H:%M:%S+00:00")
                d["journals"][house] = j
                changed = True
            except (urllib.error.URLError, OSError, ValueError, subprocess.SubprocessError) as e:
                print(f"veto letters: {year} {house} not read ({type(e).__name__}: {e}); tried again next run", flush=True)
        if changed:
            save(year, d)


def messages(year):
    """{"HB1004": {"text", "kind", "day", "house"}}: the year's letters, the bill's own house's copy first."""
    d = load(year)
    out = {}
    for house in HOUSES:
        for bill, m in (d["letters"].get(house) or {}).items():
            own = (bill[0] == "H") == (house == "house")
            if bill not in out or own:
                out[bill] = dict(m, house=house)
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--pdf"]:
        year, house, path = int(args[1]), args[2], args[3]
        d = load(year)
        d["letters"][house] = read_pdf(path, year)
        d["journals"].setdefault(house, {})["read"] = os.path.basename(path)
        save(year, d)
        ys = [year]
    else:
        ys = [int(a) for a in args]
        fetch(minutes=30, years=ys or None)
        ys = ys or [y for y in W.years() if y >= FIRST]
    for y in ys:
        ms = messages(y)
        print(y, len(ms), {k: sum(1 for m in ms.values() if m["kind"] == k) for k in ("absolute", "line-item", "nosign")})
        for b, m in sorted(ms.items()):
            print(" ", b, m["kind"], m["day"], m["house"], m["text"][:160].replace("\n", " | "))

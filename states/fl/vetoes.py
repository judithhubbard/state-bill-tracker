#!/usr/bin/env python3
"""Florida governor's veto letters on Senate bills, from the Senate Journal (www.flsenate.gov; robots.txt allows
/Session/, Crawl-delay 10). The first day of the next regular session prints, under "MESSAGES FROM THE GOVERNOR AND OTHER
EXECUTIVE COMMUNICATIONS", "VETOED BILLS 2025 REGULAR SESSION": each letter to the Secretary of State on a Senate bill
("Dear Secretary Byrd: By the authority vested in me as Governor ..., I do hereby veto and transmit my objection to
Committee Substitute for Senate Bill 1574 (CS/CS/SB 1574), enacted during ... and entitled: An act relating to ...",
the reasons, "For this reason, I withhold my approval of SB 1574 and do hereby veto the same. Sincerely, Ron DeSantis"),
and the General Appropriations Act's line-item letter. House bills' letters are in the House Journal, which flhouse.gov's
robots.txt bars (a request to the House Clerk is drafted: notes/data-requests.md), so about half of Florida's vetoes
have no message here.

The journal: while the session is on, its daily journals (/Session/Journals/DailyJournals/2026: the first day's
/Session/Journals/2026/1-13-2026/<id>_journal-011326.pdf); once bound, volume I of the bound journal
(/usercontent/session/archive/journals/2026/2026-sj-bound-vI.pdf, about 8 MB). Two-column pages (states/letters.py's
columns()). fetch() asks weekly from the next session's January on, until the section is found, then keeps the pages
it's on as text, data/fl/vetoes/<year>.txt (the year whose vetoes they are), and never asks again. messages(year) reads
it: {"SB1574": {"text", "day", "kind"}}.

Usage: python3 states/fl/vetoes.py [year ...]
"""
import json, os, re, sys, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states import window as W
from states.fl import profile as P

SITE = "https://www.flsenate.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FOLDER = os.path.join(P.DATA, "vetoes")
INDEX = os.path.join(FOLDER, "index.json")
HEAD = "VETOED BILLS {} REGULAR SESSION"
PAGES = 16  # pages kept from the one the section starts on (the budget's line items run to about ten)


def _get(url):
    time.sleep(10)  # flsenate.gov's crawl delay
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=300) as r:
            return r.read(), r.geturl()
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429):
            raise RuntimeError(f"HTTP {e.code}")
        return None, None
    except (urllib.error.URLError, OSError):
        return None, None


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


def journal_url(next_year):
    """The PDF holding next_year's first day: the first daily journal while they're listed, else the bound volume I."""
    page, final = _get(f"{SITE}/Session/Journals/DailyJournals/{next_year}")
    if not page:
        return None
    t = page.decode("utf-8", "replace")
    days = re.findall(rf'href="(/Session/Journals/{next_year}/(\d+)-(\d+)-(\d{{4}})/[^"]+\.pdf)"', t)
    if days:
        return SITE + min(days, key=lambda d: (d[3], int(d[1]), int(d[2])))[0]
    m = re.search(rf'href="(/usercontent/session/archive/journals/{next_year}/{next_year}-sj-bound-vI\.pdf)"', t)
    return SITE + m.group(1) if m else None


def section(pdf, year):
    """The pages from the one with "VETOED BILLS <year> REGULAR SESSION" on, as text in reading order, or None."""
    import subprocess, tempfile
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        try:
            txt = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", f.name, "-"], capture_output=True,
                                 timeout=600).stdout.decode("utf-8", "replace")
        except (OSError, subprocess.SubprocessError):
            return None
    pages = txt.split("\f")
    k = next((i for i, p in enumerate(pages) if HEAD.format(year) in p), None)
    if k is None:
        return None
    return "\f".join(pages[k:k + PAGES])


def fetch(years=None, minutes=4, today=None):
    today = today or date.today()
    years = years or W.years()
    stop = time.time() + minutes * 60
    index = _load()
    try:
        for year in sorted(years):
            path = os.path.join(FOLDER, f"{year}.txt")
            if os.path.exists(path) or today < date(year + 1, 1, 1) or time.time() > stop:
                continue
            x = index.setdefault(str(year), {})
            if x.get("checked") and x["checked"] > (today - timedelta(days=7)).isoformat():
                continue
            url = journal_url(year + 1)
            x["checked"] = today.isoformat()
            if url:
                pdf, _ = _get(url)
                got = section(pdf, year) if pdf and pdf[:5] == b"%PDF-" else None
                if got:
                    with open(path + ".tmp", "w", encoding="utf-8") as f:
                        f.write(got)
                    os.replace(path + ".tmp", path)
                    x["url"] = url
                    print(f"{year} veto letters: {len(messages(year))} from {url}", flush=True)
            _save(index)
    except RuntimeError as e:
        print(f"veto letters: {e}; stopping for this run", flush=True)
    _save(index)


def _bill(t):
    """'Committee Substitute for Senate Bill 1574 (CS/CS/SB 1574)' -> 'SB1574'."""
    m = re.search(r"\(((?:CS/)*)(SB|SJR) (\d+)\)", t) or re.search(r"\b(?:(Senate) (Bill|Joint Resolution)) (\d+)\b", t)
    if not m:
        return None
    kind = "SJR" if "J" in m.group(2) else "SB"
    return f"{kind}{int(m.group(3))}"


# Words a typeset line break leaves hyphenated that keep their hyphen ("merit-" / "based"); other breaks are rejoined
# ("pro-" / "viding").
_KEEP = {"based", "term", "time", "year", "day", "level", "wide", "being", "free", "like", "making", "related", "known",
         "income", "scale", "party", "sized", "specific", "profit", "arbitrary", "derived", "funded", "owned", "run",
         "date", "one", "all", "fits", "size", "care", "sponsored", "approved", "elected", "led", "school", "state",
         "federal", "public", "private", "up", "out", "in", "off", "back", "down", "over", "a", "the"}


def typeset(lines):
    """A letter's lines, typeset in the journal's narrow columns -> paragraphs: one ends at a blank line or at a line well
    short of the column's width (the act's title, "An act relating to Vacation Rentals", is one of its own); a word broken
    at a line's end is joined. Running foots (the page's date, its number) are dropped."""
    lines = [t for t in lines if not re.fullmatch(r"[A-Z][a-z]+ \d{1,2}, \d{4}|\d{1,4}", t)]
    lens = sorted(len(t) for t in lines if t)
    width = lens[int(len(lens) * 0.8)] if lens else 0
    out, cur = [], ""
    for t in lines + [""]:
        if not t:
            if cur:
                out.append(cur)
            cur = ""
            continue
        if cur.endswith("-") and re.match(r"[a-z]", t):
            word = re.match(r"[a-z]+", t).group(0)
            cur = cur + t if word in _KEEP else cur[:-1] + t
        else:
            cur = f"{cur} {t}" if cur else t
        if (len(t) < width * 0.85 and not t.endswith("-")) or re.match(r"An act (?:relating to|making)\b", t) and len(t) < width * 1.1:
            out.append(cur)
            cur = ""
    # A paragraph cut by a column or page break ("... must apply" / "to all residential properties"; "ad-" / "dress")
    # runs on into the next.
    joined = []
    for p in (re.sub(r"\s+", " ", p).strip() for p in out if p.strip()):
        if joined and joined[-1].endswith("-") and re.match(r"[a-z]", p):
            word = re.match(r"[a-z]+", p).group(0)
            joined[-1] = (joined[-1] if word in _KEEP else joined[-1][:-1]) + p
        elif joined and not re.search(r"[.:!?\"”)]$", joined[-1]) and re.match(r"[a-z(]", p):
            joined[-1] += " " + p
        else:
            joined.append(p)
    return joined


def letters(year):
    """[(bill, day, [paragraphs])]: the section's letters on the year's regular-session Senate bills, the first copy of each."""
    try:
        txt = open(os.path.join(FOLDER, f"{year}.txt"), encoding="utf-8").read()
    except OSError:
        return []
    lines = []
    for page in txt.split("\f"):
        for ind, t in L.columns(page):
            # Running heads ("130   JOURNAL OF THE SENATE   January 13, 2026").
            if re.search(r"JOURNAL OF THE SENATE", t):
                continue
            lines.append((ind, t))
    texts = [t for _, t in lines]
    start = next((i for i, t in enumerate(texts) if HEAD.format(year) in t), None)
    if start is None:
        return []
    out, seen, i = [], set(), start
    while True:
        s = next((j for j in range(i, len(texts)) if re.match(r"Dear (?:Secretary|Mr\.|Madam)\b.{0,60}:$", texts[j])), None)
        if s is None:
            break
        e = next((j for j in range(s, len(texts)) if re.match(r"Sincerely,?$", texts[j])), None)
        if e is None:
            break
        # The letter's date is on the addressee's first line ("Secretary Cord Byrd   June 27, 2025").
        day = ""
        for t in texts[max(i, s - 8):s]:
            m = re.search(r"([A-Z][a-z]+ \d{1,2}, \d{4})$", t)
            if m:
                try:
                    day = datetime.strptime(m.group(1), "%B %d, %Y").date().isoformat()
                except ValueError:
                    pass
        paras = typeset(texts[s + 1:e])
        # The formula names the bill and the session: "... Senate Bill 1574 (CS/CS/SB 1574), enacted during the 127th
        # Session of the Legislature of Florida during the Regular Session of 2025 ..." (a special session's: "2025B").
        head = re.split(r"\band entitled:", " ".join(paras), maxsplit=1)[0][-900:]
        i = e + 1
        if re.search(r"Special Session|Session \d{4}[A-Z]\b|\b\d{4}[A-Z] Session", head):
            continue
        bill = _bill(head)
        if not bill or bill in seen:
            continue
        seen.add(bill)
        out.append((bill, day, paras))
    return out


_FORMULA = re.compile(r"^(?:By the authority vested in me\b|I do hereby veto\b)", re.I)
_TITLE = re.compile(r"^An act (?:relating to|making appropriations)\b", re.I)
_CLOSE = re.compile(r"^(?:For (?:this|these|the above|the foregoing) reasons?,? )?I (?:hereby )?withhold my approval of "
                    r"\S+ \d+\S* and do hereby veto the same\.$", re.I)


def messages(year):
    """{"SB1574": {"text", "day", "kind"}}: the reasons only (the formulas, the act's title and the line items left out);
    kind "line-item" for the General Appropriations Act's letter ("I do hereby withhold my approval of portions of")."""
    out = {}
    for bill, day, paras in letters(year):
        item = any(re.search(r"withhold my approval of portions of", p) for p in paras)
        # The formula, through "... and entitled:", and the act's title after it.
        k = next((i for i, p in enumerate(paras) if re.search(r"\band entitled:$", p)), None)
        if item:
            # The budget's letter: the governor's remarks come before the formula, the line items after it.
            paras = [p for p in paras[:k] if not _FORMULA.match(p)] if k is not None else []
        elif k is not None:
            paras = paras[k + 1:]
            if paras and _TITLE.match(paras[0]):
                paras = paras[1:]
        body = []
        for p in paras:
            p = re.sub(r"\s*(?:For (?:this|these|the above|the foregoing) reasons?,? )?I (?:hereby )?withhold my approval of "
                       r"\S+ \d+\S* and do hereby veto the same\.$", "", p).strip()
            if not p:
                continue
            if item and re.search(r"withhold my approval of (?:portions of|the following line items)", p):
                break  # the line items themselves follow
            if _FORMULA.match(p) or _TITLE.match(p) or _CLOSE.match(p):
                continue
            body.append(p)
        text = L.cut(body)
        if text:
            out[bill] = {"text": text, "day": day, "kind": "line-item" if item else "absolute"}
    return out


if __name__ == "__main__":
    for y in [int(a) for a in sys.argv[1:]] or W.years():
        for b, m in sorted(messages(y).items()):
            print(y, b, m["day"], m["kind"], len(m["text"]), m["text"][:300].replace("\n", " | "))

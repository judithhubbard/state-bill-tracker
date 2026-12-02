#!/usr/bin/env python3
"""Nevada governor's veto messages, from his office's yearly pages (gov.nv.gov/executive-actions/<year>-veto-messages/;
robots.txt allows /). Each page lists the session's letters by day, one PDF a bill ("2025 - AB597.pdf", "AB600 Veto
Message.pdf", "2025/SB121.pdf", "2023-06-16_Veto_AB74.pdf"; the link's words are the number, "AB597"), plus cover
letters returning several bills at once ("Return Senate Bills Cover Letter", left out). The letters are scans with a
text layer the office made by OCR (the letterhead comes out garbled), typed to the Secretary of State after the session
or to the house's leader during it: "Re: Senate Bill 99 of the 83rd Legislative Session ... I am forwarding to you, for
filing ... and without my approval, Senate Bill 99 ("SB 99"), which is titled as follows: AN ACT ... [the reasons] ...
For these reasons, I veto this bill and return it ...". Only the reasons are kept.

Not every veto is linked: the pages leave out 1 letter of 2023's 75 vetoes (SB 429) and 10 of 2025's 87 (AB 105, 328,
392, 434, 589; SB 71, 100, 156, 305, 428), though the cover letters name them. Some are there under the same kind of
name as the day's others (2025's "AB328 Veto Message.pdf", found so). fetch() tries, once a month for each veto with
no linked letter, the page's own file-name patterns with that bill's number in them (about ten names a bill).

fetch() reads a year's page weekly until the end of that year (the governor's vetoes all come by mid-June), each letter
once (states/letters.py's scanned(): its own text layer, else OCR), into data/nv/vetoes/<year>/<AB74>.json; the page's
links and the guesses tried are in data/nv/vetoes/index_<year>.json. A request every 2 seconds; never holds the run back.
messages(year) reads them: {"SB99": {"text", "url", "ocr": True}}.

Usage: python3 states/nv/vetoes.py [year ...]   (fetch.py calls fetch() each run)
"""
import html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.nv import profile as P

SITE = "https://gov.nv.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FOLDER = os.path.join(P.DATA, "vetoes")
TODAY = date.today().isoformat()
LINK = re.compile(r'<a\b[^>]*href="([^"]*/vetos/[^"]+\.pdf)"[^>]*>(.*?)</a>', re.I | re.S)
BILL = re.compile(r"\b(AB|SB|AJR|SJR)\s?(\d{1,3})\b")


def page_url(year):
    return f"{SITE}/executive-actions/{year}-veto-messages/"


def _get(url, binary=False):
    """The body (bytes or text); b"" / "" when it isn't there (404, or a page where a PDF should be); None on failure."""
    time.sleep(2)
    url = urllib.parse.quote(url, safe=":/?&=%#+,;'()")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=90) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        return (b"" if binary else "") if e.code == 404 else None
    except (urllib.error.URLError, OSError):
        return None
    if binary:
        return body if body[:5] == b"%PDF-" else b""
    return body.decode("utf-8", "replace")


def _index_path(year):
    return os.path.join(FOLDER, f"index_{year}.json")


def _load(year):
    try:
        return json.load(open(_index_path(year), encoding="utf-8"))
    except (OSError, ValueError):
        return {"checked": "", "links": [], "guessed": {}}


def _save(year, d):
    os.makedirs(FOLDER, exist_ok=True)
    with open(_index_path(year) + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=0)
    os.replace(_index_path(year) + ".tmp", _index_path(year))


def parse_page(page):
    """[[bill, url]]: each letter the page links, by the link's words ("AB597"), else the file name; cover letters
    returning several bills left out."""
    out = []
    for href, words in LINK.findall(page):
        href = urllib.parse.urljoin(SITE, html.unescape(href))
        words = re.sub(r"<[^>]+>|\s+", " ", html.unescape(words)).strip()
        name = urllib.parse.unquote(href.rsplit("/", 1)[1])
        if re.search(r"cover|return", f"{words} {name}", re.I):
            continue
        m = BILL.fullmatch(words.replace(" ", "")) and BILL.search(words) or None
        found = {f"{a}{int(n)}" for a, n in BILL.findall(name.replace("_", " "))}
        bill = f"{m.group(1)}{int(m.group(2))}" if m else (found.pop() if len(found) == 1 else None)
        if bill and [bill, href] not in out:
            out.append([bill, href])
    return out


def _patterns(links):
    """The page's file names with the bill's number made a slot: "…/vetos/AB600 Veto Message.pdf" -> "…/vetos/{} Veto
    Message.pdf" (the house's letters kept: an Assembly pattern is tried only for Assembly bills)."""
    out = []
    for bill, href in links:
        kind, n = re.match(r"([A-Z]+)(\d+)", bill).groups()
        for sp in (" ", ""):
            if f"{kind}{sp}{n}" in urllib.parse.unquote(href):
                p = (kind, urllib.parse.unquote(href).replace(f"{kind}{sp}{n}", "{}"), sp)
                if p not in out:
                    out.append(p)
                break
    return out


def vetoed(year):
    """The session's vetoes as NELIS lists them (fetch.py's list.json) and convert.py's VETO_FIX."""
    try:
        got = set((json.load(open(os.path.join(P.DATA, str(year), "list.json"), encoding="utf-8")).get("vetoed") or {}))
    except (OSError, ValueError):
        got = set()
    from states.nv.convert import VETO_FIX
    return got | {b for (y, b) in VETO_FIX if y == year}


def fetch(years, minutes=5):
    stop = time.time() + minutes * 60
    for year in sorted(years, reverse=True):
        if year % 2 == 0:
            continue
        d = _load(year)
        if d["checked"] < f"{year}-12-31" and d["checked"] < (date.today() - timedelta(days=7)).isoformat():
            page = _get(page_url(year))
            if page and "/vetos/" in page:
                d["links"] = parse_page(page)
                d["checked"] = TODAY
                _save(year, d)
            elif page == "":
                d["checked"] = TODAY  # no page for the year (yet)
                _save(year, d)
        folder = os.path.join(FOLDER, str(year))
        got = 0
        for bill, href in d["links"]:
            if time.time() > stop:
                break
            if not os.path.exists(os.path.join(folder, f"{bill}.json")):
                got += L.scanned(folder, bill, href, lambda u: _get(u, binary=True)) is not None
        # Vetoes with no linked letter: the page's own file names with this bill's number, once a month.
        linked = {b for b, _ in d["links"]}
        pats = _patterns(d["links"])
        month_ago = (date.today() - timedelta(days=30)).isoformat()
        for bill in sorted(vetoed(year) - linked):
            g = d["guessed"].get(bill) or {}
            if g.get("url") or g.get("day", "") > month_ago or time.time() > stop or not pats:
                continue
            kind, n = re.match(r"([A-Z]+)(\d+)", bill).groups()
            hit = ""
            for k, p, sp in pats:
                if k != kind:
                    continue
                u = p.format(f"{kind}{sp}{n}")
                if _get(u, binary=True):
                    hit = u
                    break
            d["guessed"][bill] = {"url": hit, "day": TODAY}
            _save(year, d)
            if hit:
                got += L.scanned(folder, bill, hit, lambda u: _get(u, binary=True)) is not None
        print(f"veto messages {year}: {len(d['links'])} linked, "
              f"{sum(1 for g in d['guessed'].values() if g.get('url'))} found unlinked, {got} new", flush=True)


# "Re: Senate Bill 99 of the 83rd Legislative Session"
_RE = re.compile(r"\bRe\s*[:;.]\s*(Assembly|Senate)\s+(Bill|Joint\s+Resolution)\s+(?:No\.\s*)?(\d+)", re.I)
_START = r"which is titled as follows|without my approval,? (?:Assembly|Senate) (?:Bill|Joint Resolution)"
_END = r"^For (?:these|the (?:foregoing|above)|this|all of these) reasons?,? I(?: hereby)? veto\b|^I (?:hereby )?veto this bill\b"


def reasons(raw, year):
    """A letter's text -> its reasons, paragraphs joined by "\n"."""
    paras = L.ocr_letter(raw.replace("\r", ""), governor=P.governor_on(f"{year}-06-30"), start=_START, end=_END)
    paras = [p for p in paras if not re.match(r"AN ACT\b", p)]
    return L.cut(paras)


def messages(year):
    """{"SB99": {"text", "url", "ocr"}}: the year's letters, each under the bill its "Re:" line names (else its link's)."""
    out = {}
    folder = os.path.join(FOLDER, str(year))
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        d = json.load(open(os.path.join(folder, name), encoding="utf-8"))
        raw = d.get("raw") or ""
        m = _RE.search(raw)
        bill = f"{m.group(1)[0]}{'B' if m.group(2).lower() == 'bill' else 'JR'}{int(m.group(3))}" if m else name[:-5]
        if m and bill != name[:-5]:
            print(f"veto messages {year}: {name[:-5]}'s letter is about {bill}", flush=True)
        text = reasons(raw, year)
        if text:
            out[bill] = {"text": text, "url": d["url"], "ocr": True}
    return out


if __name__ == "__main__":
    ys = [int(a) for a in sys.argv[1:]] or [y for y in range(2023, date.today().year + 1) if y % 2]
    if os.environ.get("FETCH") == "1":
        fetch(ys, minutes=15)
    for y in ys:
        ms = messages(y)
        v = vetoed(y)
        print(y, f"vetoes {len(v)}, letters {len(ms)}, vetoes with a letter {len(v & set(ms))}, no letter {sorted(v - set(ms))}",
              f"letters not on a veto {sorted(set(ms) - v)}")
        for b, m in sorted(ms.items()):
            print(" ", b, m["text"][:150].replace("\n", " | "))

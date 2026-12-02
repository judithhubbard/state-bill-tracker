#!/usr/bin/env python3
"""Maine governor's veto letters, from the Legislature's own records of the day each house took up a veto
(legislature.maine.gov; robots.txt, re-read 2026-12-02, bars only the bill search pages and LawMakerWeb). The governor's
page of veto messages (www.maine.gov) answers 403 to programs and isn't read; neither is its www3.maine.gov mirror.

The governor returns a vetoed bill to the house where it started, which reads the letter into its record the day it
reconsiders the bill (the first history line "This Bill, having been returned by the Governor, together with
objections ..." in that house):
- House bills (H.P.): the House's Legislative Record of that day, a two-column PDF a day, listed on
  /house/Documents/LegislativeRecord?Legislature=132 (/house/Repository/Documents/132/LegislativeRecords/<id>_20250625.pdf;
  "_corrected" versions replace some; July 25, 2023's is named "_20240725"). Posted weeks or months after the day:
  2026-04-29's wasn't there on 2026-12-02.
- Senate bills (S.P.): the Senate's Advance Calendar of that day and its supplements, one-column PDFs listed on
  /132nd-senate-calendars (/uploads/visual_edit/s-20250625.pdf, s-20250625-regular1.pdf ...).
Each prints the letter: "STATE OF MAINE / OFFICE OF THE GOVERNOR ... Dear Honorable Members of the 132nd Legislature: By
the authority vested in me by Article IV, Part Third, Section 2 of the Constitution of the State of Maine, I am hereby
vetoing LD 958, An Act to ... [the reasons] For these reasons, I return L.D. 958 unsigned and vetoed, and I urge the
Legislature to sustain this veto. Sincerely, S/Janet T. Mills Governor", then "(H.P. 617) (L.D. 958)". Only the
reasons are kept (the opening formula with the bill's title, and the closing sentence, go).

Pocket vetoes (32 of 2023-24: bills the governor held until the Legislature ended) have no letter.

fetch() reads the two index pages of each Legislature in the window weekly while a veto's letter is missing, then each
record or calendar of the veto's day (and, when the letter isn't there, of that house's sitting days in the 10 days
before), each file once, a request every 2 seconds, at most --minutes a run; every letter a file holds is kept, by LD, in
data/me/vetoes/<session>/LD958.json ({url, day, lines}); the files read are in data/me/vetoes/index.json. A refusal or
three failures stop the run; nothing here holds the LegiScan job back. messages(session) -> {"HLD958": {"text", "url"}}.

Usage: python3 states/me/vetoes.py [--minutes 4] [--show]
"""
import argparse, html, json, os, re, subprocess, sys, time, urllib.error, urllib.request
from datetime import date, timedelta

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import letters as LT
from states import window as W
from states.me import profile as P

SITE = "https://legislature.maine.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FOLDER = os.path.join(P.DATA, "vetoes")
INDEX = os.path.join(FOLDER, "index.json")
GAP = 2.0


def snum(session):
    return (session - 1761) // 2


def ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def vetoed():
    """[(session, "HLD958", house, day)]: each veto in the window's Legislatures, with the day the house where it started
    took it up (its first "having been returned by the Governor" line there)."""
    from states.me import convert as C
    from states import legiscan_convert as L
    out = []
    for session in sorted(C.sessions()):
        if session + 1 < W.first_year():
            continue
        for b in L.bills(C.RULES.session_folders()[session]):
            if C.RULES.include(b) != "bill":
                continue
            hist = b.get("history") or []
            days = [(h.get("chamber"), h.get("date")) for line, h in zip(C.decode_bill(b, "bill", {}), hist)
                    if any(s[1] == "veto" for s in line) and re.search(r"returned by the Governor|\bveto", h.get("action") or "", re.I)]
            if not days:
                continue
            num = C.RULES.number(b)
            mine = sorted(d for c, d in days if c == num[0] and d)
            out.append((session, num, num[0], mine[0] if mine else min(d for _, d in days if d)))
    return out


def _load():
    try:
        return json.load(open(INDEX, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(d):
    os.makedirs(FOLDER, exist_ok=True)
    with open(INDEX + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=0, sort_keys=True)
    os.replace(INDEX + ".tmp", INDEX)


class Stop(Exception):
    pass


class Getter:
    def __init__(self):
        self.last, self.errors = 0.0, 0

    def __call__(self, url, binary=False):
        time.sleep(max(0.0, self.last + GAP - time.time()))
        self.last = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=90) as r:
                body = r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503):
                raise Stop(f"{url}: HTTP {e.code}")
            if e.code == 404:
                return None
            self.errors += 1
        except Exception as e:
            print(f"me vetoes: {url}: {e}", file=sys.stderr)
            self.errors += 1
        else:
            return body if binary else body.decode("utf-8", "replace")
        if self.errors >= 3:
            raise Stop("three failed requests")
        return False


def house_files(page, sn):
    """{"2025-06-25": [url]} from the House's Legislative Record page (a corrected copy first)."""
    out = {}
    for href in sorted(set(re.findall(rf'href="(/house/Repository/Documents/{sn}/LegislativeRecords/[^"]+\.pdf)"', page, re.I)),
                       key=lambda h: "corrected" not in h):
        m = re.search(r"_(\d{4})(\d{2})(\d{2})(?:_|\.)", href)
        if m:
            out.setdefault(f"{m.group(1)}-{m.group(2)}-{m.group(3)}", []).append(SITE + html.unescape(href))
    return out


def senate_files(page):
    """{"2025-06-25": [url]} from the Senate's calendars page: the Advance Calendar first, then the supplements."""
    out = {}
    for href in re.findall(r'href="([^"]*/uploads/visual_edit/s-(\d{8})[^"]*\.pdf)"', page, re.I):
        url, d = href
        url = url if url.startswith("http") else SITE + url
        day = f"{d[:4]}-{d[4:6]}-{d[6:]}"
        if url not in out.setdefault(day, []):
            out[day].append(url)
    for day in out:
        out[day].sort(key=lambda u: (not re.search(r"s-\d{8}\.pdf$", u), len(u), u))
    return out


def pdf_lines(data, two_columns):
    """A PDF -> its lines in reading order, as (indent, text), with the running heads and page numbers left out."""
    try:
        t = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"], input=data, capture_output=True,
                           timeout=180).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return None
    out = []
    for page in t.split("\f"):
        lines = LT.columns(page) if two_columns else [(len(x) - len(x.lstrip()), x.strip()) for x in page.split("\n")]
        for i, x in lines:
            if re.fullmatch(r"JOURNAL AND LEGISLATIVE RECORD - (?:HOUSE|SENATE),.*|[HS]-\d+|"
                            r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday), [A-Z][a-z]+ \d{1,2}, \d{4}\s+Page \d+", x):
                continue
            out.append((i, x))
    return out


_LD = re.compile(r"\bL\.?\s?D\.?\s*(\d{1,4})\b")


def letters_in(lines):
    """[(LD number, [(indent, text)])]: each governor's veto letter in a record: from the salutation to "Sincerely,",
    the bill being the one the letter vetoes ("I am hereby vetoing LD 958", "I return L.D. 958 unsigned")."""
    out = []
    texts = [t for _, t in lines]
    i = 0
    while i < len(texts):
        if not re.match(r"Dear (?:Honorable )?(?:Members|President|Speaker|Madam|Mr\.)", texts[i]):
            i += 1
            continue
        # A governor's letter: "OFFICE OF THE GOVERNOR" in the lines before the salutation.
        if not any("OFFICE OF THE GOVERNOR" in t.upper() for t in texts[max(0, i - 15):i]):
            i += 1
            continue
        j = next((k for k in range(i + 1, min(len(texts), i + 400)) if re.match(r"Sincerely\b|Respectfully\b", texts[k])), None)
        if j is None:
            i += 1
            continue
        body = lines[i + 1:j]
        joined = " ".join(t for _, t in body)
        m = re.search(r"\bvetoing\s+L\.?\s?D\.?\s*(\d{1,4})\b", joined) or \
            re.search(r"\breturn\s+L\.?\s?D\.?\s*(\d{1,4})\b[^.]{0,40}\bvetoed\b", joined)
        if m and re.search(r"\bveto", joined, re.I):
            out.append((int(m.group(1)), body))
        i = j + 1
    return out


def paragraphs(body):
    """A letter's lines -> paragraphs: a new one at a blank line after a sentence's end, at a line indented past the
    margin, or after a line well short of the text's width that ends a sentence (the House record sets letters
    block-style, with no blank lines or indents)."""
    from collections import Counter
    texts = [t for _, t in body if t]
    lens = sorted(len(t) for t in texts)
    width = lens[int(len(lens) * 0.95)] if lens else 0
    margin = Counter(i for i, t in body if t).most_common(1)
    margin = margin[0][0] if margin else 0
    out, cur, blank, prev = [], [], False, margin
    for i, t in body:
        if not t:
            blank = True
            continue
        # (A sentence's end on a line the next line's first word would have fitted on. An indent starts a paragraph only
        # where the line before wasn't indented as far: a quotation or list set in, block-style, keeps its lines.)
        fits = len(cur[-1]) + 1 + len(t.split()[0]) < width - 4 if cur else False
        if cur and not cur[-1].endswith(",") and ((i - margin >= 3 and i >= prev + 3) or (blank and re.search(r"[.:;!?”\"]$", cur[-1]))
                                                  or (fits and re.search(r"[.:!?”\"]$", cur[-1]) and re.match(r"[A-Z“\"(]", t))):
            out.append(cur)
            cur = []
        cur.append(t)
        blank, prev = False, i
    if cur:
        out.append(cur)
    res = []
    for p in out:
        s = ""
        for t in p:
            s = s + t if s.endswith("-") and not s.endswith(" -") and re.match(r"[a-z]", t) and not re.search(r"\w-\w+-$", s) \
                else (f"{s} {t}" if s else t)
        res.append(re.sub(r"\s+", " ", s).strip())
    return res


_OPENING = re.compile(r'^By the (?:authority|Authority)\b.*?\bvetoing\s+L\.?\s?D\.?\s*\d+,?\s*(?:[“"]?(?:An? |Resolve|Act\b)[^.]*?(?:\.[”"]?|$))?\s*', re.S)
def _closing(p):
    """A paragraph less its closing sentence, the one returning the bill ("For these reasons, I return L.D. 958 unsigned
    and vetoed, and I urge the Legislature to sustain this veto."; "Because this bill is ambiguous ..., I return L.D. 373
    unsigned and vetoed ..."; "For these reasons I am returning L.D. 2246 unsigned and vetoed.")."""
    safe = re.sub(r"\b([A-Z])\.(?=\s?[A-Z]\.)|\b(L\.\s?D|P\.\s?L|Ch|No|v|U\.S|S\. Ct|Sec)\.", lambda m: m.group(0).replace(".", "\x00"), p)
    sents = re.split(r"(?:(?<=[.!?])|(?<=[.!?][”\"]))\s+(?=[A-Z“\"])", safe)
    if sents and re.search(r"\b(?:return|am returning|returning)\s+L[.\x00]?\s?D[.\x00]?\s*\d+.*\bvetoed\b", sents[-1]):
        sents = sents[:-1]
        if sents and re.fullmatch(r"(?:I (?:respectfully )?urge the Legislature to sustain (?:this|my) veto\.)", sents[-1]):
            sents = sents[:-1]
    return " ".join(sents).replace("\x00", ".").strip()


def reasons(body):
    paras = paragraphs(body)
    out = []
    for k, p in enumerate(paras):
        if k == 0:
            p = _OPENING.sub("", p).strip()
        p = _closing(p)
        if p and re.search(r"[a-z]{3}", p):
            out.append(p)
    out = LT.cut(out).split("\n")
    while out and not re.search(r"[.!?”\")]$", out[-1]):
        out.pop()  # a paragraph cut short where the text kept ends
    return "\n".join(out)


def fetch(minutes=4):
    stop = time.time() + minutes * 60
    get = Getter()
    index = _load()
    today = date.today()
    wanted = [v for v in vetoed() if not os.path.exists(os.path.join(FOLDER, str(v[0]), f"LD{v[1][3:]}.json"))]
    read = index.setdefault("read", {})
    lists = index.setdefault("lists", {})
    got = files = 0
    try:
        for session, num, house, day in sorted(wanted, key=lambda v: v[3]):
            if time.time() > stop:
                break
            if os.path.exists(os.path.join(FOLDER, str(session), f"LD{num[3:]}.json")):
                continue  # found in a file read for another veto
            sn = snum(session)
            key = f"{house}{sn}"
            lst = lists.get(key) or {}
            if not lst.get("checked") or (day not in (lst.get("days") or {})
                                          and lst["checked"] <= (today - timedelta(days=7)).isoformat()):
                url = f"{SITE}/house/Documents/LegislativeRecord?Legislature={sn}" if house == "H" else f"{SITE}/{ordinal(sn)}-senate-calendars"
                page = get(url)
                if page:
                    lst = {"checked": today.isoformat(), "days": house_files(page, sn) if house == "H" else senate_files(page)}
                    lists[key] = lst
                    _save(index)
            days = dict(lst.get("days") or {})
            if day not in days:
                # A file named with the wrong year: the House's record of July 25, 2023 is "..._20240725.pdf" (no House
                # sitting that day in 2024). The letter's own LD decides what it's kept under, so a wrong guess can't
                # misfile one.
                other = f"{session + 1 if day[:4] == str(session) else session}{day[4:]}"
                if other in days:
                    days[day] = days[other]
            near = [d for d in sorted(days, reverse=True) if d < day and (date.fromisoformat(day) - date.fromisoformat(d)).days <= 10]
            found = False
            for d in [day] + near:
                for url in days.get(d) or []:
                    if time.time() > stop:
                        break
                    if url not in read:
                        body = get(url, binary=True)
                        if body is False:
                            continue
                        lines = pdf_lines(body, house == "H") if body and body[:5] == b"%PDF-" else []
                        if lines is None:
                            continue  # no pdftotext: tried again next run
                        hits = letters_in(lines)
                        files += 1
                        for ld, body_lines in hits:
                            path = os.path.join(FOLDER, str(session), f"LD{ld}.json")
                            if not os.path.exists(path):
                                os.makedirs(os.path.dirname(path), exist_ok=True)
                                with open(path + ".tmp", "w", encoding="utf-8") as f:
                                    json.dump({"url": url, "day": d, "lines": body_lines}, f, ensure_ascii=False)
                                os.replace(path + ".tmp", path)
                                got += 1
                        read[url] = {"read": today.isoformat(), "letters": [ld for ld, _ in hits]}
                        _save(index)
                    if os.path.exists(os.path.join(FOLDER, str(session), f"LD{num[3:]}.json")):
                        found = True
                        break
                if found:
                    break
    except Stop as e:
        print(f"me vetoes: {e}; stopping for this run", file=sys.stderr)
    _save(index)
    left = [v[1] for v in vetoed() if not os.path.exists(os.path.join(FOLDER, str(v[0]), f"LD{v[1][3:]}.json"))]
    print(f"me vetoes: {files} records read, {got} letters found; without a letter: {len(left)}"
          + (f" ({' '.join(left[:40])})" if left else ""), file=sys.stderr)


def messages(session):
    """{"HLD958": {"text", "url"}} for the session's vetoes with a letter."""
    folder = os.path.join(FOLDER, str(session))
    have = {}
    for name in os.listdir(folder) if os.path.isdir(folder) else []:
        m = re.match(r"LD(\d+)\.json$", name)
        if m:
            have[int(m.group(1))] = json.load(open(os.path.join(folder, name), encoding="utf-8"))
    out = {}
    if not have:
        return out
    from states.me import convert as C
    from states import legiscan_convert as L
    for b in L.bills(C.RULES.session_folders()[session]) if session in C.RULES.session_folders() else []:
        num = C.RULES.number(b)
        d = have.get(int(num[3:])) if re.fullmatch(r"[HS]LD\d+", num) else None
        if d:
            text = reasons([tuple(x) for x in d["lines"]])
            if text:
                out[num] = {"text": text, "url": d["url"], "day": d["day"]}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=4)
    ap.add_argument("--show", action="store_true", help="only show what's saved")
    a = ap.parse_args()
    if not a.show:
        fetch(a.minutes)
    else:
        vs = vetoed()
        for s in sorted({v[0] for v in vs}):
            ms = messages(s)
            mine = [v for v in vs if v[0] == s]
            print(s, f"vetoes with a letter possible (pocket vetoes left out) {len(mine)}, letters {len(ms)}")
            for _, num, house, day in mine:
                m = ms.get(num)
                print(" ", num, day, (m["text"][:200].replace("\n", " | ") if m else "-"))

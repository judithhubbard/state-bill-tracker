#!/usr/bin/env python3
"""Kansas governor's veto messages, from the Secretary of State's Session Laws of Kansas (sos.ks.gov; its robots.txt
bars only /api/, /ent/ and old Kansas Register volumes). Each year's Session Laws page lists "Governor's Message
Regarding" rows linking one clean HTML page per message: sessionlaws/2025/Message-15-HB-2291.html (2023-25: "Message-",
2026: "Messages-"; 2024's three letters on one day "Message-24-1-SB-37.html"). A message is a whole veto ("I hereby veto
House Bill 2291"), a line-item veto of an appropriation ("I hereby line-item veto ..."), or a bill let become law
without the signature ("I am letting ... become law without my signature"); the last kind isn't shown (the page has no
place for it). About 21-37 a year.

fetch.py keeps the two index pages (session-laws.html daily, session-laws-archive.html weekly: its session_laws()).
fetch() reads each message listed there that isn't saved yet, once, a request every 2 seconds, and keeps its paragraphs
in data/ks/vetoes/<year>/<file name>.json ({"url", "read", "heading", "paras"}). A failed request is tried again next
run; nothing here holds the run back. messages(year) reads them: {"HB2291": {"text", "url", "kind", "day"}}.

The file names have typos now and then (the chapter pages' do: convert.py's chapters()), so the bill is the one the
closing sentence names ("I hereby veto Senate Bill 24": 2025's Message-27-SB-27, whose file name, link and heading all
say SB 27), else the one the file name, the link's words and the page's own heading name most.

Usage: python3 states/ks/vetoes.py [year ...]   (fetch.py calls fetch() each run)
"""
import html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.ks import profile as P

SOS = "https://www.sos.ks.gov/publications/"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FOLDER = os.path.join(P.DATA, "vetoes")
INDEXES = ("session-laws.html", "session-laws-archive.html")
LINK = re.compile(r'<a href="(sessionlaws/(\d{4})/Messages?-[\w-]+?\.html)"[^>]*>([^<]*)</a>', re.I)
FILE = re.compile(r"Messages?-\d+(?:-\d+)?-(HB|SB)-0*(\d+)\.html$", re.I)


def _bill_words(t):
    """'House Substitute for Senate Bill No. 244' -> 'SB244' (the bill substituted keeps its number)."""
    m = re.search(r"\b(House|Senate)\s+Bill\s+(?:No\.\s*)?(\d+)", t or "")
    if m:
        return f"{m.group(1)[0]}B{int(m.group(2))}"
    m = re.search(r"\bfor\s+Bill\s+(?:No\.\s*)?(\d+)", t or "")  # "Senate Substitute for Bill 2056" (2025's index)
    if m:
        n = int(m.group(1))
        return f"{'H' if n >= 2000 else 'S'}B{n}"
    return None


def listed():
    """[(year, url, file bill, link words)] from the index pages fetch.py keeps."""
    out, seen = [], set()
    for name in INDEXES:
        try:
            t = open(os.path.join(P.DATA, name), encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for href, y, words in LINK.findall(t):
            if href in seen:
                continue
            seen.add(href)
            f = FILE.search(href)
            out.append((int(y), SOS + href, f"{f.group(1).upper()}{int(f.group(2))}" if f else None,
                        html.unescape(words).strip()))
    return out


def _path(year, url):
    return os.path.join(FOLDER, str(year), url.rsplit("/", 1)[1].replace(".html", ".json"))


def _get(url):
    time.sleep(2)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            return r.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError):
        return None


def page_parts(t):
    """A message page -> (heading, [paragraphs]): the <p>s of its content, from "MESSAGES FROM THE GOVERNOR" on."""
    i = t.find("session-laws-bill-chapter")
    j = t.find("End of Page Content", i)
    if i < 0:
        return None, []
    body = t[i:j if j > 0 else len(t)]
    paras = []
    for p in re.findall(r"(?s)<p\b[^>]*>(.*?)</p>", body):
        p = html.unescape(re.sub(r"<[^>]+>", "", p.replace("<br />", " ").replace("<br>", " ")))
        p = re.sub(r"\s+", " ", p.replace("\xa0", " ")).strip()
        if p:
            paras.append(p)
    head = next((p for p in paras if re.search(r"\bBill\b", p) and len(p) < 120), "")
    return head, paras


def fetch(minutes=5):
    stop = time.time() + minutes * 60
    got = failed = 0
    for year, url, _, _ in listed():
        path = _path(year, url)
        if os.path.exists(path):
            continue
        if time.time() > stop:
            break
        t = _get(url)
        head, paras = page_parts(t or "")
        if not paras:
            failed += 1
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"url": url, "read": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "heading": head, "paras": paras}, f, ensure_ascii=False)
        os.replace(path + ".tmp", path)
        got += 1
    print(f"veto messages: {got} new" + (f", {failed} not read (tried again next run)" if failed else ""), flush=True)


_SKIP = re.compile(r"^(?:MESSAGES? FROM THE GOVERNOR|(?:\w+ )*(?:Substitute for )*(?:House|Senate) Bill No\.? ?\d+|"
                   r"An Act\b.*|Message to the (?:Legislature|Senate|House).*|Dated [A-Z][a-z]+ \d{1,2}, \d{4}\.?|"
                   r"Laura Kelly, Governor|[A-Z][a-z]+ [A-Z]\.? ?[A-Z]?[a-z]*, Governor)$")
# The closing formula: "Therefore, pursuant to Article 2, Section 14(a) of the Constitution ..., I hereby veto House
# Substitute for Senate Bill 244." (and the line-item kind's "... I hereby line-item veto the following items ...").
_FORMULA = re.compile(r"^(?:Therefore, |Accordingly, |For (?:these|this|the above|the foregoing) reasons?, )?"
                      r"(?:and )?(?:pursuant to|under) Article 2, Section 14\b[^.]*\.$", re.I)
_DAY = re.compile(r"^Dated ([A-Z][a-z]+ \d{1,2}, \d{4})")


def kind_of(text):
    if re.search(r"without my signature", text, re.I):
        return "nosign"
    if re.search(r"line[- ]item", text, re.I):
        return "line-item"
    if re.search(r"\bI (?:hereby )?veto\b|\bI am vetoing\b|\bI have vetoed\b", text, re.I):
        return "absolute"
    return None


def messages(year):
    """{"HB2291": {"text", "url", "kind", "day"}}: the year's messages, kind "absolute", "line-item" or "nosign"."""
    out = {}
    folder = os.path.join(FOLDER, str(year))
    links = {url: (fb, words) for y, url, fb, words in listed() if y == year}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        d = json.load(open(os.path.join(folder, name), encoding="utf-8"))
        fb, words = links.get(d["url"], (None, ""))
        if not fb:
            f = FILE.search(d["url"])
            fb = f"{f.group(1).upper()}{int(f.group(2))}" if f else None
        said = [x for x in (fb, _bill_words(words), _bill_words(d.get("heading"))) if x]
        if not said:
            continue
        bill = max(set(said), key=lambda x: (said.count(x), x == _bill_words(d.get("heading"))))
        paras = d["paras"]
        # The operative sentence decides when it names a bill: 2025's Message-27-SB-27 (file name, link and heading
        # all "Senate Bill 27") is the veto of SB 24, "I hereby veto Senate Bill 24", the Promise scholarship bill.
        act = next((_bill_words(p) for p in reversed(paras) if re.search(
            r"\bI (?:hereby |am )?(?:line[- ]item )?veto(?:ing)?\b|without my signature", p, re.I) and _bill_words(p)), None)
        if act:
            bill = act
        full = "\n".join(paras)
        day = next((datetime.strptime(m.group(1), "%B %d, %Y").date().isoformat()
                    for p in paras for m in [_DAY.match(p)] if m), "")
        # The reasons: what follows "Message to the Legislature ..." (or the act's title), less the closing formula.
        start = next((i + 1 for i, p in enumerate(paras) if p.startswith("Message to the")), None)
        if start is None:
            start = next((i + 1 for i, p in enumerate(paras) if p.startswith("An Act")), 0)
        body = [p for p in paras[start:] if not _SKIP.match(p) and not _FORMULA.match(p)]
        text = L.cut(body)
        if text:
            out[bill] = {"text": text, "url": d["url"], "kind": kind_of(full), "day": day}
    return out


if __name__ == "__main__":
    ys = [int(a) for a in sys.argv[1:]]
    if not ys:
        fetch(minutes=10)
        ys = sorted({y for y, *_ in listed()})
    for y in ys:
        ms = messages(y)
        print(y, len(ms), {k: sum(1 for m in ms.values() if m["kind"] == k) for k in ("absolute", "line-item", "nosign", None)})
        for b, m in sorted(ms.items()):
            print(" ", b, m["kind"], m["day"], m["text"][:140].replace("\n", " | "))

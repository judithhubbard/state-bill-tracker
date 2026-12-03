#!/usr/bin/env python3
"""Nebraska governor's veto letters, from the Legislative Journal (nebraskalegislature.gov; robots.txt allows it, crawl
delay 3, as fetch.py reads the site). Each vetoed bill's page (data/ne/<year>/bills/LB839.html, saved by fetch.py) lists
"Returned by Governor without approval on April 16, 2026" (a line-item veto: "Approved by Governor with line-item veto
on ...") with a link to the session's journal at the page the governor's letter is printed on:
/FloorDocs/109/PDF/Journal/r2journal.pdf#page=1705. The letter is read from that page and the next few.

fetch() downloads a session's journal (one PDF a session, r1journal.pdf or r2journal.pdf) when a vetoed bill's pages
aren't saved yet, at most weekly, and keeps only those pages' text: data/ne/vetoes/<legislature>/<LB839>.txt (the
journal isn't kept). messages(year) reads them: {"LB839": {"text", "kind", "url"}}: the letter, from its salutation to
"Sincerely", only when it names the bill; the reasons only (the opening formula left out).

Written 2026-12-02 without seeing a journal page: nebraskalegislature.gov didn't answer from the owner's computer that
day (TLS reset), so the reading rules are deliberately strict (a salutation, a "Sincerely" within the next pages, and
the bill named in between), and the first GitHub run's text should be read over (states/ne/NOTES.md).

Usage: python3 states/ne/vetoes.py [year ...]
"""
import glob, json, os, re, subprocess, sys, tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.ne import profile as P

SITE = "https://nebraskalegislature.gov"
FOLDER = os.path.join(P.DATA, "vetoes")
PAGES = 4  # pages read from the one the bill page links
ROW = re.compile(r"(?s)<td[^>]*>\s*((?:Returned by Governor without approval|Approved by Governor with line-item veto)[^<]*)</td>"
                 r"\s*<td[^>]*>\s*<a\s+href='(/FloorDocs/(\d+)/PDF/Journal/(r\d)journal\.pdf)#page=(\d+)'")


def needed(year):
    """{"LB839": (journal path, legislature, page, kind)} from the year's saved bill pages."""
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(year), "bills", "*.html")):
        try:
            t = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if "by Governor" not in t:
            continue
        for what, path, leg, _, page in ROW.findall(t):
            bill = os.path.basename(f)[:-5]
            kind = "line-item" if "line-item" in what else "absolute"
            if bill not in out or kind == "absolute":
                out[bill] = (path, leg, int(page), kind)
    return out


def _state():
    try:
        return json.load(open(os.path.join(FOLDER, "state.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def fetch(years, request, today=None):
    """request: fetch.py's request() (its pace and refusals)."""
    today = today or date.today()
    st = _state()
    wants = {}
    for y in years:
        for bill, (path, leg, page, kind) in needed(y).items():
            if not os.path.exists(os.path.join(FOLDER, leg, f"{bill}.txt")):
                wants.setdefault(path, []).append((bill, leg, page, kind))
    got = 0
    for path, bills in sorted(wants.items()):
        if st.get(path, "") > (today - timedelta(days=7)).isoformat():
            continue
        body = request(path, f"journal {path.rsplit('/', 1)[1]}", binary=True)
        st[path] = today.isoformat()
        if not isinstance(body, bytes) or body[:5] != b"%PDF-":
            continue
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(body)
            f.flush()
            for bill, leg, page, kind in bills:
                try:
                    txt = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-f", str(page), "-l", str(page + PAGES - 1),
                                          f.name, "-"], capture_output=True, timeout=300).stdout.decode("utf-8", "replace")
                except (OSError, subprocess.SubprocessError):
                    continue
                if txt.strip():
                    os.makedirs(os.path.join(FOLDER, leg), exist_ok=True)
                    with open(os.path.join(FOLDER, leg, f"{bill}.txt"), "w", encoding="utf-8") as out:
                        out.write(f"{kind}\t{SITE}{path}#page={page}\n" + txt)
                    got += 1
    os.makedirs(FOLDER, exist_ok=True)
    with open(os.path.join(FOLDER, "state.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, indent=0, sort_keys=True)
    print(f"veto letters: {got} read from {len(wants)} journals wanted", flush=True)


_SALUTE = re.compile(r"^(?:Dear .{2,80}|(?:Mr\.|Madam) President,.{0,120}|.{0,80}Members of the (?:Nebraska )?Legislature)[,:]$")
_OPEN = re.compile(r"^(?:With this letter, )?I (?:am returning|hereby return|return)\b[^.]{0,300}\bLB ?\d+[A-Z]?\b[^.]{0,300}"
                   r"(?:without my (?:signature|approval)|with my objections?)[^.]{0,200}\.\s*", re.I)


_HEAD = re.compile(r"^(?:\d+\s+LEGISLATIVE JOURNAL|[A-Z]+(?:-[A-Z]+)? DAY - [A-Z]+ \d+, \d{4}(?:\s+\d+)?)$")
_START = re.compile(r"^(?:With this letter, )?I (?:am returning|hereby return|return)\b")


def letter(txt, bill):
    """The letter on the saved pages: its paragraphs from the salutation to "Sincerely", or [] unless it names the bill.
    The journal's running heads ("878 LEGISLATIVE JOURNAL", "SIXTIETH DAY - APRIL 17, 2026 1703") and the blank lines
    after them are dropped; a letter whose salutation is on the page before the linked one (LB 319 of 2025) is read
    from its first line, "With this letter, I am returning LB 319 ..."; footnote marks ("... fentanyl. 1") are taken
    off when the page has the footnotes (LB 307 of 2024)."""
    lines, skip = [], False
    for page in txt.split("\f"):
        for i, t in L.columns(page):
            if _HEAD.match(t):
                skip = True
                continue
            if skip and not t:
                continue
            skip = False
            lines.append((i, t))
    texts = [t for _, t in lines]
    num = bill[2:]
    # The journal adds "e" to a bill with the emergency clause ("LB 287e", "LB878e").
    named = re.compile(rf"\bLB ?{num}e?\b|Legislative Bill {num}\b")
    starts = [s for s, t in enumerate(texts) if _SALUTE.match(t)]
    starts += [s - 1 for s, t in enumerate(texts) if _START.match(t) and named.search(" ".join(texts[s:s + 2]))
               and not any(0 <= s - k < len(texts) and _SALUTE.match(texts[s - k]) for k in (1, 2, 3))]
    for s in sorted(starts):
        e = next((j for j in range(s + 1, min(s + 250, len(texts))) if re.match(r"Sincerely,?$|Respectfully,?$", texts[j])), None)
        if e is None:
            continue
        body = lines[s + 1:e]
        if not any(named.search(x) for _, x in body):
            continue
        paras = L.paragraphs(body)
        if paras:
            tail = "\n".join(texts[e:e + 80])
            if re.search(r"^_{8,}$", tail, re.M):
                for k in sorted(set(re.findall(r"^(\d{1,2})$", tail.split("_" * 8, 1)[-1], re.M)), key=len, reverse=True):
                    paras = [re.sub(rf"(?<=[.?!\u201d\"]) ?{k}(?=\s|$)", "", p) for p in paras]
            return paras
    return []


def messages(year):
    out = {}
    legs = {leg for _, leg, _, _ in needed(year).values()}
    for bill, (path, leg, page, kind) in needed(year).items():
        try:
            raw = open(os.path.join(FOLDER, leg, f"{bill}.txt"), encoding="utf-8").read()
        except OSError:
            continue
        head, _, txt = raw.partition("\n")
        paras = letter(txt, bill)
        if paras:
            paras[0] = _OPEN.sub("", paras[0]).strip()
            text = L.cut([p for p in paras if p])
            if text:
                out[bill] = {"text": text, "kind": kind, "url": head.split("\t")[-1]}
    return out


if __name__ == "__main__":
    for y in [int(a) for a in sys.argv[1:]] or [2023, 2024, 2025, 2026]:
        print(y, "vetoes linked to the journal:", len(needed(y)))
        for b, m in sorted(messages(y).items()):
            print(" ", b, m["kind"], len(m["text"]), m["text"][:250].replace("\n", " | "))

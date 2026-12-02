#!/usr/bin/env python3
"""West Virginia governor's veto messages. The Legislature's "Actions by the Governor" list of vetoed bills
(ActionsbyGov.cfm?actype=VETOED, which fetch.py keeps as data/wv/<year>/lists/gov_vetoed.html: daily for the current
year, weekly for past ones) links each bill's letter in its Message column:
/Bill_Text_HTML/<year>_SESSIONS/RS/veto_messages/SB158_veto.pdf (2026's in lower case, "hb4002_veto.pdf"). The list
also keeps bills vetoed and then passed again to meet the governor's objections (SB 369 of 2025, now SIGNED): their
letters aren't shown (the bill is a law, not passed over the veto). 2023's one veto has no link.

The letters are to the Secretary of State (after the session) or the house's presiding officer (during it): "Re:
Enrolled Committee Substitute for Senate Bill 158 / Dear Secretary Warner: / Pursuant to Section Fourteen, Article VII of
the Constitution of the State of West Virginia, I hereby disapprove and return the Enrolled ... Senate Bill 158 with the
following objections: / [the reasons] / As a result of these issues, I hereby disapprove and return ... / Sincerely".
Only the reasons are kept. 2024-25's PDFs are scans with a text layer the office made; 2026's are bare scans (a copier's,
"RICOH MP 6055"), read by OCR (states/letters.py, approved by the owner 2026-11-22). Either way the page links the
original.

fetch() reads each listed letter once (letters.scanned()), a request every 2 seconds, into data/wv/vetoes/<year>/
<SB158>.json; a failed one is tried again next run; never holds the run back. messages(year): {"SB158": {"text", "url",
"ocr": True}}.

Usage: python3 states/wv/vetoes.py [year ...]   (fetch.py calls fetch() each run)
"""
import html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.wv import profile as P

SITE = "https://www.wvlegislature.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
FOLDER = os.path.join(P.DATA, "vetoes")
ROW = re.compile(r"(?s)<tr>(.*?)</tr>")
BILL = re.compile(r">\s*([HS]B)\s+(\d+)\s*</a>")
MSG = re.compile(r'href="([^"]*/veto_messages/[^"]+)"', re.I)


def listed(year):
    """[(bill, url, status)] from the year's VETOED list."""
    try:
        t = open(os.path.join(P.DATA, str(year), "lists", "gov_vetoed.html"), encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    out = []
    for row in ROW.findall(t):
        b, m = BILL.search(row), MSG.search(row)
        if not (b and m):
            continue
        cells = [re.sub(r"<[^>]+>|\s+", " ", c).strip() for c in re.findall(r"(?s)<td\b[^>]*>(.*?)</td>", row)]
        out.append((f"{b.group(1)}{int(b.group(2))}", urllib.parse.urljoin(SITE, html.unescape(m.group(1))),
                    cells[2] if len(cells) > 2 else ""))
    return out


def _get(url):
    time.sleep(2)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=90) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        return b"" if e.code == 404 else None
    except (urllib.error.URLError, OSError):
        return None
    return body if body[:5] == b"%PDF-" else b""


def fetch(years, minutes=5):
    stop = time.time() + minutes * 60
    got = 0
    for year in sorted(years, reverse=True):
        folder = os.path.join(FOLDER, str(year))
        for bill, url, _ in listed(year):
            if time.time() > stop:
                break
            if not os.path.exists(os.path.join(folder, f"{bill}.json")):
                got += L.scanned(folder, bill, url, _get) is not None
    print(f"veto messages: {got} new", flush=True)


_SALUTE = r"^(?:Dear\s+)?(?:Secretary|President|Speaker|Mr\.|Madam|Madame)\b[^.]{0,60}[:;,]$"
# The opening formula, alone or before the first reasons ("... I hereby disapprove and return Enrolled House Bill 5014.
# This bill appropriates ..."), and the closing one.
_OPEN = re.compile(r"^Pursuant to Section [\w-]+, Article [VIX]+ of ?the Constitution of ?the State of ?West Virginia,? I hereby "
                   r"disapprove and return (?:the )?Enrolled .*?(?:with the following objections ?[:.]|\bBill \d+\.)\s*", re.I)
_CLOSE = re.compile(r"\s*(?:(?:As a result of|For) (?:these|the foregoing|the above|this) (?:issues|reasons?|concerns?),?|"
                    r"Accordingly,|Therefore,|For these reasons,)\s*I hereby disapprove and return (?:the )?Enrolled [^.]*\.\s*$", re.I)

# The letterhead's footer, on the first page only (so ocr_letter() doesn't drop it as repeated).
_FOOT = re.compile(r"^State Capitol\W{1,4}1900 Kanawha", re.I)


def reasons(raw, year):
    paras = L.ocr_letter(raw.replace("\r", ""), governor=P.governor_on(f"{year}-06-30"), start=_SALUTE)
    out = []
    for p in paras:
        p = _CLOSE.sub("", _OPEN.sub("", p)).strip()
        if p and not _FOOT.search(p):
            out.append(p)
    return L.cut(out)


def messages(year):
    out = {}
    links = {b: (u, st) for b, u, st in listed(year)}
    folder = os.path.join(FOLDER, str(year))
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        d = json.load(open(os.path.join(folder, name), encoding="utf-8"))
        bill = name[:-5]
        text = reasons(d.get("raw") or "", year)
        if text:
            out[bill] = {"text": text, "url": d["url"], "ocr": True, "status": links.get(bill, ("", ""))[1]}
    return out


if __name__ == "__main__":
    ys = [int(a) for a in sys.argv[1:]] or list(range(2023, date.today().year + 1))
    if os.environ.get("FETCH") == "1":
        fetch(ys, minutes=10)
    for y in ys:
        ms = messages(y)
        print(y, f"listed {len(listed(y))}, letters {len(ms)}")
        for b, m in sorted(ms.items()):
            print(" ", b, m["status"], m["text"][:150].replace("\n", " | "))

#!/usr/bin/env python3
"""Ohio governor's veto messages, from each vetoed bill's documents page on www.legislature.ohio.gov (robots.txt:
"User-agent: *", "Disallow:"; the same pages analyses.py reads). A bill the governor vetoed, or signed with items of an
appropriation vetoed, lists under "Additional Documents" a "Veto Message" PDF
(/assets/legislation/legislation-documents/136/VetoMessageSubHB472.pdf; a line-item veto also "Disapproved Language").
The messages are scans with no text layer (a Canon copier's PDFs): read once by OCR (states/letters.py's scanned()).

A whole veto's message: "STATEMENT OF THE REASONS FOR THE VETO OF SUBSTITUTE HOUSE BILL 472 ... Pursuant to Article II,
Section 16, of the Ohio Constitution, ... I hereby disapprove of Substitute House Bill 472 and set forth the following
reasons for so doing ..." [the reasons] "IN WITNESS WHEREOF, I have hereunto subscribed my name ...". A line-item
veto's: "... I hereby disapprove the following items ..." then each "ITEM NUMBER 1", the boxed text deleted ("On page
number 47, delete the boxed text ..."), the reasons, "For these reasons, a partial veto is in the public interest."
Only the reasons are kept (the opening formula, the page-by-page deletions and the closing formulas left out); a long
budget message is read for its first pages (letters.OCR_PAGES).

Which bills: those whose actions (data/oh/<session>/bills/<HB472>.json) have a "Veto receipt" or "Line item veto
receipt". fetch() reads each one's documents page until it links a message (weekly for a year after the veto, then
monthly), then the message once, into data/oh/vetoes/<session>/<HB472>.json; the pages' links are in
data/oh/vetoes/index.json. A request every 2 seconds, at most a few minutes a run; a 403/429 stops it; it never holds the
run back. messages(session) reads them: {"HB472": {"text", "url", "kind": "absolute" | "line-item", "ocr": True}}.

Usage: python3 states/oh/vetoes.py [session ...]   (FETCH=1 to read what's due first; fetch.py calls fetch() each run)
"""
import glob, html, json, os, re, sys, time
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.oh import profile as P
from states.oh import analyses as A

FOLDER = os.path.join(P.DATA, "vetoes")
INDEX = os.path.join(FOLDER, "index.json")
LINK = re.compile(r'href="([^"]+\.pdf)"[^>]*>\s*<span>\s*Veto Message\s*</span>', re.I)
RECEIPT = re.compile(r"^(line item )?veto receipt", re.I)


def ga(session):
    """2025 -> 136 (the 136th General Assembly, 2025-26)."""
    return (session - 1753) // 2


def vetoed(session):
    """{"HB472": ("absolute" | "line-item", day of the receipt)} from the bills' actions."""
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            raw = open(f, encoding="utf-8").read()
        except OSError:
            continue
        if "eto receipt" not in raw.lower():
            continue
        for a in json.loads(raw).get("actions") or []:
            m = RECEIPT.match((a.get("action") or "").strip())
            if m:
                kind = "line-item" if m.group(1) else "absolute"
                day = (a.get("occurred") or "")[:10]
                bill = os.path.basename(f)[:-5]
                if bill not in out or out[bill][0] == "line-item":
                    out[bill] = (kind, day)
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


def fetch(sessions, minutes=4, today=None):
    today = today or date.today()
    if not L.ocr_ready():
        print("veto messages: pdftoppm or tesseract isn't installed; skipped", flush=True)
        return
    stop = time.time() + minutes * 60
    index = _load()
    ctx = A.context()
    got = pages = 0
    try:
        for session in sorted(sessions, reverse=True):
            seen = index.setdefault(str(session), {})
            for bill, (kind, day) in sorted(vetoed(session).items()):
                if time.time() > stop:
                    break
                x = seen.setdefault(bill, {})
                path = os.path.join(FOLDER, str(session), f"{bill}.json")
                if x.get("url") and os.path.exists(path):
                    continue
                if not x.get("url"):
                    old = day and (today - date.fromisoformat(day)).days > 365
                    if x.get("checked") and x["checked"] > (today - timedelta(days=30 if old else 7)).isoformat():
                        continue
                    page = A.get(f"{A.SITE}/legislation/{ga(session)}/{bill.lower()}/documents", ctx)
                    pages += 1
                    if page is False:
                        continue
                    m = LINK.search((page or b"").decode("utf-8", "replace"))
                    x.update(checked=today.isoformat(), url=(A.SITE + html.unescape(m.group(1)) if m and m.group(1).startswith("/")
                                                              else html.unescape(m.group(1)) if m else ""), kind=kind)
                    _save(index)
                    if not x["url"]:
                        continue
                rec = L.scanned(os.path.join(FOLDER, str(session)), bill, x["url"], lambda u: A.get(u, ctx) or None)
                got += rec is not None
    except A.Refused as e:
        print(f"veto messages: {e}; stopping for this run", flush=True)
    _save(index)
    print(f"veto messages: {pages} documents pages read, {got} messages read", flush=True)


_START = r"reasons for so doing|reasons therefor|set forth (?:below )?the (?:following )?reasons"
_END = r"^IN WITNESS WHEREOF\b|^This will acknowledge the receipt"
_DROP = re.compile(r"^(?:ITEM NUMBER \d+\b.*|On page (?:number )?\d+\b.*delete\b.*|Page \d+ of \d+|"
                   r"(?:For (?:these|this|the foregoing|all of these) reasons?,? )?(?:a|the|this) (?:partial )?veto (?:of this item )?is in the public interest\.?|"
                   r"(?:Therefore|Accordingly),? (?:a|the|this) (?:partial )?veto is in the public interest\.?)$", re.I)


def reasons(raw, day):
    paras = L.ocr_letter(raw.replace("\r", ""), governor=P.governor_on(day or date.today().isoformat()), start=_START, end=_END)
    out = []
    for p in paras:
        # A closing formula at the end of a paragraph of reasons ("... so little benefit. Therefore, this veto is in the
        # public interest.") goes; the reasons before it stay.
        p = re.sub(r"\s*(?:\bIN WITNESS WHEREOF\b|[^.]*\bI have hereunto subscribed\b).*$", "", p)  # (OCR ran the signature block into the last paragraph)
        p = re.sub(r"\s*(?:Therefore|Accordingly|For (?:these|this|the foregoing|the) reasons?(?: set forth| stated)?(?: above)?),? "
                   r"(?:a|the|this) (?:partial )?veto(?: of (?:this|these|the) items?)? is in the public interest\.$", "", p).strip()
        if p and not _DROP.match(p) and not re.search(r"\bdelete the boxed text\b", p, re.I):
            out.append(p)
    # The next item's heading ("Court of Claims Procedure for Open Meetings Law Violations"), or a paragraph cut short,
    # where the text kept ends.
    out = L.cut(out).split("\n")
    while out and not re.search(r"[.!?”\")]$", out[-1]):
        out.pop()
    return "\n".join(out)


def messages(session):
    """{"HB472": {"text", "url", "kind", "ocr": True}}: the session's messages."""
    out = {}
    index = _load().get(str(session), {})
    folder = os.path.join(FOLDER, str(session))
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        d = json.load(open(os.path.join(folder, name), encoding="utf-8"))
        bill = name[:-5]
        raw = d.get("raw") or ""
        kind = "line-item" if re.search(r"VETO(?:ES)? OF ITEMS|disapprove (?:of )?the following items", raw, re.I) else \
            (index.get(bill) or {}).get("kind") or "absolute"
        text = reasons(raw, (index.get(bill) or {}).get("checked"))
        if text:
            out[bill] = {"text": text, "url": d["url"], "kind": kind, "ocr": bool(d.get("ocr"))}
    return out


if __name__ == "__main__":
    ss = [int(a) for a in sys.argv[1:]] or [2021, 2023, 2025]
    if os.environ.get("FETCH") == "1":
        fetch(ss, minutes=10)
    for s in ss:
        v = vetoed(s)
        ms = messages(s)
        print(s, f"vetoes and line-item vetoes {len(v)}, messages {len(ms)}, without one {sorted(set(v) - set(ms))}")
        for b, m in sorted(ms.items()):
            print(" ", b, m["kind"], len(m["text"]), m["text"][:300].replace("\n", " | "))

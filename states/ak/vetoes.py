#!/usr/bin/env python3
"""Alaska governor's veto messages: the letter the governor sends with each vetoed bill (and with a bill signed with
line-item vetoes, the budgets), from the Legislature's site. akleg.gov's robots.txt (re-read 2026-12-02): "User-agent: *
... Allow: /" (it bars AI-training crawlers by name, ClaudeBot among them; not this User-Agent).

Two places, tried in order for each veto:
1. The Legislature's copy of the letter, www.akleg.gov/PDF/<legislature>/Vetoes/<HB23>.pdf (the number unpadded; a
   padded name, HB0023.pdf, tried too).
2. The journal pages the bill's history gives for the veto (action code 038, or 035 for line-item vetoes: "VETOED BY
   GOVERNOR 6/18/26", journal 2026-06-20 page 3114), www.akleg.gov/basis/Journal/Pages/<legislature>?Chamber=H&Begin=3114
   &End=3117, where the Clerk reads the letter into the record.
Each is read once (states/letters.py's scanned(): its own text, else OCR) into data/ak/vetoes/<first year>/<HB23>.json
({url, raw, ocr, source}); what was tried is in data/ak/vetoes/index.json, and a veto with nothing found is tried again
monthly for a year. A request every 3 seconds through fetch.py's request() (it stops on 401/403/429), within the run's
time; never holds the run back.

The letter: "Dear Speaker Edgmon: Under the authority of Article II, Section 15 of the Alaska Constitution, I hereby veto
the following bill: HOUSE BILL NO. 23 "An Act relating to ..." [the reasons] Sincerely, Mike Dunleavy Governor". Only the
reasons are kept: the opening formula and the bill's title, and a closing formula ("For these reasons, I have vetoed
the bill."), go. messages(session) -> {"HB23": {"text", "url", "kind": "absolute" | "line-item", "ocr"}}.

Usage: python3 states/ak/vetoes.py [first year ...]   (FETCH=1 to read what's due first; fetch.py calls fetch() each run)
"""
import glob, json, os, re, sys, time
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import letters as L
from states.ak import profile as P

FOLDER = os.path.join(P.DATA, "vetoes")
INDEX = os.path.join(FOLDER, "index.json")
SITE = "https://www.akleg.gov"


def legislature(session):
    """2025 -> 34 (the 34th Legislature, 2025-26)."""
    return (session - 1957) // 2


def vetoed(session):
    """{"HB23": {"kind": "absolute" | "line-item", "day", "chamber", "journal", "page"}} from the bills' actions."""
    from states.ak.convert import text_date
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            b = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        bill = os.path.basename(f)[:-5]
        for a in b.get("Actions") or []:
            code = a.get("Code")
            if code not in ("038", "035"):
                continue
            kind = "absolute" if code == "038" else "line-item"
            if bill in out and out[bill]["kind"] == "absolute":
                continue
            jd = a.get("JrnDate") or ""
            out[bill] = {"kind": kind, "day": text_date(a.get("Text") or "", jd) if jd else "", "chamber": (a.get("Chamber") or "H")[:1],
                         "journal": jd, "page": int(re.sub(r"\D", "", a.get("JrnPage") or "") or 0)}
        if bill not in out and re.match(r"VETO(?:ED BY GOVERNOR| SUSTAINED)", b.get("StatusText") or ""):
            out[bill] = {"kind": "absolute", "day": b.get("StatusDate") or "", "chamber": bill[0], "journal": "", "page": 0}
    return out


def candidates(session, bill, v):
    leg = legislature(session)
    m = re.match(r"([A-Z]+)(\d+)$", bill)
    out = [("veto", f"{SITE}/PDF/{leg}/Vetoes/{bill}.pdf")]
    if m:
        out.append(("veto", f"{SITE}/PDF/{leg}/Vetoes/{m.group(1)}{int(m.group(2)):04d}.pdf"))
    if v.get("page"):
        out.append(("journal", f"{SITE}/basis/Journal/Pages/{leg}?Chamber={v['chamber']}&Begin={v['page']}&End={v['page'] + 3}"))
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


def _html_text(body):
    """A journal page answered as HTML -> its text, a line per block."""
    import html as H
    t = body.decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", t)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>|</h\d>|</li>", "\n", t)
    t = H.unescape(re.sub(r"<[^>]+>", "", t))
    return re.sub(r"\n\s*\n\s*\n+", "\n\n", t.replace("\r", ""))


def fetch(sessions, request, today=None):
    """`request(url, headers, label, pause)` is fetch.py's (None on 404 or failure; Refused stops the run)."""
    today = today or date.today()
    index = _load()
    got = tried = 0
    for session in sorted(sessions, reverse=True):
        seen = index.setdefault(str(session), {})
        folder = os.path.join(FOLDER, str(session))
        for bill, v in sorted(vetoed(session).items()):
            path = os.path.join(folder, f"{bill}.json")
            if os.path.exists(path):
                continue
            x = seen.get(bill) or {}
            old = v["day"] and (today - date.fromisoformat(v["day"])).days > 365
            if x.get("checked") and (old or x["checked"] > (today - timedelta(days=30)).isoformat()):
                continue
            tried += 1
            for source, url in candidates(session, bill, v):
                body = request(url, {}, f"veto message {bill}", 3)
                if not body:
                    continue
                if source == "veto" and body[:5] != b"%PDF-":
                    continue
                if body[:5] == b"%PDF-":
                    rec = L.scanned(folder, bill, url, lambda u, b=body: b)
                    if rec is None:
                        break  # no OCR tools now: asked again next run
                    rec = json.load(open(path, encoding="utf-8"))
                else:
                    rec = {"url": url, "ocr": False, "raw": _html_text(body)}
                rec["source"] = source
                os.makedirs(folder, exist_ok=True)
                with open(path + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(rec, f, ensure_ascii=False)
                os.replace(path + ".tmp", path)
                got += 1
                break
            seen[bill] = {"checked": today.isoformat(), "kind": v["kind"]}
            _save(index)
    _save(index)
    print(f"veto messages: {tried} vetoes tried, {got} letters read", flush=True)


# The opening formula ("Under the authority vested in me by Article II, Section 15 of the Alaska Constitution, I have
# vetoed the following bill:"; a line-item veto's "On this date, I have signed, with line item vetoes, the following
# bill ... for permanent filing:"), the bill's title in quotes, and the closing formula ("Accordingly, I have vetoed this
# bill.") go.
_OPEN = re.compile(r"^(?:Under|Pursuant to|In accordance with) the authority vested in me\b.{0,200}$|"
                   r"^On this date, I have signed, with line[- ]item vetoes\b.*$", re.I)
# The bill's number and title before the reasons ("SCS HB 203(L&C) “An Act relating to wage payments.” I vetoed ...").
_HEAD = re.compile(r"^[A-Z0-9 ()&.,]*?[HS]B \d+\b[^“\"]{0,40}[“\"]\s*An Act\b[^”\"]*[”\"]\s*")
_TITLE = re.compile(r"^[\"“”']?\s*An Act\b", re.I)
_CLOSE = re.compile(r"\s*(?:(?:Accordingly|Therefore|For (?:these|this|the (?:foregoing|above)) reasons?),? )?"
                    r"I (?:have )?(?:hereby )?veto(?:ed)? (?:this|the) bill\.$", re.I)


def reasons(raw, day):
    """A letter (pdftotext's or OCR's text) -> the reasons, paragraphs joined by "\n"; "" for a file that isn't a letter
    (the budgets' line-item vetoes are the enrolled bill with the items struck: "The following pages show the Governor's
    line item vetoes and reductions.")."""
    raw = raw.replace("\r", "")
    if not re.search(r"(?m)^\s*Dear\b", raw):
        return ""
    raw = re.sub(r"(?m)^(\s*Dear\b)", r"\n\1", raw)  # a salutation run into the address above it (SB 183 of 2025)
    paras = L.ocr_letter(raw, governor=P.governor_on(day or date.today().isoformat()))
    out = []
    for p in paras:
        if _OPEN.match(p) or _TITLE.match(p):
            continue
        p = re.sub(r"^Chapter No\.\s*\d+,?\s*(?:FS)?SLA \d{4}\.?\s*", "", _HEAD.sub("", p))
        p = _CLOSE.sub("", re.sub(r"\s*(?:Sincerely|Respectfully),?$", "", p)).strip()
        if p and re.search(r"[a-z]{3}", p):
            out.append(p)
    return L.cut(out)


def messages(session):
    out = {}
    folder = os.path.join(FOLDER, str(session))
    index = _load().get(str(session), {})
    days = {b: v["day"] for b, v in vetoed(session).items()}
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        if not name.endswith(".json"):
            continue
        bill = name[:-5]
        d = json.load(open(os.path.join(folder, name), encoding="utf-8"))
        text = reasons(d.get("raw") or "", days.get(bill))
        if text:
            out[bill] = {"text": text, "url": d["url"], "kind": (index.get(bill) or {}).get("kind") or "absolute",
                         "ocr": bool(d.get("ocr"))}
    return out


if __name__ == "__main__":
    ys = [int(a) for a in sys.argv[1:]] or [2023, 2025]
    if os.environ.get("FETCH") == "1":
        from states.ak import fetch as F
        fetch(ys, F.request)
    for y in ys:
        v = vetoed(y)
        ms = messages(y)
        print(y, f"vetoes {sum(x['kind'] == 'absolute' for x in v.values())} and line-item {sum(x['kind'] == 'line-item' for x in v.values())},"
              f" messages {len(ms)}, without one {sorted(set(v) - set(ms))}")
        for b, m in sorted(ms.items()):
            print(" ", b, m["kind"], m["text"][:300].replace("\n", " | "))

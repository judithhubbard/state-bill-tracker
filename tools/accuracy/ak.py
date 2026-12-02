"""Alaska: the Legislature's BASIS public service (states/ak/fetch.py's server and request style: GET
/publicservice/basis/bills?session=34&json=true with the query in the X-Alaska-Legislature-Basis-Query header), one
request a bill ("Bills;bill=HB   1,Actions"): its actions, status text ("CHAPTER 6 SLA 26") and veto flags. akleg.gov's
robots.txt allows /publicservice/. (Its Cloudflare turns away some addresses: the owner's computer got 403 on
2026-12-02, so this reader was checked against the download's saved bill records; GitHub's runners are let in.)
Dates: a line's own date when it names one ("VETOED BY GOVERNOR 8/31/26"), else its journal date, as
states/ak/convert.py reads them."""
import json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))

PACE = 2.0  # (the download: a second apart)
API = "https://www.akleg.gov/publicservice/basis/"
# Referral lists ("STA, FIN"), cross sponsors, journal paperwork: lines the converter joins or doesn't show as steps.
ROUTINE = re.compile(r"^[A-Z&]{2,5}(?:, [A-Z&]{2,5})*,?$|^(?:CROSS )?SPONSOR|^PREFILE RELEASED|^READ THE FIRST TIME|"
                     r"^REFERRED TO|^ADDITIONAL REFERRAL|^FN\d|FISCAL NOTE|^COSPONSOR|^EFFECTIVE DATE|^ENGROSSED|"
                     r"^ENROLLED|^MANIFEST ERROR|^AWAITING TRANSMITTAL|^SIGNED INTO LAW.*BY PRESIDING|"
                     r"^Minutes \(|^<|Heard & Held|Scheduled but Not Heard|^Bill Hearing|^FN\(S\)|"
                     r"^PRIME SPONSOR|SPONSOR(?:\(S\))? (?:CHANGED|ADDED|REMOVED)|^CONDITIONAL EFFECT|^RETURN(?:ED)? TO|^MOTION TO .*FAILED", re.I)


def legislature(session):
    return 34 + (int(session) - 2025) // 2


def number(num, ctx, session):
    try:
        saved = json.load(open(ctx.path(str(int(session) - (int(session) + 1) % 2), "state.json"))).get("numbers") or {}
        if num in saved:
            return saved[num]
    except (OSError, ValueError):
        pass
    m = re.match(r"([A-Z]+)(\d+)$", num)
    return m.group(1) + m.group(2).rjust(6 - len(m.group(1))) if m else num


def text_day(t, journal):
    """states/ak/convert.py's text_date(): the line's own date ("SIGNED INTO LAW 6/24 CHAPTER 17 SLA 25"), when it's
    before the journal's and within a year of it."""
    from datetime import date
    journal = (journal or "")[:10]
    m = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", t or "")
    if not m or not journal:
        return journal
    y = m.group(3)
    year = (2000 + int(y) if len(y) == 2 else int(y)) if y else int(journal[:4])
    try:
        d = date(year, int(m.group(1)), int(m.group(2))).isoformat()
    except ValueError:
        return journal
    return d if d <= journal and (date.fromisoformat(journal) - date.fromisoformat(d)).days < 370 else journal


def skip():
    """The action codes states/ak/convert.py drops (fiscal notes, sponsors, journal paperwork)."""
    try:
        from states.ak import convert
        return set(convert.SKIP)
    except Exception:
        return {"105", "106", "107", "108", "103"}


def parse(b, session):
    drop = skip() | {"091", "063", "077"}  # (077: journal notes, "PRIME SPONSOR CHANGED", "FISCAL NOTE MEMO TRANSMITTED ...")
    lines = [[text_day(a.get("Text"), a.get("JrnDate")), a.get("Text") or ""] for a in b.get("Actions") or []
             if a.get("Code") not in drop and (a.get("Code") not in ("T", "M") or re.match(r"Heard & Held", a.get("Text") or ""))
             and (a.get("Chamber") or "")[:1] in ("H", "S")]
    stage = None
    if re.search(r"\bCHAPTER \d+", b.get("StatusText") or ""):
        stage = 5
    elif str(b.get("Vetoed")).lower() == "true" and str(b.get("PartialVeto")).lower() != "true":
        stage = 6
    return {"lines": lines, "stage": stage, "status": b.get("StatusText"),
            "url": f"https://www.akleg.gov/basis/Bill/Detail/{legislature(session)}?Root={b.get('BillNumber', '').replace(' ', '')}"}


def official(session, num, ctx):
    q = number(num, ctx, session)
    body = ctx.get(f"{API}bills?session={legislature(session)}&json=true",
                   headers={"X-Alaska-Legislature-Basis-Version": "1.4", "X-Alaska-Legislature-Basis-Query": f"Bills;bill={q},Actions",
                            "Accept-Encoding": "gzip"})
    try:
        d = json.loads(re.sub(r",\s*}", "}", body))["Basis"]  # (an error answer has a trailing comma)
    except (ValueError, KeyError, TypeError):
        raise RuntimeError(f"unreadable answer: {body[:80]!r}")
    if isinstance(d, dict) and d.get("Error"):
        return None
    b = next((x for x in (d or {}).get("Bills") or [] if re.sub(r"\s+", "", x.get("BillNumber") or "") == num), None)
    return parse(b, session) if b else None

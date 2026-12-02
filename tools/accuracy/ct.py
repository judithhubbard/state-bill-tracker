"""Connecticut: the General Assembly's FTP server (ftp://ftp.cga.ct.gov/pub/data/, the download's source; its bill
status pages are barred by robots.txt), one request a check: the year's bill_history.csv (under 1 MB; every download
run reads it again), kept in memory. The current year's files are in the top folder, earlier years' in archive/<year>/.
The stage is read from the lines (generic: signed, vetoed, transmitted to the governor); a Public Act number alone
isn't a law (Connecticut's trap: it comes before the signature)."""
import csv, io, re, threading

PACE = 1.0
FTP = "ftp://ftp.cga.ct.gov/pub/data"
_CACHE, _LOCK = {}, threading.Lock()
ROUTINE = re.compile(r"^PUBLIC ACT|^SPECIAL ACT|^FILE NO|^LCO|^REFERRED TO OFFICE OF LEGISLATIVE RESEARCH|"
                     r"^REFERRED TO OFFICE OF FISCAL ANALYSIS|^REPORTED OUT OF LEGISLATIVE COMMISSIONERS|"
                     r"^REPORTED OUT OF OFFICE OF|^FILED WITH LEGISLATIVE COMMISSIONERS|^TABLED FOR THE CALENDAR|"
                     r"^ON CONSENT CALENDAR|^PLACED ON CONSENT|^RULE 15|^REFERRED TO LEGISLATIVE COMMISSIONERS|"
                     r"^JOINT FAVORABLE REPORT|^FAV\. REPORT|^TRANSMITTED BY SECRETARY OF THE STATE|"
                     r"^PRINTED|^RECEIVED BY THE SECRETARY|^SIGNED BY THE PRESIDENT|^SIGNED BY THE SPEAKER", re.I)


def history(session, ctx):
    with _LOCK:
        if session in _CACHE:
            if isinstance(_CACHE[session], Exception):
                raise _CACHE[session]  # (the server didn't answer once: not again for every bill)
            return _CACHE[session]
        try:
            body = ctx.curl(f"{FTP}/bill_history.csv", extra=["--connect-timeout", "20"])
            if not re.search(rf'^\s*{session}\s*,', body[:2000], re.M):
                body = ctx.curl(f"{FTP}/archive/{session}/bill_history.csv", extra=["--connect-timeout", "20"])
        except RuntimeError as e:
            _CACHE[session] = e
            raise
        out = {}
        for r in csv.DictReader(io.StringIO(body)):
            if (r.get("sess_year") or "").strip() != str(session):
                continue
            words = (r.get("act_desc") or "").strip()
            q = " ".join(x for x in ((r.get("qual1") or "").strip(), (r.get("qual2") or "").strip()) if x)
            out.setdefault(r["bill_num"].strip(), []).append(
                [int(r.get("sort_order") or 0) if (r.get("sort_order") or "").isdigit() else 0,
                 (r.get("act_date") or "")[:10], f"{words} {q}".strip()])
        _CACHE[session] = out
        return out


def official(session, num, ctx):
    m = re.match(r"([HS][BJ])(\d+)$", num)
    if not m:
        return None
    rows = history(session, ctx).get(f"{m.group(1)}{int(m.group(2)):05d}")
    if not rows:
        return None
    lines = [[d, w] for _, d, w in sorted(rows, key=lambda x: (x[1], x[0]))]
    return {"lines": lines,
            "url": f"https://www.cga.ct.gov/asp/cgabillstatus/cgabillstatus.asp?selBillType=Bill&which_year={session}&bill_num={int(m.group(2))}"}

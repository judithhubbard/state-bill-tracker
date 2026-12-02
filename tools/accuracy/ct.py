"""Connecticut: the General Assembly's data files (https://www.cga.ct.gov/ftp/pub/data/, the FTP server's tree over
HTTPS, as the download reads them; ftp://ftp.cga.ct.gov/pub/data/ as the fallback; its bill status pages are barred by
robots.txt), one request a check: the year's bill_history.csv (under 1 MB; every download run reads it again), kept in
memory. The current year's files are in the top folder, earlier years' in archive/<year>/. When the server can't be
reached, the download's own copy is read instead while it's under 6 hours old (data/ct/file_times.json), and the report
says so: that still catches the converter misreading the file, not the download falling behind (check_site.py's).
The stage is read from the lines (generic: signed, vetoed, transmitted to the governor); a Public Act number alone
isn't a law (Connecticut's trap: it comes before the signature)."""
import csv, io, json, re, threading, time

PACE = 1.0
FTP = "ftp://ftp.cga.ct.gov/pub/data"
HTTPS = "https://www.cga.ct.gov/ftp/pub/data"
# The FTP server's port 21 answers GitHub's runners only now and then (2026-12-02, run 46880175436: 2 of 12 connections went
# through; the rest reset or timed out at 20 s); the same files over HTTPS answer. Each read: HTTPS, then FTP, a pause
# between tries, until TRIES or the time's up; then the download's saved copy (SAVED_HOURS).
TRIES, PAUSE, GIVE_UP, SAVED_HOURS = 4, 10, 120, 6
OPTS = ["--connect-timeout", "20", "--max-time", "120", "--speed-limit", "2000", "--speed-time", "30"]
_CACHE, _LOCK = {}, threading.Lock()
ROUTINE = re.compile(r"^PUBLIC ACT|^SPECIAL ACT|^FILE NO|^LCO|^REFERRED TO OFFICE OF LEGISLATIVE RESEARCH|"
                     r"^REFERRED TO OFFICE OF FISCAL ANALYSIS|^REPORTED OUT OF LEGISLATIVE COMMISSIONERS|"
                     r"^REPORTED OUT OF OFFICE OF|^FILED WITH LEGISLATIVE COMMISSIONERS|^TABLED FOR THE CALENDAR|"
                     r"^ON CONSENT CALENDAR|^PLACED ON CONSENT|^RULE 15|^REFERRED TO LEGISLATIVE COMMISSIONERS|"
                     r"^JOINT FAVORABLE REPORT|^FAV\. REPORT|^TRANSMITTED BY SECRETARY OF THE STATE|"
                     r"^PRINTED|^RECEIVED BY THE SECRETARY|^SIGNED BY THE PRESIDENT|^SIGNED BY THE SPEAKER", re.I)


def fetch(path, ctx):
    """One file of the data tree (path under it): HTTPS and FTP in turn."""
    try:
        from states.ct.fetch import ca_bundle
        ca = ["--cacert", ca_bundle()]
    except Exception:
        ca = None
    start = time.time()
    for n in range(TRIES):
        for url, extra in ([(f"{HTTPS}/{path}", ca)] if ca else []) + [(f"{FTP}/{path}", [])]:
            try:
                return ctx.curl(url, extra=OPTS + extra)
            except RuntimeError:
                pass
        if n == TRIES - 1 or time.time() - start > GIVE_UP:
            raise RuntimeError(f"{path}: neither HTTPS nor FTP answered in {n + 1} tries")
        time.sleep(PAUSE)


def saved(session, ctx):
    """The download's copy of the year's bill_history.csv while it's under SAVED_HOURS old, with its time; else None."""
    from datetime import datetime, timezone
    key = f"{session}/bill_history.csv"
    try:
        when = json.load(open(ctx.path("file_times.json")))[key]["ok"]
        at = datetime.fromisoformat(when.replace("Z", "+00:00"))
        body = open(ctx.path(str(session), "bill_history.csv"), "rb").read()
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if (datetime.now(timezone.utc) - at).total_seconds() > SAVED_HOURS * 3600:
        return None
    try:
        text = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = body.decode("cp1252", "replace")
    return text, at


def history(session, ctx):
    with _LOCK:
        if session in _CACHE:
            if isinstance(_CACHE[session], Exception):
                raise _CACHE[session]  # (the server didn't answer once: not again for every bill)
            return _CACHE[session]
        try:
            body = fetch("bill_history.csv", ctx)
            if not re.search(rf'^\W*{session}\W*,', body[:2000], re.M):
                body = fetch(f"archive/{session}/bill_history.csv", ctx)
        except RuntimeError as e:
            copy = saved(session, ctx)
            if not copy:
                _CACHE[session] = e
                raise
            body, at = copy
            ctx.notes.append(f"{session}: compared with our download's copy of {at:%H:%M} UTC ({at:%b} {at.day}), "
                             f"the server unreachable now ({e})")
        out = {}
        for r in csv.DictReader(io.StringIO(body.lstrip("\ufeff"))):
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

"""New Hampshire's light history (states/light.py, states/LIGHT.md): the session years before the shared window, from
the Legislature's public read-only SQL Server with fetch.py's own sql_year() (PastLegislation, PastDocket,
PastSponsors, RollCallSummary and RollCallHistory: the same five files in the daily files' shapes, about ten small
queries a year, a second apart). A session year's page needs both years of its General Court (bills kept over to the
second year are in its files), so both are read. Also the General Court's members who appear in them (Legislators,
every member since about 2015: parties), and the code tables (Committees, SubjectCodes, GeneralCodes, BodyStatusCodes)
from the daily files at gc.nh.gov's crawl delay (robots.txt read first, as fetch.py does; today's tables: a committee
renamed since keeps today's name). The server's address and published login come from the Legislature's own document,
read with pypdf (never written into the repository). Needs `pip install pymssql pypdf`. Veto messages aren't read.

"What it does" (2026-11-29, `what()`, run by the workflow's `what` input on files already written): the Office of
Legislative Services' analysis at the top of each bill's latest text, as the site's sessions have it (fetch.py's
fetch_text() and analysis_of(): billText.aspx?id=<LSR number><year>, one page a bill, the status page only when that
id doesn't answer; checked on two 2015 ids), at gc.nh.gov's 11-second crawl delay: about 900-1,100 bills a session
year, about 3 hours locally, more from GitHub's runners (allow 4-5 hours: about one session year a run). Resumable:
what's read is kept in the scratch folder (LIGHT_KEEP), and what() returns None until every bill has a text or has
failed twice; it stops itself after LIGHT_WHAT_MINUTES (default 290) so the workflow saves the folder."""
import os, sys

SOURCE = "New Hampshire General Court's public SQL Server (PastLegislation and the related views) and gc.nh.gov code tables"
# One session year a page, 2015 up to the window's first (a General Court is two years: 2015-16 ... 2021-22).
from states import window as W
SESSIONS = list(range(2015, W.first_year()))
CODE_TABLES = ("Committees", "SubjectCodes", "GeneralCodes", "BodyStatusCodes")


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.nh import fetch as F
    finally:
        sys.argv = saved
    F.DATA = data
    first = F.first_year(session)
    folder = os.path.join(data, str(first))
    os.makedirs(folder, exist_ok=True)
    rp = F.robots()
    if rp is None:
        print("nh: robots.txt couldn't be read; nothing downloaded", flush=True)
        return False
    for name in CODE_TABLES:
        F.per_term(rp, name, F.PER_TERM[name], folder)
    try:
        import pymssql, pypdf  # noqa: F401
    except ImportError:
        print("nh: pymssql or pypdf isn't installed (pip install pymssql pypdf)", flush=True)
        return False
    login = F.sql_login(rp)
    if not login:
        print("nh: no SQL Server login from the Legislature's document", flush=True)
        return False
    db = None
    try:
        db = F.Sql(login)
        people = {F.fmt(r["employeeno"]).strip(): r for r in db.rows(
            "SELECT PersonID, Employeeno, LastName, FirstName, MiddleName, LegislativeBody, seatno, countycode, "
            "District, party, Address, address2, city, Expr2, Zipcode, EMailAddress FROM dbo.Legislators")}
        for year in (first, first + 1):
            written = F.sql_year(db, year, people)
            print(f"nh {year}: " + (", ".join(written) or "nothing"), flush=True)
        rows = F.members_of(first, people)
        if rows:
            F.write(os.path.join(folder, "legislators.txt"), rows)
        print(f"nh {first}-{first + 1}: {len(rows)} legislators", flush=True)
    except Exception as e:  # (the login is never printed)
        print(f"nh: SQL Server: {type(e).__name__}: {db.scrub(e) if db else str(e).replace(login['password'], '***')}",
              flush=True)
        return False
    finally:
        if db:
            db.conn.close()
    return all(os.path.exists(os.path.join(folder, f"{n}_{session}.txt")) for n in ("LSRs", "Docket", "LsrSponsors"))


def what(session, data):
    """{bill: analysis} for one session year, or None while bills are still to read (states/light.py --what)."""
    import json, time
    saved = sys.argv
    sys.argv = [saved[0]]
    try:
        from states.nh import fetch as F
    finally:
        sys.argv = saved
    folder = os.path.join(data, str(F.first_year(session)))
    if not os.path.exists(os.path.join(folder, f"LSRs_{session}.txt")) and not fetch(session, data):
        return None
    F.DATA = data
    F._lsr_rows.cache_clear()
    rows = F.text_rows(session)
    if not rows:
        print(f"nh {session}: no LSRs to read analyses for", flush=True)
        return None
    rp = F.robots()
    if rp is None:
        return None
    path = os.path.join(data, f"light_analyses_{session}.json")
    try:
        cache = json.load(open(path))
    except (OSError, ValueError):
        cache = {}
    stop = deadline()
    n = 0
    try:
        for lsr, bill, _, _, _ in rows:
            c = cache.get(bill) or {}
            if "text" in c or c.get("fails", 0) >= 2:
                continue
            if time.time() > stop:
                break
            e = {}
            if F.fetch_text(rp, session, lsr, bill, e, {}):
                cache[bill] = {"text": e.get("text") or [], "version": e.get("version", "")}
            else:
                cache[bill] = {"fails": c.get("fails", 0) + 1}
            n += 1
            if n % 20 == 0:
                F.save_json(path, cache)
    except F.Refused as e:
        print(f"nh {session}: the server refused a request ({e}); stopped", flush=True)
    finally:
        F.save_json(path, cache)
    left = [b for _, b, _, _, _ in rows if "text" not in (cache.get(b) or {}) and (cache.get(b) or {}).get("fails", 0) < 2]
    print(f"nh {session}: analyses read {n} this run, {sum('text' in v for v in cache.values())} on file, {len(left)} left",
          flush=True)
    if left:
        return None
    return {b: " ".join(v["text"]) for b, v in cache.items() if v.get("text")}


def deadline():
    """When this run's reading stops (LIGHT_WHAT_MINUTES, default 290, from the first session read in the run: the
    workflow starts states/light.py once a session, so the time is kept in LIGHT_KEEP under the run's id)."""
    import json, time
    minutes = float(os.environ.get("LIGHT_WHAT_MINUTES") or 290)
    keep, run = os.environ.get("LIGHT_KEEP"), os.environ.get("GITHUB_RUN_ID")
    if not (keep and run):
        return time.time() + minutes * 60
    path = os.path.join(keep, "what-deadline.json")
    try:
        got = json.load(open(path))
    except (OSError, ValueError):
        got = {}
    if got.get("run") != run:
        got = {"run": run, "until": time.time() + minutes * 60}
        os.makedirs(keep, exist_ok=True)
        json.dump(got, open(path, "w"))
    return got["until"]

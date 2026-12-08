"""California: the Legislature's own database (downloads.leginfo.legislature.ca.gov's pubinfo_daily_<Day>.zip, the file
the download reads), with states/ca/pubinfo.py's range reads: the zip's directory, then only BILL_TBL.dat and
BILL_HISTORY_TBL.dat (about 3 MB zipped), once a check, kept in memory; about 10 requests a day in all (7 HEADs to find
the newest daily zip, as fetch.py does). A session the daily zips have moved on from is read from its own zip
(pubinfo_2025.zip). leginfo.legislature.ca.gov's bill pages are behind a Cloudflare challenge, so
there's no per-bill page to read. The history gives the lines; BILL_TBL's measure state and status the stage where
they say it plainly (chaptered, vetoed, enrolled, which house it's in)."""
import os, re, sys, threading
from email.utils import parsedate_to_datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ca.pubinfo import BASE, Zip, head  # noqa: E402

PACE = 1.0
_CACHE, _LOCK = {}, threading.Lock()
# What states/ca/convert.py hides or isn't a step.
ROUTINE = re.compile(r"^From printer|^Enrolled and presented to the Governor at|^Assembly Rule 69|^Joint Rule 62|"
                     r"^Re-referred to Com|^Coauthors? revised|^Art\. IV\. Sec\. 8|^Notice of intention|"
                     r"^In print|^Read first time\. To print|^May be heard in committee", re.I)


def cols(line):
    return [None if x == "NULL" else x.strip("`") for x in line.split("\t")]


def _read(url, session, ctx):
    """(bills, history, url) of one session from one zip's two tables; no bills when the zip doesn't hold it."""
    got = Zip(url).read(["BILL_TBL.dat", "BILL_HISTORY_TBL.dat"])
    ctx.tick(5)
    bills, hist = {}, {}
    for line in got.get("BILL_TBL.dat", b"").decode("utf-8", "replace").splitlines():
        r = cols(line)
        if len(r) > 17 and r[2] == "0" and (r[1] or "").startswith(str(session)):
            bills[f"{r[3]}{r[4]}"] = r
    ids = {r[0]: k for k, r in bills.items()}
    for line in got.get("BILL_HISTORY_TBL.dat", b"").decode("utf-8", "replace").splitlines():
        r = cols(line)
        if len(r) > 3 and r[0] in ids and r[2]:
            hist.setdefault(ids[r[0]], []).append([r[2][:10], r[3] or "", int(r[6] or 0) if (r[6] or "").isdigit() else 0])
    return bills, hist, url


def tables(session, ctx):
    """The newest daily zip that holds the session's bills, else the session's own zip (pubinfo_2025.zip): from
    December of an even year the daily zips move on to the new Legislature (2026-12-07: 1.3 MB, no bill table yet, and
    the 2025 bills were "unreachable: no daily zip"), and the session before is in its own zip, as fetch.py reads it."""
    with _LOCK:
        if session in _CACHE:
            return _CACHE[session]
        days = []
        for d in ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"):
            ctx.tick()
            h = head(f"{BASE}/pubinfo_daily_{d}.zip")
            if h and h[0] > 100_000_000:  # (a day's zip being rewritten is small)
                days.append((parsedate_to_datetime(h[1]), d))
        urls = [f"{BASE}/pubinfo_daily_{max(days)[1]}.zip"] if days else []
        ctx.tick()
        if head(f"{BASE}/pubinfo_{session}.zip"):
            urls.append(f"{BASE}/pubinfo_{session}.zip")
        if not urls:
            raise RuntimeError("no daily zip and no session zip")
        for url in urls:
            found = _read(url, session, ctx)
            if found[0]:
                _CACHE[session] = found
                return found
        raise RuntimeError(f"no {session} bills in {', '.join(u.rsplit('/', 1)[1] for u in urls)}")


def official(session, num, ctx):
    bills, hist, url = tables(session, ctx)
    r = bills.get(num)
    if r is None:
        return None
    lines = [[d, w] for d, w, _ in sorted(hist.get(num, []), key=lambda x: (x[0], x[2]))]
    state, house, status = r[5] or "", r[16] or "", r[17] or ""
    amend = num.startswith(("ACA", "SCA"))
    origin = "Assembly" if num.startswith("A") else "Senate"
    other = "Senate" if origin == "Assembly" else "Assembly"
    if state == "Chaptered" or status == "Chaptered":
        stage = 3 if amend else 5
    elif status == "Vetoed":
        stage = 6
    elif state == "Enrolled":
        stage = None if status == "In Floor Process" else 4  # (a vetoed bill back on the floor for an override)
    elif house == other:
        stage = 2
    elif state == f"Amended {other}":
        stage = None  # (back in its own house for concurrence: passed both or not yet, the history decides)
    else:
        stage = 0
    return {"lines": lines, "stage": stage, "status": f"{state} / {house} / {status}",
            "url": f"https://leginfo.legislature.ca.gov/faces/billNavClient.xhtml?bill_id={session}{int(session) + 1}0{num}"}

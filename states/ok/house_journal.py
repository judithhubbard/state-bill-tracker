#!/usr/bin/env python3
"""The Oklahoma House Journal's texts, day by day (2026-12-30, the owner's ok of moving Oklahoma off LegiScan where an
official source allows: "The more I can move off legiscan the better"). With the Senate Journal's (senate_journal.py),
they hold each bill's whole floor history in the Legislature's own words: first readings with authors and long titles,
second readings and referrals, committee reports, General Order, third readings with each member's vote, engrossment,
messages between the houses, conference reports and the Governor's messages. states/ok/journal_history.py reads them.

The files: former.okhouse.gov/Journals/HJ<year>/<year> HLeg Day<n>.pdf (no robots.txt: /robots.txt is a 404; the same
host house_votes.py reads), numbered by legislative day from 1 each year (2026's Day20 is Thursday, March 5). The next
day's journal is posted the following day.

Download (`python3 states/ok/house_journal.py [--minutes N] [year ...]`, the LegiScan job's Oklahoma steps): for each
year of the window (states/window.py), newest first, every day after the last one kept until MISSES in a row aren't
there; this year's from February to May every run (a request or two), else weekly; a finished older year once. One
request every 3 seconds as statebilltracker.org (senate_journal.py's get()); `pdftotext -layout`. Kept in
data/ok/house_journal/<year>_texts.json.gz: {"020": {"url", "date": "2026-03-05", "text"}}, and <year>.json.gz:
{"checked": time, "done": bool (an older year read to its end), "bad": {url: why}}. The PDFs aren't kept.

Not read: special sessions' journals (named differently; Oklahoma's special sessions are few and short).
"""
import gzip, json, os, re, sys, time
from datetime import date, datetime

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from states.ok.senate_journal import Blocked, get, text_of  # noqa: E402

DIR = os.path.join(HERE, "data", "ok", "house_journal")
URL = "https://former.okhouse.gov/Journals/HJ{y}/{y}%20HLeg%20Day{d}.pdf"
MISSES = 4                 # days missing in a row: the end for now
CHECK_EVERY = 2 * 3600     # this year, February to May
CHECK_OUT = 7 * 86400      # this year out of session, and last year until it's done
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}
DAY_LINE = re.compile(r"Legislative Day, \w+day, (\w+) (\d{1,2}), (\d{4})")


def _path(year, texts=False):
    return os.path.join(DIR, f"{year}{'_texts' if texts else ''}.json.gz")


def _load(p, empty):
    try:
        with gzip.open(p, "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return empty


def _save(p, d):
    os.makedirs(DIR, exist_ok=True)
    with gzip.open(p + ".tmp", "wt", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    os.replace(p + ".tmp", p)


def load_texts(year):
    return _load(_path(year, True), {})


def day_of(text):
    """The journal's date ("2026-03-05") from its heading ("Twentieth Legislative Day, Thursday, March 5, 2026")."""
    m = DAY_LINE.search(text[:3000])
    if m and m.group(1) in MONTHS:
        return f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
    return None


def run(years, minutes=5):
    deadline, today = time.time() + minutes * 60, date.today()
    for year in years:
        meta = _load(_path(year), {"checked": 0, "done": False, "bad": {}})
        texts = load_texts(year)
        session = year == today.year and 2 <= today.month <= 5
        if meta.get("done"):
            continue
        if year >= today.year - 1 and time.time() - (meta.get("checked") or 0) < (CHECK_EVERY if session else CHECK_OUT):
            print(f"ok house journal {year}: checked {datetime.fromtimestamp(meta['checked']):%Y-%m-%d %H:%M} already", flush=True)
            continue
        d, miss, n, stopped = max([int(k) for k in texts] or [0]) + 1, 0, 0, False
        # (A day posted after the next one: the gaps below the last day kept, up to five a run, before going on.)
        gaps = [g for g in range(1, d) if f"{g:03d}" not in texts][:5]
        try:
            for g in gaps:
                pdf = get(URL.format(y=year, d=g))
                if pdf:
                    text = text_of(pdf)
                    texts[f"{g:03d}"] = {"url": URL.format(y=year, d=g), "date": day_of(text), "text": text}
                    n += 1
                    print(f"ok house journal {year} day {g}: {day_of(text)} (posted late)", flush=True)
            while miss < MISSES and d < 200:
                if time.time() > deadline:
                    print(f"ok house journal {year}: out of time; the rest next run", flush=True)
                    stopped = True
                    break
                url = URL.format(y=year, d=d)
                try:
                    pdf = get(url)
                except Blocked:
                    raise
                except Exception as e:  # noqa: BLE001 (a slow answer: the next run)
                    print(f"ok house journal {year} day {d}: not read ({type(e).__name__}: {str(e)[:80]})", flush=True)
                    stopped = True
                    break
                if not pdf:
                    miss += 1
                    d += 1
                    continue
                miss, text = 0, text_of(pdf)
                texts[f"{d:03d}"] = {"url": url, "date": day_of(text), "text": text}
                n += 1
                print(f"ok house journal {year} day {d}: {day_of(text)}, {len(text) // 1000} KB of text", flush=True)
                d += 1
        finally:  # (what's read is kept when a block or an error stops the run)
            if not stopped:
                meta["checked"] = time.time()
                # (An older year read to its end isn't looked at again; last year's waits for this year's to begin.)
                meta["done"] = year < today.year - 1 or (year < today.year and today.month >= 2)
            _save(_path(year), meta)
            _save(_path(year, True), texts)
        print(f"ok house journal {year}: {n} new, {len(texts)} days kept", flush=True)


def main(argv):
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 5
    from states import window as W
    years = [int(a) for a in argv if re.fullmatch(r"20\d\d", a)] or sorted(W.years(), reverse=True)
    try:
        run(years, minutes)
    except Blocked as e:
        print(f"ok house journal: stopped: {e} (a firewall or rate limit: not worked around; what's read is kept)", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])

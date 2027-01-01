#!/usr/bin/env python3
"""Download Texas bill histories from the Legislature's FTP site (ftp.legis.state.tx.us), the source the Texas
Legislative Council asks data users to use instead of its website. Each bill has its own XML file
(/bills/<session>/billhistory/house_bills/HB00001_HB00099/HB 12.xml; joint resolutions too, in
house_joint_resolutions and senate_joint_resolutions); there's no bulk file, so the folder listings'
dates decide which files changed since the last run, and only those are downloaded (one connection per folder, six at a time).

Sessions are the Legislature's codes: 89R is the regular session of 2025 (the 89th Legislature), 891 and 892 its special
sessions (specials(), 2023 on). Files go to data/tx/<code>/billhistory/<file>.xml, with listing dates in dates.json.

Usage: python3 states/tx/fetch.py [first_year]   (default 2021)
"""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from listing_dates import same
from states import special as SP
from states.tx import profile as P
from states.tx import convert as C

FTP = "ftp://ftp.legis.state.tx.us/bills"
FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 2021
CURRENT = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
# Bills, and joint resolutions (HJR/SJR: constitutional amendments, which go to the voters, not the governor).
KINDS = ["house_bills", "senate_bills", "house_joint_resolutions", "senate_joint_resolutions"]


def curl(args, check=True):
    # (A server that sends nothing for a minute is given up on: a run hung for its whole hour, 2027-01-01.)
    for attempt in range(4):
        r = subprocess.run(["curl", "-sS", "--connect-timeout", "20", "--speed-limit", "1", "--speed-time", "60", "--max-time", "600", *args], capture_output=True)
        if r.returncode == 0:
            return r.stdout.decode("utf-8", "replace")
        if not check and r.returncode in (9, 19, 78):  # no such folder or file
            return None
        time.sleep(5 * (attempt + 1))
    if check:
        raise SystemExit(f"failed: curl {' '.join(args[-1:])}: {r.stderr.decode(errors='replace').strip()}")
    return None


def listing(url):
    """Name -> 'MM-DD-YY HH:MMxM size' for each file, and the subfolders."""
    text = curl([url + "/"], check=False)
    files, dirs = {}, []
    for line in (text or "").splitlines():
        m = re.match(r"(\d\d-\d\d-\d\d\s+\d\d:\d\d[AP]M)\s+(<DIR>|\d+)\s+(.+)$", line.strip())
        if m:
            if m.group(2) == "<DIR>":
                dirs.append(m.group(3))
            else:
                files[m.group(3)] = f"{m.group(1)} {m.group(2)}"
    return files, dirs


def complete(path):
    """A downloaded file that's all there (a dropped connection can leave half a file)."""
    try:
        with open(path, "rb") as f:
            f.seek(max(0, os.path.getsize(path) - 64))
            return b"</billhistory>" in f.read()
    except OSError:
        return False


def session(code):
    folder = os.path.join(P.DATA, code, "billhistory")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(P.DATA, code, "dates.json")
    try:
        seen = json.load(open(path))
    except (OSError, ValueError):
        seen = {}
    # Every folder's listing first, then the changed files, six folders at a time (about a second a file).
    jobs = []
    for kind in KINDS:
        _, groups = listing(f"{FTP}/{code}/billhistory/{kind}")
        for g in groups:
            files, _ = listing(f"{FTP}/{code}/billhistory/{kind}/{g}")
            todo = [f for f, stamp in files.items() if f.endswith(".xml") and (not same(seen.get(f), stamp) or not complete(os.path.join(folder, f)))]
            if todo:
                jobs.append((f"{FTP}/{code}/billhistory/{kind}/{g}", todo, files))

    def run(job):
        url, todo, files = job
        args = []
        for f in todo:
            args += ["-o", os.path.join(folder, f), f"{url}/{f.replace(' ', '%20')}"]
        curl(args)
        return todo, files

    got = 0
    with ThreadPoolExecutor(6) as pool:
        for todo, files in pool.map(run, jobs):
            for f in todo:
                seen[f] = files[f]
            got += len(todo)
            json.dump(seen, open(path, "w"))
    print(f"{code}: {got} bill histories downloaded, {len(seen)} in all")
    # A full pass with nothing left cut off: a finished session needn't be listed again.
    if all(complete(os.path.join(folder, f)) for f in seen):
        open(os.path.join(P.DATA, code, "complete"), "w").write(datetime.now().isoformat() + "\n" + " ".join(KINDS))


def main():
    for year in sorted(range(FIRST, CURRENT + 3, 2), reverse=True):  # newest first
        code = P.code_of(year)
        done = os.path.join(P.DATA, code, "complete")
        # A finished session, downloaded in full after it ended, with every kind of record wanted now.
        if (year < CURRENT and os.path.exists(done) and os.path.getmtime(done) > datetime(year + 2, 1, 1).timestamp()
                and set(KINDS) <= set(open(done).read().split()[1:])):
            continue
        if listing(f"{FTP}/{code}/billhistory")[1]:
            session(code)


def special_sessions():
    """The special sessions the FTP site has folders for, 2023's on, newest first: [SP.Special(2025, 2, "892"), ...].
    One folder listing a run."""
    _, dirs = listing(FTP)
    codes = sorted({d for d in dirs if re.fullmatch(r"\d\d[1-9]", d)}, reverse=True)
    out = [SP.Special(2 * int(c[:2]) + 1847, int(c[2]), c) for c in codes]
    return [s for s in out if int(s) >= max(FIRST, C.SPECIALS_FROM)]


def last_step(sp):
    """The last day anything happened in a special session, from the saved histories (signings included)."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")  # (an effective date can be months ahead)
    return max((a[0] for b in C.bills(sp).values() for a in b["actions"] if a[0] <= today), default="")


def specials(minutes=10):
    """Special sessions (2026-12-10; states/special.py): their histories, floor votes, floor reports, bill analyses and
    bill texts, each into data/tx/<891>/. A session with no step for 60 days, everything read (or 200 days, all but what
    can't be read), is finished (data/tx/<891>/finished) and not read again. Nothing here marks the state incomplete."""
    from states.tx import journals, hro, chapters, texts, billtext
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date()
    for sp in special_sessions():
        done = os.path.join(P.DATA, sp.code, "finished")
        if os.path.exists(done) or not listing(f"{FTP}/{sp.code}/billhistory")[1]:
            continue
        session(sp.code)
        last = last_step(sp)
        if not last:
            continue
        idle = (today - datetime.strptime(last, "%Y-%m-%d").date()).days
        journals.main(sp, recent=idle < 60)
        journals.senate(sp, journals.senate_dates(sp), recent=idle < 60)
        hro.main(sp, minutes=4)
        chapters.main(sp, minutes=4)
        t0 = time.time()
        left = texts.main(sp, minutes=minutes)  # (the analyses first: billtext.py reads the bills with none)
        left += billtext.main(sp, texts.analysed(sp), minutes)
        if idle >= 60 and (not left or (idle >= 200 and time.time() - t0 < minutes * 60)):
            open(done, "w").write(last + "\n")


def legislators():
    """The current legislators and committees, once a day (about 250 pages)."""
    from states.tx import contacts
    path = os.path.join(P.DATA, f"contacts_{CURRENT}.json")
    today = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d")
    try:
        d = json.load(open(path))
        # (Again the same day while many have no party: the House's 146 on January 1, 2027.)
        fresh = d.get("fetched", "").startswith(today) and sum(1 for p in d["people"].values() if not p.get("party")) <= 8
    except (OSError, ValueError, KeyError):
        fresh = False
    if fresh:
        print(f"contacts_{CURRENT}.json: already refreshed today")
        return
    try:
        contacts.main(CURRENT)
    except Exception as e:  # a site down for the day: keep yesterday's file
        print(f"contacts not refreshed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
    legislators()
    try:  # floor calendars (states/tx/calendars.py: the owner's decision 2026-12-02); never breaks the run
        from states.tx import calendars
        calendars.run(os.path.join(P.DATA, P.code_of(CURRENT)), P.TIMEZONE)
    except Exception as e:
        print(f"calendars failed ({type(e).__name__}); kept the last file", flush=True)
    from states.tx import videos  # the House's and Senate's recorded meetings (2026-12-03): a day's lists, once a day
    for year in range(CURRENT, FIRST - 1, -2):
        if os.path.isdir(os.path.join(P.DATA, P.code_of(year), "billhistory")):
            try:
                videos.main(year)
            except Exception as e:  # never holds the run back
                print(f"videos {year}: failed ({type(e).__name__}: {e})")
    from states.tx import journals  # floor votes, from the House and Senate journals
    for year in range(FIRST, CURRENT + 1, 2):
        if os.path.isdir(os.path.join(P.DATA, P.code_of(year), "billhistory")):
            journals.main(year)
            journals.senate(year, journals.senate_dates(year))
    from states.tx import hro  # House committee votes by member, from the House Research Organization's floor reports
    for year in range(CURRENT, FIRST - 1, -2):  # the current session first; about 120 PDFs a session, read once
        if os.path.isdir(os.path.join(P.DATA, P.code_of(year), "billhistory")):
            try:
                hro.main(year, minutes=8)
            except Exception as e:  # never holds the run back
                print(f"floor reports {year}: failed ({type(e).__name__}: {e})")
    from states.tx import minutes  # committee votes by member, from both houses' committee minutes (each read once)
    for year in (CURRENT, CURRENT - 2):
        if os.path.isdir(os.path.join(P.DATA, P.code_of(year), "billhistory")):
            try:
                minutes.main(year, minutes=float(os.environ.get("TX_MINUTES_BUDGET") or 6), current=year == CURRENT)
            except Exception as e:  # never holds the run back
                print(f"committee minutes {year}: failed ({type(e).__name__}: {e})")
    from states.tx import chapters  # laws' session-law chapters, from the Legislative Reference Library (each read once)
    for year in range(CURRENT, FIRST - 1, -2):
        if os.path.isdir(os.path.join(P.DATA, P.code_of(year), "billhistory")):
            try:
                chapters.main(year, minutes=4)
            except Exception as e:  # never holds the run back
                print(f"chapters {year}: failed ({type(e).__name__}: {e})")
    try:  # special sessions, before the texts (which merge theirs); never holds the run back
        specials()
    except (Exception, SystemExit) as e:
        print(f"special sessions: failed ({type(e).__name__}: {e})")
    from states.tx import vetoes  # the governor's scanned veto proclamations no journal prints (OCR)
    try:
        vetoes.main(minutes=8)
    except Exception as e:  # never holds the run back
        print(f"veto proclamations: failed ({type(e).__name__}: {e})")
    from states.tx import texts, billtext  # "What it does", from the bill analyses
    if os.path.isdir(os.path.join(P.DATA, P.code_of(CURRENT), "billhistory")):
        try:  # bills with no analysis: a lead from the bill's own text, 8 minutes a run (billtext.py)
            billtext.main(CURRENT, texts.analysed(CURRENT), 8)
        except Exception as e:  # never holds the run back
            print(f"bill texts {CURRENT}: failed ({type(e).__name__}: {e})")
        texts.main(CURRENT)
    # Next session's prefiled bills (November and December of even years): no analysis until a committee acts, so a lead
    # from their text too (2026-11-26: HB 266 of 2027 had no "What it does").
    if os.path.isdir(os.path.join(P.DATA, P.code_of(CURRENT + 2), "billhistory")):
        try:
            billtext.main(CURRENT + 2, texts.analysed(CURRENT + 2), 4)
        except Exception as e:  # never holds the run back
            print(f"bill texts {CURRENT + 2}: failed ({type(e).__name__}: {e})")
        try:
            texts.main(CURRENT + 2)
        except Exception as e:  # never holds the run back
            print(f"texts {CURRENT + 2}: failed ({type(e).__name__}: {e})")
    from states.tx import version_diffs  # what each amendment changed (2026-12-03): each version read once, 8 minutes a run
    for year in (CURRENT, CURRENT - 2):
        if year >= version_diffs.FIRST and os.path.isdir(os.path.join(P.DATA, P.code_of(year), "billhistory")):
            try:
                version_diffs.run(year, minutes=8 if year == CURRENT else 4)
            except Exception as e:  # never holds the run back
                print(f"version diffs {year}: failed ({type(e).__name__}: {e})")
    from states.tx import fiscal  # the LBB's fiscal notes' headlines (2026-12-03): each bill's newest note, read once
    for year in (CURRENT + 2, CURRENT):
        if os.path.isdir(os.path.join(P.DATA, P.code_of(year), "billhistory")):
            try:
                fiscal.main(year, minutes=6)
            except Exception as e:  # never holds the run back
                print(f"fiscal notes {year}: failed ({type(e).__name__}: {e})")
    from states.tx import gaa  # the bills the state budget sets money aside for (2026-12-10): each version read once
    try:
        gaa.main(CURRENT)
    except Exception as e:  # never holds the run back
        print(f"budget {CURRENT}: failed ({type(e).__name__}: {e})")
    for year in range(CURRENT - 2, FIRST - 1, -2):  # earlier sessions: a few minutes a run until each is read
        if os.path.isdir(os.path.join(P.DATA, P.code_of(year), "billhistory")):
            try:
                texts.main(year, minutes=6)
            except Exception as e:  # never holds the run back
                print(f"texts_{year}.json: failed ({type(e).__name__}: {e})")

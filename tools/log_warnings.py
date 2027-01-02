#!/usr/bin/env python3
"""New warnings in the downloads' logs (2027-01-02, the owner's yes). Daily in publish.yml's data checks.

A download that can't read something says so in its log and goes on, so one bad answer never stops a state; nobody read
those lines. That day's reading of two days of logs found Congress's newest actions refused in every run since the
afternoon before, D.C.'s law reader crashing on the new Council's first day, and, earlier, 178 signings and vetoes passed
over (docs/data-traps.md). This reads the last DAYS' download runs' logs (GitHub's API, one zip a run), keeps the lines
that say something wasn't read, and groups them by job and kind (numbers, names and addresses taken out).

A kind FAILs the run when it's new here and either a crash, or in each of its job's last STEADY runs (one bad answer on a
server's bad afternoon isn't news). It's then known: it fails once, and the summary goes on listing it while it lasts,
with the day it began, and again fails after every REMIND days. A kind not seen for FORGET days is forgotten.
Known kinds are in .log-warnings/seen.json (an Actions cache). The first run, with none, lists everything and passes.

  python3 tools/log_warnings.py [--days 1.2] [--zips DIR]     DIR: saved logs (<run id>.zip), to try it
Needs GH_TOKEN (actions: read)."""
import argparse, glob, io, json, os, re, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEEN = os.path.join(HERE, ".log-warnings", "seen.json")
REPO = os.environ.get("GITHUB_REPOSITORY", "judithhubbard/state-bill-tracker")
STEADY, REMIND, FORGET = 3, 30, 10
SAYS = re.compile(r"(?-i:\bLOOK\b)|\bnot read\b|couldn't|could not|\bunread(?:able)?\b|not parsed|\bfailed\b|didn't answer|"
                  r"^##\[error\]|\brefused\b|gave up|timed out|^Traceback|^\w*(?:Error|Exception)\b", re.I)
CRASH = re.compile(r"^Traceback|^(?:\w+\.)*\w*(?:Error|Exception): |\b(?:Type|Key|Name|Attribute|Index|Value|FileNotFound|Assertion|"
                   r"UnboundLocal|ZeroDivision)Error\b")
# Not warnings: a count of none, work already done, and the runner's own lines.
FINE = re.compile(r"\b0 (?:\w+ ){0,2}(?:failed|unread|unreadable|timed out|not read)\b|\b(?:requests|biographies) failed\)|failures \{\}|"
                  r"Node\.js|trace-deprecation|^hint: |DeprecationWarning|robots\.txt bars|failed three times left alone")
SOME = re.compile(r"\b[1-9][\d,]* (?:\w+ )?(?:failed|unread|unreadable|timed out|not read)\b")
JOBS_NOT = {"plan", "publish", "next"}


def kind(t):
    """The line without what changes from run to run."""
    t = re.sub(r"https?://\S+", "<address>", t)
    t = re.sub(r"'[^']*'|\"[^\"]*\"|\[[^\]]*\]|\{[^}]*\}", "<...>", t)
    t = re.sub(r"\b(?:[A-Z]{1,4}[ .]?)?\d[\w,.:/-]*", "#", t)
    return re.sub(r"\s+", " ", t).strip()[:120]


def lines(text):
    """A job's own output: not the runner's listing of each step's command."""
    listing = False
    for l in text.splitlines():
        t = re.sub(r"^\ufeff?\S+Z ", "", l)
        if t.startswith("##[group]Run"):
            listing = True
        elif t.startswith("##[endgroup]"):
            listing = False
        elif not listing and "\x1b[36" not in t:
            yield t


def read_zip(data):
    """{job: {kind: an example}} of a run's logs; a job with none is there, empty."""
    out = {}
    z = zipfile.ZipFile(io.BytesIO(data))
    for n in z.namelist():
        m = re.match(r"\d+_([^/]+)\.txt$", n)
        if not m or m.group(1) in JOBS_NOT:
            continue
        got = out.setdefault(m.group(1), {})
        crash = False
        for t in lines(z.read(n).decode("utf-8", "replace")):
            if t.startswith("Traceback"):  # (named by its last line, the error itself)
                crash = True
                continue
            if crash and (t.startswith(" ") or not t):
                continue
            if crash or SAYS.search(t) and (SOME.search(t) or not FINE.search(t)):
                got.setdefault(("crash: " if crash else "") + kind(t), t.strip()[:260])
            crash = False
    return out


def fetch(days):
    """[(run id, its logs' zip)], oldest first, of the finished download runs on main."""
    since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    runs = json.loads(subprocess.run(["gh", "run", "list", "-R", REPO, "-w", "download.yml", "-b", "main", "-L", "100", "--created", f">={since}",
                                      "--json", "databaseId,status"], capture_output=True, text=True, check=True).stdout)
    ids = sorted(r["databaseId"] for r in runs if r["status"] == "completed")

    def one(i):
        r = subprocess.run(["gh", "api", f"repos/{REPO}/actions/runs/{i}/logs"], capture_output=True)
        return (i, r.stdout) if r.returncode == 0 else (i, None)
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(one, ids))
    print(f"{len(ids)} download runs since {since}; {sum(d is None for _, d in got)} whose logs didn't come")
    return [(i, d) for i, d in got if d]


def judge(runs, seen, today, first):
    """(new, going on, seen): runs is [{job: {kind: example}}], oldest first."""
    by = {}
    for r in runs:
        for job, kinds in r.items():
            by.setdefault(job, []).append(kinds)
    new, old = [], []
    for job, each in sorted(by.items()):
        for k in sorted({k for kinds in each for k in kinds}):
            ex = next(kinds[k] for kinds in reversed(each) if k in kinds)
            steady = len(each) >= STEADY and all(k in kinds for kinds in each[-STEADY:])
            if not (steady or k.startswith("crash: ") or CRASH.search(ex)):
                continue
            key = f"{job}|{k}"
            had = seen.get(key)
            row = (job, sum(k in kinds for kinds in each), len(each), ex, (had or {}).get("first", today.isoformat()))
            told = date.fromisoformat(had["told"]) if had else None
            if not first and (told is None or (today - told).days >= REMIND):
                new.append(row)
                told = today
            else:
                old.append(row)
            seen[key] = {"first": row[4], "last": today.isoformat(), "told": (told or today).isoformat()}
    cut = (today - timedelta(FORGET)).isoformat()
    return new, old, {k: v for k, v in seen.items() if v["last"] >= cut}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--days", type=float, default=1.2)
    a.add_argument("--zips")
    a = a.parse_args()
    data = [(os.path.basename(p), open(p, "rb").read()) for p in sorted(glob.glob(os.path.join(a.zips, "*.zip")))] if a.zips else fetch(a.days)
    runs = []
    for i, d in data:
        try:
            runs.append(read_zip(d))
        except zipfile.BadZipFile:
            print(f"run {i}: its logs can't be opened")
    if not runs:
        print("No logs to read")
        return 1
    try:
        seen = json.load(open(SEEN))
    except (OSError, ValueError):
        seen = {}
    first = not seen
    new, old, seen = judge(runs, seen, date.today(), first)
    os.makedirs(os.path.dirname(SEEN), exist_ok=True)
    json.dump(seen, open(SEEN, "w"), indent=0, sort_keys=True)
    say = [f"## Warnings in the downloads' logs\n\n{len(runs)} runs read; {len(new)} new, {len(old)} known and going on"
           + (" (the first reading: all listed, none failed)" if first else "")]
    for head, rows in (("New", new), ("Going on", old)):
        if rows:
            say.append(f"\n### {head}\n")
            say += [f"- **{job}** ({n} of {of} runs, since {since}): `{ex.replace('`', chr(39))}`" for job, n, of, ex, since in rows]
    text = "\n".join(say)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(text + "\n")
    return int(bool(new))


if __name__ == "__main__":
    sys.exit(main())

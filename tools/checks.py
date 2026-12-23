#!/usr/bin/env python3
"""Gathers when each state's sources last answered (states/sources.py) and saves the set to the lists Worker, which
serves it at GET /checks for the pages (the opened bill's "Checked ..." line, the state page's tip, the Data status
page). Run by publish.yml after each build (2026-12-17, "When the site last checked").

Every download job hands its states' sources.json over as an artifact "checks-<job key>" (download.yml, kept 2 days).
This reads them from the download runs of the last 8 hours (both lanes), newest run last, and merges them into the
Worker's current set: for each state and source, the entry tried most recently wins, so a state whose job didn't run
keeps what it had. Needs GH_TOKEN (actions: read) and LISTS_ADMIN_TOKEN (never printed).

Usage: python3 tools/checks.py [--hours 8] [--dry-run]
"""
import glob, json, os, subprocess, sys, tempfile, urllib.request
from datetime import datetime, timedelta, timezone

API = os.environ.get("LISTS_API", "https://state-lists.lists-worker.workers.dev").rstrip("/")
AGENT = "statebilltracker-admin"


def token():
    t = os.environ.get("LISTS_ADMIN_TOKEN")
    if not t:
        try:
            t = open(os.path.expanduser("~/.state_lists_admin")).read().strip()
        except OSError:
            t = ""
    return t


def current():
    try:
        req = urllib.request.Request(f"{API}/checks", headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=30) as r:
            return (json.load(r) or {}).get("states") or {}
    except Exception as e:
        print(f"checks: the Worker's current set not read ({type(e).__name__}); starting from the runs alone")
        return {}


def runs(hours):
    since = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = subprocess.run(["gh", "run", "list", "-w", "download.yml", "-L", "40", "-b", "main", "--created", f">={since}",
                          "--json", "databaseId,createdAt"], capture_output=True, text=True, check=True).stdout
    return [r["databaseId"] for r in sorted(json.loads(out), key=lambda r: r["createdAt"])]


def merge(into, st, got):
    mine = into.setdefault(st, {})
    for key, e in (got or {}).items():
        old = mine.get(key)
        if not old or (e.get("tried") or "") >= (old.get("tried") or ""):
            # (The newer good read of the two: a failed try keeps the last one, and a run that restored an older copy
            # of the data, its cache not saved since, mustn't put an older time back.)
            if old and (old.get("ok") or "") > (e.get("ok") or ""):
                e = {**e, "ok": old["ok"]}
            mine[key] = e


def main():
    args = sys.argv[1:]
    hours = float(args[args.index("--hours") + 1]) if "--hours" in args else 8
    dry = "--dry-run" in args
    states = current()
    got = 0
    with tempfile.TemporaryDirectory() as tmp:
        for rid in runs(hours):
            d = os.path.join(tmp, str(rid))
            r = subprocess.run(["gh", "run", "download", str(rid), "-p", "checks-*", "-D", d], capture_output=True, text=True)
            if r.returncode:
                continue  # (a run with no such artifacts yet, or expired)
            for f in sorted(glob.glob(os.path.join(d, "checks-*", "*.json"))):
                try:
                    merge(states, os.path.basename(f)[:-5], json.load(open(f)))
                    got += 1
                except (OSError, ValueError):
                    pass
    at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"checks: {got} state files read; {len(states)} states in the set")
    if dry:
        print(json.dumps(states, indent=1)[:3000])
        return 0
    t = token()
    if not t:
        print("checks: no LISTS_ADMIN_TOKEN; not saved")
        return 0
    body = json.dumps({"at": at, "states": states}).encode()
    req = urllib.request.Request(f"{API}/admin/checks", data=body, method="PUT",
                                 headers={"Authorization": f"Bearer {t}", "Content-Type": "application/json", "User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=30) as r:
        print("checks: saved", json.load(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())

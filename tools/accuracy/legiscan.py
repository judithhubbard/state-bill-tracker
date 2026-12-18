"""Tennessee, Oklahoma, Maine and Rhode Island: their bills come from LegiScan (their legislatures' websites turn automated
requests away; states/LEGISCAN.md), so LegiScan is the source to compare with, and no query is spent on it: bulk() reads
what the last download saved, every bill at once: each bill's master-list entry (meta.json's "ml": status, status date,
last action and its day, read by legiscan.py at most every 110 minutes) where it's newer than the saved full record,
else the saved record's own status and history. This checks everything after the download (the converter, the build,
the publish) for every bill, not LegiScan against the legislature: legiscan.py's own counts and the Open States check
cover that.

LegiScan's status codes: 1 introduced, 2 engrossed (passed its first house), 3 enrolled (passed both), 4 passed (law),
5 vetoed, 6 failed (not compared). Maine's "passed" bills the governor held until the Legislature ended are pocket
vetoes on our site (states/me/laws.py reads the Law Library's history): compared by the lines only. Since 2026-12-17
Maine's records are made from Open States' files in LegiScan's shape (states/me/openstates_source.py, status 0): read the
same way, compared by the lines only."""
import glob, importlib, json, os, re, sys

import accuracy as A
from stages import rank

PACE = 0.0
STATUS = {1: None, 2: 2, 3: 3, 4: 5, 5: 6}
FLOOR = re.compile(r"(?<!held on desk)\b(?:passed|adopted)\b(?! on (?:first|second) consideration)|third (?:reading|consideration)|"
                   r"engrossed.*passed|read (?:a )?third time|finally passed|passed to be engrossed|in concurrence", re.I)


def _rules(st, data):
    mod = importlib.import_module(f"states.{st}.convert")
    rules = mod.RULES
    rules.data_dir = data
    return rules


def bulk(session, ctx):
    rules = _rules(ctx.st, ctx.data)
    folder = rules.session_folders().get(int(session))
    if not folder:
        return {}
    meta = json.load(open(os.path.join(folder, "meta.json")))
    ml = {k: v.get("ml") for k, v in (meta.get("bills") or {}).items() if isinstance(v, dict)}
    out = {}
    for f in glob.glob(os.path.join(folder, "bill", "*.json")):
        try:
            b = json.load(open(f))["bill"]
        except (OSError, ValueError, KeyError):
            continue
        try:
            num = rules.number(b)
        except Exception:
            continue
        lines = [[h.get("date") or "", h.get("action") or ""] for h in b.get("history") or []]
        status, sdate = int(b.get("status") or 0), b.get("status_date") or ""
        m = ml.get(str(b.get("bill_id"))) or {}
        if m.get("change_hash") and m["change_hash"] != b.get("change_hash"):
            if m.get("last_action_date") and m.get("last_action"):
                lines.append([m["last_action_date"], m["last_action"]])
            if m.get("status"):
                status, sdate = int(m["status"]), m.get("status_date") or sdate
        stage = STATUS.get(status)
        lv = A.level(lines)
        if stage in (3, 4) and lv in ("law", "veto"):
            stage = 5 if lv == "law" else 6  # (the code lags the governor's line: TN HB1882 of 2026 "Vetoed by Governor.")
        if stage == 6 and any(A.GOV_SIGNED.search(w) for _, w in lines):
            stage = 5  # (a line-item veto of a signed bill: OK HB2235 of 2025)
        if stage == 2 and not any(FLOOR.search(w) for _, w in lines):
            stage = None  # (TN SB 1 of 2025: "Engrossed; ready for transmission to House" after the session, no vote)
        if ctx.st == "me" and stage in (5, 6):
            stage = None  # (Maine's outcomes are settled from the Law Library's pages, not LegiScan's code)
        rec = {"lines": lines, "url": b.get("state_link") or b.get("url") or ""}
        if stage is not None:
            rec["stage"] = stage
        # Companions our converter keeps as one record (Tennessee's House and Senate bills: number() gives both the
        # same number): the one further along, as the record shows it.
        if num in out:
            key = lambda r: (rank(r.get("stage") or 0), A.newest(r["lines"])[0])
            if key(out[num]) >= key(rec):
                continue
        out[num] = rec
    return out


def official(session, num, ctx):
    """Only reached when bulk() found no saved copy of the session (next year's prefiled bills before their first
    download): nothing to compare with."""
    raise RuntimeError("no saved LegiScan copy of this session")

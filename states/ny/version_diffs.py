#!/usr/bin/env python3
"""What each amendment changed in a New York bill (2026-12-02, the owner; notes/version-diffs.md): S620 -> S620A -> ...

For every bill of the session with an amended print (activeVersion "A" or later), one request to the Senate's API,
/api/3/bills/<session>/<print>?fullTextFormat=TEMPLATE, answers with every print's text. Each print is read by
states/ny/version_diff.py's read() and kept compactly (pack(): title, words, one mark a word) in
data/ny/version_texts_<session>.json.gz, so the records can be worked out again without the API when the rules change
(RULES; --recompute). The records, what the site shows, are in data/ny/version_diffs_<session>.json.gz: per bill
number (S620), record() of version_diff.py: everything changed since it was introduced ("all") and each amendment
("steps"), with the sponsor's memo's own account of the change when the current print's memo has one (the Senate's memo
from the same answer; the Assembly's from data/ny/assembly_memos_<session>.json, states/ny/memos.py).

A bill is asked for again only when its activeVersion is newer than the saved copy's. Requests are 2 seconds apart; the
run stops after FETCH_MINUTES (default 8) and saves what it has every 100 bills, so the first copy (about 3,500 bills of
2025-26, about 2 hours of requests) fills in over several runs, newest actions first. Both files live in the New York
job's Actions cache (data/ny), not git. Only the current session is read (fetch.py); build_data.py shows the records
on the current session's page and the one before it, so a finished session's records stay in the cache, final.

Usage: python3 states/ny/version_diffs.py <session> [--recompute] [--only S620,S2047] [--max N] [--from DIR]
(--from DIR: read answers saved earlier as DIR/<S620>_TEMPLATE.json instead of asking the API: a local test.)
API key from NYSENATE_API_KEY, else ~/.nysenate_api_key (never printed: the request's address carries it).
"""
import gzip, json, os, re, sys, time, urllib.parse, urllib.request

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import version_diff as V  # noqa: E402

DATA = os.path.join(HERE, "data")
# Raise when version_diff.py's wording or matching changes: the next run works every record out again from the saved
# texts (no requests).
RULES = 1


def texts_path(session):
    return os.path.join(DATA, "ny", f"version_texts_{session}.json.gz")


def diffs_path(session):
    return os.path.join(DATA, "ny", f"version_diffs_{session}.json.gz")


def load_gz(path, empty):
    try:
        return json.load(gzip.open(path, "rt"))
    except (OSError, ValueError):
        return empty


def save_gz(path, obj):
    tmp = path + ".tmp"
    with gzip.open(tmp, "wt", compresslevel=6) as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def bills(session):
    p = os.path.join(DATA, f"bills_{session}.json")
    d = json.load(open(p)) if os.path.exists(p) else json.load(gzip.open(p + ".gz", "rt"))
    b = d["bills"]
    return list(b.values()) if isinstance(b, dict) else b


def last_day(b):
    acts = b.get("actions") or []
    return max((a.get("date") or "" for a in acts), default="") or b.get("publishDate") or ""


def fetch(session, num, key):
    q = urllib.parse.urlencode({"key": key, "fullTextFormat": "TEMPLATE"})
    url = f"https://legislation.nysenate.gov/api/3/bills/{session}/{num}?{q}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                d = json.load(r)
            if d.get("success"):
                return d["result"]
            return None
        except Exception as e:  # (never print the address: it carries the key)
            print(f"  {num}: retry {attempt + 1} ({type(e).__name__})", file=sys.stderr)
        time.sleep(5 * (attempt + 1))
    return None


def memo_for(entry, asm, num):
    """The current print's sponsor's memo: the Senate's from the API's answer, the Assembly's from memos.py's file."""
    return entry.get("memo") or (asm.get(num) if num.startswith("A") else None)


def work_out(base, entry, asm):
    prints = {v: (p[0], V.unpack(p[1:])) for v, p in entry["p"].items()}
    if len(prints) < 2:
        return None
    rec = V.record(prints, memo_for(entry, asm, base + entry["a"]))
    if rec:
        rec["c"] = entry["c"]
    return rec


def for_page(recs, session):
    """build_data.py's DATA.versionDiffs for the current page: {record index (a string): {"n": the bill number whose
    prints these are, "f": the day it was introduced, "p": [[letter, day, one line of what that amendment changed,
    1 if it rewrote most of the bill], ...], "b": the letter of the print that rewrote it, "d": the details (the plain
    list, the changed passages, each amendment's), which split_payload() moves into the diff pieces}}. A record with
    numbers in both houses shows the first number with a record (the record's own order: the bill that moved)."""
    saved = load_gz(diffs_path(session), {"bills": {}})["bills"]
    out = {}
    for i, r in enumerate(recs):
        n = next((n for n in (re.sub(r"(?<=\d)[A-Z]$", "", x) for x in r.get("nums", [])) if n in saved), None)
        if not n:
            continue
        rec = saved[n]
        a = rec["all"]
        out[str(i)] = {"n": n, "f": a.get("f") or "", "b": a.get("big") or "",
                       "p": [[s["v"], s["d"], s["l"], 1 if s.get("w") else 0] for s in rec["steps"]],
                       "d": {"all": slim(a), "steps": [slim(s) for s in rec["steps"]]}}
    return out


def slim(d):
    """What the page reads of a diff: the plain list (s), the passages (x), the memo's words (and, California's, where
    they're from: mf), the letters and days."""
    return {k: v for k, v in d.items() if k in ("s", "x", "memo", "mf", "memos", "v", "d", "p", "w", "big", "f")}


def main():
    args = sys.argv[1:]
    session = int(args[0])
    recompute = "--recompute" in args
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    most = int(args[args.index("--max") + 1]) if "--max" in args else None
    saved_dir = args[args.index("--from") + 1] if "--from" in args else None
    minutes = float(os.environ.get("FETCH_MINUTES", "8"))
    saved = load_gz(texts_path(session), {"session": session, "bills": {}})
    out = load_gz(diffs_path(session), {"session": session, "rules": RULES, "bills": {}})
    try:
        asm = json.load(open(os.path.join(DATA, "ny", f"assembly_memos_{session}.json")))
    except (OSError, ValueError):
        asm = {}
    amended = [b for b in bills(session) if b.get("activeVersion") and not b.get("resolution")]
    if only:
        amended = [b for b in amended if b["printNo"] in only]
    want = [b for b in amended if saved["bills"].get(b["printNo"], {}).get("a", "") < b["activeVersion"]]
    want.sort(key=last_day, reverse=True)
    if most is not None:
        want = want[:most]
    print(f"version diffs {session}: {len(amended)} amended bills, {len(want)} to read", file=sys.stderr)
    key = None
    if want and not recompute and not saved_dir:
        key =os.environ.get("NYSENATE_API_KEY") or open(os.path.expanduser("~/.nysenate_api_key")).read().strip()
    start, read, redo = time.time(), 0, set()
    for b in ([] if recompute else want):
        if time.time() - start > minutes * 60:
            print(f"  stopped after {minutes:g} minutes; the rest next run", file=sys.stderr)
            break
        if read and not saved_dir:
            time.sleep(2)
        num = b["printNo"]
        if saved_dir:  # (a test: answers saved earlier, <dir>/<S620>_TEMPLATE.json)
            p = os.path.join(saved_dir, f"{num}_TEMPLATE.json")
            r = json.load(open(p))["result"] if os.path.exists(p) else None
        else:
            r = fetch(session, num, key)
        read += 1
        if not r:
            print(f"  {num}: not read; the last copy is kept", file=sys.stderr)
            continue
        items = (r.get("amendments") or {}).get("items") or {}
        active = r.get("activeVersion") or ""
        entry = {"c": (b.get("chamber") or "")[:1], "a": active,
                 "p": {v: [a.get("publishDate") or ""] + V.pack(V.read(a.get("fullTextTemplate") or ""))
                       for v, a in sorted(items.items())}}
        memo = (items.get(active) or {}).get("memo")
        if V.memo_change(memo):  # (kept whole, so a change in the rules can read it again)
            entry["memo"] = memo
        saved["bills"][num] = entry
        redo.add(num)
        if read % 100 == 0:
            save_gz(texts_path(session), saved)
    if read:
        save_gz(texts_path(session), saved)
    # The records: the bills read now, every bill when the rules changed, and any saved bill without one.
    if recompute or out.get("rules") != RULES:
        redo = set(saved["bills"])
        out = {"session": session, "rules": RULES, "bills": {}}
    redo |= {n for n in saved["bills"] if n not in out["bills"]}
    for n in sorted(redo):
        try:
            rec = work_out(n, saved["bills"][n], asm)
        except Exception as e:  # one bad text shouldn't stop the rest
            print(f"  {n}: not worked out ({type(e).__name__}: {e})", file=sys.stderr)
            continue
        if rec:
            out["bills"][n] = rec
        else:
            out["bills"].pop(n, None)
    if redo:
        save_gz(diffs_path(session), out)
    src = {}
    for rec in out["bills"].values():
        s = rec["all"].get("src", "?")
        src[s] = src.get(s, 0) + 1
    print(f"version diffs {session}: read {read}, worked out {len(redo)}; {len(out['bills'])} bills with records "
          f"(top list from: {', '.join(f'{k} {v}' for k, v in sorted(src.items()))})", file=sys.stderr)


if __name__ == "__main__":
    main()

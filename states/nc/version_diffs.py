#!/usr/bin/env python3
"""What each amendment changed in a North Carolina bill (2026-12-10; notes/version-diffs.md section 9,
states/nc/NOTES.md): the bill panel's "What changed since it was introduced", as New York's and Illinois's.

Each bill's record (data/nc/<session>/bills/<H4>.json) lists its editions: "Filed" and "Edition 1" (the same text), then
one for each committee substitute and each set of floor amendments engrossed, and "Ratified" (after a conference report,
its only text). For each bill with a second edition, run() reads each edition's HTML once (.../Bills/House/HTML/
H805v4.html; states/nc/version_diff.py's read(), compactly), two seconds apart by fetch.py's clock (robots.txt's
Crawl-delay), at most `minutes` a run, laws first, then the bills acted on last. An edition's text doesn't change. The
edition's own heading says how it came to be and when ("Senate Judiciary Committee Substitute Adopted 6/18/25"): its code
is its file's number and that, e.g. "3SC" (the Senate committee's substitute), "4SF" (amended on the Senate floor), "5R"
(as both houses passed it), "5RC" (the same, from a conference report); states/nc/profile.js's vdNames() names them. A
bill with an edition that can't be read, or whose heading gives no day, gets no record.

Kept (in the North Carolina job's Actions cache, data/nc, not git): data/nc/<session>/version_texts.json.gz, the texts
and headings, and data/nc/version_diffs_<session>.json.gz, the records (states/version_common.py's work_out()).

A first copy (2025-26: 464 bills, 1,505 editions) takes about 50 minutes of requests: seven runs.

Usage: python3 states/nc/version_diffs.py <year> --recompute [--only H805,S101]   (works the records out again from the
saved texts; the reading is fetch.py's, on GitHub)
"""
import json, os, re, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.nc import profile as P  # noqa: E402
from states.nc import version_diff as T  # noqa: E402

FIRST = 2025     # the first session with records (the site shows them on the current session's page and the one before)
RULES = 1        # raise when the reading of a saved text or the wording changes: the records are worked out again
MAX_WORDS = 60_000   # a longer bill (the budget) isn't compared
AGAIN = 7 * 86400    # an edition that couldn't be read is asked for again after a week


def texts_path(session):
    return os.path.join(P.DATA, str(session), "version_texts.json.gz")


def diffs_path(session):
    return os.path.join(P.DATA, f"version_diffs_{session}.json.gz")


def plan(session):
    """{bill: {"files": [(edition's file name, address)], "d": the bill's record, "rank"}} for the bills with a second
    edition."""
    out = {}
    folder = os.path.join(P.DATA, str(session), "bills")
    for f in os.listdir(folder) if os.path.isdir(folder) else []:
        try:
            d = json.load(open(os.path.join(folder, f)))
        except (OSError, ValueError):
            continue
        if d.get("kind") not in ("HB", "SB"):
            continue
        eds = [(e.get("label") or "", e.get("pdf") or "") for e in d.get("editions") or []]
        if not any(label == "Edition 2" for label, _ in eds):
            continue
        files = []
        for label, pdf in eds:
            m = re.search(r"/PDF/(\w+)\.pdf$", pdf)
            if m and (re.fullmatch(r"Edition \d+", label) or label == "Ratified"):
                files.append((m.group(1), re.sub(r"/PDF/(\w+)\.pdf$", r"/HTML/\1.html", pdf)))
        hist = d.get("history") or []
        if len(files) < 2 or not hist:
            continue
        out[d.get("number") or f[:-5]] = {"files": files, "d": d, "rank": (1 if d.get("law") else 0, hist[-1].get("date") or "")}
    return out


def edition(bill, d, name, lines):
    """(code, day) of an edition from its heading's lines; None when they don't say."""
    num = re.search(r"v(\d+)$", name).group(1)
    hist = d.get("history") or []
    if not lines:
        return None
    last = lines[-1]
    if last == "RATIFIED BILL":
        day = next((h.get("date") for h in hist if (h.get("action") or "").startswith("Ratified")), "")
        conf = any(re.match(r"Conf (?:Report|Rpt)\b.*\b(?:Adopted|Passed)", h.get("action") or "") for h in hist)
        return (f"{num}R{'C' if conf else ''}", day) if day else None
    m = re.search(r"(\d{1,2})/(\d{1,2})/(\d{2})$", last)
    if not m:
        return None
    day = f"20{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    origin = bill[0]
    if "Committee Substitute" in last:
        house = "H" if last.startswith("House ") else "S" if last.startswith("Senate ") else origin
        return f"{num}{house}C", day
    if "Engrossed" in last:
        that = [h for h in hist if h.get("date") == day and h.get("chamber")]
        house = next((h["chamber"][0] for pat in (r"Engrossed$", r"Amend Adopted", r"Passed (?:2nd|3rd) Reading")
                      for h in that if re.match(pat, h.get("action") or "")), None)
        return (f"{num}{house}F", day) if house else (num, day)
    return num, day


def run(session, minutes, F, stop=lambda: False):
    """fetch.py's step: read the editions still missing, then the records. F: the running fetch module (its address,
    clock and refused()). Returns the number of editions left."""
    if session < FIRST:
        return 0
    from states.nc.billtext import decode, get_bytes
    pl = plan(session)
    saved = C.load_gz(texts_path(session), {"v": {}, "head": {}, "skip": {}})
    now = time.time()
    want = [(n, u) for b in sorted(pl, key=lambda b: pl[b]["rank"], reverse=True) for n, u in pl[b]["files"]
            if n not in saved["v"] and now - saved["skip"].get(n, 0) > AGAIN]
    read = done = 0
    try:
        for n, u in want:
            if time.time() - now > minutes * 60 or stop():
                break
            done += 1
            body = get_bytes(u, F)
            page = decode(body) if body else ""
            d = T.read(page) if page else None
            if not d or not d["tokens"]:
                saved["skip"][n] = int(time.time())
                continue
            # (The budget's editions, 200,000 words and more: noted as read, their words not kept.)
            saved["v"][n] = C.pack(d if len(d["tokens"]) <= MAX_WORDS else C.doc(d["title"], [], []))
            saved["head"][n] = T.heading(page)
            saved["skip"].pop(n, None)
            read += 1
            if read % 60 == 0:
                C.save_gz(texts_path(session), saved)
    finally:
        if done:
            C.save_gz(texts_path(session), saved)
    left = len(want) - done
    print(f"  version diffs {session}: {len(pl)} bills with a second edition; {read} editions read now, {left} left", flush=True)
    records(session, pl, saved)
    return left


def records(session, pl, saved, only=None):
    need, texts = {}, dict(saved["v"])
    for b, p in pl.items():
        vs, d, bad = [], p["d"], False
        title = ""
        for k, (n, _) in enumerate(p["files"]):
            if n not in saved["v"]:
                vs.append(("?", "", n))   # (not read yet: work_out() waits for it)
                continue
            t = saved["v"][n]
            if k == 0:
                vs.append(("0", next((h.get("date") for h in d["history"] if h.get("date")), ""), n))
            else:
                c = edition(b, d, n, saved["head"].get(n))
                if not c:
                    bad = True
                    break
                vs.append((c[0], max(c[1], vs[-1][1]), n))
            # (The ratified bill prints no short title: the bill's own, unless it's the last edition's in other dress.)
            if not t[0]:
                new = T.tidy_title(d.get("title"))
                same = re.sub(r"\W", "", new).lower() == re.sub(r"\W", "", title).lower()
                t = [title if same or not new else new] + t[1:]
                texts[n] = t
            title = t[0]
            bad = bad or not 0 < len(t[2]) <= MAX_WORDS
        if not bad:
            need[b] = vs
    return C.work_out(diffs_path(session), need, texts, {}, T.eff, T.about, RULES, only)


def for_page(recs, session):
    return C.for_page(recs, diffs_path(session))


def main():
    args = sys.argv[1:]
    session = int(args[0])
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    if "--recompute" not in args:
        raise SystemExit("states/nc/fetch.py reads the editions (on GitHub, two seconds apart); here only --recompute "
                         "works the records out again from the saved texts")
    if os.path.exists(diffs_path(session)) and not only:
        os.remove(diffs_path(session))
    records(session, plan(session), C.load_gz(texts_path(session), {"v": {}, "head": {}, "skip": {}}), only)


if __name__ == "__main__":
    main()

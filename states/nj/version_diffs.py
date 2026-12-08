#!/usr/bin/env python3
"""What each amendment changed in a New Jersey bill (2026-12-03; notes/version-diffs.md section 7, states/nj/NOTES.md):
the bill panel's "What changed since it was introduced", as New York's and California's.

The session's document list (BILLWP.TXT in DB<session>_TEXT.zip, which fetch.py downloads) names each bill's versions:
its text as introduced ("I", A3258_I1), each reprint ("R", or "RS" for a reprint of a committee substitute: _R1, _R2
...) and committee substitutes ("ACS"/"SCS", _U1), with the committee or house and day that made it in the Comment
("ATG 6/1/26 1R", "Senate 5/28/26 3R"); and the committee and floor statements ("S", "FS"), whose Comment names the same
committee and day ("ATG 6/1/26"). For every bill with a reprint or a substitute, run() reads each version not read yet
(states/nj/version_diff.py's read(), kept compactly in data/nj/version_texts_<session>.json.gz by file) and the
statement made with each, whose "COMMITTEE AMENDMENTS:" leads that version's list. The records are in
data/nj/version_diffs_<session>.json.gz (states/version_common.py's work_out()). All of it in the New Jersey job's
Actions cache (data/nj), not git.

pub.njleg.gov answers quickly (robots.txt allows all; texts.py reads 0.15 s apart, as this does): a session's first copy
(2024-25: 1,177 bills with 1,595 reprints) is a few runs of `minutes`.

Version names in the records: "R1.A" (first reprint, an Assembly committee's amendments), "R2.SF" (second reprint,
Senate floor amendments), "U1.A" (an Assembly committee substitute); profile.js's vdNames() words them.

Usage: python3 states/nj/version_diffs.py <session> [--recompute] [--only A3258,S1000] [--max N]
"""
import os, re, sys, time, urllib.error, urllib.request, zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.nj import profile as P  # noqa: E402
from states.nj import version_diff as N  # noqa: E402

FIRST = 2024     # the first session with records (the site shows them on the current session's page and the one before)
RULES = 1        # raise when the reading or the wording changes: the records are worked out again (no reading)
GAP = 0.15


def texts_path(session):
    return os.path.join(P.DATA, f"version_texts_{session}.json.gz")


def diffs_path(session):
    return os.path.join(P.DATA, f"version_diffs_{session}.json.gz")


def who(comment):
    """"ATG 6/1/26 1R" -> "A" (an Assembly committee), "SBA ..." -> "S", "Senate 5/28/26 3R" -> "SF" (the Senate floor),
    "Assembly ..." -> "AF"; else ""."""
    w = (comment or "").split()
    if not w:
        return ""
    if w[0] in ("Senate", "Assembly"):
        return w[0][0] + "F"
    if re.fullmatch(r"[AS][A-Z]{2,3}", w[0]):
        return w[0][0]
    return ""


def day_of(comment, mod):
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{2})\b", comment or "")
    if m:
        return f"20{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    from states.nj.texts import day
    return day(mod)


def year_fixed(comment, lo):
    """A Comment whose day ("SJU 5/16/20 1R") falls before `lo` (the introduction's day), with the year written as the
    first from lo's year on that puts it on or after lo; else the Comment as it is."""
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{2})\b", comment or "")
    if not m or not lo or day_of(comment, "") >= lo:
        return comment
    for y in range(int(lo[:4]), int(lo[:4]) + 3):
        if f"{y}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" >= lo:
            return comment[:m.start(3)] + f"{y % 100:02d}" + comment[m.end(3):]
    return comment


def needed(session):
    """({bill: [(code, day, file url)] in order}, {bill: {code: statement url}}) for the bills with a reprint or a
    substitute."""
    from states.nj.convert import _rows
    from states.nj.texts import doc_url
    path = os.path.join(P.DATA, f"DB{session}_TEXT.zip")
    if not os.path.exists(path):
        return {}, {}
    z = zipfile.ZipFile(path)
    docs = {}
    for r in _rows(z, "BILLWP.TXT"):
        if r["BillType"] not in ("A", "S"):
            continue
        docs.setdefault(r["BillType"] + r["BillNumber"], []).append(r)
    intro_day = {r["BillType"] + r["BillNumber"]: day_of("", r["IntroDate"]) for r in _rows(z, "MAINBILL.TXT")}
    need, stmt = {}, {}
    for b, rs in docs.items():
        intro = [r for r in rs if r["DocType"] == "I"]
        later = [r for r in rs if r["DocType"] in ("R", "RS", "ACS", "SCS")]
        if not intro or not later:
            continue
        u0 = doc_url(intro[0]["Document"])
        if not u0:
            continue
        vs = [("I", intro_day.get(b) or day_of("", intro[0]["ModDate"]), u0, 0)]
        # A Comment's day before the bill was introduced is a mistyped year: S2438 of 2024's first reprint "SJU 5/16/20
        # 1R" for the Judiciary Committee's amendments of May 16, 2024 (its statement "SJU 5/16/24"). Read as the first
        # year from the introduction's on (2026-12-08, docs/data-traps.md).
        rs = [{**r, "Comment": year_fixed(r["Comment"], vs[0][1])} for r in rs]
        later = [r for r in rs if r["DocType"] in ("R", "RS", "ACS", "SCS")]
        for r in later:
            u = doc_url(r["Document"])
            stem = re.search(r"_([A-Z]\d+)\.\w+$", r["Document"])
            if not u or not stem:
                continue
            code = stem.group(1) + ("." + who(r["Comment"]) if who(r["Comment"]) else "")
            # (In the order they were made: the day the committee or house acted, then the reprint's number.)
            vs.append((code, day_of(r["Comment"], r["ModDate"]), u, int(r["ReprintNum"] or 0)))
        vs.sort(key=lambda v: (v[0] != "I", v[1], v[3], v[0]))
        need[b] = [v[:3] for v in vs]
        # Each version's statement: the statement whose Comment names the same committee (or house) and day.
        by = {" ".join(r["Comment"].split()[:2]): doc_url(r["Document"]) for r in rs if r["DocType"] in ("S", "FS")}
        for r in later:
            k = " ".join(r["Comment"].split()[:2])
            stem = re.search(r"_([A-Z]\d+)\.\w+$", r["Document"])
            if k in by and by[k] and stem:
                stmt.setdefault(b, {})[stem.group(1) + ("." + who(r["Comment"]) if who(r["Comment"]) else "")] = by[k]
    return need, stmt


def get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org data fetch"})
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read().decode("cp1252", "replace")
    except urllib.error.HTTPError as e:
        return "" if e.code == 404 else None
    except Exception:
        return None


def run(session, minutes=6, most=None, only=None):
    """fetch.py's step: read the versions and statements still missing (at most `minutes`), then the records."""
    if session < FIRST:
        return
    need, stmt = needed(session)
    if only:
        need = {b: v for b, v in need.items() if b in only}
    saved = C.load_gz(texts_path(session), {"v": {}, "s": {}})
    order = sorted(need, key=lambda b: need[b][-1][1], reverse=True)   # (the newest amendments first)
    want = []
    for b in order:
        want += [("v", u) for _, _, u in need[b] if u not in saved["v"]]
        want += [("s", u) for u in (stmt.get(b) or {}).values() if u not in saved["s"]]
    if most is not None:
        want = want[:most]
    print(f"  version diffs {session}: {len(need)} bills with a reprint or substitute; {len(want)} files to read",
          file=sys.stderr)
    start, n = time.time(), 0
    for kind, url in want:
        if time.time() - start > minutes * 60:
            print(f"  version diffs {session}: {len(want) - n} files left for the next run", file=sys.stderr)
            break
        if n:
            time.sleep(GAP)
        page = get(url)
        n += 1
        if page is None:
            continue
        if kind == "v":
            d = N.read(page) if page else None
            if d and d["tokens"]:
                saved["v"][url] = C.pack(d)
        else:
            saved["s"][url] = N.statement_text(page)[:8000] if page else ""   # (the text: rules can change)
        if n % 300 == 0:
            C.save_gz(texts_path(session), saved)
    if n:
        C.save_gz(texts_path(session), saved)
    records(session, need, stmt, saved, only)


def label(committee, code):
    if committee:
        return f"From the {committee}'s statement."
    if code.endswith("F"):
        return f"From the statement on the {'Senate' if code.endswith('SF') else 'General Assembly'}'s floor amendments."
    return "From the committee's statement."


def records(session, need, stmt, saved, only=None):
    tops = {}
    for b, by in stmt.items():
        for code, u in by.items():
            t = saved["s"].get(u) or ""
            words = N.amendments(t) if t else None
            if words:
                committee = N.committee_of(t)
                tops.setdefault(b, {})[code] = (words, label(committee, code))
    return C.work_out(diffs_path(session), need, saved["v"], tops, N.eff, N.about, RULES, only)


def for_page(recs, session):
    return C.for_page(recs, diffs_path(session))


def main():
    args = sys.argv[1:]
    session = int(args[0])
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    if "--recompute" in args:
        if os.path.exists(diffs_path(session)):
            os.remove(diffs_path(session))
        need, stmt = needed(session)
        records(session, need, stmt, C.load_gz(texts_path(session), {"v": {}, "s": {}}), only)
    else:
        run(session, float(os.environ.get("VD_MINUTES", "6")),
            int(args[args.index("--max") + 1]) if "--max" in args else None, only)


if __name__ == "__main__":
    main()

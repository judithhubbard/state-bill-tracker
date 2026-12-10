#!/usr/bin/env python3
"""What each amendment changed in a Michigan bill (2026-12-10; notes/version-diffs.md section 9, states/mi/NOTES.md):
the bill panel's "What changed since it was introduced", as New York's and Illinois's.

The Legislature's file server (https://www.legislature.mi.gov/documents/2025-2026/, no robots.txt, one request a second
as it asks) keeps one copy of each version, in folders whose listings give the names:
  billintroduced/House/htm/2025-HIB-4824.htm    as introduced
  billengrossed/House/htm/2025-HEBH-4824.htm    as the House passed it
  billengrossed/House/htm/2025-HEBS-4824.htm    as the Senate passed it (when it changed it, or passed it at all)
  billconcurred/House/htm/2025-HCB-4824.htm     as both houses passed it: the first house agreed to the other's changes,
                                                or both adopted a conference committee's report
and the same for Senate bills (SIB, SEBS, SEBH, SCB). The enrolled bill (billenrolled) has the last one's words, printed
without their marks, so it isn't read. A committee's substitute has no file of its own until the house passes it. The
days are the bill's history's (data/mi/<session>/<house>/*.xml): each house's passage, and the concurrence or the
conference report; a bill whose history lacks one has no record.

run() reads the files of the bills that passed a house, once each (again when the listing's size changes; its dates
change for every file whenever the server's copy is made again), at most `minutes` a run, laws first. Kept (in the
Michigan job's Actions cache, not git): data/mi/<session>-<session + 1>/version_texts.json.gz and
data/mi/version_diffs_<session>.json.gz (states/version_common.py's work_out()).

Usage: python3 states/mi/version_diffs.py <year> --recompute [--only HB4824,SB596]   (from the saved texts; the reading is
fetch.py's, on GitHub)
"""
import glob, os, re, sys, time
import xml.etree.ElementTree as ET
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.mi import profile as P  # noqa: E402
from states.mi import version_diff as T  # noqa: E402
from states.mi.billtext import decode  # noqa: E402

FIRST = 2025     # the first session with records (the site shows them on the current session's page and the one before)
RULES = 1        # raise when the reading of a saved text or the wording changes: the records are worked out again
MAX_WORDS = 60_000     # a longer bill (a budget) isn't compared
MAX_BYTES = 2_500_000  # nor downloaded (the budgets' files are up to 8 MB, mostly tables)
AGAIN = 7 * 86400      # a file that couldn't be read is asked for again after a week
SITE = "https://www.legislature.mi.gov"
FOLDERS = ("billintroduced", "billengrossed", "billconcurred")


def folder(session):
    return os.path.join(P.DATA, f"{session}-{session + 1}")


def texts_path(session):
    return os.path.join(folder(session), "version_texts.json.gz")


def diffs_path(session):
    return os.path.join(P.DATA, f"version_diffs_{session}.json.gz")


def listings(session, get):
    """{bill: {kind: (file name, address, size)}} of the bills some house passed; kind "I" introduced, "H"/"S" as that
    house passed it, "C" as both did. None when a listing can't be read."""
    out = {}
    for house in ("House", "Senate"):
        for f in FOLDERS:
            page = get(f"{SITE}/documents/{session}-{session + 1}/{f}/{house}/htm/")
            if not page:
                return None
            for size, path, name, h, kind, num in re.findall(
                    r"(\d+) <A HREF=\"([^\"]*/(\d{4}-([HS])(IB|EBH|EBS|CB)-(\d{4})\.htm))\"", page.decode("utf-8", "replace"), re.I):
                kind = {"IB": "I", "EBH": "H", "EBS": "S", "CB": "C"}[kind.upper()]
                out.setdefault(f"{h.upper()}B{int(num)}", {})[kind] = (name, SITE + path, int(size))
    return {b: v for b, v in out.items() if "I" in v and len(v) > 1}


def days(session, bill):
    """{"I", "H", "S", "C": day} from the bill's history, "conf" when a conference committee's report was adopted, and
    its rank for reading (laws first, then the latest acted on)."""
    from states.mi.convert import kids, steps_of
    house = "house" if bill[0] == "H" else "senate"
    found = glob.glob(os.path.join(folder(session), house, f"*-{bill[:2]}-{int(bill[2:]):04d}.xml"))
    if not found:
        return None
    r = ET.parse(found[0]).getroot()
    steps = steps_of(sorted(kids(r, "HistoryItem", "historyitems"), key=lambda h: int(h.findtext("sequence") or 0)),
                     date.today().isoformat())
    if not steps:
        return None
    # A vote's line is sometimes dated weeks late, between lines of the right day (HB 4420 of 2025's Senate passage,
    # "2025-12-02" with "TITLE AMENDED" and "RETURNED TO HOUSE" after it, 2025-10-30): then the day of those.
    for i, s in enumerate(steps):
        near = [d for d in (x[0] for x in steps[i + 1:i + 4]) if d < s[0] and (not i or d >= steps[i - 1][0])]
        if near:
            steps[i] = (near[0],) + tuple(s[1:])
    out = {"I": steps[0][0]}
    for d, h, t, a in steps:
        if t in ("PASSED HOUSE", "PASSED SENATE"):
            out["H" if t == "PASSED HOUSE" else "S"] = d
        elif t == "CONFERENCE ADOPTED":
            out["C"], out["conf"] = d, True
        elif re.search(r"\bconcurred in\b", a, re.I) and re.search(r"(?:house|senate) (?:substitute|amendment)", a, re.I) \
                or t == "CONCURRED":
            out["C"] = d
    for d, h, t, a in steps:   # (no changes to agree to: the second house's passage)
        if t == "ENROLLED":
            out.setdefault("C", d)
    law = bool((r.findtext("publicact/panumber") or "").strip())
    out["rank"] = (law, max((s[0] for s in steps if s[0]), default=""))
    return out


def chain(bill, kinds):
    """A bill's versions in order: introduced, the first house's, the other's, both's."""
    first = bill[0]
    return [k for k in ("I", first, "S" if first == "H" else "H", "C") if k in kinds]


def run(session, minutes, get, stop=lambda: False):
    """fetch.py's step: read the files still missing, then the records. get: fetch.py's get_doc() (one request a second).
    Returns the number of files left."""
    if session < FIRST or not os.path.isdir(folder(session)):
        return 0
    now = time.time()
    saved = C.load_gz(texts_path(session), {"v": {}, "size": {}, "bills": {}, "skip": {}})
    ls = listings(session, get)
    if ls is None:
        print(f"{session}-{session + 1} version diffs: no listing; nothing read", flush=True)
        return 0
    when = {b: days(session, b) for b in ls}
    ls = {b: v for b, v in ls.items() if when[b]}
    # The bills' files, for records(): a budget's are left out, so it has no record.
    saved["bills"] = {b: {k: n for k, (n, _, _) in v.items()} for b, v in ls.items()
                      if all(size <= MAX_BYTES for _, _, size in v.values())}
    want = [(n, u, size) for b in sorted(saved["bills"], key=lambda b: when[b]["rank"], reverse=True)
            for n, u, size in ls[b].values()
            if saved["size"].get(n) != size and now - saved["skip"].get(n, 0) > AGAIN]
    read = done = 0
    try:
        for n, u, size in want:
            if time.time() - now > minutes * 60 or stop():
                break
            done += 1
            body = get(u)
            d = T.read(decode(body)) if body else None
            if not d or not d["tokens"]:
                saved["skip"][n] = int(time.time())
                saved["v"].pop(n, None)
                saved["size"].pop(n, None)
                continue
            # (A budget's words aren't kept, only that it was read.)
            saved["v"][n] = C.pack(d if len(d["tokens"]) <= MAX_WORDS else C.doc("", [], []))
            saved["size"][n] = size
            saved["skip"].pop(n, None)
            read += 1
            if read % 100 == 0:
                C.save_gz(texts_path(session), saved)
    finally:
        C.save_gz(texts_path(session), saved)
    left = len(want) - done
    print(f"{session}-{session + 1} version diffs: {len(saved['bills'])} bills that passed a house; {read} versions read now, "
          f"{left} left", flush=True)
    records(session, saved)
    return left


def records(session, saved, only=None):
    need = {}
    for b, files in saved["bills"].items():
        w = days(session, b)
        if not w:
            continue
        vs, ok = [], True
        for k in chain(b, files):
            if k not in w:
                ok = False
                break
            t = saved["v"].get(files[k])
            ok = ok and (t is None or 0 < len(t[2]) <= MAX_WORDS)
            code = "0" if k == "I" else "X" if k == "C" and w.get("conf") else k
            # (The size in the key: a file that changed is compared again.)
            vs.append((code, max(w[k], vs[-1][1] if vs else ""), f"{files[k]}:{saved['size'].get(files[k])}"))
        if ok and len(vs) > 1:
            need[b] = vs
    texts = {f"{n}:{saved['size'].get(n)}": t for n, t in saved["v"].items()}
    return C.work_out(diffs_path(session), need, texts, {}, T.eff, T.about, RULES, only)


def for_page(recs, session):
    return C.for_page(recs, diffs_path(session))


def main():
    args = sys.argv[1:]
    session = int(args[0])
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    if "--recompute" not in args:
        raise SystemExit("states/mi/fetch.py reads the versions (on GitHub, one request a second); here only --recompute "
                         "works the records out again from the saved texts")
    if os.path.exists(diffs_path(session)) and not only:
        os.remove(diffs_path(session))
    records(session, C.load_gz(texts_path(session), {"v": {}, "size": {}, "bills": {}, "skip": {}}), only)


if __name__ == "__main__":
    main()

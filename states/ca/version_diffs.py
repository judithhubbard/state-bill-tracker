#!/usr/bin/env python3
"""What each amendment changed in a California bill (2026-12-03; notes/version-diffs.md, states/ca/NOTES.md): the
bill panel's "What changed since it was introduced", as New York has it (states/ny/version_diffs.py).

Every version of every bill is in the pubinfo zip (BILL_VERSION_TBL_<n>.lob, its XML), so nothing is asked of another
host: fetch.py calls run() for each session from FIRST after the tables, and it reads, by HTTP range from the zip the
tables came from (states/ca/pubinfo.py), each amended bill's introduced and amended versions not read yet (enrolled and
chaptered versions repeat the last amended text), and the other house's floor analysis of the latest version when it
has one (the Senate's "unfinished business" analysis of a Senate bill the Assembly amended, the Assembly's concurrence
analysis of an Assembly bill the Senate amended: a Word file in BILL_ANALYSIS_TBL_<n>.lob; only the paragraphs on the
amendments are kept). They are kept compactly, states/ca/version_diff.py's pack(), in
data/ca/<session>/version_texts.json.gz, so the records can be worked out again without reading the zip when the rules
change (RULES). The records, what the site shows, are in data/ca/version_diffs_<session>.json.gz: per bill number
(AB1209), version_diff.py's record(). Both are in the California job's Actions cache (data/ca), not git.

A first copy (2025-26: 3,428 amended bills, about 12,600 versions and 1,700 analyses, about 190 MB zipped) is read in
batches, in the zip's order, until `until` (fetch.py: VD_UNTIL), the rest on the next runs; after that a day's run
reads only the day's new versions. Records are worked out only for bills whose versions are all in.

Usage: python3 states/ca/version_diffs.py <session> [--recompute] [--only AB1209,SB20]   (works the records out again
from the saved copy; reads nothing)
"""
import gzip, html, io, json, os, re, sys, time, zipfile
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ca import profile as P  # noqa: E402
from states.ca import version_diff as V  # noqa: E402

FIRST = 2025     # the first session with records (the site shows them for the current session)
# Raise when version_diff.py's wording or comparing changes: the next run works every record out again from the saved
# copy (no reading).
RULES = 1
BATCH = 1000     # files read at once (pubinfo.py's Zip.read() joins neighbors into ranges of up to 16 MB)
KINDS = ("AB", "SB")


def folder(session):
    return os.path.join(P.DATA, str(session))


def texts_path(session):
    return os.path.join(folder(session), "version_texts.json.gz")


def diffs_path(session):
    return os.path.join(P.DATA, f"version_diffs_{session}.json.gz")


def load_gz(path, empty):
    try:
        with gzip.open(path, "rt") as f:
            return json.load(f)
    except (OSError, ValueError, EOFError):
        return empty


def save_gz(path, obj):
    with gzip.open(path + ".tmp", "wt", compresslevel=6) as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def rows_of(data):
    for line in data.decode("utf-8", "replace").split("\n"):
        if line.count("\t"):
            yield [None if x == "NULL" else x.strip("`") for x in line.rstrip("\r").split("\t")]


def table(session, name, z=None):
    """A table's rows: from the session's saved tables, or out of zip z (another zip than the tables came from)."""
    if z is not None:
        return list(rows_of(z.read([f"{name}_TBL.dat"])[f"{name}_TBL.dat"]))
    from states.ca.convert import rows
    return list(rows(session, name) or ())


def letter(action, num):
    """A version's short name in the records: "I" as introduced, "A98" amended in the Assembly (the version number),
    "S96" in the Senate."""
    return "I" if action == "Introduced" else ("A" if action == "Amended Assembly" else "S") + str(num)


def needed(session, z=None):
    """({bill number: [(version id, letter, day, .lob file), ...] oldest first}, {bill number: (analysis id, .lob file,
    house that wrote it)}) for the session's regular-session bills with an amended version. z: read the tables out of
    this zip instead of the saved ones (its files are numbered by its own tables)."""
    bills = {r[0]: f"{r[3]}{r[4]}" for r in table(session, "BILL", z)
             if r[2] == "0" and r[3] in KINDS and (r[1] or "").startswith(str(session))}
    vs = defaultdict(list)
    for r in table(session, "BILL_VERSION", z):
        if r[1] in bills and len(r) > 14 and r[14] and r[4] in ("Introduced", "Amended Assembly", "Amended Senate"):
            vs[bills[r[1]]].append((-int(r[2] or 0), r[0], letter(r[4], r[2]), (r[3] or "")[:10], r[14]))
    out = {}
    for p, x in vs.items():
        x.sort()
        if len(x) > 1 and x[0][2] == "I":
            out[p] = [t[1:] for t in x]
    # The other house's floor analysis of the latest version (its "Assembly Amendments" / "Senate Amendments").
    anl = {}
    for r in table(session, "BILL_ANALYSIS", z):
        p = bills.get(r[1])
        if p not in out or len(r) < 11 or not r[10]:
            continue
        last = out[p][-1]
        other = "S" if p.startswith("A") else "A"
        if last[1][0] != other or (r[8] or "")[:10] != last[2]:
            continue   # (not about the latest version, or that version wasn't the other house's)
        if (p.startswith("A") and r[3] in ("CSA1", "CSA2")) or (p.startswith("S") and r[5] == "Sen. Floor Analyses"):
            if p not in anl or (r[7] or "") > anl[p][3]:
                anl[p] = (r[0], r[10], r[2], r[7] or "")
    return out, {p: a[:3] for p, a in anl.items()}


def docx_paras(b):
    """A Word file's paragraphs, as text."""
    x = zipfile.ZipFile(io.BytesIO(b)).read("word/document.xml").decode("utf-8", "replace")
    out = []
    for p in re.findall(r"<w:p[ >].*?</w:p>", x, re.S):
        t = html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p))).strip()
        if t:
            out.append(t)
    return out


def read_files(z, want, saved, until):
    """Read the files in want ([(key, .lob, check, keep)]) out of z in batches until `until`; keep(key, bytes) saves
    one, check(bytes) says whether it is the file expected. Returns how many were read and didn't match."""
    bad = 0
    for i in range(0, len(want), BATCH):
        if until and time.time() > until:
            print(f"  version diffs: {len(want) - i} files left for the next run")
            break
        part = want[i:i + BATCH]
        got = z.read([w[1] for w in part], gap=2 << 20)
        for key, lob, check, keep in part:
            b = got.get(lob)
            if b is None or not check(b):
                bad += 1
                continue
            keep(key, b)
        saved["_dirty"] = True
    return bad


def update(session, z, need, anl, until):
    """Read what's missing of need (versions) and anl (analyses) from z into the saved copy."""
    saved = load_gz(texts_path(session), {"session": session, "v": {}, "a": {}})
    want = []

    def check_version(vid):
        # (A file that isn't this version's: the zip was replaced while it was being read. The file writes the number
        # padded: "20210AB__001698AMD" for 20210AB1698AMD.)
        def ok(b):
            m = re.search(r"<caml:Id>([^<]+)</caml:Id>", b[:4000].decode("utf-8", "replace"))
            return bool(m) and re.sub(r"([A-Z]+)_*0*(?=\d)", r"\1", m.group(1)) == vid
        return ok

    def keep_version(vid, b):
        saved["v"][vid] = V.pack(V.read(b.decode("utf-8", "replace")))

    order = sorted(need, key=lambda p: need[p][-1][2], reverse=True)   # (newest versions first)
    for p in order:
        for vid, _, _, lob in need[p]:
            if vid not in saved["v"]:
                want.append((vid, lob, check_version(vid), keep_version))
    for p in order:
        if p in anl and anl[p][0] not in saved["a"]:
            aid, lob, house = anl[p]
            num = re.sub(r"(\d)", r" \1", p, count=1)   # "SB 955"

            def check(b, num=num):
                try:
                    return any(num in q for q in docx_paras(b)[:12])
                except (zipfile.BadZipFile, KeyError):
                    return False

            def keep(aid, b, p=p, house=house):
                saved["a"][aid] = V.analysis_words(docx_paras(b), "A" if p.startswith("A") else "S") or ""
            want.append((aid, lob, check, keep))
    if not want:
        return saved
    # (In the zip's order: neighbors come in one range read, so a first copy is read about as fast as the zip streams.)
    want.sort(key=lambda w: z.files.get(w[1], (1 << 62,))[0])
    print(f"  version diffs {session}: {len(want)} files to read")
    bad = read_files(z, want, saved, until)
    if bad:
        print(f"  version diffs {session}: {bad} files didn't match (left for the next run)")
    if saved.pop("_dirty", None):
        save_gz(texts_path(session), saved)
    return saved


def records(session, need, anl, saved, recompute=False, only=None):
    """Work out the records of the bills whose versions are all read (all of them when the rules changed)."""
    out = load_gz(diffs_path(session), {"session": session, "rules": RULES, "bills": {}, "of": {}})
    if recompute or out.get("rules") != RULES:
        out = {"session": session, "rules": RULES, "bills": {}, "of": {}}
    changed, done = 0, set()
    for p, vs in need.items():
        if only and p not in only:
            continue
        if not all(v[0] in saved["v"] for v in vs):
            continue
        a = anl.get(p)
        words = saved["a"].get(a[0]) if a else None
        mark = [v[0] for v in vs] + [a[0] if a and a[0] in saved["a"] else ""]
        done.add(p)
        if out["of"].get(p) == mark and p in out["bills"]:
            continue
        try:
            rec = V.record([(lt, day, V.unpack(saved["v"][vid])) for vid, lt, day, _ in vs],
                           (p[0], words, a[2]) if words else None)
        except Exception as e:  # one bad text shouldn't stop the rest
            print(f"  {p}: not worked out ({type(e).__name__}: {e})", file=sys.stderr)
            continue
        out["of"][p] = mark
        if rec:
            out["bills"][p] = rec
        else:
            out["bills"].pop(p, None)
        changed += 1
    for p in list(out["bills"]):
        if p not in need and not only:
            out["bills"].pop(p, None); out["of"].pop(p, None); changed += 1
    # (Every amended bill's versions read and worked out: a finished session's records are then final, run().)
    complete = not only and len(done) == len(need)
    if out.get("complete") != complete:
        out["complete"] = complete
        changed += 1
    if changed:
        save_gz(diffs_path(session), out)
    src, how = defaultdict(int), defaultdict(int)
    for rec in out["bills"].values():
        src[rec["all"].get("src", "?")] += 1
        for s in rec["steps"]:
            how[s.get("how", "?")] += 1
    print(f"  version diffs {session}: {len(out['bills'])} of {len(need)} amended bills with records ({changed} new); "
          f"top list from: {', '.join(f'{k} {v}' for k, v in sorted(src.items()))}; amendments compared by: "
          f"{', '.join(f'{k} {v}' for k, v in sorted(how.items()))}")
    return out


def run(session, until=None, final=False):
    """fetch.py's step for each session from FIRST, after the tables: read what's missing from the zip the tables came
    from (if it hasn't changed since; else the session's own zip, by its own tables), until `until`; then the records.
    final: a session before the current one, whose versions don't change: once its records are complete (every amended
    bill's versions read), nothing is read or worked out again (the build still shows them on its page)."""
    from email.utils import parsedate_to_datetime
    from states.ca.pubinfo import BASE, Zip, head
    if session < FIRST or not os.path.exists(os.path.join(folder(session), "BILL_TBL.dat")):
        return
    if final and load_gz(diffs_path(session), {}).get("complete") and load_gz(diffs_path(session), {}).get("rules") == RULES:
        return
    need, anl = needed(session)
    saved = load_gz(texts_path(session), {"session": session, "v": {}, "a": {}})
    missing = any(v[0] not in saved["v"] for vs in need.values() for v in vs) or \
        any(a[0] not in saved["a"] for a in anl.values())
    if missing and not (until and time.time() > until):
        try:
            src = json.load(open(os.path.join(folder(session), "source.json")))
        except (OSError, ValueError):
            src = None
        h = src and head(src["source"])
        if h and parsedate_to_datetime(h[1]).isoformat() == src["modified"]:
            saved = update(session, Zip(src["source"]), need, anl, until)
        elif src and head(f"{BASE}/pubinfo_{session}.zip"):
            # (The daily zip the tables came from has been replaced, as after a session ends: the session's own zip,
            # whose files are numbered by its own tables.)
            z = Zip(f"{BASE}/pubinfo_{session}.zip")
            zneed, zanl = needed(session, z)
            lob = {v[0]: v[3] for vs in zneed.values() for v in vs}
            alob = {a[0]: a[1] for a in zanl.values()}
            need2 = {p: [(v[0], v[1], v[2], lob.get(v[0])) for v in vs] for p, vs in need.items()}
            anl2 = {p: (a[0], alob.get(a[0]), a[2]) for p, a in anl.items()}
            saved = update(session, z, {p: [v for v in vs if v[3]] for p, vs in need2.items()},
                           {p: a for p, a in anl2.items() if a[1]}, until)
    records(session, need, anl, saved)


def for_page(recs, session):
    """build_data.py's DATA.versionDiffs for the current page, as New York's (states/ny/version_diffs.py's for_page()):
    {record index: {"n": number, "f": the day it was introduced, "p": [[version, day, line, 1 if it rewrote most of the
    bill], ...], "b": the version that rewrote it, "d": the details, which split_payload() moves into the diff pieces}}."""
    from states.ny.version_diffs import slim
    saved = load_gz(diffs_path(session), {"bills": {}})["bills"]
    out = {}
    for i, r in enumerate(recs):
        n = next((n for n in r.get("nums", []) if n in saved), None)
        if not n:
            continue
        rec = saved[n]
        a = rec["all"]
        st = rec["steps"]
        out[str(i)] = {"n": n, "f": a.get("f") or "", "b": a.get("big") or "",
                       "p": [[s["v"], s["d"], s["l"], 1 if s.get("w") else 0] for s in st],
                       # (A bill amended once: "all" is that amendment, and the page reads only its day from "steps".)
                       "d": {"all": slim(a), "steps": [slim(s) for s in st] if len(st) > 1 else [{"v": st[0]["v"], "d": st[0]["d"]}]}}
    return out


def main():
    args = sys.argv[1:]
    session = int(args[0])
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    need, anl = needed(session)
    saved = load_gz(texts_path(session), {"session": session, "v": {}, "a": {}})
    records(session, need, anl, saved, "--recompute" in args, only)


if __name__ == "__main__":
    main()

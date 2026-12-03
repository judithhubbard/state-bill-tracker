#!/usr/bin/env python3
"""What each amendment changed in a Texas bill (2026-12-03; notes/version-diffs.md section 7, states/tx/NOTES.md): the
bill panel's "What changed since it was introduced", as New York's and California's.

Each bill's history XML (data/tx/<code>/billhistory) lists its versions' texts on the FTP site (billtext/docTypes/bill:
Introduced, House Committee Report, Engrossed, Senate Committee Report, Enrolled) and its bill analyses. For every bill
with more than one version, run() reads each version not read yet (states/tx/version_diff.py's read(), kept compactly in
data/tx/<code>/version_texts.json.gz, by file: a version's text doesn't change), and the House committee's analysis of a
committee substitute, whose "Comparison of introduced and substitute" leads the list (kept in the same file). A version
with the same text as the one before (a committee report without amendments) isn't an amendment. The records are in
data/tx/version_diffs_<session>.json.gz (states/version_common.py's work_out()). All of it in the Texas job's Actions
cache (data/tx), not git.

Each version's day comes from the history: the committee's "Reported favorably ..." in its house, "Reported engrossed",
"Reported enrolled" (else the day before's).

A first copy (89R: about 2,600 bills with more than one version, about 8,000 files) is read four files at a time, as
billtext.py reads (about 120 a minute), until `minutes` a run, laws first, then the bills acted on last; the rest on the
next runs. After that a run reads only new versions.

Usage: python3 states/tx/version_diffs.py <year> [--recompute] [--only HB45,SB506] [--max N]
"""
import os, re, sys, time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.tx import profile as P  # noqa: E402
from states.tx import version_diff as T  # noqa: E402
from states.tx.convert import folder, num, iso  # noqa: E402

FIRST = 2025     # the first session with records (the site shows them on the current session's page and the one before)
# Raise when version_diff.py's reading or the shared wording changes: the next run works every record out again from the
# saved texts (no reading).
RULES = 1
CODES = {"Introduced": "I", "House Committee Report": "H", "Engrossed": "E", "Senate Committee Report": "S",
         "Enrolled": "F"}


def texts_path(session):
    return os.path.join(P.DATA, P.code_of(session), "version_texts.json.gz")


def diffs_path(session):
    return os.path.join(P.DATA, f"version_diffs_{session}.json.gz")


REPORTED = re.compile(r"^(?:Reported (?:favorably|unfavorably|adversely|from committee)|Committee report)")


def days(acts):
    """{version code: day} from the actions [(chamber "H"/"S", day, description)]."""
    out = {}
    if acts:
        out["I"] = acts[0][1]
    for ch, day, desc in acts:
        if REPORTED.match(desc):
            out.setdefault("H" if ch == "H" else "S", day)
        elif desc.startswith("Reported engrossed"):
            out.setdefault("E", day)
        elif desc.startswith("Reported enrolled") or desc.startswith("Sent to the Governor"):
            out.setdefault("F", day)
    return out


def needed(session):
    """({bill: [(code, day, file name)] oldest first}, {bill: (analysis file name, url)}, {file name: url}, {bill: rank})
    for the bills with more than one version."""
    need, anl, urls, rank = {}, {}, {}, {}
    d = folder(session)
    if not os.path.isdir(d):
        return need, anl, urls, rank
    for f in os.listdir(d):
        p = num(f)
        if not p or not f.endswith(".xml"):
            continue
        try:
            t = ET.parse(os.path.join(d, f)).getroot()
        except ET.ParseError:
            continue
        vs = []
        b = t.find("billtext/docTypes/bill")
        for v in (b.iter("version") if b is not None else []):
            code = CODES.get((v.findtext("versionDescription") or "").strip())
            u = (v.findtext("FTPHTMLURL") or "").strip()
            if code and u and "/billtext/" in u:
                vs.append((code, u))
        if len(vs) < 2 or vs[0][0] != "I":
            continue
        acts = [((a.findtext("actionNumber") or "?")[:1], iso(a.findtext("date") or ""), (a.findtext("description") or "").strip())
                for a in t.iter("action")]
        acts = [a for a in acts if a[1]]
        dd, out, last = days(acts), [], ""
        for code, u in vs:
            last = dd.get(code) or last
            name = os.path.basename(u).split(".")[0].upper()
            urls[name] = u
            out.append((code, last, name))
        need[p] = out
        a = t.find("billtext/docTypes/analysis")
        for v in (a.iter("version") if a is not None else []):
            if (v.findtext("versionDescription") or "").strip() == "House Committee Report" and v.findtext("FTPHTMLURL"):
                u = v.findtext("FTPHTMLURL").strip()
                anl[p] = ("A" + os.path.basename(u).split(".")[0].upper(), u)
        law = any(re.match(r"Effective|Signed by the Governor|Filed without the Governor", x[2]) for x in acts)
        rank[p] = (1 if law else 0, max((x[1] for x in acts), default=""))
    return need, anl, urls, rank


def substituted(vs, saved):
    """Whether the House committee's version is read and differs from the one before (only then has its analysis a
    comparison: a committee report without amendments has none)."""
    for (_, _, a), (c, _, b) in zip(vs, vs[1:]):
        if c == "H":
            return a in saved["v"] and b in saved["v"] and saved["v"][a][1:3] != saved["v"][b][1:3]
    return False


def run(session, minutes=8, most=None, only=None):
    """fetch.py's step: read the versions and analyses still missing (at most `minutes`), then the records."""
    if session < FIRST:
        return
    need, anl, urls, rank = needed(session)
    if only:
        need = {p: v for p, v in need.items() if p in only}
    saved = C.load_gz(texts_path(session), {"v": {}, "a": {}})
    order = sorted(need, key=lambda p: rank[p], reverse=True)
    want = []
    for p in order:
        want += [(k, urls[k], "v") for _, _, k in need[p] if k not in saved["v"]]
        # (The House committee's analysis once its version is known to differ: the next run, on a first copy.)
        if p in anl and anl[p][0] not in saved["a"] and substituted(need[p], saved):
            want.append((anl[p][0], anl[p][1], "a"))
    if most is not None:
        want = want[:most]
    print(f"  version diffs {session}: {len(need)} bills with more than one version; {len(want)} files to read",
          file=sys.stderr)
    from states.tx.texts import get
    start, done = time.time(), 0
    with ThreadPoolExecutor(4) as pool:
        for i in range(0, len(want), 40):
            if time.time() - start > minutes * 60:
                print(f"  version diffs {session}: {len(want) - i} files left for the next run", file=sys.stderr)
                break
            batch = want[i:i + 40]
            for (key, url, kind), page in zip(batch, pool.map(lambda w: get(w[1]), batch)):
                if not page:
                    continue
                if kind == "v":
                    d = T.read(page)
                    if d["tokens"]:
                        saved["v"][key] = C.pack(d)
                else:
                    saved["a"][key] = T.comparison_part(page)
            done += len(batch)
            if done % 400 == 0:
                C.save_gz(texts_path(session), saved)
    if done:
        C.save_gz(texts_path(session), saved)
    records(session, need, anl, saved, only)


LABEL = "From the House committee's bill analysis, comparing its substitute with the bill before."


def records(session, need, anl, saved, only=None):
    tops = {}
    for p, (k, _) in anl.items():
        words = T.comparison(saved["a"][k]) if saved["a"].get(k) else None
        if words:
            tops[p] = {"H": (words, LABEL)}
    return C.work_out(diffs_path(session), need, saved["v"], tops, T.eff, T.about, RULES, only)


def for_page(recs, session):
    return C.for_page(recs, diffs_path(session))


def main():
    args = sys.argv[1:]
    session = int(args[0])
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    if "--recompute" in args:
        if os.path.exists(diffs_path(session)):
            os.remove(diffs_path(session))
        need, anl, _, _ = needed(session)
        records(session, need, anl, C.load_gz(texts_path(session), {"v": {}, "a": {}}), only)
    else:
        run(session, float(os.environ.get("VD_MINUTES", "8")),
            int(args[args.index("--max") + 1]) if "--max" in args else None, only)


if __name__ == "__main__":
    main()

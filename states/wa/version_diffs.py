#!/usr/bin/env python3
"""What each amendment changed in a Washington bill (2026-12-03; notes/version-diffs.md section 7, states/wa/NOTES.md):
the bill panel's "What changed since it was introduced", as New York's and California's.

The web services list every version of every bill (LegislativeDocumentService GetDocumentsByClass "Bills", six requests
a run: the original "1015", substitutes "1015-S", "1015-S2", engrossed "1015-S.E", as passed by the Legislature
"1015-S.PL"; session laws, ".SL", left out: the same words as passed), each a page at lawfilesext.leg.wa.gov (no
robots.txt). For each bill with more than its original, run() reads each version not read yet (states/wa/
version_diff.py's read(), kept compactly in data/wa/<session>/version_texts.json.gz by name and date), and the bill's
own house's committee reports ("1015 HBR LG 25"; the Senate's "SBR" for a Senate bill), whose "Compared to Original
Bill:" (the Senate's "EFFECT OF CHANGES MADE BY ... (Recommended Substitute):") says what each substitute changed and
leads that substitute's list. The records are in data/wa/version_diffs_<session>.json.gz (states/version_common.py's
work_out()). All of it in the Washington job's Actions cache (data/wa), not git.

Three requests at a time (as fetch.py asks the web services), until `minutes` a run, laws first, then the bills acted
on last. A first copy (2025-26: about 1,000 bills with a substitute or an amended version, about 3,000 versions and
1,500 reports) takes several runs.

Usage: python3 states/wa/version_diffs.py <year> [--recompute] [--only HB1015,SB5001] [--max N]
"""
import os, re, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.wa import profile as P  # noqa: E402
from states.wa import version_diff as W  # noqa: E402

FIRST = 2025     # the first biennium with records
RULES = 1        # raise when the reading or the wording changes: the records are worked out again (no reading)


def texts_path(session):
    return os.path.join(P.DATA, str(session), "version_texts.json.gz")


def diffs_path(session):
    return os.path.join(P.DATA, f"version_diffs_{session}.json.gz")


def key_of(d):
    """A document's bill ("HB1015", "SJR8201"), or None."""
    from states.wa.fetch import BILL_ID
    name = (d.get("Name") or "").split()[0] if d.get("Name") else ""
    num = name.split("-")[0].split(".")[0]
    if not num.isdigit():
        return None
    jr = BILL_ID.match(d.get("BillId") or "")
    if jr and jr.group(1).endswith("JR"):
        return jr.group(1) + jr.group(2)
    if num[0] in "48":
        return None
    return ("HB" if int(num) < 5000 else "SB") + num


def code_of(name):
    """"1015" -> "0" (the original), "1015-S2.E" -> "S2.E", "1015.PL" -> "PL"."""
    rest = re.sub(r"^\d+", "", name).lstrip("-.")
    return rest or "0"


def versions(session):
    """{bill: [(code, day, name, url)] in order} for the bills with more than their original."""
    from states.wa.fetch import call, rows
    bien = P.biennium(session)
    out = {}
    for digit in "124568":
        for d in rows(call("LegislativeDocumentService", "GetDocumentsByClass", biennium=bien, documentClass="Bills",
                           namedLike=digit)):
            name, url = d.get("Name") or "", (d.get("HtmUrl") or "").replace("http://", "https://").replace(" ", "%20")
            k = key_of(d)
            if not k or not url or name.endswith(".SL") or not re.fullmatch(r"\d{4}(?:-S\d?)?(?:\.E\d?)?(?:\.PL)?", name):
                continue
            day = (d.get("HtmCreateDate") or d.get("PdfCreateDate") or "")[:10]
            out.setdefault(k, []).append((code_of(name), day, name, url))
    for k, vs in out.items():
        # (In the order they were made; on one day, the substitute before its engrossed version before "as passed".)
        vs.sort(key=lambda v: (v[0] != "0", v[1], len(v[0]), "PL" in v[0], v[0]))
    return {k: vs for k, vs in out.items() if len(vs) > 1 and vs[0][0] == "0"}


def reports(session, bills):
    """{bill: [(report name, date, url)]}: the committee reports of the bill's own house."""
    from states.wa.texts import listing
    out = {}
    for key, parts, d in listing(session):
        if key not in bills or parts[1] not in ("HBR", "SBR") or parts[2] in ("FBR", "PL"):
            continue
        if parts[1][0] != key[0]:
            continue
        url = (d.get("HtmUrl") or "").replace("http://", "https://").replace(" ", "%20")
        if url:
            out.setdefault(key, []).append((d["Name"], (d.get("HtmLastModifiedDate") or "")[:19], url))
    return out


def rank_of(session):
    """{bill: (1 if a law, last action day)} from the saved bill records, for the order of reading."""
    import json
    out = {}
    folder = os.path.join(P.DATA, str(session), "bills")
    for f in os.listdir(folder) if os.path.isdir(folder) else []:
        try:
            d = json.load(open(os.path.join(folder, f)))
        except (OSError, ValueError):
            continue
        s = json.dumps(d)
        days = re.findall(r'"(?:ActionDate|StatusDate)": "(\d{4}-\d\d-\d\d)', s)
        out[f.split(".")[0]] = (1 if re.search(r"C \d+ L \d\d|Effective date", s) else 0, max(days, default=""))
    return out


def run(session, minutes=8, most=None, only=None):
    """fetch.py's step: list the versions and reports, read those still missing (at most `minutes`), then the records."""
    if session < FIRST:
        return
    from states.wa.texts import get
    vs = versions(session)
    if only:
        vs = {b: v for b, v in vs.items() if b in only}
    reps = reports(session, vs)
    saved = C.load_gz(texts_path(session), {"v": {}, "r": {}})
    rank = rank_of(session)
    order = sorted(vs, key=lambda b: rank.get(b, (0, "")), reverse=True)
    want = []
    for b in order:
        want += [("v", f"{name}|{day}", url) for _, day, name, url in vs[b] if f"{name}|{day}" not in saved["v"]]
        if any(v[0].startswith("S") for v in vs[b]):
            want += [("r", f"{name}|{day}", url) for name, day, url in reps.get(b, []) if f"{name}|{day}" not in saved["r"]]
    if most is not None:
        want = want[:most]
    print(f"  version diffs {session}: {len(vs)} bills with more than one version; {len(want)} files to read",
          file=sys.stderr)
    from concurrent.futures import ThreadPoolExecutor
    start, n = time.time(), 0
    # (Three at a time, as fetch.py asks the web services.)
    with ThreadPoolExecutor(3) as pool:
        for i in range(0, len(want), 30):
            if time.time() - start > minutes * 60:
                print(f"  version diffs {session}: {len(want) - i} files left for the next run", file=sys.stderr)
                break
            batch = want[i:i + 30]
            for (kind, key, url), page in zip(batch, pool.map(lambda w: get(w[2]), batch)):
                if not page:
                    continue
                if kind == "v":
                    d = W.read(page)
                    if d["tokens"]:
                        saved["v"][key] = C.pack(d)
                else:
                    saved["r"][key] = W.report_part(page)
            n += len(batch)
            if n % 300 == 0:
                C.save_gz(texts_path(session), saved)
    if n:
        C.save_gz(texts_path(session), saved)
    if not only:   # (the lists, so --recompute needs no requests)
        saved["list"] = {"vs": vs, "reps": reps}
        C.save_gz(texts_path(session), saved)
    records(session, vs, reps, saved, only)


def label(name):
    return "From the House's bill report." if " HBR " in f" {name} " else "From the Senate's bill report."


def records(session, vs, reps, saved, only=None):
    need = {b: [(c, d, f"{name}|{d}") for c, d, name, _ in v] for b, v in vs.items()}
    tops = {}
    for b, rs in reps.items():
        for name, day, _ in sorted(rs, key=lambda r: r[1]):
            house = "H" if " HBR " in f" {name} " else "S"
            for k, words in W.report_changes(saved["r"].get(f"{name}|{day}") or "", house):
                code = "S" if k == 1 else f"S{k}"
                if any(c == code for c, _, _ in need.get(b, [])):
                    tops.setdefault(b, {})[code] = (words, label(name))
    return C.work_out(diffs_path(session), need, saved["v"], tops, W.eff, W.about, RULES, only)


def for_page(recs, session):
    return C.for_page(recs, diffs_path(session))


def main():
    args = sys.argv[1:]
    session = int(args[0])
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    if "--recompute" in args:
        if "--recompute" in args and os.path.exists(diffs_path(session)):
            os.remove(diffs_path(session))
        saved = C.load_gz(texts_path(session), {"v": {}, "r": {}})
        lists = saved.get("list")
        vs = lists["vs"] if lists else versions(session)
        reps = lists["reps"] if lists else reports(session, vs)
        records(session, vs, reps, saved, only)
    else:
        run(session, float(os.environ.get("VD_MINUTES", "8")),
            int(args[args.index("--max") + 1]) if "--max" in args else None, only)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Light history: older sessions kept as each bill's outcome, for Statistics, Trends and the state comparison (states/
LIGHT.md). For each old session a state's hook (states/<st>/light.py) downloads only what the state's own converter needs,
into a scratch folder; the converter's load_session() decides stages exactly as it does for the current sessions; and
the records, without their actions, votes and texts, go into data/<st>/light_<session>.json.gz. A session already written
is skipped (finished sessions don't change); the scratch folder is deleted.

Usage:
  python3 states/light.py ST [SESSION ...]     download and write the state's light sessions (default: the hook's SESSIONS)
  python3 states/light.py --counts [ST ...]    each light file's counts, to compare with the official totals
  python3 states/light.py --what ST [SESSION ...]   add "What it does" to files already written (the hook's what())
  python3 states/light.py --settle ST [SESSION ...]  settle bills left at the governor's desk (the hook's settle())
  python3 states/light.py --topics ST [SESSION ...]  topics for bills with none, from data already kept (the hook's topics())
  python3 states/light.py --twins ST [SESSION ...]   identical House and Senate bills as one record (the hook's twins())
  python3 states/light.py --overrides ST [SESSION ...]  vetoes overridden later (states/overrides.py), from the source's
                                                    records read again (saved LegiScan zips, else one download a session)
  python3 states/light.py --partof ST [SESSION ...]  bills that became law inside a larger bill (states/part_of.py), from
                                                    the source's history lines read again (saved LegiScan zips, else one
                                                    download a session)
  python3 states/light.py --specials ST [SESSION ...]  special sessions' bills added to files already written, marked and
                                                    numbered as theirs (the hook's specials(); default: its SPECIALS)
"""
import re, gzip, importlib, json, os, shutil, sys, tempfile
from collections import Counter
from datetime import datetime, timezone

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, HERE)
FORMAT = 1
# The converter record's fields a light record keeps (actions, votes, texts, similar-bill text and page-only fields left
# out). Each version keeps its number, sponsor, district and counts, not its history.
KEEP = ("nums", "title", "summary", "stage", "passedS", "passedA", "passedIn", "first", "last", "keyDates", "firstComms",
        "commFate", "comms", "topics", "mainTopic", "narrow", "shell", "xs", "budget", "ballot", "chapter", "local", "places", "cosp",
        "what",
        # (Companions a hook or converter made one record, states/twins.py: the second law and its number, a pair vetoed.)
        "twinLaws", "chapter2", "twinVetoes",
        # (A pair whose copies each passed only their own house, never both by one bill: counted as passed one house,
        # states/twins.py's stalled(), 2026-12-05.)
        "stalledPair",
        # (A bill whose contents became law inside a larger bill, states/part_of.py: [the law's number, its chapter, the
        # law's day YYYYMMDD, the day the bill's own history says so], as build_data.py's part_of() gives full sessions.)
        "partOf")
# ("passes": each version's own passages, "S", "A" or "SA", where a pair was made: states/twins.py's passes().)
VERS_KEEP = ("p", "sponsor", "district", "primes", "cosp", "statusDesc", "passes")
SUMMARY_MAX = 600


def clean(text):
    """A "What it does" text as plain words: tags and line breaks gone."""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(text or ""))).strip()


def restates(what, title):
    """True when a record's `what` is only its title again, give or take a tail: LegiScan's description for Michigan
    ("... Amends sec. 13 of 1976 PA 442 (MCL 15.243).", the title without its "TIE BAR WITH: HB 4011'19"), which a
    staff text may replace (2026-12-01)."""
    norm = lambda t: " ".join(clean(t).lower().split()).rstrip(". ")
    w, t = norm(what), norm(title)
    return bool(w) and bool(t) and (t.startswith(w) or w.startswith(t))


def add_what(recs, whats, beside=False):
    """"What it does" (`what`, cut at 600 characters like the summary) for the records with no summary of their own,
    from {bill number: text} (2026-11-29): California's digests, Connecticut's statements of purpose, New Mexico's fiscal
    impact reports, Georgia's and Ohio's long titles, Maryland's synopses. Kept apart from `summary` because the full
    sessions of these states keep that text in "What it does" too, not in the summary: Trends, which compares summaries
    from session to session, still reads titles alone; the issue pages match it as a summary (build_data.py). A `what`
    that only restates the title (`restates()`) is replaced. Returns how many records got one.

    beside=True (the hook's WHAT_BESIDE; 2026-12-02): the records' summary is the official long title ("AN ACT relating
    to ...": Kentucky, Indiana, Delaware, Nevada), as the full sessions' summary line is, and their "What it does" a
    digest beside it; `what` is added next to the summary, not only where there's none (build_data.py's issue pages
    match the two together)."""
    n = 0
    for r in recs:
        if (r.get("summary") and not beside) or (r.get("what") and not restates(r["what"], r.get("title"))):
            continue
        t = next((clean(whats[x]) for x in r.get("nums") or [] if whats.get(x) and clean(whats[x])), "")
        if beside and t and r.get("summary") and t.rstrip(". ").lower() == clean(r["summary"]).rstrip(". ").lower():
            continue
        if t and t.rstrip(". ").lower() != (r.get("title") or "").strip().rstrip(". ").lower():
            r["what"] = t[:SUMMARY_MAX]
            n += 1
    return n


def rerun_texts(state, session, scratch):
    """{bill number: "What it does"} for a session already written, by downloading it again with the hook's own fetch()
    and running the converter, which writes texts_<session>.json (Kentucky's LRC summaries, Indiana's digests, Delaware's
    synopses, Nevada's Legislative Counsel's Digests: 2026-12-02). These states' files were written before add_what()
    kept that text; the records' outcomes stay as written (only `what` is taken). The same requests, at the same pace, as
    the first light run; None until the download is whole (with LIGHT_KEEP the next run goes on)."""
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    if not H.fetch(session, scratch):
        return None
    real = P.DATA
    P.DATA = scratch
    try:
        for m in [k for k in sys.modules if k == f"states.{state}.convert"]:
            del sys.modules[m]
        importlib.import_module(f"states.{state}.convert").load_session(session)
    finally:
        P.DATA = real
    return texts_file(scratch, session)


def texts_file(data, session):
    """{bill number: "What it does"} from the scratch folder's texts_<session>.json (the shape build_data.py's
    bill_texts() reads), which the hook's download or the converter wrote; {} when there's none."""
    try:
        raw = json.load(open(os.path.join(data, f"texts_{session}.json")))
    except (OSError, ValueError):
        return {}
    return {k: plain_text(v) for k, v in raw.items() if isinstance(v, dict)}


def plain_text(v):
    """A texts_<session>.json entry's words."""
    return v.get("statement") or (v.get("committee") or ["", "", ""])[2] or v.get("fiscal") or ""


def mark_part_of(recs, P, session, data=None):
    """`partOf` on each record whose contents became law inside a larger law of the same session, by states/part_of.py's own
    rules (2026-12-01, the owner: the odds chart's "Became law inside a larger bill" for the older years too): the history
    lines each version carries while the file is written ("Provisions/portions of LB80 amended into LB814", "Incorporated by
    Courts of Justice (HB1912-...)", "INCORPORATED IN"), the profile's PART_OF and part_of_number(), and the statements the
    scratch folder's texts_<session>.json holds. Only find()'s (laws), not into()'s: a finished session's bill that went into
    one that never became law is a bill that stopped. Run after the stages are final (correct(), settle()). Returns how many."""
    from states import part_of as PO
    own = getattr(P, "part_of_number", None)
    full = [{"summary": "", "topics": [], "chapter": None, "last": "", "keyDates": [""] * 7, **r,
             "vers": [{"actions": [], **v} for v in r.get("vers") or []]} for r in recs]
    found = PO.find(full, PO.fixed_for(P, session), own and (lambda t: own(t, session)),
                    PO.statements(data, session) if data else None)
    for r in recs:
        r.pop("partOf", None)
    for i, v in found.items():
        recs[i]["partOf"] = v
    return len(found)


def path_of(data, session):
    return os.path.join(data, f"light_{session}.json.gz")


def fix_day(d, session):
    """A date the source mistyped by a thousand years (Open States' HI HB 186 of 2017: signed "3017-06-30") back in its
    session's years; one still outside them (or in the future) dropped."""
    d = str(d or "")
    m = re.match(r"(\d{4})(-\d\d-\d\d.*)$", d)
    if not m:
        return d
    y = int(m.group(1))
    if session - 1 <= y <= session + 3:
        return d
    if session - 1 <= y - 1000 <= session + 3:
        return f"{y - 1000}{m.group(2)}"
    return "" if y > session + 3 else d


def light_record(r, session=None):
    out = {k: r[k] for k in KEEP if k in r}
    if session:
        for k in ("first", "last"):
            if out.get(k):
                out[k] = fix_day(out[k], session) or out[k][:0]
        if out.get("keyDates"):
            out["keyDates"] = [";".join(x for x in (fix_day(p, session) for p in str(kd or "").split(";")) if x)
                               for kd in out["keyDates"]]
    for k in ("summary", "what"):
        if out.get(k):
            out[k] = out[k][:SUMMARY_MAX]
    out["firstComms"] = [list(x) for x in (out.get("firstComms") or [])]
    # (A special session's bill keeps its own page's address, "" where it has none: the profile's billUrl() knows only the
    # regular session's numbers. add_specials().)
    keep = VERS_KEEP + (("link",) if r.get("xs") else ())
    out["vers"] = [{k: v.get(k) for k in keep if k in v} for v in r.get("vers") or []]
    return out


def coverage(recs):
    """Which fields the source filled in for some bill (the header's "has"), so a reader knows what's missing."""
    has = {
        "summary": any(r.get("summary") for r in recs),
        "what": any(r.get("what") for r in recs),
        "keyDates": any(any(r.get("keyDates") or []) for r in recs),
        "firstComms": any(r.get("firstComms") for r in recs),
        "sponsor": any(v.get("sponsor") for r in recs for v in r.get("vers") or []),
        "topics": any(r.get("topics") for r in recs),
        "chapter": any(r.get("chapter") for r in recs),
    }
    return sorted(k for k, v in has.items() if v), sorted(k for k, v in has.items() if not v)


def counts(recs):
    """(The regular session's: a special session's bills are counted apart, as the statistics leave them out.)"""
    extra = [r for r in recs if r.get("xs")]
    recs = [r for r in recs if not r.get("xs")]
    st = [r.get("stage") for r in recs]
    return {"bills": len(recs), "passedOne": sum(1 for r in recs if bool(r.get("passedS")) != bool(r.get("passedA"))),
            "passedBoth": sum(1 for r in recs if r.get("passedS") and r.get("passedA")),
            "laws": st.count(5), "vetoed": st.count(6), "withChapter": sum(1 for r in recs if r.get("chapter")),
            **({"special": len(extra), "specialLaws": sum(1 for r in extra if r.get("stage") == 5)} if extra else {})}


def unmapped(recs, P):
    """First committees a state maps to topics by name (P.COMMITTEE_TOPICS) that its table doesn't name: committees
    renamed since, whose bills then lose that topic (topics from title words still apply)."""
    table = getattr(P, "COMMITTEE_TOPICS", None)
    if not table:
        return []
    return sorted({c for r in recs for _, c, *_ in (r.get("firstComms") or []) if c and c not in table})


def write(state, session, recs, parties, source, data, P=None):
    has, lacks = coverage(recs)
    names = {v.get("sponsor") for r in recs for v in r.get("vers") or [] if v.get("sponsor")}
    body = {"format": FORMAT, "state": state, "session": session, "source": source,
            "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "has": has, "lacks": lacks,
            # The converter's parties ({(house, name): "D"/"R"}) as [house, name, party] rows, for the sponsors named here.
            "counts": counts(recs), "parties": sorted(([k[0], k[1], p] for k, p in (parties or {}).items()
                                                       if isinstance(k, tuple) and len(k) == 2 and k[1] in names),
                                                      key=lambda x: [str(y or "") for y in x]),  # (a house or name may be None)
            "noTopic": sum(1 for r in recs if not r.get("topics")), "unmappedCommittees": unmapped(recs, P) if P else [],
            "bills": [light_record(r, session) for r in recs]}
    tmp = path_of(data, session) + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
    os.replace(tmp, path_of(data, session))
    return body


def read(data, session):
    """A light file's contents, or None."""
    try:
        with gzip.open(path_of(data, session), "rt", encoding="utf-8") as f:
            body = json.load(f)
    except (OSError, ValueError):
        return None
    # (Names written suffix first, Congress's older "Jr. Donald S. Beyer", put right: states/names.py.)
    from states import names
    return names.fix_light(body)


def sessions_on_disk(data):
    import glob, re
    return sorted(int(m.group(1)) for p in glob.glob(os.path.join(data, "light_*.json.gz"))
                  if (m := re.search(r"light_(\d{4})\.json\.gz$", p)))


def run(state, wanted=None):
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    real = P.DATA
    os.makedirs(real, exist_ok=True)
    wrote = []
    for session in wanted or H.SESSIONS:
        if os.path.exists(path_of(real, session)):
            print(f"{state} {session}: already written", flush=True)
            continue
        # LIGHT_KEEP (the workflow's cached folder): a session too slow for one run (Wisconsin's 2015-16 from GitHub's
        # machines, about 16 seconds a bill) keeps what it downloaded, and the next run's fetch reads only what's missing.
        keep = os.environ.get("LIGHT_KEEP")
        scratch = os.path.join(keep, f"{state}-{session}") if keep else tempfile.mkdtemp(prefix=f"light-{state}-{session}-")
        os.makedirs(scratch, exist_ok=True)
        written = False
        try:
            if not H.fetch(session, scratch):
                print(f"{state} {session}: not downloaded; nothing written"
                      + (" (what was downloaded is kept for the next run)" if keep else ""), flush=True)
                continue
            P.DATA = scratch
            # (A hook whose source isn't the converter's: Open States' bulk files, states/openstates_records.py; LegiScan's
            # datasets, states/legiscan_records.py. None: this session is the converter's after all, as Arizona's 2017-22.)
            got = H.records(session, scratch, P) if hasattr(H, "records") else None
            if got is not None:
                recs, parties = got
            else:
                # (Each session has its own scratch folder: the converter, and the shared readers that keep what they've
                # read, start fresh, or the second session finds only the first's folders: Maine's KeyError 2017, 2026-11-28.)
                for m in [k for k in sys.modules if k in (f"states.{state}.convert", "states.legiscan_convert")]:
                    del sys.modules[m]
                C = importlib.import_module(f"states.{state}.convert")
                recs = C.load_session(session)[0]
                parties = C.parties(session, recs) if hasattr(C, "parties") else {}
            # "What it does" for records with no summary: the hook's own (H.what(): Maryland's synopses), else the
            # texts_<session>.json the download or the converter wrote (H.texts() first, where the state writes it apart:
            # Ohio's long titles).
            if hasattr(H, "texts"):
                H.texts(session, scratch)
            whats = H.what(session, scratch) if hasattr(H, "what") else texts_file(scratch, session)
            if whats is None:
                # (A hook whose own downloads aren't finished: Wisconsin's analyses, one request a bill. Nothing written;
                # with LIGHT_KEEP the next run reads only what's missing.)
                print(f"{state} {session}: \"What it does\" not all downloaded; nothing written", flush=True)
                continue
            add_what(recs, whats, getattr(H, "WHAT_BESIDE", False))
            if hasattr(H, "correct"):
                # (Outcomes the source got wrong, settled by an official source the hook keeps: Maine's bill pages,
                # states/me/light_fix.py.)
                H.correct(session, recs)
            if hasattr(H, "settle"):
                # (Bills the source left at the governor's desk, settled from the state's own record and kept in
                # states/<st>/light_outcomes_<session>.json: states/light_settle.py.)
                H.settle(session, recs, scratch)
            # (Bills that became law inside a larger bill, from the history lines still at hand: mark_part_of().)
            n_part = mark_part_of(recs, P, session, scratch)
            if n_part:
                print(f"{state} {session}: {n_part} bills became law inside a larger bill", flush=True)
            # (A session read again keeps the special sessions' bills --specials added: the workflow's redo sets the old
            # file aside as .old.)
            if not any(r.get("xs") for r in recs):
                try:
                    with gzip.open(path_of(real, session) + ".old", "rt", encoding="utf-8") as f:
                        recs = list(recs) + [r for r in json.load(f)["bills"] if r.get("xs") and "X" in r["nums"][0]]
                except (OSError, ValueError, KeyError):
                    pass
            # (A hook with more than one source names each session's: LegiScan's 2015-16, Open States' later years.)
            body = write(state, session, recs, parties, H.source(session) if hasattr(H, "source") else H.SOURCE, real, P)
            print(f"{state} {session}: {body['counts']}; lacks {body['lacks'] or 'nothing'}; no topic {body['noTopic']}"
                  + (f"; committees with no topic mapping: {body['unmappedCommittees']}" if body["unmappedCommittees"] else ""), flush=True)
            wrote.append(session)
            written = True
        finally:
            P.DATA = real
            if written or not keep:
                shutil.rmtree(scratch, ignore_errors=True)
    return wrote


def add_whats(state, wanted=None):
    """--what: "What it does" added to light files already written, from the hook's what(session, scratch) (one file a
    session: Maryland's legislation.json), without downloading or converting the session again; outcomes unchanged."""
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    if not hasattr(H, "what"):
        sys.exit(f"{state}: its hook has no what()")
    for session in wanted or sessions_on_disk(P.DATA):
        body = read(P.DATA, session)
        if not body:
            print(f"{state} {session}: no light file", flush=True)
            continue
        # (With LIGHT_KEEP, as in the workflow, a hook that reads one page a bill keeps what it read for the next run when
        # it returns None: not finished.)
        keep = os.environ.get("LIGHT_KEEP")
        scratch = os.path.join(keep, f"{state}-{session}-what") if keep else tempfile.mkdtemp(prefix=f"light-what-{state}-{session}-")
        os.makedirs(scratch, exist_ok=True)
        whats = None
        try:
            whats = H.what(session, scratch)
        finally:
            if whats is not None or not keep:
                shutil.rmtree(scratch, ignore_errors=True)
        if whats is None:
            print(f"{state} {session}: not all downloaded; nothing added"
                  + (" (what was downloaded is kept for the next run)" if keep else ""), flush=True)
            continue
        if not whats:
            print(f"{state} {session}: nothing to add", flush=True)
            continue
        n = add_what(body["bills"], whats, getattr(H, "WHAT_BESIDE", False))
        body["has"], body["lacks"] = coverage(body["bills"])
        body["whatAdded"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        tmp = path_of(P.DATA, session) + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
        os.replace(tmp, path_of(P.DATA, session))
        print(f"{state} {session}: {n} of {len(body['bills'])} bills now have \"What it does\"", flush=True)


def settle(state, wanted=None):
    """--settle: bills a light file already written leaves at the governor's desk take the outcome the state's own record
    gives (the hook's settle(), states/light_settle.py), without downloading the session again; the counts are redone."""
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    if not hasattr(H, "settle"):
        sys.exit(f"{state}: its hook has no settle()")
    for session in wanted or sessions_on_disk(P.DATA):
        body = read(P.DATA, session)
        if not body or not body.get("bills"):
            print(f"{state} {session}: no light file", flush=True)
            continue
        before = json.dumps(body["bills"], sort_keys=True)
        scratch = tempfile.mkdtemp(prefix=f"light-settle-{state}-{session}-")
        try:
            H.settle(session, body["bills"], scratch)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        if json.dumps(body["bills"], sort_keys=True) == before:
            print(f"{state} {session}: unchanged", flush=True)
            continue
        body["counts"] = counts(body["bills"])
        body["has"], body["lacks"] = coverage(body["bills"])
        body["settled"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        tmp = path_of(P.DATA, session) + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
        os.replace(tmp, path_of(P.DATA, session))
        print(f"{state} {session}: {body['counts']}", flush=True)


def pair_twins(state, wanted=None):
    """--twins: identical House and Senate bills made one record (states/twins.py) in light files already written, by the
    hook's twins(session, recs) on what the file keeps, without any download; the counts are redone (2026-12-01:
    Mississippi's 2015-22, written before its converter paired bills). A redo of the session through the converter pairs
    them by its own rule instead."""
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    if not hasattr(H, "twins"):
        sys.exit(f"{state}: its hook has no twins()")
    for session in wanted or sessions_on_disk(P.DATA):
        body = read(P.DATA, session)
        if not body or not body.get("bills"):
            print(f"{state} {session}: no light file", flush=True)
            continue
        if any(len(r.get("nums") or []) > 1 and "twinLaws" in r for r in body["bills"]):
            print(f"{state} {session}: already paired", flush=True)
            continue
        # (The converter's record shape where merge_twins() reads it.)
        recs = [dict(r, keyDates=(list(r.get("keyDates") or []) + [""] * 7)[:7], topics=r.get("topics") or [],
                     vers=r.get("vers") or [], chapter=r.get("chapter"), first=r.get("first") or "", last=r.get("last") or "")
                for r in body["bills"] if not r.get("xs")]
        extra = [r for r in body["bills"] if r.get("xs")]  # (special sessions' bills are no regular bill's twin)
        # (A hook that reads its source's companion field, one request a bill (Washington's, 2026-12-05), takes a scratch
        # folder: under LIGHT_KEEP in the workflow, so a stopped run resumes; None when not finished, the file unchanged.)
        import inspect
        if "scratch" in inspect.signature(H.twins).parameters:
            keep = os.environ.get("LIGHT_KEEP")
            scratch = os.path.join(keep, f"{state}-{session}-twins") if keep else tempfile.mkdtemp(prefix=f"light-twins-{state}-{session}-")
            try:
                paired = H.twins(session, recs, scratch=scratch)
            finally:
                if not keep:
                    shutil.rmtree(scratch, ignore_errors=True)
            if paired is None:
                print(f"{state} {session}: the companions couldn't all be read; unchanged (the next run goes on)", flush=True)
                continue
        else:
            paired = H.twins(session, recs)
        n = len(recs) - len(paired)
        if not n:
            print(f"{state} {session}: no pairs", flush=True)
            continue
        body["bills"] = [light_record(r, session) for r in paired + extra]
        body["counts"] = counts(body["bills"])
        body["has"], body["lacks"] = coverage(body["bills"])
        body["twinsAdded"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        tmp = path_of(P.DATA, session) + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
        os.replace(tmp, path_of(P.DATA, session))
        twin = sum(r.get("twinLaws") or 0 for r in body["bills"])
        print(f"{state} {session}: {n} pairs as one record ({twin} both laws); {body['counts']}", flush=True)


def source_records(state, session, scratch, H, P):
    """The session's records as its writer makes them, from its source read again into `scratch`: a hook's LEGISCAN
    sessions from their saved zips (legiscan_light.unpack_saved(): no query at all); the converter's LegiScan states
    (Maine, Tennessee, Rhode Island, Oklahoma, Vermont, the District) only on GitHub, where their fetch() reads the kept
    zips (from the owner's computer it would ask LegiScan's dataset list: 2026-12-03); else the hook's own fetch() (an
    Open States bulk file is one download a session; a converter's source as the first time). None when the source isn't
    at hand."""
    from states import legiscan_light as LL, legiscan_records as LR
    src = H.source(session) if hasattr(H, "source") else getattr(H, "SOURCE", "")
    if session in getattr(H, "LEGISCAN", ()):
        years = [session, session + 1] if state in LR.BOTH_YEARS else [session]
        if not LL.unpack_saved(state, years, scratch):
            print(f"{state} {session}: LegiScan's dataset isn't saved here (~/.cache/statebilltracker or $LIGHT_KEEP)", flush=True)
            return None
        return LR.records(state, session, scratch, P)[0]
    if "legiscan" in (src or "").lower() and not os.environ.get("GITHUB_ACTIONS"):
        # (The converter's LegiScan states: their fetch() reads the zips GitHub keeps, and asks LegiScan's dataset list
        # first; never from the owner's computer: light-history.yml.)
        print(f"{state} {session}: LegiScan's datasets are read on GitHub only (light-history.yml)", flush=True)
        return None
    if not H.fetch(session, scratch):
        return None
    real = P.DATA
    P.DATA = scratch
    try:
        got = H.records(session, scratch, P) if hasattr(H, "records") else None
        if got is not None:
            return got[0]
        for m in [k for k in sys.modules if k in (f"states.{state}.convert", "states.legiscan_convert")]:
            del sys.modules[m]
        return importlib.import_module(f"states.{state}.convert").load_session(session)[0]
    finally:
        P.DATA = real


def overrides_path(state):
    return os.path.join(HERE, "states", state, "light_overrides.json")


def checked_overrides(state):
    """{session (str): {"checked", "vetoes", "laws"}} from states/<st>/light_overrides.json, or {}."""
    try:
        return json.load(open(overrides_path(state)))
    except (OSError, ValueError):
        return {}


def mark_overrides(state, session, what):
    got = checked_overrides(state)
    got[str(session)] = what
    tmp = overrides_path(state) + ".tmp"
    with open(tmp, "w") as f:
        json.dump(dict(sorted(got.items())), f, indent=1)
        f.write("\n")
    os.replace(tmp, overrides_path(state))


def overrides(state, wanted=None):
    """--overrides: vetoes overridden later (docs/data-traps.md, 2026-12-03). A light file already written has its source
    read again (source_records(): saved LegiScan zips, else one download a session), and each vetoed record that the
    source's records, as written now, make a law (states/overrides.py: both houses overrode the last veto, which
    LegiScan's progress events and Open States' classifications missed: Kansas's SB 117 of 2015, Hawaii's SB 2077 of 2016)
    takes the law's stage, day and chapter; nothing else changes (a file is written again only when a veto became a law).
    What was checked goes in states/<st>/light_overrides.json ({session: {"checked", "vetoes", "laws"}}), which
    test/data_check.py reads."""
    from stages import STAGE_LABEL
    from states import overrides as OV
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    for session in wanted or sessions_on_disk(P.DATA):
        body = read(P.DATA, session)
        if not body or not body.get("bills"):
            print(f"{state} {session}: no light file", flush=True)
            continue
        vetoed = [r for r in body["bills"] if r.get("stage") == 6]
        scratch = tempfile.mkdtemp(prefix=f"light-overrides-{state}-{session}-")
        try:
            fresh = source_records(state, session, scratch, H, P) if vetoed else []
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        if fresh is None:
            print(f"{state} {session}: its source isn't at hand; nothing checked", flush=True)
            continue
        by = {}
        for x in fresh:
            for n in x.get("nums") or []:
                by.setdefault(n, x)
        laws = []
        for r in vetoed:
            x = next((by[n] for n in r["nums"] if n in by), None)
            if x is None or x.get("stage") != 5:
                continue
            # (Only a law by an override, or a signing or Act after the veto, in its history: a hook's own corrections
            # (Maine's bill pages, settle()'s official records) can make a record vetoed that the source's records call a
            # law, and those stand.)
            acts = sorted(([str(a[0] or ""), str(a[1] or "")] for v in x.get("vers") or [] for a in v.get("actions") or []),
                          key=lambda a: a[0])
            last = max((i for i, (d, t) in enumerate(acts) if OV.whole_veto(t)), default=None)
            if last is None or not (any(OV.override_line(t) for d, t in acts[last + 1:]) or OV.after_veto(acts)):
                continue
            kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
            xk = (list(x.get("keyDates") or []) + [""] * 7)[:7]
            kd[5], kd[6] = xk[5] or kd[5], ""
            r["stage"], r["passedS"], r["passedA"], r["passedIn"] = 5, True, True, None
            r["keyDates"] = kd
            r["chapter"] = x.get("chapter") or r.get("chapter")
            if xk[5] and (r.get("last") or "") < xk[5]:
                r["last"] = xk[5]
            for v in r.get("vers") or []:
                v["statusDesc"] = STAGE_LABEL[5]
            laws.append(r["nums"][0])
        mark_overrides(state, session, {"checked": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                        "vetoes": len(vetoed), "laws": laws})
        if laws:
            body["counts"] = counts(body["bills"])
            body["has"], body["lacks"] = coverage(body["bills"])
            tmp = path_of(P.DATA, session) + ".tmp"
            with gzip.open(tmp, "wt", encoding="utf-8") as f:
                json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
            os.replace(tmp, path_of(P.DATA, session))
        print(f"{state} {session}: {len(vetoed)} vetoes checked; overridden, now laws: {laws or 'none'}; {body['counts']}",
              flush=True)


def histories(state, session, scratch, H, P):
    """{bill number: [[day, text], ...]} for a light session already written, from its source read again into `scratch`
    (source_records()). None when the source isn't at hand."""
    recs = source_records(state, session, scratch, H, P)
    if recs is None:
        return None
    out = {}
    for r in recs:
        acts = [list(a[:2]) for v in r.get("vers") or [] for a in v.get("actions") or []]
        for n in r.get("nums") or []:
            out.setdefault(n, acts)
    return out


def part_of(state, wanted=None):
    """--partof: `partOf` (mark_part_of()) on light files already written, from the source's history lines read again
    (histories()); stages and everything else unchanged."""
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    for session in wanted or sessions_on_disk(P.DATA):
        body = read(P.DATA, session)
        if not body or not body.get("bills"):
            print(f"{state} {session}: no light file", flush=True)
            continue
        scratch = tempfile.mkdtemp(prefix=f"light-partof-{state}-{session}-")
        try:
            hist = histories(state, session, scratch, H, P)
            if hist is None:
                print(f"{state} {session}: its source isn't at hand; nothing marked", flush=True)
                continue
            missing = sum(1 for r in body["bills"] if not any(n in hist for n in r["nums"]))
            recs = [{**r, "vers": [{**(r.get("vers") or [{}])[0],
                                    "actions": next((hist[n] for n in r["nums"] if n in hist), [])}]
                     + (r.get("vers") or [])[1:]} for r in body["bills"]]
            n = mark_part_of(recs, P, session, scratch)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        before = [r.get("partOf") for r in body["bills"]]
        for r, x in zip(body["bills"], recs):
            r.pop("partOf", None)
            if x.get("partOf"):
                r["partOf"] = x["partOf"]
        laws = Counter(r["partOf"][0] for r in body["bills"] if r.get("partOf"))
        print(f"{state} {session}: {n} of {len(body['bills'])} bills became law inside a larger bill, in {len(laws)} laws"
              + (f" (most: {', '.join(f'{k} {v}' for k, v in laws.most_common(4))})" if laws else "")
              + (f"; {missing} records not in the source read again" if missing else ""), flush=True)
        if before == [r.get("partOf") for r in body["bills"]]:
            print(f"{state} {session}: unchanged", flush=True)
            continue
        body["partOfAdded"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        tmp = path_of(P.DATA, session) + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
        os.replace(tmp, path_of(P.DATA, session))


def special_texts(C, sp):
    """{bill's plain number: "What it does"} of a special session just read by the converter C, as it keeps them for its
    load_session() (the module's _TEXTS, Wisconsin's TEXTS, or states/special_texts.py's)."""
    from states import special_texts as ST
    raw = ST._TEXTS.pop(sp, None)
    if raw is None:
        raw = (getattr(C, "_TEXTS", None) or getattr(C, "_WHATS", None) or getattr(C, "_SPECIAL_TEXTS", None) or {}).get(sp)
    if raw is None and isinstance(getattr(C, "TEXTS", None), dict):
        raw = dict(C.TEXTS.get(int(sp)) or []).get(sp.k)
    if raw is None:  # (a converter that doesn't know special sessions writes its file: Wyoming's)
        raw = texts_file(C.P.DATA, int(sp))
    return {k: t if isinstance(t, str) else plain_text(t) for k, t in (raw or {}).items()}


def add_specials(state, wanted=None):
    """--specials: the special sessions' bills of light sessions already written (2026-12-10, the owner; docs/features.md,
    "Special sessions"), read with the state's own converter as a full session's are (states/special.py): marked "xs",
    numbered as theirs ("HBXA1" beside the regular HB 1, so no reader's number -> record map mixes them up) and left out
    of the statistics. The regular session's records stay as they are. The hook's specials(session, scratch) downloads
    them into the scratch folder and returns [SP.Special, ...], or None when it isn't finished (with LIGHT_KEEP the next
    run goes on). A two-year session's file takes both years'. A second run replaces what the first added."""
    from states import special as SP
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    if not hasattr(H, "specials") and not hasattr(H, "special_records"):
        sys.exit(f"{state}: its hook has no specials()")
    for session in wanted or H.SPECIALS:
        body = read(P.DATA, session)
        if not body:
            print(f"{state} {session}: no light file", flush=True)
            continue
        keep = os.environ.get("LIGHT_KEEP")
        scratch = os.path.join(keep, f"{state}-{session}-specials") if keep else tempfile.mkdtemp(prefix=f"light-specials-{state}-{session}-")
        os.makedirs(scratch, exist_ok=True)
        done, real = False, P.DATA
        try:
            P.DATA = scratch
            for m in [k for k in sys.modules if k == f"states.{state}.convert"]:
                del sys.modules[m]
            # (A hook whose records aren't the converter's special session by session, special_records(): (records marked
            # and renumbered, parties, [the sessions' codes]), or None.)
            own = H.special_records(session, scratch, P) if hasattr(H, "special_records") else None
            sps = [] if own else None if hasattr(H, "special_records") else H.specials(session, scratch)
            if not sps and not own:
                print(f"{state} {session}: special sessions " + ("not all downloaded; nothing added" if sps is None else "none found"), flush=True)
                continue
            C = importlib.import_module(f"states.{state}.convert")
            added, parties, seen = [], {}, []
            if own:
                parties = own[1]
                for r in own[0]:
                    for v in r.get("vers") or []:
                        v["link"] = v.get("link") or ""
                added = [light_record(r, session) for r in own[0]]
                seen.append(f"{', '.join(own[2])}: {len(added)} bills, {sum(1 for r in added if r['stage'] == 5)} laws, "
                            f"{sum(1 for r in added if r['stage'] == 6)} vetoed")
            for sp in sps:
                recs = (getattr(C, "_load_session", None) or C.load_session)(sp)[0]
                add_what(recs, special_texts(C, sp), getattr(H, "WHAT_BESIDE", False))
                if hasattr(H, "correct_special"):
                    # (Outcomes the pages leave out, from a second official source.)
                    H.correct_special(sp, recs)
                SP.mark(recs, sp.k)
                for r in recs:
                    for v in r.get("vers") or []:
                        v["link"] = v.get("link") or ""
                parties.update(getattr(C, "_PARTIES", {}).get(sp) or {})
                added += [light_record(r, session) for r in recs]
                seen.append(f"{sp.code}: {len(recs)} bills, {sum(1 for r in recs if r['stage'] == 5)} laws, "
                            f"{sum(1 for r in recs if r['stage'] == 6)} vetoed")
            done = True
        finally:
            P.DATA = real
            if (done or not keep) and not os.environ.get("SPECIALS_KEEP"):
                shutil.rmtree(scratch, ignore_errors=True)
        numbers = [n for r in added for n in r["nums"]]
        if len(numbers) != len(set(numbers)):
            sys.exit(f"{state} {session}: two special-session records with one number")
        places = {sp.k for sp in sps} | {r["xs"] for r in added}
        body["bills"] = [r for r in body["bills"] if r.get("xs") not in places] + added
        names = {v.get("sponsor") for r in added for v in r.get("vers") or []}
        have = {(h, n) for h, n, _ in body.get("parties") or []}
        body["parties"] = sorted((body.get("parties") or []) + [[k[0], k[1], p] for k, p in parties.items() if isinstance(k, tuple)
                                 and len(k) == 2 and k[1] in names and k not in have], key=lambda x: [str(y or "") for y in x])
        body["counts"] = counts(body["bills"])
        body["specials"] = {"read": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "sessions": seen,
                            "source": getattr(H, "SPECIALS_SOURCE", None) or H.SOURCE}
        tmp = path_of(P.DATA, session) + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
        os.replace(tmp, path_of(P.DATA, session))
        print(f"{state} {session}: special sessions' bills added: {'; '.join(seen)}", flush=True)


def add_topics(state, wanted=None):
    """--topics: topics for bills a light file already written gives none, from the hook's topics(session, recs, scratch)
    (Arizona's 2015-16: committee codes in LegiScan's histories, read from the kept dataset zips), without any download;
    outcomes unchanged."""
    H = importlib.import_module(f"states.{state}.light")
    P = importlib.import_module(f"states.{state}.profile")
    if not hasattr(H, "topics"):
        sys.exit(f"{state}: its hook has no topics()")
    for session in wanted or sessions_on_disk(P.DATA):
        body = read(P.DATA, session)
        if not body or not body.get("bills"):
            print(f"{state} {session}: no light file", flush=True)
            continue
        scratch = tempfile.mkdtemp(prefix=f"light-topics-{state}-{session}-")
        try:
            n = H.topics(session, body["bills"], scratch)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
        if not n:
            print(f"{state} {session}: " + ("its source isn't kept here" if n is None else "nothing to add"), flush=True)
            continue
        before = body["noTopic"]
        body["noTopic"] = sum(1 for r in body["bills"] if not r.get("topics"))
        body["has"], body["lacks"] = coverage(body["bills"])
        body["topicsAdded"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        tmp = path_of(P.DATA, session) + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8") as f:
            json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
        os.replace(tmp, path_of(P.DATA, session))
        print(f"{state} {session}: {n} bills given a topic; no topic {before} -> {body['noTopic']}", flush=True)


def show_counts(states):
    for state in states:
        P = importlib.import_module(f"states.{state}.profile")
        for s in sessions_on_disk(P.DATA):
            b = read(P.DATA, s)
            if b:
                print(f"{state} {s}: {b['counts']}; lacks {b['lacks'] or 'nothing'}; source {b['source']}; fetched {b['fetched']}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--counts":
        show_counts(args[1:] or ["mt", "wy", "nd", "or"])
    elif args and args[0] == "--settle":
        settle(args[1], [int(a) for a in args[2:]] or None)
    elif args and args[0] == "--twins":
        pair_twins(args[1], [int(a) for a in args[2:]] or None)
    elif args and args[0] == "--overrides":
        overrides(args[1], [int(a) for a in args[2:]] or None)
    elif args and args[0] == "--partof":
        part_of(args[1], [int(a) for a in args[2:]] or None)
    elif args and args[0] == "--topics":
        add_topics(args[1], [int(a) for a in args[2:]] or None)
    elif args and args[0] == "--specials":
        add_specials(args[1], [int(a) for a in args[2:]] or None)
    elif args and args[0] == "--what":
        add_whats(args[1], [int(a) for a in args[2:]] or None)
    elif args:
        run(args[0], [int(a) for a in args[1:]] or None)
    else:
        sys.exit(__doc__)

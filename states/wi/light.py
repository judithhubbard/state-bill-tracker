"""Wisconsin's light history (states/light.py, states/LIGHT.md): the two-year sessions before the shared window (2015-16
to 2021-22), from docs.legis.wisconsin.gov (robots.txt bars only /feed/, /search, /frame/ and the like) with fetch.py's
own session() and members_and_committees(): the Assembly and Senate bill lists (and the joint resolutions proposing
constitutional amendments), each bill's history page, then the members (with party) and committees; then (`what()`,
2026-11-29) each bill's Legislative Reference Bureau analysis, cut at 600 characters as the light records' `what`. The roll calls member by member, the committee records and the veto messages are left out: the
history lines carry each floor vote's tally ("Ayes 53, Noes 45") and the acts. The 2015 session's pages have today's
shape (checked 2026-11-24: the Assembly's bill list, 1,026 bills, and AB 21's history)."""
import gzip, json, os, sys, time
from states import window as W

SOURCE = "docs.legis.wisconsin.gov (Wisconsin Legislature: bill histories, LRB analyses, members)"
# 2015, 2017, 2019, 2021: each session by its first year, up to the window's first.
SESSIONS = list(range(2015, W.first_session(), 2))
# (The LRB analysis, /related/proposals/, is left out of fetch() since 2026-11-25: from GitHub's machines each page took
# about 8 seconds, so a session with both needed more than a run's 340 minutes. what() reads them after the histories,
# each saved as it's read, so a session resumes across runs.)
SKIP = ("/related/votes/", "/related/records/", "/vetomessages/", "/related/proposals/")
# Analyses that fail every time (not 404s) a session may go without, rather than never be written.
MAY_FAIL = 0.01


def _fetch_module(session):
    saved = sys.argv
    sys.argv = [saved[0], str(session)]  # (fetch.py reads its first year from the command line when loaded)
    try:
        from states.wi import fetch as F
    finally:
        sys.argv = saved
    return F


def fetch(session, data):
    F = _fetch_module(session)
    F.DATA = data
    real = F.get
    # (No roll calls, committee records or veto messages in a light file: their pages aren't asked for.)
    F.get = lambda path, *a, **k: None if any(s in path for s in SKIP) else real(path, *a, **k)
    try:
        F.session(session)
    finally:
        F.get = real
    missing = sorted(m for m in F.INCOMPLETE if m.startswith(f"{session}:"))
    if missing:
        print(f"wi {session}: not downloaded: {' '.join(missing)}", flush=True)
    return not missing


def numbers(session, data):
    """The session's bill numbers: the downloaded list (a full run), else the light file already written (--what)."""
    try:
        return list(json.load(open(os.path.join(data, str(session), "list.json"))))
    except (OSError, ValueError):
        pass
    from states.wi import profile as P
    try:
        with gzip.open(os.path.join(P.DATA, f"light_{session}.json.gz"), "rt", encoding="utf-8") as f:
            return [r["nums"][0] for r in json.load(f)["bills"] if r.get("nums")]
    except (OSError, ValueError, KeyError):
        return []


def analyses(session, nums, folder):
    """{number: the analysis's paragraphs, or [] where the bill has none (404 or no analysis)} for the numbers read now
    or before (each saved in folder/<AB1>.json), and how many couldn't be read."""
    F = _fetch_module(session)
    os.makedirs(folder, exist_ok=True)
    out, failed = {}, 0
    for i, num in enumerate(nums):
        path = os.path.join(folder, f"{num}.json")
        got = F.load(path)
        if got is None:
            # One request every 3 seconds (the owner, 2026-11-30: the site stopped answering the owner's computer after a
            # dozen requests a second apart), and stop at the first page that can't be read after get()'s retries, so a
            # site that has started refusing us isn't pressed further; the next run picks up from here.
            time.sleep(2)
            page = F.get(f"/{session}/related/proposals/{num.lower()}")
            if isinstance(page, str):
                got = F.analysis(page)
            elif page is F.MISSING:
                got = []
            else:
                failed += len(nums) - i
                print(f"wi {session} analyses: {num} couldn't be read; stopping here ({i} of {len(nums)} done)", flush=True)
                break
            F.save(path, got)
        out[num] = got
        if i and i % 250 == 0:
            print(f"wi {session} analyses: {i} of {len(nums)}, {failed} failed", flush=True)
    return out, failed


def what(session, data):
    """"What it does" from the LRB's analysis of each bill as introduced, worded as the full sessions' (convert.py: the
    sentence saying what the bill does first, `lead_first()`): one request a bill, a second apart. None while more than
    1% couldn't be read (the next run reads the rest; what was read is kept in the scratch folder)."""
    from states.wi import convert as C
    nums = numbers(session, data)
    got, failed = analyses(session, nums, os.path.join(data, str(session), "analyses"))
    print(f"wi {session} analyses: {len(got)} of {len(nums)} read, {failed} failed", flush=True)
    if not nums or failed > MAY_FAIL * len(nums):
        return None
    out = {}
    for num, paras in got.items():
        paras = [C.text(t) for kind, t in paras if kind == "text" and C.text(t)]
        if paras:
            out[num] = "\n".join(C.lead_first(paras[:6], C.LRB_DOES))
    return out


# Special sessions (2026-12-10): the site's list of a biennium's ("August 2017 Special Session", /2017/proposals/au7/),
# their bills' pages and LRB analyses, and the members (for the sponsors' parties).
SPECIALS = [2017, 2019, 2021]


def specials(session, data):
    from states import special as SP
    F = _fetch_module(session)
    F.DATA = data
    reg = os.path.join(data, str(session))
    os.makedirs(reg, exist_ok=True)
    real = F.get
    F.get = lambda path, *a, **k: None if any(s in path for s in SKIP[:3]) else real(path, *a, **k)
    try:
        F.members_and_committees(session, reg, False)
        F.specials(session)
    finally:
        F.get = real
    out = []
    for d in sorted(os.listdir(data)):
        m = F.load(os.path.join(data, d, "special.json")) if d.startswith(f"{session}-") else None
        if not m:
            continue
        listing = F.load(os.path.join(data, d, "list.json")) or {}
        if any(not os.path.exists(os.path.join(data, d, "bills", f"{n}.json")) for n in listing):
            return None
        if listing:  # (one called with no bill introduced has none)
            out.append(SP.Special(session, m["k"], m["code"]))
    return sorted(out, key=lambda s: s.k) if os.path.exists(os.path.join(reg, "specials.json")) else None

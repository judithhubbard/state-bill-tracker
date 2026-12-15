"""Ohio's light history (states/light.py, states/LIGHT.md): the General Assemblies before the site's first full one
(the 134th, 2021-22), from the Legislative Service Commission's API with fetch.py's own session(): the Assembly's
legislation list (one call), each House and Senate bill's (and amendment resolution's) versions and actions (two calls
a bill, three at a time: about 2,800 calls an Assembly, 20-40 minutes), its legislators and committees. The 131st's
answers have the same shape as the 136th's (checked 2026-11-24: HB 64's list entry and actions). The LSC's analyses
and the members' pages are left out; "What it does" is each bill's long title from its purpose on (texts(), as
states/oh/texts.py writes it for the full sessions), kept as the light records' `what` (2026-11-29)."""
import os, sys

SOURCE = "search-prod.lis.state.oh.us/api/v2 (Ohio Legislative Service Commission)"
# The 131st (2015-16), 132nd (2017-18) and 133rd (2019-20); the site keeps the 134th on.
SESSIONS = [2015, 2017, 2019]


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0], str(session)]  # (fetch.py reads its first year from the command line when loaded)
    try:
        from states.oh import fetch as F
        from states.oh import profile as P
    finally:
        sys.argv = saved
    P.DATA = data  # (fetch.py writes under P.DATA: the scratch folder; states/light.py puts the real one back after)
    F.LIGHT = True  # (empty answers read as "none"; the 132nd's failing list replaced by finding its bills by number)
    # Bills whose requests failed are asked again (the pass reads only those, the others being on disk), up to 3 passes.
    for attempt in range(3):
        F.INCOMPLETE.discard(session)
        F.session(session)
        if session not in F.INCOMPLETE:
            break
    folder = os.path.join(data, str(session))
    ok = session not in F.INCOMPLETE and all(os.path.exists(os.path.join(folder, n))
                                             for n in ("legislation.json", "legislators.json"))
    if not ok:
        print(f"oh {session}: not downloaded completely", flush=True)
    return ok


def texts(session, data):
    """texts_<session>.json from the versions just downloaded (no requests): the long titles' purpose clauses, which
    states/light.py keeps as each record's "What it does"."""
    from states.oh import texts as T
    T.write(session)


# The 131st's bills whose versions list the API fails on every time (fetch.py keeps them as `versionsMissing`, from the
# list's entry and actions alone, so none could show as a law). Each one's last version, read on its own from the same
# API (2026-11-29: /legislation/<bill>/05_EN/ answers while /legislation/<bill>/ gives 500), has the dates the converter
# reads: governor_signed_date, to_governor_date, effective_date. HB 18's has no signing date; as convert.py does for any
# enrolled, unvetoed bill of a finished General Assembly, its effective date dates the law. HB 8 is right as it is: the
# list's entry and its version are "As Passed by the House" (03_PH, with no dates), and its actions end in the Senate.
API_131 = "https://search-prod.lis.state.oh.us/api/v2/general_assembly_131/legislation"
FIX = {
    2015: {
        "SB1": {"sent": "2015-03-25", "signed": "2015-04-02", "effective": "2015-07-03", "source": f"{API_131}/sb1/05_EN/"},
        "HB3": {"sent": "2015-06-15", "signed": "2015-06-25", "effective": "2015-09-24", "source": f"{API_131}/hb3/05_EN/"},
        "HB18": {"sent": "2016-12-15", "signed": None, "effective": "2017-03-21", "source": f"{API_131}/hb18/05_EN/"},
    },
}


# Laws that weren't: a veto one house overrode and the other didn't (convert.py now asks both; the files written before
# it are corrected here). HB 258 of the 132nd: the House passed it over the veto on 2018-12-27, the Senate didn't vote.
VETOED = {2017: {"HB258": "2018-12-21"}}


def correct(session, recs):
    """FIX's laws (states/light.py calls this before writing a session; `--apply SESSION` corrects a file already
    written). Returns the numbers changed."""
    changed = []
    for r in recs:
        f = FIX.get(session, {}).get(r["nums"][0])
        if not f or r.get("stage") == 5:
            continue
        day = f["signed"] or f["effective"]
        kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
        kd[4], kd[5] = f["sent"], day
        r.update(stage=5, passedS=True, passedA=True, passedIn=None, keyDates=kd, last=max(r.get("last") or "", day))
        for v in r.get("vers") or []:
            v["statusDesc"] = "Signed into law"
        changed.append(r["nums"][0])
    for r in recs:
        day = VETOED.get(session, {}).get(r["nums"][0])
        if not day or r.get("stage") == 6:
            continue
        kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
        kd[5], kd[6] = "", day
        r.update(stage=6, keyDates=kd)
        for v in r.get("vers") or []:
            v["statusDesc"] = "Vetoed"
        changed.append(r["nums"][0])
    if changed:
        print(f"oh {session}: {', '.join(changed)} corrected (FIX, VETOED)", flush=True)
    return changed


if __name__ == "__main__":
    # python3 states/oh/light.py --apply 2015: FIX applied to data/oh/light_2015.json.gz as written (no requests).
    import gzip, json
    sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")))
    from states import light as L
    from states.oh import profile as P
    if sys.argv[1:2] != ["--apply"]:
        sys.exit("usage: python3 states/oh/light.py --apply SESSION ...")
    for s in [int(a) for a in sys.argv[2:]]:
        body = L.read(P.DATA, s)
        if not body:
            print(f"oh {s}: no light file")
            continue
        if correct(s, body["bills"]):
            body["counts"] = L.counts(body["bills"])
            tmp = L.path_of(P.DATA, s) + ".tmp"
            with gzip.open(tmp, "wt", encoding="utf-8") as fh:
                json.dump(body, fh, ensure_ascii=False, separators=(",", ":"), default=list)
            os.replace(tmp, L.path_of(P.DATA, s))
            print(f"oh {s}: {body['counts']}")

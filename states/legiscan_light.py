"""Light history for the LegiScan states (states/light.py, states/LIGHT.md, states/LEGISCAN.md): an older session is one
LegiScan dataset (a zip of every bill, roll call and person, made weekly; a finished session's never changes), read with
legiscan.py's own dataset_list() and take_dataset() into the scratch folder's legiscan/<session_id>/, where the state's
converter (legiscan_convert.folders()) finds it. One getDatasetList a day per state (kept in data/legiscan/, as
legiscan.py's) and one getDataset per LegiScan session: a handful of queries a state, counted in data/legiscan/usage.json
like every query (the light workflow's runner starts that count afresh: legiscan.py's own count, in the download job's
cache, doesn't see these few dozen; its 300-query margin covers them). No master lists, single bills or supplements."""
import os, sys

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def sessions_from(first, last, step=1):
    """The light sessions, by the first year the converter keys them by: from `first` up to (not including) `last`."""
    return list(range(first, last, step))


def fetch(st, session, data, years=None):
    """Download the regular LegiScan datasets whose first year is in `years` (default: the session's own year) into
    data/legiscan/<session_id>/. True when every one was read."""
    sys.path.insert(0, HERE)
    os.environ["LEGISCAN_LIGHT"] = "1"  # (legiscan.ledgers(): git's record, not the download job's)
    import legiscan as L
    L.KEY = L.load_key()
    years = set(years or [session])
    try:
        datasets = L.dataset_list(st)
    except L.Stop as e:
        print(f"{st} {session}: {e}", flush=True)
        return False
    if not datasets:
        print(f"{st} {session}: no dataset list", flush=True)
        return False
    wanted = [d for d in datasets if not int(d.get("special") or 0) and int(d["year_start"]) in years]
    if not wanted:
        print(f"{st} {session}: LegiScan lists no regular session starting in {sorted(years)}", flush=True)
        return False
    ok = True
    for ds in sorted(wanted, key=lambda d: int(d["year_start"])):
        folder = os.path.join(data, "legiscan", str(ds["session_id"]))
        meta = {"bills": {}, "session": {k: ds.get(k) for k in ("session_id", "state_id", "year_start", "year_end",
                                                               "session_name", "session_title", "special", "sine_die",
                                                               "prior")}}
        print(f"{st.upper()} {ds['session_name']} (session {ds['session_id']}, {ds['year_start']}-{ds['year_end']})",
              flush=True)
        # Each dataset is downloaded once, ever: LegiScan suspends dataset access when an unchanged dataset (same
        # session_id and dataset_hash) is downloaded again (it did, 2026-11-28, after Maine 2015 was written twice). The
        # zip is kept ($LIGHT_KEEP, which the workflow caches, else ~/.cache) and read again from there; a dataset taken
        # before whose zip is gone is refused rather than downloaded again.
        store = os.path.join(os.environ.get("LIGHT_KEEP") or os.path.expanduser("~/.cache/statebilltracker"), "legiscan")
        zpath = os.path.join(store, f"{ds['session_id']}_{ds['dataset_hash']}.zip")
        taken_path = os.path.join(store, "taken.json")
        taken = L.read_json(taken_path, {}) or {}
        raw = open(zpath, "rb").read() if os.path.exists(zpath) else None
        # (2026-12-01: dataset downloads were suspended again, "excessive downloads of unchanged datasets". Each machine kept
        # its own taken.json, so a dataset GitHub had taken looked new here. Datasets are now downloaded only on GitHub
        # (light-history.yml, whose cache keeps taken.json and the zips); elsewhere only a kept zip is read.
        # LEGISCAN_LOCAL_DATASETS=1 overrides, for a dataset GitHub has never taken.)
        if raw is None and not os.environ.get("GITHUB_ACTIONS") and os.environ.get("LEGISCAN_LOCAL_DATASETS") != "1":
            print(f"  dataset {ds['session_id']} isn't kept here: downloaded only on GitHub (light-history.yml), "
                  "so the same dataset is never taken twice by one key", flush=True)
            ok = False
            continue
        if raw is None and taken.get(str(ds["session_id"])) == ds["dataset_hash"]:
            print(f"  dataset {ds['session_id']} was downloaded before and its zip is gone: not asked for again "
                  "(LegiScan forbids downloading an unchanged dataset twice)", flush=True)
            ok = False
            continue
        try:
            # (take_dataset() asks legiscan.may_take() first: states/legiscan_taken.json, kept in git, records every
            # dataset taken and any pause after a refusal, so a missing zip or cache never leads to a second download.)
            got = L.take_dataset(folder, meta, ds, raw=raw, keep=zpath,
                                 by=f"light-history.yml run {os.environ.get('GITHUB_RUN_ID', '?')} ({st} {session})")
            if raw is None and got is True:
                taken[str(ds["session_id"])] = ds["dataset_hash"]
                L.write_json(taken_path, taken, indent=1)
        except L.Stop as e:
            print(f"  {e}", flush=True)
            return False
        if got is not True:
            ok = False
            continue
        L.write_json(os.path.join(folder, "meta.json"), meta, indent=1)
    return ok


def unpack_saved(st, years, data):
    """The datasets already downloaded for the state's regular sessions starting in `years`, unpacked from their kept zips
    into data/legiscan/<session_id>/bill/ as fetch() leaves them, with no query at all (not even the dataset list): for
    redoing what a light file holds from the same data (Arizona's topics from its histories' committee lines,
    2026-12-01). The number of datasets found."""
    import re, zipfile
    store = os.path.join(os.environ.get("LIGHT_KEEP") or os.path.expanduser("~/.cache/statebilltracker"), "legiscan")
    found = 0
    for z in sorted(os.listdir(store) if os.path.isdir(store) else []):
        m = re.match(r"(\d+)_[0-9a-f]+\.zip$", z)
        if not m:
            continue
        with zipfile.ZipFile(os.path.join(store, z)) as zf:
            names = zf.namelist()
            # (The zip's folder names the session: "AZ/2015-2015_Fifty-second_Legislature_1st_Regular/bill/HB2001.json".)
            top = next((n.split("/")[1] for n in names if n.count("/") >= 2), "")
            y = re.match(r"(\d{4})-\d{4}_", top)
            if not names or not names[0].startswith(st.upper() + "/") or not y or int(y.group(1)) not in set(years) \
                    or re.search(r"special", top, re.I):
                continue
            out = os.path.join(data, "legiscan", m.group(1), "bill")
            os.makedirs(out, exist_ok=True)
            for n in names:
                if "/bill/" in n and n.endswith(".json"):
                    with open(os.path.join(out, os.path.basename(n)), "wb") as f:
                        f.write(zf.read(n))
            found += 1
    return found

#!/usr/bin/env python3
"""Special sessions in legiscan.py (2026-12-14), from a made-up session list shaped as LegiScan's getDatasetList answers
(Oklahoma's, as saved 2026-11-23: four special sessions in 2023-24), with a fake API: no key, no query, nothing sent.
Shows which getDataset requests a run would send, and checks: the window's special sessions are kept for TN, OK, ME and
RI (not VT), after the regular ones; finished ones never downloaded are taken at most SPECIALS_PER_RUN a run, each once
(again only with a new dataset_hash), through may_take(); they never mark a state incomplete; a dry run sends nothing.
Run from the repository: python3 test/legiscan_specials_check.py"""
import base64, contextlib, io, json, os, sys, tempfile, zipfile
from datetime import date

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
os.environ.pop("LEGISCAN_LIGHT", None)
os.environ.pop("GITHUB_ACTIONS", None)
os.environ["LIGHT_KEEP"] = tempfile.mkdtemp()
import legiscan as L

tmp = tempfile.mkdtemp()
L.DATA = os.path.join(tmp, "data")
L.SHARED = os.path.join(L.DATA, "legiscan")
L.CACHE_LEDGER = os.path.join(L.SHARED, "taken.json")
L.USAGE = os.path.join(L.SHARED, "usage.json")
L.LEDGER_DIR = os.path.join(tmp, "git")
L.API = "http://invalid.invalid/"   # (never reached: query is replaced below)
os.makedirs(L.LEDGER_DIR)
os.makedirs(L.SHARED)
L.PAUSE = 0
L.TODAY, L.YEAR = date(2026, 12, 14), 2026
fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def sess(sid, y0, y1, special=0, tag="Regular Session", sine_die=1, h=None):
    return {"state_id": 36, "session_id": sid, "year_start": y0, "year_end": y1, "special": special, "sine_die": sine_die,
            "prior": 0, "session_tag": tag, "session_title": f"{y0} {tag}", "session_name": f"{y0} {tag}",
            "dataset_date": "2026-11-22", "dataset_hash": h or f"h{sid}", "access_key": "x"}


OK_LIST = [sess(2269, 2027, 2027, sine_die=0), sess(2219, 2026, 2026), sess(2165, 2025, 2025),
           sess(2145, 2024, 2024, 1, "4th Special Session"), sess(2055, 2024, 2024),
           sess(2131, 2024, 2024, 1, "3rd Special Session"), sess(2100, 2023, 2023, 1, "2nd Special Session"),
           sess(2051, 2023, 2023, 1, "1st Special Session"), sess(1983, 2023, 2023),
           sess(1984, 2022, 2022, 1, "3rd Special Session"), sess(1837, 2022, 2022)]
VT_LIST = [sess(2195, 2025, 2026), sess(1948, 2021, 2021, 1, "1st Special Session"),
           sess(2400, 2026, 2026, 1, "1st Special Session")]
SPECIALS = {2145, 2131, 2100, 2051}

# What a run would want, in order.
w = L.wanted(OK_LIST, "ok")
check("Oklahoma: the window's special sessions are kept (not 2022's)", {d["session_id"] for d in w if L.special(d)} == SPECIALS)
check("Oklahoma: regular sessions first, then the finished special sessions",
      [d["session_id"] for d in w] == [2269, 2219, 2165, 2055, 1983, 2145, 2131, 2100, 2051])
check("Vermont: no special sessions", not any(L.special(d) for d in L.wanted(VT_LIST, "vt")))
check("Tennessee, Rhode Island take them too, and Maine from 2027 (its fallback, FROM_YEAR)", all(L.special(L.wanted([sess(9, y, y, 1, "1st Special Session")], st)[0])
                                                      for st, y in (("tn", 2025), ("me", 2027), ("ri", 2025))))
check("a special session never holds a state back", not L.holds_back("ok", sess(2145, 2026, 2026, 1, "1st Special Session", 0)))
check("a running special session is read between Sundays (begun, running)",
      L.begun("ok", sess(1, 2027, 2027, 1)) and L.running(sess(1, 2026, 2026, 1, sine_die=0)))

# The saved copy: every regular session already downloaded (same hash), no special session yet.
json.dump({"date": L.TODAY.isoformat(), "datasetlist": OK_LIST}, open(os.path.join(L.SHARED, "datasetlist_ok.json"), "w"))
for d in OK_LIST:
    if not L.special(d):
        L.write_json(os.path.join(L.DATA, "ok", "legiscan", str(d["session_id"]), "meta.json"),
                     {"bills": {}, "dataset_hash": d["dataset_hash"], "masterlist_time": 4e9,
                      "session": {k: d[k] for k in ("session_id", "year_start", "year_end", "special")}})


def zip_of():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("OK/2024/bill/HB1.json", json.dumps({"bill": {"bill_id": 1, "bill_number": "HB1", "change_hash": "c"}}))
    return base64.b64encode(b.getvalue()).decode()


sent = []


def fake_query(op, **params):
    sent.append((op, params.get("id")))
    if op == "getDataset":
        return {"status": "OK", "dataset": {"zip": zip_of()}}
    return {"status": "OK", "masterlist": {}}


L.query = fake_query


def run(dry=False):
    """One run of prepare_state() for Oklahoma: (getDataset session ids sent, parts left undone, printed lines)."""
    L.DATASETS_SENT[0], L.BACKFILL[0], L.DATASETS_OFF[0] = 0, 0, None
    n = len(sent)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        undone = L.prepare_state("ok", [], dry=dry)
    return [i for op, i in sent[n:] if op == "getDataset"], undone, out.getvalue()


got, undone, text = run(dry=True)
print("  dry run, first run's datasets:\n" + "\n".join("    " + ln for ln in text.splitlines() if "Special" in ln))
check("dry run: nothing sent", not got and len(sent) == 0)
check("dry run: two special sessions would be taken, two wait",
      text.count("getDataset x1 if listed") == L.SPECIALS_PER_RUN and text.count("a later run") == 2)

got, undone, _ = run()
print(f"  first run: getDataset for {got}")
check(f"first run: {L.SPECIALS_PER_RUN} datasets, the newest special sessions", got == [2145, 2131])
check("first run: nothing marked incomplete", undone == [])
check("first run: the special session's meta says special",
      (L.read_json(os.path.join(L.DATA, "ok", "legiscan", "2145", "meta.json")) or {}).get("session", {}).get("special") == 1)
got, undone, _ = run()
print(f"  second run: getDataset for {got}")
check("second run: the other two", got == [2100, 2051])
got, _, _ = run()
check("third run: none (all saved)", got == [])

# The saved copy lost: the record of datasets taken still stops a second download.
import shutil
shutil.rmtree(os.path.join(L.DATA, "ok", "legiscan", "2145"))
got, _, _ = run()
check("a lost folder isn't downloaded again with the same hash", got == [])
check("... because may_take() finds it", "already taken" in (L.may_take(sess(2145, 2024, 2024, 1)) or ""))
# A new hash for a special session (LegiScan corrected it): taken again, once (6 days after its last download).
changed = sess(2131, 2024, 2024, 1, "3rd Special Session", h="new")
check("a changed dataset waits 6 days after the last download", "a week" in (L.may_take(changed) or ""))
check("then is allowed", L.may_take(changed, now=L.time.time() + 7 * 86400) is None)

print(f"{len(fails)} failed" if fails else "all LegiScan special-session checks passed")
sys.exit(1 if fails else 0)

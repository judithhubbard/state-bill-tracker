#!/usr/bin/env python3
"""LegiScan's getDataset guard (legiscan.py's may_take(), 2026-12-09), with a fake API: no key, no query, nothing sent.
A dataset already taken (by hash, or by date for the entries rebuilt from logs) is never asked for again; a refusal stops
every later getDataset in the run, records a pause that later runs obey, and doesn't stop the run; the run and weekly
caps hold; getDataset is never retried. Run from the repository: python3 test/legiscan_datasets_check.py"""
import base64, io, json, os, sys, tempfile, time, zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
os.environ.pop("LEGISCAN_LIGHT", None)
os.environ.pop("GITHUB_ACTIONS", None)
os.environ["LIGHT_KEEP"] = tempfile.mkdtemp()
import legiscan as L

tmp = tempfile.mkdtemp()
L.SHARED = os.path.join(tmp, "legiscan")
L.CACHE_LEDGER = os.path.join(L.SHARED, "taken.json")
L.USAGE = os.path.join(L.SHARED, "usage.json")
L.LEDGER_DIR = os.path.join(tmp, "git")
os.makedirs(L.LEDGER_DIR)
os.makedirs(L.SHARED)
L.PAUSE = 0
fails = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def zip_of():
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("TN/2027/bill/HB1.json", json.dumps({"bill": {"bill_id": 1, "bill_number": "HB1", "change_hash": "c"}}))
    return base64.b64encode(b.getvalue()).decode()


sent = []
answer = {"mode": "ok"}


def fake_query(op, **params):
    sent.append((op, params.get("id")))
    if answer["mode"] == "refuse":
        raise L.Refused("LegiScan getDataset: status ERROR (Your access to datasets has been suspended ... This suspension "
                        "will automatically lift at 2030-01-01 00:00:00 UTC with a 1-hour grace period afterwards.)", op)
    if answer["mode"] == "key":
        raise L.Refused("LegiScan getDataset: status ERROR (Invalid access key)", op)
    if answer["mode"] == "none":
        return None
    return {"status": "OK", "dataset": {"zip": zip_of()}}


L.query = fake_query


def ds(sid, h, made="2026-12-06"):
    return {"session_id": sid, "dataset_hash": h, "dataset_date": made, "access_key": "x"}


def take(d):
    folder = os.path.join(tmp, "data", str(d["session_id"]))
    return L.take_dataset(folder, {"bills": {}}, d)


# A rebuilt entry (no hash, a date) blocks the same or an older dataset, not a newer one.
json.dump({"sessions": {"1113": [{"hash": None, "date": "2021-12-31", "taken": "2026-11-24T17:50:00Z"}],
                        "1109": [{"hash": "aaa"}]}}, open(os.path.join(L.LEDGER_DIR, "seed.json"), "w"))
check("rebuilt entry blocks the same dataset", bool(L.may_take(ds(1113, "zzz", "2021-12-31"))))
check("rebuilt entry lets a newer dataset through", L.may_take(ds(1113, "zzz", "2022-01-05")) is None)
check("hash entry blocks the same hash", bool(L.may_take(ds(1109, "aaa"))))
check("hash entry lets another hash through", L.may_take(ds(1109, "bbb")) is None)

# A download is recorded (in the download job's own record) and never repeated, even with the session's meta lost.
n = len(sent)
check("a new dataset is taken", take(ds(2277, "h1")) is True and len(sent) == n + 1)
check("its record is kept", "2277" in L._read_ledger(L.CACHE_LEDGER)["sessions"])
check("the same dataset isn't asked for again", take(ds(2277, "h1")) == "paused" and len(sent) == n + 1)
check("a new hash within 6 days waits", take(ds(2277, "h2")) == "paused" and len(sent) == n + 1)
check("a new hash after 6 days is allowed", L.may_take(ds(2277, "h2"), now=time.time() + 7 * 86400) is None)

# Not readable yet: asked again a day later, not every run.
answer["mode"] = "key"
check("not readable yet: unreadable", take(ds(3000, "k1")) == "unreadable")
n = len(sent)
check("not readable: not asked again the same day", take(ds(3000, "k1")) == "paused" and len(sent) == n)
check("not readable: asked again a day later", L.may_take(ds(3000, "k1"), now=time.time() + 86400 + 5) is None)

# A network failure: never retried, and not asked again for a day.
answer["mode"] = "none"
n = len(sent)
check("a failed download returns False", take(ds(3100, "f1")) is False and len(sent) == n + 1)
check("a failed download isn't retried in the day", take(ds(3100, "f1")) == "paused" and len(sent) == n + 1)

# A refusal: no exception, no more getDataset in the run, a pause recorded for later runs.
answer["mode"] = "refuse"
n = len(sent)
check("a refusal doesn't stop the run", take(ds(4000, "r1")) == "paused")
check("after a refusal, nothing more is sent", take(ds(4001, "r2")) == "paused" and len(sent) == n + 1)
L.DATASETS_OFF[0] = None  # (a later run)
check("the pause holds in a later run", "paused until 2030-01-01T12:00:00Z" in (L.may_take(ds(4002, "r3")) or ""))
d = L._read_ledger(L.CACHE_LEDGER)
check("the pause is recorded", d.get("paused_until") == "2030-01-01T12:00:00Z" and d.get("refusals"))
check("no key in the record", "key=" not in json.dumps(d))
os.remove(L.CACHE_LEDGER)

# Caps: per run and per week.
answer["mode"] = "ok"
L.DATASETS_SENT[0] = L.DATASETS_PER_RUN
check("the run's cap", "in this run" in (L.may_take(ds(5000, "c1")) or ""))
L.DATASETS_SENT[0] = 0
now = L._iso()
json.dump({"sessions": {str(6000 + i): [{"hash": f"w{i}", "taken": now}] for i in range(L.DATASETS_PER_WEEK)}},
          open(L.CACHE_LEDGER, "w"))
check("the weekly cap", "7 days" in (L.may_take(ds(5001, "c2")) or ""))
os.remove(L.CACHE_LEDGER)

# A lost saved copy (no record, no meta.json): only datasets made after that day.
L.STATES = ()
L.cold_start()
check("cold start: an older dataset waits", "lost" in (L.may_take(ds(7000, "o1", "2020-01-01")) or ""))
check("cold start: a newer one is taken", L.may_take(ds(7000, "o1", "2999-01-01")) is None)

# The light workflow writes its own file in the git folder, not the download job's record.
os.environ["LEGISCAN_LIGHT"] = "1"
os.environ["GITHUB_RUN_ID"] = "123"
L.COLD[0] = None
check("light run: its own record", L.own_ledger().endswith(os.path.join("git", "run-123.json")))
take(ds(8000, "l1"))
check("light run: written to git's folder", "8000" in L._read_ledger(os.path.join(L.LEDGER_DIR, "run-123.json"))["sessions"])

print(f"{len(fails)} failed" if fails else "all LegiScan dataset checks passed")
sys.exit(1 if fails else 0)

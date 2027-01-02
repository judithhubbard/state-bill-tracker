#!/usr/bin/env python3
"""Bills still shown on the governor's (or the President's) desk after the deadline the state's own rule gives
(profile.js's govDeadline(), through test/due.js): an outcome this site missed, or one the legislature hasn't posted
(2027-01-02, after 72 of Congress's laws sat "On the President's desk" because their announcement wasn't read).

As of the last download, not today, so an old copy on a computer doesn't count as late. Only bills whose deadline passed
in the last RECENT days: an older one with no outcome is a gap in the state's record, which data_check.py's stage counts
show. GRACE: days a state normally takes to post an outcome. FAIL at MANY bills past it, else LOOK.

  python3 test/desk_check.py [st ...]     each state's bills past the deadline
data_check.py runs check() for every state."""
import importlib, json, os, re, subprocess, sys
from datetime import date

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
GRACE, RECENT, MANY = 10, 120, 5
# States whose outcomes come later than GRACE, each with its reason.
SLOW = {
    "ma": 30,  # the session laws are posted weeks late over the holidays (January 2, 2027: none approved after December 14)
}
SPECIAL = re.compile(r"^[A-Z]{2,}X[A-I]\d+$")


def asof(fetched):
    """The day of the last download."""
    m = re.search(r"\d{4}-\d\d-\d\d", str(fetched or ""))
    return min(date.fromisoformat(m.group(0)), date.today()) if m else date.today()


def late(state, sessions):
    """{session: [(days past the deadline, number, sent, due)]}, the latest first; sessions {session: (records, fetched)}."""
    rows, who = [], []
    for s, (recs, fetched) in sessions.items():
        for r in recs:
            sent = str((r["keyDates"] + [""] * 7)[4] or "").split(";")[-1][:10]
            if r["stage"] == 4 and re.fullmatch(r"\d{4}-\d\d-\d\d", sent):
                rows.append([state, s, sent, bool(SPECIAL.match(r["vers"][0].get("printNo") or r["nums"][0]))])
                who.append((s, r["nums"][0], sent, asof(fetched)))
    if not rows:
        return {}
    run = subprocess.run(["node", os.path.join(HERE, "test", "due.js")], input=json.dumps(rows), capture_output=True, text=True, timeout=300)
    if run.returncode:
        raise RuntimeError(f"due.js: {run.stderr[:200]}")
    out = {}
    for (s, n, sent, day), due in zip(who, json.loads(run.stdout)):
        if due and 0 < (day - date.fromisoformat(due)).days <= RECENT:
            out.setdefault(s, []).append(((day - date.fromisoformat(due)).days, n, sent, due))
    return {s: sorted(v, reverse=True) for s, v in out.items()}


def check(state, sessions):
    """[(level, words)] for data_check.py."""
    out = []
    for s, v in late(state, sessions).items():
        old = [x for x in v if x[0] > SLOW.get(state, GRACE)]
        if old:
            out.append(("FAIL" if len(old) >= MANY else "LOOK", f"{s}: {len(old)} bills still on the desk more than "
                        f"{SLOW.get(state, GRACE)} days past the deadline, no outcome known: "
                        + ", ".join(f"{n} (sent {sent}, due {due})" for _, n, sent, due in old[:6])))
    return out


if __name__ == "__main__":
    states = sys.argv[1:] or sorted(d for d in os.listdir(os.path.join(HERE, "states")) if os.path.exists(os.path.join(HERE, "states", d, "convert.py")))
    for st in states:
        try:
            C = importlib.import_module(f"states.{st}.convert")
            P = importlib.import_module(f"states.{st}.profile")
            got = {}
            for s in importlib.import_module("states.window").shown(P.DATA, C.sessions())[-2:]:
                x = C.load_session(s)
                got[s] = (x[0], x[2])
            v = late(st, got)
            print(st, {s: f"{sum(r['stage'] == 4 for r in recs)} on the desk, as of {asof(f)}" for s, (recs, f) in got.items()},
                  {s: [x[:2] for x in w][:8] for s, w in v.items()}, flush=True)
            for level, words in check(st, got):
                print("  ", level, words, flush=True)
        except Exception as e:  # noqa: BLE001
            print(st, "ERROR", type(e).__name__, e, flush=True)

"""New Jersey's light history (states/light.py, states/LIGHT.md): the 2014-15 and 2016-17 sessions, before the site's
first (2018-19), from the Legislature's own bill database, pub.njleg.gov/leg-databases/<year>data/DB<year>_TEXT.zip
(about 1.5 MB each; both answer, checked 2026-11-25; njleg.state.nj.us's robots.txt allows everything), read by the same
converter as the site's sessions. One download a session: the floor and committee vote files are left out (light
history keeps no votes). Older databases may lack tables, as 2022-23's did (states/nj/fill2022.py): the light file's
"lacks" says what came out empty.

"What it does" (2026-11-29): the sponsor's statement at the end of each bill as introduced, as the site's sessions have
it (states/nj/texts.py, only its "I" documents: committee statements and fiscal estimates left out), one page a bill from
pub.njleg.gov/Bills/<year>/... (robots.txt allows all; about 8,000-8,800 a session, identical bills read once, 0.15 s
apart: about 45-70 minutes a session locally; from GitHub's runners allow 2-3 hours), written to the scratch folder's
texts_<session>.json. Run on the files already written with the workflow's `what` input (states/light.py --what): what()
reads the zip and the statements; a page that fails is asked once more in the same run. Resumable: docs_<session>.json
in the scratch folder (LIGHT_KEEP) keeps what's read, and what() returns None (not finished) when it stopped at
LIGHT_WHAT_MINUTES (default 290), so the next run reads only the rest."""
import importlib, os, sys

SOURCE = "pub.njleg.gov/leg-databases DB<year>_TEXT.zip (New Jersey Legislature)"
SESSIONS = [2014, 2016]
# `what` is the opening of a long document (the sponsor's statement), so the issue pages match it as the full
# sessions match "What it does" (twice, or the issue's own "body"), not once as a summary (build_data.py, 2026-11-30).
WHAT_LONG = True


def fetch(session, data):
    saved = sys.argv
    sys.argv = [saved[0]]  # (fetch.py reads its first year from the command line when loaded)
    try:
        F = importlib.import_module("states.nj.fetch")
    finally:
        sys.argv = saved
    url, name = next(F.files(session))
    if not (os.path.exists(os.path.join(data, name)) or F.get(url, os.path.join(data, name))):
        return False
    return statements(session, data)


def statements(session, data):
    """texts_<session>.json in data: each bill's sponsor's statement (texts.py's main(), "I" documents only; its
    docs_<session>.json keeps what's read, so a second pass, or a resumed run, reads only what failed). False when it
    stopped for time."""
    import time
    from states.nj import profile as P
    from states.nj import texts as T
    until = deadline()
    real, P.DATA = P.DATA, data
    try:
        for _ in range(2):
            T.main(session, until=until, kinds=("I",))
    finally:
        P.DATA = real
    if time.time() >= until:
        return False
    open(os.path.join(data, f"statements_{session}.done"), "w").close()
    return True


def what(session, data):
    """{bill: statement}: after fetch() (states/light.py), or alone for files already written (`python3 states/light.py
    --what nj`: one zip and the statements)."""
    if not os.path.exists(os.path.join(data, f"statements_{session}.done")) and not fetch(session, data):
        return None
    import json
    try:
        raw = json.load(open(os.path.join(data, f"texts_{session}.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v["statement"] for k, v in raw.items() if isinstance(v, dict) and v.get("statement")}


def deadline():
    """When this run's reading stops (LIGHT_WHAT_MINUTES, default 290, from the first session read in the run: the
    workflow starts states/light.py once a session, so the time is kept in LIGHT_KEEP under the run's id)."""
    import json, time
    minutes = float(os.environ.get("LIGHT_WHAT_MINUTES") or 290)
    keep, run = os.environ.get("LIGHT_KEEP"), os.environ.get("GITHUB_RUN_ID")
    if not (keep and run):
        return time.time() + minutes * 60
    path = os.path.join(keep, "what-deadline.json")
    try:
        got = json.load(open(path))
    except (OSError, ValueError):
        got = {}
    if got.get("run") != run:
        got = {"run": run, "until": time.time() + minutes * 60}
        os.makedirs(keep, exist_ok=True)
        json.dump(got, open(path, "w"))
    return got["until"]


# The three bills of 2014-15 re-passed after a conditional veto and never acted on ("CV PBH NO ACTION", status CVNA:
# pocket vetoes, January 2016), a step convert.py doesn't read: from the same database, by hand, into
# states/nj/light_outcomes_2014.json (states/light_settle.py's kept()).
from states import light_settle as _LS
settle = _LS.kept("nj")

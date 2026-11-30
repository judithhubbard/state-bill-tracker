"""New Jersey's light history (states/light.py, states/LIGHT.md): the 2014-15 and 2016-17 sessions, before the site's
first (2018-19), from the Legislature's own bill database, pub.njleg.gov/leg-databases/<year>data/DB<year>_TEXT.zip
(about 1.5 MB each; both answer, checked 2026-11-25; njleg.state.nj.us's robots.txt allows everything), read by the same
converter as the site's sessions. One download a session: the floor and committee vote files are left out (light
history keeps no votes). Older databases may lack tables, as 2022-23's did (states/nj/fill2022.py): the light file's
"lacks" says what came out empty.

"What it does" (2026-11-29): the sponsor's statement at the end of each bill as introduced, as the site's sessions have
it (states/nj/texts.py, only its "I" documents: committee statements and fiscal estimates left out), one page a bill from
pub.njleg.gov/Bills/<year>/... (robots.txt allows all; about 8,000-8,800 a session, identical bills read once, 0.15 s
apart: about 45-70 minutes a session), written to the scratch folder's texts_<session>.json, which states/light.py
reads. A page that fails is asked once more in the same run."""
import importlib, os, sys

SOURCE = "pub.njleg.gov/leg-databases DB<year>_TEXT.zip (New Jersey Legislature)"
SESSIONS = [2014, 2016]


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
    statements(session, data)
    return True


def statements(session, data):
    """texts_<session>.json in data: each bill's sponsor's statement (texts.py's main(), "I" documents only; its
    docs_<session>.json keeps what's read, so a second pass, or a resumed run, reads only what failed)."""
    from states.nj import profile as P
    from states.nj import texts as T
    real, P.DATA = P.DATA, data
    try:
        for _ in range(2):
            T.main(session, kinds=("I",))
    finally:
        P.DATA = real


def what(session, data):
    """{bill: statement}: after fetch() (states/light.py), or alone for files already written (`python3 states/light.py
    --what nj`: one zip and the statements)."""
    if not os.path.exists(os.path.join(data, f"texts_{session}.json")) and not fetch(session, data):
        return {}
    import json
    try:
        raw = json.load(open(os.path.join(data, f"texts_{session}.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v["statement"] for k, v in raw.items() if isinstance(v, dict) and v.get("statement")}

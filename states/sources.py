"""When each of a state's sources last answered (the owner, 2026-12-17: "when nothing new is reported, when did the site
last check?"). notes/todo.md, "When the site last checked"; docs/features.md, "When the site last checked".

A state's download job runs several steps, and many may fail without failing the job (`|| true`, or a script that
keeps its last copy), so the job's own time (data/<st>/last_checked) only says the job finished. Each step that reads
a source calls mark() after a good read instead, and data/<st>/sources.json keeps, per source:

    {"senate-api": {"group": "bills", "name": "The Senate's legislation records", "ok": "2026-12-17T10:40:03Z",
                    "tried": "2026-12-17T10:40:03Z", "every": 2, "quiet": false}}

- group: what the source tells people, one of GROUPS (the status page's columns; "bills" is what the opened bill's
  "Checked ..." line reads).
- name: the source in plain words, for the state page's tip and the status page.
- ok: the last good read (UTC); tried: the last attempt, good or not (fail() sets only this).
- every: hours between reads when all is well (contacts: 24); a source is "behind" when its last good read is more
  than 3 times that old (and at least 6 hours).
- quiet: true when the source doesn't matter now (committee agendas between sessions): never "behind".

download.yml hands each job's sources.json to publish.yml apart from the data's own cache (which is saved only when
something changed, or every 12 hours), and publish.yml gathers every state's into /checks.json.
"""
import json, os
from datetime import datetime, timezone

GROUPS = ("bills", "agendas", "what", "contacts")
GROUP_NAMES = {"bills": "Bills and votes", "agendas": "Committee agendas", "what": "What bills do",
               "contacts": "Legislators' contacts"}
FILE = "sources.json"


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _path(folder):
    return os.path.join(folder, FILE)


def read(folder):
    try:
        return json.load(open(_path(folder)))
    except (OSError, ValueError):
        return {}


def _write(folder, got):
    os.makedirs(folder, exist_ok=True)
    tmp = _path(folder) + ".tmp"
    json.dump(got, open(tmp, "w"), indent=0, sort_keys=True)
    os.replace(tmp, _path(folder))


def mark(folder, key, group, name, every=2, quiet=False):
    """A good read of the source `key` just now."""
    assert group in GROUPS, group
    got = read(folder)
    now = _now()
    got[key] = {"group": group, "name": name, "ok": now, "tried": now, "every": every, "quiet": bool(quiet)}
    _write(folder, got)


def fail(folder, key, group, name, every=2, quiet=False):
    """A failed read of the source `key`: its last good read stays as it was."""
    assert group in GROUPS, group
    got = read(folder)
    old = got.get(key) or {}
    got[key] = {"group": group, "name": name, "ok": old.get("ok"), "tried": _now(), "every": every, "quiet": bool(quiet)}
    _write(folder, got)


def note(folder, key, group, name, ok, every=2, quiet=False):
    """mark() when ok, else fail()."""
    (mark if ok else fail)(folder, key, group, name, every, quiet)
    return ok


def job(folder, ok):
    """The download job's own result, written by download.yml for every state (2026-12-23): "job" is the state's
    bills-and-votes time until its own steps mark their sources (New York's do; single-source states never need to,
    their job time being their one source's). A state with any other "bills" source uses those instead (shown())."""
    note(folder, "job", "bills", "", ok)


def shown(got):
    """The entries that count: every source a step marked, and the job's time only for a state with no bills source
    of its own."""
    own = {k: v for k, v in got.items() if k != "job"}
    if "job" in got and not any(v.get("group") == "bills" for v in own.values()):
        own["job"] = got["job"]
    return own


if __name__ == "__main__":
    # python3 states/sources.py job <folder> <1|0>: the download job's result (download.yml's gather step).
    import sys
    if len(sys.argv) == 4 and sys.argv[1] == "job":
        job(sys.argv[2], sys.argv[3] == "1")

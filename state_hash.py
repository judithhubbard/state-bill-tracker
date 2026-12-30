#!/usr/bin/env python3
"""Prints a fingerprint of everything one state's pages are built from, so build_site.sh rebuilds only the states whose
fingerprint changed and copies the rest from the last build (kept by publish.yml between runs).

It covers the state's data (data/<state>/, and New York's files at the top of data/), the shared page and build code
(tracker.html, build_data.py and the modules it imports), the state's own folder and New York's (whose settings other
states fall back to), the site's address (SITE_BASE) and today's date: some wording depends on the date (deadlines,
"in session"), so every state is rebuilt at least once a day.

The files are in two groups: the page's code (page_files(): tracker.html, lists_pages/, the state's profile.js, how.html
and weighin.html), which build_data.py only wraps the data in, and everything else (data_files()), which the
data is worked out from. build_data.py keeps what it worked out from the data between builds, keyed by data_files() (its
bundle_key()), so a change to the page's code alone rewrites the pages without working the data out again.
Usage: python3 state_hash.py STATE
"""
import datetime, glob, hashlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
# The page's code: what build_data.py reads only to write the pages, the issues file and the status words (bill_labels()).
PAGE_CODE = ["tracker.html"] + [os.path.join("lists_pages", f) for f in (
    "named.js", "emails.js", "yoursnum.js", "watchrules.js", "sankey.js", "watchrows.js", "rows.css", "sankey.css", "billfacts.js", "billlabels.js", "moves.js", "profilefacts.js", "memberfollow.js", "home.js")]
PAGE_IN_STATE = ("profile.js", "how.html", "weighin.html", "waiting.json")


def _all(state):
    """(path, page?) for every file the state's build reads."""
    data = os.path.join(HERE, "data")
    if state == "ny":
        for p in sorted(glob.glob(os.path.join(data, "*.json")) + glob.glob(os.path.join(data, "*.json.gz"))):
            yield p, False
        # (The budget bills' earlier prints, states/ny/money.py's earlier(), and what each amendment changed,
        # states/ny/version_diffs.py's for_page(), and the laws' headings, states/ny/law_refs.py's; the rest of data/ny is
        # read by the downloads.)
        for p in sorted(glob.glob(os.path.join(data, "ny", "budget_prints_*.json.gz"))
                        + glob.glob(os.path.join(data, "ny", "version_diffs_*.json.gz"))
                        + glob.glob(os.path.join(data, "ny", "law_heads.json.gz"))):
            yield p, False
    else:
        for d, dirs, names in os.walk(os.path.join(data, state)):
            dirs.sort()
            for n in sorted(names):
                # The "last checked" mark changes every download; the date below covers it (the page's "updated" may
                # lag a quiet day's last check by a few hours, but never by a day). Nor do the download's notes of each
                # file's last read (file_times.json, Connecticut's), which no build reads.
                # (Nor the saved version texts and folder listings behind "What changed", states/<st>/version_diffs.py:
                # the build reads only the records, version_diffs_<session>.json.gz.)
                # (Nor a refused download's note, refused.json, which only check_site.py reads.)
                if n not in ("last_checked", "file_times.json", "version_texts.json.gz", "version_listing.json",
                             "refused.json"):
                    yield os.path.join(d, n), False
        # A state's LegiScan fallback kept in the LegiScan job's folder (Alabama's data/legiscan/al/, read only while its
        # switch is on: states/al/legiscan_source.py; absent otherwise).
        for d, dirs, names in os.walk(os.path.join(data, "legiscan", state)):
            dirs.sort()
            for n in sorted(names):
                yield os.path.join(d, n), False
    # The shared code in states/ (legiscan_convert.py, window.py, openstates_bulk.py ...): several states' converters
    # import it, and the list below once missed it.
    # (And its tables: legislatures.json, elected_2026.json, and party_history.json since 2026-12-02: the override rates,
    # override_rates.py, read each veto's year's parties from it. Not party_history.py: only the front page runs it.)
    for p in sorted(glob.glob(os.path.join(HERE, "states", "*.py")) + glob.glob(os.path.join(HERE, "states", "*.json"))):
        yield p, False
    for f in ("governors.py", "build_data.py", "stages.py", "fetch_contacts.py", "listing_dates.py",
              "balance.py", "site_meta.py", "state_hash.py", "photos.py", "override_rates.py",
              # (A large bill's main parts in its text, build_data.py's bill_parts(): the issues' rules and short names,
              # worked out with the data since 2026-11-25.)
              "issues.py", "issues_site.py",
              # (Filed again, build_data.py's refiled_links(), 2026-12-07.)
              "refiled.py",
              # (The 2027 pages and their balance of power, 2026-12-10.)
              "next_session.py",
              # (Open States' current legislators from its people repository on GitHub, which the contacts scripts and
              # photos.py import, 2026-12-29.)
              "openstates_people.py"):
        yield os.path.join(HERE, f), False
    for f in PAGE_CODE:
        yield os.path.join(HERE, f), True
    # (The rules the build also runs while working out the data: each bill's latest real step, for the list's "Latest
    # step" sort, build_data.py's real_steps(), 2026-11-28. A change to them redoes that, from its own cache.)
    for f in ("realsteps.js", "billfacts.js", "watchrules.js"):
        yield os.path.join(HERE, "lists_pages", f), False
    # The tab and home-screen icons, which build_data.py copies into each state's folder.
    for p in sorted(glob.glob(os.path.join(HERE, "static", "*"))):
        yield p, True
    # The fonts (site_fonts.py: their @font-face rules go in the pages' styles, the files in assets/fonts/).
    yield os.path.join(HERE, "site_fonts.py"), True
    # (Legislators' pages packed into data/people.json, 2026-12-09: only how the pages are written.)
    yield os.path.join(HERE, "person_pages.py"), True
    for p in sorted(glob.glob(os.path.join(HERE, "fonts", "*"))):
        yield p, True
    for s in sorted({state, "ny"}):
        for d, dirs, names in os.walk(os.path.join(HERE, "states", s)):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for n in sorted(names):
                yield os.path.join(d, n), d == os.path.join(HERE, "states", s) and n in PAGE_IN_STATE


def data_files(state):
    return [p for p, page in _all(state) if not page]


def page_files(state):
    return [p for p, page in _all(state) if page]


def digest(h, paths):
    for path in paths:
        h.update(os.path.relpath(path, HERE).encode() + b"\0")
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        h.update(b"\0")
    return h


if __name__ == "__main__":
    state = sys.argv[1]
    h = hashlib.sha256()
    h.update(f"{datetime.date.today()} {os.environ.get('SITE_BASE', '')} {os.environ.get('LAUNCHED', '0')}\0".encode())
    print(digest(h, [p for p, _ in _all(state)]).hexdigest())

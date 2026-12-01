"""The years every state keeps: the four calendar years before this one, and this one, but never before 2023.

    first_year() = max(2023, this year - 4)

2026: 2023-26 (and 2027's prefiled bills where a state lists them). 2027: 2023-27. 2028: 2024-28. A session is kept
when any of its years is in the window: a two-year session from its first year if that's odd (2023-24 is kept until
2029), and New Jersey's even-year sessions from the year before (2022-23 is kept until 2028). The floor is where the
site's data starts for nearly every state; states that already had older sessions (California, Illinois, Texas,
Washington and Ohio from 2021, Connecticut and Oregon from 2022, New Jersey from 2018, New York) keep them.

A fetch.py downloads the window; its converter shows whatever was downloaded. A year added back to the window (2023
for the states that kept only three years) must never mark the state incomplete: only the current session and the one
before it (the years the state had before the window grew) may hold a state off the site. An older session whose first
copy isn't finished is marked on its own (data/<state>/incomplete_<session>, `mark()`), and build_data.py leaves just
that session out (`shown()`) until a later run finishes it.
"""
import os
from datetime import date

FLOOR = 2023


def first_year(today=None):
    """The window's first calendar year."""
    return max(FLOOR, (today or date.today()).year - 4)


def years(today=None, ahead=0):
    """The window's calendar years, oldest first (ahead=1 adds next year, for prefiled bills)."""
    y = (today or date.today()).year
    return list(range(first_year(today), y + 1 + ahead))


def first_session(first_years_odd=True, today=None):
    """The first year of the oldest two-year session in the window: odd-year sessions (2023-24) by default, even-year
    ones (New Jersey's 2022-23) with first_years_odd=False."""
    f = first_year(today)
    return f if (f % 2 == 1) == first_years_odd else f - 1


def recent(year, today=None):
    """A year that may hold a state off the site while its first copy downloads: this year and last year. Older years
    (the ones the window added back) fill in without holding anything back."""
    return year >= (today or date.today()).year - 1


def opening(first_year, earlier, today=None):
    """A new session that may list no bills yet: one whose first year is this year or later (Maine's Legislature, which
    convenes in December, from then), while the state has an earlier session's copy (`earlier`: true when one is saved).
    Its list being empty or missing (opening day, before the first bills are numbered; an API that answers 400, 404 or
    500 for a session it hasn't set up) never holds the state off the site (2026-12-01): the converter shows it once it
    has bills, and the earlier session stays the main page until then (build_data.py's `_current()`). A session in its
    second year, or a state with nothing saved yet, still holds."""
    return first_year >= (today or date.today()).year and bool(earlier)


def _year(name, first_year=None):
    """A folder's or an entry's first calendar year: "2027", "2027-2028", 2027, or a legislature's number turned into
    its first year by `first_year` (Alaska's 35 -> 2027); None when it names no session ("members")."""
    digits = ""
    for ch in str(name):
        if not ch.isdigit():
            break
        digits += ch
    if len(digits) == 4:
        return int(digits)
    return first_year(int(digits)) if digits and first_year else None


def saved_before(data_dir, year, first_year=None):
    """Whether data_dir holds an earlier session's copy: a folder named for a session that began before `year`, with
    files in it."""
    try:
        names = os.listdir(data_dir)
    except OSError:
        return False
    for n in names:
        y = _year(n, first_year)
        path = os.path.join(data_dir, n)
        if y is not None and y < year and os.path.isdir(path) and any(os.scandir(path)):
            return True
    return False


def not_yet(undone, data_dir, first_year=None, today=None):
    """Of a run's list of what was never downloaded ("2027:list", "2027-2028:house", 2027, Alaska's "35:list" with
    `first_year`), leave out a new session's entries while an earlier session is saved (`opening()`): a session that has
    opened but lists no bills yet, or whose list the source doesn't serve yet, never holds the state off the site
    (2026-12-01). Its first bills show once a run reads them (build_data.py leaves a session with none out). Returns the
    rest; prints what it left out."""
    rest, left = [], []
    for u in undone:
        y = _year(str(u).split(":", 1)[0], first_year)
        if y is not None and opening(y, saved_before(data_dir, y, first_year), today):
            left.append(str(u))
        else:
            rest.append(u)
    if left:
        print(f"a new session not listed in full yet (never holds the state back): {' '.join(left)}", flush=True)
    return rest


def marker(data_dir, session):
    return os.path.join(data_dir, f"incomplete_{session}")


def mark(data_dir, session, missing):
    """Mark an older session whose first copy isn't finished (missing: a list of what's missing, or empty when done)."""
    path = marker(data_dir, session)
    if missing:
        os.makedirs(data_dir, exist_ok=True)
        with open(path, "w") as f:
            f.write((" ".join(missing) if isinstance(missing, (list, tuple, set)) else str(missing)) + "\n")
    elif os.path.exists(path):
        os.remove(path)


def shown(data_dir, sessions):
    """The sessions to build: those not marked as still downloading."""
    return [s for s in sessions if not os.path.exists(marker(data_dir, s))]


def settle(data_dir, undone, years, session_of=None):
    """Of a run's list of what was never downloaded ("2023:bills", "members"), the entries for years the window added
    back (not `recent()`) mark their session on its own (`mark()`), and the marks of the older years in `years` (the ones
    this run read through) are cleared once nothing of theirs is missing; a year a run didn't reach keeps its mark.
    Returns the rest, which may still hold the state off the site, less a new session's entries (`not_yet()`).
    `session_of` turns a year into the converter's session number (default: the year itself)."""
    session_of = session_of or (lambda y: y)
    old, rest = {}, []
    for u in undone:
        head = str(u).split(":", 1)[0]
        if head[:4].isdigit() and not recent(int(head[:4])):
            old.setdefault(session_of(int(head[:4])), []).append(str(u))
        else:
            rest.append(u)
    for s, missing in old.items():
        mark(data_dir, s, missing)
    for y in years:
        if not recent(y) and session_of(y) not in old:
            mark(data_dir, session_of(y), None)
    return not_yet(rest, data_dir)

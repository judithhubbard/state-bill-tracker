"""Chicago City Council terms (sessions), shared by fetch.py, convert.py and profile.py.

A term is four years from the inauguration in May after the city election (2019-23, 2023-27, 2027-31 ...); it's named
by its first year. An ordinance belongs to the term in which it was introduced; one not passed when the term ends is
filed. Inaugurations: May 20, 2019; May 15, 2023; then the third Monday of May every four years (Municipal Code 2-4-...
is the Council's to confirm: NOTES.md)."""
import datetime

STARTS = {2019: "2019-05-20", 2023: "2023-05-15"}


def inauguration(year):
    if year in STARTS:
        return STARTS[year]
    d = datetime.date(year, 5, 15)
    while d.weekday() != 0:
        d += datetime.timedelta(days=1)
    return d.isoformat()


def starts(until=None):
    """Every term's first year, through the one holding `until` (default: this year)."""
    until = until or datetime.date.today().year
    out = [2019]
    while out[-1] + 4 <= until:
        out.append(out[-1] + 4)
    return out


def term_of(day):
    """The term an action on `day` ("YYYY-MM-DD") falls in."""
    y = int(day[:4])
    for s in reversed(starts(y + 1)):
        if day >= inauguration(s):
            return s
    return 2015


def term_end(term):
    """The last day of a term: the day before the next inauguration."""
    nxt = datetime.date.fromisoformat(inauguration(term + 4))
    return (nxt - datetime.timedelta(days=1)).isoformat()

"""Milwaukee Common Council terms (sessions), shared by fetch.py, convert.py and profile.py (2026-12-25).

A term is four years from the third Tuesday in April of a presidential-election year, when the members elected that
April take office (the City Charter, s. 2-03 and Wis. Stat. 62.09(3)(a): "the third Tuesday in April"): 2020-04-21,
2024-04-16, next 2028-04-18. It's named by its first year (2024 is 2024-28). A file belongs to the term holding its
introduction date (MatterIntroDate): the Clerk's file numbers follow the Council's April-to-April year (files of
January 2024 are "23xxxx", of May 2024 "24xxxx"), not the calendar."""
import datetime

STARTS = {2016: "2016-04-19", 2020: "2020-04-21", 2024: "2024-04-16"}


def inauguration(year):
    if year in STARTS:
        return STARTS[year]
    d = datetime.date(year, 4, 1)
    while d.weekday() != 1:
        d += datetime.timedelta(days=1)
    return (d + datetime.timedelta(days=14)).isoformat()


def starts(until=None):
    """Every term's first year from 2020, through the one holding `until` (default: this year)."""
    until = until or datetime.date.today().year
    out = [2020]
    while out[-1] + 4 <= until:
        out.append(out[-1] + 4)
    return out


def term_of(day):
    """The term a day ("YYYY-MM-DD") falls in."""
    y = int(day[:4])
    for s in reversed(starts(y + 1)):
        if day >= inauguration(s):
            return s
    return 2016


def term_end(term):
    """The last day of a term: the day before the next inauguration."""
    nxt = datetime.date.fromisoformat(inauguration(term + 4))
    return (nxt - datetime.timedelta(days=1)).isoformat()

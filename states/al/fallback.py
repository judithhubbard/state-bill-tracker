"""Which copy a year of Alabama's bills comes from when the Legislature's own can't be refreshed (profile.py's SOURCE):
Open States' (openstates_source.py, the owner's choice of 2026-12-16) or LegiScan's (legiscan_source.py, the second
fallback). convert.py reads a year through this module; years with a finished official copy never come from either."""
from states.al import openstates_source as OPEN
from states.al import legiscan_source as LEGI

SOURCES = (OPEN, LEGI)


def _of(year):
    return next((m for m in SOURCES if m.uses(year)), None)


def uses(year):
    return _of(year) is not None


def years():
    return sorted(set(OPEN.years()) | set(LEGI.years()))


def load(year):
    return _of(year).load(year)


def fetched(year):
    m = _of(year)
    return m.fetched(year) if m else ""


def calendar(year, today=None):
    m = _of(year)
    return m.calendar(year, today) if m else {}


def forced(year):
    """Whether a --compare check is building the year (never written over the official year's files)."""
    return year in OPEN.FORCE or year in LEGI.FORCE

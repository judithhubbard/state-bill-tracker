"""Pretend it's another day (SBT_TODAY=2027-01-07), for a test run of the downloads on a branch: loaded before every
Python script when this folder is on PYTHONPATH. datetime.date.today(), datetime.datetime.now()/utcnow()/today() and
time.time() are moved by whole days; the time of day is kept. Never on main's runs (the January dry run, 2026-12-23)."""
import os

_T = os.environ.get("SBT_TODAY")
if _T:
    import datetime as _dt, time as _time
    _RD, _RDT = _dt.date, _dt.datetime
    _real_time = _time.time
    _OFF = _dt.timedelta(days=(_RD.fromisoformat(_T) - _RD.today()).days)

    class date(_RD):
        @classmethod
        def today(cls):
            d = _RD.fromtimestamp(_real_time()) + _OFF
            return cls(d.year, d.month, d.day)

    class datetime(_RDT):
        @classmethod
        def now(cls, tz=None):
            d = _RDT.now(tz) + _OFF
            return cls(d.year, d.month, d.day, d.hour, d.minute, d.second, d.microsecond, d.tzinfo)

        @classmethod
        def utcnow(cls):
            d = _RDT.utcnow() + _OFF
            return cls(d.year, d.month, d.day, d.hour, d.minute, d.second, d.microsecond)

        @classmethod
        def today(cls):
            return cls.now()

    _dt.date, _dt.datetime = date, datetime
    _S = _OFF.total_seconds()
    _lt, _gt, _sf = _time.localtime, _time.gmtime, _time.strftime
    _time.time = lambda: _real_time() + _S
    _time.localtime = lambda secs=None: _lt(_real_time() + _S if secs is None else secs)
    _time.gmtime = lambda secs=None: _gt(_real_time() + _S if secs is None else secs)
    _time.strftime = lambda fmt, t=None: _sf(fmt, _lt(_real_time() + _S) if t is None else t)

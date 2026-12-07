"""The day a history line's own words name (shared by the converters, 2026-12-06).

Several legislatures date a governor's line by the day it was entered (in the journal, the file, the clerk's list),
and write the day the governor acted in the line itself:
- Wisconsin: "Report approved by the Governor on 12-9-2025. 2025 Wisconsin Act 51", a line dated 12-10-2025.
- Oklahoma: "Approved by Governor 05/07/2026", a line dated 2026-05-11.
- Michigan: "APPROVED BY GOVERNOR 11/18/2025 11:40 AM", a line dated 2025-12-02 (the journal's day).
The site showed the line's date as the signing (the 2026-12-06 site check). `named_day()` gives the day the words name,
so a law's date is the governor's action, not the day it was written down. test/data_check.py fails when a law's date
differs from the governor's day its record names (docs/data-traps.md).
"""
import re
from datetime import date

MONTHS = {m: i + 1 for i, m in enumerate(("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"))}
_NUM = re.compile(r"(?<![\d/.-])(\d{1,2})[/-](\d{1,2})[/-](\d{4}|\d{2})(?![\d/-])")
_ISO = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")
_WORD = re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})\b", re.I)

# A governor's line: delivered, signed, vetoed, law without signature (each state's wording; matched case-insensitively).
GOVERNOR = re.compile(r"governor|without (?:the )?(?:governor'?s? )?signature|became law|vetoed|chaptered", re.I)


def _day(y, m, d):
    try:
        return date(y, m, d).isoformat()
    except ValueError:
        return ""


def days_in(text):
    """Every date written in a line's words, as "YYYY-MM-DD", in order."""
    out = []
    for m in _NUM.finditer(text or ""):
        y = int(m.group(3))
        out.append((m.start(), _day(y + 2000 if y < 100 else y, int(m.group(1)), int(m.group(2)))))
    for m in _ISO.finditer(text or ""):
        out.append((m.start(), _day(int(m.group(1)), int(m.group(2)), int(m.group(3)))))
    for m in _WORD.finditer(text or ""):
        out.append((m.start(), _day(int(m.group(3)), MONTHS[m.group(1).lower()[:3]], int(m.group(2)))))
    return [d for _, d in sorted(out) if d]


def named_day(text, line_day, before=120, after=60):
    """The day the line's words name, when it falls from `before` days before the line's own day to `after` days after
    it, else the line's own day. Before: a "Signed 12-9-2025" written down on the 10th. After: Oklahoma dates a
    governor's lines after the session's end by its last day ("Approved by Governor 06/14/2024" on 2024-05-30). A day
    far from the line's is some other event's (an effective date, a chapter's year) and is left alone."""
    if not line_day:
        return line_day
    try:
        base = date.fromisoformat(line_day[:10])
    except ValueError:
        return line_day
    for d in days_in(text):
        gap = (base - date.fromisoformat(d)).days
        if -after <= gap <= before:
            return d
    return line_day


def governor_day(text, line_day, **kw):
    """named_day() for a governor's line (delivered, signed, vetoed, without signature); other lines keep their day."""
    return named_day(text, line_day, **kw) if GOVERNOR.search(text or "") else line_day

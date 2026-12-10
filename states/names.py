"""People's names as the site writes them, shared by the build (build_data.py) and the light files (states/light.py)."""
import re

# A name written suffix first, "Jr. Donald S. Beyer": Congress's light files of 2015-2020 were made before
# states/us/convert.py's plain_name() (2026-12-09), from the official "Donald S. Beyer, Jr." turned round as "Last, First".
# Read as "Donald S. Beyer Jr.", the name its full sessions now give (the 114th-116th Congresses' files can't be made again
# here). test/data_check.py's check_name_suffix() FAILs on any left.
SUFFIX_FIRST = re.compile(r"^((?:Jr|Sr)\.?|II|III|IV) (.+)$")


def suffix_last(n):
    m = SUFFIX_FIRST.match(n) if isinstance(n, str) else None
    return f"{m.group(2)} {m.group(1)}" if m else n


def fix_light(body):
    """A light file's contents with its sponsors' names (and its parties' rows) written suffix last; the same dict."""
    for r in (body or {}).get("bills") or []:
        for v in r.get("vers") or []:
            if v.get("sponsor"):
                v["sponsor"] = suffix_last(v["sponsor"])
    for row in (body or {}).get("parties") or []:
        if isinstance(row, list) and len(row) > 1:
            row[1] = suffix_last(row[1])
    return body

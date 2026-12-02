"""Hawaii: the bill's status page on data.capitol.hawaii.gov, the Legislature's mirror for automated access (its IT's
permission, 2026-12-01; states/hi/capitol.py's server, read the same way and parsed by its parse_measure()). Hawaii's
site is built from Open States' copy for 2023-26, so this compares that with the Legislature's own page.

A two-year Legislature's bills are read at the second year's page (2026 for 2025-26), which should hold the whole
history; when the mirror has none (on 2026-12-01 it answered "measure not found" for every 2026 page, the 2026 bills and
the 2025 bills carried over alike, while 2024's and 2025's pages were there), the first year's page (its archive): a bill
decided there (an Act, a veto) is compared; any other is "unreachable", since its 2026 steps aren't on the mirror.
One or two requests a bill."""
import os, re, sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from states.hi import capitol as CAP  # noqa: E402
import accuracy as A  # noqa: E402

PACE = 3.0
HOST = "https://data.capitol.hawaii.gov"
# Lines the converter doesn't show as steps (hearing notices, first reading paperwork).
ROUTINE = re.compile(r"^Bill scheduled to be heard|^The committee\(?s?\)? on .* (?:will hold|has scheduled) a public "
                     r"(?:hearing|decision making)|^Received notice of|^Pending introduction|^Report adopted|"
                     r"^Received from (?:House|Senate)|^Notice of intent|Correction to Statement of Objections", re.I)


def page(ctx, kind, n, year):
    path = f"/session/measure_indiv.aspx?billtype={kind}&billnumber={n}&year={year}"
    text = ctx.get(HOST + path, headers={"Accept-Encoding": "gzip"}, timeout=120)
    if "MainContent_ListView1_measure_titleLabel" not in text and "MainContent_LinkButtonMeasure" not in text:
        return None, path
    return CAP.parse_measure(text, year, f"{kind}{n}"), path


def official(session, num, ctx):
    m = re.match(r"(HB|SB)(\d+)$", num)
    if not m:
        return None
    first, second = int(session), int(session) + 1
    years = [second, first] if second <= date.today().year else [first]
    for year in years:
        rec, path = page(ctx, m.group(1), m.group(2), year)
        if rec:
            break
    if not rec:
        if len(years) > 1:
            raise A.Gap(f"no page for {num} on data.capitol.hawaii.gov for {second} or {first}")
        return None
    lines = [[a["date"], a["description"]] for a in rec["actions"]]
    out = {"lines": lines, "url": HOST + path}
    if rec["capitol"].get("act"):
        out["stage"] = 5
    elif year != years[0] and not any(re.search(r"\bveto", w, re.I) for _, w in lines):
        raise A.Gap(f"only {year}'s page is on data.capitol.hawaii.gov; its {second} steps aren't")
    return out

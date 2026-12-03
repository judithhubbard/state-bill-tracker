#!/usr/bin/env python3
"""Maryland: each bill's Fiscal and Policy Note from the Department of Legislative Services (2026-12-03,
notes/fiscal-notes-survey.md).

The note is a PDF at an address made from the bill's number: https://mgaleg.maryland.gov/<year>RS/fnotes/bil_000<the
number's last digit>/hb0484.pdf (the site has no robots.txt: /robots.txt answers 404). The bill list (legislation.json)
doesn't say whether a note is up, so `main()` (fetch.py, on GitHub only) asks for each bill's note, 2 s apart, a few
minutes a run, this year's bills first, and keeps what it read in data/md/fiscalnotes_<year>.json: {"HB484": {"st": 200
or 404, "at": the day asked, "lm": the note's Last-Modified, "ver": its version line ("Third Reader - Revised"), "se": its
"State Effect:" paragraph, "bv": the bill's version (legislation.json's BillVersion, F/T/E) when read, "n": checks since
that changed, "since": the day it changed}}. Only notes read are linked.

DLS rewrites a note as the bill changes, at the same address ("First Reader", then "Third Reader - Revised", "Enrolled -
Revised"). A note is asked for again (If-Modified-Since: an unchanged note answers 304 with nothing to download) when
the bill's version in the bill list moves on (F -> T -> E), then 3, 10 and 30 days later (the revision can follow the
amendment by days); a bill with no note yet (404) is asked again after a week (two days in January to May). Once a
session's year is over (from July), its notes are read once and left alone.

The headline is read from the note's Fiscal Summary, its "State Effect:" paragraph, only when that paragraph is all one
plain statement:
  "None." / "The bill does not affect State finances."                    -> "No cost to the state"
  ("None." followed only by why: "The bill affects only Calvert County.", "Revenues are not affected.", nothing hedged)
  "The bill does not materially affect State finances." (or "operations or finances", "is not anticipated/expected to
  materially affect ...", "State finances are not anticipated to be materially affected.") -> "No significant cost to the state"
Anything more (a second sentence, "likely", a fund or agency named, a dollar figure) gets the link alone: the notes'
figures come with ranges, minimums and fiscal-year spreads, so no dollar line is written.
"""
import json, os, re, sys, subprocess, tempfile, time, urllib.error, urllib.request
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "md"))
SITE = "https://mgaleg.maryland.gov"
BY = "Department of Legislative Services"
KIND = "Fiscal and policy note"
AGENT = "statebilltracker.org data fetch"
TIP = ("The Fiscal Summary of the Department of Legislative Services’ fiscal and policy note, which says whether the bill "
       "affects State finances. The note is revised as the bill is amended.")
AGAIN = (0, 3, 10, 30)  # days after the bill's version changes that its note is asked for again

FIN = r"State (?:operations or finances|finances or operations|finances)"
NONE = re.compile(rf"(?:None|The bill does not affect {FIN})\.", re.I)
MINIMAL = re.compile(rf"(?:The bill (?:is not (?:anticipated|expected) to materially affect|does not materially affect) {FIN}|"
                     r"State (?:finances|operations and finances) are not (?:(?:anticipated|expected) to be )?materially affected)\.", re.I)
# "None." then only a word on why ("The bill affects only Calvert County.", "MSDE can meet the bill's reporting requirements
# using existing resources. Revenues are not affected."): no figure, no hedge, no change in spending or revenue.
NONE_THEN = re.compile(r"None\.\s+(?![^.]*\d)(?!.*\b(?:could|may|might|potential|potentially|likely|increase|decrease|"
                       r"indeterminate|minimal|minimally|significant|cost|costs|special fund|federal)\b).*", re.I)


def url(year, bill):
    """"HB484" -> .../2025RS/fnotes/bil_0004/hb0484.pdf"""
    m = re.fullmatch(r"([A-Z]{2})(\d+)", bill)
    n = f"{m.group(1).lower()}{int(m.group(2)):04d}"
    return f"{SITE}/{year}RS/fnotes/bil_000{n[-1]}/{n}.pdf"


def read(text):
    """A note's text (pdftotext -layout) -> {"ver": its version line, "se": its State Effect paragraph}."""
    out = {}
    m = re.search(r"FISCAL AND POLICY NOTE\s*\n\s*(.+)", text)
    if m:
        out["ver"] = re.sub(r"\s+", " ", m.group(1)).strip()[:60]
    m = re.search(r"(?m)^\s*State Effect:\s*(.*(?:\n(?!\s*\n)(?!\s*(?:Local|Small Business) Effect:).*)*)", text)
    if m:
        out["se"] = re.sub(r"\s+", " ", m.group(1)).strip()[:600]
    return out


def headline(se):
    se = (se or "").strip()
    if NONE.fullmatch(se) or NONE_THEN.fullmatch(se):
        return F.line("none")
    if MINIMAL.fullmatch(se):
        return F.line("minimal")
    return ""


def version(ver, bill):
    """"Third Reader - Revised" -> "as passed by the House" (the house the bill began in), "Enrolled" -> "as passed by
    the General Assembly", "First Reader" -> "as introduced"."""
    v = (ver or "").lower()
    if "enrolled" in v:
        return "as passed by the General Assembly"
    if "third reader" in v:
        return "as passed by the " + ("House" if bill.startswith("H") else "Senate")
    if "first reader" in v:
        return "as introduced"
    return ""


def path(year):
    return os.path.join(DATA, f"fiscalnotes_{year}.json")


def notes(session):
    have = F.load(path(session))
    out = {}
    for bill, r in have.items():
        if r.get("st") != 200:
            continue
        c = headline(r.get("se"))
        out[bill] = F.note(url(session, bill), BY, c, version(r.get("ver"), bill), TIP if c else "", KIND)
    return out


def _text(pdf):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
        tmp.write(pdf)
        tmp.flush()
        return subprocess.run(["pdftotext", "-layout", tmp.name, "-"], capture_output=True, text=True, timeout=60).stdout


def due(r, bv, year, today):
    """Whether a bill's note should be asked for now."""
    if not r:
        return True
    if year < today.year or (year == today.year and today.month >= 7):
        return r.get("st") != 200 and (today - date.fromisoformat(r["at"])).days >= 30 and r.get("tries", 0) < 3
    if r.get("st") != 200:
        return (today - date.fromisoformat(r["at"])).days >= (2 if today.month <= 5 else 7)
    if r.get("bv") != bv:
        return True
    n = r.get("n", len(AGAIN))
    return n < len(AGAIN) and (today - date.fromisoformat(r["since"])).days >= AGAIN[n]


def main(years, deadline, delay=2.0):
    """Each bill's note that's due (`due()`), this year's first, until deadline (a time.time())."""
    today = date.today()
    for year in years:
        try:
            bills = json.load(open(os.path.join(DATA, f"legislation_{year}RS.json")))
        except (OSError, ValueError):
            continue
        have = F.load(path(year))
        todo = []
        for b in bills:
            n = str(b.get("BillNumber") or "")
            if not re.fullmatch(r"[HS]B\d+", n):
                continue
            key = f"{n[:2]}{int(n[2:])}"
            r = have.get(key)
            if due(r, b.get("BillVersion"), year, today):
                # New bills and changed versions first, then the later checks, then bills with no note yet.
                todo.append((0 if not r or r.get("st") == 200 and r.get("bv") != b.get("BillVersion") else
                             1 if r.get("st") == 200 else 2, key, b.get("BillVersion")))
        todo.sort()
        done = 0
        for _, key, bv in todo:
            if time.time() > deadline:
                break
            r = dict(have.get(key) or {})
            headers = {"User-Agent": AGENT}
            if r.get("st") == 200 and r.get("lm"):
                headers["If-Modified-Since"] = r["lm"]
            try:
                with urllib.request.urlopen(urllib.request.Request(url(year, key), headers=headers), timeout=60) as resp:
                    pdf, lm = resp.read(), resp.headers.get("Last-Modified") or ""
                r.update(read(_text(pdf)), st=200, lm=lm)
            except urllib.error.HTTPError as e:
                if e.code == 404 and r.get("st") != 200:  # (a note read once and gone now keeps its last reading)
                    r = {"st": 404, "tries": r.get("tries", 0) + 1}
                elif e.code != 304:  # (304: unchanged)
                    print(f"  {key}: HTTP {e.code}", file=sys.stderr)
                    time.sleep(delay)
                    continue
            except Exception as e:  # noqa: BLE001  (a dropped connection: the next run tries again)
                print(f"  {key}: {type(e).__name__}", file=sys.stderr)
                time.sleep(delay)
                continue
            r["at"] = today.isoformat()
            if r.get("st") == 200:
                if r.get("bv") != bv:
                    r.update(bv=bv, n=1, since=today.isoformat())
                else:
                    r["n"] = r.get("n", 0) + 1
                if year < today.year or today.month >= 7 and year == today.year:
                    r["n"] = len(AGAIN)  # a finished session's note is final
            have[key] = r
            done += 1
            if done % 50 == 0:
                F._save(path(year), have)
            time.sleep(delay)
        F._save(path(year), have)
        print(f"{year} fiscal notes: {done} of {len(todo)} asked for now; {sum(1 for v in have.values() if v.get('st') == 200)} "
              f"read, {sum(1 for v in have.values() if headline(v.get('se')))} with a headline", flush=True)

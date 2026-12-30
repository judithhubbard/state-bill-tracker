#!/usr/bin/env python3
"""Oklahoma's enrolled measures as the Secretary of State files them (2026-12-18, the owner's): one JSON file,
https://execleg.sos.ok.gov/json/dataLegislation.json (about 4.9 MB, 14,271 entries since 2001), the list behind the
office's "Legislation" search page. Each entry is one measure filed with the office:

  {"LEG_BRANCH": "S", "LEG_DOCTYPE": "B", "LEG_DOCNUM": "0480", "LEG_CHAPTER": "0160", "LEG_DATE_SIGNED": "",
   "LEG_DATE_FILED": "05/14/2025", "LEGIS_LEGISLATURE": "60th", "LEGIS_YEAR": 2025, "LEGIS_SESSION": "1R",
   "LEG_DOCSUFFIX": "LWOS", ...}

LEG_DOCTYPE B bill, J joint resolution, C concurrent, R simple; LEGIS_SESSION "1R"/"2R" (the Legislature's first or
second regular session), "1S", "2S" ... (its extraordinary sessions, numbered as LegiScan's "2024 Fourth Special
Session" is the 59th's "4S"); LEG_CHAPTER the law's chapter in that year's session laws ("Chapter 160, O.S.L. 2025");
LEG_DOCSUFFIX a note: "" (signed), "LWOS" (law without signature), "VETO" (sometimes with its day: "VETO 04-23-24"),
"VETO-Override", "Pocket Veto", "LIV" (line-item veto), "SQ847" (a State Question, for the voters). The signed copy is
a scanned PDF at execleg.sos.ok.gov/documents/legislation/<60th>/<2025>/<1R>/<SB>/<0480>.pdf (`pdf()`).

What it's used for (convert.py, `Oklahoma.settle_lines()`):
- Each law's chapter, filed on the day the office received it: "Chapter 160, O.S.L. 2025 (filed with the Secretary of
  State 05/14/2025)".
- The governor's action where LegiScan's copy has none (its copy can stop days short; Open States' lines come first):
  signed, without signature, vetoed, pocket veto, line-item veto, and a veto overridden.
- A check (test/data_check.py through convert.py's `official_counts()`): laws and vetoes per Legislature against it.
Not used where the two disagree on the route: on 2026-12-18 the file called five laws of 2025-26 "LWOS" that LegiScan
shows "Approved by Governor" (SB 480, SB 418, SB 657 of 2025; HB 3372, HB 4321 of 2026), and SB 480's signed copy
carries the governor's signature ("Approved by the Governor ... this 14th day of May, 2025"); nor are its signing
dates (LEG_DATE_SIGNED is often the day the office received it: HB 1122 of 2025, signed May 3, "05/05/2025"; and
some are mistyped: "05/06/205").

robots.txt (Cloudflare's managed file, read 2026-12-18): "User-agent: * ... Allow: /" with "Content-Signal:
search=yes,ai-train=no,use=reference" and a list of AI crawlers barred by name, then a closing "User-agent: * /
Disallow: /" (the site's own file after Cloudflare's lines; under RFC 9309 the two groups for "*" merge and the Allow
wins). The owner approved reading the file (2026-12-18); nothing here trains anything.
Read again 2026-12-30: the closing "Disallow: /" is gone (Cloudflare's "User-agent: * / Allow: /" alone), and the
daily download is back in the LegiScan job's run (the owner's "ok, go ahead").

Read at most once a day, and only when it changed (the server gives an ETag and Last-Modified: a 304 costs nothing),
into data/ok/sos/legislation.json (the ETag, Last-Modified and the last try in data/ok/sos/file_times.json, which
state_hash.py leaves out of the build's key, so a daily check that finds nothing new rebuilds nothing); a failure, or a
file that doesn't look like the list, keeps the last copy. Never holds the run back.
Usage: python3 states/ok/sos.py            (download if a day has passed)
       python3 states/ok/sos.py --show HB1122 2025
"""
import json, os, re, sys, time, urllib.error, urllib.request

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ok"))
PATH = os.path.join(DATA, "sos", "legislation.json")
META = os.path.join(DATA, "sos", "file_times.json")
URL = "https://execleg.sos.ok.gov/json/dataLegislation.json"
PDF = "https://execleg.sos.ok.gov/documents/legislation/{leg}/{year}/{sess}/{branch}{type}/{num}.pdf"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DAY = 20 * 3600  # (the job runs every 2 hours: once in about a day)
KEYS = {"LEG_BRANCH", "LEG_DOCTYPE", "LEG_DOCNUM", "LEG_CHAPTER", "LEGIS_YEAR", "LEGIS_SESSION"}


def _meta():
    try:
        return json.load(open(META))
    except (OSError, ValueError):
        return {}


def fetch():
    """Download the file if a day has passed since the last try and it changed. Prints one line."""
    m = _meta()
    if os.path.exists(PATH) and time.time() - m.get("tried", 0) < DAY:
        return
    head = {"User-Agent": AGENT}
    if os.path.exists(PATH):
        if m.get("etag"):
            head["If-None-Match"] = m["etag"]
        if m.get("modified"):
            head["If-Modified-Since"] = m["modified"]
    m["tried"] = int(time.time())
    try:
        with urllib.request.urlopen(urllib.request.Request(URL, headers=head), timeout=120) as r:
            body, etag, modified = r.read(), r.headers.get("ETag"), r.headers.get("Last-Modified")
    except urllib.error.HTTPError as e:
        if e.code == 304:
            print("Secretary of State's legislation list: unchanged")
        else:
            print(f"Secretary of State's legislation list: HTTP {e.code}; kept the last copy")
        _save_meta(m)
        return
    except Exception as e:  # noqa: BLE001 (kept the last copy)
        print(f"Secretary of State's legislation list: not read ({type(e).__name__}); kept the last copy")
        _save_meta(m)
        return
    try:
        rows = json.loads(body.decode("utf-8-sig"))
        ok = isinstance(rows, list) and len(rows) > 10000 and all(KEYS <= set(x) for x in rows[:50])
    except ValueError:
        ok = False
    if not ok:
        print("Secretary of State's legislation list: not the list it was; kept the last copy")
        _save_meta(m)
        return
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH + ".tmp", "wb") as f:
        f.write(body)
    os.replace(PATH + ".tmp", PATH)
    m.update({"etag": etag, "modified": modified, "read": int(time.time()), "entries": len(rows)})
    _save_meta(m)
    print(f"Secretary of State's legislation list: read ({len(rows)} entries)")


def _save_meta(m):
    os.makedirs(os.path.dirname(META), exist_ok=True)
    json.dump(m, open(META + ".tmp", "w"))
    os.replace(META + ".tmp", META)


_INDEX = None


def number(x):
    """"SB480", "HJR1017" (the records' numbers) for an entry, or None for resolutions that aren't joint."""
    t = {"B": "B", "J": "JR"}.get(x.get("LEG_DOCTYPE"))
    n = re.sub(r"\D", "", str(x.get("LEG_DOCNUM") or ""))
    if not t or not n or x.get("LEG_BRANCH") not in ("H", "S"):
        return None
    return f"{x['LEG_BRANCH']}{t}{int(n)}"


def index():
    """{(year, session code, "SB480"): [entries]}, from the saved copy ({} when there's none)."""
    global _INDEX
    if _INDEX is None:
        _INDEX = {}
        try:
            rows = json.load(open(PATH, encoding="utf-8-sig"))
        except (OSError, ValueError):
            rows = []
        for x in rows if isinstance(rows, list) else []:
            n = number(x)
            if n and str(x.get("LEGIS_YEAR") or "").isdigit():
                _INDEX.setdefault((int(x["LEGIS_YEAR"]), str(x.get("LEGIS_SESSION") or "").upper(), n), []).append(x)
    return _INDEX


def day(d):
    """"5/6/2026" or "05/06/2026" -> "2026-05-06"; "" for a blank or mistyped day ("05/06/205")."""
    m = re.fullmatch(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})\s*", d or "")
    if not m:
        return ""
    try:
        import datetime
        return datetime.date(int(m.group(3)), int(m.group(1)), int(m.group(2))).isoformat()
    except ValueError:
        return ""


def kind(x):
    """What the entry says happened: "signed", "nosign", "veto", "pocket", "override", "liv" (a line-item veto, the
    rest law), "ballot" (a State Question), or None."""
    s = re.sub(r"\s+", " ", str(x.get("LEG_DOCSUFFIX") or "")).strip().lower()
    if "pocket" in s:
        return "pocket"
    if re.search(r"overri[dc]e", s):
        return "override"
    if s.startswith("liv") or "line item" in s:
        return "liv"
    if re.match(r"veto|v$", s):
        return "veto"
    if s in ("lwos", "lws"):
        return "nosign"
    if re.match(r"sq ?\d", s):
        return "ballot"
    if chapter(x):
        return "signed"
    return None


def veto_day(x):
    """The veto's own day where the note gives it ("VETO 04-23-24"), else ""."""
    m = re.search(r"(\d{1,2})-(\d{1,2})-(\d{2})\b", str(x.get("LEG_DOCSUFFIX") or ""))
    return day(f"{m.group(1)}/{m.group(2)}/20{m.group(3)}") if m else ""


def chapter(x):
    c = re.sub(r"\D", "", str(x.get("LEG_CHAPTER") or ""))
    return int(c) if c and int(c) > 0 else None


def pdf(x):
    return PDF.format(leg=x.get("LEGIS_LEGISLATURE"), year=x.get("LEGIS_YEAR"), sess=x.get("LEGIS_SESSION"),
                      branch=x.get("LEG_BRANCH"), type=x.get("LEG_DOCTYPE"), num=x.get("LEG_DOCNUM"))


ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6}


def entries_for(b, num):
    """The entries for LegiScan bill b (its record number num): a regular session's bill in either year of its
    Legislature ("1R" or "2R"), a special session's in its own ("2024 Fourth Special Session" -> 2024, "4S")."""
    s = b.get("session") or {}
    year = int(s.get("year_start") or 0)
    idx = index()
    if not idx or not year:
        return []
    odd = year if year % 2 else year - 1  # (the Legislature's years; its extraordinary sessions are numbered within it)
    if int(s.get("special") or 0):
        m = re.search(r"\b(first|second|third|fourth|fifth|sixth|\d)(?:st|nd|rd|th)?\s+(?:special|extraordinary)", s.get("session_name") or "", re.I)
        if not m:
            return []
        k = int(m.group(1)) if m.group(1).isdigit() else ORDINALS[m.group(1).lower()]
        return [x for y in (odd, odd + 1) for x in idx.get((y, f"{k}S", num), [])]
    return [x for y in (odd, odd + 1) for c in ("1R", "2R") for x in idx.get((y, c, num), [])]


def counts(first_year):
    """{"laws": n, "vetoes": n, "pocket": n, "overrides": n} for the bills of a Legislature's regular sessions (both
    years), by the file. A law: an entry with a chapter (signed, without signature, over a veto, line-item veto). A veto
    standing: a veto with no later override entry for the same bill."""
    out = {"laws": 0, "vetoes": 0, "pocket": 0, "overrides": 0}
    by_bill = {}
    for (y, c, n), xs in index().items():
        if y in (first_year, first_year + 1) and c.endswith("R") and n[1] == "B":
            by_bill.setdefault(n, []).extend(xs)
    for n, xs in by_bill.items():
        ks = {kind(x) for x in xs}
        if any(chapter(x) for x in xs):
            out["laws"] += 1
            out["overrides"] += "override" in ks
        elif ks & {"veto", "pocket"}:
            out["vetoes"] += 1
            out["pocket"] += "pocket" in ks
    return out


if __name__ == "__main__":
    if sys.argv[1:2] == ["--show"]:
        n, y = sys.argv[2], int(sys.argv[3])
        for (yy, c, nn), xs in sorted(index().items()):
            if nn == n and yy in (y, y + 1):
                for x in xs:
                    print(yy, c, kind(x), chapter(x), x.get("LEG_DATE_SIGNED"), x.get("LEG_DATE_FILED"), x.get("LEG_DOCSUFFIX"), pdf(x))
        sys.exit(0)
    try:
        fetch()
    except Exception as e:  # noqa: BLE001
        print(f"Secretary of State's legislation list: failed ({type(e).__name__}: {e})")
    sys.exit(0)

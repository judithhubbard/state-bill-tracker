#!/usr/bin/env python3
"""Rhode Island's law numbers and enactment days from the Law Revision Office's lists (the owner's approval, 2026-12-18),
on the General Assembly's file server (webserver.rilegislature.gov, no robots.txt):

- Public laws: /Lawrevision/plshort/pl<yyyy>bil.htm, one row a chapter in bill order: "CHAPTER NUMBER", "BILL NUMBER" with
  its version ("H5017A", "H6207Aaa", "S0022"), "TITLE", "ENACTMENT DATE" ("06/26/25"), each linked to the chapter's
  own page, /PublicLaws/law25/law25297.htm, whose head says "Chapter 297 2025 -- H 5017 SUBSTITUTE A Enacted 06/26/2025".
- Local acts (town charters and bonds, fire districts, charters restored, solemnizations of marriage):
  /Lawrevision/localact/act<yyyy>bil.htm, the same columns with "ACT NUMBER" (numbered on their own from 1), each linked
  to /PublicLaws/law25/acts25/act25030.htm ("LA 030 2025 -- H 6086 Enacted 07/05/2025").
- (Vetoes: /Lawrevision/veto<yyyy>.htm; 2025's is an empty form on 2026-12-18, so it isn't read.)

The lists are typed by hand and have slips (2026-12-18): a row with another bill's number (2025's chapter 334 "S0983aa"
is S 893, chapter 336 "S1143" is S 1142, chapter 237 "H6086A" is H 6066 (local act 30 is H 6086); 2026's chapters 75 and
76 both "H8230": 75 is S 2994), a row with no date or another year's (2026's chapter 389, S 2633, "06/19/27"; 14,
S 2147, "04/20/16"), a link to another chapter's page (2025's 220 links law25230.htm: the page is found by the number,
never the link), a chapter left out (2024's 81, H 7427). So a row is checked on the chapter's own page when it's in
doubt: its bill is listed twice, its date is missing or of another year, a number is missing between 1 and the
highest, or LegiScan's copy of its bill never reached the governor (no transmittal, signature, law-without-signature or
veto line). Each page is read once (a page not there is asked again a week later), 2 s apart; about 10 a year. The
page's bill and day then win over the row's.

Each identical House and Senate bill is its own chapter (both versions go to the governor): the converter's one record for
a pair carries both numbers ("chapter2").

When: each year of the window (states/window.py); this calendar year's lists once a day (laws are enacted from January to
July, and a veto overridden later, H 7183 / S 2260 of 2026 on 2026-12-01, gets its chapter then), an earlier year's once
more after its year ended, then never. A failed read keeps the last copy. Into data/ri/laws_raw.json:
{"2025": {"public": [["297", "H5017A", "Power wheelchair ...", "2025-06-26", "law25/law25297.htm"], ...], "local": [...],
"read": "2026-12-18"}, "pages": {"law25/law25334.htm": {"bill": "S893", "date": "2025-07-01", "read": "2026-12-18"}}}.
Usage: python3 states/ri/laws.py [--force]   (runs in the LegiScan job after legiscan.py)
"""
import html, json, os, re, sys, time, urllib.error, urllib.request
from datetime import date, timedelta

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import window as W
from states.ri import profile as P

PATH = os.path.join(P.DATA, "laws_raw.json")
BASE = "https://webserver.rilegislature.gov"
LISTS = {"public": "/Lawrevision/plshort/pl{y}bil.htm", "local": "/Lawrevision/localact/act{y}bil.htm"}
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
# "H5017A", "H6207Aaa", "S1155aa", "SS0318A" (2025's list: S 318).
BILL = re.compile(r"^([HS])S?\s*0*(\d+)", re.I)
# A line of LegiScan's (or Open States') history saying the bill reached the governor.
GOVERNOR = re.compile(r"transmitted to governor|signed by governor|effective without governor|vetoed by governor|"
                      r"governor'?s veto|notwithstanding", re.I)
RETRY_DAYS = 7
_last = [0.0]


def get(u):
    """The page's text; None when it isn't there (404); False when the read failed."""
    wait = 2 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": AGENT}), timeout=60) as r:
            return r.read().decode("cp1252", errors="replace")
    except urllib.error.HTTPError as e:
        print(f"ri laws: {u}: {e}", file=sys.stderr)
        return None if e.code == 404 else False
    except Exception as e:  # (a failed read keeps the last copy)
        print(f"ri laws: {u}: {e}", file=sys.stderr)
        return False
    finally:
        _last[0] = time.time()


def day(s):
    """"06/26/25", "1/30/25", "06/26/2025" -> "2025-06-26"; "" when it isn't a date."""
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$", (s or "").strip())
    if not m:
        return ""
    y = int(m.group(3))
    y = y + 2000 if y < 100 else y
    try:
        return date(y, int(m.group(1)), int(m.group(2))).isoformat()
    except ValueError:
        return ""


def bill_number(s):
    """"H5017A" -> "H5017", "SS0318A" -> "S318", "S 0893" -> "S893"."""
    m = BILL.match((s or "").strip())
    return f"{m.group(1).upper()}{m.group(2)}" if m else ""


def page_path(year, kind, num):
    yy = f"{year % 100:02d}"
    return f"law{yy}/law{yy}{int(num):03d}.htm" if kind == "public" else f"law{yy}/acts{yy}/act{yy}{int(num):03d}.htm"


def parse(text, year, kind):
    """The list's rows: [[number, bill with version, title, day, page]], the header left out. The page from the number,
    not the row's link (2025's chapter 220 links chapter 230's page)."""
    t = re.sub(r"(?is)<style.*?</style>", "", text)
    out = []
    for r in re.findall(r"(?is)<tr.*?</tr>", t):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c))).strip()
                 for c in re.findall(r"(?is)<td.*?</td>", r)]
        if len(cells) >= 4 and re.match(r"\d+$", cells[0]) and BILL.match(cells[1]):
            out.append([cells[0], cells[1], cells[2], day(cells[3]), page_path(year, kind, cells[0])])
    return out


def parse_page(text):
    """A chapter's page -> {"bill": "S893", "date": "2025-07-01"}, or {} when its head doesn't say."""
    t = re.sub(r"(?is)<(style|title)\b.*?</\1>", "", text)
    s = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))[:3000]
    m = re.search(r"\b(?:19|20)\d\d -- ([HS]) ?0*(\d+)\b.*?\bEnacted (\d{1,2}/\d{1,2}/\d{4})", s)
    return {"bill": f"{m.group(1)}{m.group(2)}", "date": day(m.group(3))} if m else {}


def governor_bills(year):
    """{bill number: whether LegiScan's copy reached the governor} for the year's regular session, or None when it isn't
    downloaded."""
    from states import legiscan_convert as L
    from states.ri.convert import RULES
    folder = RULES.session_folders().get(year)
    if not folder:
        return None
    return {L.number(b.get("bill_number") or ""): any(GOVERNOR.search(L.text(a.get("action"))) for a in b.get("history") or [])
            for b in L.bills(folder)}


def doubtful(rows, year, gov):
    """The rows to check on their own pages: [(kind, row)]. rows: {"public": [...], "local": [...]}; gov: governor_bills()."""
    seen = {}
    for kind in ("public", "local"):
        for r in rows.get(kind) or []:
            seen.setdefault(bill_number(r[1]), []).append(r)
    out = []
    for kind in ("public", "local"):
        for r in rows.get(kind) or []:
            n = bill_number(r[1])
            if len(seen[n]) > 1 or r[3][:4] != str(year) or (gov is not None and not gov.get(n)):
                out.append((kind, r))
    return out


def gaps(rows, year, kind):
    """The pages of numbers missing from a list between 1 and its highest."""
    nums = {int(r[0]) for r in rows}
    return [page_path(year, kind, i) for i in range(1, max(nums, default=0)) if i not in nums]


def due(entry, year, today):
    """Whether a year's lists should be read today."""
    read = (entry or {}).get("read") or ""
    if not read:
        return True
    if year >= today.year:
        return read < today.isoformat()
    return read[:4] <= str(year)  # (once more after its year ended)


def main(argv):
    force = "--force" in argv
    today = date.today()
    try:
        cache = json.load(open(PATH))
    except (OSError, ValueError):
        cache = {}
    pages = cache.setdefault("pages", {})
    for y in W.years(today):
        entry = cache.get(str(y)) or {}
        if force or due(entry, y, today):
            got = {}
            for kind, path in LISTS.items():
                text = get(BASE + path.format(y=y))
                rows = parse(text, y, kind) if text else []
                if rows:
                    got[kind] = rows
            if got:
                entry = cache[str(y)] = {**entry, **got, "read": today.isoformat()}
                print(f"ri laws: {y}: {len(entry.get('public') or [])} public laws, {len(entry.get('local') or [])} local acts",
                      file=sys.stderr)
        # The rows in doubt and the missing numbers, each page once (one not there yet, again a week later).
        ask = [page_path(y, kind, r[0]) for kind, r in doubtful(entry, y, governor_bills(y))] + \
            [p for kind in LISTS for p in gaps(entry.get(kind) or [], y, kind)]
        for p in dict.fromkeys(ask):
            old = pages.get(p) or {}
            if old.get("bill") or (old.get("none") and old["none"] > (today - timedelta(days=RETRY_DAYS)).isoformat()):
                continue
            text = get(f"{BASE}/PublicLaws/{p}")
            if text is False:
                continue
            facts = parse_page(text) if text else {}
            pages[p] = {**facts, "read": today.isoformat()} if facts else {"none": today.isoformat()}
            print(f"ri laws: {p}: {facts or 'nothing'}", file=sys.stderr)
    os.makedirs(P.DATA, exist_ok=True)
    json.dump(cache, open(PATH, "w"), ensure_ascii=False)
    return 0


_READ = None


def read():
    """{year: [{"num": 297, "kind": "public" or "local", "bill": "H5017" (the page's where read), "listed": "H5017A",
    "date": "2025-06-26", "page": bool (checked on its page), "title": ...}]}: each chapter and local act, including the
    numbers the list left out that their pages fill in."""
    global _READ
    if _READ is None:
        try:
            raw = json.load(open(PATH))
        except (OSError, ValueError):
            raw = {}
        pages = raw.get("pages") or {}
        _READ = {}
        for y, e in raw.items():
            if not re.match(r"\d{4}$", y):
                continue
            out = _READ.setdefault(int(y), [])
            for kind in ("public", "local"):
                rows = e.get(kind) or []
                for num, listed, title, d, _ in rows:
                    pg = pages.get(page_path(int(y), kind, num)) or {}
                    # (A row's date of another year is a slip: held until the page gives the day.)
                    out.append({"num": int(num), "kind": kind, "bill": pg.get("bill") or bill_number(listed), "listed": listed,
                                "date": pg.get("date") or (d if d[:4] == y else ""), "page": bool(pg.get("bill")), "title": title})
                for p in gaps(rows, int(y), kind):
                    pg = pages.get(p) or {}
                    if pg.get("bill"):
                        out.append({"num": int(re.search(r"(\d{3})\.htm$", p).group(1)), "kind": kind, "bill": pg["bill"],
                                    "listed": "", "date": pg.get("date") or "", "page": True, "title": ""})
    return _READ


def applied(year, gov):
    """The chapters to put on the year's bills: ({bill number: [entry, ...]}, [entries held back]). An entry is used when
    its page settled it, or when its bill is listed once, with a day, and LegiScan's copy (gov: governor_bills()-like
    {number: reached the governor}) has it reaching the governor; the rest wait for their pages (laws.py's next run)."""
    rows = read().get(year) or []
    count = {}
    for e in rows:
        count[e["bill"]] = count.get(e["bill"], 0) + 1
    use, held = {}, []
    for e in rows:
        if e["page"] or (count[e["bill"]] == 1 and e["date"] and gov.get(e["bill"])):
            use.setdefault(e["bill"], []).append(e)
        else:
            held.append(e)
    return use, held


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

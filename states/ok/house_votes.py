#!/usr/bin/env python3
"""The Oklahoma House's own roll calls, floor and committee, from its older website, former.okhouse.gov (2026-12-18, the
owner's; no robots.txt there: /robots.txt answers 404). LegiScan's House votes are copies, some missing (a roll
call its description hides, a vote its history has no step for): convert.py's `house_roll_calls()` puts the House's own
names and tallies on the votes both have and adds the ones the records lack (states/ok/NOTES.md: in the samples of
2026-12-18 every vote both had agreed).

- Floor: one plain-text file per roll call, numbered through the Legislature from 1 (the 60th's, 2025-26, ran to 1971):
  https://former.okhouse.gov/60LEG/OKH01963.TXT. A header (the session, "60th Oklahoma Legislature"), the measure, its
  author and title, the question ("THIRD / READING", "FOURTH / READING", "VETO / OVERRIDE", "EMERGENCY", "TABLE /
  AMENDMENT" ...) and result, the tallies ("YEAS: 92", "NAYS: 0", "EXC : 7", "C/P : 0") with "RCS# 1963", the day and
  time, then the members by how they voted, four to a line ("West (J)", "Caldwell (C)", "Crosswhite Hader", "Mr.
  Speaker"). The index, Legislation/ShowVotes.aspx, lists the newest first.
- Committee: the same, numbered within each committee's folder: https://former.okhouse.gov/60LEG/COMMVOTES/ADMNRUL/
  OKH00067.TXT ("Administrative Rules Committee", "2025-26", the motion "DO PASS AS AMENDED BY CS" and result). The
  folders aren't listed (403): the index, Committees/ShowVotes.aspx, gives each vote's folder and file, newest first,
  20 a page, one year at a time (an ASP.NET page: the year and the next page are form posts).

Kept in data/ok/house_votes/<NN>.json.gz per Legislature: {"floor": {"1963": text}, "comm": {"ADMNRUL/67": text},
"listed": {"ADMNRUL/67": [day, committee, bill, motion, tally]}, "floor_top": n, "missing": [...]} (and when each index
was last looked at in data/ok/house_votes/file_times.json, left out of the build's key): each
file read once (a roll call doesn't change), newest Legislature first, paced (PAUSE seconds apart) and stopped after
--minutes. The first fill (about 4,000 floor and 3,000 committee files for 2023-26) takes several runs; then each run
reads what's new: the floor's next numbers (the index's newest number tells how far) and the committee index's first
pages until one holds only files already read. Out of session (June to January), at most once a day.

The site is the House's "former" one (www.okhouse.gov is the new one, with no roll calls yet): it may be retired. A
failure (a site gone, a page changed) keeps what was read and never holds the run back; the converter uses whatever is
saved.
Usage: python3 states/ok/house_votes.py [--minutes N] [--max N]
       python3 states/ok/house_votes.py --show 60 floor 1963     (a saved file, parsed)
"""
import gzip, html, http.cookiejar, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA = os.path.join(HERE, "data", "ok", "house_votes")
BASE = "https://former.okhouse.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
PAUSE = 1.5
FIRST = 2023  # the first year read (the site's window: states/window.py's first year since 2023)
OFF_SEASON = 20 * 3600  # out of session, look for new roll calls about once a day
IN_SEASON = 100 * 60


def legislature(year):
    """2025 or 2026 -> 60."""
    return 60 + (year - 2025) // 2 if year >= 2025 else 59 - (2024 - year) // 2


def years_of(leg):
    first = 2025 + 2 * (leg - 60)
    return first, first + 1


# ---- reading the saved copies -------------------------------------------------------------------------------------

def path(leg):
    return os.path.join(DATA, f"{leg}.json.gz")


_CACHE = {}
TIMES = os.path.join(DATA, "file_times.json")  # when each index was last looked at: {leg: {...}} (state_hash.py leaves
# files of this name out of the build's key, so a look that finds nothing new rebuilds nothing)


def _times():
    try:
        return json.load(open(TIMES))
    except (OSError, ValueError):
        return {}


def load(leg):
    if leg not in _CACHE:
        try:
            _CACHE[leg] = json.load(gzip.open(path(leg), "rt", encoding="utf-8"))
        except (OSError, ValueError, EOFError):
            _CACHE[leg] = {}
        old = _CACHE[leg].pop("read", {})  # (the first copies kept the index times inside)
        for k, v in (("floor", {}), ("comm", {}), ("listed", {}), ("missing", []),
                     ("walked", {k: v for k, v in old.items() if "walked" in k})):
            _CACHE[leg].setdefault(k, v)
    return _CACHE[leg]


_LOOKED = None


def looked(leg):
    """{"floor2026": time, ...}: when each year's index was last looked at (the downloader's own; the build never
    reads it)."""
    global _LOOKED
    if _LOOKED is None:
        _LOOKED = _times()
    return _LOOKED.setdefault(str(leg), {})


def save(leg):
    """The Legislature's file, written only when what it holds changed (gzip's own time left out, so the same content
    is the same bytes), and the index times."""
    os.makedirs(DATA, exist_ok=True)
    d = _CACHE[leg]
    body = json.dumps(d, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    try:
        same = gzip.open(path(leg)).read() == body
    except (OSError, EOFError):
        same = False
    if not same:
        with open(path(leg) + ".tmp", "wb") as f:
            with gzip.GzipFile(fileobj=f, mode="wb", mtime=0) as g:
                g.write(body)
        os.replace(path(leg) + ".tmp", path(leg))
    if _LOOKED is not None and _LOOKED != _times():
        json.dump(_LOOKED, open(TIMES + ".tmp", "w"), sort_keys=True)
        os.replace(TIMES + ".tmp", TIMES)


NAME_COLS = re.compile(r"\S(?:\S| (?=\S))*")  # names hold single spaces ("Crosswhite Hader", "Mr. Speaker")
GROUPS = {"YEAS": "Y", "NAYS": "N", "EXCUSED": "E", "CONSTITUTIONAL PRIVILEGE": "C", "VACANCY": None}


def parse(text, committee=False):
    """A roll call file -> {"bill", "motion", "result", "yea", "nay", "exc", "cp", "rcs", "date", "time", "session",
    "committee", "names": {name: "Y"/"N"/"E"/"C"}} or None. Names as the House writes them."""
    if not text or "YEAS:" not in text:
        return None
    lines = text.replace("\r", "").split("\n")
    out = {"committee": None, "session": None, "names": {}}
    i = next((k for k, ln in enumerate(lines) if re.match(r"\s*YEAS:\s*\d+\s+RCS#", ln)), None)
    if i is None:
        return None
    # The header: "OKLAHOMA HOUSE OF REPRESENTATIVES", the session ("Second Regular Session", "60th Oklahoma
    # Legislature"), or for a committee its name and the Legislature's years ("2025-26"; the Joint Committee on
    # Appropriations and Budget's files have no House line).
    nonblank = [ln for ln in lines[:i] if ln.strip()]
    head_n = next((k + 1 for k, ln in enumerate(nonblank) if re.search(r"Oklahoma Legislature\s*$|^\s*\d{4}-\d{2}\s*$", ln)), 3)
    head = [ln.strip() for ln in nonblank[:head_n] if not re.search(r"House of Representatives", ln, re.I)]
    if committee:
        out["committee"] = head[0] if head else None
        out["session"] = head[-1] if len(head) > 1 else None
    else:
        out["session"] = head[0] if head else None
    # The measure block: the lines between the header and the tallies.
    block = nonblank[head_n:]
    width = 33 if committee else 20  # where the title / result column starts after the 4-space margin
    left = [ln[4:4 + width].strip() for ln in block]
    right = [ln[4 + width:].strip() for ln in block]
    m = re.match(r"([A-Z]{2,4})\s*0*(\d+)\b", left[0]) if left else None
    out["bill"] = f"{m.group(1)}{int(m.group(2))}" if m else (left[0] if left else "")
    # The question: the last block's left words (after the author line(s)), its result on its first line's right.
    q = [k for k, ln in enumerate(block) if re.search(r"\b(?:PASSED|FAILED|ADOPTED|CARRIED|LOST|NOT ADOPTED|SUSTAINED)\b", right[k])]
    if q:
        k = q[-1]
        out["result"] = right[k]
        words = [left[k]] + [left[j] for j in range(k + 1, len(block)) if left[j] and not right[j]]
        out["motion"] = " ".join(w for w in words if w)
    else:
        out["result"], out["motion"] = "", ""
    tally = "\n".join(lines[i:i + 6])
    num = lambda rx: int(m.group(1)) if (m := re.search(rx, tally)) else 0
    out["yea"], out["nay"] = num(r"YEAS:\s*(\d+)"), num(r"NAYS:\s*(\d+)")
    out["exc"], out["cp"] = num(r"EXC\s*:\s*(\d+)"), num(r"C/P\s*:\s*(\d+)")
    out["rcs"] = num(r"RCS#\s*(\d+)")
    d = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", tally)
    out["date"] = f"{d.group(3)}-{int(d.group(1)):02d}-{int(d.group(2)):02d}" if d else ""
    t = re.search(r"\b(\d{1,2}:\d{2}(?::\d{2})?\s*[AP]M)\b", tally)
    out["time"] = t.group(1) if t else ""
    group = None
    for ln in lines[i + 5:]:
        g = re.match(r"\s*(YEAS|NAYS|EXCUSED|CONSTITUTIONAL PRIVILEGE|VACANCY):\s*\d+", ln)
        if g:
            group = GROUPS[g.group(1)]
            continue
        if group is None or not ln.strip():
            continue
        for name in NAME_COLS.findall(ln):
            out["names"][name.strip()] = group
    return out


def votes(leg):
    """[(kind "F"/"C", key, parsed)] of a Legislature's saved files."""
    d = load(leg)
    out = []
    for k, t in d["floor"].items():
        p = parse(t)
        if p:
            out.append(("F", k, p))
    for k, t in d["comm"].items():
        p = parse(t, committee=True)
        if p:
            out.append(("C", k, p))
    return out


# ---- downloading ---------------------------------------------------------------------------------------------------

class Stop(Exception):
    pass


class Reader:
    def __init__(self, minutes, most):
        self.end = time.time() + minutes * 60
        self.most = most
        self.n = 0
        self.jar = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def get(self, url, form=None):
        """The page's text, "" for a 404, or raises Stop (out of time or requests) / OSError (the site failing)."""
        if time.time() > self.end or self.n >= self.most:
            raise Stop()
        time.sleep(PAUSE)
        self.n += 1
        data = urllib.parse.urlencode(form).encode() if form is not None else None
        req = urllib.request.Request(url, data=data, headers={"User-Agent": AGENT})
        try:
            with self.jar.open(req, timeout=60) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return ""
            raise OSError(f"HTTP {e.code}") from e


def hidden(page):
    return {m.group(1): html.unescape(m.group(2))
            for m in re.finditer(r'<input type="hidden" name="([^"]+)" id="[^"]*" value="([^"]*)"', page)}


def rows(page):
    """The index's rows: [(file, folder or None, [cells])], newest first."""
    out = []
    for r in re.findall(r'<tr class="rg(?:Alt)?Row"[^>]*>(.*?)</tr>', page, re.S):
        f = re.search(r"openRadWindow\('([^']*)'(?:,\s*'([^']*)')?", r)
        if not f:
            continue
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)][1:]
        out.append((f.group(1), f.group(2), cells))
    return out


def file_no(name):
    m = re.match(r"OKH0*(\d+)\.TXT$", name or "", re.I)
    return int(m.group(1)) if m else None


YEAR_STATE = '{"logEntries":[],"value":"%s","text":"%s","enabled":true,"checkedIndices":[],"checkedItemsTextOverflows":false}'


def index_pages(rd, url, year, known):
    """Rows of the index (Legislation/ or Committees/ShowVotes.aspx) for a year, page by page from the newest, until a
    page holds only rows `known(row)` says were read (or the last page)."""
    page = rd.get(url)
    if not rows(page):
        raise OSError("the index has no rows (page changed?)")
    if str(year) != (re.search(r'ddlYear_Input" value="(\d{4})"', page) or [None, str(year)])[1]:
        f = hidden(page)
        f.update({"ctl00$ContentPlaceHolder1$ddlYear": str(year), "ctl00_ContentPlaceHolder1_ddlYear_ClientState": YEAR_STATE % (year, year),
                  "ctl00$ContentPlaceHolder1$btnRefresh": "Refresh Data"})
        page = rd.get(url, f)
    pages = int((re.search(r'PageCount\\?":(\d+)', page) or [0, 1])[1])
    for n in range(1, pages + 1):
        got = rows(page)
        yield got
        if not got or all(known(r) for r in got) or n == pages:
            return
        f = hidden(page)
        f.update({"__EVENTTARGET": "ctl00$ContentPlaceHolder1$RadGrid1$ctl00$ctl03$ctl01$ctl18", "__EVENTARGUMENT": "",
                  "ctl00$ContentPlaceHolder1$ddlYear": str(year), "ctl00_ContentPlaceHolder1_ddlYear_ClientState": YEAR_STATE % (year, year)})
        page = rd.get(url, f)


def due(leg, year, what):
    """Whether to look for the year's new roll calls (`what`: "floor" or "comm") now: a year already over, only until
    its index has been read through once; the current year in session (February to May) every run, else daily."""
    now = datetime.now()
    if year < now.year and load(leg)["walked"].get(f"{what}{year}"):
        return False
    last = looked(leg).get(f"{what}{year}", 0)
    return time.time() - last > (IN_SEASON if 2 <= now.month <= 5 and year == now.year else OFF_SEASON)


def iso(day):
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", day or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def floor(rd, leg):
    d = load(leg)
    for year in years_of(leg):
        if year > date.today().year or year < FIRST or not due(leg, year, "floor"):
            continue
        top = 0
        # The year's newest number from the index (the current year's is the default page; another year's is a post).
        for got in index_pages(rd, f"{BASE}/Legislation/ShowVotes.aspx", year, lambda r: True):
            top = max([file_no(f) or 0 for f, _, _ in got] + [0])
            break
        d["floor_top"] = max(d.get("floor_top", 0), top)
        looked(leg)[f"floor{year}"] = d["walked"][f"floor{year}"] = int(time.time())
        save(leg)
    top = d.get("floor_top", 0)
    for n in range(1, top + 1):
        k = str(n)
        if k in d["floor"] or k in d["missing"]:
            continue
        t = rd.get(f"{BASE}/{leg}LEG/OKH{n:05d}.TXT")
        if t and parse(t):
            d["floor"][k] = t
        else:
            d["missing"].append(k)
        if len(d["floor"]) % 50 == 0:
            save(leg)
    save(leg)


def committees(rd, leg):
    d = load(leg)
    for year in years_of(leg):
        if year > date.today().year or year < FIRST or not due(leg, year, "comm"):
            continue
        # (Until the year's index has been read through once, every page: a first fill stopped halfway starts again
        # from the newest page, whose rows are all known by then.)
        walked = d["walked"].get(f"comm{year}")
        for got in index_pages(rd, f"{BASE}/Committees/ShowVotes.aspx", year,
                               lambda r: bool(walked) and f"{r[1]}/{file_no(r[0])}" in d["listed"]):
            for f, folder, cells in got:
                if folder and file_no(f):
                    d["listed"][f"{folder}/{file_no(f)}"] = cells
            save(leg)
        looked(leg)[f"comm{year}"] = d["walked"][f"comm{year}"] = int(time.time())
        save(leg)
    for k in sorted(d["listed"], key=lambda k: (iso(d["listed"][k][0]), k), reverse=True):
        if k in d["comm"] or k in d["missing"]:
            continue
        folder, n = k.split("/")
        t = rd.get(f"{BASE}/{leg}LEG/COMMVOTES/{folder}/OKH{int(n):05d}.TXT")
        if t and parse(t, committee=True):
            d["comm"][k] = t
        else:
            d["missing"].append(k)
        if len(d["comm"]) % 50 == 0:
            save(leg)
    save(leg)


def main(argv):
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 8
    most = int(argv[argv.index("--max") + 1]) if "--max" in argv else 10 ** 6
    rd = Reader(minutes, most)
    now = date.today().year
    legs = sorted({legislature(y) for y in range(FIRST, now + 1)}, reverse=True)
    try:
        for leg in legs:
            for step in (floor, committees):
                step(rd, leg)
    except Stop:
        pass
    except Exception as e:  # noqa: BLE001 (kept what was read)
        print(f"House roll calls: stopped ({type(e).__name__}: {e}); kept what was read")
    for leg in list(_CACHE):
        if _CACHE[leg].get("floor") or _CACHE[leg].get("listed"):
            save(leg)
    for leg in legs:
        d = load(leg)
        print(f"House roll calls, {leg}th Legislature: {len(d['floor'])} floor (of {d.get('floor_top', 0)}), "
              f"{len(d['comm'])} committee (of {len(d['listed'])} listed), {len(d['missing'])} missing")
    print(f"House roll calls: {rd.n} requests")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--show"]:
        leg, kind, key = int(sys.argv[2]), sys.argv[3], sys.argv[4]
        t = load(leg)["floor" if kind == "floor" else "comm"].get(key)
        print(json.dumps(parse(t, committee=kind != "floor"), indent=1) if t else "not saved")
        sys.exit(0)
    try:
        main(sys.argv[1:])
    except Exception as e:  # noqa: BLE001
        print(f"House roll calls: failed ({type(e).__name__}: {e})")
    sys.exit(0)

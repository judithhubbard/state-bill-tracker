#!/usr/bin/env python3
""""What it does" for Oklahoma's light history (2015-2022) from the House and Senate Journals (2026-12-27, the owner:
"The more I can move off legiscan the better").

Each journal's "FIRST READING" prints every bill introduced, and every bill received from the other house, with its full
long title:

     HB 1005  By Biggs.
     An Act relating to crimes and punishments; amending 21 O.S. 2011, Section 1114, which relates to first and second
     degree rape; modifying elements of first and second degree rape; and providing an effective date.

- The House's: former.okhouse.gov/Journals/HJ<year>/<year> HLeg Day<n>.pdf (no robots.txt; "Day1" is January's organizing
  day, the bills come from Day2 on), read day by day until several days in a row are missing.
- The Senate's: accessible.oksenate.gov/calendar/journals?field_journals_files_date_value=<MM>/01/<year> lists a month's
  files (sites/default/files/journals/sj<yyyymmdd>.pdf); robots.txt allows both.
- A bill's title can change after it's introduced (shell bills are rewritten). Each bill keeps the latest title printed:
  the other house's reading (the bill as its own house passed it) over its own house's, a later day over an earlier one.
  LegiScan's titles from the enacted text (states/ok/light_texts.py, December 2026) still come first where read.
- One request every 3 seconds, naming statebilltracker.org. Each file's titles are kept in data/ok/journal_titles.json
  ({"files": {address: {"key": order, "titles": {"HB1005": "..."}}}, "gone": [addresses not there]}), so a rerun reads
  only what's new; the PDFs aren't kept. `python3 states/light.py --what ok` then adds them (states/ok/light.py's what()).

Usage: python3 states/ok/journals.py [years ...]   (default 2015-2022; a 403 stops it: a firewall, never worked around)
"""
import json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

PATH = os.path.join(HERE, "data", "ok", "journal_titles.json")
UA = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
HOUSE = "https://former.okhouse.gov/Journals/HJ{y}/{y}%20HLeg%20Day{d}.pdf"
SENATE_LIST = "https://accessible.oksenate.gov/calendar/journals?field_journals_files_date_value={m:02d}/01/{y}"
PAUSE = 3.0
MISSES = 6   # House days missing in a row before a year is done


class Blocked(Exception):
    pass


def read():
    try:
        return json.load(open(PATH))
    except (OSError, ValueError):
        return {"files": {}, "gone": []}


def save(cache):
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cache, f, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
    os.replace(tmp, PATH)


_last = [0.0]
def get(url):
    """The answer's bytes, or None when it isn't there (404); Blocked on 403/429."""
    wait = _last[0] + PAUSE - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            raise Blocked(f"{e.code} from {url}")
        if e.code == 404:
            return None
        raise


def text_of(pdf):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        return subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True).stdout


# (The dash between number and sponsor is any symbol: the PDFs' font gives U+F02D.)
HEAD = re.compile(r"^\s*((?:H|S)(?:B|JR))\s+(\d{1,4})\s+(?:[^\w\s]\s*)?By\b")
PAGE = re.compile(r"^\s*(?:\d+\s+)?(?:House|Senate) Journal(?:\s+[-–—]?\s*\w+.*)?\s*$|^\s*\d+\s*$|^\s*Page \d+\s*$")
ABBR = re.compile(r"(?:\bO\.S|\bSupp|\bNo|\bJr|\bSr|\bU\.S|\bSec|\bSt|\bInc|\bCo|\bvs|\bv)\.$")


def titles(text):
    """{"HB1005": the title as printed ("An Act relating to ... effective date.")} for the bills read in one journal."""
    out, lines = {}, text.replace("\f", "\n").splitlines()
    i = 0
    while i < len(lines):
        m = HEAD.match(lines[i])
        if not m:
            i += 1
            continue
        num = m.group(1) + m.group(2)
        body, j = [], i + 1
        # (The sponsors run on: "By Smith of the Senate and\nJones of the House." before the title.)
        while j < len(lines) and len(body) == 0 and not re.match(r"\s*(?:An Act|A Joint Resolution|AN ACT|A JOINT)", lines[j]):
            if HEAD.match(lines[j]) or j > i + 4:
                break
            j += 1
        while j < len(lines):
            s = lines[j]
            # (A blank line ends it only once it has its period: a page break runs through titles.)
            if HEAD.match(s) or (not s.strip() and body and body[-1].endswith(".")) or j > i + 150:
                break
            if s.strip() and not PAGE.match(s):
                body.append(s.strip())
                if s.rstrip().endswith(".") and not ABBR.search(s.rstrip()) and len(" ".join(body)) > 40:
                    break
            j += 1
        t = " ".join(body)
        if re.match(r"(?:An Act|A Joint Resolution)\b", t, re.I):
            out[num] = t
        i = j if j > i else i + 1
    return out


def senate_files(year):
    out = []
    for m in range(1, 13):
        html = get(SENATE_LIST.format(m=m, y=year))
        if not html:
            continue
        out += [u for u in re.findall(r'href="(https://accessible\.oksenate\.gov/sites/default/files/[^"]*?sj(\d{8})[^"]*?\.pdf)"',
                                      html.decode("utf-8", "replace")) if u[1][:4] == str(year)]
    return sorted(set(out), key=lambda x: x[1])


def take(cache, url, key):
    if url in cache["files"] or url in cache["gone"]:
        return url in cache["files"]
    pdf = get(url)
    if pdf is None:
        cache["gone"].append(url)
        return False
    cache["files"][url] = {"key": key, "titles": titles(text_of(pdf))}
    save(cache)
    return True


def run(years):
    cache = read()
    for y in years:
        # (The House: day by day; the key orders a year's files, House days and Senate dates apart.)
        miss, d = 0, 1
        while miss < MISSES and d < 200:
            ok = take(cache, HOUSE.format(y=y, d=d), f"{y}H{d:03d}")
            miss = 0 if ok else miss + 1
            d += 1
        n_h = sum(1 for k in cache["files"].values() if k["key"].startswith(f"{y}H"))
        for url, day in senate_files(y):
            take(cache, url, f"{y}S{day}")
        n_s = sum(1 for k in cache["files"].values() if k["key"].startswith(f"{y}S"))
        save(cache)
        print(f"{y}: House {n_h} journal days, Senate {n_s}", flush=True)


def what(session):
    """{bill number: long title} for one Legislature (session: its odd year): the latest title printed, the other
    house's reading over the bill's own house's."""
    from states.ok.light_texts import long_title
    best = {}
    for url, f in (read().get("files") or {}).items():
        y, house = int(f["key"][:4]), f["key"][4]
        if y not in (session, session + 1):
            continue
        for num, t in f["titles"].items():
            rank = (y, (num[0] == "H") != (house == "H"), f["key"][5:])
            if num not in best or rank > best[num][0]:
                best[num] = (rank, t)
    out = {}
    for num, (_, t) in best.items():
        lt = long_title(t + " BE IT ENACTED")
        if lt:
            out[num] = lt
    return out


if __name__ == "__main__":
    ys = [int(a) for a in sys.argv[1:]] or list(range(2015, 2023))
    try:
        run(ys)
    except Blocked as e:
        print(f"Stopped: {e} (a firewall or rate limit: not worked around; what's read is kept)")
        sys.exit(1)

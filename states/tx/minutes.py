#!/usr/bin/env python3
"""Texas's committee minutes, from Texas Legislature Online (capitol.texas.gov), into data/tx/<code>/minutes/.

The owner's decision (2026-12-02, asked directly, "May the site also read the committee minutes there slowly, identified
as statebilltracker.org?"): "Yes, minutes too." Only committee minutes, at Texas's existing pace or slower (4 seconds
apart or more), each document read once, identified as statebilltracker.org; only votes on a bill's own question are
used (states/tx/NOTES.md).

Each committee's meetings are listed by /Committees/MeetingsByCmte.aspx?Leg=<89>&Chamber=<H|S>&CmteCode=<C570> (an
allowed path); its minutes are /tlodocs/<89R>/minutes/html/C<cmte><YYYYMMDD><hhmm><n>.HTM. The committees themselves are
listed by /Committees/Committees.aspx?Chamber=<H|S> (codes "C010" ...). Read here:
- the committee lists, once a week for the current session, once for an earlier one;
- each committee's meeting list, once a day while the session meets (else weekly), monthly for an earlier one (at most
  half a run's time: the pages take about 10 seconds each);
- each minutes file of a meeting held while the regular session met (January to June of its year: interim hearings
  vote on no bills, and July's are the special sessions'), once; a file that answers 404 is asked again a week later.
Minutes are kept as received, gzipped (minutes/<name>.htm.gz), so a better reader needs no download; minutes/state.json
keeps the lists and the reading times. A run stops after its time; what's left waits for the next run.

Usage: python3 states/tx/minutes.py <year> [minutes]   (a test: python3 states/tx/minutes.py --show <file.htm[.gz]>)
"""
import gzip, html, json, os, re, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from states.tx import profile as P

SITE = "https://capitol.texas.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
GAP = 4.0
LAST = [0.0]
DAY = 86400


def get(path):
    """(status, text): 200 and the page, 404 and "", or 0 and "" when the server didn't answer."""
    wait = LAST[0] + GAP - time.time()
    if wait > 0:
        time.sleep(wait)
    try:
        req = urllib.request.Request(SITE + path, headers={"User-Agent": AGENT})
        with urllib.request.urlopen(req, timeout=40) as r:
            raw = r.read()
            enc = r.headers.get_content_charset() or "utf-8"
            try:
                return 200, raw.decode(enc)
            except (UnicodeDecodeError, LookupError):
                return 200, raw.decode("windows-1252", "replace")
    except urllib.error.HTTPError as e:
        print(f"minutes: {path}: HTTP {e.code}", flush=True)
        return e.code, ""
    except (OSError, ValueError) as e:
        print(f"minutes: {path}: {type(e).__name__}", flush=True)
        return 0, ""
    finally:
        LAST[0] = time.time()


def committees(page):
    """A committee list -> [codes]."""
    out = []
    for c in re.findall(r"CmteCode=(C\d{3})", page) + re.findall(r'value="(C\d{3})"', page):
        if c not in out:
            out.append(c)
    return out


def minutes_links(page, code):
    """A meeting list -> the minutes files' names ("C5702025031008001"), from links to their HTML or PDF copies."""
    out = []
    for name in re.findall(r"/tlodocs/" + re.escape(code) + r"/minutes/(?:html|pdf)/(C\d{3}\d{8}\d*)\.(?:htm|pdf)", page, re.I):
        name = name.upper()
        if name not in out:
            out.append(name)
    return out


def in_session(name, year):
    """A meeting held while the regular session met (January to June of its year; it ends late May or early June, and
    July's meetings are the special sessions', whose bills are other records)."""
    m = re.match(r"C\d{3}(\d{4})(\d{2})\d{2}", name)
    return bool(m) and int(m.group(1)) == year and 1 <= int(m.group(2)) <= 6


def main(year, minutes=8, current=True):
    code = P.code_of(year)
    folder = os.path.join(P.DATA, code, "minutes")
    os.makedirs(folder, exist_ok=True)
    spath = os.path.join(folder, "state.json")
    try:
        st = json.load(open(spath))
    except (OSError, ValueError):
        st = {}
    st.setdefault("lists", {})      # chamber -> {"read": t, "codes": [...]}
    st.setdefault("meetings", {})   # "H:C010" -> {"read": t, "files": [...]}
    st.setdefault("missing", {})    # file name -> when it last answered 404
    end = time.time() + minutes * 60
    half = time.time() + minutes * 30  # the lists take at most half a run's time, so minutes come every run
    meeting = time.localtime().tm_year == year and time.localtime().tm_mon <= 7  # the session meets: lists daily
    leg = code[:2]
    asked = got = 0

    def keep(name, page):
        # (BRANCH_RUN=1, a run from a branch: the lists as read, to check the readers against; not in a normal run.)
        if os.environ.get("BRANCH_RUN") and page:
            os.makedirs(os.path.join(folder, "pages"), exist_ok=True)
            open(os.path.join(folder, "pages", name + ".htm"), "w").write(page)

    def save():
        tmp = spath + ".tmp"
        json.dump(st, open(tmp, "w"), indent=0, sort_keys=True)
        os.replace(tmp, spath)

    def due(t, every):
        return time.time() - (t or 0) > every

    if os.environ.get("BRANCH_RUN"):
        keep("robots", get("/robots.txt")[1])
    # The committees of each house.
    for ch in ("H", "S"):
        have = st["lists"].get(ch) or {}
        if have.get("codes") and not due(have.get("read"), 7 * DAY if current else 3650 * DAY):
            continue
        if time.time() > end:
            break
        codes = []
        for url in (f"/Committees/Committees.aspx?Chamber={ch}", f"/Committees/MeetingsByCmte.aspx?Leg={leg}&Chamber={ch}"):
            s, page = get(url)
            asked += 1
            keep(f"list_{ch}_{asked}", page)
            codes = committees(page) if s == 200 else []
            if codes:
                break
        if codes:
            st["lists"][ch] = {"read": int(time.time()), "codes": codes}
        else:
            print(f"minutes: no committees listed for {ch} ({s})", flush=True)
    save()
    # Each committee's meetings.
    for ch in ("H", "S"):
        for c in (st["lists"].get(ch) or {}).get("codes", []):
            key = f"{ch}:{c}"
            have = st["meetings"].get(key) or {}
            if "files" in have and not due(have.get("read"), (DAY if meeting else 7 * DAY) if current else 30 * DAY):
                continue
            if time.time() > half:
                break
            s, page = get(f"/Committees/MeetingsByCmte.aspx?Leg={leg}&Chamber={ch}&CmteCode={c}")
            asked += 1
            keep(f"meetings_{key.replace(':', '_')}", page)
            if s == 200:
                st["meetings"][key] = {"read": int(time.time()), "files": minutes_links(page, code)}
            elif s == 404:
                st["meetings"][key] = {"read": int(time.time()), "files": []}
    save()
    # The minutes themselves, each once.
    todo = []
    for key, m in sorted(st["meetings"].items()):
        for name in m.get("files", []):
            if not in_session(name, year) or os.path.exists(os.path.join(folder, name + ".htm.gz")):
                continue
            if not due(st["missing"].get(name), 7 * DAY):
                continue
            todo.append(name)
    todo.sort(key=lambda n: n[4:12], reverse=True)  # the newest meetings first
    for name in todo:
        if time.time() > end:
            break
        s, page = get(f"/tlodocs/{code}/minutes/html/{name}.HTM")
        asked += 1
        if s == 200 and page:
            with gzip.open(os.path.join(folder, name + ".htm.gz"), "wt", encoding="utf-8") as f:
                f.write(page)
            st["missing"].pop(name, None)
            got += 1
        elif s == 404:
            st["missing"][name] = int(time.time())
        elif s == 0:
            break  # the server stopped answering: the rest next run
        if got % 20 == 0:
            save()
    save()
    left = len(todo) - got
    print(f"minutes {code}: {asked} requests, {got} minutes saved, {left} left; "
          f"{sum(len(m.get('files', [])) for m in st['meetings'].values())} meetings listed", flush=True)


def show(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8", errors="replace") as f:
        t = f.read()
    t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(style|script)[^>]*>.*?</\1>", " ", t)))
    print(re.sub(r"[ \t\xa0]+", " ", t))


if __name__ == "__main__":
    if sys.argv[1] == "--show":
        show(sys.argv[2])
    else:
        main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 8)

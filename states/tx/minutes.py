#!/usr/bin/env python3
"""Texas's committee minutes, from Texas Legislature Online (capitol.texas.gov), into data/tx/<code>/minutes/.

The owner's decision (2026-12-02, asked directly, "May the site also read the committee minutes there slowly, identified
as statebilltracker.org?"): "Yes, minutes too." Only committee minutes, at Texas's existing pace or slower (4 seconds
apart or more), each document read once, identified as statebilltracker.org; only votes on a bill's own question are
used (states/tx/NOTES.md).

Each committee's meetings are listed by /Committees/MeetingsByCmte.aspx?Leg=<89>&Chamber=<H|S>&CmteCode=<C570> (an
allowed path); its minutes are /tlodocs/<89R>/minutes/html/C<cmte><YYYYMMDD><hhmm><n>.HTM. The committees themselves are
listed by /Committees/Committees.aspx?Chamber=<H|S> (codes "C010" ...). Only the House's are read (HOUSES: the Senate's
minutes give record votes as tallies alone), and not Calendars' or Local & Consent Calendars' (SKIP). Read here:
- the committee lists, once a week for the current session, once for an earlier one;
- each committee's meeting list, once a day while the session meets (else weekly), monthly for an earlier one (at most
  half a run's time: the pages take about 10 seconds each);
- each minutes file of a meeting held while the regular session met (January to June of its year: interim hearings
  vote on no bills, and July's are the special sessions'), once; a file that answers 404 is asked again a week later.
Minutes are kept as received, gzipped (minutes/<name>.htm.gz), so a better reader needs no download; minutes/state.json
keeps the lists and the reading times. A run stops after its time; what's left waits for the next run.

Usage: python3 states/tx/minutes.py <year> [minutes]   (a test: python3 states/tx/minutes.py --show <file.htm[.gz]>)
"""
import collections, glob, gzip, html, json, os, re, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from states.tx import profile as P

SITE = "https://capitol.texas.gov"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
GAP = 4.0
LAST = [0.0]
DAY = 86400
# The House only: the Senate's minutes give each record vote as a tally ("The motion carried with a record vote of 8 ayes,
# 2 nays, 0 present not voting, and 1 absent."), no names, and the bill histories already have those tallies (read on
# eight Senate minutes of May 2025, 2026-12-02).
HOUSES = ("H",)
# Committees that report no bills: Calendars (C050) and Local & Consent Calendars (C380) vote on placing bills on the
# floor's calendars, nearly every day in May.
SKIP = {"C050", "C380"}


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
    for ch in HOUSES:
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
    for ch in HOUSES:
        for c in (st["lists"].get(ch) or {}).get("codes", []):
            if c in SKIP:
                continue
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
        if key[0] not in HOUSES or key[2:] in SKIP:
            continue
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


def text(path):
    """A saved minutes file as one line of plain text."""
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8", errors="replace") as f:
        t = f.read()
    t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(style|script|head)[^>]*>.*?</\1>", " ", t)))
    return re.sub(r"\s+", " ", t.replace("\xa0", " ")).strip()


# ---- The record votes. The minutes say what was moved and how each member voted:
#   "The chair moved that HCR 122, without amendments, be reported favorably to the full house with the recommendation
#   that it do pass and be printed. The motion prevailed by the following record vote: Ayes: Representatives Geren;
#   Cole; ...; Talarico (10). Nays: None (0). Present, Not Voting: None (0). Absent: Representative Moody (1)."
# Only a motion that a bill (HB, SB, HJR, SJR, or its committee substitute, "CSHB 12") "be reported" counts: the bill's
# own question. Amendments, substitutes laid out, calendars, subpoenas, adjournment and reconsideration don't.
STATS = collections.Counter()
BILL = re.compile(r"\b(?:C\.?S\.?)?(H\.?B|S\.?B|H\.?J\.?R|S\.?J\.?R)\.?\s?(\d{1,5})\b")
GROUPS = (("ayes", r"Ayes?|Yeas?"), ("nays", r"Nays?|Noes"), ("pnv", r"Present,? (?:and )?Not Voting"),
          ("absent", r"Absent(?:,? Excused)?"))
_GROUP = re.compile(r"(Ayes?|Yeas?|Nays?|Noes|Present,? (?:and )?Not Voting|Absent(?:,? Excused)?)\s*:\s*(.*?)\((\d+)\)")
_VOTE = re.compile(r"The motion (prevailed|carried|failed|did not prevail)[^.:]{0,80}?(?:by|with) (?:the following|a) "
                   r"record vote\s*(?:of\s*)?:?", re.I)


def names(group):
    """"Representatives Geren; Cole; Johnson, Ann; Talarico" -> ["Geren", "Cole", "Johnson, Ann", "Talarico"]."""
    g = re.sub(r"^\s*(?:Representatives?|Senators?)\s+", "", group.strip()).strip(" .;,")
    if not g or g.lower() == "none":
        return []
    return [re.sub(r"^(?:Representative|Senator)\s+", "", x.strip()) for x in g.split(";") if x.strip()]


def votes(t):
    """A minutes text -> [{"bills": ["HB12"], "result": "P" | "F", "ayes": [...], "nays": [...], "pnv": [...],
    "absent": [...], "counts": {...}}]: each record vote on a motion that a bill be reported, kept only when every
    group's names number its count."""
    out = []
    start = 0
    for m in _VOTE.finditer(t):
        before = t[start:m.start()]
        start = m.end()
        # The motion: the last sentence with "moved" since the vote before.
        mv = list(re.finditer(r"[^.]*?\bmoved\b.*", before))
        if not mv:
            STATS["record votes with no motion"] += 1
            continue
        motion = mv[-1].group()
        if not re.search(r"\bbe reported\b", motion) or re.search(r"reconsider|\bamendment\b(?! to the)|unfavorabl", motion, re.I):
            STATS["record votes on other motions"] += 1
            continue
        bills = []
        for b in BILL.finditer(motion.split(" be reported")[0]):
            k = b.group(1).replace(".", "") + b.group(2).lstrip("0")
            if k not in bills:
                bills.append(k)
        if not bills:
            STATS["record votes on other motions"] += 1
            continue
        groups, counts, ok = {}, {}, True
        for g in _GROUP.finditer(t[m.end():m.end() + 3000]):
            key = next(k for k, rx in GROUPS if re.fullmatch(rx, g.group(1)))
            if key in groups:
                break
            groups[key] = names(g.group(2))
            counts[key] = int(g.group(3))
            ok = ok and len(groups[key]) == counts[key]
            if key == "absent":
                break
        if not ok or "ayes" not in groups or "nays" not in groups:
            STATS["votes whose names don't number their counts"] += 1
            continue
        out.append({"bills": bills, "result": "F" if m.group(1).lower() in ("failed", "did not prevail") else "P",
                    "counts": counts, "motion": motion.strip(), **{k: groups.get(k, []) for k, _ in GROUPS}})
    return out


def session_votes(code):
    """Every saved minutes file of a session -> {bill: [(house, "YYYY-MM-DD", committee, vote)]}."""
    out = {}
    for path in sorted(glob.glob(os.path.join(P.DATA, code, "minutes", "C*.htm.gz"))):
        name = os.path.basename(path)[:-len(".htm.gz")]
        day = f"{name[4:8]}-{name[8:10]}-{name[10:12]}"
        t = text(path)
        head = re.search(r"\b(House|Senate) Committee on (.+?) \d+(?:st|nd|rd|th) Legislature", t)
        if not head:
            STATS["files with no heading"] += 1
            continue
        STATS["files"] += 1
        for v in votes(t):
            STATS["votes on reporting a bill"] += 1
            for b in v["bills"]:
                out.setdefault(b, []).append((head.group(1)[0], day, head.group(2).strip(), v))
    return out


def show(path):
    t = text(path)
    print(t)
    for v in votes(t):
        print(v)


if __name__ == "__main__":
    if sys.argv[1] == "--show":
        show(sys.argv[2])
    else:
        main(int(sys.argv[1]), float(sys.argv[2]) if len(sys.argv) > 2 else 8)

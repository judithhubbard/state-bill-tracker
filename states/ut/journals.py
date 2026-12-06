#!/usr/bin/env python3
"""Utah's floor roll calls, member by member, from the House and Senate Journals (the owner's decision of 2026-12-06).

le.utah.gov's robots.txt disallows /DynaBill/svotes.jsp since 2026-11-23, the page floor roll calls were read from
(states/ut/fetch.py). The daily Journals print every roll call with the members' names, and robots.txt allows both the
list of a session's Journals (/asp/schedule/journal.asp?session=2026GS) and the files (/~2026/journal/h0037.pdf, House
day 37; s0037.pdf, Senate), Crawl-delay 10. A day's Journal is posted the same night; the Legislature corrects some later,
so each file is asked again now and then with its ETag and Last-Modified (a 304 costs nothing).

Each roll call reads:
    4th Sub H.B. 22, as substituted by the Senate, passed on the following roll call:
    Yeas, 63; Nays, 1; Absent, 11.
    Voting in the affirmative were:
    Representatives
    Abbott N.   Acton C.   ...
    Voting in the negative was:  ...  Absent were:  ...
(The Senate writes "Voting in the affirmative were: Senators" on one line; page headers, "Day 37  Thursday, February 26,
2026  771", fall inside the lists; hyphens are U+2212 "−".) Names are "Last I." and are matched to seats by each year's
roster (`roster()`: the names the saved vote pages gave with their districts, the API's legislators kept for the year as
they were, and the contacts), so members who left mid-year still count.

Each roll call is matched to the API's floor vote on the same bill, house and day with the same tally (in order; a lone
pair left over on a bill and day is matched with "tallyDiffers"), so it gets that vote's key ("H875") and what the vote
was (passage, concurrence, a motion) comes from the API's action, as with the vote pages. Roll calls on resolutions the
site leaves out, and those with no bill (confirmations), are kept in journal.json but not matched.

Written per year:
- data/ut/<year>/journal.json: {"list": {checked}, "files": {"h0037": {"etag", "modified", "checked", "date", "rolls":
  [{"bill": "HB22", "as": "4th Sub H.B. 22", "motion", "tally": [63, 1, 11], "yeas": ["Abbott N.", ...], "nays", "absent",
  "ok"}]}}}, everything read (no PDFs are kept).
- data/ut/<year>/journalvotes.json: {"H875": {"yeas": [["Abbott, N.", "26"], ...], "nays", "absent", "ok", "head",
  "src": "journal"}}: the shape of votes.json (fetch.py's svotes copies), which convert.py reads with it; votes.json's own
  floor votes win where both exist.
- data/ut/<year>/journalroster.json: {"H": {"Abbott N.": "26"}, "S": {...}}, every member seen in the API that year.

Usage: python3 states/ut/journals.py [--minutes N] [--years 2026,2025] [--compare]
  --compare prints, for every roll call both the Journal and votes.json have, whether tallies and names agree.
"""
import html, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import window as W

SITE = "https://le.utah.gov"
DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ut"))
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"
PAUSE = 10  # le.utah.gov's robots.txt: Crawl-delay 10
# The first session read: 2025 and 2026 to check against the vote pages saved before, then 2027 on. (2023 and 2024 have
# the vote pages, and their Journals print lists another way; not read.)
FIRST = 2025
KEEP = ("HB", "SB", "HJR", "SJR")  # the bills the site keeps (and constitutional amendments, which are joint resolutions)
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"

_last = [0.0]
# The reader's version: a Journal read by an older one is read again (2: 2025's names without initials, the first day's
# certification of membership, a tally printed out of place; 3: list blocks paired with tallies, "Hayes, S.", "D." alone,
# 2025's "Day 35  February 25, 2025  1551" headers; 4: the date from the opening checked against the headers' weekday).
PARSER = 4
MEMBERS = 3  # members()'s version: a first day's Journal read by an older one is read again (3: the Senate's names)


def get(url, etag="", modified=""):
    """(status, body, headers): 200 with the body, 304 when unchanged, 404, or (0, None, {}) after failures. Ten seconds
    after the last request, whatever it was."""
    for attempt in range(3):
        time.sleep(max(0.0, PAUSE - (time.time() - _last[0])))
        _last[0] = time.time()
        headers = {"User-Agent": AGENT}
        if etag:
            headers["If-None-Match"] = etag
        if modified:
            headers["If-Modified-Since"] = modified
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
                return r.status, r.read(), dict(r.headers)
        except urllib.error.HTTPError as e:
            if e.code in (304, 404):
                return e.code, None, dict(e.headers or {})
            if e.code in (401, 403):
                print(f"journals: HTTP {e.code} for {url}; stopped", flush=True)
                raise SystemExit(0)
            print(f"journals: HTTP {e.code} for {url}, trying again", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"journals: {type(e).__name__} for {url}, trying again", flush=True)
        time.sleep(10 * (attempt + 1))
    return 0, None, {}


def save(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


def load(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


# ---- reading one Journal ----------------------------------------------------------------------------------------

# Page headers: "Day 37   Thursday, February 26, 2026   771" (odd pages), "1926   HOUSE JOURNAL   Day 37" (even) and
# "86   Wednesday, February 21, 2026   Day 2" (House, day 2 of 2026); 2025's "Day 35   February 25, 2025   1551".
HEADER = re.compile(r"^\s*(?:(?:\d+\s+)?Day \d+\s+(?:(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,\s*)?[A-Z][a-z]+ \d{0,2},? ?\d{4}(?:\s+\d+)?"
                    r"|\d+\s+(?:(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,\s*)?[A-Z][a-z]+ \d{0,2},? ?\d{4}\s+Day \d+"
                    r"|\d+\s+(?:HOUSE|SENATE) JOURNAL\s+Day \d+)\s*$", re.M)
ROLL = re.compile(r"(?:following\s+roll\s+call(?:\s+vote)?|roll\s+call\s+vote)\s*:?", re.I)
TALLY = re.compile(r"Yeas,\s*(\d+);\s*Nays,\s*(\d+);\s*Absent(?: or not voting)?,\s*(\d+)\.")
LABEL = re.compile(r"^\s*(Voting in the affirmative|Voting in the negative|Absent(?: or not voting)?)(?:\s+(?:were|was)\s*:?|\s*:)"
                   r"\s*(?:(?:Representatives?|Senators?)\b)?(.*)$")  # (the names can follow: "Absent was: Representative Mauga V.")
# A name: "Miller G.", "Dailey-Provost J.", "Van Tassell E."; columns are sometimes one space apart ("Brammer B. Buss E.").
# Some lists print "Hayes, S.", "Acton, C.K.", "Adams, J. Stuart", "Cullimore, K. A." (House, 2026-03-06); early 2025's
# print last names alone ("Adams"), initials only to tell two apart. All are read as "Hayes S.", "Adams".
SURNAME = r"(?:(?:Van|De|La|Le|Du) )?(?:Mc|Mac|O'|O’|D')?[A-Z][a-z'’]+(?:-[A-Z][a-z'’]+)?"
NAME = re.compile(rf"({SURNAME}), ([A-Z])\.(?: ?[A-Z]\.)*(?: [A-Z][a-z]+(?=\s{{2,}}|$))?|({SURNAME}) ([A-Z])\.")
BARE = re.compile(SURNAME)
# A bill or resolution: "4th Sub H.B. 22", "S.J.R. 18", "H.C.R. 7", "S.R. 4".
BILL = re.compile(r"(?:\d+(?:st|nd|rd|th) Sub\.? )?([HS])\. ?(B|R|J\. ?R|C\. ?R)\. ?(\d+)\b")


def bill_key(m):
    """A BILL match -> "HB22", "SJR18", "HCR7", "SR4"."""
    return f"{m.group(1)}{m.group(2).replace('.', '').replace(' ', '')}{int(m.group(3))}"


def text_of(pdf):
    """(text, day): the Journal's text (pdftotext -layout), its page headers taken out and its hyphens made plain, and its
    date (headers and openings can be wrong: the House's of 2026-01-21 has headers saying "February 21, 2026", the
    Senate's of 2025-02-03 opens with 2024)."""
    out = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, timeout=300)
    raw = out.stdout.decode("utf-8", "replace").replace("−", "-").replace("\f", "\n")
    dates, days = {}, {}
    for m in HEADER.finditer(raw):
        d = re.search(rf"(?:(\w+day), )?\b({MONTHS}) (\d{{1,2}}), (\d{{4}})", m.group(0))
        if d:
            key = f"{d.group(4)}-{MONTHS.split('|').index(d.group(2)) + 1:02d}-{int(d.group(3)):02d}"
            dates[key] = dates.get(key, 0) + 1
            if d.group(1):
                days[d.group(1)] = days.get(d.group(1), 0) + 1
    t = HEADER.sub("", raw)
    opening = journal_date(t)
    weekday = max(days, key=days.get) if days else ""

    def named(day):  # the weekday a date falls on
        try:
            return date.fromisoformat(day).strftime("%A")
        except ValueError:
            return ""

    # The opening's date when it falls on the headers' weekday (or, with none printed, a header has it); else the
    # commonest header date on that weekday; else the commonest.
    if opening and (named(opening) == weekday if weekday else (opening in dates or not dates)):
        return t, opening
    fits = {d: n for d, n in dates.items() if not weekday or named(d) == weekday}
    pool = fits or dates
    return t, max(pool, key=pool.get) if pool else opening


def journal_date(t):
    """The day's date from the opening ("February 26, 2026" under "THIRTY-SEVENTH DAY"), when no page header gives it."""
    m = re.search(rf"\b({MONTHS}) (\d{{1,2}}), (\d{{4}})", t[:3000])
    if not m:
        return ""
    return f"{m.group(3)}-{MONTHS.split('|').index(m.group(1)) + 1:02d}-{int(m.group(2)):02d}"


def names_in(s):
    """(names, whole) for one line of a list ("Abbott N.   Acton C.", "Brammer B. Buss E.", "Adams   Balderree"); whole is
    False when text follows the names ("Strong M.   5th Sub H.B. 136was sent ..."), and names is None for a line of text."""
    s = re.sub(r"^(?:Representatives?|Senators?)\b\s*", "", s.strip())  # ("Senators Blouin N.")
    cells = []
    for c in re.split(r"\s{2,}", s) if s else []:
        if NAME.match(c) and not NAME.sub("", c).strip(" "):
            cells += [f"{m.group(1) or m.group(3)} {m.group(2) or m.group(4)}." for m in NAME.finditer(c)]
        elif re.fullmatch(r"[A-Z]\.", c):
            cells.append(f"? {c}")  # a name printed without its surname ("D.": McCay, Senate, 2026-02-13)
        elif BARE.fullmatch(c):
            cells.append(c)
        else:
            return (cells, False) if cells else (None, False)
    return cells, True


def parse(t):
    """[{"bill", "as", "motion", "tally", "yeas", "nays", "absent", "ok"}] for every roll call in a Journal's text.

    A roll call is a list block ("Voting in the affirmative were: ...", "Voting in the negative ...", "Absent were: ...")
    with the last tally line before it ("Yeas, 63; Nays, 1; Absent, 11.") not taken by another. Its bill is the last one
    named before the block since the block before (when none is named, that block's: a second vote on the same bill).
    So a tally line printed in the wrong place still pairs with its lists (House Journal of 2026-01-20: H.B. 12's tally
    came after H.B. 11's lists), and a roll call the Journal doesn't introduce ("Senator Brammers motion to amend passed on
    a voice vote. Yeas, 18; ...": S.B. 233, 2026-02-24) is read all the same. A name printed twice in one list is read
    once (Brooks W., H.B. 279, 2026-02-20). Other slips are left for `ok` to catch (Riebe both yea and nay, H.B. 1,
    Senate, 2025-01-30)."""
    lines = t.split("\n")
    pos, offs = 0, []
    for line in lines:
        offs.append(pos)
        pos += len(line) + 1
    blocks, i = [], 0
    while i < len(lines):
        lab = LABEL.match(lines[i])
        if not lab:
            i += 1
            continue
        start, lists, cur, absents = offs[i], {"yeas": [], "nays": [], "absent": []}, None, 0
        while i < len(lines):
            line = lines[i]
            lab = LABEL.match(line)
            orphan = re.match(r"^\s*(?:were|was):\s*(?:Representatives?|Senators?)\b(.*)$", line)
            if orphan and cur == "yeas":  # ("were: Senators" for the nays' label: S.J.R. 6, Senate, 2025-02-19)
                cur, line = "nays", orphan.group(1)
            elif lab:
                cur = {"Voting in the affirmative": "yeas", "Voting in the negative": "nays"}.get(lab.group(1), "absent")
                if cur == "absent":
                    absents += 1
                    if absents == 2 and not lists["nays"]:  # ("Absent" printed for the nays: S.J.R. 6, Senate, 2025-02-19)
                        lists["nays"], lists["absent"] = lists["absent"], []
                line = lab.group(2)
            if not line.strip():
                i += 1
                continue
            cells, whole = names_in(line)
            if cells is None:
                break
            lists[cur] += [c for c in cells if c not in lists[cur]]
            i += 1
            if not whole:
                break
        if any(lists.values()):
            blocks.append((start, offs[i] if i < len(lines) else len(t), lists))
    rolls, last, prev_end = [], None, 0
    tallies = list(TALLY.finditer(t))
    used = set()
    for start, end, lists in blocks:
        own = next((m for m in reversed(tallies) if m.start() < start and m.start() >= prev_end and m.start() not in used),
                   None)
        if not own:  # (a tally printed after the block before: the glitch above)
            own = next((m for m in reversed(tallies) if m.start() < start and m.start() not in used), None)
        if not own:
            prev_end = end
            continue
        used.add(own.start())
        before = re.sub(r"\s+", " ", t[max(prev_end, start - 5000):start]).strip()
        before = TALLY.sub(" ", before).strip()
        bills = list(BILL.finditer(before))
        bill = bills[-1] if bills else last
        last = bill
        motion = re.split(r"(?<=[.:])\s(?=[A-Z0-9])", before[-600:])
        motion = " ".join(motion[-2:])[-400:] if motion else ""
        final = re.split(r"(?<=[.:])\s(?=[A-Z0-9])", before)[-1]
        if re.search(r"appointment|confirm", final, re.I) and not BILL.search(final):
            bill = last = None  # the Senate's consent to the governor's appointments: no bill
        y, n, a = map(int, own.groups())
        roll = {"bill": bill_key(bill) if bill else "", "as": bill.group(0) if bill else "", "motion": motion,
                "tally": [y, n, a], **lists}
        roll["ok"] = sound(roll)
        rolls.append(roll)
        prev_end = end
    return rolls


def sound(r):
    """Whether a roll call's names add up to its tally and no one is in two lists (the Journal's slips: Kwan both yea and
    nay and Harper missing, 3rd Sub. H.B. 412, Senate, 2025-03-07)."""
    lists = [r.get(k) or [] for k in ("yeas", "nays", "absent")]
    names = [n for x in lists for n in x]
    return [len(x) for x in lists] == list(r.get("tally") or []) and len(set(names)) == len(names)


UNITS = ["", "FIRST", "SECOND", "THIRD", "FOURTH", "FIFTH", "SIXTH", "SEVENTH", "EIGHTH", "NINTH"]
TEENS = ["TENTH", "ELEVENTH", "TWELFTH", "THIRTEENTH", "FOURTEENTH", "FIFTEENTH", "SIXTEENTH", "SEVENTEENTH",
         "EIGHTEENTH", "NINETEENTH"]
TENS = {"TWENT": 20, "THIRT": 30, "FORT": 40, "FIFT": 50, "SIXT": 60, "SEVENT": 70}


def ordinal(word):
    """ "SEVENTY-FOURTH" -> 74, "TWELFTH" -> 12, or None."""
    if word in UNITS[1:]:
        return UNITS.index(word)
    if word in TEENS:
        return 10 + TEENS.index(word)
    m = re.match(r"(TWENT|THIRT|FORT|FIFT|SIXT|SEVENT)(?:IETH|Y-([A-Z]+))$", word)
    if m and (not m.group(2) or m.group(2) in UNITS[1:]):
        return TENS[m.group(1)] + (UNITS.index(m.group(2)) if m.group(2) else 0)
    return None


def members(t):
    """The first day's certification of membership: {"6": "Matthew H. Gwynn"}. The House prints the name at the end of
    the district's line ("SIXTH DISTRICT: Counties of Box Elder, Weber   Matthew H. Gwynn"; with no wide gap, "County of
    Salt Lake Jennifer Dailey-Provost", its last three words); the Senate on its own line after the counties ("TWENTY-SIXTH
    DISTRICT: Counties of Carbon, ...", "Kane, San Juan, ...", "David P. Hinkins"). Every member elected or appointed,
    including those who leave before the vote pages' lists were read."""
    out = {}
    lines = t.split("\n")
    for i, line in enumerate(lines):
        m = re.match(r"^\s*([A-Z]+(?:[- ][A-Z]+)?) DISTRICT:(.*)$", line)  # ("TWENTY-SECOND", "TWENTY SECOND")
        n = ordinal(m.group(1).replace(" ", "-").replace("NINTEENTH", "NINETEENTH")) if m else None
        if not n:
            continue
        rest = m.group(2).strip()
        cols = re.split(r"\s{2,}", rest)
        if len(cols) > 1:
            out[str(n)] = cols[-1]
            continue
        after = []
        for nxt in lines[i + 1:i + 5]:
            if not nxt.strip() or " DISTRICT:" in nxt or re.match(r"^\s*I Further", nxt):
                break
            after.append(nxt.strip())
        if after and "," not in after[-1]:
            out[str(n)] = after[-1]
        elif rest:
            out[str(n)] = " ".join(rest.split()[-3:])
    return out


# ---- downloading ------------------------------------------------------------------------------------------------

def stale(info, day, today):
    """Whether a file read before is due to be asked again: daily while its day is in the last 60 days, monthly after."""
    if not info.get("checked"):
        return True
    age = (today - date.fromisoformat(info["checked"][:10])).days
    recent = day and (today - date.fromisoformat(day)).days <= 60
    return age >= (1 if recent else 30)


def listing(year, j, today):
    """The session's Journal files ("h0037", ...) from its list page, read again daily for this year and next, weekly
    before; the last list read otherwise."""
    lst = j.setdefault("list", {})
    checked = lst.get("checked", "")
    due = not checked or (today - date.fromisoformat(checked[:10])).days >= (1 if year >= today.year else 7)
    if due:
        status, body, _ = get(f"{SITE}/asp/schedule/journal.asp?session={year}GS")
        if status == 200 and body:
            page = body.decode("utf-8", "replace")
            names = sorted(set(re.findall(rf"/~{year}/journal/([hs]\d{{4}})\.pdf", page, re.I)))
            lst.update({"files": [n.lower() for n in names], "checked": datetime.now(timezone.utc).isoformat()[:19]})
    return lst.get("files") or []


def download(years, minutes):
    """New and changed Journals, newest session first, within the time given. Returns {year: files read}."""
    deadline = time.time() + minutes * 60
    today = date.today()
    read = {}
    for year in years:
        path = os.path.join(DATA, str(year), "journal.json")
        if not os.path.isdir(os.path.join(DATA, str(year))):
            continue
        j = load(path, {})
        files = j.setdefault("files", {})
        if time.time() > deadline:
            break
        names = listing(year, j, today)
        # (A Journal read by an older parse() is read again once, in full: PARSER.)
        again = [n for n in names if n in files and (files[n].get("v") != PARSER
                                                     or n.endswith("0001") and files[n].get("mv") != MEMBERS)]
        todo = [n for n in names if n not in files] + again + \
               sorted((n for n in names if n in files and n not in again and stale(files[n], files[n].get("date"), today)),
                      key=lambda n: files[n].get("checked", ""))
        got = same = 0
        for name in todo:
            if time.time() > deadline:
                break
            info = files.get(name, {}) if name not in again else {}
            status, body, hdr = get(f"{SITE}/~{year}/journal/{name}.pdf", info.get("etag", ""), info.get("modified", ""))
            now = datetime.now(timezone.utc).isoformat()[:19]
            if status == 304:
                info["checked"] = now
                same += 1
                continue
            if status != 200 or not body or not body.startswith(b"%PDF"):
                continue
            with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
                f.write(body)
                f.flush()
                t, day = text_of(f.name)
            files[name] = {"etag": hdr.get("ETag") or hdr.get("Etag") or "", "modified": hdr.get("Last-Modified") or "",
                           "checked": now, "date": day, "rolls": parse(t), "v": PARSER,
                           **({"members": members(t), "mv": MEMBERS} if name.endswith("0001") else {}),
                           **({"changed": now} if name in files else {})}
            got += 1
            if got % 10 == 0:
                save(j, path)
        save(j, path)
        rolls = sum(len(f.get("rolls") or []) for f in files.values())
        print(f"{year} journals: {got} read, {same} unchanged, {len(todo) - got - same} left of {len(todo)} due "
              f"({len(names)} listed, {len(files)} kept, {rolls} roll calls)", flush=True)
        read[year] = got
    return read


# ---- members ----------------------------------------------------------------------------------------------------

def journal_name(last, given):
    """("Dailey-Provost", "Jennifer") -> "Dailey-Provost J."."""
    return f"{last} {given[:1]}."


def roster(year, _prev=False):
    """{"H": {"Abbott N.": "26"}, "S": {...}}: every name a Journal can print for the year, with its district. From, in this
    order (the first that has a name gives its seat): the vote pages saved that year ("Abbott, N." with its district),
    journalroster.json (the API's members, kept as they were each run of the year, so members who left still count), the
    contacts, the first day's certification of membership in each house's Journal; then the nearest year that has the
    name. A name two members share in any one of them is left out."""
    sources = []

    def source():
        sources.append({"H": {}, "S": {}})
        return sources[-1]

    def add(src, h, name, dist):
        if h in src and str(dist).isdigit():
            src[h].setdefault(name, set()).add(str(int(dist)))
            src[h].setdefault(name.rsplit(" ", 1)[0], set()).add(str(int(dist)))  # "Adams" alone (2025)

    src = source()
    for key, v in load(os.path.join(DATA, str(year), "votes.json"), {}).items():
        if key[:1] in "HS" and isinstance(v, dict):
            for k in ("yeas", "nays", "absent"):
                for name, dist in v.get(k) or []:
                    # The pages print "Acton, C.K.", "Maloy, A. Cory", "Walter, N." (R. Neil Walter): each initial.
                    last, _, first = name.partition(", ")
                    for given in dict.fromkeys(re.findall(r"[A-Z]", first)):
                        add(src, key[0], journal_name(last, given), dist)
    src = source()
    for h, names in load(os.path.join(DATA, str(year), "journalroster.json"), {}).items():
        for name, dist in names.items():
            add(src, h, name, dist)
    src = source()
    for sid, p in (load(os.path.join(DATA, f"contacts_{year}.json"), {}).get("people") or {}).items():
        last, _, first = (p.get("dataName") or "").partition(", ")
        for given in dict.fromkeys(w for w in first.split() if w[:1].isalpha()):
            add(src, sid[0], journal_name(last, given), sid[2:])
    src = source()
    for fname, f in (load(os.path.join(DATA, str(year), "journal.json"), {}).get("files") or {}).items():
        for dist, full in (f.get("members") or {}).items():  # the first day's certification of membership
            words = [w for w in full.replace(",", " ").split() if not re.match(r"(Jr|Sr|II|III)\.?$", w)]
            for given in dict.fromkeys(w[:1] for w in words[:-1] if w[:1].isupper()):
                add(src, fname[0].upper(), journal_name(words[-1], given), dist)
    out, shared = {"H": {}, "S": {}}, {"H": set(), "S": set()}
    for src in sources:
        for h, names in src.items():
            for n, d in names.items():
                if len(d) > 1:
                    shared[h].add(n)
                else:
                    out[h].setdefault(n, next(iter(d)))
    out = {h: {n: d for n, d in names.items() if n not in shared[h]} for h, names in out.items()}
    if not _prev:
        # A name not found this year: the seat it had in the nearest year that has it (a member serving on; districts last
        # a decade).
        for other in sorted((y for y in range(year - 4, year + 2) if y != year), key=lambda y: (abs(y - year), y)):
            if os.path.isdir(os.path.join(DATA, str(other))):
                for h, names in roster(other, True).items():
                    for n, d in names.items():
                        if n not in shared[h]:
                            out[h].setdefault(n, d)
    return out


def keep_roster(year):
    """Adds the API's current members (data/ut/<year>/legislators.json, fetch.py's roster()) to journalroster.json, never
    dropping anyone, so a member who leaves mid-session still has a seat for the roll calls before."""
    if year != date.today().year:
        return
    path = os.path.join(DATA, str(year), "journalroster.json")
    kept = load(path, {"H": {}, "S": {}})
    d = load(os.path.join(DATA, str(year), "legislators.json"), {})
    for m in (d.get("legislators") if isinstance(d, dict) else d) or []:
        h, dist = m.get("house"), str(m.get("district") or "")
        last, _, first = (m.get("fullName") or "").partition(", ")
        if h in ("H", "S") and dist.isdigit() and last:
            for given in dict.fromkeys(w for w in first.split() if w[:1].isalpha()):
                kept.setdefault(h, {}).setdefault(journal_name(last, given), str(int(dist)))
    save(kept, path)


# ---- matching roll calls to the API's votes ----------------------------------------------------------------------

def api_votes(year):
    """[(house, day, bill, key, (y, n, a), time, code)] for every floor vote the API (or 2024's status pages) records."""
    out = []
    folder = os.path.join(DATA, str(year))
    bills = os.path.join(folder, "bills")
    for name in sorted(os.listdir(bills)) if os.path.isdir(bills) else []:
        b = load(os.path.join(bills, name), {})
        num = b.get("billNumber") or b.get("bill") or name[:-5]
        kind = re.match(r"[A-Z]+", num)
        if not kind:
            continue
        key_ = f"{kind.group(0)}{int(re.sub(r'\D', '', num) or 0)}"
        if b.get("actionHistoryList") is not None:
            for a in b["actionHistoryList"]:
                vid, code = (a.get("voteID") or "").strip(), a.get("actionCode") or ""
                if not vid or a.get("voiceVote") == "1" or code[1:3] == "CA" or a.get("voteHouse") not in ("H", "S"):
                    continue
                m = re.match(r"(\d+)-(\d+)-(\d+)$", a.get("voteStr") or "")
                when = stamp(a.get("actionDate"))
                out.append((a["voteHouse"], when[:10], key_, a["voteHouse"] + vid,
                            tuple(map(int, m.groups())) if m else None, when, code))
            continue
        for r in load(os.path.join(folder, "status", f"{num}.json"), []):
            m = re.search(r"voteid=(\d+)&house=([HS])", r.get("voteLink") or "")
            if not m or "voice" in (r.get("vote") or "").lower():
                continue
            t = re.match(r"(\d+) (\d+) (\d+)$", r.get("vote") or "")
            when = stamp(re.sub(r"[()]", "", r.get("date") or ""))
            out.append((m.group(2), when[:10], key_, m.group(2) + m.group(1), tuple(map(int, t.groups())) if t else None,
                        when, r.get("action") or ""))
    return out


def stamp(d):
    """ "2026-01-19 11:07:38.010", "2/18/2025 3:38 PM" or "2/18/2024 3:38:00 PM" -> "YYYY-MM-DD HH:MM"."""
    d = (d or "").strip()
    m = re.match(r"(\d+)/(\d+)/(\d{4})(?:\s+(\d+):(\d+)(?::\d+)?\s*([AP]M)?)?", d)
    if m:
        hh = int(m.group(4) or 0)
        if m.group(6):
            hh = hh % 12 + (12 if m.group(6) == "PM" else 0)
        return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d} {hh:02d}:{m.group(5) or '00'}"
    return d[:16]


def match(year):
    """Each Journal roll call on a bill -> the API's vote key. Returns ({key: (file, index, tallyDiffers)}, unmatched
    [(file, index, why)])."""
    j = load(os.path.join(DATA, str(year), "journal.json"), {})
    groups = {}
    for v in api_votes(year):
        groups.setdefault((v[0], v[1], v[2]), []).append(v)
    for g in groups.values():
        g.sort(key=lambda v: v[5])
    used, found, unmatched = set(), {}, []
    left = {}
    for name in sorted(j.get("files") or {}):
        f = j["files"][name]
        h = name[0].upper()
        for i, r in enumerate(f.get("rolls") or []):
            if not r.get("bill"):
                unmatched.append((name, i, "no bill"))
                continue
            cands = [v for v in groups.get((h, f.get("date"), r["bill"]), []) if v[3] not in used]
            hit = next((v for v in cands if v[4] and list(v[4]) == r["tally"]), None)
            if not hit:  # a vote on another day (a journal dated by its legislative day): the same tally within a day
                near = [v for (hh, day, bill), g in groups.items() if hh == h and bill == r["bill"] and day and f.get("date")
                        and abs((date.fromisoformat(day) - date.fromisoformat(f["date"])).days) == 1 for v in g]
                hit = next((v for v in near if v[3] not in used and v[4] and list(v[4]) == r["tally"]), None)
            if hit:
                used.add(hit[3])
                found[hit[3]] = (name, i, False)
            else:
                left.setdefault((h, f.get("date"), r["bill"]), []).append((name, i))
    for k, rest in left.items():
        cands = [v for v in groups.get(k, []) if v[3] not in used]
        if len(rest) == 1 and len(cands) == 1:  # one roll call and one vote left on the bill that day: the tallies differ
            used.add(cands[0][3])
            found[cands[0][3]] = (rest[0][0], rest[0][1], True)
        else:
            unmatched += [(n, i, "no API vote" if not cands else "tallies differ") for n, i in rest]
    return found, unmatched


def build(year):
    """journalvotes.json for one year: each matched roll call on a bill the site keeps, in votes.json's shape."""
    j = load(os.path.join(DATA, str(year), "journal.json"), {})
    if not j.get("files"):
        return {}
    names = roster(year)
    found, unmatched = match(year)
    out, unmapped, differ, short = {}, set(), [], []
    for key, (fname, i, differs) in found.items():
        r = j["files"][fname]["rolls"][i]
        if not r["bill"].startswith(KEEP) or re.match(r"[HS]CR", r["bill"]):
            continue
        if differs:  # the Journal's tally isn't the API's (nor the vote pages'): its names aren't used
            differ.append(key)
            continue
        if not sound(r):  # the Journal's names don't add up to its own tally (its slips: test/data_check.py's LOOK)
            short.append(key)
            continue
        h = key[0]
        seats = {names.get(h, {}).get(nm) for k in ("yeas", "nays", "absent") for nm in r.get(k) or []}
        v = {"src": "journal", "file": fname, "head": [r.get("as", ""), r.get("motion", ""), j["files"][fname].get("date", "")],
             "ok": True, **({"tallyDiffers": True} if differs else {})}
        for k in ("yeas", "nays", "absent"):
            v[k] = []
            for nm in r.get(k) or []:
                nm = re.sub(r"^(?:Representatives?|Senators?) ", "", nm)  # (read so before 2026-12-06)
                last, _, ini = nm.rpartition(" ")
                dist = names.get(h, {}).get(nm, "")
                if last == "?":  # an initial alone: the one member with it not otherwise in the roll call
                    left = {d for n, d in names.get(h, {}).items() if n.endswith(f" {ini}") and d not in seats}
                    dist = left.pop() if len(left) == 1 else ""
                    nm = last = next((n.rsplit(" ", 1)[0] for n, d in names.get(h, {}).items() if d == dist and n.endswith(f" {ini}")), "?")
                if not dist:
                    unmapped.add(f"{h} {nm}")
                v[k].append([f"{last}, {ini}" if re.fullmatch(r"[A-Z]\.", ini) else nm, dist])  # ("Adams": 2025)
        out[key] = v
    save(out, os.path.join(DATA, str(year), "journalvotes.json"))
    rolls = sum(len(f.get("rolls") or []) for f in j["files"].values())
    why = {}
    for _, _, w in unmatched:
        why[w] = why.get(w, 0) + 1
    print(f"{year} journals: {rolls} roll calls, {len(found)} matched to the API's votes, {len(out)} on bills kept "
          f"(names not used: {len(differ)} whose tally isn't the API's, {sorted(differ)[:6]}; {len(short)} whose names don't "
          f"add up to the tally, {sorted(short)[:6]}); "
          f"unmatched {why or 0}; names without a seat: {sorted(unmapped) or 'none'}", flush=True)
    return out


# ---- checking against the saved vote pages ------------------------------------------------------------------------

def compare(year, show=40):
    """Every roll call journalvotes.json and votes.json (the svotes pages) both have: (same, [differences]). Members are
    compared by seat (the pages print "Acton, C.K.", the Journals "Acton C."); a name with no seat by its last name."""
    jv = load(os.path.join(DATA, str(year), "journalvotes.json"), {})
    sv = load(os.path.join(DATA, str(year), "votes.json"), {})
    same, diffs = 0, []
    for key in sorted(k for k in jv if k in sv):
        a, b = jv[key], sv[key]
        problems = []
        # (The pages gave no district for members gone by the time they were read: "Burton, J."; those by last name.)
        # (A Journal's member whose seat the pages didn't give is matched by last name: "Moss, J." beside Carol Moss's 34.)
        seats = {str(int(d)) for k in ("yeas", "nays", "absent") for n, d in b.get(k) or [] if str(d).isdigit()}
        for k in ("yeas", "nays", "absent"):
            ja = {str(int(d)) if str(d).isdigit() and str(int(d)) in seats else n.split(",")[0] for n, d in a.get(k) or []}
            sa = {str(int(d)) if str(d).isdigit() else n.split(",")[0] for n, d in b.get(k) or []}
            if len(a.get(k) or []) != len(b.get(k) or []):
                problems.append(f"{k} {len(a.get(k) or [])} vs {len(b.get(k) or [])}")
            if ja != sa:
                problems.append(f"{k}: journal only {sorted(ja - sa)[:4]}, pages only {sorted(sa - ja)[:4]}")
        if problems:
            diffs.append((key, a.get("head"), problems))
        else:
            same += 1
    if show:
        print(f"{year} compare: {same + len(diffs)} roll calls in both, {same} the same, {len(diffs)} differ", flush=True)
        for key, head, problems in diffs[:show]:
            print(f"  {key} {head[:1] + head[2:] if head else ''}: {'; '.join(problems)}", flush=True)
        floor = [k for k in sv if k[:1] in "HS"]
        print(f"{year} compare: {len(floor)} floor votes saved from the pages, {len([k for k in floor if k not in jv])} "
              f"without a Journal roll call", flush=True)
    return same, diffs


def checks(year):
    """For test/data_check.py: [(kind, message)].
    FAIL: a name with no seat; more than 3% of the roll calls matched on kept bills whose names don't add up to the
    Journal's own tally (a reader gone wrong: the Journals' own slips are fewer, LOOK); more than 1% of the roll calls the
    Journal and a saved vote page both have disagreeing on a member (fewer: the records' own differences, LOOK); over 5%
    of a session's recorded floor votes on kept bills naming no members though its Journals are read.
    LOOK: Journal roll calls on kept bills not matched to an API vote, those whose tally isn't the API's, and how many
    recorded floor votes name members."""
    out = []
    j = load(os.path.join(DATA, str(year), "journal.json"), {})
    if year < FIRST or not j.get("files"):
        return out
    jv = load(os.path.join(DATA, str(year), "journalvotes.json"), {})
    pages = load(os.path.join(DATA, str(year), "votes.json"), {})
    # (Only where the Journal's names are used: a saved vote page wins.)
    unseated = sorted({f"{k[0]} {n}" for k, v in jv.items() if k not in pages for x in ("yeas", "nays", "absent")
                       for n, d in v.get(x) or [] if not d})
    if unseated:
        out.append(("FAIL", f"{year}: {len(unseated)} names in the Journals with no seat (journalroster.json?), e.g. {unseated[:4]}"))
    found, unmatched = match(year)
    rolls = {k: j["files"][f]["rolls"][i] for k, (f, i, _) in found.items()}
    kept = {k: r for k, r in rolls.items() if r["bill"].startswith(KEEP) and not re.match(r"[HS]CR", r["bill"])}
    differ = sorted(k for k in kept if found[k][2])
    short = sorted(f"{k} {r['as']} ({found[k][0]})" for k, r in kept.items() if not found[k][2] and not sound(r))
    if short:
        kind = "FAIL" if len(short) > 0.03 * max(1, len(kept)) else "LOOK"
        out.append((kind, f"{year}: {len(short)} of {len(kept)} Journal roll calls on kept bills whose names don't add up "
                          f"to the Journal's own tally (names not used), e.g. {short[:3]}"))
    if differ:
        out.append(("LOOK", f"{year}: {len(differ)} Journal roll calls whose tally isn't the API's (names not used), e.g. "
                            f"{[(k, kept[k]['as'], kept[k]['tally']) for k in differ[:3]]}"))
    same, diffs = compare(year, show=0)
    if diffs:
        kind = "FAIL" if len(diffs) > 0.01 * (same + len(diffs)) else "LOOK"
        out.append((kind, f"{year}: {len(diffs)} of {same + len(diffs)} roll calls where the Journal and the saved vote page "
                          f"disagree, e.g. {[(k, h[0] if h else '', p[:1]) for k, h, p in diffs[:3]]}"))
    blank = sorted(n for n, f in j["files"].items() if not f.get("date"))
    if blank:  # (the Senate's of 2026-01-26, s0007, is an image: no text to read)
        out.append(("LOOK", f"{year}: {len(blank)} Journals with no text read (scanned?): {blank[:6]}"))
    lost = [(n, i, w) for n, i, w in unmatched if w != "no bill" and (j["files"][n]["rolls"][i]["bill"] or "").startswith(KEEP)]
    if lost:
        out.append(("LOOK", f"{year}: {len(lost)} Journal roll calls on kept bills not matched to an API vote, e.g. "
                            f"{[(n, j['files'][n]['rolls'][i]['as'], w) for n, i, w in lost[:3]]}"))
    sv = load(os.path.join(DATA, str(year), "votes.json"), {})
    api = [v for v in api_votes(year) if v[2].startswith(KEEP) and v[4]]
    bare = [f"{v[2]} {v[3]} {v[1]}" for v in api if v[3] not in jv and v[3] not in sv]
    out.append(("LOOK", f"{year}: {len(api) - len(bare)} of {len(api)} recorded floor votes on kept bills name the members "
                        f"({len([v for v in api if v[3] in jv and v[3] not in sv])} from the Journals alone); without "
                        f"names: {bare[:4]}"))
    listed = (j.get("list") or {}).get("files") or list(j["files"])
    if len(api) >= 100 and len(bare) > 0.05 * len(api) and len(j["files"]) >= 0.9 * len(listed):
        out.append(("FAIL", f"{year}: {len(bare)} of {len(api)} recorded floor votes name no members though the Journals are read"))
    return out


def main():
    args = sys.argv[1:]
    minutes = float(args[args.index("--minutes") + 1]) if "--minutes" in args else 15
    if "--years" in args:
        years = [int(y) for y in args[args.index("--years") + 1].split(",")]
    else:  # the shared window's sessions, the newest first (and next year's from November, once its folder exists)
        years = sorted({y for y in W.years(ahead=1 if date.today().month >= 11 else 0) if y >= FIRST}, reverse=True)
    for y in years:
        keep_roster(y)
    if "--offline" not in args:
        download(years, minutes)
    for y in years:
        if os.path.exists(os.path.join(DATA, str(y), "journal.json")):
            build(y)
            if "--compare" in args:
                compare(y)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""The Oklahoma Senate's floor roll calls and its committees' votes, by member, from the Senate Journal (2026-12-30, the
owner's ok of the build order that day: "The more I can move off legiscan the better"). LegiScan's copy has the Senate's
floor roll calls but no committee votes; the Journal prints both, the committee reports with each member's vote:

     HB 3239 − Agriculture and Wildlife
     Ayes: Bullard, Burns, Green, Hicks, Kern, Murdock, Nice, Pederson, Wingard
     Nays: Grellner, Prieto, Woods

and each roll call with its question, names and result:

     On the question of passage of the bill and emergency, the vote resulted as follows:
     Aye: Alvord, Bergstrom, ... Weaver and Woods.--34.
     Nay: Burns, Deevers, ... Standridge and Wingard.--10.
     Excused: Howard, Murdock, Sacchieri and Stewart.--4.
     The bill and emergency passed.

(a senator present but not voting is shown voting Nay under Rule 8-31B: "The Chair advised that Senator Hall, having been
present in the Chamber during the vote on HB 2979 would be shown voting Nay").

The files: accessible.oksenate.gov/calendar/journals?field_journals_files_date_value=<MM>/01/<year> lists a month's
(sites/default/files/<upload month>/sj<yyyymmdd>[_n].pdf; a corrected copy is uploaded under a new name, sometimes
weeks later, and replaces the day's earlier one); robots.txt (Drupal's stock file) allows them. The accessible site is
the Senate's own plain-HTML copy of www.oksenate.gov, which a Sucuri script challenge guards (never worked around).

Download (`python3 states/ok/senate_journal.py [--minutes N] [year ...]`, the LegiScan job's Oklahoma steps): this
year's and last year's month lists (from January to this month), February to May (the regular session) each run at most
every LIST_EVERY hours, else once a week; the window's older years (states/window.py) listed whole once; each new file once (3 s apart, as statebilltracker.org); `pdftotext -layout`. Kept in
data/ok/senate_journal/<year>.json.gz: {"days": {"20260423": {"url", "floor": [vote, ...], "comm": [report, ...]}},
"listed": time, "bad": {url: why}}; each file's text in <year>_texts.json.gz ({day: {"url", "text"}}), so a new
parse() (VERSION) reads them again without a download; the PDFs aren't kept. A vote: {"bill": "HB3016", "question": "passage of the bill
and emergency", "aye": [names], "nay": [...], "excused": [...], "counts": {"aye": 34, ...}, "result": "passed"}; a
report: {"bill": "SB1144", "cs": true, "committee": "Joint Committee on Appropriations and Budget", "motion": "DO PASS,
As Amended", "aye": [...], "nay": [...]}. states/ok/convert.py's senate_roll_calls() puts them on the records.

Usage: python3 states/ok/senate_journal.py --parse file.pdf|file.txt   (prints what one journal says)
"""
import gzip, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import date, datetime

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

DIR = os.path.join(HERE, "data", "ok", "senate_journal")
UA = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
LIST = "https://accessible.oksenate.gov/calendar/journals?field_journals_files_date_value={m:02d}/01/{y}"
PAUSE = 3.0
LIST_EVERY = 4 * 3600      # in session (February to May)
LIST_OUT = 7 * 86400       # out of it
VERSION = 3                # a new parse() reads every kept file again
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                      "September", "October", "November", "December"], 1)}


def heading_day(text):
    """The day a journal prints at its head ("Third Legislative Day, Tuesday, February 4, 2025" -> "20250204"), or None.
    A file's name can be another day's: on 2026-12-30, sj20250204.pdf (uploaded September 2025) was February 5's
    journal; February 4's own was still at its first address, under the 2025-02 folder."""
    m = re.search(r"Legislative Day, \w+day, (\w+) (\d{1,2}), (\d{4})", text[:3000])
    return f"{m.group(3)}{MONTHS[m.group(1)]:02d}{int(m.group(2)):02d}" if m and m.group(1) in MONTHS else None


class Blocked(Exception):
    pass


_last = [0.0]


def get(url):
    wait = _last[0] + PAUSE - time.time()
    if wait > 0:
        time.sleep(wait)
    _last[0] = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=75) as r:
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


# ---------------------------------------------------------------- reading one journal

PAGE = re.compile(r"^\s*(?:\d+\s+)?Senate Journal\s*$|^\s*[\w-]+ (?:Legislative|Extraordinary Session) Day, \w+, \w+ \d+, \d{4}(?:\s+\d+)?\s*$|"
                  r"^\s*\d+\s*$", re.I)
BILL = r"(?:CS for |ENGR\. |ENR\. |ENGROSSED |ENROLLED )?(HB|SB|HJR|SJR)\s*(\d{1,4})"
HEADING = re.compile(r"^[A-Z][A-Za-z0-9 ,'&/–—-]{3,}$")  # (mostly capitals: is_heading())
MOTION = re.compile(r"^([A-Z][A-Z ]+(?:,\s*[A-Za-z ,]+)?):$")
REPORT = re.compile(r"^(CS for )?(HB|SB|HJR|SJR)\s*(\d{1,4})\s*[−–—-]\s*(.+?)$")
QUESTION = re.compile(r"^On the question of (.+?),? the vote resulted as follows:?$", re.I)
# A motion put to a roll call: "Senator Bergstrom moved that HB 3004 become law notwithstanding the veto of the Governor,
# which motion was declared adopted upon roll call as follows:".
ROLL_MOTION = re.compile(r"^(.*?moved.+?)(?:,? which motion (?:was )?(?:declared )?(adopted|failed|lost|carried|prevailed))?"
                         r"(?:,)? (?:upon|by the following|on) roll call(?: vote)? as follows:?$", re.I)
LISTED = re.compile(r"^(Aye|Nay|Excused|Constitutional Privilege|Vacant|Not Voting|Present)s?:\s*(.*)$", re.I)
RESULT = re.compile(r"^The (.{0,80}?)\s(passed|failed|was adopted|was declared adopted|was not adopted|were adopted|"
                    r"were not adopted|carried|failed of adoption|lost|prevailed)\b", re.I)
# ("The presiding officer declared that by a constitutional three-fourths vote ... the Governor's veto of HB 3004 has been
# overridden.")
OVERRIDE = re.compile(r"veto of .{0,30}? has been (overridden|sustained)|veto (?:was|is) (sustained|overridden)", re.I)
CHAIR = re.compile(r"Senators? ([A-Z][\w' -]+?(?:(?:,| and) [A-Z][\w' -]+?)*),? having been present in the Chamber during "
                   r"the vote on .{0,40}?would be shown voting (Aye|Nay)", re.I)


# A result run on after the last list or note with no blank line between ("...Mann and Pugh.--3. The bill and emergency
# passed.").
# And each list, and a committee report's next heading, where no blank line comes first ("...Jett.--1. Excused: Boren",
# "...Pugh, Rader DO PASS, As Amended:").
SPLIT = re.compile(r"(?<=\.)\s+(?=The (?:bill|resolution|joint resolution|measure|emergency|motion|conference committee report|"
                   r"JCR|CCR)\b[^.]{0,60}?\b(?:passed|failed|adopted|carried|lost|prevailed)\b)|"
                   r"(?<=[.A-Za-z)])\s+(?=(?:Ayes?|Nays?|Excused|Constitutional Privilege|Vacant|Not Voting):)|"
                   r"(?<=[.A-Za-z])\s+(?=(?:DO PASS|DO NOT PASS)\b[^:]{0,60}:$)|"
                   r"(?<=[A-Za-z])\s+(?=(?:CS for )?(?:HB|SB|HJR|SJR)\s*\d{1,4}\s*[−–—-]\s)", re.I)
# (Not after a colon or semicolon: "The vote thereby resulted as follows: Aye: 41; Nay: 1; Excused: 6." is the Chair's count.)


def blocks(text):
    """The journal's paragraphs, page headers and numbers dropped, a paragraph a page break cut in two joined again."""
    out, cur = [], []
    for line in text.replace("\f", "\n").splitlines():
        if PAGE.match(line):
            continue
        if not line.strip():
            if cur:
                out.append(cur)
                cur = []
            continue
        cur.append(line.strip())
    if cur:
        out.append(cur)
    joined = []
    for b in out:
        t = " ".join(b)
        # (Cut by a page: the last ended mid-list, ",", "and" or "--", or this one goes on in lower case.)
        if joined and (re.search(r"(,|\band|--|\bthe|\bof)$", joined[-1]) or re.match(r"[a-z]|\d+\.$", t)):
            joined[-1] += " " + t
        else:
            joined.append(t)
    return [re.sub(r"\s+", " ", t).strip() for t in joined]


def names(t):
    """"Alvord, Bergstrom, ... Weaver and Woods.--34." -> (["Alvord", ..., "Woods"], 34); "None." -> ([], 0)."""
    m = re.search(r"\.?\s*(?:-\s*)+(\d+)\.?\s*$", t)  # (".--34.", ".- -34." where a line broke in the dashes)
    n = int(m.group(1)) if m else None
    t = t[:m.start()] if m else t
    t = re.sub(r"[.\s-]+$", "", t.strip())
    if re.fullmatch(r"(?i)none", t.strip()):
        return [], 0
    parts = [p.strip() for p in re.split(r",\s*|\s+and\s+", t) if p.strip()]
    return parts, n if n is not None else len(parts)


def is_heading(b):
    letters = [c for c in b if c.isalpha()]
    return bool(HEADING.match(b)) and len(b) < 80 and letters and sum(c.isupper() for c in letters) >= 0.85 * len(letters)


def motion_of(section, question):
    """The kind of vote, as the House's roll calls name theirs (states/ok/house_votes.py): "THIRD READING", "FOURTH
    READING" (the House's amendments accepted, the bill passed again), "CONFERENCE COMMITTEE REPORT", "VETO OVERRIDE",
    "EMERGENCY" (the emergency clause voted alone), else the question in capitals."""
    s, q = section.upper(), question.upper()
    if "NOTWITHSTANDING" in q or "VETO OVERRIDE" in s:
        return "VETO OVERRIDE"
    if re.match(r"PASSAGE OF THE EMERGENCY\b", q):
        return "EMERGENCY"
    if re.search(r"\bHAS\b|HOUSE AMENDMENT", s):
        return "FOURTH READING"
    if re.search(r"\bCCR\b|\bJCR\b|CONFERENCE", s):  # (JCR: the joint committee's report, Oklahoma's conference)
        return "CONFERENCE COMMITTEE REPORT"
    if s.startswith("THIRD READING") or (re.match(r"PASSAGE OF THE", q) and s in ("GENERAL ORDER", "")):
        return "THIRD READING"
    return q


def parse(text):
    """{"floor": [vote ...], "comm": [report ...]} from one journal's text."""
    floor, comm = [], []
    section, motion, bill, vote = "", "", None, None
    for b in (part for blk in blocks(text) for part in SPLIT.split(blk)):
        if is_heading(b):
            section = b
            vote = None
            m = re.search(BILL + r"\b", b)
            if m:
                bill = m.group(1) + m.group(2)
            continue
        m = MOTION.match(b)
        if m and section.startswith("COMMITTEE REPORT"):
            motion = m.group(1).strip()
            continue
        if section.startswith("COMMITTEE REPORT"):
            m = REPORT.match(b)
            if m:
                # (A coauthor added in the report: "HB 1234 − Education, Coauthored by Senator Hicks".)
                committee = re.split(r",\s*(?:Co)?[Aa]uthored by\b", m.group(4))[0].strip()
                comm.append({"bill": m.group(2) + m.group(3), "cs": bool(m.group(1)), "committee": committee,
                             "motion": motion, "aye": [], "nay": []})
                continue
            m = LISTED.match(b)
            if m and comm:
                kind = m.group(1).lower()
                if kind in ("aye", "nay"):
                    comm[-1][kind] += names(m.group(2))[0]
                continue
        m = re.match(BILL + r"\b", b)
        if m:
            bill = m.group(1) + m.group(2)
        m = QUESTION.match(b) or ROLL_MOTION.match(b)
        if m:
            mb = re.search(BILL + r"\b", m.group(1))
            vote = {"bill": mb.group(1) + mb.group(2) if mb else bill, "question": m.group(1).strip(), "section": section,
                    "aye": [], "nay": [], "excused": [], "other": [], "counts": {}, "result": ""}
            vote["motion"] = motion_of(section, vote["question"])
            if m.re is ROLL_MOTION and m.group(2):
                vote["result"] = m.group(2).lower()
            if "CORRECTION" not in section.upper():  # (a journal correction restates an earlier day's vote: its lists
                floor.append(vote)                    # are read into this one, which is dropped)
            continue
        if vote is None:
            continue
        m = LISTED.match(b)
        if m and re.match(r"\d", m.group(2)):
            continue  # (the Chair's count after a correction, "Aye: 35; Nay: 8; Excused: 5.")
        if m:
            kind = m.group(1).lower()
            ns, n = names(m.group(2))
            key = {"aye": "aye", "nay": "nay", "excused": "excused"}.get(kind, "other")
            vote[key] += ns
            vote["counts"][key] = vote["counts"].get(key, 0) + n
            continue
        m = CHAIR.search(b)
        if m:
            how = m.group(2).lower()
            for who in re.split(r",\s*|\s+and\s+", m.group(1)):
                who = who.strip()
                for k in ("aye", "nay", "excused", "other"):
                    if who in vote[k]:
                        vote[k].remove(who)
                        vote["counts"][k] = vote["counts"].get(k, 1) - 1
                vote[how].append(who)
                vote["counts"][how] = vote["counts"].get(how, 0) + 1
            continue
        m = OVERRIDE.search(b)
        if m:
            vote["result"] = "adopted" if (m.group(1) or m.group(2)).lower() == "overridden" else "failed"
            vote = None
            continue
        m = RESULT.match(b)
        if m:
            if not vote["result"]:
                vote["result"] = m.group(2).lower()
                vote["what"] = m.group(1).strip()
            vote = None
            continue
        if re.match(BILL + r"\b", b) or b.startswith("Senator "):
            vote = None  # (the next item: a vote's lists come right after its question)
    return {"floor": [v for v in floor if v["aye"] or v["nay"]], "comm": comm}


# ---------------------------------------------------------------- download

def path(year):
    return os.path.join(DIR, f"{year}.json.gz")


def texts_path(year):
    return os.path.join(DIR, f"{year}_texts.json.gz")


def load_texts(year):
    try:
        with gzip.open(texts_path(year), "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_texts(year, t):
    os.makedirs(DIR, exist_ok=True)
    tmp = texts_path(year) + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(t, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    os.replace(tmp, texts_path(year))


def load(year):
    try:
        with gzip.open(path(year), "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"days": {}, "listed": 0, "bad": {}}


def save(year, d):
    os.makedirs(DIR, exist_ok=True)
    tmp = path(year) + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    os.replace(tmp, path(year))


def listed(year, today, deadline=None):
    """([(day "20260423", url)] the year's files, the day's latest upload last; whether every month's list was read). A
    month whose list fails (the server's own 504 after a minute: 2024's lists on 2026-12-30) or past the deadline is
    left for another run."""
    out, whole = [], True
    for m in range(1, (today.month if today.year == year else 12) + 1):
        if deadline and time.time() > deadline:
            whole = False
            break
        try:
            page = get(LIST.format(m=m, y=year))
        except Blocked:
            raise
        except Exception as e:  # noqa: BLE001 (a slow or failing list: another run)
            print(f"ok senate journal {year}-{m:02d}: list not read ({type(e).__name__}: {str(e)[:80]})", flush=True)
            whole = False
            continue
        if not page:
            continue
        # (The names have typos: April 6, 2026's is sj20250406_0.pdf, February 23's sj20060223.pdf, a joint session's
        # sjJ20260303.pdf. A file named for this page's month is this year's, whatever year its name says.)
        for url, day in re.findall(r'href="(https://accessible\.oksenate\.gov/sites/default/files/(?:\d{4}-\d\d/)?sj[A-Za-z]?(\d{8})(?:_\d+)?\.pdf)"',
                                   page.decode("utf-8", "replace")):
            if day[4:6] == f"{m:02d}":
                out.append((f"{year}{day[4:]}", url))
            elif day[:4] == str(year):
                out.append((day, url))
    # (A day's copies in upload order: the folder's month, then the "_n" suffix.)
    def order(x):
        mm = re.search(r"/files/(\d{4}-\d\d)/sj[A-Za-z]?\d{8}(?:_(\d+))?\.pdf$", x[1])
        return (x[0], mm.group(1) if mm else "", int(mm.group(2) or -1) if mm else -1)
    return sorted(set(out), key=order), whole


def run(years, minutes=6):
    deadline = time.time() + minutes * 60
    today = date.today()
    for year in years:
        d = load(year)
        texts = load_texts(year)
        if d.get("version") != VERSION:
            # (A new parse(): every kept text read again, no download; each under the day it prints.)
            # (A day's own file wins over another day's file that turned out to be the same day's journal.)
            texts = {heading_day(t["text"]) or day: t for day, t in sorted(texts.items(), key=lambda x: heading_day(x[1]["text"]) == x[0])}
            days = {day: dict(parse(t["text"]), url=t["url"]) for day, t in texts.items()}
            d = {"days": days, "listed": d.get("listed") or 0, "bad": d.get("bad") or {}, "version": VERSION,
                 "alias": d.get("alias") or {}}
            save_texts(year, texts)
            save(year, d)
            print(f"ok senate journal {year}: {len(days)} kept texts read again", flush=True)
        session = 2 <= today.month <= 5 and year == today.year
        if year < today.year - 1 and d.get("listed"):
            continue  # (an older year of the window: listed whole once, its corrections since aren't looked for)
        if time.time() - (d.get("listed") or 0) < (LIST_EVERY if session else LIST_OUT):
            print(f"ok senate journal {year}: listed {datetime.fromtimestamp(d['listed']):%Y-%m-%d %H:%M} already", flush=True)
            continue
        files, whole = listed(year, today, deadline)
        latest = {}
        for day, url in files:
            latest[day] = url
        n = 0
        try:
            alias = d.setdefault("alias", {})
            for day, url in sorted(latest.items()):
                if (d["days"].get(day) or {}).get("url") == url or url in d["bad"] or url in alias:
                    continue
                if time.time() > deadline:
                    print(f"ok senate journal {year}: out of time; the rest next run", flush=True)
                    break
                pdf = get(url)
                if not pdf:
                    d["bad"][url] = "missing"
                    continue
                text = text_of(pdf)
                real = heading_day(text) or day
                if real != day:
                    # (Another day's journal under this day's name: kept as the day it prints, unless that day's own file
                    # is read; this day's own copy looked for at its first address, the day's own month folder.)
                    alias[url] = real
                    print(f"ok senate journal {day}: the file is {real}'s journal", flush=True)
                    if real not in d["days"]:
                        d["days"][real], texts[real] = dict(parse(text), url=url), {"url": url, "text": text}
                    first = f"https://accessible.oksenate.gov/sites/default/files/{day[:4]}-{day[4:6]}/sj{day}.pdf"
                    if first == url or first in d["bad"]:
                        continue
                    pdf = get(first)
                    text = text_of(pdf) if pdf else ""
                    if not pdf or heading_day(text) != day:
                        d["bad"][first] = "missing" if not pdf else f"{heading_day(text)}'s journal"
                        continue
                    url = first
                got = parse(text)
                d["days"][day] = dict(got, url=url)
                texts[day] = {"url": url, "text": text}
                n += 1
                print(f"ok senate journal {day}: {len(got['floor'])} roll calls, {len(got['comm'])} committee reports", flush=True)
            else:
                if whole:
                    d["listed"] = time.time()
        finally:  # (what's read is kept when a block or an error stops the run)
            save(year, d)
            save_texts(year, texts)
        print(f"ok senate journal {year}: {n} new, {len(d['days'])} days kept", flush=True)


def votes(year):
    return load(year).get("days") or {}


def main(argv):
    if "--parse" in argv:
        f = argv[argv.index("--parse") + 1]
        text = text_of(open(f, "rb").read()) if f.endswith(".pdf") else open(f).read()
        got = parse(text)
        for v in got["floor"]:
            print("FLOOR", v["bill"], "|", v["question"], "|", v["counts"], len(v["aye"]), len(v["nay"]), len(v["excused"]), "|", v["result"])
        for r in got["comm"]:
            print("COMM ", r["bill"], r["cs"], "|", r["committee"], "|", r["motion"], "|", len(r["aye"]), len(r["nay"]))
        return
    minutes = float(argv[argv.index("--minutes") + 1]) if "--minutes" in argv else 6
    # (This year first, then last year's (the Legislature's first year is half of its records; listed weekly once its
    # session is over), then the window's older years, each read whole once: 2023-24 is still on the site.)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    from states import window as W
    years = [int(a) for a in argv if re.fullmatch(r"20\d\d", a)] or sorted(W.years(), reverse=True)
    try:
        run(years, minutes)
    except Blocked as e:
        print(f"ok senate journal: stopped: {e} (a firewall or rate limit: not worked around; what's read is kept)", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])

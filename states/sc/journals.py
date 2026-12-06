#!/usr/bin/env python3
"""South Carolina's floor roll calls member by member, from the House and Senate Journals (2026-12-06, the owner's
decision; states/sc/NOTES.md).

Why. The roll calls were read from /votehistory (a list per chamber and a PDF per roll call) until robots.txt began
barring /query, /votehistory and /pdfvotehistory.php (about 2026-12-01; a request to the Legislative Services Agency is
pending: notes/data-requests.md). The Journals print the same roll calls with every member named, and robots.txt
(re-read 2026-12-06: "User-Agent:*" bars /images/, /jpeg/, /gif/, /dashboard/, /sys/, /query, /votehistory and
/pdfvotehistory.php; AhrefsBot and Riddler are barred from everything; no crawl delay) allows them. Roll calls saved from
/votehistory stay and are still built; the Journals fill the rest and everything from now on.

Where. One page a chamber a day: /sess126_2025-2026/hj25/20250212 (House Journal; .htm answers with a redirect to it),
/sess126_2025-2026/sj26/20260429 (Senate). The days are the ones the bills' histories link ("journal":
"/sess126_2025-2026/hj25/20250212.htm#p34", fetch.py's bills.json): every day a kept bill did anything, about 230 a
General Assembly; a few prefiling links fall in the year before (sj24 in the 126th). Pages are 100-500 KB of plain HTML
(ISO-8859-1), served with Last-Modified: journals are corrected after the day (the Senate's of 2026-04-29 was last changed
2026-07-24), so a page is asked for again with If-Modified-Since, less often as it ages (`due()`): 304 costs nothing.
DELAY seconds apart (5; the site sets no crawl delay), with fetch.py's User-Agent, a few minutes a run (`MINUTES`), on
GitHub only. Raw pages are kept gzipped (data/sc/<first year>/journals/<book>/<day>.htm.gz, about 50 KB each) so the
parser can change without reading them again; journals/state.json keeps each page's Last-Modified and when it was read
and checked.

What a roll call looks like.
  House:  <center> Yeas 105; Nays 0</center> / Those who voted in the affirmative are: / <pre>Alexander   Anderson ...
          G. M. Smith ...</pre> / <center><b>Total--105</b></center> / Those who voted in the negative are: / ... /
          "So, the Bill was read the second time and ordered to third reading."
  Senate: The question being the second reading of the Bill. / The "ayes" and "nays" were demanded and taken, resulting
          as follows: / <center><b>Ayes 42; Nays 1</b></center> / AYES / <pre>...</pre> / Total--42 / NAYS / ... /
          ABSTAIN / ... / "There being no further amendments, the Bill, as amended, was read the second time, passed and
          ordered to a third reading."
The bill is the last "<a href="/billsearch.php?billnumbers=3020&session=126...">H. 3020</a> (Word version) --" block
before the roll call (the item taken up). Members are named by surname, with initials where two share it ("G. M.
Smith", "J. L. Johnson", "B. Newton"), in three columns. Members who didn't vote aren't named on the roll call: the
converter counts them from the members sitting that day (`sitting()`), "E" when the day's journal records a leave of
absence for them, else "A". What the vote was on comes from the sentence after the names ("So, the amendment was
tabled.") or the question before them (`motion()`); "own" marks the bill's own votes (second and third readings,
concurrence, conference reports, vetoes), the ones the site shows.

Into data/sc/<first year>/journal_votes.json (`build()`, run after the fetch and by `python3 -m states.sc.journals
build`): {"version", "days": {"hj25/20250212": {"date", "house", "leave": [names], "rc": [{"n", "bill", "motion",
"own", "tally": {"Y", "N", "B"}, "names": {"Y": [...], "N": [...], "B": [...]}, "totals": {...}, "q", "so"}]}}}.
`python3 -m states.sc.journals compare 2025` compares every journal roll call with the saved /votehistory ones.
"""
import gzip, html, json, os, re, sys, time, urllib.error, urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime, parsedate_to_datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.sc import profile as P

SITE = "https://www.scstatehouse.gov"
DELAY = 5.0  # seconds between the starts of two requests (robots.txt sets no crawl delay)
MINUTES = 12  # a run's share
VERSION = 1  # the parser's: build() parses every saved page again when it changes
TODAY = date.today()
LINK = re.compile(r"/sess(\d+)_(\d{4})-\d{4}/([hs]j\d\d)/(\d{8})(?:\.htm)?(?:#.*)?$")


def session_of(year):
    return (year - 1773) // 2  # 2025 -> 126


def jdir(year):
    return os.path.join(P.DATA, str(year), "journals")


def load(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def days(year):
    """The journal pages the session's bill histories link: {"hj25/20250212": first seen}, from bills.json."""
    bills = load(os.path.join(P.DATA, str(year), "bills.json"), {}) or {}
    out = set()
    for b in bills.values():
        for h in b.get("history") or []:
            m = LINK.match(h.get("journal") or "")
            if m and int(m.group(1)) == session_of(year):
                out.add(f"{m.group(3)}/{m.group(4)}")
    return sorted(out)


def day_of(key):
    d = key.split("/")[1]
    return date(int(d[:4]), int(d[4:6]), int(d[6:]))


def due(rec):
    """Ask for a page again (If-Modified-Since) when the time since the last check is a third of the page's age then
    (a day's journal is corrected in the days and weeks after; 2026-04-29's Senate Journal three months later), at least
    3 days and at most 180."""
    if not rec or not rec.get("read"):
        return not rec or not rec.get("checked") or rec["checked"] < TODAY.isoformat()  # missing: once a day
    checked = date.fromisoformat(rec["checked"])
    age = (checked - date.fromisoformat(rec["day"])).days
    return (TODAY - checked).days >= min(180, max(3, age // 3))


def get(F, path, since):
    """GET SITE + path with If-Modified-Since: (status, body bytes, Last-Modified). Paced with fetch.py's LAST; a refusal
    raises fetch.py's Refused (stops the run)."""
    for attempt in range(3):
        if F.out_of_time():
            return None, None, None
        wait = F.LAST[0] + DELAY - time.time()
        if wait > 0:
            time.sleep(wait)
        F.LAST[0] = time.time()
        F.STATS["requests"] += 1
        F.STATS["journal requests"] += 1
        headers = {"User-Agent": F.AGENT, "Accept-Encoding": "gzip"}
        if since:
            headers["If-Modified-Since"] = since
        try:
            with urllib.request.urlopen(urllib.request.Request(SITE + path, headers=headers), timeout=90) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = gzip.decompress(body)
                if b"challenge-platform" in body[:20000] or b"Just a moment..." in body[:3000]:
                    raise F.Refused(f"journal {path}: a challenge page")
                return r.status, body, r.headers.get("Last-Modified")
        except F.Refused:
            raise
        except urllib.error.HTTPError as e:
            if e.code == 304:
                return 304, None, since
            if e.code in (401, 403, 429):
                raise F.Refused(f"journal {path}: HTTP {e.code}")
            if e.code == 404:
                return 404, None, None
            F.FAILS[f"journal HTTP {e.code}"] += 1
        except Exception as e:  # noqa: BLE001
            F.FAILS[f"journal {type(e).__name__}"] += 1
        time.sleep(5 * (attempt + 1))
    return None, None, None


def fetch(year, F, minutes=MINUTES):
    """New journal days first (newest first), then pages due a check. Returns the number of pages read or checked."""
    d = jdir(year)
    st_path = os.path.join(d, "state.json")
    st = load(st_path, {}) or {}
    want = days(year)
    new = [k for k in reversed(want) if k not in st or not st[k].get("read")]
    old = sorted((k for k in want if k in st and st[k].get("read") and due(st[k])), key=lambda k: st[k]["checked"])
    queue = [k for k in new if due(st.get(k))] + old
    stop = time.time() + minutes * 60
    n = Counter()
    session = session_of(year)
    for k in queue:
        if time.time() > stop or F.out_of_time():
            break
        rec = st.setdefault(k, {"day": day_of(k).isoformat()})
        status, body, lm = get(F, f"/sess{session}_{year}-{year + 1}/{k}", rec.get("lm"))
        if status is None:
            n["failed"] += 1
            continue
        rec["checked"] = TODAY.isoformat()
        if status == 304:
            n["unchanged"] += 1
        elif status == 404:
            n["not posted"] += 1
        elif body and b"Journal" in body[:3000]:
            path = os.path.join(d, k + ".htm.gz")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            changed = not os.path.exists(path) or gzip.open(path).read() != body
            if changed:
                with gzip.open(path + ".tmp", "wb") as f:
                    f.write(body)
                os.replace(path + ".tmp", path)
            n["new" if not rec.get("read") else ("changed" if changed else "same")] += 1
            rec["read"] = TODAY.isoformat()
            rec["lm"] = lm
        else:
            n["unexpected page"] += 1
        if sum(n.values()) % 20 == 0:
            save(st, st_path)
    save(st, st_path)
    left = len(queue) - sum(n.values())
    print(f"{year} journals: {len(want)} days linked; {dict(n) or 'nothing due'}" + (f"; {left} left for later runs" if left > 0 else ""),
          flush=True)
    return sum(n.values())


# ---- parsing ----------------------------------------------------------------------------------------------------------

BILL = re.compile(r'<a href="/billsearch(?:\.php)?\?billnumbers=(\d+)&(?:amp;)?session=(\d+)[^"]*">\s*([HS])\.\s*\d+\s*</a>\s*'
                  r'\(<a [^>]*>Word</a> version\)', re.I)
TALLY = re.compile(r"^(Yeas|Ayes) (\d+); Nays (\d+)(?:; Abstain (\d+))?(?:; Present (\d+))?$")
TOTAL = re.compile(r"^Total--(\d+)$")
LABEL = {"those who voted in the affirmative are:": "Y", "those who voted in the negative are:": "N", "ayes": "Y",
         "nays": "N", "abstain": "B", "those who abstained are:": "B", "those who voted present are:": "B",
         "present": "B", "yeas": "Y"}


def plain(fragment):
    t = re.sub(r"<[^>]+>", " ", fragment)
    return re.sub(r"\s+", " ", html.unescape(t).replace("\xa0", " ")).strip()


def names_in(pre):
    """A <pre> block's names, three columns: split at two or more spaces."""
    out = []
    for line in html.unescape(re.sub(r"<[^>]+>", "", pre)).replace("\xa0", " ").split("\n"):
        out += [x.strip() for x in re.split(r"\s{2,}", line.strip()) if x.strip()]
    return out


# What a vote was on, from the sentence after the names ("So, ...") or the question before them. The bill's own votes:
# (Checked in order: the first pattern found names the motion.)
MOTIONS = [("Free Conference Powers", False, r"free conference powers"), ("Reconsider", False, r"reconsider"),
           ("Override Veto", True, r"\bveto"),
           ("Conference Report", True, r"report of (?:the )?committee of conference|conference (?:committee )?report"),
           ("Concur", True, r"concur"),
           ("Amendment", False, r"amendment|\bproviso"), ("Table", False, r"\btabl"),
           ("2nd Reading", True, r"read (?:the )?second time|second reading"),
           ("3rd Reading", True, r"read (?:the )?third time|third reading"),
           ("Passage", True, r"\bpassage\b|\bwas passed\b|\bwere passed\b"),
           ("Commit", False, r"commit"), ("Adjourn", False, r"adjourn"), ("Continue", False, r"continued|\bcontinue\b"),
           ("Special Order", False, r"special order"), ("Cloture", False, r"cloture"),
           ("Point of Order", False, r"point of order"), ("Previous Question", False, r"previous question"),
           ("Interrupt", False, r"interrupt"), ("Carry Over", False, r"carried over|carry over"),
           ("Recall", False, r"recall"), ("Rule", False, r"\brule\b"), ("Election", False, r"elected|election"),
           ("Adopt", False, r"adopted|adoption")]


def classify(text):
    t = (text or "").lower()
    # (not the motion: "There being no further amendments, the Bill, as amended, was read the second time")
    t = re.sub(r"there being no further amendments,?|,? as amended,?|\bamended,? read\b", " ", t)
    return next(((lab, own) for lab, own, pat in MOTIONS if re.search(pat, t)), None)


def motion(so, q):
    """(label, own) from the question before the names (`q`: "The question being the second reading of the Bill.",
    "Rep. X moved to table the amendment.") and the result after them (`so`: "So, the Bill was read the second time
    ..."): a question that isn't the bill's own decides; else the result (more exact: "passage" -> second reading)."""
    kq, ks = classify(q), classify(so)
    if kq and not kq[1]:
        return kq
    if kq and ks and ks[1]:
        return ks
    return kq or ks or ("Other", False)


def parse(page):
    """A journal page's roll calls and leaves of absence."""
    paras = re.split(r"<p>|<P>", page)
    rcs, leave = [], []
    bill, ctx = None, []  # the item taken up, and the paragraphs since it (or since the last roll call)
    cur = group = None
    after = None  # the roll call still waiting for its result sentence
    for raw in paras:
        t = plain(raw)
        m = BILL.search(raw)
        if m and not cur:
            bill, ctx, after = f"{m.group(3).upper()}{int(m.group(1))}", [], None
            continue
        if re.search(r"leave of absence", t, re.I):
            for who in re.findall(r"(?:Rep\.|Senator)\s+((?:[A-Z]\.\s*)*[A-Z][A-Za-z'\-]*[A-Z][A-Za-z'\-]*(?:\s+[A-Z]{2,}[A-Za-z'\-]*)?)", t):
                if who.upper() == who and "leave of absence" in t.lower():
                    leave.append(who)
        tm = TALLY.match(t)
        if tm:
            q = next((c for c in reversed(ctx[-3:]) if re.search(r"question|moved|motion", c, re.I)), "")
            cur = {"n": len(rcs), "bill": bill, "tally": {"Y": int(tm.group(2)), "N": int(tm.group(3)),
                                                          "B": int(tm.group(4) or 0) + int(tm.group(5) or 0)},
                   "names": {}, "totals": {}, "q": q[:300], "so": ""}
            rcs.append(cur)
            group, ctx, after = None, [], None
            continue
        if cur is not None:
            lab = LABEL.get(t.lower())
            if lab:
                group = lab
                cur["names"].setdefault(lab, [])
                # (names may sit in the same paragraph, after the label)
                for pre in re.findall(r"<pre>(.*?)</pre>", raw, re.S | re.I):
                    cur["names"][lab] += names_in(pre)
                continue
            if group and "<pre" in raw.lower():
                for pre in re.findall(r"<pre>(.*?)(?:</pre>|$)", raw, re.S | re.I):
                    cur["names"][group] += names_in(pre)
                tot = TOTAL.match(plain(re.sub(r"<pre>.*?</pre>", "", raw, flags=re.S | re.I)))
                if tot:
                    cur["totals"][group] = int(tot.group(1))
                continue
            tot = TOTAL.match(t)
            if tot and group:
                cur["totals"][group] = int(tot.group(1))
                continue
            if not t:
                continue
            after, cur, group = rcs[-1], None, None
        if after is not None and t and not after["so"]:
            if not re.fullmatch(r"[A-Z0-9 .,'&;:()\-]+", t) or len(t) > 80:  # not a heading
                after["so"] = t[:300]
                after = None
        if t:
            ctx.append(t)
            ctx = ctx[-6:]
    for r in rcs:
        r["motion"], r["own"] = motion(r["so"], r["q"])
    return {"rc": rcs, "leave": sorted(set(leave))}


def build(year, quiet=False):
    """Parse every saved page whose copy changed (all of them when VERSION changes) into journal_votes.json."""
    d = jdir(year)
    out_path = os.path.join(P.DATA, str(year), "journal_votes.json")
    out = load(out_path, {}) or {}
    if out.get("version") != VERSION:
        out = {"version": VERSION, "days": {}}
    st = load(os.path.join(d, "state.json"), {}) or {}
    n = 0
    for k, rec in sorted(st.items()):
        path = os.path.join(d, k + ".htm.gz")
        if not rec.get("read") or not os.path.exists(path):
            continue
        mtime = int(os.path.getmtime(path))
        if out["days"].get(k, {}).get("mtime") == mtime:
            continue
        page = gzip.open(path).read().decode("latin-1")
        got = parse(page)
        out["days"][k] = {"date": day_of(k).isoformat(), "house": "H" if k.startswith("h") else "S", "mtime": mtime, **got}
        n += 1
    if n or not os.path.exists(out_path):
        save(out, out_path)
    if not quiet:
        rc = sum(len(v["rc"]) for v in out["days"].values())
        print(f"{year} journals: {len(out['days'])} days parsed ({n} now), {rc} roll calls", flush=True)
    return out


def run(found, F):
    """fetch.py's end: the newest two General Assemblies' journals, newest first; never holds the run."""
    for session in found[:2]:
        year = 2 * session + 1773
        if F.out_of_time():
            break
        try:
            minutes = float(os.environ.get("SC_JOURNAL_MINUTES") or (40 if os.environ.get("BRANCH_RUN") else MINUTES))
            fetch(year, F, minutes=minutes if session == found[0] else minutes / 2)
        except F.Refused:
            raise
        except Exception as e:  # noqa: BLE001
            print(f"{year} journals: failed ({type(e).__name__}: {e})", flush=True)
        try:
            build(year)
        except Exception as e:  # noqa: BLE001
            print(f"{year} journals: parsing failed ({type(e).__name__}: {e})", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "build":
        build(int(sys.argv[2]))
    else:
        print(__doc__.split("\n\n")[0])

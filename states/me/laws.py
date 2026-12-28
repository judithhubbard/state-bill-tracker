#!/usr/bin/env python3
"""The governor's action and the chapter of Maine's laws, from each law's page on the Legislature's site
(legislature.maine.gov/legis/bills/display_ps.asp?LD=2116&snum=132, the page the site links to), kept in
data/me/laws.json for states/me/convert.py.

LegiScan's records (legiscan.py) never carry the governor's signature or the chapter number: its history stops at the
final enactment. The bill page has both: "Final Disposition ... Governor's Action: Signed, Apr 15, 2026" ("Signed",
"Unsigned" (law without the signature), "Emergency Signed", "Emergency Unsigned" (emergency laws, in effect at once);
"Veto" on vetoed bills) and "Chaptered Law": "ACTPUB, Chapter 699" (a public law; ACTPS a private and special law;
RESLV a resolve; each series numbered from 1 through a Legislature).

robots.txt (checked 2026-11-19) bars only the search pages and LawMakerWeb, with no crawl delay; pages are read one at a
time, at least 1.5 seconds apart, and only for laws (bills enacted by both houses with chaptered text, as convert.py
reads them) whose page hasn't given both facts yet; a page missing one is read again at most once a day. After the first
copy that's a handful a day. First, though, the sitting Legislature's bills enacted by both houses whose page hasn't
named the governor's action, every 4 hours (`desk_lacking()`, 2026-12-27: the signing the same day). Then, once each, the pages of
bills whose outcome LegiScan's record could be missing (`others_lacking()`: a finished Legislature's bills that reached the
floor and aren't laws or vetoes here, and records with no history), which convert.py's page_lines() reads. A run stops after --minutes (default 8, so the LegiScan job stays in the quick lane), and
on any refusal (403, 429, 503), three failed requests (502s, timeouts) or ten slow answers in a row (over 10 s; after a slow answer it
waits as long again) it stops and keeps what it has: the next run goes on from there. (The first copy, read locally on
2026-11-19, went at two seconds a page for 40 minutes, then the site slowed to half a minute a page and it was stopped.)

Usage: python3 states/me/laws.py [--minutes 8]
"""
import argparse, html, json, os, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states import legiscan_convert as L
from states import window as W
from states.me import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
PAGE = "https://legislature.maine.gov/legis/bills/display_ps.asp?LD={ld}&snum={snum}"
# When a finished session's bill page says nothing of the outcome (LD 25, 2205 and 2210 of 2023-24: no governor's action,
# no chapter, no final disposition), the Law and Legislative Reference Library's legislative history of the bill does:
# "Final Disposition: Enacted, Held by Governor 05/22/24". One PDF a bill, read once (no robots.txt on that site).
HISTORY = "https://lldc.mainelegislature.org/Open/Meta/LegHist/{snum}/lh{snum}-LD-{ld:0>4}.pdf"
PATH = os.path.join(P.DATA, "laws.json")
GAP = 1.5
SERIES = {"ACTPUB": "Public Law", "ACTPS": "Private and Special Law", "RESLV": "Resolve", "IB": "Initiated Bill"}
MONTHS = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def snum(session):
    """2025 -> 132 (the 132nd Legislature, 2025-26)."""
    return (session - 1761) // 2


def day(s):
    """"Apr 15, 2026" -> "2026-04-15"."""
    m = re.match(r"([A-Z][a-z]{2})[a-z]*\.? (\d{1,2}), (\d{4})", s or "")
    return f"{m.group(3)}-{MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}" if m and m.group(1) in MONTHS else ""


def parse(page):
    """A bill page -> {"gov": "Signed", "date": "2026-04-15", "enacted": "2026-04-15", "series": "Public Law",
    "chapter": 699} (what the page says; missing parts left out)."""
    out = {}
    # The bill's title as it stands, a new one included ("(TITLE CHANGE)" beside it): Open States keeps the title a bill
    # was printed with (convert.py's prepare(), 2026-12-17).
    t = re.search(r'<h2 class="ldTitle">(.*?)</h2>', page, re.S)
    if t:
        title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t.group(1)))).strip()
        if title:
            out["title"] = title
    m = re.search(r'class="story_heading">Final Disposition</span>(.*?)</p>', page, re.S)
    if m:
        box = html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))
        box = re.sub(r"\s+", " ", box).strip()
        # The outcome: "Enacted, Apr 15, 2026", "Finally Passed, ...", "Veto Sustained, ...", "Died Upon Conclusion of
        # the 131st, Dec 4, 2024" (a bill the governor held until the Legislature ended: a pocket veto).
        e = re.match(r"(.+?),? ([A-Z][a-z]+\.? \d{1,2}, \d{4})", box)
        if e:
            out["final"], out["final_date"] = e.group(1).strip(), day(e.group(2))
            if re.match(r"Enacted|Finally Passed", e.group(1)):
                out["enacted"] = day(e.group(2))
        g = re.search(r"Governor's Action:\s*([A-Za-z][A-Za-z ]*?),?\s+([A-Z][a-z]+\.? \d{1,2}, \d{4})", box)
        if g:
            out["gov"], out["date"] = g.group(1).strip(), day(g.group(2))
        elif re.search(r"Governor's Action:\s*(\w[\w ]*)", box):
            out["gov"] = re.search(r"Governor's Action:\s*(\w[\w ]*)", box).group(1).strip()
    m = re.search(r'class="story_heading">Chaptered Law</span>(.*?)(?:Printed Chapter|</span>\s*</span>)', page, re.S)
    if m:
        box = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))))
        c = re.search(r"\b([A-Z&]{2,})\W*Chapter (\d+)", box)
        if c:
            out["series"] = SERIES.get(c.group(1), c.group(1))
            out["chapter"] = int(c.group(2))
    return out


def silent(x):
    """A page read that named no governor's action, no chapter and no final disposition."""
    return bool(x and x.get("checked") and not x.get("gov") and not x.get("chapter") and not x.get("final"))


def library(pdf):
    """A legislative history PDF -> {"lib": "Enacted, Held by Governor 05/22/24", "gov": "Held by Governor",
    "date": "2024-05-22"} (the governor's part only when it names one)."""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(pdf)
        f.flush()
        text = subprocess.run(["pdftotext", f.name, "-"], capture_output=True, text=True).stdout
    # Its font's "ti" ligature comes out as one unknown character ("Disposi\ufffdon").
    text = re.sub(r"\s+", " ", text)
    m = re.search(r"Final Disposi.{0,3}on: (.+?)(?: Original Bill|$)", text)
    if not m:
        return {}
    out = {"lib": m.group(1).strip()[:200]}
    g = re.search(r"(Held by Governor|Signed by Governor|Law Without Governor's Signature|Veto(?:ed)?(?: Sustained| Overridden)?)"
                  r",? (\d{2})/(\d{2})/(\d{2})", out["lib"], re.I)
    if g:
        out["gov"] = g.group(1)
        out["date"] = f"20{g.group(4)}-{g.group(2)}-{g.group(3)}"
    return out


def done(x):
    """The page has said all it will: a law's signing and chapter, or an end that isn't a law (a sustained veto, a bill
    that died held by the governor)."""
    return bool(x and ((x.get("chapter") and x.get("date") and x.get("gov")) or
                       re.match(r"Died|Veto Sustained", x.get("final") or "") or x.get("lib")))


def read():
    return L.read_json(PATH, {}) or {}


def save(cache):
    tmp = PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cache, f, indent=0, sort_keys=True)
    os.replace(tmp, PATH)


def laws_lacking(cache, today):
    """(session, LD number) for every law in the window's sessions whose page hasn't given both facts, oldest first
    within newest session first (the current session's new laws come first)."""
    from states.me import convert as C
    out = []
    for session in sorted(C.sessions(), reverse=True):
        if session + 1 < W.first_year():
            continue
        folder = C.RULES.session_folders()[session]
        for b in L.bills(folder):
            if C.RULES.include(b) != "bill":
                continue
            steps = [x for line in C.decode_bill(b, "bill", {}) for x in line]
            if not any(k == "chapter" for _, k, _, _ in steps):
                continue
            ld = L.number(b["bill_number"])[2:]
            x = cache.get(str(session), {}).get(ld)
            if done(x) or (x and x.get("checked") == today):
                continue
            out.append((session, ld))
    return out


def desk_lacking(cache, now):
    """(session, LD number) for the sitting Legislature's bills enacted by both houses whose page hasn't named the
    governor's action yet, read again at most every 4 hours (2026-12-27, the owner: Pro's alerts within hours; Open
    States' file, rebuilt about once a day, has the signing a day late). Oldest read first; at most 120 a run."""
    from states.me import convert as C
    from states.me import docket as DK
    session = DK.session_now()
    folder = C.RULES.session_folders().get(session)
    if not folder:
        return []
    out = []
    for b in L.bills(folder):
        if C.RULES.include(b) != "bill":
            continue
        ld = L.number(b["bill_number"])[2:]
        x = cache.get(str(session), {}).get(ld)
        if done(x) or (x and (x.get("gov") or x.get("chapter"))):
            continue
        at = (x or {}).get("checked_at") or ""
        if at and now - datetime.fromisoformat(at) < timedelta(hours=4):
            continue
        kinds = {k for line in C.decode_bill(b, "bill", {}) for _, k, _, _ in line}
        if "enrolled" in kinds and not kinds & {"veto", "chapter", "signed", "nosign"}:
            out.append((at, session, ld))
    return [(s_, ld) for _, s_, ld in sorted(out)][:120]


def others_lacking(cache, today):
    """(session, LD number) for the bills whose page could show an outcome LegiScan's record lacks (convert.py's
    page_lines(): LegiScan's 2015-22 histories missed laws' enactments, vetoes and whole records; 2026-11-29): in a
    finished Legislature, each bill that reached the floor and isn't a law or a veto here, read once (a finished
    Legislature's pages don't change); in any Legislature, a record with no history, read again weekly until its page
    names a final disposition. About 350 pages a Legislature, once."""
    from states.me import convert as C
    out = []
    week = (date.fromisoformat(today).toordinal() - 7)
    for session in sorted(C.sessions(), reverse=True):
        if session + 1 < W.first_year():
            continue
        folder = C.RULES.session_folders()[session]
        for b in L.bills(folder):
            if C.RULES.include(b) != "bill":
                continue
            ld = L.number(b["bill_number"])[2:]
            x = cache.get(str(session), {}).get(ld)
            hist = b.get("history") or []
            if not hist:
                if x and (x.get("final") or date.fromisoformat(x["checked"]).toordinal() > week):
                    continue
                out.append((session, ld))
                continue
            if x or not (b.get("session") or {}).get("sine_die"):
                continue
            kinds = {k for line in C.decode_bill(b, "bill", {}) for _, k, _, _ in line}
            if "pass" in kinds and not kinds & {"chapter", "veto"}:
                out.append((session, ld))
    return out


def titles_lacking(cache, today):
    """(session, LD number) for the bills whose title the page should give (2026-12-17, while Open States is the source:
    its records keep the title a bill was printed with, and about 400 bills a Legislature get a new one with an amendment;
    profile.py's SOURCE): each bill that passed a house, read when its page hasn't given a title since the bill's newest
    history line (a finished Legislature's once). Then any bill whose page was read before titles were kept. Newest
    session first."""
    from states.me import convert as C
    if P.legiscan_on():
        return []
    out = []
    for session in sorted(C.sessions(), reverse=True):
        if session + 1 < W.first_year():
            continue
        for b in L.bills(C.RULES.session_folders()[session]):
            if C.RULES.include(b) != "bill":
                continue
            ld = L.number(b["bill_number"])[2:]
            x = cache.get(str(session), {}).get(ld) or {}
            newest = max(((a.get("date") or "")[:10] for a in b.get("history") or []), default="")
            if x.get("title_day") and (x["title_day"] >= newest or (b.get("session") or {}).get("sine_die")):
                continue
            kinds = {k for line in C.decode_bill(b, "bill", {}) for _, k, _, _ in line}
            if "pass" in kinds or (x and not x.get("title_day")):
                out.append((session, ld))
    return out


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--minutes", type=float, default=8)
    a = ap.parse_args()
    stop = time.time() + a.minutes * 60
    today = date.today().isoformat()
    cache = read()
    now = datetime.now(ZoneInfo(P.TIMEZONE))
    desk = desk_lacking(cache, now)
    todo = [x for x in laws_lacking(cache, today) if x not in set(desk)]
    others = others_lacking(cache, today)
    titles = [x for x in titles_lacking(cache, today) if x not in set(todo) | set(others) | set(desk)]
    print(f"me laws: {len(desk)} pages of bills at the governor's desk, {len(todo)} law pages to read, then {len(others)} "
          f"others, then {len(titles)} for titles", file=sys.stderr)
    todo = desk + todo + others
    others = set(others)
    titles_only = set(titles)
    todo += titles
    n = got = 0
    last, wait, slow, errors = 0.0, GAP, 0, 0
    for session, ld in todo:
        if time.time() > stop:
            break
        time.sleep(max(0.0, last + wait - time.time()))
        last = time.time()
        try:
            page = get(PAGE.format(ld=ld, snum=snum(session)))
        except urllib.error.HTTPError as e:
            print(f"me laws: LD {ld} of {session}: HTTP {e.code}", file=sys.stderr)
            errors += 1
            if e.code in (403, 429, 503) or errors >= 3:
                break
            continue
        except Exception as e:
            print(f"me laws: LD {ld} of {session}: {e}", file=sys.stderr)
            errors += 1
            if errors >= 3:
                break
            continue
        # A server slow to answer is a busy one: wait as long again as it took (pages usually take under a second), and
        # stop for this run after ten slow answers in a row.
        took = time.time() - last
        wait = max(GAP, took)
        slow = slow + 1 if took > 10 else 0
        n += 1
        x = parse(page)
        x["checked"] = today
        x["checked_at"] = datetime.now(ZoneInfo(P.TIMEZONE)).isoformat(timespec="seconds")
        old = cache.setdefault(str(session), {}).get(ld)
        if (session, ld) in titles_only and old:
            # (Read for its title: the facts read before stay, the Law Library's among them.)
            old["title"], old["title_day"] = x.get("title") or old.get("title"), today
            x = old
        else:
            x["title_day"] = today
        cache[str(session)][ld] = x
        got += done(x) and (session, ld) not in others and (session, ld) not in titles_only
        if n % 25 == 0:
            save(cache)
        if slow >= 10:
            print("me laws: the site is answering slowly; stopping for this run", file=sys.stderr)
            break
    save(cache)
    # Finished sessions' bills whose page said nothing: the Law Library's history, once each.
    from states.me import convert as C
    ended = {str(s) for s in C.sessions() if s + 1 < date.today().year}
    for sess, laws in sorted(cache.items()):
        for ld, x in sorted(laws.items()):
            if sess not in ended or not silent(x) or x.get("lib") is not None or time.time() > stop or errors >= 3:
                continue
            time.sleep(max(0.0, last + GAP - time.time()))
            last = time.time()
            try:
                req = urllib.request.Request(HISTORY.format(snum=snum(int(sess)), ld=ld), headers={"User-Agent": AGENT})
                with urllib.request.urlopen(req, timeout=60) as r:
                    x.update(library(r.read()) or {"lib": ""})
                print(f"me laws: LD {ld} of {sess}: the Law Library says {x.get('lib') or 'nothing'}", file=sys.stderr)
            except Exception as e:
                print(f"me laws: LD {ld} of {sess}'s history: {e}", file=sys.stderr)
                errors += 1
    save(cache)
    left = len(todo) - n
    print(f"me laws: read {n} pages ({got} laws with the signing and chapter); {left} left for later runs", file=sys.stderr)


if __name__ == "__main__":
    main()

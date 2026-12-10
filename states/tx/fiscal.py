#!/usr/bin/env python3
"""Texas: each bill's fiscal note from the Legislative Budget Board (2026-12-03, notes/fiscal-notes-survey.md).

Each bill history (data/tx/<code>/billhistory/*.xml) lists its fiscal notes, one per version the LBB wrote one for
(billtext/docTypes/fiscalNote: "Introduced", "House Committee Report", "Engrossed", "Senate Committee Report",
"Enrolled"), with an address on capitol.texas.gov (WebHTMLURL; a browser can open it) and on the FTP site (FTPHTMLURL).
89R (2025): 3,774 of 9,014 bills and joint resolutions had at least one. The link needs nothing more.

The headline needs the note's own words, which only the FTP has for us (it, and capitol.texas.gov, answer GitHub's
runners, not the owner's computer): `main()`, run by fetch.py, reads each bill's newest note's HTML once (a version's
note doesn't change) into data/tx/<code>/fiscalnotes.json {FTP address: {"k": kind, "n": dollars, "y": the biennium's
last year} or {} when no headline can be read}. The LBB writes every note the same way:
  "No significant fiscal implication to the State is anticipated."  -> "No significant cost to the state"
  "Estimated Two-year Net Impact to General Revenue Related Funds for HB2, As Introduced: a negative impact of
   ($8,481,393,016) through the biennium ending August 31, 2027."     -> "Costs the state about $8.5 billion over two years"
  "... a positive impact of $12,345,678 through the biennium ..."     -> "Adds about $12 million to the state's budget over two years"
  "... an impact of $0 through the biennium ..."                       -> "No net cost to the state's general revenue"
Anything else (a note that can't estimate the cost, one about local governments only) gets the link alone.

Usage: python3 states/tx/fiscal.py [session] [minutes]   (fetch.py runs it from GitHub; never from the owner's computer)
"""
import html, json, os, re, subprocess, sys, time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.tx import profile as P
from states.tx.convert import folder, num
from states import fiscal_common as F

BY = "Legislative Budget Board"
TIP = ("The Legislative Budget Board's estimate of the bill's net effect on the state's general revenue over the "
       "two-year budget ending August {y}. A bill's fiscal note is written again when the bill changes.")
# Which version a note is on, in the panel's words (the bill's own house first: an HB is engrossed by the House).
VERSION = {"Introduced": "as introduced", "Enrolled": "as passed",
           "House Committee Report": "as the House committee reported it",
           "Senate Committee Report": "as the Senate committee reported it"}


def note_urls(session):
    """Bill -> [(version, web address, FTP address), ...], oldest first."""
    out = {}
    d = folder(session)
    if not os.path.isdir(d):
        return out
    for f in os.listdir(d):
        p = num(f)
        if not p:
            continue
        try:
            t = ET.parse(os.path.join(d, f)).getroot()
        except ET.ParseError:
            continue
        a = t.find("billtext/docTypes/fiscalNote")
        vs = []
        for v in (a.iter("version") if a is not None else []):
            web = (v.findtext("WebHTMLURL") or v.findtext("WebPDFURL") or "").strip()
            if web:
                vs.append(((v.findtext("versionDescription") or "").strip(), re.sub(r"^http:", "https:", web),
                           (v.findtext("FTPHTMLURL") or "").strip()))
        if vs:
            out[p] = vs
    return out


def plain(page):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", "", page))))


# (The state's sentence only: "No fiscal implication to units of local government" is about local governments.)
NONE = re.compile(r"\bNo (significant )?fiscal implication to the State is anticipated")
NET = re.compile(r"Estimated Two-?year Net Impact to General Revenue Related Funds for [^:]{1,80}:\s*"
                 r"(?:a (negative|positive) impact of|an impact of)\s*\(?\$\s?([\d,]+)\)?\s*"
                 r"through the biennium ending August 31, (\d{4})", re.I)


def read(page):
    """What a note's text says plainly: {"k": "none"} | {"k": "net", "s": -1/+1/0, "n": dollars, "y": year} | {}."""
    t = plain(page).replace("\u00ad", "")  # (a soft hyphen in "Two-year")
    m = NET.search(t)
    if m:
        n = int(m.group(2).replace(",", ""))
        sign = 0 if n == 0 else -1 if (m.group(1) or "").lower() == "negative" else 1 if m.group(1) else 0
        if n and not m.group(1):  # "an impact of $5" with no direction: not plain
            return {}
        return {"k": "net", "s": sign, "n": n, "y": int(m.group(3)), "q": m.group(0)}
    m = NONE.search(t)
    if m:
        return {"k": "none", "small": bool(m.group(1)), "q": m.group(0)}
    return {}


def headline(r):
    if r.get("k") == "none":
        return F.line("minimal" if r.get("small", True) else "none"), ""
    if r.get("k") == "net":
        tip = TIP.format(y=r["y"])
        if r["s"] < 0:
            return F.line("cost", r["n"], "over two years"), tip
        # (A gain, or none, in general revenue is left to the note: it can hide other funds' losses or a large cost after
        # the two years. HB 1482 of 2025: +$3.1 million, then -$290 million a year by 2030; checked 2026-12-10.)
    return "", ""


def cache_path(session):
    return os.path.join(P.DATA, P.code_of(session), "fiscalnotes.json")


def load(session):
    try:
        return json.load(open(cache_path(session)))
    except (OSError, ValueError):
        return {}


def notes(session):
    """{bill: fiscal_common.note()}: each bill's newest note, with its headline where it's been read."""
    # (Headlines only once checked: profile.py's FISCAL_HEADLINES.)
    have = load(session) if getattr(P, "FISCAL_HEADLINES", True) else {}
    out = {}
    for bill, vs in note_urls(session).items():
        ver, web, ftp = vs[-1]
        c, tip = headline(have.get(ftp) or {})
        word = VERSION.get(ver) or ("as passed by the " + ("House" if bill.startswith("H") else "Senate") if ver == "Engrossed" else "")
        out[bill] = F.note(web, BY, c, word if c else "", tip)
    return out


def get(url):
    for attempt in range(3):
        r = subprocess.run(["curl", "-sS", "--max-time", "120", url], capture_output=True)
        if r.returncode == 0:
            try:
                return r.stdout.decode("utf-8")
            except UnicodeDecodeError:
                return r.stdout.decode("cp1252", "replace")
        time.sleep(3 * (attempt + 1))
    return None


def main(session, minutes=6):
    """Read each bill's newest note not read yet (six at a time, in batches a time budget can stop between)."""
    have = load(session)
    todo = sorted({vs[-1][2] for vs in note_urls(session).values() if vs[-1][2]} - set(have))
    start, done = time.time(), 0
    with ThreadPoolExecutor(6) as pool:
        for i in range(0, len(todo), 60):
            if time.time() - start > minutes * 60:
                break
            batch = todo[i:i + 60]
            for url, page in zip(batch, pool.map(get, batch)):
                if page:
                    have[url] = read(page)
            done += len(batch)
            json.dump(have, open(cache_path(session), "w"))
    json.dump(have, open(cache_path(session), "w"))
    read_ = sum(1 for v in have.values() if v)
    print(f"fiscal notes {P.code_of(session)}: {done} read now, {len(todo) - done} left; {read_} of {len(have)} with a headline")


def check(folder, n=20, seed=None):
    """Prints n bills' headlines with the words each was read from ("q") and the note's address, for reading against
    the notes themselves before profile.py's FISCAL_HEADLINES is turned on. folder: a session's copy from GitHub
    (data/tx/89R: billhistory/ and fiscalnotes.json; notes/todo.md has the commands)."""
    import random
    have = json.load(open(os.path.join(folder, "fiscalnotes.json")))
    web = {}
    for f in os.listdir(os.path.join(folder, "billhistory")):
        try:
            t = ET.parse(os.path.join(folder, "billhistory", f)).getroot()
        except ET.ParseError:
            continue
        for v in t.iter("version"):
            if (v.findtext("FTPHTMLURL") or "").strip():
                web[v.findtext("FTPHTMLURL").strip()] = re.sub(r"^http:", "https:", (v.findtext("WebHTMLURL") or "").strip())
    got = sorted(u for u, r in have.items() if r)
    print(f"{len(got)} of {len(have)} notes read give a headline; {min(n, len(got))} of them at random:")
    for u in random.Random(seed).sample(got, min(n, len(got))):
        print(f"\n{u.rsplit('/', 1)[-1]}: {headline(have[u])[0]}\n  from: {have[u].get('q', '?')}\n  {web.get(u, u)}")


if __name__ == "__main__" and sys.argv[1:2] == ["--check"]:
    check(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 20)
elif __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year),
         float(sys.argv[2]) if len(sys.argv) > 2 else 6)

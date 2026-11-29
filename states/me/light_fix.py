#!/usr/bin/env python3
"""Maine's light history (states/me/light.py, data/me/light_<session>.json.gz) checked against each bill's page on
legislature.maine.gov, the same page states/me/laws.py reads for the current Legislature: its "Final Disposition" box
("Enacted, Jul 12, 2015 Governor's Action: Unsigned, Jul 12, 2015") and "Chaptered Law" ("ACTPUB, Chapter 353").

Why (checked 2026-11-29 against the Laws of Maine volumes' "Legislative Statistics" and their chapter headings, which
name each law's LD): LegiScan's older Maine datasets miss history lines, so the converter, which reads only those lines,
got some outcomes wrong, most in the 127th Legislature (2015-16):
- the Senate's final enactment missing on 40 laws of 2015-16 (most of them the bills Governor LePage held in July 2015,
  which became law without his signature: LD 78, Public Law 2015 chapter 310, "Unsigned 07/04/15"), so they showed as
  passed by one house; a few more in 2017-22 (LD 1855 of 2018, LD 17 and LD 309 of 2019);
- records with no history at all (LD 198 of 2015, Public Law chapter 14; LD 1665 of 2018; LD 2037 of 2022), shown in
  committee;
- vetoes overridden whose override lines are missing (LD 365 and LD 1675 of 2016), shown as sustained;
- LePage's returns of July 16, 2015 read as vetoes, though those bills had already become law without his signature
  (Opinion of the Justices, 2015 ME 107: LD 260, LD 1185);
- pocket vetoes shown as laws: bills enacted in March 2020, when the Legislature adjourned for COVID-19 and never came back
  (LD 136, 232, 774, 1860 of 2019-20: "Pocket Veto, Dec 2, 2020"), and LD 1613 of 2016.
The light files also had no chapters (LegiScan's history never names one). The bill page settles all of these, so this
reads it for every bill that could have an outcome to correct: any bill past committee, and any with no committee or no
history (where the missed laws were); bills that died in committee aren't read. About 1,000 pages a Legislature.

The pages' facts are kept in data/me/light_pages.json.gz (committed: finished Legislatures' pages don't change), so the
correction can be applied again without reading anything: to a light file already written (`--apply`), and by
states/light.py when a session is converted again (states/me/light.py's correct()).

What a page decides (only these; anything else is left as the converter had it, and listed):
- a chapter in the Public Law, Private and Special Law or Resolve series: a law (stage 5), passed by both houses, with
  its chapter (a Public Law's number is the record's chapter, as convert.py does) and the governor's action's day
  ("Signed", "Unsigned", or the override's day); its veto date stays only when the page says "Veto";
- "Veto Sustained", "Pocket Veto", "Died Upon Conclusion" after "Held by Governor": a veto (stage 6), dated the page's day.
Constitutional resolutions ("CONRES") and initiated bills ("IB", sent to the voters) are never laws here.

robots.txt (re-read 2026-11-29) bars only the search pages and LawMakerWeb. Pages are read one at a time, at least 1.5
seconds apart, waiting as long again after a slow answer, stopping after ten slow answers in a row, a refusal or three
errors (laws.py's rules); a stopped run keeps what it read and the next goes on from there.

Usage:
  python3 states/me/light_fix.py --read [--minutes M] SESSION ...   read the pages still missing (then --apply)
  python3 states/me/light_fix.py --apply SESSION ...                  correct the light files from the pages read
  python3 states/me/light_fix.py --report SESSION ...                 what --apply would change, without writing
"""
import argparse, gzip, json, os, re, sys, time, urllib.error
from collections import Counter

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from states.me import laws
from states.me import profile as P

# (Not P.DATA: states/light.py points that at a scratch folder while it converts a session.)
PATH = os.path.join(HERE, "data", "me", "light_pages.json.gz")
KEEP = ("final", "final_date", "gov", "date", "series", "chapter")
LAW_SERIES = ("Public Law", "Private and Special Law", "Resolve")
AMEND = re.compile(r"^Constitutional amendment", re.I)


def ld_of(r):
    return str(int(re.sub(r"\D", "", r["nums"][0])))


def candidates(recs):
    """The LDs whose page could change the outcome: past committee, or with no committee or no history (LegiScan's records
    of some laws are empty: LD 198 of 2015)."""
    return [ld_of(r) for r in recs if r.get("stage", 0) >= 1 or not r.get("firstComms") or r.get("first") == r.get("last")]


def read_pages():
    try:
        with gzip.open(PATH, "rt", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_pages(pages):
    tmp = PATH + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        json.dump(pages, f, sort_keys=True, separators=(",", ":"))
    os.replace(tmp, PATH)


def fetch(sessions, minutes=None):
    """Read the missing pages of these sessions' candidates. True when none is left."""
    from states import light as LIGHT
    pages = read_pages()
    todo = []
    for s in sessions:
        body = LIGHT.read(P.DATA, s)
        have = pages.get(str(s), {})
        todo += [(s, ld) for ld in candidates(body["bills"] if body else []) if ld not in have]
    print(f"me light pages: {len(todo)} to read", file=sys.stderr, flush=True)
    stop = time.time() + minutes * 60 if minutes else None
    last, wait, slow, errors, n = 0.0, laws.GAP, 0, 0, 0
    for s, ld in todo:
        if stop and time.time() > stop:
            break
        time.sleep(max(0.0, last + wait - time.time()))
        last = time.time()
        try:
            page = laws.get(laws.PAGE.format(ld=ld, snum=laws.snum(s)))
        except urllib.error.HTTPError as e:
            print(f"me light pages: LD {ld} of {s}: HTTP {e.code}", file=sys.stderr, flush=True)
            errors += 1
            if e.code in (403, 429, 503) or errors >= 3:
                break
            continue
        except Exception as e:
            print(f"me light pages: LD {ld} of {s}: {e}", file=sys.stderr, flush=True)
            errors += 1
            if errors >= 3:
                break
            continue
        took = time.time() - last
        wait = max(laws.GAP, took)
        slow = slow + 1 if took > 10 else 0
        x = laws.parse(page)
        pages.setdefault(str(s), {})[ld] = {k: x[k] for k in KEEP if k in x}
        n += 1
        if n % 50 == 0:
            save_pages(pages)
            print(f"me light pages: {n} read", file=sys.stderr, flush=True)
        if slow >= 10:
            print("me light pages: the site is answering slowly; stopping", file=sys.stderr, flush=True)
            break
    save_pages(pages)
    left = len(todo) - n
    print(f"me light pages: read {n}; {left} left", file=sys.stderr, flush=True)
    return left == 0


def correct(session, recs, pages=None):
    """Correct the records' outcomes from their pages (in place); returns [(LD, old stage, new stage, why)] and the pages'
    outcomes the rules leave alone ([(LD, stage, final)])."""
    pages = (read_pages() if pages is None else pages).get(str(session), {})
    changed, left = [], []
    for r in recs:
        f = pages.get(ld_of(r))
        if not f or AMEND.search(r.get("title") or ""):
            continue
        kd = list(r.get("keyDates") or [""] * 7)
        kd += [""] * (7 - len(kd))
        old = (r.get("stage"), r.get("chapter"), tuple(kd))
        final, gov = f.get("final") or "", f.get("gov") or ""
        if f.get("series") in LAW_SERIES and f.get("chapter"):
            r["stage"] = 5
            r["passedS"] = r["passedA"] = True
            r["passedIn"] = None
            r["chapter"] = int(f["chapter"]) if f["series"] == "Public Law" else None
            if re.match(r"Veto", gov):
                kd[6] = kd[6] or f.get("date") or ""
                kd[5] = f.get("final_date") or kd[5]
            else:
                kd[6] = ""
                kd[5] = f.get("date") or f.get("final_date") or kd[5]
            why = f"{f['series']} {f['chapter']}, {gov or final}"
        elif re.match(r"Veto Sustained|Pocket Veto", final) or (re.match(r"Died Upon Conclusion", final) and re.match(r"Held", gov)):
            r["stage"] = 6
            r["passedS"] = r["passedA"] = True  # (a veto follows enactment by both houses: LD 213 of 2015's empty record)
            r["passedIn"] = None
            r["chapter"] = None
            kd[5] = ""
            kd[6] = f.get("date") or f.get("final_date") or kd[6]
            why = final
        else:
            if r.get("stage") in (5, 6) or (final and re.match(r"Enacted|Finally Passed|Emergency", final)):
                left.append((ld_of(r), r.get("stage"), final, gov))
            continue
        r["keyDates"] = kd
        if (r["stage"], r.get("chapter"), tuple(kd)) != old:
            changed.append((ld_of(r), old[0], r["stage"], why))
    return changed, left


def apply(session, write=True):
    from states import light as LIGHT
    body = LIGHT.read(P.DATA, session)
    if not body:
        print(f"me {session}: no light file")
        return
    recs = body["bills"]
    before = LIGHT.counts(recs)
    changed, left = correct(session, recs)
    after = LIGHT.counts(recs)
    moves = Counter((a, b) for _, a, b, _ in changed if a != b)
    print(f"me {session}: {len(changed)} records changed ({sum(moves.values())} stages: "
          f"{', '.join(f'{a}->{b} {n}' for (a, b), n in sorted(moves.items()))})")
    print(f"  before {before}\n  after  {after}")
    for ld, a, b, why in changed:
        if a != b:
            print(f"  LD {ld}: stage {a} -> {b} ({why})")
    for ld, st, final, gov in left:
        print(f"  left alone: LD {ld}, stage {st}; the page says {final or '(nothing)'}{', ' + gov if gov else ''}")
    if write:
        parties = {(h, n): p for h, n, p in body.get("parties") or []}
        src = body["source"]
        if "legislature.maine.gov" not in src:
            src += "; outcomes and chapters from each bill's page on legislature.maine.gov (states/me/light_fix.py)"
        fetched = body.get("fetched")
        out = LIGHT.write("me", session, recs, parties, src, P.DATA, P)
        # The LegiScan dataset's read time stays the file's "fetched"; the pages' day is "checked".
        out["fetched"], out["checked"] = fetched, time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        tmp = LIGHT.path_of(P.DATA, session) + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, separators=(",", ":"), default=list)
        os.replace(tmp, LIGHT.path_of(P.DATA, session))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--minutes", type=float)
    ap.add_argument("sessions", nargs="+", type=int)
    a = ap.parse_args()
    if a.read:
        fetch(a.sessions, a.minutes)
    if a.apply or a.report:
        for s in a.sessions:
            apply(s, write=a.apply)

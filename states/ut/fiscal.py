#!/usr/bin/env python3
"""Utah: each bill's fiscal note from the Office of the Legislative Fiscal Analyst (2026-12-03,
notes/fiscal-notes-survey.md).

The bill records (data/ut/<year>/bills/<HB0042>.json) list a note per version (billVersionList[].billDocs, fileType
"PubFN", on pf.utleg.gov: .../sessions/2025GS/fiscal-notes/HB0042.fn.html and .fn.pdf); 2025: 947 of 959 bills had one.
The link needs nothing more. pf.utleg.gov has no robots.txt (its storage answers 403 to /robots.txt).

The headline reads the note's first table, the balance of the General Fund, Income Tax Fund and Uniform School Fund (the
funds the budget balances; Joint Rule JR4-4-101 sends a bill costing them $20,000 or more to the session's last days):
"Net GF/ITF/USF (rev.-exp.)" with its Ongoing, One-time and Total cells ("$(5,000,000)" is a cost), and the note's
"Net All Funds (rev-exp)" row, each fiscal year. `main()` (fetch.py, on GitHub: about 2,000 notes a year, 2 s apart, each
version's note once) keeps {note file: {"on": ongoing, "one": one-time, "all": [net all funds per year]}} in
data/ut/<year>/fiscalnotes.json. The lines:
  ongoing cost only         -> "Costs the state's general and education funds about $5 million a year"
  one-time only             -> "Costs the state's general and education funds about $10,000 once"
  both                      -> "... about $5 million a year, plus $10,000 once"
  all $0, all funds too     -> "No cost to the state", when the note also says the bill "likely will not materially
                               impact" state revenue and state expenditures
  a net gain                -> "Adds about $X a year to the state's general and education funds"
  anything else (a cost only to other funds, signs that differ, or "Net All Funds" the other way or more than twice as
  large in any year: SB 3 of 2026, a budget bill that moves $164 million into these funds and spends $455 million in
  all; HB 550, $75 million once here, $175 million in all funds the year after) gets the link alone.
The note is the one on the bill as it stands (billVersionList's activeVersion), never a substitute that was filed and
not adopted: SB 60 of 2026 read "Adds about $53 million a year", from a substitute the Senate rejected, when the law
cuts income taxes (checked 2026-12-10; 88 of 2026's 1,006 bills had the wrong version's note).
(The funds are named: other funds can differ, e.g. fees paid into a restricted account, SB 187 of 2025: $7,500 from the
General Fund, $51 million from others.) Read against 190 notes of 2025 (a sample read 3 s apart, 2026-12-03): 189 read,
every cell matching a second reader's; 22 headlines read by hand against the notes, all right.

notes(session) also gives money.py the bills whose newest note costs those funds $20,000 or more ("big").
"""
import glob, html, json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.ut import profile as P

BY = "Legislative Fiscal Analyst"
FUNDS = "the state's general and education funds"
TIP = ("The Office of the Legislative Fiscal Analyst’s estimate for the General, Income Tax and Uniform School Funds, "
       "the funds the budget balances. A bill costing them $20,000 or more waits in the other house for the final budget "
       "decisions in the session’s last days (Joint Rule 4-4-101). A new note is written for each version of the bill.")


def _num(cell):
    """"$(5,000,000)" -> -5000000.0, "$0" -> 0.0."""
    m = re.fullmatch(r"\$\s*(\()?([\d,]+(?:\.\d+)?)\)?", cell.strip())
    if not m:
        return None
    n = float(m.group(2).replace(",", ""))
    return -n if m.group(1) else n


def read(page):
    """The note's two net rows, or {} when its first table isn't there as expected."""
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style).*?</\1>", "", page))))
    m = re.search(r"Net GF/ITF/USF \(rev\.?-exp\.?\)\s*(\$\(?[\d,.]+\)?)\s*(\$\(?[\d,.]+\)?)\s*(\$\(?[\d,.]+\)?)", t)
    if not m:
        return {}
    on, one, tot = (_num(x) for x in m.groups())
    if None in (on, one, tot) or abs(on + one - tot) > 1:
        return {}
    a = re.search(r"Net All Funds \(rev-?\.?exp\.?\)\s*((?:\$\(?[\d,.]+\)?\s*){1,4})", t)
    alls = [_num(x) for x in re.findall(r"\$\(?[\d,.]+\)?", a.group(1))] if a else []
    # (All $0 and the note's words agree: HB 537 of 2026's table is $0, its words "may forgo ... $58 million".)
    plain = all(f"will not materially impact state {x}" in t for x in ("revenue", "expenditures"))
    return {"on": on, "one": one, "all": alls, "plain": plain}


def headline(r):
    if not r:
        return ""
    on, one, alls = r["on"], r["one"], r.get("all") or []
    if on == 0 and one == 0:
        return F.line("none") if r.get("plain") and alls and all(x == 0 for x in alls) else ""
    # (Most of the money in other funds: SB 187 of 2025, $7,500 from these, $51 million from others. The link alone.)
    t = on + one
    if alls and max(abs(x) for x in alls) < abs(t) / 2:
        return ""  # (moved between funds: SB 65 of 2026, $887 million out of these into a new one)
    if any(x * t < 0 or abs(x) > 2 * max(abs(t), abs(on), abs(one)) + 10000 for x in alls):
        return ""
    if on <= 0 and one <= 0:
        if on and one:
            return f"Costs {FUNDS} about {F.dollars(on)} a year, plus {F.dollars(one)} once"
        return f"Costs {FUNDS} about {F.dollars(on)} a year" if on else f"Costs {FUNDS} about {F.dollars(one)} once"
    if on >= 0 and one >= 0:
        if on and one:
            return f"Adds about {F.dollars(on)} a year to {FUNDS}, plus {F.dollars(one)} once"
        return (f"Adds about {F.dollars(on)} a year to {FUNDS}" if on
                else f"Adds about {F.dollars(one)} to {FUNDS} once")
    return ""


def cache_path(session):
    return os.path.join(P.DATA, str(session), "fiscalnotes.json")


def load(session):
    try:
        return json.load(open(cache_path(session)))
    except (OSError, ValueError):
        return {}


def newest(session):
    """Bill -> (the address of the note on the bill as it stands, its version number "0", "1" ..., or None when that
    version has no note yet and the note is an earlier version's)."""
    out = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "bills", "*.json")):
        try:
            d = json.load(open(f))
        except (OSError, ValueError):
            continue
        docs = [(int(v.get("subVersion") or 0), x) for v in d.get("billVersionList") or [] for x in v.get("billDocs") or []
                if x.get("fileType") == "PubFN" and str(x.get("url", "")).endswith(".fn.html")]
        # (A substitute filed but not adopted is in the list too, and its note can be the newest.)
        now = next((int(v.get("subVersion") or 0) for v in d.get("billVersionList") or [] if v.get("activeVersion")), None)
        bill = re.sub(r"^([A-Z]+)0*(\d+)$", r"\1\2", d.get("billNumber") or "")
        mine = [p for p in docs if now is None or p[0] == now]
        older = [p for p in docs if now is not None and p[0] < now]
        if mine:
            n, x = max(mine, key=lambda p: (p[1].get("fileDate") or "", p[0]))
            out[bill] = (x["url"], str(n))
        elif older:
            out[bill] = (max(older, key=lambda p: p[0])[1]["url"], None)
    return out


def notes(session):
    have = load(session)
    out = {}
    for bill, (url, sub) in newest(session).items():
        r = (have.get(url.rsplit("/", 1)[-1]) or {}) if sub is not None else {}
        c = headline(r)
        n = F.note(url, BY, c, ("as introduced" if sub == "0" else f"substitute {sub}") if c else "", TIP if c else "")
        if r and r["on"] + r["one"] <= -20000:
            n["big"] = 1
        out[bill] = n
    return out


def main(session, minutes=6):
    """Each bill's newest note not read yet, 2 s apart (a version's note is read once)."""
    have = load(session)
    # (An all-$0 note read before its words were kept, 2026-12-10, is read again.)
    fresh = lambda r: r is not None and (not r or r["on"] or r["one"] or "plain" in r)
    todo = [u for u, _ in newest(session).values() if not fresh(have.get(u.rsplit("/", 1)[-1]))]
    stop, done = time.time() + minutes * 60, 0
    for url in todo:
        if time.time() > stop:
            break
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org data fetch"})
            with urllib.request.urlopen(req, timeout=60) as r:
                have[url.rsplit("/", 1)[-1]] = read(r.read().decode("utf-8", "replace"))
        except Exception as e:  # noqa: BLE001  (a note not up yet: the next run tries again)
            print(f"  {url}: {type(e).__name__}", file=sys.stderr)
        done += 1
        if done % 50 == 0:
            json.dump(have, open(cache_path(session), "w"))
        time.sleep(2)
    json.dump(have, open(cache_path(session), "w"))
    print(f"fiscal notes {session}: {done} read now, {len(todo) - done} left; {sum(1 for v in have.values() if v)} of {len(have)} read")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else time.localtime().tm_year, float(sys.argv[2]) if len(sys.argv) > 2 else 6)

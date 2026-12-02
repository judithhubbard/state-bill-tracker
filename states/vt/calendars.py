#!/usr/bin/env python3
"""Vermont committees' tallies, from the House and Senate Calendars (2026-12-02; notes/committee-votes-survey.md).

Vermont publishes no committee roll calls by name (the Legislature's API has floor tallies only), but each committee
report printed on a calendar ends with the committee's tally: "Rep. Duke of Burlington, for the Committee on Commerce and
Economic Development, recommends that the resolution ought to be adopted in concurrence. (Committee Vote: 10-0-1)"; the
Senate's "Reported favorably by Senator Hashim for the Committee on Judiciary. (Committee vote: 4-0-1)" (yeas, nays,
absent). A report first appears on the house's Notice Calendar the day the Legislature's API records it there ("Notice
Calendar: Favorable with Amendment", "Entered on Notice Calendar"), so only those days' calendars are read:
legislature.vermont.gov/Documents/<biennium>/Docs/CALENDAR/<hc|sc><YYMMDD>.pdf (robots.txt: /Documents/ allowed,
"Crawl-delay: 30"), one request every 30.5 seconds within --minutes, each once (a 404, not posted, asked again a week
later), the text kept in data/vt/calendars/<biennium>/<hc260212>.txt. About 250 calendars a biennium.

votes(biennium) -> {"H91": [(house, committee, day, yeas, nays, favorable)]}: each bill's (House and Senate bills only)
reports, once each (a report stays on later calendars: the first day it's printed is kept), the committee the one whose
member "for the Committee on X" reports just before the tally. An unfavorable report ("ought not to pass",
"Unfavorable") is a vote against the bill: convert.py turns it round. No names: they aren't published.

Usage: python3 states/vt/calendars.py [--minutes 4] [biennium ...]
"""
import glob, json, os, re, sys, time
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.vt import profile as P
from states.vt import vetoes as V

FOLDER = os.path.join(P.DATA, "calendars")


def wanted(biennium):
    """The calendars that print committee reports: [(name, day)], the (house, day) of every bill's Notice Calendar entry."""
    out = set()
    for f in glob.glob(os.path.join(V.API, str(biennium), "bills", "*.json")):
        try:
            hist = (json.load(open(f, encoding="utf-8")).get("bill") or {}).get("StatusHistory") or []
        except (OSError, ValueError):
            continue
        for h in hist:
            if "Notice" in (h.get("Location") or "") and h.get("Chamber") in ("House", "Senate"):
                day = V._mdy(h.get("StatusDate"))
                if day:
                    out.add((("hc" if h["Chamber"] == "House" else "sc") + day[2:4] + day[5:7] + day[8:10], day))
    return sorted(out, key=lambda x: x[1], reverse=True)


def _state(biennium):
    try:
        return json.load(open(os.path.join(FOLDER, str(biennium), "state.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def fetch(bienniums, minutes=4, today=None):
    today = today or date.today()
    stop = time.time() + minutes * 60
    V._LAST[0] = time.time()  # (the veto letters may have just asked: the crawl delay counts from now)
    got = 0
    try:
        for bien in sorted(bienniums, reverse=True):
            st = _state(bien)
            folder = os.path.join(FOLDER, str(bien))
            os.makedirs(folder, exist_ok=True)
            for name, day in wanted(bien):
                if os.path.exists(os.path.join(folder, f"{name}.txt")) or day > today.isoformat():
                    continue
                if (st.get(name) or "") > (today - timedelta(days=7)).isoformat():
                    continue
                if time.time() + V.GAP > stop:
                    raise TimeoutError
                body = V._get(f"{V.SITE}/Documents/{bien}/Docs/CALENDAR/{name}.pdf")
                if isinstance(body, bytes) and body[:4] == b"%PDF":
                    t = V._text(body)
                    if t.strip():
                        with open(os.path.join(folder, f"{name}.txt"), "w", encoding="utf-8") as f:
                            f.write(t)
                        got += 1
                        continue
                st[name] = today.isoformat()
                with open(os.path.join(folder, "state.json"), "w", encoding="utf-8") as f:
                    json.dump(st, f, indent=0, sort_keys=True)
    except TimeoutError:
        pass
    except RuntimeError as e:
        print(f"calendars: stopped ({e})", flush=True)
    print(f"calendars: {got} read", flush=True)


HEAD = re.compile(r"^\s{4,}(H|S)\.\s?(\d+)\.?\s*$")
OTHER = re.compile(r"^\s{4,}(?:J\.R\.[HS]\.|H\.C\.R\.|S\.C\.R\.|H\.R\.|S\.R\.|Prop\.)\s?\d+\.?\s*$")
TALLY = re.compile(r"\(Committee [Vv]ote:\s*(\d+)-(\d+)(?:-(\d+))?\)")
COMMITTEE = re.compile(r"for\s+the\s+Committee\s+on\s+(.+?)(?:,|\.(?:\s|$))", re.S)


def reports(text):
    """A calendar's text -> [(bill, house, committee, yeas, nays, favorable)]."""
    out = []
    bill, buf = None, []

    def flush():
        if not bill:
            return
        block = "\n".join(buf)
        last = 0
        for m in TALLY.finditer(block):
            before = block[last:m.start()]
            cms = list(COMMITTEE.finditer(before))
            if cms:
                c = re.sub(r"\s+", " ", cms[-1].group(1)).strip(" .")
                tail = before[cms[-1].start():]
                fav = not re.search(r"ought not to pass|unfavorabl", tail, re.I)
                out.append((bill, c, int(m.group(1)), int(m.group(2)), fav))
            last = m.end()
    for line in text.replace("\f", "\n").split("\n"):
        h = HEAD.match(line)
        if h or OTHER.match(line):
            flush()
            bill, buf = (f"{h.group(1)}{int(h.group(2))}" if h else None), []
            continue
        buf.append(line)
    flush()
    return out


def votes(biennium):
    """{"H91": [(house, committee, day, yeas, nays, favorable)]}, each report once, at the first calendar printing it."""
    out = {}
    for path in sorted(glob.glob(os.path.join(FOLDER, str(biennium), "*.txt"))):
        name = os.path.basename(path)[:-4]
        m = re.fullmatch(r"(hc|sc)(\d\d)(\d\d)(\d\d)", name)
        if not m:
            continue
        house = "H" if m.group(1) == "hc" else "S"
        day = f"20{m.group(2)}-{m.group(3)}-{m.group(4)}"
        for bill, c, y, n, fav in reports(open(path, encoding="utf-8").read()):
            have = out.setdefault(bill, [])
            if not any(v[0] == house and v[1] == c and v[3:] == (y, n, fav) for v in have):
                have.append((house, c, day, y, n, fav))
    return out


if __name__ == "__main__":
    args = sys.argv[1:]
    mins = float(args[args.index("--minutes") + 1]) if "--minutes" in args else 4
    biens = [int(a) for a in args if a.isdigit() and not (args.index(a) > 0 and args[args.index(a) - 1] == "--minutes")]
    if not biens:
        biens = sorted(int(os.path.basename(p)) for p in glob.glob(os.path.join(V.API, "*")) if os.path.basename(p).isdigit())
    fetch(biens, minutes=mins)

#!/usr/bin/env python3
"""West Virginia's legislators elected November 3, 2026 (in office from December 1: W. Va. Const. art. VI, sec. 3;
balance.py's TAKE_OFFICE_EARLY), written once as states/wv/elected_2026.json, while the Legislature's House and Senate
rosters (read daily by fetch.py) still list the 2025-26 members. The Secretary of State's 2026 general election results
aren't linked from sos.wv.gov yet, and its results host (results.enr.clarityelections.com) answers with an AWS WAF
challenge (x-amzn-waf-action: challenge), which isn't worked around.

Two sources, read side by side, every seat in both:
- Wikipedia's "2026 West Virginia House of Delegates election" and "2026 West Virginia Senate election" (their
  "General election results" / "By district" tables: each district's incumbent and winner, ticked).
- WV MetroNews's election results (elections.wvmetronews.com, "Powered by Citynet": the county returns, every precinct
  reported; no robots.txt): each House district's and Senate race's candidates, parties and votes, the most votes
  winning (or the one unopposed candidate).
Every seat where the two disagree stops the run unless listed in AGREED with the reason. They totaled: House 79 R,
21 D (MetroNews's November 5 story and Mountain State Spotlight's November 4 story: Democrats 21, up from 9); Senate
30 R, 4 D (Wikipedia; MetroNews and Mountain State Spotlight: Democrats from two to four).

The Senate: 17 regular seats (one of each district's two, four-year terms) and two special elections for unexpired terms
(Districts 3 and 17, to 2028). Each entry names the incumbent whose seat it was ("was"); contacts.py keeps each
district's other senator from the last contacts file.

A one-time read by hand (pages cached in the folder given), not run on GitHub; contacts.py reads the file while the
rosters are stale. Usage:
  python3 states/wv/elected.py <folder for the pages>
One request a second; a User-Agent naming statebilltracker.org.
"""
import html, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states.seated import same_person

OUT = os.path.join(HERE, "elected_2026.json")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
WIKI = {"H": "https://en.wikipedia.org/wiki/2026_West_Virginia_House_of_Delegates_election",
        "S": "https://en.wikipedia.org/wiki/2026_West_Virginia_Senate_election"}
METRO = {"H": "https://elections.wvmetronews.com/results.cfm?func=showresults&show=stdelegates",
         "S": "https://elections.wvmetronews.com/results.cfm?func=showresults&show=stsenate"}
PARTY = {"R": "Republican", "D": "Democratic", "I": "Independent", "L": "Libertarian", "C": "Constitution"}
# Seats where the two sources disagree, settled by hand.
AGREED = {
    # Wikipedia's table ticks Jocelyn Blackwell (D) but calls the seat a "Republican hold", and its own summary counts
    # 79 R to 21 D (which needs this seat Republican); MetroNews: Danny Hamrick (R) 3,254, Blackwell 1,875.
    "H:69": {"name": "Danny Hamrick", "party": "Republican",
             "note": "MetroNews's returns (Hamrick 3,254, Blackwell 1,875); Wikipedia ticks Blackwell in its table but "
                     "calls the seat a Republican hold and counts 79-21 in its summary"},
}
SPLIT = {"H": {"Republican": 79, "Democratic": 21}}  # MetroNews and Mountain State Spotlight (Democrats 21)


def get(url, path):
    if not os.path.exists(path):
        time.sleep(1)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            body = r.read()
        with open(path, "wb") as f:
            f.write(body)
    return open(path, encoding="utf-8", errors="replace").read()


def lines_of(page):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", t))
    return [x.strip() for x in t.split("\n") if x.strip()]


def wikipedia(h, folder):
    """{district ("5", "17sp"): (incumbent, winner, party)} from the results table."""
    lines = lines_of(get(WIKI[h], os.path.join(folder, f"wiki_{h}.html")))
    t = "|".join(lines)
    # (the section headings, not the table of contents: "|By district|[|edit|]|")
    start = t.index("|General election results|[|edit|]|" if h == "H" else "|By district|[|edit|]|")
    end = t.index("|Primary election results|" if h == "H" else "|District 1|[|edit|]|", start)
    t = re.sub(r"style=[^|]*", "", t[start:end])
    parts = re.split(r"\|(\d+)(?:st|nd|rd|th)( \(sp\))?\|", t)
    out = {}
    for i in range(1, len(parts), 3):
        d, sp, b = parts[i], parts[i + 1], parts[i + 2]
        incumbent = re.sub(r"^[RD]\+[\d.]+\|", "", b).split("|")[0]
        won = re.findall(r"▌\|Y\|([^|(]+?)\s*\|?\s*\((\w+)\)", b)
        out[d + ("sp" if sp else "")] = (incumbent, won[0][0], won[0][1]) if len(won) == 1 else None
    return out


def metronews(h, folder):
    """{district: [(party letter, NAME, votes or None)]} from the results page."""
    lines = lines_of(get(METRO[h], os.path.join(folder, f"metro_{h}.html")))
    out, cur = {}, None
    for i, x in enumerate(lines):
        m = re.match(r"(?:House of Delegates|State Senate)\s*-\s*(\d+)\w\w (?:Delegate|Senatorial) District( \(Unexpired\))?", x)
        if m:
            cur = m.group(1) + ("sp" if m.group(2) else "")
            out[cur] = []
            continue
        if cur and x in PARTY and i + 2 < len(lines):
            j = i + 2 if lines[i + 1] == "(i)" else i + 1
            votes = lines[j + 1].replace(",", "")
            if votes.isdigit():
                out[cur].append((x, lines[j], int(votes)))
            elif any("UNOPPOSED" in y for y in lines[i - 3:i]):
                out[cur].append((x, lines[j], None))
    return out


def main(folder):
    os.makedirs(folder, exist_ok=True)
    seats, problems = {}, []
    from collections import Counter
    for h in ("H", "S"):
        wp, mn = wikipedia(h, folder), metronews(h, folder)
        for d in sorted(set(wp) | set(mn), key=lambda x: (int(re.match(r"\d+", x).group()), x)):
            sid = f"{h}:{d}"
            w, cands = wp.get(d), mn.get(d) or []
            top = max(cands, key=lambda c: c[2] or 0) if cands else None
            if top and len(cands) > 1 and sorted(c[2] for c in cands)[-2] == top[2]:
                top = None  # a tie
            agree = w and top and same_person(w[1], top[1].title()) and w[2] == PARTY[top[0]]
            if sid in AGREED:
                seats[sid] = dict(AGREED[sid], was=w[0] if w else None)
            elif not agree:
                problems.append(f"{sid}: Wikipedia {w}, MetroNews {cands}")
            else:
                seats[sid] = {"name": w[1], "party": w[2], "was": w[0], "votes": top[2]}
    for h, want in SPLIT.items():
        got = dict(Counter(v["party"] for k, v in seats.items() if k[0] == h))
        if got != want:
            problems.append(f"{h}: {got}, reported {want}")
    if problems or sum(1 for k in seats if k[0] == "H") != 100 or sum(1 for k in seats if k[0] == "S") != 19:
        raise SystemExit("The sources disagree or a seat is missing:\n  " + "\n  ".join(problems))
    out = {"_about": "Winners of West Virginia's 100 House of Delegates seats and 19 Senate races (17 regular, the "
                     "unexpired terms in Districts 3 and 17: '3sp', '17sp'), November 3, 2026 (states/wv/elected.py): "
                     "Wikipedia's results tables and WV MetroNews's returns, which agree on every seat but House 69 "
                     "(AGREED). 'was': the incumbent whose seat it was.",
           "sources": list(WIKI.values()) + list(METRO.values()) + [
               "https://wvmetronews.com/2026/11/05/blue-wave-splashes-on-to-west-virginia/",
               "https://mountainstatespotlight.org/2026/11/04/west-virginia-legislature-changes/"],
           "read": time.strftime("%Y-%m-%d"),
           "seats": seats}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"{OUT}: {len(seats)} seats, {dict(Counter((s[0], v['party']) for s, v in seats.items()))}")


if __name__ == "__main__":
    main(sys.argv[1])

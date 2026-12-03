#!/usr/bin/env python3
"""Tennessee's legislators elected November 3, 2026 (in office from election day, Tenn. Const. art. II, sec. 3:
balance.py's TAKE_OFFICE_EARLY), written once as states/tn/elected_2026.json, while Open States and LegiScan still list
the 114th General Assembly's members and the official sources turn us away (capitol.tn.gov robots-barred; sos.tn.gov and
elections.tn.gov answer 403: states/tn/NOTES.md).

Two sources, read side by side, every House seat in both:
- Wikipedia's "2026 Tennessee House of Representatives election" (its Overview table: each district's winner, ticked)
  and "2026 Tennessee Senate election" (not filled in after the election: used for nominees only).
- Tennessee Firefly's race pages (tnfirefly.com/elections/general-assembly/{house,senate}/N, a Nashville newsroom's
  pages built from the Secretary of State's returns): the winner ("Won the seat") of all 99 House and 17 Senate races.
  Spot-checked against Knox County's own election-night report (elections.knoxcounty.org/results/cumulative.pdf):
  House 18 (Goldberg 55.04%) and Senate 7 (Briggs 52.72%) match Firefly's figures.
House District 93 had no name on the ballot (G.A. Hardaway's petition failed; he died in April): the Shelby County
Election Commission's Write-in Names Report (November 3, 2026) gives John Bradley 2,052 of 3,346 write-in votes (775 not
certified, the next 352), so he won whatever those 775 were. Firefly lists no winner there; Wikipedia counts him a
Democrat (the Democratic hold that makes its 69-30), the ballot gave no party.

Names: Wikipedia's for the House (the name the member goes by: "Andrew Swafford", not the ballot's "Andy (Andrew) J.
Swafford"), Firefly's for the Senate; returning members keep the last contacts file's name anyway (seated.merge()).
Every seat where the two disagree is printed and stops the run unless listed in AGREED. The even-numbered Senate seats
weren't up (four-year terms, elected 2024): contacts.py takes those senators from the last contacts file.

A one-time read by hand (pages cached in the folder given), not run on GitHub; Open States or LegiScan's 2027 session
replace it when they list the new members (contacts.py's stale()). Usage:
  python3 states/tn/elected.py <folder for the pages>
One request a second; a User-Agent naming statebilltracker.org.
"""
import html, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states.seated import same_person

OUT = os.path.join(HERE, "elected_2026.json")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
WIKI = {"H": "https://en.wikipedia.org/wiki/2026_Tennessee_House_of_Representatives_election",
        "S": "https://en.wikipedia.org/wiki/2026_Tennessee_Senate_election"}
FIREFLY = "https://tnfirefly.com/elections/general-assembly/{}/{}"
SHELBY = "https://www.electionsshelbytn.gov/wp-content/uploads/2026/11/Write-In-Names-Report.pdf"
KNOX = "https://elections.knoxcounty.org/results/cumulative.pdf"
# Seats the two sources leave to a third (see above).
WRITE_IN = {"H:93": {"name": "John Bradley", "party": "Democratic", "votes": 2052, "of": 3346, "source": SHELBY,
                     "note": "write-in (no name on the ballot); party from Wikipedia, none on the ballot"}}
SENATE_UP = range(1, 34, 2)  # the odd-numbered districts in 2026


def get(url, path):
    if not os.path.exists(path):
        time.sleep(1)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            body = r.read()
        with open(path, "wb") as f:
            f.write(body)
    return open(path, encoding="utf-8").read()


def text(page, sep="\n"):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", sep, t))


def firefly(folder):
    out = {}
    for h, word, seats in (("H", "house", range(1, 100)), ("S", "senate", SENATE_UP)):
        for d in seats:
            lines = [x.strip() for x in text(get(FIREFLY.format(word, d), os.path.join(folder, f"ff_{h}{d}.html")))
                     .split("\n") if x.strip()]
            won = [(re.sub(r"\s+", " ", lines[k - 1]), lines[k + 1]) for k in range(1, len(lines) - 1)
                   if lines[k] == "Won the seat"]
            out[f"{h}:{d}"] = won[0] if len(won) == 1 else None
    return out


def wikipedia_house(folder):
    t = re.sub(r"[ \t]+", " ", text(get(WIKI["H"], os.path.join(folder, "wiki_house.html")), " "))
    t = t[t.index(" Overview [ edit ]"):t.index(" District 1 [ edit ]")]
    parts = re.split(r"\n\s*District (\d+)\s*\n", t)
    out = {}
    for i in range(1, len(parts), 2):
        won = re.findall(r"▌ Y (.+?) \((\w+)\)", parts[i + 1])
        out[f"H:{parts[i]}"] = won[0] if len(won) == 1 else None
    return out


def main(folder):
    os.makedirs(folder, exist_ok=True)
    ff, wp = firefly(folder), wikipedia_house(folder)
    get(WIKI["S"], os.path.join(folder, "wiki_senate.html"))  # (kept with the pages read; no results in it yet)
    seats, problems = {}, []
    for sid, f in ff.items():
        if sid in WRITE_IN:
            seats[sid] = dict(WRITE_IN[sid])
            continue
        w = wp.get(sid) if sid[0] == "H" else None
        if not f or (sid[0] == "H" and not (w and same_person(w[0], f[0]) and w[1][0] == f[1][0])):
            problems.append(f"{sid}: Firefly {f}, Wikipedia {w}")
            continue
        seats[sid] = {"name": (w or f)[0], "party": f[1], "firefly": f[0]}
    if problems or len(seats) != 99 + len(SENATE_UP):
        raise SystemExit("The sources disagree or a seat is missing:\n  " + "\n  ".join(problems))
    out = {"_about": "Winners of Tennessee's 99 House seats and the 17 odd-numbered Senate seats, November 3, 2026 "
                     "(states/tn/elected.py): Wikipedia's House overview and Tennessee Firefly's race pages, which "
                     "agree on every House seat; Firefly alone for the Senate (Wikipedia's Senate page has no results "
                     "yet); House 93 from Shelby County's write-in report. The even-numbered Senate seats weren't up.",
           "sources": [WIKI["H"], WIKI["S"], FIREFLY.format("house", "N"), FIREFLY.format("senate", "N"), SHELBY, KNOX],
           "read": time.strftime("%Y-%m-%d"),
           "seats": dict(sorted(seats.items(), key=lambda x: (x[0][0], int(x[0][2:]))))}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    from collections import Counter
    print(f"{OUT}: {len(seats)} seats, {dict(Counter((s[0], v['party']) for s, v in seats.items()))}")


if __name__ == "__main__":
    main(sys.argv[1])

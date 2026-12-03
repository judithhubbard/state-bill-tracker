#!/usr/bin/env python3
"""Oklahoma's senators elected in 2026 (the 61st Legislature took office November 18, 2026: balance.py's
TAKE_OFFICE_EARLY), written once as states/ok/elected_2026.json, while Open States and LegiScan still list the 60th's
senators and the official sources turn us away (www.oksenate.gov a Sucuri script challenge; the State Election Board's
results.okelections.us answers 403: states/ok/NOTES.md). The House comes from okhouse.gov (contacts.py).

Two sources, read side by side, every seat in both:
- Wikipedia's "2026 Oklahoma Senate election" (its "Summary of elections" table of the 24 even-numbered seats, and its
  "Special elections" table: District 17's unexpired term): each district's winner, ticked, and "Republican hold" etc.
- NonDoc (nondoc.com, an Oklahoma City newsroom): its November 4, 2026 results story (a "SD n: <winner> ..." heading
  for each contested seat), its June 17 primary story (SD 20 and SD 38 decided in the primary, and the seven senators
  "effectively reelected by default" with no opponent filed) and its August 25 runoff story (SD 26, decided in the
  runoff with no general-election opponent). Oklahoma Voice's November 11 story gives the Senate after the election,
  40 Republicans and 8 Democrats (six of the eight Democrats reelected unopposed), and its November 16 story (the oath)
  confirms Erwin (SD 32), Winegeart (SD 26) and Forst (SD 34).
Every seat's NEWS line is a phrase that must appear in the article named; its name must be the same person as
Wikipedia's winner, else the run stops. The odd-numbered seats (but 17) weren't up (four-year terms, elected 2024):
contacts.py takes those senators from its usual sources.

A one-time read by hand (pages cached in the folder given), not run on GitHub. Usage:
  python3 states/ok/elected.py <folder for the pages>
One request a second; a User-Agent naming statebilltracker.org.
"""
import html, json, os, re, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states.seated import same_person

OUT = os.path.join(HERE, "elected_2026.json")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
WIKI = "https://en.wikipedia.org/wiki/2026_Oklahoma_Senate_election"
PAGES = {
    "nov": "https://nondoc.com/2026/11/04/oklahoma-legislative-results-5-house-republicans-ousted-danny-williams-survives/",
    "june": "https://nondoc.com/2026/06/17/legislature-elections-swamp-7-sweep-hardline-challengers-some-incumbents-win-outright/",
    "runoff": "https://nondoc.com/2026/08/25/oklahoma-senate-runoffs-freedom-caucus-cofounder-prieto-ousted-incumbent-stewart-loses-seat/",
    "ov11": "https://oklahomavoice.com/2026/11/11/oklahoma-lawmakers-to-be-sworn-in-next-week/",
    "ov16": "https://oklahomavoice.com/2026/11/16/newly-elected-oklahoma-senators-take-oath-of-office-ahead-of-start-of-senate-term/",
}
# seat: (article, phrase naming the winner, the name in it)
NEWS = {
    "S:2": ("nov", "SD 2: Ally Seifried wins second term", "Ally Seifried"),
    "S:4": ("nov", "SD 4: Tom Woods reelected", "Tom Woods"),
    "S:6": ("nov", "SD 6: David Bullard reelected", "David Bullard"),
    "S:8": ("nov", "SD 8: Bryan Logan wins first full term", "Bryan Logan"),
    "S:10": ("nov", "SD 10: Bill Coleman wins third term", "Bill Coleman"),
    "S:12": ("nov", "SD 12: Todd Gollihare wins second term", "Todd Gollihare"),
    "S:14": ("june", "Sen. Jerry Alvord", "Jerry Alvord"),
    "S:16": ("june", "Sen. Mary Boren", "Mary Boren"),
    "S:17": ("nov", "SD 17: Justin Wood returning to Legislature", "Justin Wood"),
    "S:18": ("nov", "SD 18: Tyler Herring takes Yukon seat", "Tyler Herring"),
    "S:20": ("june", "SD 20: Hall laps LeMarr", "Chuck Hall"),
    "S:22": ("nov", "SD 22: Kristen Thompson wins second term", "Kristen Thompson"),
    "S:24": ("nov", "SD 24: Jon Painter sees victory", "Jon Painter"),
    "S:26": ("runoff", "Winegeart will take the SD 26 seat outright", "Jessica Winegeart"),
    "S:28": ("nov", "SD 28: Grant Green reelected", "Grant Green"),
    "S:30": ("june", "Senate Minority Leader Julia Kirt", "Julia Kirt"),
    "S:32": ("ov11", "Republican Curtis W. Erwin was elected to the post", "Curtis Erwin"),
    "S:34": ("nov", "SD 34: Aaron Forst wins Tulsa County seat", "Aaron Forst"),
    "S:36": ("nov", "SD 36: John Haste wins third term", "John Haste"),
    "S:38": ("june", "SD 38: Vernon vanquishes Buchanan", "Rick Vernon"),
    "S:40": ("june", "Sen. Carri Hicks", "Carri Hicks"),
    "S:42": ("nov", "SD 42: Brenda Stanley win reelection", "Brenda Stanley"),
    "S:44": ("june", "Sen. Michael Brooks", "Michael Brooks"),
    "S:46": ("june", "Sen. Mark Mann", "Mark Mann"),
    "S:48": ("june", "Sen. Nikki Nice", "Nikki Nice"),
}
# The name the member goes by where Wikipedia gives the ballot's full name (NonDoc and Oklahoma Voice: "Justin Wood").
NAME = {"S:17": "Justin Wood"}
SPLIT = {"Republican": 40, "Democratic": 8}  # Oklahoma Voice, November 11, 2026 (the Senate after the election)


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
    return re.sub(r"[ \t\xa0]+", " ", html.unescape(re.sub(r"<[^>]+>", sep, t)))


def wikipedia(folder):
    """{seat: (winner, party)} from the Special elections and Summary of elections tables."""
    lines = [x.strip() for x in text(get(WIKI, os.path.join(folder, "wiki_senate.html")), " ").split("\n")]
    t = "\n".join(x for x in lines if x)
    t = t[t.index("Special elections [ edit ]"):t.index("See also [ edit ]")]
    t = re.sub(r"^Summary of elections \[ edit \].*?Source: \[ \d+ \]$", "", t, flags=re.S | re.M)
    parts = re.split(r"\n(\d{1,2})\n(?=[^\n]+\n[^\n]*>(?:Rep|Dem|Republican|Democratic)\n)", t)
    out = {}
    for i in range(1, len(parts), 2):
        block = parts[i + 1]
        held = re.search(r">(Rep|Dem|Republican|Democratic)\n", block).group(1)[:3]
        party = {"Rep": "Republican", "Dem": "Democratic"}[held]
        gain = re.search(r"(Republican|Democratic|Independent) gain", block)
        won = re.findall(r"^▌ Y (.+?)(?: \(\w+\).*)?$", block, flags=re.M)
        out[f"S:{int(parts[i])}"] = (won[0], gain.group(1) if gain else party) if len(won) == 1 else None
    return out


def main(folder):
    os.makedirs(folder, exist_ok=True)
    wp = wikipedia(folder)
    news = {k: text(get(u, os.path.join(folder, f"news_{k}.html")), " ") for k, u in PAGES.items()}
    news = {k: re.sub(r"\s+", " ", v) for k, v in news.items()}
    seats, problems = {}, []
    for sid in sorted(set(wp) | set(NEWS), key=lambda s: int(s[2:])):
        w, n = wp.get(sid), NEWS.get(sid)
        if not w or not n:
            problems.append(f"{sid}: Wikipedia {w}, news {n}")
            continue
        art, phrase, name = n
        if phrase not in news[art]:
            problems.append(f"{sid}: '{phrase}' isn't in {PAGES[art]}")
        elif not same_person(w[0], name):
            problems.append(f"{sid}: Wikipedia {w[0]}, {art} {name}")
        else:
            seats[sid] = {"name": NAME.get(sid, w[0]), "party": w[1], "news": PAGES[art]}
    from collections import Counter
    if problems or len(seats) != 25:
        raise SystemExit("The sources disagree or a seat is missing:\n  " + "\n  ".join(problems))
    if "40 Republicans and eight Democrats" not in news["ov11"]:
        raise SystemExit("Oklahoma Voice's split isn't in its story")
    out = {"_about": "Winners of Oklahoma's 24 even-numbered Senate seats and District 17's unexpired term, 2026 "
                     "(states/ok/elected.py): Wikipedia's 2026 Oklahoma Senate election tables and NonDoc's results "
                     "stories (November 4; the June 17 primary and August 25 runoff for seats decided there), which "
                     "agree on every seat; Oklahoma Voice for the Senate's 40-8 split. The other odd-numbered seats "
                     "weren't up.",
           "sources": [WIKI] + list(PAGES.values()),
           "read": time.strftime("%Y-%m-%d"),
           "split": SPLIT,
           "seats": seats}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"{OUT}: {len(seats)} seats, {dict(Counter(v['party'] for v in seats.values()))}")


if __name__ == "__main__":
    main(sys.argv[1])

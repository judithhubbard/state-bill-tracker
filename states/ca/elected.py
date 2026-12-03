#!/usr/bin/env python3
"""California's legislators elected November 3, 2026 (in office from the first Monday of December, December 7, 2026:
Cal. Const. art. IV, sec. 2; balance.py's TAKE_OFFICE_EARLY), written once as states/ca/elected_2026.json for
contacts.py, which uses it only if the Assembly's and the Senate's own member lists still name the outgoing members on
December 7 (and to tell when those lists have switched).

The Secretary of State's results site (electionresults.sos.ca.gov, and the api.sos.ca.gov service behind it) serves a
bot challenge and isn't read; its certified Statement of Vote (sos.ca.gov, due December 11) wasn't posted on
2026-12-02. So two other sources, side by side, every seat in both:
- Wikipedia's "2026 California State Assembly election" and "2026 California State Senate election" (each page's
  "Summary by district" table: incumbent and elected member, with party; the 80 Assembly seats and the 20
  even-numbered Senate seats, which were up in 2026).
- Brownstein Hyatt Farber Schreck's "2026 CA Election Results" client alert (a law firm's PDF, November 2026), which
  names the leader or winner of every one of those 100 races. It was written while ballots were still being counted:
  where it names an early leader who later lost, a later report settles the seat (LATER below), and the run stops on
  any other difference.
Party totals are checked against what was reported (REPORTED). The odd-numbered Senate seats weren't up (four-year
terms, elected 2024): contacts.py takes those senators from the last contacts file.

A one-time read by hand (pages cached in the folder given), not run on GitHub. Usage:
  python3 states/ca/elected.py <folder for the pages>
One request a second; a User-Agent naming statebilltracker.org. Needs pdftotext (poppler).
"""
import html, json, os, re, subprocess, sys, time, urllib.request
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states.seated import last_word, same_person

OUT = os.path.join(HERE, "elected_2026.json")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
WIKI = {"A": "https://en.wikipedia.org/wiki/2026_California_State_Assembly_election",
        "S": "https://en.wikipedia.org/wiki/2026_California_State_Senate_election"}
BHFS = "https://www.bhfs.com/wp-content/uploads/2026/11/Client-Alert_-2026-CA-Election-Results_FINAL.pdf"
CALMATTERS = ("https://www.kpbs.org/news/politics/2026/11/19/california-dems-just-super-sized-their-statehouse-"
              "supermajority-whats-next-for-a-fractured-gop")
# Seats where the client alert names someone else (an early leader, or a misspelling), each settled by a later report
# that agrees with Wikipedia.
LATER = {
    "S:2": "The alert spells him 'Damon Connollly' (a typo).",
    "A:54": "The alert spells him 'Mark Gonzales'; Wikipedia and the Assembly's own list 'Mark Gonzalez'.",
    "A:33": "The alert has Macedo leading (an early count; it also tags Cerros (R)). CalMatters, November 19, 2026: 'a 28 "
            "year-old Democrat ... unseated the Republican party Assembly leader' (Macedo); GV Wire, November 14: Macedo "
            "expects to fall short. Wikipedia: Cerros 56,219 (50.7%), Macedo 54,621.",
    "A:36": "The alert has Gonzalez leading (an early count). KQED: 'Assemblymember-elect Ida Obeso-Martinez flipped a "
            "district from red to blue'; NBC Palm Springs, November 8: Gonzalez conceded.",
    "A:66": "The alert has Deen leading (an early count). Rafu Shimpo, November 13, 2026: Seo defeated Deen, 95,319 "
            "(60.2%) to 63,095 (39.8%).",
    "A:68": "The alert has Penaloza leading (an early count). Voice of OC, November 13, 2026: Lopez 'is set to represent "
            "the heart of OC at the State Assembly'; 'Penaloza conceded Wednesday night.'",
    "A:70": "The alert has Ta leading (an early count). Rafu Shimpo, November 13, 2026: Ta lost to Swift, 69,783 (51%) "
            "to 67,034 (49%); CalMatters, November 19: the Democrat 'beat out the Vietnamese Republican incumbent who "
            "represents Little Saigon'.",
    "A:72": "The alert has Van Der Mark leading (an early count). Q Voice News, November 25, 2026: Kluwe declared "
            "victory, leading 110,539 to 109,615 by the Orange County Registrar of Voters' count with about 2,300 "
            "ballots left; Voice of OC, November 13: he 'narrowly pulled ahead'. Wikipedia: Kluwe 110,558 (50.2%), "
            "Van Der Mark 109,625. The closest seat: check it against the Statement of Vote.",
    "A:74": "The alert has Davies leading (an early count). Voice of OC (state candidates and special-interest "
            "spending, November 2026): 'Davies conceded on Nov. 12, congratulating Farias on the win.' Wikipedia: "
            "Farias 102,139 (51.9%), Davies 94,679.",
}
LATER_SOURCES = ["https://qvoicenews.com/2026/11/25/chris-kluwe-declares-victory-in-state-assembly-district-72-race/",
                 "https://voiceofoc.org/2026/11/which-state-candidates-beat-special-interest-spending-in-orange-county-this-year/"]
# Reported after the election: CalMatters (November 19, 2026): 'the 12 Republicans in the Assembly'; Republicans lost
# 'nine of the Republican Party's 29 seats in the 120-member state Legislature' (20 left); LAist: Democrats 'likely
# 100 out of 120'. With the 20 holdover senators (16 D, 4 R), the Senate is 32-8.
REPORTED = {("A", "Republican"): 12, ("A", "Democratic"): 68, ("S", "Republican"): 4, ("S", "Democratic"): 16}
PARTY = {"Dem": "Democratic", "Rep": "Republican", "D": "Democratic", "R": "Republican"}


def get(url, path):
    if not os.path.exists(path):
        time.sleep(1)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            body = r.read()
        with open(path, "wb") as f:
            f.write(body)
    return path


def text(path):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", open(path, encoding="utf-8").read(), flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "\n", t))


def wikipedia(folder):
    """{sid: (name, party)} from each page's "Summary by district" (incumbent, its party, elected member, its party)."""
    out = {}
    for h, head, margin in (("A", "Elected Member", r"[RD]\+[\d.]+\|"), ("S", "Elected senator", "")):
        t = text(get(WIKI[h], os.path.join(folder, f"wiki_{h}.html")))
        i = t.index(head)
        j = min(x for x in (t.find("\nDistrict 1\n", i), t.find("\nDistrict 2\n", i)) if x > 0)
        keep = []
        for line in t[i:j].split("\n"):
            line = re.sub(r"^.*\}\]\]\}'>", "", line.strip())
            if line and line not in ("[", "]", "†") and not re.fullmatch(r"[a-z]|\d+", line):
                keep.append(line)
        parts = re.split(r"\|(\d+)(?:st|nd|rd|th)\|" + margin, "|".join(keep))
        for k in range(1, len(parts), 2):
            toks = [x for x in parts[k + 1].split("|") if x]
            out[f"{h}:{parts[k]}"] = (toks[-2], PARTY[toks[-1].split()[0]])
    return out


def client_alert(folder):
    """{sid: (name, party) or None} from the law firm's PDF: each race's line of candidates, then who leads or won."""
    pdf = get(BHFS, os.path.join(folder, "bhfs.pdf"))
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    t = t[t.index(" SD 2 "):]
    out = {}
    blocks = re.split(r"\n\s*(SD|AD) (\d+)\s+", "\n" + t)
    for i in range(1, len(blocks), 3):
        body = blocks[i + 2].split("* indicates")[0].split("CALIFORNIA STATE ASSEMBLY")[0]
        first, _, rest = body.partition("\n")
        cands = [(re.sub(r"^vs\.?\s+", "", n.strip()), {"®": "R", "Libertarian Party": "L"}.get(p, p))
                 for n, p in re.findall(r"([A-Z][^()]*?)\*?\s*\((D|R|®|Libertarian Party)\)", first)]
        m = re.search(r"([A-Z][\w.' -]+?)\s+(?:leads|wins|is (?:declared )?the official winner)", rest)
        said = m.group(1) if m else (cands[0][0] if "unopposed" in first and cands else None)
        hit = [c for c in cands if said and (same_person(c[0], said) or last_word(c[0]) == last_word(said))]
        sid = ("S" if blocks[i] == "SD" else "A") + f":{int(blocks[i + 1])}"
        out[sid] = (hit[0][0], PARTY.get(hit[0][1], hit[0][1])) if len(hit) == 1 else (said, None)
    return out


def main(folder):
    os.makedirs(folder, exist_ok=True)
    wp, alert = wikipedia(folder), client_alert(folder)
    get(CALMATTERS, os.path.join(folder, "calmatters.html"))  # (kept with the pages read: the reported totals)
    seats, problems = {}, []
    for sid, (name, party) in wp.items():
        a = alert.get(sid)
        agree = a and a[1] == party and same_person(name, a[0])
        if not agree and sid not in LATER:
            problems.append(f"{sid}: Wikipedia {name} ({party}), the client alert {a}")
            continue
        seats[sid] = {"name": name, "party": party}
        if not agree:
            seats[sid]["note"] = LATER[sid]
    unused = set(LATER) - {s for s, v in seats.items() if v.get("note")}
    if unused:
        problems.append(f"LATER lists seats where the sources now agree: {sorted(unused)}")
    count = Counter((s[0], v["party"]) for s, v in seats.items())
    if count != Counter(REPORTED):
        problems.append(f"party totals {dict(count)}, reported {REPORTED}")
    if problems or len(seats) != 100:
        raise SystemExit("The sources disagree or a seat is missing:\n  " + "\n  ".join(problems))
    out = {"_about": "Winners of California's 80 Assembly seats and the 20 even-numbered Senate seats, November 3, 2026 "
                     "(states/ca/elected.py): Wikipedia's summary tables and Brownstein Hyatt Farber Schreck's client "
                     "alert, which agree on 91 seats; the other nine are an early leader or a misspelling in the alert, "
                     "each settled by a later report (the seat's note). The odd-numbered Senate seats weren't up. "
                     "Not yet checked against the Secretary of State's certified Statement of Vote (due December 11).",
           "sources": [WIKI["A"], WIKI["S"], BHFS, CALMATTERS] + LATER_SOURCES,
           "read": time.strftime("%Y-%m-%d"),
           "seats": dict(sorted(seats.items(), key=lambda x: (x[0][0], int(x[0][2:]))))}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"{OUT}: {len(seats)} seats, {dict(count)}")


if __name__ == "__main__":
    main(sys.argv[1])

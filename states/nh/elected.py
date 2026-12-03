#!/usr/bin/env python3
"""New Hampshire's legislators elected November 3, 2026 (the 170th General Court, in office from the first Wednesday of
December, December 2, 2026: balance.py's TAKE_OFFICE_EARLY), written once as states/nh/elected_2026.json, while the
General Court's legislators file and Members.txt still list the 2025-26 members (the Secretary of State's site,
sos.nh.gov, answers 403 even for robots.txt, so its official results aren't read: states/nh/NOTES.md).

Sources, read side by side:
- House: the General Court's own House Record No. 1 of the 2027 session (November 25, 2026: "House of Representatives by
  County, as of 11/24/2026 (unofficial)", every district's members-elect with party, and the county totals), and
  Wikipedia's "2026 New Hampshire House of Representatives election" (its "Summary of results by district" table). The
  two must name the same people (states/seated.py's same_person()) with the same party in every district.
- Senate: Wikipedia's "2026 New Hampshire Senate election" (each district's general-election table) and Citizens Count's
  district pages (citizenscount.org/nh/district/nh-senate-district-NN: "Elected Officials", the senator now serving;
  Citizens Count is a nonpartisan New Hampshire civic site).
Every seat where they disagree stops the run unless it's in AGREED, which records how a third source settled it.
Names: the House Record's for the House (the General Court's own spelling, which its member files will use), Wikipedia's
for the Senate; returning members keep the last contacts file's name anyway (seated.merge()).

A one-time read by hand (pages cached in the folder given), not run on GitHub; contacts.py's next_court() takes over by
itself when the General Court's 2027 legislators file lists the new members. Needs pdftotext (poppler). Usage:
  python3 states/nh/elected.py <folder for the pages>
One request a second (gc.nh.gov: its robots.txt's Crawl-delay of 11 seconds); a User-Agent naming statebilltracker.org.
"""
import html, json, os, re, subprocess, sys, time, urllib.request
from collections import Counter, defaultdict
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states.seated import same_person

OUT = os.path.join(HERE, "elected_2026.json")
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker)"
WIKI = {"H": "https://en.wikipedia.org/wiki/2026_New_Hampshire_House_of_Representatives_election",
        "S": "https://en.wikipedia.org/wiki/2026_New_Hampshire_Senate_election"}
RECORD = "https://gc.nh.gov/house/calendars_journals/calendars/2027/HC%201.pdf"
CC = "https://www.citizenscount.org/nh/district/nh-senate-district-{:02d}"
CC_HOUSE = "https://www.citizenscount.org/nh/district/nh-house-{}-county-district-{:02d}"
COUNTY = {"Belknap": 1, "Carroll": 2, "Cheshire": 3, "Coos": 4, "Grafton": 5, "Hillsborough": 6, "Merrimack": 7,
          "Rockingham": 8, "Strafford": 9, "Sullivan": 10}
PARTY = {"d": "Democratic", "r": "Republican", "i": "Independent", "Dem": "Democratic", "Rep": "Republican",
         "Ind": "Independent", "Democrat": "Democratic"}
TOTALS = {"H": {"Democratic": 293, "Republican": 106, "Independent": 1}, "S": {"Democratic": 15, "Republican": 9}}
# Disagreements settled by a third source (Citizens Count's district page, read 2026-12-02), as (district, name in one
# source) -> what's used.
AGREED = {
    # Wikipedia's table lists Cascadden as a Republican; the House Record and Citizens Count say Democrat (and Wikipedia's
    # own infobox total, 293 Democrats, counts her one).
    ("H", 407, "Corinne Cascadden"): {"name": "Corinne Cascadden", "party": "Democratic"},
    # Wikipedia "Rory Sherman", the House Record "Rory Lovett": Citizens Count "Rory Lovett Sherman", one person.
    ("H", 318, "Rory Lovett"): {"name": "Rory Lovett", "party": "Democratic", "wikipedia": "Rory Sherman"},
    # The House Record's roster "Justin McIssac"; its own seating list, Wikipedia and Citizens Count "McIsaac".
    ("H", 919, "Justin McIssac"): {"name": "Justin McIsaac", "party": "Democratic"},
    # The House Record "Michael Ouellett"; Wikipedia and Citizens Count "Mike Ouellet" (the sitting member).
    ("H", 403, "Michael Ouellett"): {"name": "Mike Ouellet", "party": "Republican"},
    # Wikipedia "James Thibualt" (a typo); the House Record and Citizens Count "James Thibault".
    ("H", 725, "James Thibault"): {"name": "James Thibault", "party": "Republican", "wikipedia": "James Thibualt"},
    # Wikipedia's District 19 table repeats District 17's (Howard Pearl); its text says incumbent Regina Birdsell won
    # re-election, and Citizens Count lists her.
    ("S", 19, "Howard Pearl"): {"name": "Regina Birdsell", "party": "Republican"},
}


def get(url, path, delay=1):
    if not os.path.exists(path):
        time.sleep(delay)
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=60) as r:
            body = r.read()
        with open(path, "wb") as f:
            f.write(body)
    return open(path, "rb").read()


class Tables(HTMLParser):
    """Every <table> as rows of cell texts, rowspan and colspan spread out (footnote marks left out)."""
    def __init__(self):
        super().__init__()
        self.raw, self.stack, self.cell, self.skip = [], [], None, 0

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag in ("style", "script", "sup"):
            self.skip += 1
        elif tag == "table":
            self.stack.append([])
        elif tag == "tr" and self.stack:
            self.stack[-1].append([])
        elif tag in ("td", "th") and self.stack and self.stack[-1]:
            n = lambda x: max(1, int(re.sub(r"\D", "", x or "") or 1))
            self.cell = [[], n(a.get("rowspan")), n(a.get("colspan"))]

    def handle_endtag(self, tag):
        if tag in ("style", "script", "sup"):
            self.skip = max(0, self.skip - 1)
        elif tag in ("td", "th") and self.cell is not None and self.stack and self.stack[-1]:
            self.stack[-1][-1].append((re.sub(r"\s+", " ", "".join(self.cell[0])).strip(), self.cell[1], self.cell[2]))
            self.cell = None
        elif tag == "table" and self.stack:
            self.raw.append(self.stack.pop())

    def handle_data(self, d):
        if self.cell is not None and not self.skip:
            self.cell[0].append(d)

    @staticmethod
    def grid(raw):
        out, pending = [], {}
        for cells in raw:
            row, col, i = [], 0, 0
            while i < len(cells) or col in pending:
                if col in pending:
                    t, left = pending.pop(col)
                    row.append(t)
                    if left > 1:
                        pending[col] = (t, left - 1)
                    col += 1
                    continue
                t, rs, cs = cells[i]
                i += 1
                for _ in range(cs):
                    row.append(t)
                    if rs > 1:
                        pending[col] = (t, rs - 1)
                    col += 1
            out.append(row)
        return out


def tables(page):
    p = Tables()
    p.feed(page)
    return [Tables.grid(t) for t in p.raw]


def wikipedia_house(folder):
    """{district code: [(name, party)]} from the "Summary of results by district" table (its elected half)."""
    page = get(WIKI["H"], os.path.join(folder, "wiki_house.html")).decode("utf-8")
    t = next(t for t in tables(page) if t and t[0][:3] == ["District", "District", "Incumbent"])
    out = defaultdict(list)
    for r in [[c.replace("ö", "o") for c in r] for r in t[1:]]:
        if len(r) < 10 or r[0] not in COUNTY:
            continue
        # The elected half: the cells after the incumbent's, less the county and district (one county's row is shifted).
        el = [c for c in r[5:-1] if c and c not in COUNTY and not c.isdigit()]
        out[COUNTY[r[0]] * 100 + int(r[1])].append((el[0] if len(el) == 1 else str(el), PARTY.get(r[-1], r[-1])))
    return out


def house_record(folder):
    """The House Record's "House of Representatives by County": ({code: [(name, party)]}, {code: seats}, {county: [D, R,
    I]})."""
    pdf = os.path.join(folder, "HC1_2027.pdf")
    get(RECORD, pdf, delay=11)
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True, check=True).stdout
    t = t[t.index("HOUSE OF REPRESENTATIVES BY COUNTY"):]
    upper = {k.upper(): v for k, v in COUNTY.items()}
    county = district = None
    members, seats, totals, pend = defaultdict(list), {}, {}, ""
    for line in t.split("\n"):
        s = (pend + " " + line.strip()).strip() if pend else line.strip()
        pend = ""
        if s.startswith("District No.") and not re.search(r"\(\d+\)$", s):
            pend = s  # (a district's list of towns runs onto the next line)
            continue
        m = re.fullmatch(r"D: (\d+) R: (\d+)(?: I: (\d+))?", s)
        if m:
            totals[county] = [int(x or 0) for x in m.groups()]
            continue
        m = re.fullmatch(r"([A-Z]+)(?: COUNTY)? \((\d+)\)", s)
        if m and m.group(1) in upper:
            county = upper[m.group(1)]
            continue
        m = re.match(r"District No\. (\d+) \(.*\) \((\d+)\)$", s)
        if m and county:
            district = county * 100 + int(m.group(1))
            seats[district] = int(m.group(2))
            continue
        m = re.match(r"(.+?), ([rdi]), ", s)
        if m and district:
            members[district].append((m.group(1).strip(), PARTY[m.group(2)]))
        elif district and sum(len(v) for v in members.values()) >= 400 and s:
            break
    return members, seats, totals


def wikipedia_senate(folder):
    """{district: (name, party)}: each district section's general-election table (the one with a hold/gain line), its
    top vote-getter."""
    page = get(WIKI["S"], os.path.join(folder, "wiki_senate.html")).decode("utf-8")
    heads = [(m.start(), int(m.group(1))) for m in re.finditer(r'<h2 id="District_(\d+)"', page)]
    out = {}
    for i, (pos, d) in enumerate(heads):
        part = page[pos:heads[i + 1][0] if i + 1 < len(heads) else page.find('id="See_also"', pos)]
        for t in tables(part):
            if not any(re.search(r"\b(hold|gain)\b", " ".join(r)) for r in t):
                continue
            rows = [r for r in t[1:] if len(r) >= 5 and r[1] in PARTY.values()]
            votes = lambda r: int(r[3].replace(",", "")) if r[3].replace(",", "").isdigit() else -1
            top = max(rows, key=votes)
            out[d] = (re.sub(r"\s*\([Ii]ncumbent\)", "", top[2]).strip(), top[1])
    return out


def citizens_count(url, path):
    """The officials Citizens Count lists for a district: [(name, party)]."""
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", get(url, path).decode("utf-8"), flags=re.S)
    lines = [x.strip() for x in html.unescape(re.sub(r"<[^>]+>", "\n", t)).split("\n") if x.strip()]
    i = lines.index("Elected Officials", lines.index("Number of seats:"))
    n = int(lines[lines.index("Number of seats:") + 1])
    return [(lines[i + 1 + 2 * k], PARTY.get(lines[i + 2 + 2 * k], lines[i + 2 + 2 * k])) for k in range(n)]


def main(folder):
    os.makedirs(folder, exist_ok=True)
    problems, house, senate = [], {}, {}
    wp, (gc, seats, totals) = wikipedia_house(folder), house_record(folder)
    if sum(seats.values()) != 400 or sum(len(v) for v in gc.values()) != 400:
        raise SystemExit(f"The House Record lists {sum(len(v) for v in gc.values())} members for {sum(seats.values())} seats")
    for code in sorted(set(gc) | set(wp)):
        left = list(wp.get(code, []))
        house[code] = []
        for name, party in gc.get(code, []):
            fix = AGREED.get(("H", code, name))
            hit = next((x for x in left if same_person(x[0], name) or (fix and (same_person(x[0], fix["name"])
                                                                                    or x[0] == fix.get("wikipedia")))), None)
            if hit:
                left.remove(hit)
            if fix:
                house[code].append({"name": fix["name"], "party": fix["party"], "houseRecord": name,
                                    "wikipedia": hit and hit[0]})
            elif hit and hit[1] == party:
                house[code].append({"name": name, "party": party, "wikipedia": hit[0]})
            else:
                problems.append(f"H {code}: House Record {name} ({party}), Wikipedia {hit}")
        if left:
            problems.append(f"H {code}: Wikipedia also has {left}")
    wps = wikipedia_senate(folder)
    for d in range(1, 25):
        cc = citizens_count(CC.format(d), os.path.join(folder, f"cc_s{d:02d}.html"))
        w = wps.get(d)
        fix = AGREED.get(("S", d, w[0] if w else ""))
        if fix and cc and same_person(cc[0][0], fix["name"]) and cc[0][1] == fix["party"]:
            senate[f"S:{d}"] = {"name": fix["name"], "party": fix["party"], "citizensCount": cc[0][0], "wikipedia": w[0]}
        elif w and len(cc) == 1 and same_person(w[0], cc[0][0]) and w[1] == cc[0][1]:
            senate[f"S:{d}"] = {"name": w[0], "party": w[1], "citizensCount": cc[0][0]}
        else:
            problems.append(f"S {d}: Wikipedia {w}, Citizens Count {cc}")
    # The third source's reading of each House disagreement, so the AGREED entries can be checked again.
    for (h, code, _), fix in AGREED.items():
        if h == "H":
            co = next(k for k, v in COUNTY.items() if v == code // 100).lower()
            cc = citizens_count(CC_HOUSE.format(co, code % 100), os.path.join(folder, f"cc_h{code}.html"))
            if not any(same_person(n, fix["name"]) or set(n.split()) >= set(fix["name"].split()) for n, p in cc
                       if p == fix["party"]):
                problems.append(f"H {code}: Citizens Count {cc} doesn't confirm {fix}")
    count = {"H": Counter(m["party"] for ms in house.values() for m in ms), "S": Counter(s["party"] for s in senate.values())}
    for h in "HS":
        if dict(count[h]) != TOTALS[h]:
            problems.append(f"{h}: {dict(count[h])}, reported {TOTALS[h]}")
    by_county = {c: [sum(1 for code, ms in house.items() if code // 100 == c for m in ms if m["party"] == p)
                     for p in ("Democratic", "Republican", "Independent")] for c in totals}
    if by_county != totals:
        problems.append(f"county totals {by_county}, the House Record's {totals}")
    if problems:
        raise SystemExit("The sources disagree:\n  " + "\n  ".join(problems))
    out = {"_about": "Winners of New Hampshire's 400 House seats (by district: county code x 100 + district) and 24 Senate "
                     "seats, November 3, 2026 (states/nh/elected.py): the House from the General Court's House Record "
                     "No. 1 of 2027 (members-elect as of November 24, after the recounts) and Wikipedia's results table, "
                     "which agree on every district; the Senate from Wikipedia and Citizens Count. AGREED in elected.py "
                     "lists the seats a third source settled.",
           "sources": [RECORD, WIKI["H"], WIKI["S"], CC.format(1).replace("01", "NN")],
           "read": time.strftime("%Y-%m-%d"),
           "seats": {str(code): {"seats": seats[code], "members": house[code]} for code in sorted(house)},
           "senate": dict(sorted(senate.items(), key=lambda x: int(x[0][2:])))}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"{OUT}: House {dict(count['H'])}, Senate {dict(count['S'])}")


if __name__ == "__main__":
    main(sys.argv[1])

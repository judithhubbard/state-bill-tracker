"""Party control in past years, for the front page map's "Party control" view of 2015 through 2025 (today's comes from
each state's member list, balance.py; next year's from the 2026 election, front_page.next_data()). Writes
states/party_history.json: {"2023": {"_asOf": "2023-05-22", "_source": URL, st: {dots, title}, ...}, ...}, in front_page.map_data()'s
shape, which build_site.sh puts on the front page for the states built in that run. Past years don't change, so this
rarely needs a re-run.

Each year is one day early in the year's session (`NCSL`'s dates: the table NCSL published nearest to March 1, from
January 10, 2018 to May 22, 2023). Sources:
- State legislatures: the National Conference of State Legislatures' "State & Legislative Partisan Composition" tables
  for those days (each chamber's Democrats, Republicans, others and vacancies; PDFs read with pdftotext).
- Congress: the congress-legislators data (public domain; data/us/members/legislators-{current,historical}.json,
  downloaded by states/us/fetch.py): each member's terms with dates and party; independents count with the party they
  caucus with.
- Governors and the President: for 2023 on, each profile's GOVERNORS (who held office that day) and the party below for
  those who have since left (states/legislatures.json has today's), checked against NCSL's governor column; before 2023,
  NCSL's governor column (the profiles' GOVERNORS don't reach back that far); the President from the profile.
- A second source, for checking (`--ballotpedia`): Ballotpedia's "State government trifectas" page (the owner allowed
  Ballotpedia as a source, 2026-11-28), whose tables give each state's governor and each chamber's controlling party for
  every year since 1992. It prints where the two disagree; the rules for those cases are COALITION and CONTROL below.

Rules: a chamber's majority is more than half the members seated that day; a tie is split, even where the lieutenant
governor breaks ties (Connecticut's Senate in 2017-18, 18-18 under a power-sharing agreement; Ballotpedia counts it
Democratic); a chamber a coalition ran is marked by who ran it (COALITION, CONTROL), not by the seat counts.
The Open States people archive (https://github.com/openstates/people, public domain) was the first choice for the
legislatures, but its roles have too many slips for seat counts (members who moved from the House to the Senate shown
in the Senate for their House years, placeholder end dates, missing members: Montana's Senate came to 58 of 50 seats,
Maine's 34 of 35 with the wrong split, New Hampshire's 26 of 24). With a path to a copy of it, this compares each chamber
on the same day and prints where the two differ (`--check`).

Usage: python3 party_history.py [--check PATH_TO_OPENSTATES_PEOPLE] [--ballotpedia]
"""
import glob, importlib, json, math, os, re, subprocess, sys, tempfile
from datetime import date, timedelta
from collections import Counter
from fractions import Fraction

from balance import party_letter, table
from front_page import ADJ, WORD

HERE = os.path.dirname(os.path.abspath(__file__))
# NCSL's partisan composition tables: the day each counts, and where it is.
NCSL = {
    2015: ("2015-01-25", "https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_2015.pdf"),
    2016: ("2016-01-29", "https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_2016.pdf"),
    2017: ("2017-03-01", "https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_2017_March_1_9%20am.pdf"),
    2018: ("2018-01-10", "https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_011018_26973.pdf"),
    2019: ("2019-02-01", "https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_2019_February%201st.pdf"),
    2020: ("2020-04-01", "https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_2020_April%201.pdf"),
    2021: ("2021-02-01", "https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_2-2021.pdf"),
    2022: ("2022-02-02", "https://documents.ncsl.org/wwwncsl/About-State-Legislatures/Legis_Control_February_2022.pdf"),
    2023: ("2023-05-22", "https://documents.ncsl.org/wwwncsl/About-State-Legislatures/2023%20May%20State%20&%20Legislative%20Partisan%20Composi_Adam%20Kuckuk.pdf"),
    2024: ("2024-03-01", "https://documents.ncsl.org/wwwncsl/About-State-Legislatures/Legis-Control-2024-3-1-24.pdf"),
    2025: ("2025-04-30", "https://documents.ncsl.org/wwwncsl/Elections/Legis_Control_2025_4.30.25.pdf"),
}
YEARS = sorted(NCSL)

# Governors (and Presidents) who held office on a March 1 of 2023-2025 and have since left: their parties.
# legislatures.json gives the party of the one serving now.
PAST_PARTY = {
    "de": {"Carney": "D"}, "in": {"Holcomb": "R"}, "la": {"Edwards": "D"}, "mo": {"Parson": "R"}, "nc": {"Cooper": "D"},
    "nd": {"Burgum": "R"}, "nh": {"Sununu": "R"}, "nj": {"Murphy": "D"}, "sd": {"Noem": "R"}, "va": {"Youngkin": "R"},
    "wa": {"Inslee": "D"}, "wv": {"Justice": "R"}, "us": {"Obama": "D", "Biden": "D", "Trump": "R"},
    # Governors whose terms end in December 2026 or January 2027 (governors.py switches on the successor's first day).
    "ak": {"Dunleavy": "R"}, "al": {"Ivey": "R"}, "ca": {"Newsom": "D"}, "co": {"Polis": "D"}, "fl": {"DeSantis": "R"}, "ga": {"Kemp": "R"},
    "ia": {"Reynolds": "R"}, "ks": {"Kelly": "D"}, "me": {"Mills": "D"}, "mi": {"Whitmer": "D"}, "mn": {"Walz": "D"}, "nm": {"Lujan Grisham": "D"},
    "nv": {"Lombardo": "R"}, "oh": {"DeWine": "R"}, "ok": {"Stitt": "R"}, "ri": {"McKee": "D"}, "sc": {"McMaster": "R"}, "tn": {"Lee": "R"},
    "tx": {"Abbott": "R"}, "wi": {"Evers": "D"}, "wy": {"Gordon": "R"},
}

# Chambers a coalition ran (legislatures.json's `coalition` is today's): Alaska's House from 2017 (a majority of
# Democrats, independents and a few Republicans: NCSL's 2017-18 note, "controlled by coalition w/Ds functional
# control"; Ballotpedia: Democratic in 2017-18, shared from 2019; in 2019 organized on February 14, after the table's
# day) and its Senate too from 2023 (in 2023-24 a bipartisan Senate majority of 9 Democrats and 8 Republicans, and a
# Republican-led House majority with rural Democrats and independents); Minnesota's House, tied 67-67 in 2025 under a
# power-sharing agreement.
COALITION = {2017: {"ak": ["H"]}, 2018: {"ak": ["H"]}, 2019: {"ak": ["H"]}, 2020: {"ak": ["H"]}, 2021: {"ak": ["H"]},
             2022: {"ak": ["H"]}, 2023: {"ak": ["S", "H"]}, 2024: {"ak": ["S", "H"]}, 2025: {"ak": ["S", "H"], "mn": ["H"]}}

# Chambers whose seat counts don't show who ran them: in 2017 New York's Senate (32 Democrats, 31 Republicans, but the
# Republicans ran it with the Independent Democratic Conference and Simcha Felder) and Washington's (25-24 counting Tim
# Sheldon a Democrat, run by the Republicans' Majority Coalition Caucus until a special election in November 2017), both
# in NCSL's 2017 note ("controlled by coalition w/Rs functional control") and Ballotpedia's tables; Michigan's House in
# March 2024, 54-54 with two seats vacant after two Democrats resigned in November 2023 (both won city offices), which
# the Democrats kept running (the Speaker, committees) until special elections in April 2024 filled the seats.
# And chambers where no party had more than half the members seated, run by the largest: in January 2018 Maine's House
# (74 Democrats, 70 Republicans, 7 others; Speaker Sara Gideon, D) and Nevada's Senate (10 Democrats, 9 Republicans,
# Patricia Farley, an independent who caucused with the Democrats, and a vacancy; Majority Leader Aaron Ford, D), both
# Democratic in Ballotpedia's tables.
CONTROL = {2017: {"ny": {"S": "R"}, "wa": {"S": "R"}}, 2018: {"me": {"H": "D"}, "nv": {"S": "D"}}, 2024: {"mi": {"H": "D"}}}

# Rows of NCSL's tables that need a correction, each with its reason. NCSL's January 2015 table still marks seats "u"
# (undecided: "several seats too close to call") from the 2014 election, which a "u" left alone counts as not seated:
# Washington's House had 5, and sat 51 Democrats and 47 Republicans (Ballotpedia's "Washington House of Representatives
# elections, 2014": 50-47 after the election, the seat of Roger Freeman (D), who died before it, filled by Carol Gregory
# (D) on January 8, 2015); Maryland's Senate 1, and sat 33 Democrats and 14 Republicans (Ballotpedia's "Maryland State
# Senate elections, 2014"). Missouri's House's 1 was a vacancy (117-45, Ballotpedia's "Missouri House of Representatives
# elections, 2014": one seat vacant).
FIX = {2015: {"wa": {"H": {"D": 51, "R": 47}}, "md": {"S": {"D": 33, "R": 14}}}}
# Governors NCSL's tables leave out or have wrong: Nebraska's, missing from the 2021 and 2022 rows (Pete Ricketts,
# Republican, 2015-2023); Louisiana's in January 2016, still "Rep" though John Bel Edwards (D) took office January 11,
# 2016 (NCSL's 2017 table and Ballotpedia's: Democratic).
GOV_FIX = {2016: {"la": "D"}, 2021: {"ne": "R"}, 2022: {"ne": "R"}}

# Ballotpedia's "State government trifectas" (for --ballotpedia): one table per state, rows Governor, Senate and the lower
# house, a column per year ("92" ... "26": D, R, S for split or shared, I, "-" for Nebraska's Senate).
BALLOTPEDIA = "https://ballotpedia.org/State_government_trifectas"
AGENT = "Mozilla/5.0 (compatible; statebilltracker.org data check)"

# The House's non-voting delegates and Resident Commissioner (not counted, as balance.py leaves them out today).
TERRITORIES = {"DC", "PR", "GU", "VI", "AS", "MP"}


def unquote(s):
    """A YAML scalar: double-quoted ones may hold escapes like \\xE1 (á)."""
    s = s.strip()
    if s.startswith('"'):
        return s[1:-1].encode("latin-1", "backslashreplace").decode("unicode_escape")
    return s.strip("'")


def parse(text):
    """The party and roles lists of an Open States person file (plain YAML, no library needed): each list item's
    keys, whatever order they come in."""
    person, section, item = {"party": [], "roles": []}, None, None
    for line in text.splitlines():
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if m:
            section, item = m.group(1), None
            if section == "name":
                person["name"] = unquote(m.group(2))
            continue
        m = re.match(r"^(- |  )(\w+):\s*(.*)$", line)
        if m and section in ("party", "roles"):
            if m.group(1) == "- ":
                item = {}
                person[section].append(item)
            if item is not None:
                item[m.group(2)] = unquote(m.group(3))
    return person


def held(start, end, day):
    """Whether a role or term with these dates (YYYY-MM-DD, either may be missing) was held on a day."""
    return (not start or start[:10] <= day) and (not end or end[:10] >= day)


def days(a, b):
    """Days from date a to date b (YYYY-MM-DD)."""
    return (date.fromisoformat(b[:10]) - date.fromisoformat(a[:10])).days


# Party switches the archive records without dates (it gives only the party held now): before the day given, the
# member was of the other party. From news reports, as remembered (the NC pair from NC's own 2023 member list,
# data/nc/2023/members.json and NCSL's April 2025 table count them as Democrats; the 2025-26 list says unaffiliated).
SWITCHED = {
    "nc": {"Tricia Cotham": ("2023-04-05", "Democratic"), "Carla Cunningham": ("2025-05-01", "Democratic"),
           "Nasif Majeed": ("2025-05-01", "Democratic")},
    "ga": {"Mesha Mainor": ("2023-07-11", "Democratic")},
    "ca": {"Marie Alvarado-Gil": ("2024-08-07", "Democratic")},
}


def party_on(person, day, state=""):
    """A person's party on a day: the entry whose dates cover it, else the last one listed."""
    switched = SWITCHED.get(state, {}).get(person.get("name"))
    if switched and day < switched[0]:
        return switched[1]
    parties = person["party"]
    return next((p["name"] for p in parties if held(p.get("start_date"), p.get("end_date"), day)),
                parties[-1]["name"] if parties else "")


def state_counts(root, state, seats, day):
    """{chamber letter: Counter of party letters} for the legislators holding a seat on a day, and who they were
    ({chamber: [(district, name, party, start, end)]}, for checking).

    The archive has slips this works around: a member who moved from one house to the other often has their years in
    the old house typed as the new house, ending a day or two before the new role starts (SD's Sue Peterson, WA's Mike
    Chapman), or copied into the new house beside the real role (WA's Marcus Riccelli, NH's David Rochefort). Such roles
    are suspects: a district holding more members than it has seats that day keeps the others, and a suspect who has no
    other place there goes to the other house (district unknown). Montana splits real Senate terms the same way, which
    is why a suspect moves only when its district is over-full."""
    lower = next((c for c in seats if c != "S"), "L")
    other = {"S": lower, lower: "S"}
    folder = os.path.join(root, "data", state)
    files = [parse(open(path, encoding="utf-8").read()) for path in
             glob.glob(os.path.join(folder, "legislature", "*.yml")) + glob.glob(os.path.join(folder, "retired", "*.yml"))]
    # An end date of January 1 is often a placeholder for "left sometime" (NC's Ashton Clemmons, "2024-01-01", served
    # until her successor took the seat in August 2024): such a role runs until the next member in its seat starts,
    # when that's one to twelve months later (a successor starting days later, at a new term, means the date was real).
    starts = {}
    for p in files:
        for r in p["roles"]:
            if r.get("start_date"):
                starts.setdefault((r.get("type"), r.get("district")), []).append(r["start_date"][:10])
    for p in files:
        for r in p["roles"]:
            end = (r.get("end_date") or "")[:10]
            if end.endswith("-01-01"):
                later = [d for d in starts.get((r.get("type"), r.get("district")), []) if d > end]
                if later and 30 < days(end, min(later)) <= 366:
                    r["end_date"] = (date.fromisoformat(min(later)) - timedelta(days=1)).isoformat()
    people = []  # [person, {(chamber, district): suspect}]
    for p in files:
        roles = [({"upper": "S", "lower": lower, "legislature": lower}.get(r.get("type")), r) for r in p["roles"]]
        roles = [(c, r) for c, r in roles if c]
        now = [(c, r) for c, r in roles if held(r.get("start_date"), r.get("end_date"), day)]
        if not now:
            continue
        options = {}
        for c, r in now:
            suspect = lower != "L" and (len(now) > 1 or bool(r.get("end_date")) and any(
                c2 == c and r2 is not r and r2.get("start_date") and 0 <= days(r["end_date"], r2["start_date"]) <= 2
                for c2, r2 in roles))
            key = (c, r.get("district"))
            options[key] = options.get(key, True) and suspect
        people.append([p, options])
    # The most members a district has in each house (New Hampshire's House districts have up to 10): seats over
    # districts, rounded up.
    districts = {c: {d for _, opts in people for c2, d in opts if c2 == c} for c in seats}
    cap = {c: math.ceil(n / max(1, len(districts[c]))) for c, n in seats.items()}
    holders, chosen = Counter(), {}
    for i, (p, opts) in sorted(enumerate(people), key=lambda x: len(x[1][1])):
        if len(opts) == 1:
            chosen[i] = next(iter(opts))
        else:
            chosen[i] = min(opts, key=lambda k: (holders[k] >= cap[k[0]], opts[k], holders[k] / cap[k[0]], k[0] == "S"))
        holders[chosen[i]] += 1
    # Over-full districts: their suspects (latest first) go to the other house until the district fits.
    for place in [k for k, n in holders.items() if n > cap[k[0]]]:
        for i in sorted((i for i, k in chosen.items() if k == place and people[i][1][k]), key=lambda i: people[i][0].get("name", "")):
            if holders[place] <= cap[place[0]]:
                break
            holders[place] -= 1
            chosen[i] = (other[place[0]], "?")
    counts, who = {}, {}
    for i, (c, d) in chosen.items():
        p = people[i][0]
        letter = party_letter(party_on(p, day, state))
        counts.setdefault(c, Counter())[letter] += 1
        who.setdefault(c, []).append((d or "", p.get("name", ""), letter))
    return counts, who


def congress_counts(day):
    """Congress's seats by party on a day, from congress-legislators' terms; independents count with their caucus."""
    counts = {"S": Counter(), "H": Counter()}
    for name in ("legislators-current.json", "legislators-historical.json"):
        path = os.path.join(HERE, "data", "us", "members", name)
        for person in json.load(open(path)):
            for t in person.get("terms", []):
                if t["type"] == "rep" and t["state"] in TERRITORIES:
                    continue
                if held(t.get("start"), t.get("end"), day):
                    counts["S" if t["type"] == "sen" else "H"][party_letter(t.get("caucus") or t.get("party"))] += 1
                    break
    return counts, {}


def governor_party(state, facts, day):
    """The party of whoever was governor (or President) on a day, from the profile's GOVERNORS."""
    P = importlib.import_module(f"states.{state}.profile")
    who = None
    for name, start in P.GOVERNORS:
        if day >= start:
            who = name
    import governors
    if who == governors.in_office(P, day)[0] and who == governors.in_office(P)[0]:
        return governors.facts_governor(facts)[1]
    return PAST_PARTY[state][who]  # a KeyError here: add the governor's party above


def ncsl(year, facts_all):
    """{state: ({chamber: Counter of party letters}, governor's party)} from NCSL's table for a year, and {state:
    {chamber: seats}} that year (partisan chambers only). Its "other" columns
    hold others ("1") and vacancies ("2v", "2, 4v"); a vacancy isn't counted."""
    path = os.path.join(tempfile.gettempdir(), f"ncsl_partisan_{year}.pdf")
    if not os.path.exists(path):
        subprocess.run(["curl", "-sSfL", "-o", path, NCSL[year][1]], check=True)
    text = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    # (The District of Columbia isn't in past years: its Council has no majority to speak of in a state's terms, and
    # NCSL lists it only some years.)
    names = {importlib.import_module(f"states.{st}.profile").STATE_NAME: st for st in facts_all if st not in ("us", "dc")}
    out, seats_of = {}, {}
    for line in text.splitlines():
        name = next((n for n in names if re.match(re.escape(n) + r"\*? ", line)), None)
        if not name:
            continue
        st = names[name]
        facts = facts_all[st]
        lower = next(c for c in facts["seats"] if c != "S")
        gov = re.search(r"\b(Rep|Dem|Ind)\s+(?:Rep|Dem|Divided|N/A)\s*$", line)
        if not gov and not GOV_FIX.get(year, {}).get(st):
            raise ValueError(f"NCSL {year}: no governor's party for {name}: {line}")
        party = GOV_FIX.get(year, {}).get(st) or {"Rep": "R", "Dem": "D", "Ind": "I"}[gov.group(1)]
        if facts.get("nonpartisan"):
            out[st] = ({lower: Counter({"N": facts["seats"][lower]})}, party)
            continue
        # Each chamber's seats that year, from the row's own totals (Wyoming's Legislature grew from 90 to 93 seats in
        # 2023: legislatures.json has today's).
        total, S = (int(x) for x in line[len(name):].lstrip("*").split()[:2])
        H = total - S
        seats_of[st] = {"S": S, lower: H}
        m = re.search(rf"\s{S}\s+(\d+)\s+(\d+)\s+(.*?)\s+{H}\s+(\d+)\s+(\d+)\s*(.*?)\s+(?:Rep|Dem|Divided|Split)\*?\s", line)
        if not m:
            raise ValueError(f"NCSL {year}: can't read {name}: {line}")

        def chamber(d, r, other, seats, c):
            fix = FIX.get(year, {}).get(st, {}).get(c)
            if fix:
                return Counter(fix)
            others = sum(int(x) for x in re.findall(r"\b(\d+)(?!v)\b", other))
            count = Counter({"D": int(d), "R": int(r), "I": others})
            vacant = sum(int(x) for x in re.findall(r"(\d+)[vu]", other))  # (vacancies; 2015's "u", undecided: FIX)
            if sum(count.values()) + vacant != seats:
                raise ValueError(f"NCSL {year}: {name} doesn't add up: {line}")
            return +count
        out[st] = ({"S": chamber(m.group(1), m.group(2), m.group(3), S, "S"), lower: chamber(m.group(4), m.group(5), m.group(6), H, lower)}, party)
    missing = set(names.values()) - set(out)
    if missing:
        raise ValueError(f"NCSL {year}: no row for {sorted(missing)}")
    return out, seats_of


def dots_of(state, facts, counts, gov, year, lower_name):
    """front_page.map_data()'s {dots, title} from seat counts: a majority is more than half the seats, a ring a
    supermajority that can override a veto on its own (not where a simple majority overrides, as in Indiana)."""
    lower = re.sub(r" of Delegates$", "", lower_name)
    dots, words = [], []
    for c, seats in sorted(facts["seats"].items(), key=lambda x: x[0] != "S"):
        name = "Senate" if c == "S" else lower
        if facts.get("nonpartisan"):
            dots.append(["N", False])
            words.append(f"{name}: nonpartisan, one house")
            continue
        parties = sorted(counts.get(c, Counter()).items(), key=lambda x: -x[1])
        top, n = parties[0] if parties else (None, 0)
        coalition = c in COALITION.get(year, {}).get(state, [])
        ruled = CONTROL.get(year, {}).get(state, {}).get(c)
        # A majority of the members seated that day (Pennsylvania's House in March 2024: 102-100 with one seat vacant,
        # Michigan's Senate in April 2025: 19-18 with one); a plurality isn't one. Today's balance.py counts all the
        # seats, where vacancies are fewer.
        filled = sum(v for _, v in parties)
        majority = "C" if coalition else ruled or (top if n > filled / 2 else None)
        need = seats // 2 + 1 if facts["override"] == "majority" else math.ceil(Fraction(facts["override"]) * seats)
        sm = not coalition and bool(top) and majority == top and n >= need and facts["override"] != "majority"
        dots.append([majority or "S", sm])
        tally = "–".join(str(v) for _, v in parties[:2]) if majority != "C" else ""
        if ruled and ruled != top:
            # Run by a party with fewer seats (New York's Senate in 2017): say whose seats the tally counts.
            plural = {"D": "Democrats", "R": "Republicans", "I": "others"}
            tally = f"coalition ({', '.join(f'{v} {plural.get(p, p)}' for p, v in parties[:2])})"
        words.append(f"{name}: {WORD.get(majority, 'split') if majority else 'split'}{' ' + tally if tally else ''}"
                     + (" (supermajority)" if sm else "") + (f" ({seats - filled} seats vacant)" if ruled and seats > filled else ""))
    dots.append([gov, False])
    exe = facts.get("executive", "Governor")
    words.append(f"{exe}: {ADJ.get(gov, 'independent' if gov == 'I' else gov)}")  # (Alaska's Bill Walker, 2014-18)
    if exe != "Governor":
        words.insert(0, words.pop())  # Congress's names the President first, as front_page.map_data()
    return {"dots": dots, "title": "; ".join(words)}


def ballotpedia():
    """{state: {"G"|"S"|"H": {year: letter}}} from Ballotpedia's trifectas page (downloaded once to the temp folder,
    with a plain client name; its robots.txt allows the page, at a crawl delay of 2 seconds)."""
    import html as H
    path = os.path.join(tempfile.gettempdir(), "ballotpedia_trifectas.html")
    if not os.path.exists(path):
        subprocess.run(["curl", "-sSfL", "-A", AGENT, "-o", path, BALLOTPEDIA], check=True)
    text = open(path, encoding="utf-8").read()
    names = {importlib.import_module(f"states.{st}.profile").STATE_NAME: st for st in table() if st not in ("us", "dc")}
    cells = lambda row: [re.sub(r"\[\d+\]", "", H.unescape(re.sub(r"<[^>]+>", "", c))).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)]
    out = {}
    for m in re.finditer(r"<table.*?</table>", text, re.S):
        rows = [cells(r) for r in re.findall(r"<tr.*?</tr>", m.group(0), re.S)]
        if not rows or rows[0][:2] != ["Year", "92"]:
            continue
        heads = re.findall(r'<span class="mw-headline" id="([^"]+)"', text[:m.start()])
        st = names.get(heads[-1].replace("_", " ")) if heads else None
        if st:
            out[st] = {("G" if r[0] == "Governor" else "S" if r[0] == "Senate" else "H"): dict(zip(rows[0][1:], r[1:])) for r in rows[1:]}
    return out


def compare(out, facts_all):
    """Print where Ballotpedia's governor or chamber control differs from what's written here, and count agreements."""
    bp, same, diff = ballotpedia(), 0, 0
    for y, states in out.items():
        for st, d in states.items():
            if st.startswith("_") or st not in bp or facts_all[st].get("nonpartisan"):
                continue
            lower = next(c for c in facts_all[st]["seats"] if c != "S")
            for i, (c, key) in enumerate((("S", "S"), (lower, "H"), ("G", "G"))):
                mine, theirs = d["dots"][i][0], bp[st][key].get(y[2:], "?")
                if mine == theirs or mine == "C" and theirs in ("S", "D", "R"):
                    same += 1
                    if mine == "C":
                        print(f"{y} {st} {c}: coalition here, {theirs} in Ballotpedia's table")
                else:
                    diff += 1
                    print(f"{y} {st} {c}: {mine} here, {theirs} in Ballotpedia's table ({d['title']})")
    print(f"Ballotpedia: {same} agree, {diff} differ")


def main():
    args = sys.argv[1:]
    root = args[args.index("--check") + 1] if "--check" in args else None
    facts_all = table()
    out, checks = {}, []
    for year in YEARS:
        day = NCSL[year][0]
        out[str(year)] = {"_asOf": day, "_source": NCSL[year][1]}
        table_, seats_of = ncsl(year, facts_all)
        for state, facts in sorted(facts_all.items()):
            if state == "dc":
                continue
            P = importlib.import_module(f"states.{state}.profile")
            if state in seats_of:
                facts = {**facts, "seats": seats_of[state]}
            if state == "us":
                counts = congress_counts(day)[0]
            else:
                counts, ncsl_gov = table_[state]
                if root and not facts.get("nonpartisan"):
                    archive = state_counts(root, state, facts["seats"], day)[0]
                    for c in facts["seats"]:
                        a, b = +archive.get(c, Counter()), +counts.get(c, Counter())
                        if a != b:
                            checks.append((sum(((a - b) + (b - a)).values()), year, state, c, dict(a), dict(b)))
            # (Before 2023 the profiles' GOVERNORS don't reach back: NCSL's column, the President from the profile.)
            gov = governor_party(state, facts, day) if year >= 2023 or state == "us" else ncsl_gov
            if state != "us" and gov != ncsl_gov:
                print(f"{year} {state}: governor {gov} here, {ncsl_gov} in NCSL's table")
            out[str(year)][state] = dots_of(state, facts, counts, gov, year, getattr(P, "LOWER_NAME", "Assembly"))
    for diff, year, state, c, a, b in sorted(checks, reverse=True):
        print(f"{year} {state} {c}: Open States {a}, NCSL {b}")
    if root:
        print(f"{len(checks)} chambers differ between the Open States archive and NCSL")
    if "--ballotpedia" in args:
        compare(out, facts_all)
    path = os.path.join(HERE, "states", "party_history.json")
    with open(path, "w") as f:
        f.write("{\n" + ",\n".join(f' "{y}": {{\n' + ",\n".join(f'  "{s}": {json.dumps(d, ensure_ascii=False)}' for s, d in v.items()) + "\n }"
                                  for y, v in out.items()) + "\n}\n")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()

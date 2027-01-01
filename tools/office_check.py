#!/usr/bin/env python3
"""Who's in office, against an outside list (2026-12-11, the owner: "is there a scheduled periodic sweep?"). Weekly
(.github/workflows/office-check.yml). A legislature's own member list can lag a death, a resignation or a new Speaker by
weeks; Wikipedia's articles usually say so within a day. Three comparisons, each with the site as it's published:
  1. Members: each state's members (the site's search/people.json) who aren't in the members' table of their house's
     article. A house with over a tenth missing is changing over (an election) and gets one line.
  2. Leaders: each profile's LEADERS in their house's article's box.
  3. Governors (and DC's mayor, the President): states/legislatures.json's, in their lists.
A difference is for a person to check against an official source, never changed by this; then fix it, or put it in
states/office_known.json ({"ny|S|Jane Doe": "2026-12-11: in office, per nysenate.gov"}) so it isn't said again. Anything
not in that file fails the run, so GitHub emails the owner.

Article pages (/wiki/) only, one every 1.2 seconds, about 110: Wikipedia's robots.txt bars /api/ and /w/.

Usage: tools/office_check.py [st ...]   OFFICE_CACHE=DIR keeps the pages; OFFICE_SITE another site."""
import html, importlib, json, os, re, sys, tempfile, unicodedata, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import balance, governors
from elected_members import clean, cl, page

SITE = os.environ.get("OFFICE_SITE", "https://statebilltracker.org")
KNOWN = os.path.join(HERE, "..", "states", "office_known.json")
CACHE = os.environ.get("OFFICE_CACHE") or tempfile.mkdtemp()
SENATE = {"wa": "Washington State Senate", "ny": "New York State Senate", "ne": ""}
ONE = {"ne": ["Nebraska Legislature"], "dc": ["Council of the District of Columbia"]}


def fold(s):
    return re.sub(r"[^a-z ]", "", unicodedata.normalize("NFKD", html.unescape(s)).encode("ascii", "ignore").decode().lower().replace("-", " "))


def last(name):
    w = [x for x in fold(re.sub(r",.*$", "", name)).split() if x not in ("jr", "sr", "ii", "iii", "iv")]
    return w[-1] if w else ""


def titles(st, name, house, lower):
    if st == "us":
        return ["List of current United States senators" if house == "S" else "List of current United States representatives"]
    if st in ONE:
        return ONE[st]
    if house == "S":
        return [f"{name} State Senate", f"{name} Senate"]
    return [f"{name} {w}" for w in dict.fromkeys([f"State {lower}" if lower == "Assembly" else lower if lower != "House" else "House of Representatives", "House of Representatives", "House of Delegates", "General Assembly", "State Assembly"])]


def words(s):
    return set(fold(cl(s)).split())


def members_table(art, names):
    """(The words of the article's table with the most of the names, how many names it has.)"""
    best, n = set(), 0
    # (Innermost tables: a layout table holding the whole article would match every name, those who left too.)
    for t in re.findall(r"<table\b(?:(?!<table\b).)*?</table>", art, re.S):
        w = words(t)
        k = sum(x in w for x in names)
        if k > n:
            best, n = w, k
    return best, n


def run(states):
    people = json.loads(urllib.request.urlopen(urllib.request.Request(SITE + "/search/people.json", headers={"User-Agent": "statebilltracker.org"}), timeout=60).read())["p"]
    facts = balance.table()
    known = json.load(open(KNOWN, encoding="utf-8")) if os.path.exists(KNOWN) else {}
    found, unread = [], []
    gov = words(clean(page(["List of current United States governors"], CACHE)))
    for st in states:
        P = importlib.import_module(f"states.{st}.profile")
        governors.apply_leaders(P)
        name = getattr(P, "STATE_NAME", "")
        lower = getattr(P, "LOWER_NAME", "Assembly")
        mine = [x for x in people if x[0] == st and "-elect " not in x[2] and x[1] not in ("governor", "president")]
        for h, seats in facts[st]["seats"].items():
            art = clean(page(titles(st, name, h, lower), CACHE))
            chamber = {"S": "Senate", "L": "Legislature", "B": "Council"}.get(h) or re.sub(r" of Delegates$", "", lower)
            # (The site's line: "Democratic · Senate District 5", "Democratic · House, Nevada's 2nd".)
            here = [re.sub(r"^\S+ ", "", x[2]) for x in mine if h in ("L", "B") or re.search(rf"(^|· ){re.escape(chamber)}\b", x[3])]
            # (The leader first: a house changing over, or whose table can't be read, was skipped with its leader, just when
            # leaders change; 2027-01-01.)
            lead = (getattr(P, "LEADERS", None) or {}).get(h)
            box_art = art
            if st == "us":
                box_art = clean(page(["United States Senate" if h == "S" else "United States House of Representatives"], CACHE))
            box = words("".join(re.findall(r'<table[^>]*class="[^"]*infobox.*?</table>', box_art, re.S)[:1]))
            # (Not Chicago's, Milwaukee's or Seattle's: their articles' boxes don't name a council president.)
            if lead and box and st not in ("chi", "mke", "sea") and last(lead[0]) not in box:
                found.append((f"{st}|leader|{lead[0]}", f"{name or st}: {lead[0]}, {lead[1]}, isn't in the {chamber} article's box"))
            w, n = members_table(art, [last(x) for x in here])
            if not art or not here or n < len(here) * 0.6:
                unread.append(f"{st} {h}: {'no article' if not art else f'{n} of {len(here)} names found'}")
                continue
            # (A compound name, "Katrina Jackson-Andrews", may be there by its first half.)
            gone = [x for x in here if last(x) not in w and not ("-" in x and fold(x.split("-")[0]).split()[-1] in w)]
            if len(gone) > max(3, len(here) * 0.08):
                unread.append(f"{st} {h}: changing over ({len(gone)} of {len(here)} not in the article's table)")
            else:
                found += [(f"{st}|{h}|{x}", f"{name or st}, {chamber}: {x} isn't in the members' table on Wikipedia") for x in gone]
        g = governors.facts_governor(facts[st])
        if st == "dc":
            w = words(clean(page(["Mayor of the District of Columbia"], CACHE)))
        elif facts[st].get("executive") == "Mayor":
            # (A city's mayor in its own article, not the governors' list: 2026-12-28, Chicago's, Milwaukee's and Seattle's
            # mayors failed the run as New York City's had.)
            w = words(clean(page([f"Mayor of {name}"], CACHE)))
        elif st == "us":
            w = words(clean(page(["President of the United States"], CACHE)))
        else:
            w = gov
        if g and g[0] and last(g[0]) not in w:
            found.append((f"{st}|governor|{g[0]}", f"{name or st}: {g[0]}, {facts[st].get('executive', 'Governor')}, isn't in the list"))
    new = [m for k, m in found if k not in known]
    print(f"{len(found)} differences, {len(found) - len(new)} already checked\n" + "\n".join("CHECK  " + m for m in new))
    print(f"\nNot compared ({len(unread)}):\n" + "\n".join("  " + u for u in unread))
    over = [k for k in known if k not in {f[0] for f in found} and k.count("|") == 2]  # (four parts: floor_leaders.py's)
    if over and len(states) > 10:
        print("\nNo longer differ (take out of states/office_known.json): " + "; ".join(over))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("## Who's in office\n" + ("\n".join("- " + m for m in new) or "No new differences.") + "\n\nNot compared: " + "; ".join(unread) + "\n")
    # (Wikipedia out of reach, or its pages rebuilt: said, not passed off as fine.)
    return 1 if new or len(unread) > len(states) * 0.6 else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:] or sorted(balance.table())))

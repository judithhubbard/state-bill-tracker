"""Sponsors' parties for the older years' light records (data/<st>/light_<session>.json.gz, states/LIGHT.md), from the
Open States people archive (https://github.com/openstates/people; the owner's approval, 2026-12-21). Adds to each file's
"parties" header ([house, name as the file writes it, "D"/"R"]) the sponsors it doesn't have yet; entries already there
are kept as they are.

A sponsor is matched among the members whose role in that chamber overlaps the session (from January 15 of its first
year to its last bill's introduction): by full name (the archive's name, given and family name, or one of its other
names), else by last name, narrowed by the first name or initial the file gives (nicknames allowed: "Bob" for Robert)
and by district when the record has one; not found there, in the other house (bills naming the other house's sponsor),
then anyone in the state's archive by that name in any year. Still two people or more: their party if they all share one,
else none. A party that changed during the session, or one that isn't Democratic or Republican, gives none; so do the
party changers in SWITCHED and a name another year's file gives the other party.

Usage: python3 tools/light_parties.py PEOPLE_DIR [states...] [--dry]
  PEOPLE_DIR: a copy of openstates/people (git clone --depth 1 https://github.com/openstates/people), kept out of the
  repo. Past sessions don't change, so this needs running again only when a light file is written anew."""
import glob, gzip, json, os, re, sys, unicodedata
from collections import Counter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from fetch_party_history import parse, unquote  # noqa: E402

SKIP = {"ne", "dc", "us"}   # nonpartisan; a council (one house); Congress (its own source)
# Members who changed parties whose archive file gives only the party they're in now, no dates, so earlier years would
# get the wrong one: left out. Found by comparing the archive with the converters' own parties (the light files' headers,
# 2026-12-21: 35 disagreements in about 25,000 names, all of them these) and by checking known party changers' files.
SWITCHED = {"ar": ["mcelroy mark"], "ca": ["maienschein brian"], "co": ["priola kevin"], "fl": ["valdes susan"],
            "ks": ["clayton stephanie", "sykes dinah"], "ky": ["webb robin", "gooch jim"],
            "la": ["thompson francis", "lacombe jeremy"], "md": ["simonaire meagan"], "nc": ["cotham tricia"],
            "nh": ["richardson herbert", "mackay mariellen"], "nm": ["ramos gabriel"], "sd": ["pourier peri"],
            "tx": ["guillen ryan", "thierry shawn", "pena gilbert"],
            "wv": ["eldridge jeff", "phillips rupert", "jeffries glenn", "hall daniel", "barrett jason"]}
SUFFIX = {"jr", "sr", "ii", "iii", "iv", "md", "phd", "esq"}
NICK = {"bob": "robert", "bobby": "robert", "rob": "robert", "robbie": "robert", "bert": "robert", "bill": "william",
        "billy": "william", "will": "william", "willie": "william", "jim": "james", "jimmy": "james", "jamie": "james",
        "mike": "michael", "mick": "michael", "dick": "richard", "rick": "richard", "ricky": "richard", "rich": "richard",
        "tom": "thomas", "tommy": "thomas", "joe": "joseph", "joey": "joseph", "dave": "david", "chuck": "charles",
        "charlie": "charles", "ted": "edward", "ed": "edward", "eddie": "edward", "ned": "edward", "tony": "anthony",
        "jerry": "gerald", "larry": "lawrence", "steve": "steven", "stephen": "steven", "andy": "andrew", "drew": "andrew",
        "jack": "john", "johnny": "john", "hank": "henry", "liz": "elizabeth", "beth": "elizabeth", "betsy": "elizabeth",
        "betty": "elizabeth", "kathy": "katherine", "kathleen": "katherine", "catherine": "katherine", "kate": "katherine",
        "katie": "katherine", "cathy": "katherine", "sue": "susan", "suzanne": "susan", "peggy": "margaret",
        "maggie": "margaret", "becky": "rebecca", "gene": "eugene", "jon": "jonathan", "pat": "patrick", "patty": "patricia",
        "trish": "patricia", "chris": "christopher", "matt": "matthew", "greg": "gregory", "jeff": "jeffrey",
        "geoff": "jeffrey", "ken": "kenneth", "kenny": "kenneth", "sam": "samuel", "tim": "timothy", "nick": "nicholas",
        "phil": "philip", "phillip": "philip", "doug": "douglas", "ben": "benjamin", "ron": "ronald", "ronnie": "ronald",
        "don": "donald", "donnie": "donald", "dan": "daniel", "danny": "daniel", "fred": "frederick", "al": "albert",
        "alan": "allen", "allan": "allen", "ray": "raymond", "walt": "walter", "wes": "wesley", "vince": "vincent",
        "frank": "francis", "fran": "francis", "jerome": "gerald", "abby": "abigail", "deb": "deborah", "debbie": "deborah",
        "debby": "deborah", "barb": "barbara", "jen": "jennifer", "jenny": "jennifer", "cindy": "cynthia",
        "sandy": "sandra", "terry": "terrence", "toby": "tobias", "zach": "zachary", "zack": "zachary", "nate": "nathan",
        "josh": "joshua", "alex": "alexander", "manny": "manuel", "lou": "louis", "stan": "stanley", "russ": "russell",
        "randy": "randall", "rusty": "russell", "les": "leslie", "marty": "martin", "mel": "melvin", "herb": "herbert",
        "gerry": "gerald", "kim": "kimberly", "val": "valerie", "vicki": "victoria", "vickie": "victoria"}


def norm(s):
    """Lower case, no accents, apostrophes or periods; hyphens as spaces."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[’'`]", "", s).replace(".", " ")   # ("D.E. Davis": two initials)
    return " ".join(re.sub(r"[^a-z ]", " ", s).split())


def words(s):
    return [w for w in norm(s).split() if w not in SUFFIX]


def same_first(a, b):
    """Whether two first names (or an initial) can be the same person's."""
    if not a or not b:
        return False
    if len(a) == 1 or len(b) == 1:
        return a[0] == b[0]
    if a == b or NICK.get(a, a) == NICK.get(b, b):
        return True
    return min(len(a), len(b)) >= 3 and (a.startswith(b) or b.startswith(a))


def person(path):
    text = open(path, encoding="utf-8").read()
    p = parse(text)
    p["given"] = next((unquote(m) for m in re.findall(r"^given_name:\s*(.*)$", text, re.M)), "")
    others, sect = [], None
    for line in text.splitlines():
        m = re.match(r"^(\w+):", line)
        if m:
            sect = m.group(1)
        elif sect == "other_names":
            m = re.match(r"^- name:\s*(.*)$", line)
            if m:
                others.append(unquote(m.group(1)))
    p["others"] = others
    return p


def code_of(name):
    return "D" if "Democrat" in name else "R" if "Republican" in name else "X"


def members(root, st):
    """[(chamber "upper"/"lower", start, end, district, person)] for every role in the archive."""
    out = []
    for path in sorted(glob.glob(os.path.join(root, "data", st, "*", "*.yml"))):
        if path.split(os.sep)[-2] not in ("legislature", "retired", "executive"):   # (a governor who served before)
            continue
        p = person(path)
        for r in p["roles"]:
            if r.get("type") in ("upper", "lower"):
                out.append((r["type"], r.get("start_date", ""), r.get("end_date", ""), r.get("district", ""), p))
    return out


def party_in(p, start, end):
    """The person's party between two dates ("YYYY-MM-DD"), "D"/"R", or None (another party, or a change)."""
    spans, prev_end = [], None
    for x in p["party"]:   # (an undated entry after one that ends starts there: Mick Bates, a Democrat until 2022-12-01)
        x = dict(x)
        if not x.get("start_date") and prev_end:
            x["start_date"] = prev_end
        prev_end = x.get("end_date")
        spans.append(x)
    over = {code_of(x.get("name", "")) for x in spans
            if (not x.get("end_date") or x["end_date"] >= start) and (not x.get("start_date") or x["start_date"] <= end)}
    if not over and len(p["party"]) == 1:
        over = {code_of(p["party"][0].get("name", ""))}
    return over.pop() if len(over) == 1 and over <= {"D", "R"} else None




NOT_MEMBER = re.compile(r"committee|commission|council|delegation|senators\b|caucus|governor|department|\boffice\b|"
                        r"request|joint|select|interim|^\W*(speaker|president|representative|senator)\W*$", re.I)


def clean(sponsor):
    """The sponsor as words, and an initial written apart ("Williams (J)"); None for a committee or the like."""
    s = re.sub(r'"[^"]*"|“[^”]*”', " ", sponsor)
    initial = re.search(r"\(([A-Za-z])\.?\)", s)
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"-?\s*resigned\b.*", " ", s, flags=re.I)
    if NOT_MEMBER.search(s):
        return None, None
    s = re.split(r"\s+and\s+|\s*&\s*|;", s)[0]   # ("Mosby and Acevero": Maryland's first sponsor)
    s = re.sub(r"^\s*(mr|mrs|ms|dr|rep|sen|representative|senator|del|delegate|assemblymember|assemblyman|"
               r"assemblywoman)\b\.?", " ", s, flags=re.I)
    if "," in s:   # "Last, First" ("Hines, Sr.": the suffix is dropped by words())
        head, _, tail = s.partition(",")
        if len(words(head)) == 1 and 1 <= len(words(tail)) <= 3:
            s = f"{tail} {head}"
        else:
            s = f"{head} {tail}"
    w = words(s)
    return (w or None), (initial.group(1).lower() if initial else None)


def entries(people, start=None, end=None, switched=()):
    """Each person once, with the names they go by and their party in the years given (all years without)."""
    out, seen = [], {}
    for role_start, role_end, district, p in people:
        lo, hi = (max(start, role_start or start), min(end, role_end or end)) if start else ("", "9999")
        fam = words(p.get("last") or (p.get("name") or "").split()[-1])
        party = party_in(p, lo, hi)
        if id(p) in seen:   # (two roles in the years: one party only if both say so)
            e = seen[id(p)]
            e["party"] = e["party"] if e["party"] == party else None
            e["districts"].add(str(district))
            continue
        names = {" ".join(words(p.get("name"))), " ".join(words(f"{p['given']} {p.get('last', '')}"))} | \
                {" ".join(words(o)) for o in p["others"]}
        firsts = {w for n in [p.get("name", ""), p["given"]] + p["others"] for w in words(n) if w not in fam}
        seen[id(p)] = e = {"id": id(p), "fam": fam, "names": names - {""}, "firsts": firsts, "districts": {str(district)},
                           "party": party, "who": p.get("name")}
        if fam and any(x.split()[0] == fam[-1] and x.split()[1] in firsts for x in switched):
            e["party"] = "changed"
        out.append(e)
    return out


def find(people, w, initial, district):
    """("D"/"R"/None, how) for the sponsor's words among these people."""
    def pick(cands, how):
        if any(c["party"] == "changed" for c in cands):
            return None, "changed party"
        if len(cands) == 1:
            return cands[0]["party"], how
        parties = {c["party"] for c in cands}
        if len(parties) == 1 and None not in parties:
            return parties.pop(), how + ", shared party"
        return None, "ambiguous"

    full = " ".join(w)
    hit = [c for c in people if full in c["names"]]
    if hit:   # (an other name may be the last name alone: "O'Neill", Marion Rarick's before)
        return pick(hit, "full name")
    cands = [c for c in people if c["fam"] and len(w) >= len(c["fam"]) and w[-len(c["fam"]):] == c["fam"]]
    if not cands:   # (a hyphenated or two-word family name written in part)
        cands = [c for c in people if w[-1] in c["fam"]]
    if not cands:
        return None, "no member"
    longest = max(len(c["fam"]) for c in cands)   # ("Valentino-Smith", not every Smith)
    cands = [c for c in cands if len(c["fam"]) == longest]
    firsts = [x for x in w if x not in set(cands[0]["fam"])] + ([initial] if initial else [])
    if firsts:
        cands = [c for c in cands if any(same_first(a, b) for a in firsts for b in c["firsts"])]
        if not cands:
            return None, "first name differs"
    if len(cands) > 1 and district:
        cands = [c for c in cands if str(district) in c["districts"]] or cands
    return pick(cands, "last and first name" if firsts else "last name")


def run(root, st, dry=False, log=None):
    files = sorted(f for f in glob.glob(os.path.join(HERE, "data", st, "light_*.json.gz"))
                   if re.search(r"light_\d+\.json\.gz$", f))
    roles = members(root, st)
    sw = SWITCHED.get(st, ())
    ever = entries([(s, e, d, p) for c, s, e, d, p in roles], switched=sw)
    total = Counter()
    # Parties the files already give a name in any year (the converters' own, from the legislature): the archive gives
    # some who changed parties only their latest (Ryan Guillen, a Texas Democrat until 2022, as a Republican), so a
    # name another year's file gives the other party is left out.
    before = {}
    for path in files:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for h, n, p in json.load(f).get("parties") or []:
                if p in ("D", "R"):
                    before.setdefault(n, set()).add(p)
    for path in files:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            body = json.load(f)
        session = int(re.search(r"light_(\d+)", path).group(1))
        firsts = [b.get("first") or "" for b in body["bills"] if (b.get("first") or "")[:4].isdigit()]
        end = min(max(firsts) if firsts else f"{session + 1}-12-31", f"{session + 2}-12-31")
        start = f"{session}-01-15"
        pools = {ch: entries([(s, e, d, p) for c, s, e, d, p in roles
                              if c == ch and (not s or s <= end) and (not e or e >= start)], start, end, sw)
                 for ch in ("upper", "lower")}
        have = {(h, n) for h, n, _ in body.get("parties") or []}
        added, seen = [], set()
        for b in body["bills"]:
            for v in b.get("vers") or []:
                name, house = v.get("sponsor"), (v.get("p") or " ")[0]
                if not name or (house, name) in have or (house, name) in seen:
                    continue
                seen.add((house, name))
                w, initial = clean(name)
                if not w:
                    party, how = None, "not a member"
                else:
                    own = "upper" if house == "S" else "lower"
                    party, how = find(pools[own], w, initial, v.get("district") or "")
                    if how in ("no member", "first name differs"):   # (a member of the other house named on the bill)
                        p2, h2 = find(pools["lower" if own == "upper" else "upper"], w, initial, "")
                        if h2 not in ("no member", "first name differs"):
                            party, how = p2, h2 + " (other house)"
                    if how in ("no member", "first name differs"):
                        # (the archive's dates for the role wrong or missing: the one member of the state ever by
                        # that name, a single party all along)
                        p3, h3 = find(ever, w, initial, "")
                        if h3 in ("full name", "last and first name") or (h3 == "last name" and len(w) == 1):
                            party, how = p3, h3 + " (any year)"
                if party and before.get(name, {party}) != {party}:
                    party, how = None, "another year's file differs"
                total[how] += 1
                if log is not None:
                    log.append((st, session, house, name, party, how))
                if party:
                    added.append([house, name, party])
        if added and not dry:
            body["parties"] = sorted((body.get("parties") or []) + added, key=lambda x: [str(y or "") for y in x])
            size = os.path.getsize(path)
            tmp = path + ".tmp"
            with gzip.open(tmp, "wt", encoding="utf-8") as f:
                json.dump(body, f, ensure_ascii=False, separators=(",", ":"), default=list)
            with gzip.open(tmp, "rt", encoding="utf-8") as f:
                back = json.load(f)
            assert len(back["bills"]) == len(body["bills"]) and os.path.getsize(tmp) > size * 0.95, path
            os.replace(tmp, path)
        print(f"{st} {session}: {len(added)} names given a party ({start} to {end})")
    return total


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    root = args[0]
    states = args[1:] or sorted({p.split(os.sep)[-2] for p in glob.glob(os.path.join(HERE, "data", "*", "light_*.json.gz"))})
    log = [] if "--log" in sys.argv else None
    for st in states:
        if st in SKIP:
            continue
        t = run(root, st, "--dry" in sys.argv, log)
        print(f"  {st}: " + ", ".join(f"{k} {n}" for k, n in t.most_common()))
    if log is not None:
        json.dump(log, open("light_parties_log.json", "w"), ensure_ascii=False)


if __name__ == "__main__":
    main()

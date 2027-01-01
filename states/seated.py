"""The members sitting today, when a newly elected legislature takes office before its first bills (November-December
2026: balance.py's TAKE_OFFICE_EARLY) and the usual member source still lists the outgoing members (Open States,
LegiScan, a legislature's API that hasn't switched). A state's contacts.py gathers who holds each seat from an official
source (the chamber's own member list, else the certified election results with the holdover seats) and writes it as
the next session's contacts file (contacts_2027.json), which build_data.py's seated() makes the members in office.

merge() carries over what the last contacts file knew about each returning member (their name as the bills spell it,
key, id, email, phones, office, page), so their sponsorships and votes still tie to them; new members get what the
official source gives (often only a name, a district and a party). write() saves the file in the shape build_data.py
reads.
"""
import json, os, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from fetch_contacts import name_key

PARTY = {"D": "Democratic", "DEM": "Democratic", "Democrat": "Democratic", "Democratic": "Democratic",
         "R": "Republican", "REP": "Republican", "Republican": "Republican",
         "I": "Independent", "IND": "Independent", "Independent": "Independent", "Unenrolled": "Independent",
         "G": "Green", "GRN": "Green", "Green": "Green", "L": "Libertarian", "Libertarian": "Libertarian"}
CARRY = ("email", "phone", "phones", "office", "url", "image", "form")
SHARED = re.compile(r"switchboard|message|main line|caucus|toll.?free", re.I)  # (tools/contacts_audit.py's shared lines)


def agreed(*emails):
    """An email address that two independent copies (Open States', LegiScan's) give alike, else None. The rule (the owner,
    2026-12-30): an address shown is the legislature's own, or two sources agree on it; otherwise the member's contact
    form or official page. An address that bounces tells someone their message didn't get through: Open States had
    Ohio's senators' unconfirmed, Indiana's h58 for district 57, and Pennsylvania House Democrats' that their caucus's own
    pages give differently (pharkins@pahouse.net, the page RepHarkins@pahouse.net)."""
    seen = set()
    for e in emails:
        e = (e or "").strip()
        if e and e.lower() in seen:
            return e
        if e:
            seen.add(e.lower())
    return None


def legiscan_emails(L, folders, last):
    """{(seat, last name): address} from LegiScan's people in `folders` (oldest first: the newest copy wins), its
    "bio.social.email", for agreed()'s second copy. A new General Assembly's LegiScan people come with its first bills,
    before most members have a full record (Tennessee's 115th, December 2026: 22 of 132), so a returning member in the
    same seat is matched in an earlier session's. L is states.legiscan_convert; last(name) the state's last-name key."""
    out = {}
    for folder in folders:
        for p in (L.people(folder) if folder else {}).values():
            h, d = L.person_house(p), L.district_of(p)
            e = (((p.get("bio") or {}).get("social") or {}).get("email") or "").strip()
            if h and d and e:
                out[(f"{h}:{d}", last(p.get("name") or ""))] = e
    return out


def last_word(name):
    words = [w for w in name_key(name).replace("-", " ").split() if w]
    return words[-1] if words else ""


def surnames(name):
    """Every word of a name after the first ("Talbot Ross", "Wargin Grimaldo"), for a surname written two ways."""
    n = re.sub(r"[^a-z\s-]", "", name.lower()).replace("-", " ").split()
    return set(w for w in n[1:] if w not in ("jr", "sr", "ii", "iii", "iv") and len(w) > 1)


def same_person(a, b):
    """Whether two spellings of a name in the same seat are one member: the same key, or the same last name ("Will
    Tuell" and "William Tuell", "Timmy Guerrette" and "Timothy Guerrette", "H. Landry" and "Lynn Landry"), or a shared
    surname when one has two ("Sam Wargin Grimaldo" and "Sam Wargin-Grimaldo")."""
    if name_key(a) == name_key(b):
        return True
    if last_word(a) and last_word(a) == last_word(b):
        return True
    sa, sb = surnames(a), surnames(b)
    return bool(sa & sb) and name_key(a).split()[:1] == name_key(b).split()[:1]


# Given names that are one name ("Bill" and "William"); a shorter form that begins the longer ("Tom", "Tommy", "Thomas";
# "Chris", "Christopher") needs no entry.
NICKNAMES = [
    "william bill billy will willie liam", "robert bob bobby rob robbie bert", "richard rick rich dick richie ricky",
    "james jim jimmy jamie", "john jack johnny jon", "jonathan jon", "michael mike mick mickey", "thomas tom tommy",
    "timothy tim timmy", "christopher chris kit", "rebecca becky becca", "elizabeth liz beth betsy libby eliza",
    "margaret maggie peggy meg", "katherine catherine kathryn kathy kate katie cathy", "joseph joe joey",
    "charles charlie chuck chaz chas", "edward ed eddie ted ned", "anthony tony", "andres andy", "justin jutt", "angelica angie", "martha marti", "dagmara dee", "arthur doc", "leonidas lou", "daniel dan danny", "david dave",
    "stephen steven steve", "samuel sam", "benjamin ben", "andrew andy drew", "matthew matt mat mathew",
    "nicholas nick", "patrick pat", "patricia pat patty pattie trish", "gregory greg", "jeffrey jeff geoffrey",
    "kenneth ken kenny", "ronald ron ronnie", "donald don donnie", "gerald jerry gerry", "lawrence larry",
    "leonard len lenny", "alexander alex al sandy", "alexandra alex sandra sandy", "jennifer jen jenny",
    "susan sue susie", "deborah debbie deb debra", "frederick fred freddie", "raymond ray", "douglas doug",
    "philip phillip phil", "vincent vince vinnie", "zachary zack zach", "nathaniel nathan nate", "abraham abe",
    "albert al", "bernard bernie", "harold hal harry", "henry hank harry", "eugene gene", "terrence terence terry", "cynthia cindy",
    "judith judy", "kimberly kim", "pamela pam", "victoria vicki vicky tori", "virginia ginny", "jacob jake",
    "gabriel gabe", "theodore ted teddy", "walter walt", "wallace wally", "randall randy", "rodney rod",
    "frances fran", "francis frank", "franklin frank", "louis lou", "kristen kristin kris", "angela angie",
    "christine christina chris tina", "jessica jess jessie", "barbara barb", "carolyn carol", "mitchell mitch",
    "anne ann annie", "arthur art artie", "julia julie", "suzanne susan sue suzy", "ivan van", # (Alabama House 42: Ivan Smith, "Van Smith" on the 2026 ballot)
]
_NICK = {}
for _group in NICKNAMES:
    for _w in _group.split():
        _NICK.setdefault(_w, set()).update(_group.split())


def given_names(name):
    """A name's given names, lowercased: every word before the surname, and a nickname in quotes or parentheses
    ('Carl "Bill" Roop' -> {"carl", "bill"}; 'Sabi "Doc" Kumar' -> {"sabi", "doc"}; "J. Adam Lowe" -> {"j", "adam"})."""
    import unicodedata
    n = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode().lower()
    n = re.sub(r"^(mr|mrs|ms|dr|rev|sen|rep|del)\.?\s+", "", n)
    quoted = re.findall(r"[\"“”(]([a-z][a-z .'-]*)[\"“”)]", n)
    words = [w for w in re.sub(r"[^a-z\s-]", " ", n).split() if w not in ("jr", "sr", "ii", "iii", "iv")]
    out = set(words[:-1]) if len(words) > 1 else set()
    for q in quoted:
        out.update(re.sub(r"[^a-z\s]", " ", q).split())
    return out


def same_given(a, b):
    """Whether two given names can be one person's: the same, a first initial ("J." and "James"), one the start of the
    other ("Tom", "Tommy"), or nicknames (NICKNAMES: "Bill" and "William"). A name given only as initials ("H. Landry")
    agrees with any given name."""
    ga, gb = given_names(a), given_names(b)
    if not ga or not gb:
        return True
    def one(x, y):
        if x == y or y in _NICK.get(x, ()):
            return True
        if len(x) == 1 or len(y) == 1:
            return x[0] == y[0]
        short, long_ = sorted((x, y), key=len)
        return len(short) >= 2 and long_.startswith(short)
    if all(len(x) == 1 for x in ga) or all(len(y) == 1 for y in gb):
        return True  # ("H. Landry" and "Lynn Landry": the initial can stand for a first name the other leaves out)
    return any(one(x, y) for x in ga for y in gb)


def same_member(a, b, emails=None):
    """Whether the member a seat had and the one a source names for it are one person: same_person() and given names
    that agree (same_given()), or the same last name and the same email address (`emails`: the last file's and the
    source's, when both have one: Maine's "Walter Runte" is gerry.runte@, Hawaii's "Herbert M. Richards III" the
    senrichards@ of "Tim Richards"). A newcomer who shares the outgoing member's last name (New Hampshire's Cheshire 8
    in 2026: Christine Parshall after Lucius Parshall; Hillsborough 1's Tom and Tim Mannion) is someone else."""
    if name_key(a) == name_key(b):
        return True
    if not same_person(a, b):
        return False
    x, y = ((e or "").strip().lower() for e in (emails or (None, None)))
    return same_given(a, b) or bool(x and x == y)


def own_time(folder, session, years=2):
    """Whether a session has a member list of its own (contacts_<session>.json) written while it ran, so its votes and
    sponsors can be tied to its members' seats after the year turns. Six states tied only the calendar's session: on
    January 1, 2027 every 2025-26 vote became a bare name, though those bills were still the main page's. (A list written
    later names later members: legiscan_convert.of_its_time().)"""
    from states.legiscan_convert import of_its_time
    try:
        c = json.load(open(os.path.join(folder, f"contacts_{int(session)}.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return bool(c.get("people")) and of_its_time(c, int(session), years)


def nearest_contacts(folder, session):
    """The member list for a session with none of its own: the first later one, else the last earlier ("" without any).
    Six states took the newest, so once 2027's list came in, 2025's sponsors who had left lost their party and seat (2027-01-01)."""
    import glob
    by = {int(re.search(r"(\d{4})\.json$", f).group(1)): f for f in glob.glob(os.path.join(folder, "contacts_*.json"))
          if re.search(r"contacts_\d{4}\.json$", f)}
    later = [y for y in by if y >= int(session)]
    return by[min(later)] if later else by[max(by)] if by else ""


def fill_elected(state, people, session, seats=True, line=None):
    """A new session's official list that isn't whole yet (Utah's and Michigan's on January 1, 2027: the members who left
    were taken off, the new ones not put on): the seats it lacks, from November's winners (states/elected_members_2026.json),
    each with a name and a party, and `line` ({house: (label, number)}, the house's main number); and the party of a listed member
    who has none, where the winner of the seat is the same person. Never in place of someone a list that has
    switched names, only from the day the members take office, and only when the list has most of the seats (a failed download isn't filled in).
    seats=False: parties only (Texas, whose new members are sworn in on the session's first day). Returns how many seats."""
    import balance
    from datetime import date
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    if int(session) != 2027:
        return 0
    won = json.load(open(os.path.join(root, "states", "elected_members_2026.json"), encoding="utf-8")).get(state, {}).get("members", [])
    total = sum(balance.table()[state]["seats"].values())
    seats = seats and balance.in_office_from(state, int(session)) <= date.today() and len(people) >= 0.6 * total
    winners = {}
    for h, d, name, party, *_ in won:
        m = re.fullmatch(r"(?:District )?(\d+)(?:st|nd|rd|th)?", d)
        if m:
            winners[f"{h}:{int(m.group(1))}"] = (name, PARTY.get(party, ""))
    # (A member who won a seat in the other house, still listed in the old one that someone else won: Utah's Doug Fiefia,
    # House 48 to the Senate. They move, with their contact details, and the old seat is its winner's.)
    for sid, (name, _) in winners.items() if seats else ():
        if sid in people:
            continue
        was = next((k for k, p in people.items() if k[0] != sid[0] and k in winners and same_member(p["name"], name)
                    and not same_member(p["name"], winners[k][0])), None)
        if was:
            people[sid] = people.pop(was)
    # (A house whose official list hasn't switched at all: Michigan's Senate on January 1, 2027, while its House had. Where
    # the seat's winner isn't its last holder, at least half still name the last holder, so those are the winners'. Once
    # the list switches, whoever it names stands: a recount or an appointment after November is the list's to say.)
    olds = [y for y in range(int(session) - 1, int(session) - 5, -1) if os.path.exists(os.path.join(root, "data", state, f"contacts_{y}.json"))]
    last = json.load(open(os.path.join(root, "data", state, f"contacts_{olds[0]}.json"))).get("people", {}) if seats and olds else {}
    for house in {sid[0] for sid in winners}:
        new = [sid for sid, (name, _) in winners.items() if sid[0] == house and sid in last and not same_member(last[sid]["name"], name)]
        stale = [sid for sid in new if sid in people and same_member(people[sid]["name"], last[sid]["name"])]
        if len(stale) >= 3 and 2 * len(stale) >= len(new):
            print(f"{state}: {len(stale)} {house} seats still list last session's members; November's winners instead")
            for sid in stale:
                del people[sid]
    added = 0
    for sid, (name, party) in winners.items():
        h = sid[0]
        p = people.get(sid)
        if p:
            if not p.get("party") and same_member(p["name"], name):
                p["party"] = party
        elif seats:
            ph = list((line or {}).get(h) or ()) or None
            people[sid] = {"name": name, "key": name_key(name), "id": None, "party": party, "email": None, "form": None,
                           "phone": ph[1] if ph else None, "phones": [ph] if ph else [], "url": None, "image": None, "office": "",
                           "position": None, "places": "", "dataName": name}
            added += 1
    if added:
        print(f"{state}: {added} seats the official list doesn't have yet, from November's winners")
    return added


def merge(seats, before):
    """seats: {sid: {"name", "party", and any of "email", "phone", "phones", "url", "office", "position", "places"}} from
    the official source; before: the last contacts file's people. A returning member (the same seat and the same
    person by same_member(), not merely the same last name; or the same full name in another seat: a member who moved
    house) keeps the last file's name, key, id and
    contact details where the source has none; the party is the source's."""
    by_key = {}
    for p in before.values():
        by_key.setdefault(p.get("key"), p)
    people = {}
    for sid, s in seats.items():
        old = before.get(sid)
        if not (old and same_member(old.get("name", ""), s["name"], (old.get("email"), s.get("email")))):
            old = by_key.get(name_key(s["name"]))
        party = PARTY.get(s.get("party"), s.get("party") or "")
        if old:
            p = dict(old)
            p["party"] = party or old.get("party") or ""
            old_phones = [x for x in old.get("phones") or [] if x and x[1]]
            for k in CARRY:
                if s.get(k):
                    p[k] = s[k]
            if s.get("phone") and not s.get("phones"):
                p["phones"] = [["Office", s["phone"]]]
            if s.get("phones") or s.get("phone"):
                # The source's numbers first, then the member's own numbers it lacks (a senator's page gives only the
                # caucus office's line; the member's own phone from their House years stays); the first own line leads.
                have = {re.sub(r"\D", "", x[1]) for x in p["phones"]}
                p["phones"] = p["phones"] + [x for x in old_phones if re.sub(r"\D", "", x[1]) not in have]
                own = [x for x in p["phones"] if not SHARED.search(x[0] or "")]
                p["phones"] = own + [x for x in p["phones"] if x not in own]
                p["phone"] = p["phones"][0][1]
            p["position"] = s.get("position") or None
            p["places"] = s.get("places") or p.get("places") or ""
            p["returning"] = True
        else:
            phone = s.get("phone")
            p = {"name": s["name"], "key": name_key(s["name"]), "id": s.get("id") or None, "party": party,
                 "email": s.get("email") or None, "form": None, "phone": phone,
                 "phones": s.get("phones") or ([["Office", phone]] if phone else []), "url": s.get("url") or None,
                 "image": s.get("image") or None, "office": s.get("office") or None, "position": s.get("position") or None,
                 "places": s.get("places") or "", "dataName": s.get("dataName") or s["name"]}
        people[sid] = p
    for p in people.values():
        p.pop("returning", None)
        if p.get("email") and not re.fullmatch(r"\S+@\S+\.\w+", p["email"].strip()):
            p["email"] = None  # (an address with a space, Alabama's "SL Jones@ballhealth.com", is a typo)
    return people


def write(path, session, people, tz, leaders=None, source=""):
    """Saves the contacts file (the shape build_data.py reads; no committees: the new legislature's aren't named yet)."""
    out = {"session": session, "fetched": datetime.now(ZoneInfo(tz)).strftime("%Y-%m-%d %H:%M"), "source": source,
           "people": people, "since": {}, "senateCommittees": {}, "assemblyCommittees": {},
           "leaders": leaders or {}, "assemblyMembers": {}, "kept": []}
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    os.replace(path + ".tmp", path)
    ppl = list(people.values())
    from collections import Counter
    print(f"{path}: {len(ppl)} members sitting ({source}): "
          f"{dict(Counter(p['party'] for p in ppl))}, {sum(1 for p in ppl if p.get('email'))} with email, "
          f"{sum(1 for p in ppl if p.get('phone'))} with a phone")
    return out


def load_people(path):
    try:
        return json.load(open(path, encoding="utf-8")).get("people") or {}
    except (OSError, ValueError):
        return {}

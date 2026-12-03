#!/usr/bin/env python3
"""Illinois's legislators and committees, from the General Assembly's own member and committee files (downloaded
by states/il/fetch.py into data/il/<GA>/), written as data/il/contacts_<session>.json in the shape build_data.py
reads. The files have each member's name, party, district, Capitol office and Capitol and district phones (no email), and each
committee's members with the chairperson. Seat ids are "S:5" and "H:103".
Emails and the address of each member's page on ilga.gov: Open States' public-domain file (data/il/openstates_people.csv,
downloaded by fetch.py; the owner's decision 2026-11-22, as for Pennsylvania), matched by house, district and last name.
The pages are only linked, never read (ilga.gov asks programs to use the file repository).
Usage: python3 states/il/contacts.py [session]
"""
import csv, glob, html, json, os, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.il import profile as P
from states.il.convert import untitled

PARTY = {"D": "Democratic", "R": "Republican", "I": "Independent"}
FIND = "https://www.elections.il.gov/ElectionOperations/DistrictLocator.aspx"


def field(block, tag):
    m = re.search(rf"<{tag}>([^<]*)</{tag}>", block)
    return re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""


def people_of(path, h):
    out = {}
    for m in re.findall(r"<Member>(.*?)</Member>", open(path, encoding="utf-8-sig").read(), re.S):
        name, d = field(m, "Name"), field(m, "District")
        if not (name and d.isdigit()):
            continue
        name = untitled(name)  # (titles and degrees aren't part of the name: "Dr. Paul Jacobs")
        phones = []
        for part, label in (("CapitolAddress", "Capitol"), ("DistrictAddress", None)):
            block = re.search(rf"<{part}>(.*?)</{part}>", m, re.S)
            n = field(block.group(1), "PhoneNumber") if block else ""
            n = re.match(r"\(?\d{3}\)?[\s-]?\d{3}-\d{4}", n)
            if n:
                num = re.sub(r"\(?(\d{3})\)?[\s-]?(\d{3})-(\d{4})", r"(\1) \2-\3", n.group(0))
                if num not in [x[1] for x in phones]:
                    phones.append([label or field(block.group(1), "City") or "District", num])
        sid = f"{h}:{int(d)}"
        # The Springfield office ("208 Capitol Building, Springfield, IL 62706"; most are in the Stratton Office Building).
        cap = re.search(r"<CapitolAddress>(.*?)</CapitolAddress>", m, re.S)
        cap = cap.group(1) if cap else ""
        street = ", ".join(x for x in (field(cap, "AddressLine1"), field(cap, "AddressLine2")) if x)
        town = " ".join(x for x in (field(cap, "City") + ",", field(cap, "State"), field(cap, "Zip")) if x.strip(","))
        office = f"{street}, {town}" if street and field(cap, "City") else street
        out[sid] = {
            "name": name, "key": name_key(name), "id": sid, "party": PARTY.get(field(m, "Party")[:1], ""),
            "email": None, "form": None, "phone": phones[0][1] if phones else None, "phones": phones,
            "url": None, "image": None, "office": office, "position": None, "places": "", "dataName": name,
        }
    return out


def open_states():
    """Open States' members by (house, district), or {} without the file."""
    try:
        rows = list(csv.DictReader(open(os.path.join(P.DATA, "openstates_people.csv"), encoding="utf-8")))
    except OSError:
        return {}
    return {("S" if r["current_chamber"] == "upper" else "H", int(r["current_district"])): r
            for r in rows if r["current_district"].isdigit()}


# Members with no email in Open States: their contact form on their own senator's site, looked up by hand on 2026-11-22
# (not on ilga.gov). Check again each January; a form is shown only while the member holds the seat named.
FORMS = {
    ("S", "Darby Hills"): "https://www.senatordarbyhills.com/contact/",
    ("S", "Willie Preston"): "https://www.senatorpreston.com/contact-us",
    # Faraci's own site didn't answer; the Senate Democrats' contact page lists every member's office.
    ("S", "Paul Faraci"): "https://illinoissenatedemocrats.com/contact-us",
}


def add_forms(people):
    for sid, p in people.items():
        for (h, name), url in FORMS.items():
            if sid[0] == h and name_key(name) == p["key"] and not p.get("email"):
                p["form"] = url


def add_open_states(people):
    """Each member's email and ilga.gov page from Open States, when its member for the seat is the same person (a seat
    filled since keeps neither)."""
    os_by = open_states()
    for sid, p in people.items():
        o = os_by.get((sid[0], int(sid[2:])))
        # The last names share a part: Open States' "Mike Simmons-Gessesse" is the files' "Mike Simmons".
        last = lambda n: set((n.split() or [""])[-1].split("-")) - {""}
        if not o or not last(name_key(o["name"])) & last(p["key"]):
            continue
        p["email"] = o["email"] or None
        p["url"] = next((u for u in o["links"].split(";")
                         if re.match(r"https://www\.ilga\.gov/(House|Senate)/Members/Details/\d+$", u)), None)


def record_names(ga):
    """Each house's committee names as the bills' status files write them ("Assigned to Appropriations-Health and Human
    Services Committee", the house from the action's chamber), as convert.py's where() names a bill's committee (without
    " Committee"): {"H": {name: (age, count)}, "S": {...}}, age 0 for this Assembly's files, 1 and 2 for the two before (for
    committees none of this one's bills has gone to yet, a new Assembly's in January). The spelling changes between
    Assemblies ("Transportation: Regulations, Roads & Bridges" in the 103rd, "Regulation" in the 104th): the newest wins."""
    out = {"H": {}, "S": {}}
    for age, g in enumerate((ga, ga - 1, ga - 2)):
        for f in glob.glob(os.path.join(P.DATA, str(g), "billstatus", "*.xml")):
            t = open(f, encoding="utf-8", errors="replace").read()
            for ch, a in re.findall(r"<chamber>([^<]*)</chamber><action>\s*(?:Assigned|Re-assigned) to ([^<]*?)\s*</action>", t):
                h = {"House": "H", "Senate": "S"}.get(ch.strip())
                n = re.sub(r" Committee$", "", re.sub(r"\s+", " ", html.unescape(a)).strip())
                if h and " then to " not in n:  # (one action names two: "Criminal Law then to Education")
                    was = out[h].get(n, (age, 0))
                    if was[0] == age:
                        out[h][n] = (age, was[1] + 1)
    return out


def _words(n):
    n = html.unescape(n).lower().replace("&", " and ").replace("’", "").replace("'", "")
    w = re.findall(r"[a-z]+", n)
    return w[:-1] if w[-1:] == ["committee"] else w


def _short_for(short, full):
    """Whether the committee list's shortened name stands for the records' name: each word the start of the next of the
    full name's, in order ("Approp-Elementary & Secondary Educ", "Elem Sec Ed: Adm., Lic. & Charter", "Int Relations,
    Tourism, & Trade"), skipping only "and"; the full name may go on past the end (the list cuts names at about 36
    characters: "Child Care Access & Early Childhood" for "... Early Childhood Education")."""
    a, b = _words(short), _words(full)
    j = 0
    for w in a:
        while j < len(b) and not b[j].startswith(w) and b[j] == "and":
            j += 1
        if j >= len(b) or not b[j].startswith(w):
            return False
        j += 1
    return bool(a)


def full_name(cname, names):
    """The records' name for a committee list's name: the same name, else the one name it shortens (else as listed); the
    newest Assembly's spelling first, then the most used."""
    def best(hits):
        if not hits:
            return None
        newest = min(names[n][0] for n in hits)
        hits = sorted((n for n in hits if names[n][0] == newest), key=lambda n: -names[n][1])
        return hits[0] if len(hits) == 1 or names[hits[0]][1] > names[hits[1]][1] else None
    same = best([n for n in names if committee_key(n) == committee_key(cname) or _words(n) == _words(cname)])
    # (A name another of the list's committees has as its own isn't taken: "Executive" isn't "Executive Appointments".)
    return same or best([n for n in names if _short_for(cname, n)]) or cname


def committees_of(path, names=None):
    """The committee list's committees under the names the bills' records use (record_names()): the list shortens many
    ("Approp-Health and Human Services", "Trans: Regulation, Roads & Bridges"), and a bill's committee is matched to its
    chair and members by name (commKey() in tracker.html). The list's Code ("HAPH") appears nowhere in the bill files."""
    out = {}
    if not os.path.exists(path):  # a new Assembly's committees are posted weeks after its members (January)
        return out
    names = names or {}
    found = []
    for c in re.findall(r"<Committee>(.*?)</Committee>", open(path, encoding="utf-8-sig").read(), re.S):
        cname = field(c, "Name")
        members = [(untitled(field(m, "Name")), field(m, "Title")) for m in re.findall(r"<Member>(.*?)</Member>", c, re.S)]
        found.append((cname, members))
    own = {committee_key(c) for c, _ in found}
    for cname, members in found:
        name = full_name(cname, {n: k for n, k in names.items() if committee_key(n) not in own - {committee_key(cname)}})
        if committee_key(name) in out:  # (two list names for one records' name: keep the first, the list's own)
            name = cname
        out[committee_key(name)] = {"name": name, **({"listed": cname} if name != cname else {}),
                                    "chair": next((n for n, t in members if t in ("Chairperson", "Chair")), None),
                                    "meets": None, "members": sorted(n for n, _ in members)}
    return out


def build(session):
    ga = P.assembly_of(session)
    base = os.path.join(P.DATA, str(ga))
    people = {**people_of(os.path.join(base, f"{ga}SenateMembers.xml"), "S"),
              **people_of(os.path.join(base, f"{ga}HouseMembers.xml"), "H")}
    add_open_states(people)
    add_forms(people)
    names = record_names(ga)
    s_comms = committees_of(os.path.join(base, f"{ga}SenateCommitteeMembers.xml"), names["S"])
    h_comms = committees_of(os.path.join(base, f"{ga}HouseCommitteeMembers.xml"), names["H"])
    leaders = {}
    for h, (name, role, _) in P.LEADERS.items():
        hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M CT"),
            "people": people, "since": {}, "senateCommittees": s_comms, "assemblyCommittees": h_comms,
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


def main(session):
    out = build(session)
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    # An empty member list (a bad download) never replaces a good contacts file.
    if not out["people"] and os.path.exists(path) and json.load(open(path)).get("people"):
        print(f"{path}: no legislators read; keeping the last copy")
        return
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['phone'])} with a phone, "
          f"{sum(1 for p in ppl if p['email'])} with email, {sum(1 for p in ppl if p['url'])} with a page, "
          f"{sum(1 for p in ppl if p['party'])} with party), {len(out['senateCommittees'])} Senate and "
          f"{len(out['assemblyCommittees'])} House committees, leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))

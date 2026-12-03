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


def merge(seats, before):
    """seats: {sid: {"name", "party", and any of "email", "phone", "phones", "url", "office", "position", "places"}} from
    the official source; before: the last contacts file's people. A returning member (the same seat and the same
    person, or the same full name in another seat: a member who moved house) keeps the last file's name, key, id and
    contact details where the source has none; the party is the source's."""
    by_key = {}
    for p in before.values():
        by_key.setdefault(p.get("key"), p)
    people = {}
    for sid, s in seats.items():
        old = before.get(sid)
        if not (old and same_person(old.get("name", ""), s["name"])):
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
                 "image": None, "office": s.get("office") or None, "position": s.get("position") or None,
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

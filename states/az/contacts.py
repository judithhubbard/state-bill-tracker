#!/usr/bin/env python3
"""Arizona's legislators, written as data/az/contacts_<session>.json in the shape build_data.py reads, from Open States'
public-domain people file (data/az/openstates_people.csv, saved by states/az/fetch.py; the owner's decision 2026-10-31)
and committees from data/az/committees.json when azleg.gov's committee pages have been read (one request every two
minutes, its robots.txt crawl delay).

Arizona has 30 districts, each electing one senator and two representatives. As in New Jersey, a district's senator and
both representatives are its legislators: seat ids "S:12", "H:12a", "H:12b". "id" is the Open States person id the
votes use. Usage: python3 states/az/contacts.py [session]

From 2026-12-05 the Legislature's web service (states/az/azleg.py's service_members(), weekly) adds the official
record of each member (data/az/azleg/members_service.json: email, phone, room, party, leader and whip posts) and each
standing committee's members with its chair and vice-chair (committees_service.json); `official()` and `committees()`
below say which wins where.
"""
import csv, json, os, re, sys
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.az import profile as P


def phone(p):
    d = re.sub(r"\D", "", p or "")
    return f"({d[:3]}) {d[3:6]}-{d[6:10]}" if len(d) == 10 else ""


def roster():
    """Name key -> (room, phone) from azleg.gov's member rosters (data/az/azleg/roster_H.html, roster_S.html)."""
    out = {}
    for h in "HS":
        try:
            page = open(os.path.join(P.DATA, "azleg", f"roster_{h}.html"), encoding="utf-8").read()
        except OSError:
            continue
        for name, room, ph in re.findall(r'class="roster-tooltip">([^<]+)<strong>.*?</td>.*?</td>.*?</td>.*?</td><td>([^<]*)</td><td>([^<]*)</td>', page, re.S):
            out[(h, name_key(name))] = (room.strip(), phone(ph))
            out.setdefault((h, "last:" + name_key(name).split()[-1]), []).append((room.strip(), phone(ph)))
    return out


def rolls(session, by_name):
    """Each standing committee's members, from its latest roll call of the session (2026-12-02): apps.azleg.gov's committee
    roll calls (fetch_azleg.py's committee_votes(), data/az/azleg_api/<year>/bills/*.json "committee") name every member,
    voting or not ("V" a vacant seat). azleg.gov's committee pages list meetings only, so there are no chairs."""
    import glob
    latest = {}
    for f in glob.glob(os.path.join(P.DATA, "azleg_api", str(session), "bills", "*.json")):
        try:
            rec = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for a in rec.get("committee") or []:
            c = a.get("Committee") or {}
            names = [v.get("FullName") for v in a.get("Votes") or [] if v.get("Vote") != "V" and v.get("FullName")]
            h = c.get("LegislativeBody")
            if h in ("H", "S") and names and c.get("CommitteeName") and c.get("TypeName") != "Floor":
                k = (h, c["CommitteeName"])
                if (a.get("ReportDate") or "") > latest.get(k, ("",))[0]:
                    latest[k] = (a.get("ReportDate") or "", names)
    comms = {"S": {}, "H": {}}
    for (h, name), (_, names) in sorted(latest.items()):
        comms[h][committee_key(name)] = {"name": name, "chair": None, "meets": None,
                                         "members": sorted({by_name.get(name_key(m), m) for m in names})}
    return comms


def _service(name):
    try:
        return json.load(open(os.path.join(P.DATA, "azleg", name), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


POSTS = (("Maj_Leader", "Majority Leader"), ("Min_Leader", "Minority Leader"), ("Maj_Whip", "Majority Whip"),
         ("Min_Whip", "Minority Whip"))


def official(people, today):
    """The web service's member records (members_service.json) over Open States' and the roster pages' where they have a
    value: the email (the Legislature's own address), the Capitol phone and room, the party; the floor leaders and whips
    as `position` (the Speaker and President stay the profile's LEADERS). Matched by house, district and name (else the
    one member of that house and district with the same last name). Members the service shows as gone (a Vacant date
    up to today) are listed, not dropped: whether a seat is empty is the profile's VACANT, by hand. Returns notes."""
    got = _service("members_service.json").get("members") or []
    by = defaultdict(list)
    for m in got:
        if m.get("Body") in ("H", "S") and (m.get("District") or "").isdigit():
            by[(m["Body"], int(m["District"]))].append(m)
    notes, filled = [], defaultdict(int)
    last = lambda name: name_key(name).split()[-1:]
    for sid, p in people.items():
        h, d = sid[0], int(re.sub(r"\D", "", sid))
        cands = by.get((h, d), [])
        m = next((m for m in cands if name_key(m.get("Full_Name")) == p["key"]), None)
        if m is None:
            same = [m for m in cands if last(m.get("Full_Name")) == p["key"].split()[-1:]]
            m = same[0] if len(same) == 1 else None
        if m is None:
            if got:
                notes.append(f"{sid} {p['name']}: not in the service's members")
            continue
        gone = (m.get("Vacant") or "")[:10]
        if gone and gone <= today:
            notes.append(f"{sid} {p['name']}: the service shows the seat vacant since {gone}")
        email = (m.get("Email") or "").strip().lower()
        if re.fullmatch(r"[a-z0-9._+-]+@azleg\.gov", email) and email != (p.get("email") or "").lower():
            p["email"] = email
            filled["email"] += 1
        ph = phone(m.get("Phone"))
        if ph and ph != p.get("phone"):
            p["phone"], p["phones"] = ph, [["Phoenix", ph]]
            filled["phone"] += 1
        room = (m.get("Room") or "").strip()
        room = f"Room {room}" if re.fullmatch(r"\d+\w?", room) else room
        if room and room != p.get("office"):
            p["office"] = room
            filled["office"] += 1
        party = {"D": "Democratic", "R": "Republican"}.get(m.get("Party"))
        if party and party != p.get("party"):
            p["party"] = party
            filled["party"] += 1
        post = next((role for k, role in POSTS if m.get(k) == "1"), None)
        if post and not p.get("position"):
            p["position"] = post
            filled["position"] += 1
    seats = {(sid[0], int(re.sub(r"\D", "", sid))): [] for sid in people}
    for sid, p in people.items():
        seats[(sid[0], int(re.sub(r"\D", "", sid)))].append(p["key"])
    for (h, d), ms in sorted(by.items()):
        for m in ms:
            keys = seats.get((h, d), [])
            if not (m.get("Vacant") or "")[:10] and name_key(m.get("Full_Name")) not in keys and \
                    not any(k.split()[-1:] == last(m.get("Full_Name")) for k in keys):
                notes.append(f"{h}:{d} {m.get('Full_Name')}: in the service's members, not in the contacts")
    if got:
        notes.insert(0, "fields taken from the service: " + (", ".join(f"{k} {v}" for k, v in sorted(filled.items())) or "none"))
    return notes


def committees(people, today):
    """Each standing committee from the web service (committees_service.json): its members today (those with no
    Inactive_Date, or one still ahead), the chair ("Chairman") and vice-chair ("Vice-Chairman"), each named as in the
    contacts (by name, else the one member of that house with the same last name: the service's "David C. Farnsworth",
    "Denise “Mitzi” Epstein" are "Dave Farnsworth", "Mitzi Epstein"). Empty when not read."""
    comms = {"S": {}, "H": {}}
    for c in _service("committees_service.json").get("committees") or []:
        h = c.get("house")
        now = [m for m in c.get("members") or [] if not m.get("left") or m["left"] > today]
        if h not in ("H", "S") or not now:
            continue
        mine = [p for sid, p in people.items() if sid[0] == h]

        def named(name):
            hit = [p for p in mine if p["key"] == name_key(name)] or \
                  [p for p in mine if p["key"].split()[-1:] == name_key(name).split()[-1:]]
            return hit[0]["name"] if len(hit) == 1 else name

        who = lambda post: next((named(m["name"]) for m in now if m.get("post") == post), None)
        comms[h][committee_key(c["name"])] = {
            "name": c["name"], "chair": who("Chairman"), "viceChair": who("Vice-Chairman"), "meets": None,
            "members": sorted({named(m["name"]) for m in now})}
    return comms


def build(session):
    rows = list(csv.DictReader(open(os.path.join(P.DATA, "openstates_people.csv"))))
    by_district = defaultdict(list)
    for r in rows:
        if not r["current_district"].isdigit():
            continue
        h = "S" if r["current_chamber"] == "upper" else "H"
        by_district[(h, int(r["current_district"]))].append(r)
    rooms = roster()
    people = {}
    for (h, d), rs in sorted(by_district.items()):
        for i, r in enumerate(sorted(rs, key=lambda r: r["name"])):
            sid = f"S:{d}" if h == "S" else f"H:{d}{'abc'[i]}"
            by_last = rooms.get((h, "last:" + name_key(r["name"]).split()[-1]), [])
            room, ph = rooms.get((h, name_key(r["name"]))) or (by_last[0] if len(by_last) == 1 else ("", phone(r.get("capitol_voice"))))
            links = [u for u in (r.get("links") or "").split(";") if u]
            people[sid] = {
                "name": r["name"], "key": name_key(r["name"]), "id": r["id"],
                "party": {"Democratic": "Democratic", "Republican": "Republican"}.get(r["current_party"], r["current_party"]),
                "email": r.get("email") or None, "form": None, "phone": ph or None, "phones": [["Phoenix", ph]] if ph else [],
                "url": links[0] if links else None, "image": r.get("image") or None, "office": room, "position": None,
                "places": f"District {d}", "dataName": r["name"],
            }
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    notes = official(people, today)
    by_name = {p["key"]: p["name"] for p in people.values()}
    comms = {"S": {}, "H": {}}
    try:
        for c in json.load(open(os.path.join(P.DATA, "committees.json"))):
            h = "S" if c.get("house") == "S" else "H"
            names = sorted({by_name.get(name_key(m), m) for m in c.get("members") or []})
            chair = by_name.get(name_key(c.get("chair") or ""), c.get("chair"))
            comms[h][committee_key(c["name"])] = {"name": c["name"], "chair": chair, "meets": c.get("meets"), "members": names}
    except (OSError, ValueError):
        pass
    if not comms["S"] and not comms["H"]:
        # The web service's committees, with chairs and vice-chairs; any its answer lacks (House Appropriations, whose id
        # the service refuses) from the committees' latest roll calls, without a chair.
        comms = committees(people, today)
        for h, cs in rolls(session, by_name).items():
            for k, c in cs.items():
                comms[h].setdefault(k, c)
    # Chairs the service doesn't name, by hand (the profile's HAND_CHAIRS: House Appropriations), while they're members
    # and until the next Legislature convenes.
    for (h, name), (chair, until) in getattr(P, "HAND_CHAIRS", {}).items():
        c = comms[h].get(committee_key(name))
        if c and not c.get("chair") and today < until and chair in (c.get("members") or []):
            c["chair"] = chair
    leaders = {}
    for h, (name, role, _) in P.LEADERS.items():
        hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    for n in notes[:12]:
        print(f"legservice: {n}", flush=True)
    if len(notes) > 12:
        print(f"legservice: ... {len(notes) - 12} more", flush=True)
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "people": people, "since": {}, "senateCommittees": comms["S"], "assemblyCommittees": comms["H"],
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


def main(session):
    out = build(session)
    if len(out["people"]) < 80:
        raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone), {len(out['senateCommittees'])} Senate and "
          f"{len(out['assemblyCommittees'])} House committees, leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))

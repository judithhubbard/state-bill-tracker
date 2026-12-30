#!/usr/bin/env python3
"""Arizona's legislators, written as data/az/contacts_<session>.json in the shape build_data.py reads. Since 2026-12-18 the
members come from the Legislature's web service (`from_service()`: MembersBySessionID, saved weekly by azleg.py's
service_members(): name, house, district, party, email, phone, room, leader and whip posts) with each member's page from
azleg.gov's member rosters; Open States' public-domain people file (data/az/openstates_people.csv, saved by
states/az/fetch.py) is the fallback when the service's list is missing (`from_openstates()`, the source until then), and
gives only the Open States ids and names of members the last contacts file didn't have (the Open States years' votes
carry the ids). Committees from data/az/committees.json when azleg.gov's committee pages have been read, else the web
service's (chairs and vice-chairs) and the roll calls.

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


def roster_links():
    """Name key -> the member's page on www.azleg.gov, from the member rosters azleg.py reads weekly (roster_H.html,
    roster_S.html: "House-member/?legislature=57&session=130&legislator=2366")."""
    out = {}
    for h in "HS":
        try:
            page = open(os.path.join(P.DATA, "azleg", f"roster_{h}.html"), encoding="utf-8").read()
        except OSError:
            continue
        for url, name in re.findall(r'<a href="(https://www\.azleg\.gov/[^"]*-member/\?[^"]*legislator=\d+)"\s+class="roster-tooltip">([^<]+)<', page):
            out[(h, name_key(name))] = url.replace("&amp;", "&")
    return out


def roster_photos():
    """Name key -> the member's official portrait, from the same rosters ("Member Portrait Icon", azleg.gov/alisImages/
    MemberPhotos/57leg/House/BLISS.jpg): 2026-12-29, when six members showed Open States' Ballotpedia photos and the
    member pages ask programs to wait two minutes between requests."""
    out = {}
    for h in "HS":
        try:
            page = open(os.path.join(P.DATA, "azleg", f"roster_{h}.html"), encoding="utf-8").read()
        except OSError:
            continue
        for name, src in re.findall(r'class="roster-tooltip">([^<]+)<(?:(?!</a>).)*?<img src="(https://www\.azleg\.gov/alisImages/MemberPhotos/[^"]+\.jpe?g)"', page, re.S):
            out[(h, name_key(name))] = src
            last = (h, "last:" + name_key(name).split()[-1])
            out[last] = None if last in out else src  # (by surname too, when only one member of the house has it)
    return out


def photo_of(photos, h, *names):
    """The roster portrait for the first of the names found, by full name, else by a surname unique in the house."""
    for n in names:
        if n and photos.get((h, name_key(n))):
            return photos[(h, name_key(n))]
    for n in names:
        if n and name_key(n) and photos.get((h, "last:" + name_key(n).split()[-1])):
            return photos[(h, "last:" + name_key(n).split()[-1])]
    return None


def plain(full):
    """The service's full name as people use it: a quoted nickname is the first name ("Denise “Mitzi” Epstein" ->
    "Mitzi Epstein", 'Timothy "Tim" Dunn' -> "Tim Dunn")."""
    full = " ".join((full or "").split())
    m = re.match(r'^(\S+)\s+["“]([^"”]+)["”]\s+(.+)$', full)
    return f"{m.group(2)} {m.group(3)}" if m else full


def from_service(session, today):
    """The members from the Legislature's web service (members_service.json, azleg.py's service_members(), weekly), the
    base of the contacts since 2026-12-18 (Open States' people file before): each member with Status "A" (one whose
    Vacant date has passed is kept and printed: an empty seat is the profile's VACANT, by hand), in seats "S:12",
    "H:12a"/"H:12b" (a district's two representatives by name, as before). A member in the last contacts file (same
    house and district, the same person by seated.same_member()) keeps its name as the bills spell it, key, Open States
    id (the API years' and the bulk files' votes carry it) and photo; a new member takes the name and id Open States'
    people file gives them when it lists them (data/az/openstates_people.csv, still saved for the photos and the Open
    States fallback), else the service's name. The page link is the member roster's (www.azleg.gov). None when the
    service's list is missing or short (fewer than 80 members): the caller falls back to Open States' file."""
    from states.seated import same_member
    got = [m for m in _service("members_service.json").get("members") or []
           if m.get("Status") == "A" and m.get("Body") in ("H", "S") and (m.get("District") or "").isdigit()]
    if len(got) < 80:
        return None
    try:
        before = json.load(open(os.path.join(P.DATA, f"contacts_{session}.json"), encoding="utf-8")).get("people") or {}
    except (OSError, ValueError):
        before = {}
    try:
        rows = list(csv.DictReader(open(os.path.join(P.DATA, "openstates_people.csv"), encoding="utf-8")))
    except OSError:
        rows = []
    links, photos = roster_links(), roster_photos()
    rooms = roster()
    by = defaultdict(list)
    for m in got:
        h, d = m["Body"], int(m["District"])
        email = (m.get("Email") or "").strip().lower()
        name = plain(m.get("Full_Name"))
        old = next((p for sid, p in before.items() if sid[0] == h and int(re.sub(r"\D", "", sid)) == d
                    and same_member(p.get("name") or "", name, (p.get("email"), email))), None)
        row = next((r for r in rows if r.get("current_chamber") == ("upper" if h == "S" else "lower")
                    and r.get("current_district") == str(d) and (name_key(r["name"]) == name_key(name)
                    or name_key(r["name"]).split()[-1:] == name_key(name).split()[-1:])), None)
        if old:
            name = old["name"]
        elif row:
            name = row["name"]  # (the form the bills and the Open States years use: "Alex Kolodin")
        ph = phone(m.get("Phone"))
        room = (m.get("Room") or "").strip()
        room = f"Room {room}" if re.fullmatch(r"\d+\w?", room) else room
        if not ph or not room:
            r_room, r_ph = rooms.get((h, name_key(name))) or ("", "")
            ph, room = ph or r_ph, room or r_room
        by[(h, d)].append({
            "name": name, "key": name_key(name), "id": (old or {}).get("id") or (row or {}).get("id") or None,
            "party": {"D": "Democratic", "R": "Republican", "I": "Independent"}.get(m.get("Party"), m.get("Party") or ""),
            # (the owner's rule, 2026-12-30: an address the legislature gives, or two copies agree on; Open States' alone isn't shown)
            "email": email if re.fullmatch(r"[a-z0-9._+-]+@azleg\.gov", email) else ((old or {}).get("email") or None),
            "form": None, "phone": ph or None, "phones": [["Phoenix", ph]] if ph else [],
            "url": links.get((h, name_key(name))) or links.get((h, name_key(m.get("Full_Name")))) or (old or {}).get("url") or None,
            "image": photo_of(photos, h, name, m.get("Full_Name")) or (old or {}).get("image") or None, "office": room,
            "position": next((role for k, role in POSTS if m.get(k) == "1"), None),
            "places": f"District {d}", "dataName": name, "_vacant": (m.get("Vacant") or "")[:10]})
    people, notes = {}, []
    for (h, d), ms in sorted(by.items()):
        for i, p in enumerate(sorted(ms, key=lambda p: p["name"])):
            sid = f"S:{d}" if h == "S" else f"H:{d}{'abc'[i]}"
            gone = p.pop("_vacant")
            if gone and gone <= today:
                notes.append(f"{sid} {p['name']}: the service shows the seat vacant since {gone}")
            people[sid] = p
    if len([s for s in people if s[0] == "S"]) != 30 or len([s for s in people if s[0] == "H"]) != 60:
        notes.append(f"{len(people)} seats from the service (30 Senate and 60 House expected)")
    notes.insert(0, f"members from the web service: {len(people)} ({sum(1 for p in people.values() if p['id'])} with an Open "
                    f"States id for the Open States years' votes, {sum(1 for p in people.values() if p['url'])} with a roster page)")
    return people, notes


def from_openstates():
    """The fallback (and the source until 2026-12-18): Open States' people file, with the roster pages' rooms and phones."""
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
                # (the owner's rule, 2026-12-30: an address the legislature gives, or two copies agree on; Open States' alone isn't shown)
                "email": None, "form": None, "phone": ph or None, "phones": [["Phoenix", ph]] if ph else [],
                "url": links[0] if links else None, "image": photo_of(roster_photos(), h, r["name"]) or r.get("image") or None, "office": room, "position": None,
                "places": f"District {d}", "dataName": r["name"],
            }
    return people


def build(session):
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date().isoformat()
    got = from_service(session, today)
    if got:
        people, notes = got
    else:
        print("legservice: the service's member list is missing or short; Open States' people file instead", flush=True)
        people = from_openstates()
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

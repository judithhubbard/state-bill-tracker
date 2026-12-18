#!/usr/bin/env python3
"""New Hampshire's legislators and committees, written as data/nh/contacts_<year>.json in the shape build_data.py reads.

- Members, parties, districts and emails: the General Court's legislators file for the biennium
  (data/nh/<first year>/legislators.txt, from states/nh/fetch.py). Seat ids "S:12" for senators; a House district's
  members are "H:612a", "H:612b" ... (Hillsborough 12: the county's code times 100 plus the district number), lettered in
  the order of their seat numbers (convert.seat_ids(), which the roll calls use too). "id" is the PersonID.
- Phones and offices: the General Court's member list (Members.txt), joined by House seat number or Senate district.
  It lists 142 representatives without a phone of their own; they're left without one (no shared line is invented).
  Its electedStatus "Former" is on 18 members still sitting and voting in 2026 (not those who left), so it's ignored.
- Committees: Committees.txt (names) and CommitteeMembers.txt (each current member, with "Chairman", "V Chairman" or
  "Clerk"), joined by PersonID.
- Pages: gc.nh.gov's member page (House, by PersonID) or the senator's district page.
- Leaders: P.LEADERS and P.POSITIONS (the files name none), for the current General Court only.
- The next General Court (contacts_2027.json) once its legislators file lists new members: next_court(); until then,
  from its first day (the first Wednesday of December), the November results (elected_<year>.json, states/nh/elected.py):
  sitting().
Usage: python3 states/nh/contacts.py [year]
"""
import json, os, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.nh import convert as C
from states.nh import profile as P

PARTY = {"R": "Republican", "D": "Democratic", "I": "Independent", "L": "Libertarian"}


def members_file(folder):
    """Members.txt's rows (tab-delimited, a header row): ("H", seat number) or ("S", district) -> row."""
    path = os.path.join(folder, "Members.txt")
    if not os.path.exists(path):
        return {}
    lines = [l.rstrip("\r\n").split("\t") for l in open(path, encoding="utf-8-sig") if l.strip()]
    head, out = lines[0], {}
    for l in lines[1:]:
        r = dict(zip(head, l))
        h = r.get("LegislativeBody", "").strip()
        key = (h, (r.get("seatno") or "").strip()) if h == "H" else (h, (r.get("District") or "").strip())
        out[key] = r
    return out


def build(year):
    first = P.first_year(year)
    folder = os.path.join(P.DATA, str(first))
    now = first == P.first_year(datetime.now(ZoneInfo(P.TIMEZONE)).year)  # leaders are named for the current court only
    seats = C.seat_ids(first)
    who = C.people(first)
    listed = members_file(folder)
    people, by_pid = {}, {}
    for pid, sid in seats.items():
        m = who[pid]
        h = m["house"]
        row = listed.get((h, m["seat"]) if h == "H" else (h, str(m["district"]))) or {}
        if row and name_key(f"{row.get('FirstName', '')} {row.get('LastName', '')}").split()[-1:] != name_key(m["name"]).split()[-1:]:
            row = {}  # the member list's seat has someone else
        phone = (row.get("Phone") or "").strip() or None
        office = ", ".join(x.strip().strip('"') for x in (row.get("Address"), row.get("address2"), row.get("city")) if x and x.strip()) if h == "S" else None
        people[sid] = {
            "name": m["name"], "key": name_key(m["name"]), "id": str(pid), "party": PARTY.get(m["party"], ""),
            "email": (row.get("WorkEmail") or "").strip() or None, "form": None,
            "phone": phone, "phones": [["Phone", phone]] if phone else [],
            "url": f"https://gc.nh.gov/senate/members/webpages/district{m['district']:02d}.aspx" if h == "S"
                   else f"https://gc.nh.gov/house/members/member.aspx?pid={pid}",
            "image": None, "office": office, "position": P.POSITIONS.get((h, m["name"])) if now else None,
            "places": "", "dataName": m["name"],
        }
        by_pid[pid] = sid
    # Emails the member list lacks, from the legislators file.
    for r in C.rows(os.path.join(folder, "legislators.txt")):
        if len(r) >= 15 and r[0].strip().isdigit() and int(r[0]) in by_pid and not people[by_pid[int(r[0])]]["email"]:
            people[by_pid[int(r[0])]]["email"] = r[14].strip() or None
    names = C.committee_names(first)
    comms = {"S": {}, "H": {}}
    for r in C.rows(os.path.join(folder, "CommitteeMembers.txt")):
        if len(r) < 6 or r[4].strip() != "1" or not r[3].strip().isdigit():
            continue
        code = r[0].strip().upper()
        h, name = code[:1], names.get(code)
        pid = int(r[3])
        if h not in comms or not name or pid not in by_pid or re.match(r"(?:No Committee|Committee of Conference)", name):
            continue
        c = comms[h].setdefault(committee_key(name), {"name": name, "chair": None, "viceChair": None, "meets": None, "members": []})
        n = people[by_pid[pid]]["name"]
        if n not in c["members"]:
            c["members"].append(n)
        role = r[5].strip()
        if role == "Chairman":
            c["chair"] = n
        elif role == "V Chairman":
            c["viceChair"] = n
    for h in comms:
        # Committees no longer meeting keep a member or two marked active (the Senate's "Rules, Enrolled Bills and
        # Internal Affairs" of an earlier court): left out.
        comms[h] = {k: c for k, c in comms[h].items() if len(c["members"]) >= 3}
        for c in comms[h].values():
            c["members"].sort()
    leaders = {}
    for h, (name, role, _) in (P.LEADERS.items() if now else ()):
        hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return {"session": year, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "people": people, "since": {}, "senateCommittees": comms["S"], "assemblyCommittees": comms["H"],
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


def next_court(year):
    """The next General Court's contacts, before its first session year's: its members take office the first Wednesday
    of December of the election year (December 2, 2026; balance.py's TAKE_OFFICE_EARLY), and build_data.py's seated()
    makes contacts_<year> the members in office then. Written only once fetch.py's legislators file for it lists other
    members than the sitting court's (on 2026-12-02 the 2027 file still listed the 2025-26 members, all 406 the same);
    phones and offices, which Members.txt gives for the sitting court only, are the same member's from the last contacts
    file. None while the file is the same."""
    cur = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
    try:
        before = json.load(open(os.path.join(P.DATA, f"contacts_{cur}.json"))).get("people", {})
    except (OSError, ValueError):
        before = {}
    out = build(year)
    if {p["key"] for p in out["people"].values()} == {p["key"] for p in before.values()}:
        print(f"{year}: the legislators file still lists the sitting General Court's members; no contacts_{year}.json yet")
        return None
    by_key = {p["key"]: p for p in before.values()}
    for p in out["people"].values():
        last = by_key.get(p["key"])
        if last and not p.get("phone"):
            p.update({k: last.get(k) for k in ("phone", "phones", "office")})
    return out


ELECTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "elected_{}.json")


def elected(year):
    """The November results before a General Court's first year (states/nh/elected.py writes elected_2026.json), or {}."""
    try:
        return json.load(open(ELECTED.format(year - 1), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def sitting(year):
    """The General Court elected in November, in office from the first Wednesday of December (balance.py's
    TAKE_OFFICE_EARLY), while the General Court's legislators file still lists the last one's members (next_court()
    returns None): elected_<year - 1>.json's winners. Seat ids as build()'s: "S:12"; a House district's members
    "H:612a", "H:612b" ..., a returning member keeping their letter and new members taking the free ones in the House
    Record's order. Returning members keep the last contacts' name, PersonID, email, phone and page (seated.merge());
    new members have a name, seat and party only. Written as contacts_<year>.json, which build_data.py's seated() makes
    the members in office. None when no results file covers the year."""
    from states import seated
    import governors
    results = elected(year)
    if not results:
        return None
    cur = P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
    before = seated.load_people(os.path.join(P.DATA, f"contacts_{cur}.json"))
    def names(m):
        return [m["name"]] + [m[k] for k in ("wikipedia", "houseRecord", "citizensCount") if m.get(k)]

    def same(old, m, exact):
        # The same name, else (a second pass) the same person by seated.same_member() ("Mike Bordes", "Michael Bordes";
        # not Hillsborough 1's Tom and Tim Mannion), under any of the sources' spellings.
        return any(name_key(old) == name_key(n) if exact else seated.same_member(old, n) for n in names(m))

    seats = {}
    for code, d in results["seats"].items():
        old = {sid: p for sid, p in before.items() if re.fullmatch(rf"H:{code}[a-z]", sid)}
        free = [f"H:{code}{chr(97 + i)}" for i in range(d["seats"])]
        place = list(d["members"])
        for exact in (True, False):
            for m in list(place):
                hit = next((sid for sid, p in old.items() if sid in free and same(p["name"], m, exact)), None)
                if hit:
                    free.remove(hit)
                    old.pop(hit)
                    place.remove(m)
                    seats[hit] = {"name": before[hit]["name"], "party": m["party"]}  # (the spelling merge() ties to)
        for m in place:
            seats[free.pop(0)] = {"name": m["name"], "party": m["party"]}
    for sid, m in results["senate"].items():
        old = before.get(sid)
        if old and (same(old["name"], m, True) or same(old["name"], m, False)):
            seats[sid] = {"name": old["name"], "party": m["party"]}
        else:
            seats[sid] = {"name": m["name"], "party": m["party"]}
    if len(seats) < 420:
        raise SystemExit(f"{year}: only {len(seats)} members from the election results; kept the last contacts")
    people = seated.merge(seats, before)
    for (h, name), role in P.POSITIONS.items():
        hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
    governors.apply_leaders(P)  # (the leaders the new General Court elected on its first day: LEADERS_NEXT)
    leaders = {}
    for h, (name, role, _) in P.LEADERS.items():
        hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return seated.write(os.path.join(P.DATA, f"contacts_{year}.json"), year, people, P.TIMEZONE, leaders,
                        "the November 2026 results (the House Record's members-elect and Wikipedia; Wikipedia and "
                        "Citizens Count for the Senate; states/nh/elected.py)")


def main(year):
    import balance
    from datetime import date
    nxt = P.first_year(year) > P.first_year(P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))
    listed = os.path.exists(os.path.join(P.DATA, str(P.first_year(year)), "legislators.txt"))
    out = (next_court(year) if listed else None) if nxt else build(year)
    if out is None:
        if nxt and elected(year) and balance.in_office_from("nh", year) <= date.today():
            sitting(year)  # the new General Court sits while the legislators file still lists the last one's members
        return
    if len(out["people"]) < 350:
        # (A warning, not a failure: failing here marked the whole download failed, so the bills' updates weren't saved
        # either; 2026-12-14/15, the General Court's legislators file at 237 while the new House changed over.)
        print(f"::warning::nh: only {len(out['people'])} legislators in the General Court's file; kept the last contacts")
        # (Marked in the kept file, so check_site.py tells "kept on purpose, looked at today" from "not refreshed":
        # 2026-12-18, the publish check failed on "last refreshed 2026-12-14" while the file was short.)
        path = os.path.join(P.DATA, f"contacts_{year}.json")
        if os.path.exists(path):
            d = json.load(open(path))
            d["kept"] = {"checked": date.today().isoformat(), "since": (d.get("kept") or {}).get("since") or date.today().isoformat(),
                         "why": f"the General Court's file lists only {len(out['people'])} legislators"}
            json.dump(d, open(path, "w"), indent=1, ensure_ascii=False)
        return
    path = os.path.join(P.DATA, f"contacts_{year}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    comms = list(out["senateCommittees"].values()) + list(out["assemblyCommittees"].values())
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone), {len(out['senateCommittees'])} Senate and "
          f"{len(out['assemblyCommittees'])} House committees ({sum(1 for c in comms if c['chair'])} with a chair), "
          f"leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(int(sys.argv[1]))
    else:
        main(P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))
        # The next General Court, once fetch.py has its legislators file (from November of an election year): next_court().
        # (or, from its first day, the November results while that file still lists the last court's members: sitting())
        nxt = P.first_year(P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)) + 2
        if os.path.exists(os.path.join(P.DATA, str(nxt), "legislators.txt")) or os.path.exists(ELECTED.format(nxt - 1)):
            main(nxt)

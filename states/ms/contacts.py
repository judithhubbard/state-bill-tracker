#!/usr/bin/env python3
"""Mississippi's legislators and committees, written as data/ms/contacts_<year>.json in the shape build_data.py reads.

All from the member files states/ms/fetch.py saves in data/ms/members/ (the Legislature's bill status system; no web
pages): each member's name, district, party, email (the user name, with the domain the Legislature's own stylesheets add:
@house.ms.gov or @senate.ms.gov), Capitol, business and home phones, Capitol room and committees, with "C" for the chair
and "V" the vice chair. Seat ids "S:12", "H:110": one senator or representative a district (52 and 122). The member files
are the current members only, so the file is written for the current year. "dataName" is the member's author link
("anderson_(110th)"), which the bills' authors use.
Leaders: the Speaker (a member) and the Lieutenant Governor, who presides over the Senate, names its committees and refers
its bills, but isn't a senator: his phone and email are from his website (checked 2026-11-08).
Usage: python3 states/ms/contacts.py [year]   (default: the current year)
"""
import json, os, re, sys
from datetime import datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.ms import convert as C
from states.ms import profile as P

# What the House's own roster (billstatus.ls.state.ms.us/members/h_roster.pdf, a scan, Last-Modified 2026-07-20; read by
# eye 2026-11-30) gives for members whose member file leaves the field empty: six emails and three work phones ("Phone
# (W)"). Used only while the member file is empty. The other 19 representatives with no phone in their file have none in
# the roster either (most list only a room, "400 F").
ROSTER_FILL = {
    "aguirre": {"email": "saguirre@house.ms.gov"}, "barnett": {"email": "sbarnett@house.ms.gov"},
    "bell_(65th)": {"email": "cbell@house.ms.gov"}, "gibbs_(36th)": {"email": "kgibbs@house.ms.gov"},
    "horne": {"email": "shorne@house.ms.gov"}, "scott": {"email": "oscott@house.ms.gov"},
    "calvert": {"phones": [["Business", "(601) 485-2447"]]}, "hawkins": {"phones": [["Business", "(662) 563-2223"]]},
    "yates": {"phones": [["Business", "(601) 487-6997"]]},
}

SWITCHBOARD = "(601) 359-3770"

# Committees that aren't standing committees bills go to.
NOT_STANDING = re.compile(r"committee of the whole|joint|legislative budget|PEER|subcommittee", re.I)


def build(year):
    people, members = {}, {}
    for (h, sl), m in C.current_members().items():
        sid = f"{h}:{m['district']}"
        p = {
            "name": m["name"], "key": name_key(m["name"]), "id": sl,
            "party": {"R": "Republican", "D": "Democratic", "I": "Independent"}.get(m["party"], m["party"] or None),
            "email": m["email"], "form": None,
            "phone": m["phones"][0][1] if m["phones"] else None, "phones": m["phones"],
            # (The member's page on the Legislature's new site, 2026-12-10: the old XML files open as raw code in Chrome.)
            "url": f"https://billstatus.lbo.ms.gov/sessions/{year}/member-gallery/{h}?member={quote(sl)}",
            "image": None, "office": f"Room {m['room']}, New Capitol, Jackson" if m["room"] else "New Capitol, Jackson",
            "position": None, "places": ", ".join(m["counties"]), "dataName": sl,
        }
        fill = ROSTER_FILL.get(sl) if h == "H" else None
        if fill and not p["email"] and fill.get("email"):
            p["email"] = fill["email"]
        if fill and not p["phones"] and fill.get("phones"):
            p["phones"], p["phone"] = fill["phones"], fill["phones"][0][1]
        if not p["phones"]:
            # No number of the member's own anywhere official (member file, House roster): the Legislature's contact
            # page (legislature.ms.gov/contact/, read 2026-12-02) sends callers for senators and representatives during
            # the session to the Capitol switchboard. The contacts audit counts it as a shared line, not the member's own.
            p["phones"] = [["Capitol (switchboard, during session)", SWITCHBOARD]]
            p["phone"] = SWITCHBOARD
        if sid in people:  # two files claiming one seat (see C.DISTRICT_FIX): keep the first, and say so
            print(f"{sid} is claimed by {people[sid]['name']} and {p['name']}; kept {people[sid]['name']}", file=sys.stderr)
            continue
        people[sid] = p
        members[sid] = m
    comms = {"S": {}, "H": {}}
    for sid, m in members.items():
        h = sid[0]
        for name, officer in m["committees"]:
            if NOT_STANDING.search(name):
                continue
            c = comms[h].setdefault(committee_key(name), {"name": name, "chair": None, "viceChair": None,
                                                          "rankingMinority": None, "meets": None, "members": []})
            c["members"].append(people[sid]["name"])
            if officer == "C":
                c["chair"] = people[sid]["name"]
            elif officer == "V":
                c["viceChair"] = people[sid]["name"]
    for h in comms:
        for c in comms[h].values():
            c["members"] = sorted(set(c["members"]))
    now = year >= P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
    leaders = {}
    if now:
        name, role, _ = P.LEADERS["H"]
        hit = next((p for sid, p in people.items() if sid[0] == "H" and p["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders["H"] = {"name": hit["name"], "role": role}
        # The Lieutenant Governor: phone and email from his website's page footer, ltgovhosemann.ms.gov (checked 2026-11-08).
        name, role, _ = P.LEADERS["S"]
        leaders["S"] = {"name": name, "role": role, "title": "Lt. Gov.", "url": "https://ltgovhosemann.ms.gov/",
                        "email": "ltgov@senate.ms.gov", "phone": "(601) 359-3200", "phones": [["Capitol", "(601) 359-3200"]],
                        "form": "https://ltgovhosemann.ms.gov/contact/"}
        pro = next((p for sid, p in people.items() if sid[0] == "S" and p["key"] == name_key("Dean Kirby")), None)
        if pro:
            pro["position"] = "President Pro Tempore"
        spt = next((p for sid, p in people.items() if sid[0] == "H" and p["key"] == name_key("Manly Barton")), None)
        if spt:
            spt["position"] = "Speaker Pro Tempore"
    return {"session": year, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "people": people, "since": {}, "senateCommittees": comms["S"], "assemblyCommittees": comms["H"],
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


def roster_check(people):
    """Where the Senate's own roster (members/s_roster.txt, from s_roster.pdf: "Johnny L. DuPree   District 45 ...",
    "Vacant   District 34") and the seats disagree: a list of lines. The member files went stale in 2025 (convert.py's
    FORMER and ADDED); this says when they, or those corrections, need another look."""
    path = os.path.join(P.DATA, "members", "s_roster.txt")
    if not os.path.exists(path):
        return []
    roster = {}
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"(\S.*?)\s+District (\d+)\b", line)
        if m:
            roster[int(m.group(2))] = m.group(1).strip()
    if len(roster) < 45:  # not the layout this reads
        return [f"the Senate roster wasn't read ({len(roster)} districts)"]
    words = lambda s: {w for w in re.findall(r"[a-z]{3,}", s.lower().replace("-", " "))}
    out = []
    for d in range(1, 53):
        who, seat = roster.get(d), people.get(f"S:{d}")
        if who is None or (who == "Vacant") != (seat is None) or seat and not words(who) & words(seat["name"]):
            out.append(f"S:{d}: roster {who or 'missing'}, seat {seat['name'] if seat else 'vacant'}")
    return out


def main(year):
    out = build(year)
    for line in roster_check(out["people"]):
        print(f"Senate roster disagrees: {line}", file=sys.stderr)
    if len(out["people"]) < 160:
        raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
    path = os.path.join(P.DATA, f"contacts_{year}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    comms = list(out["senateCommittees"].values()) + list(out["assemblyCommittees"].values())
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone), {len(out['senateCommittees'])} Senate and "
          f"{len(out['assemblyCommittees'])} House committees ({sum(1 for c in comms if c['chair'])} with a chair), "
          f"leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))

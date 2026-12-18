#!/usr/bin/env python3
"""Vermont's legislators, written as data/vt/contacts_<session>.json in the shape build_data.py reads.

Since 2026-12-18 from the Legislature's own site only (states/vt/members.py; before, Open States' people CSV for who
holds each seat and LegiScan's person records for ids and phones):
- Who holds each seat, with party, district and town: /people/loadAll/<biennium>/House and /Senate (members who left,
  with a TerminationReason, are left out). The party as the Legislature writes it ("Progressive/Democrat" ->
  "Democratic/Progressive", counted with the Democrats; "Republican/Democrat" -> "Republican": members.py's party()).
- Email, phone, mailing address, photo and committees: each member's page, /people/single/<biennium>/<PersonID> (its
  legislative address, aarsenault@leg.state.vt.us; until the page is read, the address the list gives, if any). Many
  members' phone is the Sergeant at Arms' shared State House line, (802) 828-2228: shown as the State House's message
  line, since that's how the State House takes messages for members.
- "id" is the Legislature's PersonID, which convert.py's journal roll calls carry ("P37362"), so votes tie to seats;
  "legiscanId" is LegiScan's people_id where its saved copy names the same member (for the fallback, VT_SOURCE=legiscan).
- Seats: Vermont's districts have names, numbered alphabetically in data/vt/district_names.json (states/vt/towns.py).
  Most districts elect more than one member (Senate districts one to three, House districts one or two), so each member
  is "S:4a", "S:4b", "S:4c" or "H:37a", "H:37b" (New Jersey's scheme), in the order of their last names.
- Committees: the standing committees ("House Committee on Judiciary" -> "Judiciary") from the members' pages, with
  each chair and vice chair as the pages name them.
- Leaders: P.LEADERS (the Speaker and the President pro tempore), for the current session only.
Usage: python3 states/vt/contacts.py [session]
"""
import json, os, re, sys
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, HERE)
from fetch_contacts import committee_key, name_key
from states import legiscan_convert as L
from states.vt import members as M
from states.vt import profile as P

OFFICE = "State House, 115 State Street, Montpelier"
STATE_HOUSE = "(802) 828-2228"


def last(name):
    parts = [w for w in name_key(name).split() if w not in ("jr", "sr", "ii", "iii", "iv")]
    return parts[-1] if parts else ""


def phone(x):
    d = re.sub(r"\D", "", x or "")
    return f"({d[:3]}) {d[3:6]}-{d[6:10]}" if len(d) == 10 else None


def norm(d):
    """District names alike: "Chittenden South East", "Chittenden-Southeast", "Chittenden-Central District" ->
    "chittendensoutheast", "chittendencentral"."""
    d = re.sub(r"\s+District$", "", (d or "").strip(), flags=re.I)
    return re.sub(r"[^a-z0-9]", "", d.lower().replace("south east", "southeast"))


def legiscan_ids(session):
    """{(house, last name, first initial): LegiScan people_id} from LegiScan's saved copy of the session, if any."""
    folder = L.folders(P.DATA).get(session)
    out = {}
    for p in (L.people(folder) if folder else {}).values():
        h = L.person_house(p)
        if h:
            out.setdefault((h, last(p.get("name") or ""), (L.text(p.get("first_name")) or "?")[:1].lower()), p["people_id"])
            out.setdefault((h, last(p.get("name") or ""), ""), p["people_id"])
    return out


def committee_name(full):
    """"House Committee on Judiciary" -> ("H", "Judiciary"); joint and special committees -> None."""
    m = re.match(r"(House|Senate) Committee on (?:the )?(.+)$", full.strip())
    return ({"House": "H", "Senate": "S"}[m.group(1)], m.group(2).strip()) if m else None


def build(session):
    biennium = str(session + 1)
    members = [m for m in M.members(biennium) if not m["left"]]
    names = json.load(open(P.DISTRICT_NAMES_PATH))
    number = {h: {norm(n): int(i) for i, n in names[h].items()} for h in names}
    now = session >= P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
    ls = legiscan_ids(session)
    # The last file's email and phone for a member whose page isn't read yet (a new General Assembly's pages come over several
    # runs; until 2026-12-18 the file's emails were Open States'), by house and name.
    before = {}
    for sid, x in ((json.load(open(os.path.join(P.DATA, f"contacts_{session}.json"))) or {}).get("people") or {}).items() \
            if os.path.exists(os.path.join(P.DATA, f"contacts_{session}.json")) else ():
        before[(sid[0], last(x.get("name") or ""), (x.get("key") or " ")[0])] = x
        # (and by surname alone where it's the only one: "Rey Garofano" is "Golrang \"Rey\" Garofano" in the list)
        k = (sid[0], last(x.get("name") or ""), "")
        before[k] = None if k in before else x
    rows = []
    for m in members:
        d = number[m["house"]].get(norm(m["district"]))
        if not d:
            print("unknown district:", m["house"], m["district"], m["name"])
            continue
        rows.append((m["house"], d, m))
    rows.sort(key=lambda x: (x[0], x[1], name_key(x[2]["last"]).split()[-1] if name_key(x[2]["last"]) else ""))
    people, seen = {}, {}
    comms = {"S": {}, "H": {}}
    for h, d, m in rows:
        k = seen[(h, d)] = seen.get((h, d), -1) + 1
        sid = f"{h}:{d}{'abcdefgh'[k]}"
        prev = before.get((h, last(m["name"]), name_key(m["name"])[:1])) or before.get((h, last(m["name"]), "")) or {}
        tel = phone(m.get("phone")) or prev.get("phone")
        first = re.sub(r'^"|"$', "", m["first"].split()[0]) if m["first"] else ""
        lid = ls.get((h, last(m["last"]), first[:1].lower())) or ls.get((h, last(m["last"]), ""))
        people[sid] = {
            "name": m["name"], "key": name_key(m["name"]), "id": m["id"], "party": m["party"],
            **({"legiscanId": str(lid)} if lid else {}),
            "email": m.get("email") or prev.get("email") or m.get("ownEmail") or None, "form": None,
            "phone": tel, "phones": [["Phone", tel]] if tel else [],
            "url": m["url"], "image": None, "office": OFFICE if tel == STATE_HOUSE else prev.get("office"), "position": None,
            "places": names[h][str(d)], "dataName": m["name"], "town": m["town"],
        }
        for full, role in m.get("committees") or []:
            c = committee_name(full)
            if not c or c[0] != h:
                continue
            e = comms[h].setdefault(committee_key(c[1]), {"name": c[1], "chair": None, "viceChair": None,
                                                         "rankingMinority": None, "meets": None, "members": []})
            e["members"].append(m["name"])
            r = role.lower()
            if r == "chair":
                e["chair"] = m["name"]
            elif r in ("vice chair", "vice-chair"):
                e["viceChair"] = m["name"]
    for h in comms:
        for e in comms[h].values():
            e["members"].sort(key=lambda n: name_key(n).split()[-1])
    # A line many members share is the State House's message line (the House's Sergeant at Arms, the Senate's office).
    shared = {t for t in (x["phone"] for x in people.values()) if t and sum(1 for y in people.values() if y["phone"] == t) > 5}
    for x in people.values():
        if x["phone"] in shared:
            x["phones"] = [["State House (messages)", x["phone"]]]
            x["office"] = OFFICE
    leaders = {}
    for h, (name, role, _) in (P.LEADERS.items() if now else ()):
        hit = next((x for sid, x in people.items() if sid[0] == h and last(x["name"]) == last(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "ids": "legislature", "people": people, "since": {}, "senateCommittees": comms["S"], "assemblyCommittees": comms["H"],
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


def main(session):
    out = build(session)
    if len(out["people"]) < 150:
        raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    comms = list(out["senateCommittees"].values()) + list(out["assemblyCommittees"].values())
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone, {sum(1 for p in ppl if p.get('legiscanId'))} matched to "
          f"LegiScan's saved copy), {len(comms)} committees ({sum(1 for c in comms if c['chair'])} with a chair), "
          f"leaders {sorted(out['leaders'])}")


def default_session():
    """The newest biennium whose members are saved, as its first year (2025 for "2026")."""
    b = M.newest()
    return int(b) - 1 if b else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else default_session())

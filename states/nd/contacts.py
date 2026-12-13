#!/usr/bin/env python3
"""North Dakota's legislators and committees, written as data/nd/contacts_<session>.json in the shape build_data.py reads.

From what states/nd/fetch.py downloads, no other web pages:
- data/nd/<session>/members.json: each member's id (the roll calls use it), name ("Pyle, Brandy L."), house, party,
  district and biography page; only active members get a seat (convert.seats(): "S:12"; a district's two
  representatives "H:12a" and "H:12b", the subdistricts 4A/4B and 9A/9B each one).
- data/nd/members/<slug>.json: the biography page's phones (Home, Work, Cell; listed as the member gives them, each
  number once: a few give one number twice) and email. The slug is the members.json url's; the same person can have a
  page per spelling of their name ("jeff-a-hoverson" in 2023, "jeff-hoverson" in 2025), each read for its own assembly.
- committees.json: each house's standing committees and the joint committees of the special sessions, with their
  members (is_chair, is_vice_chair). Procedural committees (Rules, Delayed Bills, Employment ...) and the
  Appropriations divisions are left out (bills aren't referred to them).
- leaders.json: the leadership page's positions, for the current assembly only ("Majority Leader"; a position with an
  end date that has passed, "Effective 1/7/25 - 4/29/25", is dropped; "Effective 6/2/26" is kept).
- An assembly the API doesn't serve yet, with fetch.py's roster.json (the 70th, sitting from December 1, 2026): its
  members list and their biography pages (build_roster()).
Usage: python3 states/nd/contacts.py [session]   (default: every assembly downloaded)
"""
import json, os, re, sys
from datetime import date, datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.nd import convert as C
from states.nd import profile as P

PARTY = {"Republican": "Republican", "Democrat": "Democratic", "Democratic": "Democratic", "Democratic-NPL": "Democratic"}
PROCEDURAL = re.compile(r"^(?:Rules|Delayed Bills|Committees|Employment|Arrangements for|Correction and Revision)|Division$")


def phone(x):
    d = re.sub(r"\D", "", x or "")
    if len(d) == 11 and d[0] == "1":
        d = d[1:]
    return f"({d[:3]}) {d[3:6]}-{d[6:]}" if len(d) == 10 else None


def bio(url):
    slug = (url or "").rstrip("/").rsplit("/", 1)[-1]
    try:
        return json.load(open(os.path.join(P.DATA, "members", f"{slug}.json")))
    except (OSError, ValueError):
        return {}


def current_position(pos, today):
    """"Majority Leader" -> itself; "Minority Leader Effective 1/3/23 - 4/30/23" -> None once it's past; "... Effective
    after 4/30/23" / "Effective 6/2/26" -> the position, once started; "Effective through 4/9/25" -> None after it."""
    pos = C.text(pos)
    m = re.match(r"(.+?)\s+Effective\s+(.*)$", pos)
    if not m:
        return pos or None
    role, when = m.group(1), m.group(2)
    ds = [datetime.strptime(x, "%m/%d/%y").date() for x in re.findall(r"\d{1,2}/\d{1,2}/\d{2}", when)]
    if re.match(r"through", when) and ds and today > ds[0]:
        return None
    if " - " in when and len(ds) == 2 and today > ds[1]:
        return None
    if ds and today < ds[0] and not re.match(r"through", when):
        return None
    return role


KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emails.json")


def email_of(url, b):
    """A member's published address. In December 2026 the biography pages began hiding addresses from programs
    ("[email protected]"): those read before are kept in emails.json, by the page's name. None for a member with neither."""
    e = C.text(b.get("email")) or ""
    if re.fullmatch(r"[^\s@]+@[^\s@]+\.\w+", e):
        return e
    slug = re.search(r"/biography/([^/?#]+)", url or "")
    with open(KEPT, encoding="utf-8") as f:
        return json.load(f).get(slug.group(1)) if slug else None


def build(session):
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date()
    now = session >= P.session_of(today.year)  # positions are named for the current assembly only
    seats = C.seats(session)
    people = {}
    # Terms end November 30 of the assembly's second year (the new terms begin December 1: N.D. Const. art. IV, § 7),
    # and the biography pages of members leaving then lose their contact fields (2026-12-01: 27 members, "House
    # 2020-26"). A member of that assembly whose page, read since, has no email or phone left office then: marked
    # "left" (tools/contacts_audit.py counts them as turnover, not as lost contacts).
    end = date(session + 1, 11, 30)
    reads = json.load(open(os.path.join(P.DATA, "bios.json"))) if os.path.exists(os.path.join(P.DATA, "bios.json")) else {}
    for m in C.load(session, "members"):
        sid = seats.get(m.get("id"))
        if not sid:
            continue
        name = C.person(m["name"])
        b = bio(m.get("url"))
        phones, seen = [], set()
        for label in ("Cell", "Home", "Work"):
            ph = phone((b.get("phones") or {}).get(label))
            if ph and ph not in seen:
                seen.add(ph)
                phones.append([label, ph])
        people[sid] = {
            "name": name, "key": name_key(name), "id": m.get("id"), "party": PARTY.get(m.get("party"), m.get("party") or ""),
            "email": email_of(m.get("url"), b), "form": None,
            "phone": phones[0][1] if phones else None, "phones": phones,
            "url": m.get("url"), "image": b.get("photo") or None, "office": None,
            "position": None, "places": "", "dataName": name,
        }
        slug = (m.get("url") or "").rstrip("/").rsplit("/", 1)[-1]
        if today > end and "@" not in (b.get("email") or "") and "protected" not in (b.get("email") or "") and not phones and (reads.get(slug, {}).get("read") or "") > end.isoformat():
            people[sid]["left"] = end.isoformat()
            people[sid]["email"] = None  # (an office address they no longer have)
    comms = {"S": {}, "H": {}}
    for c in C.load(session, "committees"):
        h = C.CHAMBER.get(c.get("chamber"))
        name = C.text(c.get("name"))
        if h not in comms or c.get("type") not in ("Standing", "Procedural") or PROCEDURAL.search(name):
            continue
        ms = [x for x in c.get("members") or [] if C.CHAMBER.get(x.get("chamber")) == h]
        chairs = [C.person(x["name"]) for x in ms if x.get("is_chair")]
        vice = [C.person(x["name"]) for x in ms if x.get("is_vice_chair")]
        comms[h][committee_key(name)] = {"name": name, "chair": chairs[0] if chairs else None, "coChairs": chairs[1:],
                                         "viceChair": vice[0] if vice else None, "meets": None,
                                         "members": sorted({C.person(x["name"]) for x in ms})}
    leaders = {}
    if now:
        for l in C.load(session, "leaders"):
            pos = current_position(l.get("position"), today)
            h = C.CHAMBER.get(l.get("chamber"))
            if not pos or not h:
                continue
            hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(l.get("name"))), None)
            if hit:
                hit["position"] = pos if not hit["position"] else f"{hit['position']}; {pos}"
        for h, (name, role, _) in P.LEADERS.items():
            hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(name)), None)
            if hit:
                leaders[h] = {"name": hit["name"], "role": role}
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "people": people, "since": {}, "senateCommittees": comms["S"], "assemblyCommittees": comms["H"],
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


def roster_sessions():
    """Assemblies with a members list (fetch.py's roster(): the next assembly's, read from its "Members by District"
    page) and no API files yet."""
    return sorted(int(f) for f in os.listdir(P.DATA) if re.fullmatch(r"\d{4}", f)
                  and os.path.exists(os.path.join(P.DATA, f, "roster.json"))
                  and not os.path.exists(os.path.join(P.DATA, f, "members.json")))


def build_roster(session):
    """An assembly's contacts from its members list (roster.json) and the members' biography pages, before the API
    lists it: North Dakota's 70th Assembly, whose members took office December 1, 2026 (N.D. Const. art. IV, sec. 7),
    while the API still served only the 69th. Seats as convert.seats() gives them (a district's two representatives by
    name, the subdistricts 4A/4B and 9A/9B each one). Committees aren't assigned until the organizational session, and
    the API brings them with the assembly's files: none here. The leadership page's positions (leaders.json) and the
    profile's LEADERS as in build()."""
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date()
    members = json.load(open(os.path.join(P.DATA, str(session), "roster.json"))).get("members") or []
    people, house = {}, {}
    for m in members:
        h = "S" if m.get("chamber") == "Senate" else "H"
        dm = re.fullmatch(r"(\d+)([AB]?)", m.get("district") or "")
        if not dm:
            continue
        name = C.text(m["name"])
        if h == "S":
            sid = f"S:{int(dm.group(1))}"
        else:
            house.setdefault(int(dm.group(1)), []).append((dm.group(2), name, m))
            continue
        people[sid] = (name, m)
    for d, xs in house.items():
        xs.sort(key=lambda x: (x[0], x[1]))
        for i, (sub, name, m) in enumerate(xs):
            people[f"H:{d}{sub.lower() if sub else 'abcdefg'[i]}"] = (name, m)
    out = {}
    for sid, (name, m) in people.items():
        b = bio(m.get("url"))
        phones, seen = [], set()
        for label in ("Cell", "Home", "Work"):
            ph = phone((b.get("phones") or {}).get(label))
            if ph and ph not in seen:
                seen.add(ph)
                phones.append([label, ph])
        out[sid] = {
            "name": name, "key": name_key(name), "id": m.get("slug"), "party": PARTY.get(m.get("party"), m.get("party") or ""),
            "email": email_of(m.get("url"), b), "form": None,
            "phone": phones[0][1] if phones else None, "phones": phones,
            "url": m.get("url"), "image": b.get("photo") or m.get("photo") or None, "office": None,
            "position": None, "places": "", "dataName": name,
        }
    leaders = {}
    for l in C.load(session, "leaders") or []:
        pos = current_position(l.get("position"), today)
        h = C.CHAMBER.get(l.get("chamber"))
        hit = next((p for sid, p in out.items() if h and sid[0] == h and p["key"] == name_key(l.get("name"))), None)
        if pos and hit:
            hit["position"] = pos if not hit["position"] else f"{hit['position']}; {pos}"
    for h, (name, role, _) in P.LEADERS.items():
        hit = next((p for sid, p in out.items() if sid[0] == h and p["key"] == name_key(name)), None)
        if hit:
            leaders[h] = {"name": hit["name"], "role": role}
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "people": out, "since": {}, "senateCommittees": {}, "assemblyCommittees": {},
            "leaders": leaders, "assemblyMembers": {}, "kept": [], "source": "members list"}


def main(session):
    out = build_roster(session) if session in roster_sessions() else build(session)
    if len(out["people"]) < 120:
        raise SystemExit(f"{session}: only {len(out['people'])} legislators; kept the last contacts")
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    comms = list(out["senateCommittees"].values()) + list(out["assemblyCommittees"].values())
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone), {len(out['senateCommittees'])} Senate and "
          f"{len(out['assemblyCommittees'])} House committees ({sum(1 for c in comms if c['chair'])} with a chair), "
          f"leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    # (An assembly the API lists with its members but no bills yet counts too: the 70th from 2026-12-08, whose
    # contacts otherwise stopped refreshing.)
    api = [int(f) for f in os.listdir(P.DATA) if re.fullmatch(r"\d{4}", f) and os.path.exists(os.path.join(P.DATA, f, "members.json"))]
    for s in ([int(sys.argv[1])] if len(sys.argv) > 1 else sorted(set(C.sessions()) | set(roster_sessions()) | set(api))):
        try:
            main(s)
        except SystemExit as e:
            if s in C.sessions() or s in roster_sessions():
                raise
            print(e, flush=True)  # (members only, too few yet: the last contacts stay)

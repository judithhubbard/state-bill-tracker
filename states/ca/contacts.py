#!/usr/bin/env python3
"""California's legislators, committees and leaders, from the two houses' own websites, written as
data/ca/contacts_<session>.json in the shape build_data.py reads (as states/va/contacts.py writes).

- Senate: the senator list (www.senate.ca.gov/senators: district, party, Capitol and district offices with phones,
  contact form, website), each standing committee's members page (marked "(Chair)"), and the leadership page.
- Assembly: the member list (the Assembly's member-data API: name, district, party), each member's page (phones,
  website, contact form) and committees (the same API), and the leadership page.
Each member is tied to the name the Legislature's database uses for them (LEGISLATOR_TBL, by district), so bills
and votes find their seat. Seat ids are "S:21" and "A:30".
A Legislature elected in November takes office the first Monday of December (2027-28's on December 7, 2026): once the
results are in (elected_<year>.json, states/ca/elected.py), main() writes the next session's file (contacts_2027.json)
instead, so the last session's file keeps the members who sponsored and voted on its bills: from the houses' sites
when they list the new members, else from the results and the holdover senators (sitting()) from that day on.
Usage: python3 states/ca/contacts.py [session]
"""
import html, json, os, re, subprocess, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.ca import profile as P
from states.ca.convert import committees, rows

SENATE = "https://www.senate.ca.gov"
ASSEMBLY = "https://www.assembly.ca.gov"
API = "https://webapi.assembly.ca.gov/member-data/api/v1/members"
FORM = "https://lcmspubcontact.lc.ca.gov/PublicLCMS/ContactPopup.php?district={}&inframe=N"
PARTY = {"D": "Democratic", "R": "Republican", "I": "Independent"}


def get(url):
    # curl: the Legislature's servers turn away Python's default client.
    for attempt in range(3):
        r = subprocess.run(["curl", "-sSfL", "--max-time", "60", url], capture_output=True)
        if r.returncode == 0:
            time.sleep(0.3)
            return r.stdout.decode("utf-8", "replace")
        time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{url}: {r.stderr.decode(errors='replace').strip()}")


def text(h):
    h = re.sub(r"(?is)<(script|style).*?</\1>", "", h)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", h))).strip()


def flip(name):
    """"Aguiar-Curry, Cecilia M." -> "Cecilia M. Aguiar-Curry"."""
    parts = [p.strip() for p in name.split(",")]
    return " ".join([parts[1], parts[0]] + parts[2:]) if len(parts) > 1 else name


def phone_of(s):
    m = re.search(r"\(\d{3}\) ?\d{3}-\d{4}", s or "")
    return m.group(0).replace(") ", ")").replace(")", ") ") if m else None


def data_names(session):
    """Seat -> the name the database uses ("A:30" -> "Addis"), for the current members."""
    out = {}
    for r in rows(session, "LEGISLATOR"):
        if r[3] in ("A", "S") and r[4] and r[13] != "N" and r[15] != "N":
            out[f"{r[3]}:{int(r[0][2:])}"] = r[4]
    return out


def senate(session):
    page = get(f"{SENATE}/senators")
    people = {}
    for card in re.split(r'<div class="page-members__member"', page)[1:]:
        d = re.search(r'data-district="(\d+)"', card)
        name = re.search(r'<h3 class="member__name"[^>]*>([^<]+)</h3>', card)
        if not (d and name) or "Vacant" in name.group(1):
            continue
        d = int(d.group(1))
        party = re.search(r'data-party="([DRI])"', card)
        home = re.search(r'href="([^"]+)"[^>]*>Homepage<', card)
        img = re.search(r'data-src="([^"]+)"', card)
        offices = re.findall(r'<h4 class="member__office-title">([^<]+)</h4>\s*<p class="member__address">([^<]+)</p>', card)
        phones = []
        for title, addr in offices:
            n = phone_of(addr)
            if n:
                town = "Capitol" if "Capitol" in title else (re.search(r",\s*([A-Za-z .]+), CA \d{5}", addr) or [None, "District"])[1].strip()
                phones.append([town, n])
        people[f"S:{d}"] = {
            "name": html.unescape(name.group(1)).strip(), "id": f"SD{d:02d}",
            "party": PARTY.get(party.group(1) if party else "", ""), "email": None, "form": FORM.format(f"SD{d:02d}"),
            "phone": phones[0][1] if phones else None, "phones": phones,
            "url": home.group(1) if home else None,
            "image": (SENATE + img.group(1)) if img and img.group(1).startswith("/") else None,
            "office": html.unescape(offices[0][1]).split(";")[0].strip() if offices else "", "position": None, "places": "",
        }
    # Each standing committee's members page.
    comm_page = get(f"{SENATE}/committees")
    i = comm_page.find('id="Standing-Committees-header"')
    j = comm_page.find("<h2", i + 10)
    by_district = {int(k[2:]): p["name"] for k, p in people.items()}
    comms = {}
    for url, cname in re.findall(r'<a\s+href="(https?://[a-z0-9]+\.senate\.ca\.gov/?)">([^<]+)</a>', comm_page[i:j]):
        cname = html.unescape(cname).strip()
        try:
            members = text(get(url.rstrip("/") + "/members"))
        except RuntimeError as e:
            print(f"  {cname}: {e}", file=sys.stderr)
            continue
        on, chair = [], None
        for who, role, d in re.findall(r"([A-Z][\w.'’ -]+?) (?:\((Chair|Vice Chair)\) )?(?:Dem|Rep|Ind) - (\d+)", members):
            n = by_district.get(int(d))
            if n and n not in on:
                on.append(n)
                if role == "Chair":
                    chair = n
        comms[committee_key(cname)] = {"name": cname, "chair": chair, "meets": None, "members": sorted(on)}
    lead = text(get(f"{SENATE}/leadership"))
    leaders = {}
    m = re.search(r"President pro Tempore District (\d+)", lead)
    if m and f"S:{int(m.group(1))}" in people:
        people[f"S:{int(m.group(1))}"]["position"] = "Senate President pro Tempore"
        leaders["S"] = {"name": people[f"S:{int(m.group(1))}"]["name"], "role": "Senate President pro Tempore"}
    m = re.search(r"Majority Floor Leader District (\d+)", lead)
    if m and f"S:{int(m.group(1))}" in people:
        people[f"S:{int(m.group(1))}"]["position"] = "Senate Majority Leader"
    m = re.search(r"Minority Leader District (\d+)", lead)
    if m and f"S:{int(m.group(1))}" in people:
        people[f"S:{int(m.group(1))}"]["position"] = "Senate Minority Leader"
    return people, comms, leaders


def assembly(session):
    listing = get(API)
    people, roles = {}, {}
    for card in re.split(r'<li class="members-list__member"', listing)[1:]:
        name = re.search(r'data-name="([^"]+)"', card)
        d = re.search(r'data-district="(\d+)"', card)
        if not (name and d) or "Vacant" in name.group(1):
            continue
        d = int(d.group(1))
        party = re.search(r'data-party="(\w+)"', card)
        img = re.search(r'<img src="([^"]+)"', card)
        page = get(f"{ASSEMBLY}/assemblymembers/{d:02d}")
        site = re.search(r'href="(https?://(?:a|ad)\d+\.asm[dr]c\.org/?)"', page)
        # Office cards: a heading (the town), the address, and a phone.
        phones = []
        for sec, body in re.findall(r"<h2[^>]*>(Capitol Offices|District Offices)</h2>(.*?)</section>", page, re.S):
            for town, n in re.findall(r'card-header">([^<]+)</h3>.*?card-phone">\s*([^<]+?)\s*</p>', body, re.S):
                ph = ["Capitol" if sec.startswith("Capitol") else html.unescape(town).strip(), phone_of(n) or n]
                if ph not in phones:
                    phones.append(ph)
        try:
            roles[d] = get(f"{API}/{d}/committees")
        except RuntimeError:
            roles[d] = ""
        people[f"A:{d}"] = {
            "name": flip(html.unescape(name.group(1))), "id": f"AD{d:02d}",
            "party": {"Democrat": "Democratic", "Republican": "Republican"}.get(party.group(1) if party else "", "Independent" if party else ""),
            "email": None, "form": FORM.format(f"AD{d:02d}"),
            "phone": phones[0][1] if phones else None, "phones": phones,
            "url": site.group(1) if site else f"{ASSEMBLY}/assemblymembers/{d:02d}",
            "image": img.group(1) if img else None, "office": "", "position": None, "places": "",
        }
    # Standing committees and each member's role on them.
    comms = {}
    for d, frag in roles.items():
        std = re.search(r"Standing Committees</h3>(.*?)</section>", frag, re.S)
        for role, cname in re.findall(r"<p>\s*([^<]+?)\s*</p>\s*<a [^>]*>([^<]+)</a>", std.group(1) if std else ""):
            cname = html.unescape(cname).strip()
            c = comms.setdefault(committee_key(cname), {"name": cname, "chair": None, "meets": None, "members": []})
            c["members"].append(people[f"A:{d}"]["name"])
            if role == "Chair":
                c["chair"] = people[f"A:{d}"]["name"]
    for c in comms.values():
        c["members"].sort()
    lead = text(get(f"{ASSEMBLY}/assemblymembers/leadership"))
    leaders = {}
    m = re.search(r"Speaker: Honorable ([^:]+?) Speaker pro Tempore", lead)
    if m:
        who = next((k for k, p in people.items() if name_key(p["name"]).split()[-1] == name_key(m.group(1)).split()[-1]
                    and name_key(p["name"]).split()[0] == name_key(m.group(1)).split()[0]), None)
        if who:
            people[who]["position"] = "Assembly Speaker"
            leaders["A"] = {"name": people[who]["name"], "role": "Assembly Speaker"}
    return people, comms, leaders


def build(session):
    names = data_names(session)
    s_people, s_comms, s_lead = senate(session)
    a_people, a_comms, a_lead = assembly(session)
    people = {**s_people, **a_people}
    for sid, p in people.items():
        # Degrees aren't part of the name ("Dr. Darshana R. Patel", "Akilah Weber Pierson, M.D.").
        p["name"] = re.sub(r"^Dr\.\s+|,?\s+(?:M\.D\.|Ph\.D\.|Ed\.D\.|J\.D\.)$", "", p["name"]).strip()
        p["key"] = name_key(p["name"])
        p["dataName"] = names.get(sid)
    # The committees the bills name (LOCATION_CODE_TBL) should match the sites' names.
    known = {committee_key(n) for h, n in committees(session).values()}
    for c in list(s_comms) + list(a_comms) if known else ():  # (a session with no tables yet: nothing to compare)
        if c not in known:
            print(f"  committee not in the bill data: {(s_comms.get(c) or a_comms.get(c))['name']}", file=sys.stderr)
    return {
        "session": session,
        "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M PT"),
        "people": people, "since": {},
        "senateCommittees": s_comms, "assemblyCommittees": a_comms, "leaders": {**s_lead, **a_lead},
        "assemblyMembers": {}, "kept": [],
    }


ELECTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "elected_{}.json")
FROM_RESULTS = "the November 2026 results (Wikipedia and a client alert; states/ca/elected.py) and the holdover senators"


def elected(session):
    """The winners of the November election before a session (states/ca/elected.py writes elected_2026.json for
    2027-28), {} when there's no file."""
    try:
        return json.load(open(ELECTED.format(session - 1), encoding="utf-8"))["seats"]
    except (OSError, ValueError, KeyError):
        return {}


def listed():
    """{seat: name} on the two houses' member lists now (two pages: the senators page and the Assembly's list)."""
    names = {}
    for card in re.split(r'<div class="page-members__member"', get(f"{SENATE}/senators"))[1:]:
        d = re.search(r'data-district="(\d+)"', card)
        name = re.search(r'<h3 class="member__name"[^>]*>([^<]+)</h3>', card)
        if d and name and "Vacant" not in name.group(1):
            names[f"S:{int(d.group(1))}"] = html.unescape(name.group(1)).strip()
    for card in re.split(r'<li class="members-list__member"', get(API))[1:]:
        name = re.search(r'data-name="([^"]+)"', card)
        d = re.search(r'data-district="(\d+)"', card)
        if name and d and "Vacant" not in name.group(1):
            names[f"A:{int(d.group(1))}"] = flip(html.unescape(name.group(1)))
    return names


def stale(session, names):
    """Whether either house's list still lacks the members elected for the session: fewer than 9 in 10 of that house's
    elected seats held by someone of the same name."""
    from states import seated
    results = elected(session)
    for h in ("A", "S"):
        up = [sid for sid in results if sid[0] == h]
        same = sum(1 for sid in up if seated.same_person(names.get(sid, ""), results[sid]["name"]))
        if same < 0.9 * len(up):
            return True
    return False


def last_people(session):
    from states import seated
    return seated.load_people(os.path.join(P.DATA, f"contacts_{session - 2}.json"))


def tie_names(people, session, before):
    """dataName for a session's file: the session's own tables (LEGISLATOR_TBL) once it has them, else the last file's
    for the same person (a member who moved house too: Connolly, Soria, Valencia in 2026); None for a new member until
    the tables name them."""
    from states import seated
    names = data_names(session)
    by_key = {p.get("key"): p for p in before.values()}
    for sid, p in people.items():
        old = before.get(sid) if seated.same_person((before.get(sid) or {}).get("name", ""), p["name"]) else None
        old = old or by_key.get(p.get("key")) or {}
        p["dataName"] = names.get(sid) if names else old.get("dataName")


def sitting(session):
    """The members elected in November, in office from the first Monday of December (balance.py's TAKE_OFFICE_EARLY),
    while the houses' sites still list the last Legislature's: elected_<year>.json's winners and the senators whose
    seats weren't up (the odd-numbered seats in 2026) from the last contacts file. Returning members keep that file's
    name, dataName, phones, offices and post (seated.merge()); new members have a name, seat and party only."""
    from states import seated
    before = last_people(session)
    results = elected(session)
    seats = {}
    for sid, r in results.items():
        old = before.get(sid) or {}
        seats[sid] = {"name": r["name"], "party": r["party"],
                      "position": old.get("position") if seated.same_person(old.get("name", ""), r["name"]) else None}
    for sid, p in before.items():
        if sid[0] == "S" and sid not in seats:  # the holdover senators
            seats[sid] = {"name": p["name"], "party": p.get("party"), "position": p.get("position")}
    if len(seats) < 115:
        raise SystemExit(f"{session}: only {len(seats)} members from the election results; kept the last contacts")
    people = seated.merge(seats, before)
    for sid, p in people.items():
        # Each seat's id and contact form go with the seat (a new member's form reaches their office); a member who
        # moved house (an Assemblymember elected to the Senate) keeps nothing of the old office's.
        seat = f"{'SD' if sid[0] == 'S' else 'AD'}{int(sid[2:]):02d}"
        if p.get("id") and p["id"] != seat:
            p.update(phone=None, phones=[], url=None, office=None, image=None)
        p["id"], p["form"] = seat, FORM.format(seat)
    tie_names(people, session, before)
    leaders = {}
    for sid, p in people.items():
        if p.get("position") in ("Assembly Speaker", "Senate President pro Tempore"):
            leaders[sid[0]] = {"name": p["name"], "role": p["position"]}
    return seated.write(os.path.join(P.DATA, f"contacts_{session}.json"), session, people, P.TIMEZONE, leaders,
                        FROM_RESULTS)


def fill_unlisted(people, session):
    """A seat the November results fill that a house's list still shows as vacant (the Assembly's list had District 32
    "Vacant" on 2026-12-08 though David Couch, elected unopposed, took office on December 7): the winner from
    elected_<year>.json with a name, seat and party, as sitting() writes a new member, until the list names someone."""
    from states import seated
    before = last_people(session)
    for sid, r in elected(session).items():
        if sid in people:
            continue
        seat = f"{'SD' if sid[0] == 'S' else 'AD'}{int(sid[2:]):02d}"
        p = seated.merge({sid: {"name": r["name"], "party": r["party"]}}, before)[sid]
        if p.get("id") and p["id"] != seat:
            p.update(phone=None, phones=[], url=None, office=None, image=None)
        p["id"], p["form"] = seat, FORM.format(seat)
        people[sid] = p
        print(f"  {sid}: not on the house's list yet; {r['name']} ({r['party']}) from the election results",
              file=sys.stderr)


def main(session):
    nxt = session + 2
    if elected(nxt):
        # A Legislature elected in November: its own file from the day the sites list it, or from the day it takes
        # office (from the results while the sites still list the outgoing members); the last session's file keeps
        # who sponsored and voted on its bills.
        import balance
        today = datetime.now(ZoneInfo(P.TIMEZONE)).date()
        names = listed()
        if not stale(nxt, names):
            out = build(nxt)
            fill_unlisted(out["people"], nxt)
            tie_names(out["people"], nxt, last_people(nxt))
            session = nxt
        elif balance.in_office_from("ca", nxt) <= today:
            path = os.path.join(P.DATA, f"contacts_{nxt}.json")
            try:
                done = json.load(open(path))
                if done.get("source") == FROM_RESULTS and done.get("fetched", "").startswith(today.isoformat()):
                    print(f"contacts_{nxt}.json: the houses' lists still name the outgoing members; written from the "
                          f"results today already")
                    return
            except (OSError, ValueError):
                pass
            sitting(nxt)
            return
        else:
            out = build(session)
    else:
        out = build(session)
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['phone'])} with a phone, "
          f"{sum(1 for p in ppl if p['party'])} with party, {sum(1 for p in ppl if p['dataName'])} tied to the bill data), "
          f"{len(out['senateCommittees'])} Senate and {len(out['assemblyCommittees'])} Assembly committees "
          f"({sum(1 for c in list(out['senateCommittees'].values()) + list(out['assemblyCommittees'].values()) if c['chair'])} with a chair)")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))

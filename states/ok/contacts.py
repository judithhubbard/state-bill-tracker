#!/usr/bin/env python3
"""Oklahoma's legislators, written as data/ok/contacts_<session>.json in the shape build_data.py reads.

- A Legislature sworn in last November (sitting()): the House's members from okhouse.gov and the Senate's from
  accessible.oksenate.gov, with party, page, photo, Capitol phone and room; emails as below.
- Who holds each seat now, with party and email: Open States' public-domain list of current legislators
  (the people repository on GitHub, openstates_people.py; the last copy when the download fails). LegiScan's people for the session
  (data/ok/legiscan/<id>/people/, CC BY 4.0) include members who left; Open States says who serves now.
- Ids, phones and offices: LegiScan's person record for the same seat and last name ("id" is LegiScan's people_id, which
  the roll calls use; phones are each member's Capitol line, offices their State Capitol room). A member LegiScan
  doesn't list yet keeps the last session's id, phone and office when the last contacts file has the same person in the
  same seat (2027's LegiScan people, November 2026, had phones for 7 of 146), else Open States' email with no phone.
- Seat ids "S:18", "H:75" (one member a district in each house: 48 Senate and 101 House districts, which differ).
- Committees: none. Neither LegiScan nor Open States has committee members or chairs, and the Legislature's site
  (oklegislature.gov) asks automated readers not to read it.
- Leaders: P.LEADERS (the Speaker and the Senate's President Pro Tempore), for the current session only.
Usage: python3 states/ok/contacts.py [session]
"""
import csv, html, json, os, re, sys, time, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, HERE)
from fetch_contacts import name_key
import openstates_people as OP
from states import legiscan_convert as L
from states.seated import agreed, legiscan_emails
from states.ok import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
OFFICE = "State Capitol, 2300 N. Lincoln Blvd., Oklahoma City"


def get(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
                return r.read()
        except Exception:
            time.sleep(10 * (attempt + 1))
    return None


def open_states():
    path = os.path.join(P.DATA, "openstates_people.csv")
    body = OP.download("ok")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
    if body and body.startswith(b"id,"):
        os.makedirs(P.DATA, exist_ok=True)
        with open(path, "wb") as f:
            f.write(body)
    try:
        return list(csv.DictReader(open(path, encoding="utf-8")))
    except OSError:
        return []


def last(name):
    parts = [w for w in name_key(name).split() if w not in ("jr", "sr", "ii", "iii", "iv")]
    return parts[-1] if parts else ""


def phone(x):
    d = re.sub(r"\D", "", x or "")
    return f"({d[:3]}) {d[3:6]}-{d[6:10]}" if len(d) == 10 else None


def room(p):
    """"2300 N. Lincoln Blvd., Room 406" -> "State Capitol, Room 406, Oklahoma City"."""
    a = L.text(((p.get("bio") or {}).get("capitol_address") or {}).get("address1"))
    m = re.search(r"\b(?:Room|Rm\.?)\s*(\w+)", a)
    return f"State Capitol, Room {m.group(1)}, Oklahoma City" if m else OFFICE


def build(session):
    from states.ok.convert import RULES
    # (Ids from the source the bills are built from, profile.py's SOURCE, so the roll calls' voters find their seats;
    # phones, offices and biography links from LegiScan's people while its copy of the session is here.)
    def seats(folder):
        out = {}
        for p in L.people(folder).values():
            h, d = L.person_house(p), L.district_of(p)
            if h and d:
                out.setdefault(f"{h}:{d}", []).append(p)
        return out
    by_seat = seats(RULES.session_folders()[session])
    kept = RULES.legiscan_folders().get(session)
    # (A session built from Open States' files: each seat's id is Open States' own, from its people file, so members
    # who haven't filed a bill yet have theirs.)
    ocd = RULES.session_folders()[session] != kept
    ls_seat = seats(kept) if kept else {}
    now = session >= P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
    # The last session's contacts: a session's LegiScan people come with its first prefiled bills, before most members
    # have a record there (2027's, November 2026: 7 of 146 with a phone), so a member in the same seat keeps the last
    # copy's id, phones and office until LegiScan has them (as Tennessee's).
    older = sorted(int(m.group(1)) for f in os.listdir(P.DATA) if (m := re.fullmatch(r"contacts_(\d{4})\.json", f))
                   and int(m.group(1)) < session)
    try:
        before = json.load(open(os.path.join(P.DATA, f"contacts_{older[-1]}.json"), encoding="utf-8"))["people"] if older else {}
    except (OSError, ValueError, KeyError):
        before = {}
    people = {}
    for o in open_states():
        if not (o.get("current_district") or "").isdigit():
            continue
        h = "S" if o["current_chamber"] == "upper" else "H"
        sid = f"{h}:{int(o['current_district'])}"
        # The same last name, else a shared name word ("Arturo Alonso" is LegiScan's "Arturo Alonso-Sandoval").
        words = lambda n: set(name_key(n).replace("-", " ").split()) - {"jr", "sr", "ii", "iii", "iv"}
        find = lambda ps: next((x for x in ps if last(x["name"]) == last(o["name"])), None) or \
            next((x for x in ps if len(words(x["name"]) & words(o["name"])) >= 2), None)
        p = find(by_seat.get(sid, [])) or {}
        q = p if p.get("bio") else find(ls_seat.get(sid, [])) or {}
        social = (q.get("bio") or {}).get("social") or {}
        tel = phone(social.get("capitol_phone"))
        party = o.get("current_party") or {"D": "Democratic", "R": "Republican"}.get(p.get("party"), "")
        people[sid] = {
            "name": L.text(o["name"]), "key": name_key(o["name"]), "id": (o.get("id") or "") if ocd else str(p.get("people_id") or ""), "party": party,
            # (Only where Open States' and LegiScan's agree: seated.agreed(), the owner's rule of 2026-12-30. The House's
            # come from its own pages below; a senator without both gets their Senate page, which has a contact form.)
            "email": agreed(o.get("email"), social.get("email")), "form": None,
            "phone": tel, "phones": [["Capitol", tel]] if tel else [],
            "url": next((u for u in (o.get("links") or "").split(";") if re.search(r"okhouse\.gov|oksenate\.gov", u)), None)
                   or social.get("biography") or None,
            "image": None, "office": room(q) if tel else None, "position": None, "places": "",
            "dataName": L.text(p.get("name") or o["name"]),
        }
        last_copy = before.get(sid) or {}
        if last_copy.get("key") == people[sid]["key"]:
            x = people[sid]
            x["id"] = x["id"] or ("" if ocd else last_copy.get("id") or "")
            if not x["phone"] and last_copy.get("phone"):
                x["phone"], x["phones"], x["office"] = last_copy["phone"], last_copy.get("phones") or [], last_copy.get("office")
    leaders = {}
    for h, (name, role, _) in (P.LEADERS.items() if now else ()):
        hit = next((x for sid, x in people.items() if sid[0] == h and x["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "people": people, "since": {}, "senateCommittees": {}, "assemblyCommittees": {},
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


HOUSE = "https://www.okhouse.gov"
HOUSE_PAGES = os.path.join(P.DATA, "house_pages.json")


def next_data(body):
    m = re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', body or b"", re.S)
    try:
        return json.loads(m.group(1))["props"]["pageProps"] if m else None
    except (ValueError, KeyError):
        return None


def house_members():
    """The House's members now, from okhouse.gov's Representatives page (no robots.txt; a Next.js page whose data is in
    the page: each member's slug, name, district, party and title, "Representative-Elect" for the 61st Legislature's
    new members sworn in November 17, 2026), and each new member's own page for email, Capitol phone and room (kept in
    data/ok/house_pages.json; read once a week). {sid: {name, party, email, phone, office, url, position}} or {}."""
    from datetime import date
    data = next_data(get(f"{HOUSE}/representatives"))
    members = {}

    def walk(x):
        if isinstance(x, dict):
            if x.get("__typename") == "Member" and x.get("slug") and "district" in x:
                d = (((x.get("district") or {}).get("data") or {}).get("attributes") or {}).get("number")
                party = (((x.get("party") or {}).get("data") or {}).get("attributes") or {}).get("name")
                lead = [(((l.get("attributes") or {}).get("labelRole") or {}).get("data") or {}).get("attributes", {}).get("name")
                        for l in ((x.get("leaderships") or {}).get("data") or [])]
                if d:
                    members[x["slug"]] = {"district": int(d), "first": x.get("firstName"), "last": x.get("lastName"),
                                          "suffix": x.get("suffix"), "party": party, "title": x.get("title"),
                                          "lead": [l for l in lead if l]}
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(data or {})
    if len({m["district"] for m in members.values()}) < 95:
        print(f"okhouse.gov: {len(members)} members read; not used")
        return {}
    try:
        pages = json.load(open(HOUSE_PAGES, encoding="utf-8"))
    except (OSError, ValueError):
        pages = {}
    try:
        before = json.load(open(os.path.join(P.DATA, f"contacts_{max(RULES_SESSIONS())}.json")))["people"]
    except Exception:
        before = {}
    week = (date.today().toordinal() - 7)
    month = (date.today().toordinal() - 30)
    seats = {}
    for slug, m in members.items():
        sid = f"H:{m['district']}"
        name = " ".join(x for x in (m["first"], m["last"], m["suffix"]) if x)
        old = before.get(sid) or {}
        new = not (old.get("email") and last(old.get("name", "")) == last(name))
        got = pages.get(slug)
        # (Every member's page, for the address the House itself prints: a new member's weekly, the others' monthly.
        # Before 2026-12-30 only new members' were read, and the others kept Open States' or LegiScan's.)
        if not got or got.get("read", 0) < (week if new else month):
            md = (next_data(get(f"{HOUSE}/representatives/{slug}")) or {}).get("memberData") or {}
            time.sleep(1)
            if md:
                office = md.get("capitolOffice") or {}
                contact = md.get("contact") or {}
                got = pages[slug] = {"read": date.today().toordinal(), "phone": office.get("phone"),
                                     "room": office.get("address"),
                                     "email": contact.get("value") if contact.get("method") == "Email" else None}
        got = got or {}
        tel = phone(got.get("phone"))
        rm = re.search(r"\bRoom\s*(\w+)", got.get("room") or "")
        seats[sid] = {"name": name, "party": m["party"], "email": got.get("email"), "phone": tel,
                      "phones": [["Capitol", tel]] if tel else [],
                      "office": f"State Capitol, Room {rm.group(1)}, Oklahoma City" if rm else None,
                      "url": f"{HOUSE}/representatives/{slug}",
                      "position": next((l for l in m["lead"] if re.match(r"Speaker|Majority Floor Leader|Minority Leader", l)), None)}
    with open(HOUSE_PAGES, "w", encoding="utf-8") as f:
        json.dump(pages, f, indent=1, ensure_ascii=False)
    return seats


SENATE = "https://accessible.oksenate.gov"
SENATE_PAGES = os.path.join(P.DATA, "senate_pages.json")
SENATE_PARTY = {"r": "Republican", "d": "Democratic", "i": "Independent"}


def senate_roster(body):
    """accessible.oksenate.gov/senators -> {slug: {name, district, party, image}}: each senator a link to their page
    with the photo (a CSS background), the party's letter on its mask ("r"), "District 37" and the name."""
    out = {}
    text = (body or b"").decode("utf-8", "replace")
    for item in text.split('class="sSen__item"')[1:]:
        slug = re.search(r'href="/senators/([a-z0-9-]+)"', item)
        dist = re.search(r"District\s+(\d+)", item)
        name = re.search(r'<span class="sSen__sName">\s*([^<]+?)\s*</span>', item)
        if not (slug and dist and name):
            continue
        img = re.search(r"background-image:\s*url\('([^']+)'\)", item)
        mark = re.search(r'sSen__sMaskText">\s*([a-z])\s*<', item)
        out[slug.group(1)] = {"name": html.unescape(name.group(1)).strip(), "district": int(dist.group(1)),
                              "party": SENATE_PARTY.get(mark.group(1) if mark else "", ""),
                              "image": (SENATE + img.group(1) if img.group(1).startswith("/") else img.group(1)) if img else None}
    return out


def senate_members(seconds=90):
    """The Senate's members now (2026-12-30), from the Senate's own plain-HTML site, accessible.oksenate.gov/senators
    (robots.txt Drupal's stock file; www.oksenate.gov, behind a Sucuri challenge, isn't read): each senator's name,
    district, party and photo; and their own page (/senators/<slug>) for the Capitol phone and room, read when the last
    contacts copy has no phone for that person or a month has passed, 3 s apart, at most `seconds` a run (kept in
    data/ok/senate_pages.json). Emails: the pages give only a form, so sitting() keeps an address only where Open States
    and LegiScan agree, else links the page.
    {sid: {name, party, phone, phones, office, url, image}} or {} when the list can't be read."""
    from datetime import date
    roster = senate_roster(get(f"{SENATE}/senators"))
    if len({m["district"] for m in roster.values()}) < 44:
        print(f"accessible.oksenate.gov: {len(roster)} senators read; not used")
        return {}
    try:
        pages = json.load(open(SENATE_PAGES, encoding="utf-8"))
    except (OSError, ValueError):
        pages = {}
    try:
        before = json.load(open(os.path.join(P.DATA, f"contacts_{max(RULES_SESSIONS())}.json")))["people"]
    except Exception:
        before = {}
    month = date.today().toordinal() - 30
    began = time.time()
    seats = {}
    for slug, m in sorted(roster.items(), key=lambda kv: kv[1]["district"]):
        sid = f"S:{m['district']}"
        old = before.get(sid) or {}
        got = pages.get(slug)
        want = not (old.get("phone") and last(old.get("name", "")) == last(m["name"])) or not got or got.get("read", 0) < month
        if want and (not got or got.get("read", 0) < month) and time.time() - began < seconds:
            time.sleep(3)
            body = (get(f"{SENATE}/senators/{slug}") or b"").decode("utf-8", "replace")
            t = html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"(?is)<script.*?</script>|<style.*?</style>", "", body)))
            rm = re.search(r"Lincoln Blvd\.?,?\s*(?:Rm\.?|Room)\s*(\w+)", t)
            tel = re.search(r"\(\d{3}\)\s*\d{3}-\d{4}", t[t.find("Lincoln Blvd"):] if "Lincoln Blvd" in t else t)
            if body:
                got = pages[slug] = {"read": date.today().toordinal(), "phone": tel.group(0) if tel else None,
                                     "room": rm.group(1) if rm else None}
        got = got or {}
        tel = phone(got.get("phone"))
        seats[sid] = {"name": m["name"], "party": m["party"], "phone": tel, "phones": [["Capitol", tel]] if tel else [],
                      "office": f"State Capitol, Room {got['room']}, Oklahoma City" if got.get("room") else None,
                      "url": f"https://oksenate.gov/senators/{slug}", "image": m["image"]}
    with open(SENATE_PAGES, "w", encoding="utf-8") as f:
        json.dump(pages, f, indent=1, ensure_ascii=False)
    return seats


def RULES_SESSIONS():
    from states.ok.convert import RULES
    return [s for s in RULES.session_folders() if s <= datetime.now().year]


ELECTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "elected_{}.json")


def elected(session):
    """The senators elected in the November before a Legislature's first year (states/ok/elected.py writes
    elected_2026.json: the even-numbered seats and District 17's unexpired term), {} when there's no file."""
    try:
        return json.load(open(ELECTED.format(session - 1), encoding="utf-8"))["seats"]
    except (OSError, ValueError, KeyError):
        return {}


def stale(senate, results):
    """Whether build()'s senators (Open States') still lack those elected: fewer than 9 in 10 of the elected seats held
    by the same person. Once Open States lists the 61st's senators, its own list (with their emails) is used again."""
    from states import seated
    same = sum(1 for sid, r in results.items() if seated.same_person((senate.get(sid) or {}).get("name", ""), r["name"]))
    return same < 0.9 * len(results)


def sitting(session):
    """The 61st Legislature's members, in office since November 18, 2026 (balance.py's TAKE_OFFICE_EARLY), while Open
    States and LegiScan still list the 60th's: the House from okhouse.gov (house_members()); the Senate from the Senate's
    accessible site (senate_members(), 2026-12-30), else from build()'s usual sources (www.oksenate.gov turns automated
    readers away with a firewall challenge, and the State Election Board's results site answers 403): while Open States
    still names the 60th's senators (stale()), the seats elected in 2026
    come from elected_<year>.json (Wikipedia and NonDoc, read once by hand: states/ok/elected.py) and the holdover
    senators from build(). Returning members keep the last contacts' ids, names as the bills spell them and phones
    (seated.merge()); a new senator has a name, district and party only until Open States lists them."""
    from states import seated
    house = house_members()
    if not house:
        return None
    out = build(session)
    try:
        before = json.load(open(os.path.join(P.DATA, f"contacts_{max(RULES_SESSIONS())}.json")))["people"]
    except Exception:
        before = {}
    people = {sid: p for sid, p in out["people"].items() if sid[0] == "S"}
    results = elected(session)
    senate_now = senate_members()
    if senate_now:
        # (The Senate's own list, 2026-12-30: who sits, party, photo, page, Capitol phone and room; the last copy's ids,
        # emails and names as the bills spell them stay for returning senators.)
        people = seated.merge(senate_now, {k: v for k, v in {**before, **people}.items() if k[0] == "S"})
        for h, (name, role, _) in P.LEADERS.items():
            hit = next((x for sid, x in people.items() if sid[0] == h and x["key"] == name_key(name)), None)
            if hit:
                hit["position"] = role
    elif results and stale(people, results):
        # The senators elected in 2026 (elected_<year>.json, read by hand: states/ok/elected.py) while Open States still
        # lists the 60th's; the holdover (odd-numbered) senators as build() has them.
        seats = {sid: {"name": r["name"], "party": r["party"]} for sid, r in results.items()}
        for sid, p in people.items():
            seats.setdefault(sid, {"name": p["name"], "party": p.get("party")})
        people = seated.merge(seats, {k: v for k, v in {**before, **people}.items() if k[0] == "S"})
        for h, (name, role, _) in P.LEADERS.items():
            hit = next((x for sid, x in people.items() if sid[0] == h and x["key"] == name_key(name)), None)
            if hit:
                hit["position"] = role
    people.update(seated.merge(house, {k: v for k, v in {**before, **out["people"]}.items() if k[0] == "H"}))
    for sid, p in people.items():
        # (A senator's email only where two copies agree, build()'s seated.agreed(); else their Senate page, which has a
        # contact form: the last copy's address isn't carried. 2026-12-30: Open States' were the only copy, in two forms,
        # bergstrom@oksenate.gov and alexandra.seifried@oksenate.gov.)
        if sid[0] == "S" and not (out["people"].get(sid) or {}).get("email"):
            p["email"] = None
        if not p.get("email"):
            p["form"] = p.get("form") or p.get("url") or None
    leaders = dict((h, v) for h, v in out["leaders"].items() if h == "S")
    for sid, p in people.items():
        if sid[0] == "H" and p.get("position") == "Speaker of the House":
            leaders["H"] = {"name": p["name"], "role": "Speaker of the House"}
    senate = "Open States and LegiScan (Senate)"
    if senate_now:
        senate = "accessible.oksenate.gov's Senators (Senate; emails where Open States and LegiScan agree, else the page's form)"
    elif results and stale({sid: p for sid, p in out["people"].items() if sid[0] == "S"}, results):
        senate = "the 2026 Senate results (Wikipedia and NonDoc; states/ok/elected.py) and Open States (holdover senators)"
    return seated.write(os.path.join(P.DATA, f"contacts_{session}.json"), session, people, P.TIMEZONE, leaders,
                        f"okhouse.gov's Representatives (House); {senate}")


def main(session):
    import balance
    from datetime import date
    if session >= date.today().year and balance.in_office_from("ok", session) <= date.today():
        # A Legislature sworn in last November (the 61st, from November 18, 2026): its House from its own site, which
        # had the new members the day they took office (Open States still listed the 60th's in December).
        if sitting(session) is not None:
            return
        print(f"{session}: okhouse.gov unreadable; the usual sources")
    out = build(session)
    if len(out["people"]) < 140:
        raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone, {sum(1 for p in ppl if p['id'])} matched to LegiScan), "
          f"leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    from states.ok.convert import RULES
    # With no session named: the newest (next year's prefiled bills) and the one sitting now, which the site's pages and
    # check_site.py read (2026-11-26: once LegiScan listed 2027, only the 2027 file was refreshed).
    if len(sys.argv) > 1:
        main(int(sys.argv[1]))
    else:
        have = sorted(RULES.session_folders())
        now = [s for s in have if s <= datetime.now().year]
        for s in sorted({have[-1]} | set(now[-1:])):
            main(s)

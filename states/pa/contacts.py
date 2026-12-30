#!/usr/bin/env python3
"""Pennsylvania's legislators and committees, written as data/pa/contacts_<session>.json in the shape build_data.py reads.

- Members, parties, districts, offices and phones: the General Assembly's member feeds
  (https://www.palegis.us/{house,senate}/rss/session/members); committees and chairs: its committee assignment feeds
  (.../rss/committee/assignments). Seat ids "S:12", "H:19"; "id" is the member id the roll calls use.
- Emails: House Democrats' from their caucus's own member pages (caucus_email(), 2026-12-30). Everyone else gets a
  contact form: the feeds have no emails, the Senate's pages build them with a script meant to stop collection, the
  House Republicans' pages are forms, and Open States' copy (the source from 2026-10-31 to 12-30) is the only other
  one, which the caucus pages contradicted (pharkins@pahouse.net, the page RepHarkins@pahouse.net). The owner's rule
  of 2026-12-30: an address the legislature gives, or two copies agree on (seated.agreed()).
- Contact forms: the members lists' "Contact Member" links (contact_links()), else the member's own site from Open
  States' links.
Each committee has a majority and a minority chair; "chair" is the majority party's. Usage: python3 states/pa/contacts.py
"""
import csv, html, io, json, os, re, sys, time, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
import openstates_people as OP
from states.pa import profile as P

SITE = "https://www.palegis.us"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
NS = "{https://www.legis.state.pa.us/RSS}"
PARTY = {"D": "Democratic", "R": "Republican", "I": "Independent"}


def get(url):
    for attempt in range(3):
        time.sleep(1)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=120) as r:
                return r.read()
        except Exception:
            time.sleep(10 * (attempt + 1))
    return None


def feed(path):
    body = get(SITE + path)
    return ET.fromstring(body).iter("item") if body else []


def proper(name):
    """"PATRICK J. HARKINS" -> "Patrick J. Harkins"; "MCCLINTON" -> "McClinton"."""
    n = re.sub(r"\b([A-Za-z])([A-Za-z']*)", lambda m: m.group(1).upper() + m.group(2).lower(), " ".join(name.split()))
    n = re.sub(r"\b(Ii|Iii|Iv)$", lambda m: m.group(1).upper(), n)
    return re.sub(r"\b(Mc|Mac(?=[a-z]{4}))([a-z])", lambda m: m.group(1) + m.group(2).upper(), re.sub(r"\bO'([a-z])", lambda m: "O'" + m.group(1).upper(), n))


def phone(p):
    d = re.sub(r"\D", "", p or "")
    return f"({d[:3]}) {d[3:6]}-{d[6:10]}" if len(d) == 10 else ""


def contact_links():
    """{(house, district): link} from the General Assembly's members lists (/house/members, /senate/members): each card's
    "Contact Member" button (an envelope titled "Email"), which goes to the member's caucus contact page,
    www.pahouse.com/41/Contact/ for House Democrats, media2.pahousegop.com/redirect.ashx?District=50 for House
    Republicans (it forwards to rephumble.com/Contact), a few senators' own sites. Members-elect have one from December
    (2026-12-09: 23 of the 24 new representatives; the Senate's cards have none for most senators). The lists' only use
    here: the contact form of a member with no email from Open States."""
    out = {}
    for h, house in (("S", "senate"), ("H", "house")):
        page = (get(f"{SITE}/{house}/members") or b"").decode("utf-8", "replace")
        for b in re.split(r'<div class="col-6 col-sm-6 col-lg-3 member', page)[1:]:
            d = re.search(r'data-district="(\d+)"', b)
            c = re.search(r'<a\b[^>]*aria-label="Contact Member[^"]*"[^>]*href="(https?://[^"]+)"', b, re.I)
            if d and c:
                out[(h, int(d.group(1)))] = html.unescape(c.group(1))
    return out


CAUCUS_PAGES = os.path.join(P.DATA, "caucus_pages.json")
_budget = {"until": None}


def caucus_email(d, name, pages, seconds=300):
    """A House Democrat's address from the caucus's own page for the district, www.pahouse.com/<district>/ (robots.txt
    bars only /App_code/ and the like): the page's mailto, "RepHarkins@pahouse.net", not the caucus's own
    Pahouse@Pahouse.net, on a page naming the member. Read when the kept copy is a month old or names someone else, at
    most `seconds` of reading a run (about 2 s a page; kept in data/pa/caucus_pages.json, so the 100 or so fill over a
    run or two). None when the page gives none."""
    from datetime import date
    last = (name_key(name).split() or [""])[-1]
    got = pages.get(str(d)) or {}
    if not got or got.get("read", 0) < date.today().toordinal() - 30 or got.get("last") != last:
        if _budget["until"] is None:
            _budget["until"] = time.time() + seconds
        if time.time() < _budget["until"]:
            body = (get(f"https://www.pahouse.com/{d}/") or b"").decode("utf-8", "replace")
            if body:
                found = [m for m in re.findall(r'mailto:([A-Za-z0-9._%+-]+@pahouse\.net)', body, re.I) if m.lower() != "pahouse@pahouse.net"]
                ok = last and last.split("-")[0] in body.lower()
                got = pages[str(d)] = {"read": date.today().toordinal(), "last": last, "email": found[0] if found and ok else None}
    return got.get("email") if got.get("last") == last else None


def build(session):
    body = OP.download("pa")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
    if body:
        open(os.path.join(P.DATA, "openstates_people.csv"), "wb").write(body)
    try:
        rows = list(csv.DictReader(open(os.path.join(P.DATA, "openstates_people.csv"))))
    except OSError:
        rows = []
    os_by = {("S" if r["current_chamber"] == "upper" else "H", int(r["current_district"] or 0)): r for r in rows if r["current_district"].isdigit()}
    people, majority = {}, {}
    contact = contact_links()
    try:
        pages = json.load(open(CAUCUS_PAGES, encoding="utf-8"))
    except (OSError, ValueError):
        pages = {}
    for h, house in (("S", "senate"), ("H", "house")):
        parties = []
        for it in feed(f"/{house}/rss/session/members"):
            f = lambda k: (it.findtext(NS + k) or "").strip()
            if f("Vacant") == "true" or not f("District").isdigit():
                continue
            d, name = int(f("District")), proper(it.findtext("title") or "")
            mid = re.search(r"memberId=(\d+)", it.findtext("link") or "")
            o = os_by.get((h, d))
            if o and name_key(o["name"]).split()[-1:] != name_key(name).split()[-1:]:
                o = None  # Open States still has the seat's last holder
            offices = [("Harrisburg", phone(f("CapitolAddress_Phone")))] + [
                (re.sub(r",.*", "", f(f"District_{i}_CityStateZip")), phone(f(f"District_{i}_Phone"))) for i in (1, 2, 3)]
            offices = [o_ for o_ in offices if o_[1]]
            # A House Democrat's address from the caucus's page (caucus_email()); everyone else, and a page without one:
            # the members list's "Contact Member" page (contact_links()), else the member's own site from Open States
            # (their caucus's: senatorpittman.com, repwallen.com), whose contact page is a form.
            links = [u for u in [contact.get((h, d))] + ((o or {}).get("links") or "").split(";")
                     if u and not re.search(r"palegis|legis\.state\.pa\.us", u)]
            email = caucus_email(d, name, pages) if h == "H" and "pahouse.com/" in (contact.get((h, d)) or "") else None
            parties.append(f("Party"))
            people[f"{h}:{d}"] = {
                "name": name, "key": name_key(name), "id": int(mid.group(1)) if mid else None,
                "party": PARTY.get(f("Party"), f("Party")), "email": email,
                "form": None if email else (links[0] if links else None),
                "phone": offices[0][1] if offices else None, "phones": [list(x) for x in dict.fromkeys(offices)],
                "url": it.findtext("link"), "image": f("ImageSrc") or None,
                "office": f"{f('CapitolAddress_Street1')}, Harrisburg".strip(", "), "position": None,
                "places": f("County"), "dataName": name,
            }
        majority[h] = max(set(parties), key=parties.count) if parties else ""
    if pages:
        os.makedirs(P.DATA, exist_ok=True)
        json.dump(pages, open(CAUCUS_PAGES, "w", encoding="utf-8"), indent=0, sort_keys=True)
    by_id = {p["id"]: (sid, p) for sid, p in people.items()}
    comms = {"S": {}, "H": {}}
    for h, house in (("S", "senate"), ("H", "house")):
        for it in feed(f"/{house}/rss/committee/assignments"):
            mid = re.search(r"memberId=(\d+)", it.findtext("link") or "")
            hit = by_id.get(int(mid.group(1))) if mid else None
            if not hit:
                continue
            sid, p = hit
            for c in it.iter(NS + "Committee"):
                name = html.unescape(c.text or "").strip()
                entry = comms[h].setdefault(committee_key(name), {"name": name, "chair": None, "meets": None, "members": []})
                entry["members"].append(p["name"])
                if c.get("position") == "Chair" and p["party"][:1] == majority[h]:
                    entry["chair"] = p["name"]
    for c in comms["S"].values():
        c["members"].sort()
    for c in comms["H"].values():
        c["members"].sort()
    leaders = {}
    for h, (name, role, _) in P.LEADERS.items():
        hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M ET"),
            "people": people, "since": {}, "senateCommittees": comms["S"], "assemblyCommittees": comms["H"],
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


def departed(session, people, left):
    """The session's members who aren't in `people` (the feeds list only who sits today: from December 1 of the
    election year, the members-elect), put back in their seats, marked "left", so the session's own file still ties its
    roll calls to them (build_data.py's seated() shows today's members from the next session's file). Who they were:
    the session's roll calls (member id and "Rep. David Maloney"); their seat and party: the bill history's sponsors
    ("MALONEY", body "H", districtNumber "130", party "R"). A seat whose holder in `people` also voted that session (a
    successor chosen mid-session) keeps them. Returns the number put back."""
    import glob
    from states.pa import convert as C
    voted = {}
    for f in glob.glob(os.path.join(P.DATA, str(session), "rollcalls", "*.json")):
        for m in json.load(open(f)).get("members") or []:
            if m and m[0] and m[0] not in voted:
                voted[m[0]] = m[1]
    try:
        bills = C.bills(session)
    except (OSError, KeyError, ET.ParseError):
        return 0
    spons = {}
    for b in bills:
        for s in b.iter("sponsor"):
            if s.get("body") in ("H", "S") and (s.get("districtNumber") or "").isdigit():
                spons.setdefault((s.get("body"), int(s.get("districtNumber"))), set()).add(((s.text or "").strip().upper(), s.get("party") or ""))
    have = {(p.get("id"), sid[0]) for sid, p in people.items()}  # (by house: Rep. Tom Jones of 2025-26 is Senator for 36 now)
    back = 0
    for mid, label in sorted(voted.items()):
        h = "S" if label.startswith("Sen") else "H"
        if (mid, h) in have:
            continue
        name = re.sub(r"^(?:Rep|Sen)\.\s+", "", label).strip()
        last = name_key(name).split()[-1].upper() if name_key(name) else ""
        fits = [(d, party) for (b, d), ss in spons.items() if b == h for sp, party in ss
                if sp.split()[-1:] == [last] and (len(sp.split()) == 1 or sp.split()[0][0] == name[0].upper())]
        seats = {d for d, _ in fits}
        if len(seats) != 1:
            continue
        d = seats.pop()
        sid = f"{h}:{d}"
        holder = people.get(sid)
        if holder and voted.get(holder.get("id"), "")[:3] == label[:3]:
            continue  # (a successor who sat in that house that session; Rep. Tom Jones, now Senator for 36, doesn't count)
        people[sid] = {"name": name, "key": name_key(name), "id": mid, "party": PARTY.get(fits[0][1], fits[0][1]),
                       "email": None, "form": None, "phone": None, "phones": [],
                       "url": f"{SITE}/{'senate' if h == 'S' else 'house'}/members/{'senate' if h == 'S' else 'house'}-member-bio?memberId={mid}",
                       "image": None, "office": None, "position": None, "places": (holder or {}).get("places", ""),
                       "dataName": name, "left": left}
        back += 1
    return back


def main(session):
    out = build(session)
    if len(out["people"]) < 240:
        raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
    # From December 1 of the election year the feeds list the members-elect (2026-12-01: contacts_2025.json was
    # rewritten with them, and 12% of 2025-26's named votes lost their seats). Then today's members are the next
    # session's file, and the session's own keeps the members who sat in it, those who left marked "left".
    import balance
    from datetime import date, timedelta
    took = balance.in_office_from("pa", session + 2)
    if date.today() >= took:
        nxt = os.path.join(P.DATA, f"contacts_{session + 2}.json")
        json.dump({**out, "session": session + 2}, open(nxt, "w"), indent=1, ensure_ascii=False)
        print(f"{nxt}: {len(out['people'])} legislators (the members since {took})", flush=True)
        own = json.loads(json.dumps(out))
        n = departed(session, own["people"], (took - timedelta(days=1)).isoformat())
        print(f"contacts_{session}.json: {n} members who left on {took - timedelta(days=1)} kept in their seats", flush=True)
        out = own
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    comms = list(out["senateCommittees"].values()) + list(out["assemblyCommittees"].values())
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone), {len(out['senateCommittees'])} Senate and "
          f"{len(out['assemblyCommittees'])} House committees ({sum(1 for c in comms if c['chair'])} with a chair), "
          f"leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year))

#!/usr/bin/env python3
"""Maine's legislators, written as data/me/contacts_<session>.json in the shape build_data.py reads.

- Who holds each seat now, with party and email: Open States' public-domain list of current legislators
  (data.openstates.org/people/current/me.csv; the last copy when the download fails). LegiScan's people for the session
  (data/me/legiscan/<id>/people/, CC BY 4.0) include members who left; Open States says who serves now.
- Ids, phones and offices: the bill records' person for the same seat and last name ("id" is the people_id the roll calls
  use: Open States' person id since 2026-12-17, LegiScan's number with the fallback, profile.py's SOURCE; LegiScan's
  records carry phones, Open States' don't, so a past session rebuilt here has none; the current Legislature's come from
  its own lists, `sitting()`; phones are the numbers the Legislature lists for each member, often a home or cell phone, since
  Maine's legislators have no Capitol office lines). A member LegiScan doesn't list yet keeps Open States' email with no
  phone.
- Seat ids "S:18" (35 Senate districts), "H:75" (151 House districts; the two kinds differ). The tribal representatives
  (the Passamaquoddy Tribe's and the Houlton Band of Maliseet Indians') speak and sponsor bills but have no floor vote and
  no district, so they aren't seats here: "Where you live" can't name them, and their bills show their names.
- Committees: none. Neither LegiScan nor Open States has committee members or chairs, and the General Assembly's site
  (legislature.maine.gov) isn't read for them (its robots.txt bars LawMakerWeb).
- Leaders: P.LEADERS (the Speakers), for the current session only.
Usage: python3 states/me/contacts.py [session]
"""
import csv, json, os, re, sys, time, urllib.request
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, HERE)
from fetch_contacts import name_key
from states import legiscan_convert as L
from states.me import profile as P

PEOPLE = "https://data.openstates.org/people/current/me.csv"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
OFFICE = "State House, Augusta"
# Senators listed with their caucus office's shared line (Democrats 287-1515, Republicans 287-1505).
CAUCUS = {"(207) 287-1515", "(207) 287-1505"}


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
    body = get(PEOPLE)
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


def folders():
    """{session: folder} of the bill records' source (profile.py's SOURCE: Open States' files, or LegiScan's as the
    fallback); their people carry the ids the roll calls use (Open States' "ocd-person/..." ids, or LegiScan's numbers)."""
    from states.me import convert as C
    return C.RULES.session_folders()


def phone(x):
    d = re.sub(r"\D", "", x or "")
    return f"({d[:3]}) {d[3:6]}-{d[6:10]}" if len(d) == 10 else None


def build(session):
    folder = folders()[session]
    ls = L.people(folder)
    by_seat = {}
    for p in ls.values():
        h, d = L.person_house(p), L.district_of(p)
        if h and d:
            by_seat.setdefault(f"{h}:{d}", []).append(p)
    today = datetime.now(ZoneInfo(P.TIMEZONE)).date()
    # (Finished once the next Legislature is sworn in, the first Wednesday of December (balance.py), though its years run
    # to the end of the next: Open States' list is then the next Legislature's. 2026-12-24: contacts_2025.json had become
    # the 133rd's 185 members, 81 of them in none of 2025-26's records.)
    import balance
    nxt = P.session_of(today.year + 1)
    now = session >= P.session_of(today.year) and not (nxt > session and balance.in_office_from("me", nxt) <= today)
    people = {}
    # (A finished Legislature: its own members, from the bill records' people, so its roll calls tie to seats. Open
    # States' list is who sits now, and matched only 137 of 2023-24's 186 seats, 2026-12-18.)
    for sid, cands in (() if now else by_seat.items()):
        p = cands[-1]
        social = (p.get("bio") or {}).get("social") or {}
        tel = phone(social.get("capitol_phone"))
        people[sid] = {
            "name": L.text(p.get("name")), "key": name_key(p.get("name") or ""), "id": str(p.get("people_id") or ""),
            "party": {"D": "Democratic", "R": "Republican", "I": "Independent"}.get(p.get("party"), p.get("party") or ""),
            "email": social.get("email") or None, "form": None, "phone": tel,
            "phones": [["Senate caucus office" if tel in CAUCUS else "Phone", tel]] if tel else [],
            "url": social.get("biography") or None, "image": None, "office": OFFICE if tel else None, "position": None,
            "places": "", "dataName": L.text(p.get("name")),
        }
    if not now:
        # (Members still sitting keep Open States' email and page, when it's the same person in the same seat.)
        for o in open_states():
            h = "S" if o.get("current_chamber") == "upper" else "H"
            x = people.get(f"{h}:{int(o['current_district'])}") if (o.get("current_district") or "").isdigit() else None
            if x and last(x["name"]) == last(o["name"]):
                x["email"] = x["email"] or o.get("email") or None
                x["url"] = x["url"] or next((u for u in (o.get("links") or "").split(";") if "legislature.maine.gov" in u), None)
    if not now:
        # (Members still sitting: their phone, email, page and photo from the next Legislature's file, the Legislature's
        # own lists, when it's the same person in the same seat; Open States' session files give no phones.)
        from states import seated
        nextp = seated.load_people(os.path.join(P.DATA, f"contacts_{nxt}.json")) if nxt > session else {}
        for sid, x in people.items():
            o = nextp.get(sid)
            if o and last(o.get("name") or "") == last(x["name"]):
                for k in ("phone", "phones", "email", "url", "image", "office"):
                    if not x.get(k) and o.get(k):
                        x[k] = o[k]
    for o in (open_states() if now else ()):
        if not (o.get("current_district") or "").isdigit():
            continue
        h = "S" if o["current_chamber"] == "upper" else "H"
        sid = f"{h}:{int(o['current_district'])}"
        cands = by_seat.get(sid, [])
        # The same last name, or the same first name (Tiffany Roberts is "Tiffany Roberts-Lovell" in LegiScan's list); never
        # a member who left (Kathy Javner's seat, H:29, is Nancy Theriault's now).
        p = next((x for x in cands if last(x["name"]) == last(o["name"]) or last(o["name"]) in name_key(x["name"]).split()
                  or last(o["name"]) in name_key(x["name"]).replace("-", " ").split()), None) or next((x for x in cands if name_key(x["name"]).split()[:1] == name_key(o["name"]).split()[:1]), None) or {}
        social = (p.get("bio") or {}).get("social") or {}
        tel = phone(social.get("capitol_phone"))
        party = o.get("current_party") or {"D": "Democratic", "R": "Republican"}.get(p.get("party"), "")
        people[sid] = {
            "name": L.text(o["name"]), "key": name_key(o["name"]), "id": str(p.get("people_id") or ""), "party": party,
            "email": o.get("email") or social.get("email") or None, "form": None,
            "phone": tel, "phones": [["Senate caucus office" if tel in CAUCUS else "Phone", tel]] if tel else [],
            "url": next((u for u in (o.get("links") or "").split(";") if "legislature.maine.gov" in u), None)
                   or social.get("biography") or None,
            "image": None, "office": OFFICE if tel else None, "position": None, "places": "",
            "dataName": L.text(p.get("name") or o["name"]),
        }
    leaders = {}
    for h, (name, role, _) in (P.LEADERS.items() if now else ()):
        hit = next((x for sid, x in people.items() if sid[0] == h and x["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "people": people, "since": {}, "senateCommittees": {}, "assemblyCommittees": {},
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


HOUSE_CSV = "https://legislature.maine.gov/house/Home/ExportActiveMembers?format=csv"
HOUSE_LIST = "https://legislature.maine.gov/house/MemberProfiles/List?sort=district"
SENATOR_PAGE = "https://legislature.maine.gov/District{}"
FIND_SENATOR = "https://legislature.maine.gov/senate-home-page/find-your-state-senator"
EMAIL_LIST = "https://legislature.maine.gov/uploads/visual_edit/senator-email-list-1.xlsx"
EMAIL_PAGE = "https://legislature.maine.gov/senate/senators/9536"


def official():
    """The members sitting now from the Legislature's own lists (legislature.maine.gov; its robots.txt bars only
    LawMakerWeb and the bill search): the House's "active members" export (name, party, district, email, phone,
    leadership post), and the Senate as senators() places its email list in districts. {sid: {name, party, email,
    phone, phones, url, position}}, or {} when the House or most of the Senate can't be read. (Read for the 133rd Legislature, sworn in December 2, 2026, while Open States and LegiScan still
    listed the 132nd's members.)"""
    seats = {}
    body = get(HOUSE_CSV)
    rows = list(csv.DictReader(body.decode("utf-8-sig", "replace").splitlines())) if body else []
    listing = (get(HOUSE_LIST) or b"").decode("utf-8", "replace")
    pages = {name_key(L.text(m.group(2))): m.group(1) for m in re.finditer(
        r'href="(/house/MemberProfiles/Details/\d+)">\s*([^<]+?)\s*</a>', listing)}
    # (2026-12-17) The list became a table, a row per member: the name as "Bouchard, Anthony" (the link has a class
    # before its href), then cells whose data-order is the district. The link is taken by district: the export's legal
    # names ("H. Landry") don't always match the list's spelling. The 60 House members new in December lost their pages
    # for a day when the name-keyed reading above stopped matching.
    by_district, photo = {}, {}
    for row in listing.split("<tr")[1:]:
        link = re.search(r'href="(/house/MemberProfiles/Details/\d+)"', row)
        orders = re.findall(r'<td[^>]*data-order="(\d+)"', row)
        if link and orders:
            by_district.setdefault(int(orders[0]), link.group(1))
        # (Each row's photo, 2026-12-24: the list shows one for every member; the last session's file, from Open States
        # since December 17, lacked five, and the contacts audit saw them lost. "_NoPhotoHolder" is the list's blank.)
        img = re.search(r'<img src="(/house/Repository/MemberProfiles/[^"]+)"', row)
        if img and orders and "NoPhotoHolder" not in img.group(1):
            photo.setdefault(int(orders[0]), "https://legislature.maine.gov" + img.group(1))
    for r in rows:
        if not (r.get("District") or "").strip().isdigit():
            continue
        tel = phone(r.get("Phone"))
        name = L.text(r["Name"])
        page = by_district.get(int(r["District"])) or pages.get(name_key(name))
        seats[f"H:{int(r['District'])}"] = {
            "name": name, "party": L.text(r.get("Party")), "email": L.text(r.get("Email")) or None, "phone": tel,
            "phones": [["Phone", tel]] if tel else [], "position": L.text(r.get("Position")) or None,
            # (Every member's office is the State House: said here, not carried from the last session's file, which has
            # none since its people come from Open States' files: 89 members "lost" it on 2026-12-24.)
            "office": OFFICE, "image": photo.get(int(r["District"])),
            "url": f"https://legislature.maine.gov{page}" if page else None}
    if len(seats) < 145:
        print(f"House members: only {len(seats)} read; not used")
        return {}
    seats.update(senators())
    if sum(1 for s in seats if s[0] == "S") < 30:
        print(f"Senate members: only {sum(1 for s in seats if s[0] == 'S')} placed; not used")
        return {}
    return seats


def email_roster():
    """The Senate's "Senator Email List" (an .xlsx linked from /senate/senators/9536, kept current: the 133rd's 35
    senators on December 2, 2026, while its district pages and municipality list were still partly the 132nd's): one
    address each, "Lucien.Daigle@legislature.maine.gov"."""
    import io, zipfile
    # The page's link, not a fixed address: on 2026-12-05 it linked senator-email-list-1-1.xlsx (34 senators), while
    # senator-email-list-1.xlsx still answered with an older list (Anne Carney, who had left; "Sophie.Warrn").
    page = (get(EMAIL_PAGE) or b"").decode("utf-8", "replace")
    link = re.search(r'href="(/uploads/visual_edit/senator-email-list[^"]*\.xlsx)"', page)
    body = get(f"https://legislature.maine.gov{link.group(1)}" if link else EMAIL_LIST)
    try:
        z = zipfile.ZipFile(io.BytesIO(body))
        strings = [re.sub(r"<[^>]+>", "", x) for x in
                   re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode("utf-8", "replace"), re.S)]
    except Exception:
        return []
    return sorted({x.strip() for x in strings if re.fullmatch(r"\s*[\w.'-]+@legislature\.maine\.gov\s*", x)})


def on_roster(name, roster):
    """The roster address of a senator's name: the same last name (spaces and hyphens dropped: "Rachel.TalbotRoss"; the
    list's typos are in last names too: "Sophie.Warrn"), and the first initial when two share it ("Billy Bob
    Faulkingham" is "William.Faulkingham"), else None."""
    words = [w for w in re.sub(r"[^a-z\s-]", "", L.text(name).lower()).replace("-", " ").split()
             if w not in ("jr", "sr", "ii", "iii", "iv") and len(w) > 1]
    if len(words) < 2:
        return None
    hits = []
    for e in roster:
        first, _, last = e.split("@")[0].lower().partition(".")
        if last and (last == words[-1] or last == "".join(words[1:])):
            hits.append((e, any(w[0] == first[:1] for w in words[:-1])))
    if len(hits) > 1:
        hits = [h for h in hits if h[1]]
    return hits[0][0] if len(hits) == 1 else None


def senators():
    """Who sits in each Senate district: of the names the district's page (/District1 ... /District35) and the
    municipality list ("Find your State Senator") give it, the one on the Senate's email roster (email_roster()). A
    district whose page and list name no one on the roster is left out until one does."""
    roster = email_roster()
    if len(roster) < 34:
        print(f"Senate email list: {len(roster)} addresses; not used")
        return {}
    found = {}  # district -> [(name, party, the district page's details)]
    find = (get(FIND_SENATOR) or b"").decode("utf-8", "replace").split('id="content"', 1)[-1]
    find = re.sub(r"\s+", " ", L.text(re.sub(r"<[^>]+>", " ", find)).replace("\xa0", " "))
    for m in re.finditer(r"Senate District (\d+)\s*-\s*([^()]+?)\s*\(([DRI])\s*-\s*[A-Za-z]+\)", find):
        found.setdefault(int(m.group(1)), []).append((m.group(2).strip(), m.group(3), {}))
    for d in range(1, 36):
        page = (get(SENATOR_PAGE.format(d)) or b"").decode("utf-8", "replace")
        time.sleep(1)
        head = re.search(r"<h1>\s*Sen\.\s*(.+?)\s*\(([DRI])-[^)]*\)\s*</h1>", page)
        if not head:
            continue
        body = re.sub(r"\s+", " ", L.text(re.sub(r"<[^>]+>", " ", page.split('id="content"', 1)[-1])))
        email = re.search(r"[\w.'-]+@legislature\.maine\.gov", body)
        phones = []
        for label, num in re.findall(r"(Home|Cell|Business|State House|Office)\s*:\s*(\(?\d{3}\)?[\s.-]*\d{3}-\d{4})", body):
            tel = phone(num)
            if tel and tel not in [p[1] for p in phones]:
                phones.append(["Senate caucus office" if tel in CAUCUS else label, tel])
        phones.sort(key=lambda p: p[1] in CAUCUS)  # the member's own line first
        details = {"email": email.group(0) if email else None, "phone": phones[0][1] if phones else None,
                   "phones": phones}
        found.setdefault(d, []).insert(0, (re.sub(r"\s+", " ", L.text(head.group(1))), head.group(2), details))
    seats, used = {}, set()
    # A district's own page first (its heading names one senator), then the municipality list's names, the most
    # frequent first (a town listed under the wrong district names someone once).
    heads = {d: c[0] for d, c in found.items() if c and c[0][2]}
    used = {on_roster(h[0], roster) for h in heads.values()} - {None}
    for d in range(1, 36):
        from collections import Counter
        rest = Counter((n, p) for n, p, det in found.get(d, []) if not det)
        cands = ([heads[d]] if d in heads else []) + [(n, p, {}) for (n, p), _ in rest.most_common()]
        hit = next(((n, p, det) for n, p, det in cands if on_roster(n, roster)
                    and (det or on_roster(n, roster) not in used)), None)
        if hit and not hit[2]:
            used.add(on_roster(hit[0], roster))
        if not hit:
            print(f"Senate District {d}: no name its page or the municipality list gives is on the email roster; left out")
            continue
        n, p, det = hit
        e = on_roster(n, roster)
        seats[f"S:{d}"] = {"name": n, "party": p, "email": det.get("email") or e, "phone": det.get("phone"),
                           "phones": det.get("phones") or [], "office": OFFICE, "url": SENATOR_PAGE.format(d)}
    placed = {on_roster(s["name"], roster) for s in seats.values()}
    left = [e for e in roster if e not in placed]
    if left:
        print(f"Senate email list: {len(left)} not yet placed in a district ({', '.join(left)})")
    return seats


def sitting(session):
    """The next Legislature's members once they're sworn in (balance.py's TAKE_OFFICE_EARLY: the first Wednesday of
    December), from the Legislature's own lists, merged with the last contacts file (returning members keep their names
    as the bills spell them, LegiScan ids and phones): contacts_<session>.json, which build_data.py's seated() makes the
    members in office. Written each run until the session's own LegiScan people list them (then build() takes over)."""
    from states import seated
    seats = official()
    if not seats:
        return None
    older = sorted(int(m.group(1)) for f in os.listdir(P.DATA) if (m := re.fullmatch(r"contacts_(\d{4})\.json", f))
                   and int(m.group(1)) < session)
    before = seated.load_people(os.path.join(P.DATA, f"contacts_{older[-1]}.json")) if older else {}
    people = seated.merge(seats, before)
    # The same member's page, email, phones and photo from this file's last copy, where today's lists lost them (a list's
    # redesign on 2026-12-17 dropped the new members' pages for a run; the last session's file, from Open States since
    # December 17, lacks some photos): a field once read isn't lost to one bad read.
    last = seated.load_people(os.path.join(P.DATA, f"contacts_{session}.json"))
    # (A number five or more members share is a message or caucus line: a member's own number from the last copy comes
    # first, the shared line after it; 2026-12-25, when seven members' lists gave only the shared line.)
    count = Counter(p.get("phone") for p in people.values() if p.get("phone"))
    shared = lambda tel: bool(tel) and count[tel] >= 5
    for sid, p in people.items():
        o = last.get(sid)
        if o and o.get("key") == p.get("key"):
            for k in ("url", "email", "phone", "phones", "image"):
                if not p.get(k) and o.get(k):
                    p[k] = o[k]
    for sid, p in people.items():
        if not shared(p.get("phone")):
            continue
        # (This file's last copy, else the last session's file, the same member in the same seat.)
        own = next((o["phone"] for o in (last.get(sid), before.get(sid)) if o and o.get("phone") and not shared(o["phone"]) and o["phone"] not in CAUCUS
                    and (name_key(o.get("name") or "").split() or [""])[-1] == (name_key(p.get("name") or "").split() or ["-"])[-1]), None)
        if own:
            p["phones"] = [["Phone", own]] + [x for x in p.get("phones") or [] if x[1] != own]
            p["phone"] = own
    folder = folders().get(session)
    ppl = L.people(folder) if folder else {}
    known = {str(p.get("people_id")) for p in ppl.values()}
    for p in ppl.values():  # the records' ids for new members, once they list them
        h, d = L.person_house(p), L.district_of(p)
        x = people.get(f"{h}:{d}")
        # (An id the records don't use is replaced: LegiScan's numbers carried from an older file, once Open States'
        # files are the source, 2026-12-17.)
        if x and (not x.get("id") or str(x["id"]) not in known) and seated.same_person(x["name"], p.get("name", "")):
            x["id"], x["dataName"] = str(p["people_id"]), L.text(p.get("name")) or x["dataName"]
    leaders = {}
    for sid, p in people.items():
        pos = p.get("position") or ""
        if re.fullmatch(r"Speaker(?: of the House)?|President(?: of the Senate)?", pos):
            leaders[sid[0]] = {"name": p["name"], "role": pos}
    return seated.write(os.path.join(P.DATA, f"contacts_{session}.json"), session, people, P.TIMEZONE, leaders,
                        "legislature.maine.gov: the House's member export, the Senate's email list and district pages")


def main(session):
    import balance
    from datetime import date
    today = date.today()
    nxt = P.session_of(today.year + 1)  # (the Legislature elected last November, in December)
    # (Whether or not the new session has bill records yet: once Open States listed the 133rd, the old "not in folders()"
    # test stopped this, nothing else refreshed contacts_2027.json, and the publish check failed on "last refreshed
    # 2026-12-18", 2026-12-23.)
    if nxt > session and balance.in_office_from("me", nxt) <= today:
        if sitting(nxt) is None:
            print(f"{nxt}: the sitting members' lists couldn't be read; kept the last copy")
    if session > P.session_of(today.year):
        # December, and LegiScan already lists next year's session (the 133rd's on 2026-12-09): the Legislature's own
        # lists still say who sits. Open States and LegiScan's people name the outgoing members until January (build()
        # wrote 70 of the 132nd's into contacts_2027.json that day), so the last copy is kept rather than theirs.
        if balance.in_office_from("me", session) <= today and sitting(session) is None:
            print(f"{session}: the sitting members' lists couldn't be read; kept the last copy")
        return
    if session == P.session_of(today.year) and balance.in_office_from("me", session) > date(today.year - 1, 11, 1) \
            and sitting(session) is not None:
        # The Legislature that took office last December: its own lists say who sits until Open States catches up
        # (LegiScan's people for it come with its first bills, before most members have a record there).
        return
    if session not in folders():
        print(f"{session}: no bill records yet; members list not built")
        return
    out = build(session)
    if len(out["people"]) < 170:
        raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone, {sum(1 for p in ppl if p['id'])} matched to the bill records' people), "
          f"leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    # (The Legislature sitting now; not the newest folder, which was 2023-24's on Maine's first Open States run, when
    # 2025-26 wasn't built yet, and remade 2023-24's members list from today's members, 2026-12-18.)
    from datetime import date
    main(int(sys.argv[1]) if len(sys.argv) > 1 else P.session_of(date.today().year))

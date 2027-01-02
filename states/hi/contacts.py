#!/usr/bin/env python3
"""Hawaii's legislators, written as data/hi/contacts_<session>.json in the shape build_data.py reads. Since 2026-12-18 from
the Legislature's own list of legislators on data.capitol.hawaii.gov (`official()`: party, district, post, room, phone,
email, page; read once a day by states/hi/capitol.py, the mirror its IT asked programs to use). Before, and now as the
fallback when that list hasn't been read (`from_openstates()`), from Open States' public-domain people file
(data/hi/openstates_people.csv, saved by states/hi/fetch.py), which has each member's party, district, email and photo,
but no phone numbers. Phones
(and an email the people file lacks) come from the Public Access Room's "Email, Room & Phone Directory", a text PDF the
Legislative Reference Bureau posts for each Legislature (lrb.hawaii.gov, a different host from capitol.hawaii.gov;
robots.txt bars only /wp-admin/): `directory()`. Its address changes with each edition, so it's read from the link on
the PAR's "Current Legislature" page (once a day; the PDF again only when the link changes). The directory names
members "Awa, Brenton" with no district; each is matched to a people-file member of the same house by email or by
surname and first name, so a member who sits in the same house in both Legislatures gets the phone while the people
file still lists the Legislature now sitting (the November 2026 edition is the 2027-28 Legislature's: a representative
elected to the Senate, Jackson Sayama, gets none until the people file moves him in January). The source's typos are
fixed ("@capitol.hawaii,gov").

Hawaii has 25 Senate and 51 House districts, one member each: seat ids "S:12", "H:12". Committees come from the bills'
histories: each standing committee of each house with the members who voted in it in the Legislature's latest year
(every committee vote is recorded member by member). The histories don't say who chairs a committee, so no chairs are
shown. A past Legislature's contacts are today's members. Usage: python3 states/hi/contacts.py [session]
"""
import json, os, re, subprocess, sys, time, unicodedata, urllib.request
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.hi import convert as C
from states.hi import profile as P


def committees(session):
    """(house, committee) -> member seats, from the committee votes of the Legislature's latest year that has any."""
    by_year = defaultdict(lambda: defaultdict(set))
    for key, y in C.keys(session):
        b = C.bill(y, key) or {}
        for a in b.get("actions") or []:
            t = C.text(a.get("description"))
            h = C.ORG.get((a.get("organization") or {}).get("classification"))
            m = re.match(r"The committee\(?s?\)? on\s+([A-Z]{2,4})\s+recommends?(?:\(s\))? that the measure be PASSED", t)
            if not h or not m:
                continue
            cv = C.committee_vote(t, h)
            if not cv:
                continue
            year = int(a["date"][:4])
            names = cv[3] + [n for n, _ in cv[2]]
            for n in names:
                by_year[year][(h, P.committee_name(m.group(1), year, h))].add(C.seat_of(session, h, n))
    if not by_year:
        return {}
    return by_year[max(by_year)]


PAR = "https://lrb.hawaii.gov/par/current-legislature/"
AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
DIRECTORY = os.path.join(P.DATA, "par_directory.json")


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def parse_directory(text):
    """The directory's text (pdftotext -layout) as [(house, "Last, First", email, phone digits)], from its "Senator" and
    "Representative" tables (the staff tables are skipped)."""
    out, house = [], None
    for line in text.splitlines():
        head = re.split(r"\s{2,}", line.strip())[0]
        if head in ("Senator", "Representative"):
            house = "S" if head == "Senator" else "H"
            continue
        if re.match(r"(?:Senate|House|Legislative) Staff\b", head):
            house = None
            continue
        m = re.match(r"\s*(.+?)\s{2,}(\S+@\S+)\s.*?(\(?808\)?[-. ]?\d{3}-\d{4})\s*$", line)
        if not house or not m:
            continue
        name, email, phone = m.groups()
        email = re.sub(r"@capitol\.hawaii[,;]gov$", "@capitol.hawaii.gov", email.strip().lower().rstrip(".,;"))
        name = re.sub(r"-\s+", "-", re.sub(r"\s+", " ", name)).strip()
        out.append((house, name, email, re.sub(r"\D", "", phone)[-10:]))
    return out


def directory():
    """The latest directory's members, as [[house, name, email, phone]] (data/hi/par_directory.json keeps them with the
    PDF's address and the day the page was last read). Any failure keeps the last copy."""
    try:
        saved = json.load(open(DIRECTORY))
    except (OSError, ValueError):
        saved = {}
    if saved.get("read") == time.strftime("%Y-%m-%d") and saved.get("entries"):
        return saved["entries"]
    try:
        page = _get(PAR).decode("utf-8", "replace")
        links = re.findall(r'href="(https://lrb\.hawaii\.gov/[^"]*Room-Phone-Email[^"]*\.pdf)"', page)
        if not links:
            raise ValueError("no directory link on the page")
        link = sorted(set(links))[-1]
        if link != saved.get("pdf") or not saved.get("entries"):
            r = subprocess.run(["pdftotext", "-layout", "-", "-"], input=_get(link), capture_output=True)
            text = r.stdout.decode("utf-8", "replace")
            entries = parse_directory(text)
            if len(entries) < 70:
                raise ValueError(f"only {len(entries)} members read from {link}")
            title = re.search(r"\S+ Hawaii State Legislature, \d{4}-\d{4}", text)
            saved = {"pdf": link, "title": title.group(0) if title else "", "entries": [list(e) for e in entries]}
            print(f"directory: {len(entries)} members from {link}")
        saved["read"] = time.strftime("%Y-%m-%d")
        with open(DIRECTORY + ".tmp", "w") as f:
            json.dump(saved, f, indent=1, ensure_ascii=False)
        os.replace(DIRECTORY + ".tmp", DIRECTORY)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"directory: {type(e).__name__}: {e}; kept the last copy")
    return saved.get("entries") or []


def _plain(s):
    s = unicodedata.normalize("NFKD", s or "")
    return re.sub(r"[^a-z ]", "", "".join(c for c in s if not unicodedata.combining(c)).lower().replace("-", " ")).strip()


def directory_match(p, h, entries, used):
    """The index of the directory entry for people-file member p of house h, or None: the same email, else the same
    surname (the directory's may be longer: "Keohokapu-Lee Loy" for Sue Lee Loy) and first name."""
    email = (p.get("email") or "").lower()
    for i, (eh, name, em, phone) in enumerate(entries):
        if eh == h and i not in used and email and em == email:
            return i
    fam, given = _plain(p.get("dataName")), _plain(p["name"]).split()
    for i, (eh, name, em, phone) in enumerate(entries):
        if eh != h or i in used or "," not in name:
            continue
        last, first = (_plain(x) for x in name.split(",", 1))
        last, first = re.sub(r"\b(?:jr|sr|ii|iii|iv)\b", "", last).strip(), first.split()
        if fam and given and first and (last == fam or last.endswith(" " + fam)) and (
                given[0] in first or first[0] in given):
            return i
    return None


def official(session):
    """The members from the Legislature's own list of legislators (states/hi/capitol.py's read_legislators(),
    data/hi/legislators.json, 2026-12-18; the mirror its IT asked programs to use): party, district, post, Capitol room,
    phone, email and page for each member serving. A member in the last contacts file of the session (same seat, the
    same person by seated.same_member()) keeps its name ("Sue Lee Loy", "Tim Richards": as Open States wrote them, the
    form the site has used) and photo; a new one takes the list's name ("Cov Ratcliffe" from "Ratcliffe, M. Cov"). A
    seat the list has no serving member for (Senate 18 on 2026-12-18: Michelle Kidani's term ended June 30, and her
    appointed successor, Danielle Bass, isn't listed yet) keeps the last file's member, else Open States' people file's,
    printed. None when the list was never read or is short: Open States' file then, as before."""
    from states.seated import same_member
    from states.hi import capitol as CAP
    serving = CAP.legislators()
    if len(serving) < 70:
        return None
    try:
        before = json.load(open(os.path.join(P.DATA, f"contacts_{session}.json"), encoding="utf-8")).get("people") or {}
    except (OSError, ValueError):
        before = {}
    people, notes = {}, []
    for m in sorted(serving, key=lambda m: (m["house"], m["district"])):
        sid = f"{m['house']}:{m['district']}"
        name = f"{CAP.given(m['first'])} {m['last']}".strip()
        old = before.get(sid)
        if old and not same_member(old.get("name") or "", name, (old.get("email"), m["email"])):
            old = None
        if old:
            name = old["name"]
        d = m["phone"]
        ph = f"{d[:3]}-{d[3:6]}-{d[6:]}" if len(d) == 10 else None
        post = re.sub(r"^Asst\.\s*", "Assistant ", m["post"]) or None  # ("Asst. Minority Leader": written out)
        people[sid] = {
            "name": name, "key": name_key(name), "id": (old or {}).get("id"),
            "party": {"D": "Democratic", "R": "Republican", "G": "Green", "I": "Independent"}.get(m["party"], m["party"]),
            "email": m["email"] or (old or {}).get("email") or None, "form": None, "phone": ph,
            "phones": [["Capitol", ph]] if ph else [],
            "url": f"https://www.capitol.hawaii.gov/legislature/memberpage.aspx?member={m['member']}" if m["member"] else (old or {}).get("url"),
            "image": (old or {}).get("image"), "office": f"Room {m['room']}" if m["room"] else "",
            "position": post, "places": f"District {m['district']}",
            "dataName": (old or {}).get("dataName") if old else m["last"]}
    rows = {}
    try:
        import csv
        for r in csv.DictReader(open(os.path.join(P.DATA, "openstates_people.csv"), encoding="utf-8")):
            h = C.ORG.get(r.get("current_chamber"))
            if h and (r.get("current_district") or "").isdigit():
                rows[f"{h}:{int(r['current_district'])}"] = r
    except OSError:
        pass
    for h, n in (("S", 25), ("H", 51)):
        for i in range(1, n + 1):
            sid = f"{h}:{i}"
            if sid in people:
                continue
            if sid in before:
                people[sid] = before[sid]
                notes.append(f"{sid}: no serving member on the Legislature's list; kept {before[sid].get('name')} from the last contacts")
            elif sid in rows:
                r = rows[sid]
                people[sid] = {"name": r["name"], "key": name_key(r["name"]), "id": None,
                               # (the owner's rule, 2026-12-30: an address the legislature gives, or two copies agree on; Open States' alone isn't shown)
                               "party": r.get("current_party") or "", "email": None, "form": None,
                               "phone": None, "phones": [], "url": None, "image": None, "office": "", "position": None,
                               "places": f"District {i}", "dataName": r.get("family_name") or r["name"].split()[-1]}
                notes.append(f"{sid}: no serving member on the Legislature's list; {r['name']} from Open States' people file")
            else:
                notes.append(f"{sid}: no member found")
    return people, notes


def from_openstates():
    """Open States' people file (the source until 2026-12-18; now the fallback), with the PAR directory's phones."""
    people = {}
    for h, seat, full, fam, given, party in C.people(openstates=True):
        people[seat] = {"name": full, "key": name_key(full), "id": None, "party": {"D": "Democratic", "R": "Republican"}.get(party, party),
                        "email": None, "form": None, "phone": None, "phones": [], "url": None, "image": None, "office": "",
                        "position": None, "places": f"District {seat.split(':')[1]}", "dataName": fam}
    import csv
    for r in csv.DictReader(open(os.path.join(P.DATA, "openstates_people.csv"), encoding="utf-8")):
        h = C.ORG.get(r.get("current_chamber"))
        if not h or not (r.get("current_district") or "").isdigit():
            continue
        p = people.get(f"{h}:{int(r['current_district'])}")
        if not p:
            continue
        links = [u for u in (r.get("links") or "").split(";") if u]
        p["email"] = None  # (the owner's rule, 2026-12-30: an address the legislature gives, or two copies agree on; Open States' alone isn't shown)
        p["url"] = next((u for u in links if "memberpage" in u and "year=" not in u), links[0] if links else None)
        # Photos hosted on the Legislature's own site are left out: test pages loading them would be automated requests
        # to a site that turns them away.
        img = r.get("image") or ""
        p["image"] = img.replace("http://", "https://") if img and "capitol.hawaii.gov" not in img else None
    entries, used = directory(), set()
    for sid, p in sorted(people.items()):
        i = directory_match(p, sid[0], entries, used)
        if i is None:
            continue
        used.add(i)
        d = entries[i][3]
        p["phone"] = f"{d[:3]}-{d[3:6]}-{d[6:]}"
        p["phones"] = [["Capitol", p["phone"]]]
        p["email"] = p["email"] or entries[i][2]
    return people


def build(session):
    got = official(session)
    if got:
        people, notes = got
        for n in notes:
            print(f"contacts {session}: {n}")
    else:
        print(f"contacts {session}: the Legislature's list of legislators wasn't read; Open States' people file instead")
        people = from_openstates()
    comms = {"S": {}, "H": {}}
    for (h, name), seats in sorted(committees(session).items()):
        members = sorted(people[s]["name"] for s in seats if s in people)
        comms[h][committee_key(name)] = {"name": name, "chair": None, "meets": None, "members": members}
    leaders = {}
    for h, (name, role, _) in P.LEADERS.items():
        hit = next((p for sid, p in people.items() if sid[0] == h and p["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return {"session": session, "fetched": datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M"),
            "people": people, "since": {}, "senateCommittees": comms["S"], "assemblyCommittees": comms["H"],
            "leaders": leaders, "assemblyMembers": {}, "kept": []}


RESULTS = "https://elections.hawaii.gov/wp-content/results/{}%20{}/summary.txt"  # (year, "General" or "Primary")
ELECTED = os.path.join(P.DATA, "elected_{}.json")


def contests(body):
    """The Office of Elections' summary.txt (tab-separated: contest, candidate "(D) CASE, Ed", party, votes) as
    {(house, district): [(votes, "CASE, Ed", party)]} for the State Senator and State Representative contests."""
    out = defaultdict(list)
    for line in body.decode("latin-1").splitlines():
        r = line.split("\t")
        if len(r) < 21 or r[0].startswith("#"):
            continue
        m = re.match(r'"?State (Senator|Representative), Dist (\d+)', r[1])
        if not m:
            continue
        cand = r[15].strip('"')
        pm = re.match(r"\((\w)\)\s*(.+)", cand)
        party, name = (pm.group(1), pm.group(2)) if pm else (r[4].strip(), cand)
        row = (int(r[20]), name.strip(), party)
        key = ("S" if m.group(1) == "Senator" else "H", int(m.group(2)))
        if row not in out[key]:
            out[key].append(row)
    return out


def election_results(year):
    """The seats filled at the even year's elections, from the Office of Elections' result files (elections.hawaii.gov;
    robots.txt bars only its calendars): the general election's winner of each contest, and for a seat with no general
    election contest, its primary's (a candidate unopposed after the primary is elected then: in 2026 twenty House and
    nine Senate seats). Saved as data/hi/elected_<year>.json, read weekly from November to January. {sid: {name, party}}."""
    try:
        saved = json.load(open(ELECTED.format(year)))
    except (OSError, ValueError):
        saved = {}
    if saved.get("read", "") >= time.strftime("%Y-%m-%d", time.localtime(time.time() - 7 * 86400)) and saved.get("seats"):
        return saved["seats"]
    try:
        general = contests(_get(RESULTS.format(year, "General")))
        primary = contests(_get(RESULTS.format(year, "Primary")))
    except Exception as e:
        print(f"election results: {type(e).__name__}: {e}; kept the last copy")
        return saved.get("seats") or {}
    seats = {}
    for (h, d), rows in general.items():
        votes, name, party = max(rows)
        if party not in ("D", "R", "G", "L", "N"):
            # A candidate listed without a party (2026's House District 43: the Republican primary tied, both on the
            # general ballot): the party of their primary.
            party = next((p for (ph, pd), prow in primary.items() if (ph, pd) == (h, d)
                          for v, n, p in prow if n == name and p), party)
        seats[f"{h}:{d}"] = {"name": name, "party": party, "votes": votes, "how": "general"}
    for (h, d), rows in primary.items():
        sid = f"{h}:{d}"
        if sid in seats:
            continue
        # No general election contest: one candidate was left after the primary (the only party's winner; a
        # nonpartisan candidate who didn't qualify for the general, as in 2026's House Districts 24 and 37).
        votes, name, party = max(rows)
        seats[sid] = {"name": name, "party": party, "votes": votes, "how": "primary"}
    if len([s for s in seats if s[0] == "H"]) < 51:
        print(f"election results {year}: only {len(seats)} seats; kept the last copy")
        return saved.get("seats") or {}
    out = {"read": time.strftime("%Y-%m-%d"), "source": RESULTS.format(year, "General"), "seats": seats}
    with open(ELECTED.format(year), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print(f"election results {year}: {len(seats)} seats")
    return seats


def sitting(session):
    """A Legislature's members from election day (balance.py's TAKE_OFFICE_EARLY: Hawaii's take office when elected)
    while the people file still lists the last Legislature: each seat filled at the election (election_results()), the
    other Senate seats' holdover senators from the last contacts, named, emailed and phoned as the PAR's directory of
    the new Legislature lists them (directory(): "McDermott, Bob" matched to "MCDERMOTT, Bob" by surname and first
    name), and merged with the last contacts (seated.merge(): returning members keep their names as the bills spell
    them and their pages). Written as contacts_<session>.json, which build_data.py's seated() makes the members in
    office; None without results."""
    from states import seated
    results = election_results(session - 1)
    if not results:
        return None
    older = [s for s in C.sessions() if s < session]
    try:
        before = json.load(open(os.path.join(P.DATA, f"contacts_{max(older)}.json")))["people"] if older else {}
    except (OSError, ValueError, KeyError):
        before = {}
    entries = directory()
    seats = {}
    for h, n in (("S", 25), ("H", 51)):
        for d in range(1, n + 1):
            sid = f"{h}:{d}"
            r = results.get(sid)
            if r:
                last, _, first = r["name"].partition(",")
                seats[sid] = {"name": f"{first.strip()} {last.strip().title()}", "party": r["party"],
                              "ballot": (last.strip(), first.strip())}
            elif h == "S" and sid in before:  # a holdover senator (half the Senate is elected each time)
                p = before[sid]
                seats[sid] = {"name": p["name"], "party": p.get("party"), "ballot": (p.get("dataName") or p["name"].split()[-1],
                                                                                     p["name"].split()[0])}
    used = set()
    for sid, s in seats.items():
        last, first = (_plain(x) for x in s.pop("ballot"))
        last = re.sub(r"\b(?:jr|sr|ii|iii|iv)\b", "", last).strip()
        same = []
        for i, (eh, name, em, ph) in enumerate(entries):
            if eh != sid[0] or i in used or "," not in name:
                continue
            dl, df = (_plain(x) for x in name.split(",", 1))
            dl = re.sub(r"\b(?:jr|sr|ii|iii|iv)\b", "", dl).strip()
            if dl == last or dl.endswith(" " + last) or last.endswith(" " + dl):
                # (first names differ: "Daynette (Dee)" on the ballot is "Dee"; "Chris" is "Christopher L.")
                same.append((i, bool(set(df.split()) & set(first.split())) or df[:1] == first[:1]))
        if len(same) > 1:
            same = [x for x in same if x[1]]
        if len(same) == 1:
            i = same[0][0]
            eh, name, em, ph = entries[i]
            used.add(i)
            given = re.sub(r"\s*[\"“][^\"”]*[\"”]", "", name.split(",", 1)[1]).strip()
            s["name"] = f"{given} {name.split(',', 1)[0].strip()}"
            s["email"], s["phone"] = em, f"{ph[:3]}-{ph[3:6]}-{ph[6:]}"
            s["phones"] = [["Capitol", s["phone"]]]
    missing = [e[1] for i, e in enumerate(entries) if i not in used]
    if missing:
        print(f"directory: not matched to a seat: {'; '.join(missing)}")
    people = seated.merge(seats, before)
    for sid, p in people.items():
        p["places"] = f"District {sid.split(':')[1]}"
        if p["dataName"] == p["name"]:
            p["dataName"] = p["name"].split()[-1]
    return seated.write(os.path.join(P.DATA, f"contacts_{session}.json"), session, people, P.TIMEZONE, {},
                        "the Office of Elections' 2026 results, the holdover senators and the PAR's directory")


def ended(session):
    """A Legislature that has ended keeps its member list as it stood: written again from the list of today's legislators
    (until 2027-01-01), it took today's date, so its votes lost their seats (seated.own_time()), and it would have named
    the next Legislature's members. A 2025 file written since is put back with its own members (members_2025.json), its
    contact details kept where the member is the same. False when there is no list yet: built as before."""
    from states.legiscan_convert import of_its_time
    from states.seated import same_member
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    try:
        d = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not d.get("people"):
        return False
    own = os.path.join(os.path.dirname(os.path.abspath(__file__)), f"members_{session}.json")
    if of_its_time(d, session) or not os.path.exists(own):
        print(f"contacts {session}: the Legislature has ended; its member list is kept")
        return True
    people, back = {}, 0
    for sid, (name, party, family) in json.load(open(own, encoding="utf-8"))["members"].items():
        p = d["people"].get(sid)
        if not p or not same_member(p.get("name") or "", name):
            back += 1
            p = {"name": name, "key": name_key(name), "id": None, "party": party, "email": None, "form": None, "phone": None,
                 "phones": [], "url": None, "image": None, "office": "", "position": None,
                 "places": f"District {sid.split(':')[1]}", "dataName": family}
        people[sid] = p
    d["people"], d["fetched"] = people, f"{session + 1}-12-31 00:00"
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1, ensure_ascii=False)
    os.replace(path + ".tmp", path)
    print(f"contacts {session}: the Legislature's own member list put back ({back} members who had been replaced)")
    return True


def main(sessions):
    import balance
    from datetime import date
    nxt = max(C.sessions()) + 2
    if balance.in_office_from("hi", nxt) <= date.today() and len(sys.argv) == 1:
        sitting(nxt)  # the next Legislature's members, sitting from election day, before its first bills
    for session in sessions:
        if session + 1 < datetime.now(ZoneInfo(P.TIMEZONE)).year and ended(session):
            continue
        out = build(session)
        if len(out["people"]) < 70:
            raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
        path = os.path.join(P.DATA, f"contacts_{session}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1, ensure_ascii=False)
        ppl = out["people"].values()
        print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
              f"{sum(1 for p in ppl if p['phone'])} with a phone), "
              f"{len(out['senateCommittees'])} Senate and {len(out['assemblyCommittees'])} House committees, leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    main([int(sys.argv[1])] if len(sys.argv) > 1 else C.sessions())

#!/usr/bin/env python3
"""The City Council's members and committees, as data/nyc/contacts_<session>.json in the shape build_data.py reads, and the
neighborhoods of each council district for "Find your Council Member" (data/nyc/district_towns.json, district_names.json).

From the Council's Legistar records (states/nyc/fetch.py: officerecords.json for seats, posts, committees and emails;
persons.json for the district and City Hall offices and phones) and one page of the Council's own site,
https://council.nyc.gov/districts/ (robots.txt allows it, with a 10-second crawl delay; read once a day, kept in
data/nyc/members/districts.html): each district's member, borough, party (Legistar has no party) and neighborhoods.
A neighborhood listed for several districts is split evenly among them (the page names neighborhoods, not their
shares). Seats are "I:1" to "I:51" (P.LOWER); a past session lists the members who held each seat then, without posts.
Usage: python3 states/nyc/contacts.py
"""
import html, json, os, re, sys, time, urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.nyc import convert as C
from states.nyc import profile as P

H = P.LOWER
ROOT = os.path.join(P.DATA, "legistar")
FOLDER = os.path.join(P.DATA, "members")
PAGE = "https://council.nyc.gov/districts/"
EVERY = 20 * 3600
PARTY = {"Democrat": "Democratic", "Republican": "Republican"}


def districts_page():
    path = os.path.join(FOLDER, "districts.html")
    if not os.path.exists(path) or time.time() - os.path.getmtime(path) > EVERY:
        req = urllib.request.Request(PAGE, headers={"User-Agent": "statebilltracker.org"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                page = r.read().decode("utf-8", "replace")
            if page.count("district-") > 50:
                os.makedirs(FOLDER, exist_ok=True)
                open(path, "w").write(page)
        except Exception as e:
            print(f"districts page: {type(e).__name__} (keeping the last copy)")
    try:
        page = open(path).read()
    except OSError:
        return {}
    return parse(page)


# The same page as it read during an earlier term (states/nyc/archive/districts_<session>.html: the Internet Archive's
# copies of council.nyc.gov/districts/ from June 2023 and June 2025, read once on 2026-12-20 and kept here, since Legistar
# has no party and the live page lists only today's members).
ARCHIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "archive")


def archived_page(session):
    try:
        return parse(open(os.path.join(ARCHIVE, f"districts_{session}.html"), encoding="utf-8", errors="replace").read())
    except OSError:
        return {}


def parse(page):
    out = {}
    for row in re.findall(r"(?s)<tr[^>]*>(.*?)</tr>", page):
        cells = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", c))).strip() for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", row)]
        if len(cells) >= 6 and cells[0].isdigit():
            # (The member's head shot: the Council's own, kept in its GitHub repository NewYorkCityCouncil/districts.)
            img = re.search(r'<img[^>]*src="(https://raw\.githubusercontent\.com/NewYorkCityCouncil/[^"]+)"', row)
            out[int(cells[0])] = {"name": cells[1], "borough": cells[3], "party": PARTY.get(cells[4], cells[4]),
                                  # (The list's last item comes as "and Bath Beach", "and the Columbia Waterfront": the
                                  # "and" (and a "the" after it) left out, 2026-12-25.)
                                  "places": [(lambda q: q[:1].upper() + q[1:])(re.sub(r"^(?:and\s+)?(?:the\s+(?=[A-Z][a-z]+ Waterfront))?(?:parts of\s+)?", "", p.strip(), flags=re.I))
                                             for p in re.split(r",|\s+and\s+(?=(?:the\s+|parts of\s+)?[A-Z])", cells[5]) if p.strip()],
                                  "image": html.unescape(img.group(1)) if img else None}
    return out


def load(name, default):
    try:
        return json.load(open(os.path.join(ROOT, name)))
    except (OSError, ValueError):
        return default


def phone(s):
    d = re.sub(r"\D", "", s or "")
    return f"({d[:3]}) {d[3:6]}-{d[6:10]}" if len(d) == 10 else (s or "").strip()


def main():
    orc = load("officerecords.json", [])
    persons = {p["PersonId"]: p for p in load("persons.json", [])}
    page = districts_page()
    today = date.today().isoformat()
    fetched = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    # Neighborhoods and district names (fixed until the next redistricting; rewritten when the page is read).
    if page:
        towns = {}
        for d, x in sorted(page.items()):
            for p in x["places"]:
                towns.setdefault(p, []).append(d)
        rows = [[name, "", [[d, round(100 / len(ds))] for d in ds]] for name, ds in sorted(towns.items(), key=lambda x: x[0].lower())]  # (case aside: "DUMBO" after "Downtown Brooklyn")
        json.dump(rows, open(os.path.join(P.DATA, "district_towns.json"), "w"), ensure_ascii=False)
        json.dump({H: {str(d): f"District {d} ({x['borough']})" for d, x in sorted(page.items())}},
                  open(os.path.join(P.DATA, "district_names.json"), "w"), ensure_ascii=False)

    for s in C.sessions():
        start, end = f"{s}-01-01", f"{P.session_end(s)}-12-31"
        cur = start <= today <= end
        on = today if cur else end
        then = {} if cur else archived_page(s)
        people = {}
        for r in orc:
            if r.get("OfficeRecordBodyName") != "City Council":
                continue
            if not ((r.get("OfficeRecordStartDate") or "")[:10] <= on <= (r.get("OfficeRecordEndDate") or "9999")[:10]):
                continue
            name = C.clean(r.get("OfficeRecordFullName"))
            m = re.match(r"District (\d+)", C.clean(r.get("OfficeRecordExtraText")))
            # (2022-23's records name no district: the archived page's member of that name.)
            d = int(m.group(1)) if m else next((k for k, x in then.items() if name_key(x.get("name", "")) == name_key(name)), None)
            if not d:
                continue
            pr = persons.get(r["OfficeRecordPersonId"]) or {}
            # (A past term's member: the page as it read then, when it names them; else today's, for one still sitting.)
            pg = then.get(d) if name_key((then.get(d) or {}).get("name", "")) == name_key(name) else page.get(d) or {}
            phones = []
            if pr.get("PersonPhone"):
                phones.append(["District office", phone(pr["PersonPhone"])])
            if pr.get("PersonPhone2"):
                phones.append(["City Hall office", phone(pr["PersonPhone2"])])
            office = ", ".join(x for x in (pr.get("PersonAddress1"), pr.get("PersonCity1"), " ".join(y for y in (pr.get("PersonState1"), pr.get("PersonZip1")) if y)) if x)
            post = C.clean(r.get("OfficeRecordTitle"))
            people[f"{H}:{d}"] = {
                "name": name, "key": name_key(name), "id": r["OfficeRecordPersonId"],
                # (The page's party is today's: a past session's member who has left gets none.)
                "party": pg.get("party") if cur or name_key(pg.get("name", "")) == name_key(name) else None,
                "email": C.clean(r.get("OfficeRecordEmail")) or C.clean(pr.get("PersonEmail")) or None, "form": None,
                "phone": phones[0][1] if phones else None, "phones": phones,
                "url": f"https://council.nyc.gov/district-{d}/",
                # (The head shot as "headshot", not "image": photos.py's nyc_council() shrinks the 2-4 MB originals.)
                "image": None, "headshot": pg.get("image") if cur or name_key(pg.get("name", "")) == name_key(name) else None, "office": office or None,
                "position": post if cur and post not in ("Council Member", "") else None,
                "places": ", ".join(pg.get("places") or []), "dataName": name,
            }
        comms = {}
        if cur:
            for r in orc:
                b = C.clean(r.get("OfficeRecordBodyName"))
                cname = C.comm_name(b)
                if not cname or not ((r.get("OfficeRecordStartDate") or "")[:10] <= today <= (r.get("OfficeRecordEndDate") or "9999")[:10]):
                    continue
                c = comms.setdefault(committee_key(cname), {"name": cname, "chair": None, "coChairs": [], "viceChair": None, "meets": None,
                                                          "url": "https://council.nyc.gov/committees/", "members": []})
                who = C.clean(r.get("OfficeRecordFullName"))
                t = C.clean(r.get("OfficeRecordTitle")).lower()
                if t == "chairperson":
                    c["chair"] = who
                elif t == "co-chair":
                    c["coChairs"].append(who)
                if who not in c["members"]:
                    c["members"].append(who)
            for c in comms.values():
                c["members"].sort()
        lead = P.LEADERS.get(H)
        out = {"session": s, "fetched": fetched, "people": people, "since": {}, "senateCommittees": {},
               "assemblyCommittees": comms, "leaders": {H: {"name": lead[0], "role": lead[1]}} if cur and lead else {},
               "assemblyMembers": {}, "kept": []}
        path = os.path.join(P.DATA, f"contacts_{s}.json")
        json.dump(out, open(path + ".tmp", "w"), ensure_ascii=False)
        os.replace(path + ".tmp", path)
        print(f"{s}: {len(people)} members, {len(comms)} committees, parties {sum(1 for p in people.values() if p['party'])}")


if __name__ == "__main__":
    main()

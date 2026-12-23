#!/usr/bin/env python3
"""The City Council's members and committees, as data/sea/contacts_<session>.json in the shape build_data.py reads, and
each district's name (data/sea/district_names.json: {"C": {"1": "District 1 (West Seattle, ...)", "8": "Position 8
(citywide)"}}).

From the Council's Legistar records (states/sea/fetch.py: officerecords.json for members' dates, posts, committees and
emails) and one page of the Council's own site, https://www.seattle.gov/council/members (robots.txt allows it; read once a
day, kept in data/sea/members/members.html): each member's seat, phone, email, page and head shot (the Council's own,
300 pixels square). Seats are "C:1" to "C:9" (seats.py: 8 and 9 are the citywide positions); a past session lists the
members who held each seat at its end, without posts.
Usage: python3 states/sea/contacts.py
"""
import html, json, os, re, sys, time, urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.sea import convert as C
from states.sea import profile as P
from states.sea import seats as S

H = P.LOWER
ROOT = os.path.join(P.DATA, "legistar")
FOLDER = os.path.join(P.DATA, "members")
SITE = "https://www.seattle.gov"
PAGE = SITE + "/council/members"
EVERY = 20 * 3600


def members_page():
    path = os.path.join(FOLDER, "members.html")
    if not os.path.exists(path) or time.time() - os.path.getmtime(path) > EVERY:
        req = urllib.request.Request(PAGE, headers={"User-Agent": "statebilltracker.org"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                page = r.read().decode("utf-8", "replace")
            if page.count("boardMemberName") >= 9:
                os.makedirs(FOLDER, exist_ok=True)
                open(path, "w").write(page)
        except Exception as e:
            print(f"members page: {type(e).__name__} (keeping the last copy)")
    try:
        return parse(open(path).read())
    except OSError:
        return {}


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def parse(page):
    """{seat: {name, line, phone, email, url, image}} from the page's member blocks."""
    out = {}
    for block in re.split(r'<div class="row borderBottomNone boardMember">', page)[1:]:
        name = text((re.search(r'(?s)<h2 class="boardMemberName">(.*?)</h2>', block) or [None, ""])[1])
        line = text((re.search(r'(?s)<div class="boardMemberProfTitle">(.*?)</div>', block) or [None, ""])[1])
        m = re.match(r"(District|Position) (\d)\b", line)
        if not name or not m:
            continue
        img = re.search(r'<img[^>]*src="([^"]+)"', block)
        url = re.search(r'href="(/council/members/[a-z-]+)"', block)
        phone = re.search(r"\((\d{3})\) (\d{3})-(\d{4})", block)
        email = re.search(r'mailto:([^"?]+)', block)
        out[int(m.group(2))] = {
            "name": name, "line": line,
            "phone": f"({phone.group(1)}) {phone.group(2)}-{phone.group(3)}" if phone else None,
            "email": email.group(1).strip() if email else None,
            "url": SITE + url.group(1) if url else PAGE,
            "image": SITE + html.unescape(img.group(1)).replace(" ", "%20") if img else None,
        }
    return out


def load(name, default):
    try:
        return json.load(open(os.path.join(ROOT, name)))
    except (OSError, ValueError):
        return default


def main():
    orc = load("officerecords.json", [])
    page = members_page()
    today = date.today().isoformat()
    fetched = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")

    # Each seat's name: the page's line for districts ("District 1 (West Seattle, ...)"); the citywide positions plainly.
    if page:
        names = {}
        for d in range(1, 10):
            x = page.get(d)
            if d in P.AT_LARGE:
                names[str(d)] = f"Position {d} (citywide)"
            elif x:
                names[str(d)] = x["line"]
        json.dump({H: names}, open(os.path.join(P.DATA, "district_names.json"), "w"), ensure_ascii=False)
        # (The table in seats.py against the page: a new member or a seat change shows here first.)
        now = S.holders(today)
        for d, x in sorted(page.items()):
            if S.key(now.get(d, "")) != S.key(x["name"]):
                print(f"WARNING: seattle.gov names {x['name']} for seat {d}, seats.py {now.get(d)}: update states/sea/seats.py")

    recs = [r for r in orc if r.get("OfficeRecordBodyName") == "City Council"]
    for s in C.sessions():
        start, end = f"{s}-01-01", f"{P.session_end(s)}-12-31"
        cur = start <= today <= end
        on = today if cur else end
        people = {}
        for seat, who in sorted(S.holders(on).items()):
            r = next((r for r in sorted(recs, key=lambda r: r.get("OfficeRecordStartDate") or "", reverse=True)
                      if S.key(r.get("OfficeRecordFullName")) == S.key(who)), None)
            name = C.clean(r.get("OfficeRecordFullName")) if r else who
            pg = page.get(seat) if cur and S.key((page.get(seat) or {}).get("name")) == S.key(name) else {}
            # (The page's own name where it has one: "Bob Kettle", "Rob Saka".)
            name = pg.get("name") or re.sub(r"\s+", " ", name)
            post = C.clean(r.get("OfficeRecordTitle")) if r else ""
            people[f"{H}:{seat}"] = {
                "name": name, "key": name_key(name), "id": r.get("OfficeRecordPersonId") if r else None,
                "party": None,
                "email": pg.get("email") or (C.clean(r.get("OfficeRecordEmail")) if r else None) or None, "form": None,
                "phone": pg.get("phone"), "phones": [["City Hall office", pg["phone"]]] if pg.get("phone") else [],
                "url": pg.get("url") or PAGE,
                # (The head shot as "headshot", not "image": photos.py's roster (nyc_council) shrinks it, as New York
                # City's and Chicago's.)
                "image": None, "headshot": pg.get("image"),
                "office": "Seattle City Hall, 600 4th Ave, Floor 2, Seattle, WA 98104" if cur else None,
                "position": "Council President" if cur and post == "Council President" else None,
                "places": "", "dataName": C.clean(r.get("OfficeRecordFullName")) if r else name,
            }
        comms = {}
        # (Only committees Legistar marks active: records of 2024-25's committees run on past their end, 2026-12-23.)
        active = {C.clean(x.get("BodyName")) for x in load("bodies.json", []) if x.get("BodyActiveFlag") == 1}
        if cur:
            for r in orc:
                cname = C.comm_name(r.get("OfficeRecordBodyName"))
                if not cname or C.clean(r.get("OfficeRecordBodyName")) not in active or not ((r.get("OfficeRecordStartDate") or "")[:10] <= today <= (r.get("OfficeRecordEndDate") or "9999")[:10]):
                    continue
                c = comms.setdefault(committee_key(cname), {"name": cname, "chair": None, "coChairs": [], "viceChair": None, "meets": None,
                                                          "url": "https://www.seattle.gov/council/meetings/committees-and-agendas", "members": []})
                who = re.sub(r"\s+", " ", C.clean(r.get("OfficeRecordFullName")))
                t = C.clean(r.get("OfficeRecordTitle")).lower()
                if t in ("chair", "chairperson"):
                    c["chair"] = who
                elif t in ("vice chair", "vice-chair"):
                    c["viceChair"] = who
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
        print(f"{s}: {len(people)} members, {len(comms)} committees, photos {sum(1 for p in people.values() if p['headshot'])}")


if __name__ == "__main__":
    main()

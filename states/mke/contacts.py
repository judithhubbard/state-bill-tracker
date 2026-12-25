#!/usr/bin/env python3
"""The Common Council's members and committees, as data/mke/contacts_<session>.json in the shape build_data.py reads.

From the Council's Legistar records (states/mke/fetch.py: officerecords.json for members' dates, committees and their
chairs; persons.json for names and emails) and the Council's own pages on city.milwaukee.gov (robots.txt allows them;
read once a day, one a second, kept in data/mke/members/): the members page, https://city.milwaukee.gov/CommonCouncil
(each district's member, head shot and page), and each district's page (/commoncouncil/council-members/district<N>: the
office phone, marked with a phone icon; the fax beside it is left out). Seats are "F:1" to "F:15" (seats.py).

Emails: the district pages hide each address behind Cloudflare's email protection (the "[email protected]" links). They
are decoded on these district pages only (the owner's yes, 2026-12-25, as Nevada's of 2026-12-07: CLAUDE.md), and only an
address at milwaukee.gov naming the member (surname's first five letters or the first name: "rjbauma", "Marina") is
kept; without one, Legistar's (PersonEmail, else the office record's), else the district office's ("aide1"). Other
aides', the web help desk's and others' are left out.
Usage: python3 states/mke/contacts.py
"""
import html, json, os, re, sys, time, unicodedata, urllib.request
from datetime import date, datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.mke import convert as C
from states.mke import profile as P
from states.mke import seats as S

H = P.LOWER
ROOT = os.path.join(P.DATA, "legistar")
FOLDER = os.path.join(P.DATA, "members")
SITE = "https://city.milwaukee.gov"
PAGE = SITE + "/CommonCouncil"
EVERY = 20 * 3600
OFFICE = "City Hall, 200 E. Wells Street, Room 205, Milwaukee, WI 53202"


def get(url, path, test):
    """A page, read at most once in EVERY seconds (the last good copy kept); "" when there's none."""
    if not os.path.exists(path) or time.time() - os.path.getmtime(path) > EVERY:
        time.sleep(1.1)
        req = urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                page = r.read().decode("utf-8", "replace")
            if test(page):
                os.makedirs(FOLDER, exist_ok=True)
                open(path, "w").write(page)
            else:
                print(f"{url}: not the page expected (keeping the last copy)")
        except Exception as e:
            print(f"{url}: {type(e).__name__} (keeping the last copy)")
    try:
        return open(path).read()
    except OSError:
        return ""


def fold(s):
    """Lower case without accents: "Pérez" and "Perez" alike."""
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).lower()


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def members_page():
    """{district: {name, image, url}} from the members page's head shots ("Common Council Member Andrea M. Pratt 1st
    District")."""
    page = get(PAGE, os.path.join(FOLDER, "members.html"), lambda p: p.count("Headshots/") >= 15)
    out = {}
    for m in re.finditer(r'<a href="(/District(\d+))"[^>]*>\s*<img[^>]*alt="Common Council Member ([^"]+?) (\d+)(?:st|nd|rd|th) District"[^>]*src="([^"]+)"', page):
        d = int(m.group(2))
        if d == int(m.group(4)) and 1 <= d <= 15:
            out[d] = {"name": html.unescape(m.group(3)).strip(), "image": SITE + html.unescape(m.group(5)).split("?")[0].replace(" ", "%20"),
                      "url": f"{SITE}/CommonCouncil/Council-Members/District{d}"}
    return out


CF_CODE = re.compile(r'(?:/cdn-cgi/l/email-protection#|data-cfemail=")([0-9a-fA-F]+)')


def cf_emails(page):
    """The milwaukee.gov addresses a page hides with Cloudflare's email protection (the hex's first byte is the key, each
    byte after it XOR the key one character): only on the district pages, by the owner's yes of 2026-12-25."""
    out = []
    for code in CF_CODE.findall(page):
        try:
            b = bytes.fromhex(code)
            addr = "".join(chr(x ^ b[0]) for x in b[1:]).split("?")[0].strip()
        except (ValueError, IndexError):
            continue
        if re.fullmatch(r"[A-Za-z0-9._-]+@milwaukee\.gov", addr) and addr.lower() not in [a.lower() for a in out]:
            out.append(addr)
    return out


def own_email(addrs, name):
    """The address naming the member: its local part holds the surname's first five letters or the whole first name."""
    words = [fold(w) for w in re.findall(r"[^\W\d_]+", name) if len(w) > 1 and fold(w) not in ("jr", "sr", "ii", "iii", "iv")]
    if not words:
        return None
    first, last = words[0], words[-1]
    for a in addrs:
        local = fold(a.split("@")[0])
        if last[:5] in local or (len(first) > 3 and first in local):
            return a
    return None


def office_email(addrs, d):
    """The district office's own address ("aide1@milwaukee.gov"), for a member whose page gives no address of their own."""
    return next((a for a in addrs if a.lower().split("@")[0] == f"aide{d}"), None)


def district_page(d):
    """{phone, emails} from a district's page: the number beside the phone icon (fa-mobile; the fax has fa-fax), and the
    addresses hidden by Cloudflare (cf_emails)."""
    page = get(f"{SITE}/commoncouncil/council-members/district{d}", os.path.join(FOLDER, f"district{d}.html"),
               lambda p: "Committee Assignments" in p or "fa-mobile" in p)
    phone = re.search(r'(?s)fa-mobile"[^>]*>(?:(?![0-9]{3}[-. ][0-9]{3}[-. ][0-9]{4}).){0,200}?([0-9]{3})[-. ]([0-9]{3})[-. ]([0-9]{4})', page)
    return {"phone": f"({phone.group(1)}) {phone.group(2)}-{phone.group(3)}" if phone else None, "emails": cf_emails(page)}


def load(name, default):
    try:
        return json.load(open(os.path.join(ROOT, name)))
    except (OSError, ValueError):
        return default


def main():
    orc = load("officerecords.json", [])
    persons = {p["PersonId"]: p for p in load("persons.json", [])}
    page = members_page()
    today = date.today().isoformat()
    fetched = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    extra = {d: district_page(d) for d in sorted(page)} if page else {}

    # (seats.py's table against the 2024-28 office records' titles and the members page: a new member shows here first.)
    now = S.holders(today)
    for r in orc:
        m = re.match(r"(\d+)(?:st|nd|rd|th) District$", C.clean(r.get("OfficeRecordTitle")))
        if r.get("OfficeRecordBodyName") == "COMMON COUNCIL" and m and (r.get("OfficeRecordEndDate") or "")[:10] >= today \
                and S.DISTRICT.get(r["OfficeRecordPersonId"]) != int(m.group(1)):
            print(f"WARNING: Legistar's office record names {r.get('OfficeRecordFullName')} for district {m.group(1)}, seats.py "
                  f"{S.DISTRICT.get(r['OfficeRecordPersonId'])}: update states/mke/seats.py")
    for d, x in sorted(page.items()):
        pid = now.get(d)
        last = C.clean((persons.get(pid) or {}).get("PersonLastName")).split()[0].lower() if pid else ""
        if not last or fold(last) not in fold(x["name"]):
            print(f"WARNING: city.milwaukee.gov names {x['name']} for district {d}, seats.py {C.people().get(pid)}: update states/mke/seats.py")

    for s in C.sessions():
        start, end = S_terms(s)
        cur = start <= today <= end
        on = today if cur else end
        people = {}
        for seat, pid in sorted(S.holders(on).items()):
            p = persons.get(pid) or {}
            rec = next((r for r in sorted(orc, key=lambda r: r.get("OfficeRecordStartDate") or "", reverse=True)
                        if r.get("OfficeRecordPersonId") == pid and r.get("OfficeRecordBodyName") == "COMMON COUNCIL"), {})
            pg = page.get(seat) if cur else None
            if pg and fold(C.clean(p.get("PersonLastName")).split()[0]) not in fold(pg["name"]):
                pg = None
            name = (pg or {}).get("name") or C.people().get(pid) or C.clean(rec.get("OfficeRecordFullName"))
            phone = extra.get(seat, {}).get("phone") if pg else None
            email = (own_email(extra.get(seat, {}).get("emails") or [], name) if pg else None) \
                or C.clean(p.get("PersonEmail")) or C.clean(rec.get("OfficeRecordEmail")) \
                or (office_email(extra.get(seat, {}).get("emails") or [], seat) if pg else None) or None
            people[f"{H}:{seat}"] = {
                "name": name, "key": name_key(name), "id": pid, "party": None,
                "email": email, "form": None,
                "phone": phone, "phones": [["City Hall office", phone]] if phone else [],
                "url": (pg or {}).get("url") or PAGE,
                # (The head shot as "headshot", not "image": photos.py's roster (nyc_council) shrinks it, as the other
                # cities'.)
                "image": None, "headshot": (pg or {}).get("image"),
                "office": OFFICE if cur else None,
                "position": P.LEADERS[H][1] if cur and P.LEADERS.get(H) and name_key(P.LEADERS[H][0]) == name_key(name) else None,
                "places": "", "dataName": C.clean(rec.get("OfficeRecordFullName")) or name,
            }
        comms = {}
        if cur:
            for r in orc:
                body = C.clean(r.get("OfficeRecordBodyName"))
                cname = C.comm_name(body)
                if not cname or not ((r.get("OfficeRecordStartDate") or "")[:10] <= today <= (r.get("OfficeRecordEndDate") or "9999")[:10]):
                    continue
                pid = r.get("OfficeRecordPersonId")
                who = next((x["name"] for x in people.values() if x["id"] == pid), None)
                if not who:
                    continue
                c = comms.setdefault(committee_key(cname), {"name": cname, "chair": None, "coChairs": [], "viceChair": None, "meets": None,
                                                          "url": "https://city.milwaukee.gov/CommonCouncil/Committees", "members": []})
                t = C.clean(r.get("OfficeRecordTitle")).lower()
                if t in ("chair", "chairperson"):
                    c["chair"] = who
                elif t in ("vice chair", "vice-chair") and not c["viceChair"]:
                    c["viceChair"] = who  # (Judiciary and Legislation lists two vice chairs: the first is named, both are members)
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
        print(f"{s}: {len(people)} members, {len(comms)} committees, photos {sum(1 for p in people.values() if p['headshot'])}, "
              f"emails {sum(1 for p in people.values() if p['email'])}, phones {sum(1 for p in people.values() if p['phone'])}")


def S_terms(s):
    from states.mke import terms as T
    return T.inauguration(s), T.term_end(s)


if __name__ == "__main__":
    main()

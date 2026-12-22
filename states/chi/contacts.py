#!/usr/bin/env python3
"""The City Council's members and committees, as data/chi/contacts_<session>.json in the shape build_data.py reads.

From the City Clerk's records (states/chi/fetch.py): persons.json (each person's ward, ward office and City Hall
addresses and phones, email, ward website and photo, from the Clerk's own storage) and bodies.json (the City Council's
member records with their days, for who held each ward then; each committee's members, chair and vice chair). No party:
Chicago's alderpersons are elected without party labels. Seats are "O:1" to "O:50" (P.LOWER); a past term lists the
members who held each ward at its end, without posts. The community areas of each ward come from wards.py.
Usage: python3 states/chi/contacts.py
"""
import json, os, re, sys
from datetime import date, datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from fetch_contacts import committee_key, name_key
from states.chi import convert as C
from states.chi import profile as P
from states.chi import terms as T

H = P.LOWER
ROOT = os.path.join(P.DATA, "elms")


def load(name, default):
    try:
        return json.load(open(os.path.join(ROOT, name)))
    except (OSError, ValueError):
        return default


def phone(s):
    d = re.sub(r"\D", "", s or "")
    return f"({d[:3]}) {d[3:6]}-{d[6:10]}" if len(d) >= 10 else (s or "").strip()


def address(p, n=""):
    street = (p.get(f"address{n}") or "").strip()
    town = ", ".join(x for x in ((p.get(f"city{n}") or "").strip(), " ".join(y for y in ((p.get(f"state{n}") or "").strip(), (p.get(f"zip{n}") or "").strip()) if y)) if x)
    return ", ".join(x for x in (street, town) if x)


def main():
    persons = {p["personId"]: p for p in load("persons.json", [])}
    bodies = load("bodies.json", [])
    council = next((b for b in bodies if b.get("body") == "City Council"), {"members": []})
    today = date.today().isoformat()
    fetched = datetime.now(ZoneInfo(P.TIMEZONE)).strftime("%Y-%m-%d %H:%M")
    try:
        towns = json.load(open(P.TOWNS_PATH))
    except (OSError, ValueError):
        towns = []
    places = {}
    for name, _, parts in towns:
        for w, pct in parts:
            places.setdefault(w, []).append((pct, name))

    for s in C.sessions():
        end = T.term_end(s)
        cur = T.inauguration(s) <= today <= end
        on = today if cur else end
        people = {}
        for x in council.get("members") or []:
            w = str(x.get("ward") or "")
            if not w.isdigit() or not ((x.get("startDate") or "")[:10] <= on <= (x.get("endDate") or "9999")[:10]):
                continue
            pr = persons.get(x["personId"]) or {}
            name = C.person_name(pr.get("displayName") or x.get("displayName"))
            phones = []
            if pr.get("phone"):
                phones.append(["Ward office", phone(pr["phone"])])
            if pr.get("phone2"):
                phones.append(["City Hall office", phone(pr["phone2"].split("/")[0])])
            site = (pr.get("site") or "").strip()
            people[f"{H}:{int(w)}"] = {
                "name": name, "key": name_key(name), "id": x["personId"], "party": None,
                "email": (pr.get("email") or "").strip() or None, "form": None,
                "phone": phones[0][1] if phones else None, "phones": phones,
                "url": site if re.match(r"https?://", site) else "https://chicityclerkelms.chicago.gov/Legislative-Members/",
                # (The Clerk's own photo, as "headshot": photos.py's roster shrinks it, as New York City's.)
                "image": None, "headshot": pr.get("photo") if cur else None, "office": address(pr) or None,
                "position": None,
                "places": ", ".join(n for _, n in sorted(places.get(int(w), []), key=lambda x: (-x[0], x[1].lower()))),
                "dataName": name,
            }
        comms = {}
        if cur:
            for b in bodies:
                if b.get("bodyType") != "Committee" or not b.get("isActive"):
                    continue
                cname = C.comm_name(b.get("body"))
                if not cname:
                    continue
                c = comms.setdefault(committee_key(cname), {"name": cname, "chair": None, "coChairs": [], "viceChair": None, "meets": None,
                                                          "url": "https://chicityclerkelms.chicago.gov/Legislative-Bodies/", "members": []})
                for x in b.get("members") or []:
                    if not ((x.get("startDate") or "")[:10] <= today <= (x.get("endDate") or "9999")[:10]):
                        continue
                    if not str(x.get("ward") or "").isdigit():
                        continue  # ("Vacant, Zoning Chair" and the like)
                    who = C.person_name(x.get("displayName"))
                    t = (x.get("memberType") or "").lower()
                    if t == "chair":
                        c["chair"] = who
                    elif t == "vice chair":
                        c["viceChair"] = who
                    if who not in c["members"]:
                        c["members"].append(who)
            for c in comms.values():
                c["members"].sort(key=str.lower)
            # (Committee chairs as their posts on their pages.)
            for c in comms.values():
                for seat, p in people.items():
                    if c["chair"] and p["name"] == c["chair"]:
                        p["position"] = (p["position"] + "; " if p["position"] else "") + f"Chair, {c['name']}"
        out = {"session": s, "fetched": fetched, "people": people, "since": {}, "senateCommittees": {},
               "assemblyCommittees": comms, "leaders": {}, "assemblyMembers": {}, "kept": []}
        path = os.path.join(P.DATA, f"contacts_{s}.json")
        json.dump(out, open(path + ".tmp", "w"), ensure_ascii=False)
        os.replace(path + ".tmp", path)
        print(f"{s}: {len(people)} members, {len(comms)} committees, emails {sum(1 for p in people.values() if p['email'])}, "
              f"photos {sum(1 for p in people.values() if p['headshot'])}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Rhode Island's legislators, written as data/ri/contacts_<session>.json in the shape build_data.py reads.

- Who holds each seat now, with party and email: Open States' public-domain list of current legislators
  (the people repository on GitHub, openstates_people.py; the last copy when the download fails). LegiScan's people for the session
  (data/ri/legiscan/<id>/people/, CC BY 4.0) include members who left; Open States says who serves now.
- Ids, phones and offices: LegiScan's person record for the same seat and last name ("id" is LegiScan's people_id, which
  the roll calls use; phones are each member's State House line, and the State House address). A member LegiScan
  doesn't list yet keeps Open States' email with no phone.
- Seat ids "S:18" (38 Senate districts), "H:75" (75 House districts); one member a district, the two houses' districts
  drawn separately.
- Committees: none. Neither LegiScan nor Open States has committee members or chairs. www.rilegislature.gov's
  robots.txt ("Updated: August 2026") bars only committee testimony and agenda PDFs, so its committee pages
  (CommitteeMembers.aspx, SenateCommitteeMembers.aspx) could give them; states/committee_emails.py already reads them
  weekly for each committee's address. (status.rilegislature.gov, bill status and agendas, still bars everything.)
- Leaders: P.LEADERS (the Speakers), for the current session only.
Usage: python3 states/ri/contacts.py [session]
"""
import csv, json, os, re, sys, time, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, HERE)
from fetch_contacts import name_key
import openstates_people as OP
from states import legiscan_convert as L
from states.seated import agreed, legiscan_emails
from states.ri import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
OFFICE = "State House, 82 Smith Street, Providence"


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
    body = OP.download("ri")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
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


def build(session):
    from states.ri.convert import RULES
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
    kept = L.folders(P.DATA).get(session)
    ls_seat = seats(kept) if kept else {}
    now = session >= P.session_of(datetime.now(ZoneInfo(P.TIMEZONE)).year)
    # (LegiScan's addresses from this session's copy and the earlier ones, for agreed()'s second copy.)
    every = {**RULES.session_folders(), **{k: v for k, v in L.folders(P.DATA).items() if k not in RULES.session_folders()}}
    ls_mail = legiscan_emails(L, [every[k] for k in sorted(every) if k <= session], last)
    people = {}
    for o in open_states():
        if not (o.get("current_district") or "").isdigit():
            continue
        h = "S" if o["current_chamber"] == "upper" else "H"
        sid = f"{h}:{int(o['current_district'])}"
        p = next((x for x in by_seat.get(sid, []) if last(x["name"]) == last(o["name"])), None) or {}
        q = p if p.get("bio") else next((x for x in ls_seat.get(sid, []) if last(x["name"]) == last(o["name"])), None) or {}
        social = (q.get("bio") or {}).get("social") or {}
        tel = phone(social.get("capitol_phone"))
        party = o.get("current_party") or {"D": "Democratic", "R": "Republican"}.get(p.get("party"), "")
        people[sid] = {
            "name": L.text(o["name"]), "key": name_key(o["name"]), "id": str(p.get("people_id") or ""), "party": party,
            # (Only where Open States' and LegiScan's agree: seated.agreed(), the owner's rule of 2026-12-30; else the
            # member's official page, below, where a person can read it.)
            "email": agreed(o.get("email"), social.get("email") or ls_mail.get((sid, last(o["name"])))), "form": None,
            "phone": tel, "phones": [["Capitol", tel]] if tel else [],
            # (Open States' links can include another member's page: LegiScan's biography link first.)
            "url": social.get("biography") or next((u for u in (o.get("links") or "").split(";")
                                                    if "rilegislature.gov" in u and last(o["name"]) in u.lower()), None),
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


def main(session):
    out = build(session)
    if len(out["people"]) < 100:
        raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone, {sum(1 for p in ppl if p['id'])} matched to the roll calls' people), "
          f"leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    from states.ri.convert import RULES as _R
    main(int(sys.argv[1]) if len(sys.argv) > 1 else max(_R.session_folders()))

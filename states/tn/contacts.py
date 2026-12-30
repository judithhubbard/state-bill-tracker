#!/usr/bin/env python3
"""Tennessee's legislators, written as data/tn/contacts_<session>.json in the shape build_data.py reads.

- Who holds each seat now, with party and email: Open States' public-domain list of current legislators
  (the people repository on GitHub, openstates_people.py; the last copy when the download fails). LegiScan's people for the session
  (data/tn/legiscan/<id>/people/, CC BY 4.0) include members who left; Open States says who serves now.
- Ids, phones and offices: LegiScan's person record for the same seat and last name ("id" is LegiScan's people_id, which
  the roll calls use; phones are each member's Capitol line, offices in the Cordell Hull Building). A member LegiScan
  doesn't list yet keeps the last session's id, phone and office when the last contacts file has the same person in the
  same seat (the 115th's LegiScan people, November 2026, had 22 of 131), else Open States' email with no phone.
- Seat ids "S:18", "H:75" (one member a district in each house; the House and Senate districts differ).
- Committees: none. Neither LegiScan nor Open States has committee members or chairs, and the General Assembly's site
  (capitol.tn.gov) asks automated readers not to read it.
- Leaders: P.LEADERS (the Speakers), for the current session only.
- A General Assembly elected in November sits from election day: while Open States still lists the last one's members
  (stale()), sitting() writes its contacts file from the results (elected_<year>.json, states/tn/elected.py) and the
  holdover senators instead.
Usage: python3 states/tn/contacts.py [session]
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
from states.tn import profile as P

AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via statebilltracker.org)"
OFFICE = "Cordell Hull Building, 425 Rep. John Lewis Way N., Nashville"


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
    body = OP.download("tn")  # (Open States' people repository on GitHub, not data.openstates.org: openstates_people.py, 2026-12-29)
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
    from states.tn.convert import RULES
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
    # The last session's contacts: a General Assembly's LegiScan people come with its first bills, before most members
    # have a record there (the 115th's, November 2026: 22 of 131 with a phone), so a member in the same seat keeps the
    # last copy's id, phones and office until LegiScan has them.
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
            "url": next((u for u in (o.get("links") or "").split(";") if "capitol.tn.gov" in u), None)
                   or social.get("biography") or None,
            "image": None, "office": OFFICE if tel else None, "position": None, "places": "",
            "dataName": L.text(p.get("name") or o["name"]),
        }
        last_copy = before.get(sid) or {}
        if last_copy.get("key") == people[sid]["key"]:
            x = people[sid]
            x["id"] = x["id"] or last_copy.get("id") or ""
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


ELECTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "elected_{}.json")


def elected(session):
    """The winners of the November election before a General Assembly's first year (states/tn/elected.py writes
    elected_2026.json), {} when there's no file."""
    try:
        return json.load(open(ELECTED.format(session - 1), encoding="utf-8"))["seats"]
    except (OSError, ValueError, KeyError):
        return {}


def stale(session):
    """Whether Open States' list (the one build() reads) still lacks the members elected for the session: fewer than 9
    in 10 of the elected seats held by someone of the same name."""
    from states import seated
    results = elected(session)
    if not results:
        return False
    listed = {}
    for o in open_states():
        if (o.get("current_district") or "").isdigit():
            listed[("S" if o["current_chamber"] == "upper" else "H") + ":" + str(int(o["current_district"]))] = o["name"]
    same = sum(1 for sid, r in results.items() if seated.same_person(listed.get(sid, ""), r["name"]))
    return same < 0.9 * len(results)


def sitting(session):
    """The members elected in November (in office from election day: balance.py's TAKE_OFFICE_EARLY), while Open States
    and LegiScan still list the last General Assembly's: elected_<year>.json's winners, and the senators whose seats
    weren't up from the last contacts file. Returning members keep that file's name, LegiScan id, email, phone and
    office (seated.merge()); new members have a name, district and party only. Written as contacts_<session>.json,
    which build_data.py's seated() makes the members in office. None when no results file covers the session."""
    from states import seated
    results = elected(session)
    if not results:
        return None
    older = sorted(int(m.group(1)) for f in os.listdir(P.DATA) if (m := re.fullmatch(r"contacts_(\d{4})\.json", f))
                   and int(m.group(1)) < session)
    before = seated.load_people(os.path.join(P.DATA, f"contacts_{older[-1]}.json")) if older else {}
    seats = {sid: {"name": r["name"], "party": r["party"]} for sid, r in results.items()}
    for sid, p in before.items():
        if sid[0] == "S" and sid not in seats:  # the holdover senators (the even-numbered seats in 2026)
            seats[sid] = {"name": p["name"], "party": p.get("party")}
    if len(seats) < 130:
        raise SystemExit(f"{session}: only {len(seats)} members from the election results; kept the last contacts")
    people = seated.merge(seats, before)
    leaders = {}
    for h, (name, role, _) in P.LEADERS.items():
        hit = next((x for sid, x in people.items() if sid[0] == h and x["key"] == name_key(name)), None)
        if hit:
            hit["position"] = role
            leaders[h] = {"name": hit["name"], "role": role}
    return seated.write(os.path.join(P.DATA, f"contacts_{session}.json"), session, people, P.TIMEZONE, leaders,
                        "the November 2026 results (Wikipedia and Tennessee Firefly; states/tn/elected.py) and the "
                        "holdover senators")


def main(session):
    import balance
    from datetime import date
    if session % 2 and elected(session) and balance.in_office_from("tn", session) <= date.today() \
            and stale(session) and sitting(session) is not None:
        return  # a General Assembly's members in office while Open States still names the last one's
    from states.tn.convert import RULES
    if session not in RULES.session_folders():
        return
    out = build(session)
    if len(out["people"]) < 120:
        raise SystemExit(f"only {len(out['people'])} legislators; kept the last contacts")
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
    ppl = out["people"].values()
    print(f"{path}: {len(out['people'])} legislators ({sum(1 for p in ppl if p['email'])} with email, "
          f"{sum(1 for p in ppl if p['phone'])} with a phone, {sum(1 for p in ppl if p['id'])} matched to the roll calls' people), "
          f"leaders {sorted(out['leaders'])}")


if __name__ == "__main__":
    # With no session named: the newest (next year's prefiled bills) and the one sitting now, which the site's pages and
    # check_site.py read (2026-11-26: once LegiScan listed 2027, only the 2027 file was refreshed).
    if len(sys.argv) > 1:
        main(int(sys.argv[1]))
    else:
        from states.tn.convert import RULES as _R
        have = sorted(_R.session_folders())
        now = [s for s in have if s <= datetime.now().year]
        # (and a General Assembly elected in November, in office before LegiScan has its session: sitting())
        seated_now = [y + 1 for y in range(2026, datetime.now().year + 1) if os.path.exists(ELECTED.format(y))]
        for s in sorted({have[-1]} | set(now[-1:]) | set(seated_now)):
            main(s)

#!/usr/bin/env python3
"""The balance of power in a state's legislature now: each chamber's seats by party (from the latest member list,
data/<state>/contacts_<session>.json), vacancies, the majority party, whether it can override a veto on its own, and
the governor's party (states/legislatures.json). build_data.py puts it in each state's pages and build_site.sh on the
front page; test/data_check.py checks the counts add up to each chamber's seats.

Usage: python3 balance.py STATE   (prints it)
"""
import glob, json, math, os, re, sys
from collections import Counter
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))


def party_letter(party):
    """A member's party as D, R, I (independent or unaffiliated) or O (another party). New York's ballot lines count by
    their first party ("Democratic/Working Families" is D)."""
    first = re.split(r"[/,]", party or "")[0].strip().lower()
    if first.startswith("democrat"):
        return "D"
    if first.startswith("republican"):
        return "R"
    if first.startswith(("independent", "unaffiliated", "nonpartisan", "no party")):
        return "I"
    return "O" if first else "?"


def table(day=None):
    """Each legislature's facts as they stand on the day (governors.facts_on(): a dated `next` change counts from its day)."""
    import governors
    return {st: governors.facts_on(f, day) for st, f in
            json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"].items()}


# Where members elected in November of an even year take office before January (elsewhere it's in January, before or at
# the session's start). Checked 2026-12-02 against each constitution or statute (the list: notes/sessions-2027.md): a
# number is days after the general election (Florida's, Hawaii's and Tennessee's on election day; Nevada's, Alabama's,
# Indiana's and Delaware's the day after; South Carolina's the Monday after; Oklahoma's the fifteenth day after), "dec1" December 1
# (Idaho, North Dakota, Pennsylvania, West Virginia), "wed" the first Wednesday of December (Maine, New Hampshire), "mon"
# the first Monday of December (California). Only these may count a next session's member list before January
# (build_data.py's seated(): who "Find your legislators", legislators' pages and the contact rows name).
TAKE_OFFICE_EARLY = {"fl": 0, "hi": 0, "tn": 0, "nv": 1, "al": 1, "in": 1, "de": 1, "sc": 6, "ok": 15,
                     "id": "dec1", "nd": "dec1", "pa": "dec1", "wv": "dec1", "me": "wed", "nh": "wed", "ca": "mon"}


def in_office_from(state, session):
    """The day a session's members take office (sessions are named by their first year). For the states above, a
    session's members are those elected in the even year before it begins (2026 for a session of 2027, or for a one-year
    session of 2028)."""
    from datetime import date, timedelta
    early = TAKE_OFFICE_EARLY.get(state, "january")
    if early == "january":
        return date(session, 1, 1)
    year = session - 1 if session % 2 else session - 2  # the election's year
    if early == "dec1":
        return date(year, 12, 1)
    if early in ("wed", "mon"):
        dec1 = date(year, 12, 1)
        return dec1 + timedelta(days=((2 if early == "wed" else 0) - dec1.weekday()) % 7)
    nov1 = date(year, 11, 1)
    election = nov1 + timedelta(days=(7 - nov1.weekday()) % 7 + 1)  # the Tuesday after the first Monday
    return election + timedelta(days=early)


def contacts_path(state, today=None, folder=None):
    """The member list of the session in office: contacts_<session>.json with the highest session whose members have
    taken office (New York's are at the top of data/). A next session's list of members-elect (Montana's and Nevada's
    contacts_2027.json from November 2026) isn't the legislature in office until they're sworn in: Montana's January 4,
    2027, so its 2025 list counts until then (front_page.next_data shows the election's results meanwhile). A list with
    nobody in it (Connecticut's and Oregon's of 2027 on January 1, before their sources had the new session) doesn't
    count. `folder`: the state's data folder when it isn't data/<state> (build_data.py's P.DATA)."""
    from datetime import date
    today = today or date.today()
    folder = folder or (os.path.join(HERE, "data") if state == "ny" else os.path.join(HERE, "data", state))
    paths = glob.glob(os.path.join(folder, "contacts_*.json"))
    paths = [p for p in paths if re.search(r"contacts_\d{4}\.json$", p)]
    year = lambda p: int(re.search(r"(\d{4})", os.path.basename(p)).group(1))

    def listed(p):
        with open(p) as f:
            return bool(json.load(f).get("people"))
    paths = [p for p in paths if listed(p)] or paths
    begun = [p for p in paths if in_office_from(state, year(p)) <= today]
    return max(begun or paths, key=year) if paths else None


def in_office(P, seats):
    """A contacts file's seats with what the legislature's own list hasn't caught up with: without the members the
    profile's VACANT_WHO names ({"S:35": "Andrea Stewart-Cousins"}, who died or resigned on VACANT's day), and with the
    successors its SEATED names ({"S:1": {"name", "party", "email"...}}, sworn in) in a seat nobody else is listed for.
    By name, so a successor the list does have, or next session's member, isn't hidden."""
    from states.seated import same_member
    from fetch_contacts import name_key
    vacant, who = getattr(P, "VACANT", None) or {}, getattr(P, "VACANT_WHO", None) or {}
    out = {k: p for k, p in seats.items() if k not in vacant or (who.get(k) and not same_member(p.get("name") or "", who[k]))}
    for k, p in (getattr(P, "SEATED", None) or {}).items():
        if k not in out:
            out[k] = {"key": name_key(p["name"]), "id": "", "form": None, "email": None, "phone": None, "phones": [], "url": None,
                      "image": None, "office": "", "position": None, "places": "", "dataName": p["name"], **p}
    return out


def current(state):
    """{"chambers": {letter: {seats, parties {D: n, R: n, ...}, vacant, majority, share, overrideSeats, canOverride}},
    "governor": [name, party], "unified": party or None, "note": ..., "asOf": session} or None."""
    facts = table().get(state)
    path = contacts_path(state)
    if not facts or not path:
        return None
    import importlib
    people = in_office(importlib.import_module(f"states.{state}.profile"), json.load(open(path)).get("people", {}))
    import governors
    out = {"chambers": {}, "governor": governors.facts_governor(facts), "note": facts.get("note", ""),
           "asOf": int(re.search(r"(\d{4})", os.path.basename(path)).group(1))}
    frac = None if facts["override"] == "majority" else Fraction(facts["override"])  # Indiana: a majority of the members
    for chamber, seats in facts["seats"].items():
        # (Congress's delegates and Resident Commissioner, marked "nonvoting", sit in the House but don't vote on bills.)
        parties = Counter(party_letter(p.get("party")) for sid, p in people.items() if sid[0] == chamber and not p.get("nonvoting"))
        if facts.get("nonpartisan"):
            # Elected without party labels (Nebraska): members count as "N", and no party holds the chamber.
            parties = Counter({"N": sum(parties.values())}) if parties else Counter()
        filled = sum(parties.values())
        top, n = max(parties.items(), key=lambda x: x[1]) if parties else (None, 0)
        need = seats // 2 + 1 if frac is None else math.ceil(frac * seats)
        # A plurality isn't a majority, unless the largest party runs the chamber: no party has more than half the seats,
        # it has more than any other, and the presiding officer the member list names (contacts' "leaders": the Speaker,
        # or a Senate President who is a member) is one of its members. Maine's House in 2025-26: 75 Democrats, 73
        # Republicans, 3 independents, Speaker Ryan Fecteau (D). A tie stays split.
        led = False
        if n <= seats / 2 and parties and not facts.get("nonpartisan"):
            runner = sorted(parties.values(), reverse=True)[1] if len(parties) > 1 else 0
            head = ((json.load(open(path)).get("leaders") or {}).get(chamber) or {}).get("name")
            speaker = next((p for sid, p in people.items() if sid[0] == chamber and head and p.get("name") == head), None)
            led = n > runner and bool(speaker) and party_letter(speaker.get("party")) == top
        out["chambers"][chamber] = {
            "seats": seats, "parties": dict(sorted(parties.items(), key=lambda x: -x[1])), "vacant": seats - filled,
            "majority": top if n > seats / 2 or led else None,
            **({"led": True} if led else {}),
            "overrideSeats": need, "override": facts["override"], "canOverride": bool(top) and n >= need,
            # A chamber run by a bipartisan coalition (Alaska's): no party controls it, whatever the seat counts say.
            **({"majority": "C", "canOverride": False} if chamber in facts.get("coalition", []) else {}),
            **({"majority": None, "canOverride": False, "nonpartisan": True} if facts.get("nonpartisan") else {}),
        }
    majorities = {c["majority"] for c in out["chambers"].values()}
    out["unified"] = out["governor"][1] if majorities == {out["governor"][1]} else None
    if facts.get("nonpartisan"):
        out["nonpartisan"] = True
    return out


PARTY_NAME = {"D": "Democrats", "R": "Republicans", "I": "independents", "P": "Progressives", "G": "Greens", "F": "Forward Party", "O": "others", "N": "senators elected without party labels"}
PARTY_ONE = {"D": "Democrat", "R": "Republican", "I": "independent", "P": "Progressive", "G": "Green", "F": "Forward Party", "O": "other", "N": "senator elected without a party label"}


def party_count(party, n):
    """"29 Republicans", "1 independent" (not "1 independents")."""
    return f"{n} {(PARTY_ONE if n == 1 else PARTY_NAME).get(party, party)}"


def badge(party):
    """A party's letter in a small colored badge (the letter carries the meaning; the color helps)."""
    name = {"D": "Democratic", "R": "Republican", "I": "Independent", "C": "Bipartisan coalition"}.get(party, "Other")
    return f'<abbr class="bp-pty bp-{party}" title="{name}">{party}</abbr>'


def opener(name, key):
    """A chamber's or the governor's name as a button that opens its members or contacts under the header (tracker.html's
    openLegs()); the plain name without a key."""
    return name if key is None else (f'<button type="button" class="bp-open" data-legs="{key}" aria-expanded="false" '
                                     f'aria-controls="legsBox">{name}</button>')


def chamber_html(name, ch, key=None):
    """"Senate R 29–2 veto-proof": the majority's badge, its seats and the next party's."""
    parties = list(ch["parties"].items())
    if not parties:
        return ""
    if ch.get("nonpartisan"):
        return f'<span class="bp-ch" title="{name}: {ch["seats"]} members elected without party labels">{opener(name, key)}: nonpartisan</span>'
    lead, n = parties[0]
    rest = parties[1][1] if len(parties) > 1 else 0
    if ch["majority"] == "C":
        return f'<span class="bp-ch" title="{name}: {", ".join(party_count(k, v) for k, v in parties)}; run by a bipartisan coalition">{opener(name, key)} {badge("C")} coalition</span>'
    tip = ", ".join(party_count(k, v) for k, v in parties) + (f", {ch['vacant']} vacant" if ch["vacant"] else "")
    # Where a majority overrides (Indiana), every majority is "veto-proof": the sentence below says so instead.
    tag = (' <span class="bp-vp" title="Enough seats to override a veto (' + ch["override"].replace("2/3", "two-thirds").replace("3/5", "three-fifths")
           + ')">veto-proof</span>') if ch["canOverride"] and ch["override"] != "majority" else ""
    return f'<span class="bp-ch" title="{name}: {tip}">{opener(name, key)} {badge(lead)} {n}–{rest}{tag}</span>'


def summary_html(state, lower_name="House", sep=" · ", buttons=False):
    """A state's party control: "Senate R 29–2 · House R 56–6 · Gov. R" (the front page puts each part on its own line).
    With buttons (the state's current page), each name opens that house's members or the governor's contacts."""
    b = current(state)
    if not b:
        return ""
    names = {"S": "Senate"}
    parts = [chamber_html(names.get(c, re.sub(r" of Delegates$", "", lower_name)), ch, c if buttons else None) for c, ch in
             sorted(b["chambers"].items(), key=lambda x: x[0] != "S")]
    gov = b["governor"]
    exe = table().get(state, {}).get("executive", "Governor")  # Congress: the President
    parts.append(f'<span class="bp-ch" title="{exe} {gov[0]}">{opener(exe, "G" if buttons else None)} {badge(gov[1])}</span>')
    return sep.join(p for p in parts if p)


ADJ = {"D": "Democratic", "R": "Republican"}
A_MEMBER = {"D": "a Democrat", "R": "a Republican"}
NOUN = {"D": "Democrats", "R": "Republicans"}


def meaning(state, lower_name="House"):
    """One plain sentence on what the balance of power means for passing bills."""
    b = current(state)
    if not b:
        return ""
    return b["note"] if b.get("note") else meaning_of(b, lower_name)


def meaning_of(b, lower_name="House", executive="Governor"):
    """The sentence for a balance in current()'s shape (next_session.py's 2027 pages pass the new legislature's)."""
    exe = executive.lower()
    names = {c: ("Senate" if c == "S" else re.sub(r" of Delegates$", "", lower_name)) for c in b["chambers"]}
    chambers = b["chambers"]
    majorities = {c: ch["majority"] for c, ch in chambers.items()}
    gov = b["governor"][1]
    if None in majorities.values() or len(set(majorities.values())) > 1:
        held = ", ".join(f"{NOUN.get(m, 'no party')} hold{'s' if not m else ''} the {names[c]}" for c, m in majorities.items())
        return f"Split legislature: {held}, so a bill needs support from both parties to pass."
    party = next(iter(majorities.values()))
    noun = NOUN.get(party, party)
    over = {c: ch["canOverride"] for c, ch in chambers.items()}
    simple = all(ch["override"] == "majority" for ch in chambers.values())
    # (In two sentences, who holds what and what a veto override takes: 2026-12-11, the owner.)
    who = f"the {exe} is {A_MEMBER.get(gov, 'an independent')}"
    start = (f"{noun} hold both houses and the {'presidency' if exe == 'president' else exe + "'s office"}." if gov == party
             else f"Divided government: {noun} hold both houses, and {who}.")
    if simple:
        return start + f" To override a veto: a majority of each house{'' if gov == party else f', which {noun} have'}."
    if all(over.values()):
        return start + f" To override a veto: {noun} have enough seats in both houses."
    if gov == party:
        return start
    short = [(ch["overrideSeats"] - ch["parties"].get(party, 0), names[c]) for c, ch in chambers.items() if not ch["canOverride"]]
    enough = [names[c] for c, ch in chambers.items() if ch["canOverride"]]
    votes = lambda n: f"{n} more vote{'s' if n != 1 else ''}"
    have = f"{noun} have enough seats in the {enough[0]} but need" if enough else f"{noun} need"
    return start + f" To override a veto: {have} " + " and ".join(
        f"{votes(n) if i == 0 else f'{n} more'} in the {c}" for i, (n, c) in enumerate(short)) + "."


if __name__ == "__main__":
    print(json.dumps(current(sys.argv[1]), indent=1))

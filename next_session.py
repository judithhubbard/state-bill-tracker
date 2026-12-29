"""The balance of power after the November 2026 election, for each state's 2027 pages (2026-12-10, the owner): the light
page at /<st>/2027 while the 2027 session has no bills (page_main(), put under the site's header by build_data.py's
next_page()), and the party line on a page of prefiled bills (power_line()). The seats, before and after the election,
are states/elected_2026.json's; a state with no 2026 legislative election (Louisiana, Mississippi, Virginia) shows its
current members (balance.py). docs/features.md, "2027 pages"."""
import html, json, math, os, re
from datetime import date
from fractions import Fraction

import balance

HERE = os.path.dirname(os.path.abspath(__file__))
YEAR = 2027
# The states that elected no legislators in 2026 (elected_2026.json's `notUp` in every chamber): when they next do.
NEXT_ELECTION = {"la": "in fall 2027", "ms": "in November 2027", "nj": "in November 2027", "va": "in November 2027"}
# New York's profile has no `opens` (the first Wednesday after the first Monday of January: Legislative Law sec. 1).
OPENS = {"ny": "2027-01-06"}
WIKIPEDIA = "https://en.wikipedia.org/wiki/2026_United_States_state_legislative_elections"
PARTIES = ("D", "R", "I", "P", "G", "F", "O")
PLURAL = {"D": "Democrats", "R": "Republicans", "I": "Independents", "P": "Progressives", "G": "Greens", "F": "Forward Party"}
ONE = {"D": "Democrat", "R": "Republican"}
SMALL = {"I": ("independent", "independents"), "P": ("Progressive", "Progressives"), "G": ("Green", "Greens"),
         "F": ("Forward", "Forward"), "O": ("other", "others")}


def elected(state):
    """(The state's entry in elected_2026.json, or None; the day its figures are from.)"""
    with open(os.path.join(HERE, "states", "elected_2026.json"), encoding="utf-8") as f:
        e = json.load(f)
    return e["states"].get(state), e["as_of"]


def empty_session(state, P, sessions, current):
    """The 2027 session's number when it's after the current one and has no bills yet; None when its ordinary page is
    there, or the current session covers 2027 (New Jersey's 2026-27)."""
    s = P.session_of(YEAR)
    return s if s > current and s not in sessions and elected(state)[0] else None


def _chamber(counts, seats, override, coalition, uncalled=0):
    """A chamber as balance.current() describes it."""
    parties = {p: counts[p] for p in sorted(PARTIES, key=lambda p: -counts.get(p, 0)) if counts.get(p)}
    vals = list(parties.values())
    top, n = next(iter(parties)), vals[0]
    need = seats // 2 + 1 if override == "majority" else math.ceil(Fraction(override) * seats)
    # (A party just short of half with the most seats still held the chamber: Maine's House before the election, 75
    # Democrats of 151, whose Speaker was one. A tie is split: Minnesota's House, 67-67.)
    ahead = n > seats / 2 or (n >= seats // 2 and (len(vals) < 2 or n > vals[1]))
    return {"seats": seats, "parties": parties, "vacant": counts.get("vacant", 0), "uncalled": uncalled,
            "majority": "C" if coalition else top if ahead else None, "caucus": counts.get("caucus"),
            "overrideSeats": need, "override": override, "canOverride": not coalition and n >= need}


def balances(state):
    """{"after": b, "before": b or None, "notUp": [chambers with no 2026 election]}, each b in balance.current()'s shape;
    "before" is None where no legislators were elected in 2026. None without figures."""
    facts, e = balance.table().get(state), elected(state)[0]
    if not facts or not e:
        return None
    not_up = [c for c in facts["seats"] if e["chambers"][c].get("notUp")]
    if len(not_up) == len(facts["seats"]):
        b = balance.current(state)
        return {"after": b, "before": None, "notUp": not_up} if b else None
    out = {"notUp": not_up}
    for k, gov in (("after", "governor"), ("before", "governorBefore")):
        b = {"chambers": {}, "governor": e[gov][:2]}
        for c, seats in sorted(facts["seats"].items(), key=lambda x: x[0] != "S"):
            ch = e["chambers"][c]
            if facts.get("nonpartisan"):
                b["chambers"][c] = {"seats": seats, "parties": {"N": seats}, "vacant": 0, "majority": None, "canOverride": False, "nonpartisan": True}
            else:
                b["chambers"][c] = _chamber(ch if k == "after" else ch["before"], seats, facts["override"],
                                            c in (e.get("coalition") or []), ch.get("uncalled", 0) if k == "after" else 0)
        out[k] = b
    return out


def name_of(c, lower_name):
    return "Senate" if c == "S" else re.sub(r" of Delegates$", "", lower_name)


def _score(ch):
    """"47–16": the two largest parties' seats."""
    n = list(ch["parties"].values()) + [0]
    return f"{n[0]}–{n[1]}"


def _seats_html(ch):
    if ch.get("nonpartisan"):
        return '<span class="nx-s">Nonpartisan</span>'
    p, small = list(ch["parties"].items()), []
    if ch["majority"] == "C":
        main = f"{balance.badge('C')} Coalition"
        small.append(", ".join(f"{n}&nbsp;{k}" for k, n in p))
    else:
        main = f"{_score(ch)} tie" if len(p) > 1 and p[0][1] == p[1][1] else f"{balance.badge(p[0][0])} {_score(ch)}"
        # (Which party the independents meet and vote for leaders with, where elected_2026.json's `caucus` says.)
        small += [f"{n} {SMALL[k][n > 1]}" + (f" (with {PLURAL[ch['caucus']]})" if k == "I" and ch.get("caucus") else "") for k, n in p[2:]]
    small += [f"{n} {word}" for word, n in (("vacant", ch.get("vacant")), ("undecided", ch.get("uncalled"))) if n]
    return f'<span class="nx-s">{main}</span>' + (f'<small>{", ".join(small)}</small>' if small else "")


def _change_html(a, b, not_up):
    if a.get("nonpartisan"):
        return ""
    if not_up:
        return "No election in 2026"
    gains = sorted(((a["parties"].get(p, 0) - b["parties"].get(p, 0), p) for p in PARTIES), reverse=True)
    out = ", ".join(f"{PLURAL.get(p, 'Others')} +{n}" for n, p in gains if n > 0)
    if a["majority"] != b["majority"] and a["majority"] in ONE:
        return f"<b>{out}</b><small>{PLURAL[a['majority']]} take control</small>"
    return out or "No change"


def meaning(state, b, lower_name):
    """One plain sentence on what the new balance means for passing bills (balance.py's, with the new seats)."""
    facts = balance.table()[state]
    if len(b["chambers"]) == 1:  # (Nebraska and DC: their note says it, and holds for 2027.)
        return facts.get("note", "")
    if any(ch["majority"] == "C" for ch in b["chambers"].values()):  # (Alaska; its houses vote on a veto together.)
        return ("Coalitions of Democrats, Republicans and independents run both houses, so neither party controls them "
                "alone. Overriding a veto takes 40 of the 60 legislators.")
    return balance.meaning_of(b, lower_name, facts.get("executive", "Governor"))


def day_text(iso):
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}" + (f", {d.year}" if d.year != YEAR else "")


def member_lists(state, P, session, legs, not_elected):
    """Who will be in the session, {"S": [{"name", "party", "seat", "sort", "href", "d" (the district's number, None where unknown), "new", "note"}, ...], ...}: the state's own list of the session's members once a download has it
    (contacts_<session>.json), the members now where none were elected in 2026, or elected_members_2026.json (Congress;
    states/us/elected.py). legs: build_data.py's legislators(), the members in office, with pages on this site. {} when
    there's no list, or one too short to be whole."""
    from fetch_contacts import name_key
    from states import seated
    path = os.path.join(P.DATA, f"contacts_{session}.json")
    with open(os.path.join(HERE, "states", "elected_members_2026.json"), encoding="utf-8") as f:
        known = json.load(f).get(state)
    out = {}
    names = {}
    if getattr(P, "DISTRICT_NAMES_PATH", "") and os.path.exists(P.DISTRICT_NAMES_PATH):
        names = json.load(open(P.DISTRICT_NAMES_PATH, encoding="utf-8"))

    def seat_of(h, d):
        if hasattr(P, "seat_name"):
            return P.seat_name(h, d)
        n = (names.get(h) or {}).get(str(d))
        return f"District {d}" if not n else f"District {n}" if re.fullmatch(r"\d*[A-Z]?", n) else n
    page = lambda L: f"{L['slug']}/" if L and L.get("slug") else ""
    if known and state == "us":
        by_state = {name: f for name, f in P.STATES.values()}
        for h, st, n, name, party, note in known["members"]:
            d = by_state[st] if h == "S" else by_state[st] * 100 + n
            mine = [L for L in legs if seated.same_member(L["name"], name)
                    and (L["district"] if L["house"] == "S" else L["district"] // 100) == by_state[st]]
            same = [L for L in mine if L["house"] == h]
            out.setdefault(h, []).append({"name": name, "party": party, "seat": P.seat_name(h, d), "sort": (st, n, name),
                                          "href": page((same or mine or [None])[0]), "d": d, "new": not same, "note": note, "key": name_key(name), "caucus": elected("us")[0]["chambers"][h].get("caucus") if party == "I" else ""})
    elif known and not os.path.exists(path):
        number = lambda h, d: ord(d) - 64 if re.fullmatch("[A-Z]", d) else int(re.search(r"\d+", d).group()) if re.search(r"^(District )?\d+(st|nd|rd|th)?$", d) else None
        up = {}
        for h, d, name, party in known["members"]:
            n = number(h, d)
            up.setdefault(h, set()).add(n)
            lead = re.match(r"\d+", d)
            same = [L for L in legs if L["house"] == h and seated.same_member(L["name"], name)]
            same = [L for L in same if L["district"] == n] or same
            # (Someone moving from the other house keeps their page: only on a whole name, which must be one person's.)
            moved = [L for L in legs if L["house"] != h and name_key(L["name"]) == name_key(name)]
            out.setdefault(h, []).append({"name": name, "party": party, "seat": seat_of(h, n) if n else f"District {d}" if lead and len(d) < 5 else d,
                                          "sort": ("" if n or len(d) < 5 else re.sub(r"^\d+(st|nd|rd|th) |-\d+$", "", d), n or int((re.search(r"^\d+|\d+$", d) or [0])[0]), name if n else d),
                                          "href": page(same[0] if same else moved[0] if len(moved) == 1 else None), "d": n, "new": not same, "note": "",
                                          "key": name_key(name)})
        # The senators who weren't up for election, by the districts with no winner here.
        partly = {h for h, n in balance.table()[state]["seats"].items() if len(out.get(h, [])) < n * 0.9}
        for L in legs:
            h = L["house"]
            if h in partly and None not in up.get(h, set()) and L["district"] not in up.get(h, set()):
                out.setdefault(h, []).append({"name": L["name"], "party": (L.get("party") or "")[:1], "seat": seat_of(h, L["district"]), "sort": ("", L["district"], L["name"]),
                                              "href": page(L), "d": L["district"], "new": False, "note": "", "old": True})
    elif os.path.exists(path) or not_elected:
        if os.path.exists(path):
            people = json.load(open(path, encoding="utf-8")).get("people", {})
            rows = [(seat[0], int(re.match(r"\d+", seat[2:]).group()), p["name"], p.get("party"), p["key"], p) for seat, p in people.items() if p.get("name")]
        else:
            rows = [(L["house"], L["district"], L["name"], L.get("party"), name_key(L["name"]), {}) for L in legs]
        # ("New": not a member of that house this session, as the session's own file had it.)
        own = os.path.join(P.DATA, f"contacts_{P.session_of(date.today().year)}.json")
        before = {(s[0], p["key"]) for s, p in json.load(open(own, encoding="utf-8")).get("people", {}).items()} if os.path.exists(own) else None
        here = {(L["house"], name_key(L["name"])): L for L in legs}
        any_house = {}
        for L in legs:
            any_house.setdefault(name_key(L["name"]), L)
        for h, d, name, party, key, p in rows:
            L = here.get((h, key)) or here.get((h, name_key(name))) or any_house.get(name_key(name))
            out.setdefault(h, []).append({"name": name, "party": (party or "")[:1], "seat": seat_of(h, d), "sort": ("", d, name), "href": page(L), "d": d,
                                          "new": bool(before) and not not_elected and (h, key) not in before, "note": "",
                                          "key": key, "contact": {k: p.get(k) for k in ("email", "phone", "url", "image")}})
    facts = balance.table()[state]["seats"]
    for h, xs in out.items():
        # (An unfinished list isn't shown: fewer than 9 in 10 seats.)
        if h in facts and len(xs) < facts[h] * 0.9:
            return {}
        xs.sort(key=lambda x: x["sort"])
    if not set(facts) <= set(out):
        return {}
    _new_pages(state, P, out, legs)
    return out


def kept_members(state):
    """{slug: [seat id, name, party, where]}: the state's members at the end of 2026 (tools/members_snapshot.py)."""
    with open(os.path.join(HERE, "states", "members_2026.json"), encoding="utf-8") as f:
        return json.load(f).get(state) or {}


def _new_pages(state, P, lists, legs):
    """Each new member's own page (build_data.py's incoming_page(), 2026-12-11, the owner): x["page"], its address, and
    x["href"] to it. The address legislators() gives them in January, the last name, or first-last where two share it;
    first-last too where the last name's address is someone else's today. None where both are taken."""
    from fetch_contacts import name_key
    lasts = [name_key(x["name"]).split()[-1:] for xs in lists.values() for x in xs]
    count = {}
    for w in lasts:
        for k in w:
            count[k] = count.get(k, 0) + 1
    then = kept_members(state)
    taken = {L.get("slug") for L in legs} | set(then) | set(getattr(P, "MOVED_PAGES", None) or {}) | {"governor", "president", "watchlist", "data", "assets", "bill", "bills"}
    taken |= {k for n in [L["name"] for L in legs] + [r[1] for r in then.values()] for k in name_key(n).split()[-1:]}
    for xs in lists.values():
        for x in xs:
            key = name_key(x["name"])
            if not x["new"] or x["href"] or not key:
                continue
            last = key.split()[-1]
            slug = next((s for s in ([last] if count[last] == 1 else []) + [key.replace(" ", "-")]
                         if s not in taken and re.fullmatch(r"[a-z][a-z0-9-]+", s)), None)
            if slug:
                taken.add(slug)
                x["page"], x["href"] = slug, f"{slug}/"


def _members_html(state, P, lists, years):
    """Each house's members, behind a line to open, with one box that finds a name or a place."""
    if not lists:
        return ""
    lower = getattr(P, "LOWER_NAME", "Assembly")
    out = [f'  <section aria-labelledby="nxm">\n    <h2 id="nxm">Members in {years}</h2>']
    out.append('    <p><input type="search" id="nxQ" class="nx-q" placeholder="Name or ' + ("state" if state == "us" else "district")
               + '" aria-label="Find a member by name or district" autocomplete="off"></p>')
    for h, xs in sorted(lists.items(), key=lambda x: x[0] != "S"):
        rows = []
        for x in xs:
            name = html.escape(x["name"])
            name = f'<a href="{html.escape(x["href"])}">{name}</a>' if x["href"] else name
            tags = ("<small>New</small>" if x["new"] else "") + ("<small>Leaving for another office</small>" if x["note"] == "outgoing" else "") + (f"<small>Caucuses with {PLURAL[x['caucus']]}</small>" if x.get("caucus") else "")
            party = "" if balance.table()[state].get("nonpartisan") or x["party"] not in PARTIES else balance.badge(x["party"])
            rows.append(f'<tr><td>{party}</td><td>{name}{tags}</td><td>{html.escape(x["seat"])}</td></tr>')
        new = sum(x["new"] for x in xs)
        out.append(f'    <details class="nx-d"><summary><b>{"Council" if state == "dc" else name_of(h, lower)}</b> <span>{len(xs)} members'
                   + (f", {new} new" if new else "") + '</span></summary><table class="nx-m"><tbody>' + "".join(rows) + "</tbody></table></details>")
    out.append("  </section>\n")
    return "\n".join(out)


# The box's script: the rows with the words typed, in either house.
SCRIPT = """(() => {
  const q = document.getElementById('nxQ');
  if (!q) return;
  const fold = (s) => s.normalize('NFD').replace(/[\\u0300-\\u036f]/g, '').toLowerCase();
  q.addEventListener('input', () => {
    const w = fold(q.value.trim());
    for (const d of document.querySelectorAll('.nx-d')) {
      let n = 0;
      for (const r of d.querySelectorAll('tr')) { r.hidden = !!w && !fold(r.textContent).includes(w); n += !r.hidden; }
      d.open = !!w && n > 0;
      d.hidden = !!w && !n;
    }
  });
})();"""


def page_main(state, P, session, current, opens, today, legs=()):
    """The page's contents below the header: the balance of power, what it means, and that there are no bills yet.
    opens: the session's first day ("2027-01-05") or None."""
    e, as_of = elected(state)
    bal = balances(state)
    lower, label = getattr(P, "LOWER_NAME", "Assembly"), P.session_label(session)
    years_of = lambda s: re.match(r"[\d–]+", P.session_label(s)).group()  # (not Louisiana's "2027 fiscal")
    years = years_of(session)
    facts = balance.table()[state]
    exe = facts.get("executive", "Governor")
    after, before = bal["after"], bal["before"]
    rows = []
    for c, ch in sorted(after["chambers"].items(), key=lambda x: x[0] != "S"):
        cells = f"<td>{_seats_html(ch)}</td>"
        if before:
            was = before["chambers"][c]
            cells = f'<td>{_seats_html(was)}</td>{cells}<td class="nx-c">{_change_html(ch, was, c in bal["notUp"])}</td>'
        rows.append(f'<tr><th scope="row">{name_of(c, lower)}</th>{cells}</tr>')
    gov_cell = lambda g: f'<td>{balance.badge(g[1])} {html.escape(g[0])}</td>'
    new = after["governor"]
    cells = gov_cell(new)
    if before:
        old = before["governor"]
        change = (("Re‑elected" if e["governor"][2].startswith("re-elected") else "No election in 2026") if old[0] == new[0] else
                  f"New {exe.lower()}, same party" if old[1] == new[1] else f"<b>{ONE[new[1]]} replaces {ONE[old[1]]}</b>")
        cells = f'{gov_cell(old)}{cells}<td class="nx-c">{change}</td>'
    rows.append(f'<tr><th scope="row">{exe}</th>{cells}</tr>')
    head = (f'<thead><tr><td></td><th scope="col">Before the election</th><th scope="col">{years}</th>'
            f'<th scope="col" class="nx-c">Change</th></tr></thead>\n    ' if before else "")
    lead = f"The {label} session {'opens' if opens > today else 'opened'} {day_text(opens)}." if opens else ""
    # (From Wikipedia's tables, and where a seat's number is someone else's, theirs too: elected_2026.json.)
    links = [["Wikipedia", e.get("sourceUrl", WIKIPEDIA)]] + ([e["sourceAlso"]] if e.get("sourceAlso") else [])
    note = ("Election results from " + " and ".join(f'<a href="{html.escape(u)}">{html.escape(n)}</a>' for n, u in links)
            + f", checked {day_text(as_of)}.")
    if not before:
        note = ""
        lead += (f" {P.STATE_NAME} didn’t elect legislators in 2026, so the balance of power stays the same. The next "
                 f"legislative election is {NEXT_ELECTION[state]}.")
    reg = (e["chambers"].get("L") or {}).get("registered")
    if reg:
        b, a = reg["before"], reg["after"]
        registered = (f"Counting senators by the party they’re registered with, there will be {a['R']} Republicans (down from {b['R']}), "
                      f"{a['D']} Democrats (up from {b['D']}) and {a['I']} independent.")
    # (2026-12-29, the owner: "pretty unwelcoming". What happens next and what a visitor can do come first; the members
    # beside them; the balance of power in a sentence, its table folded, on the side.)
    power = [f'  <section aria-labelledby="nxh" class="nx-side">\n    <h2 id="nxh">Balance of power</h2>']
    what = meaning(state, after, lower)
    if what:
        # (Each part on its own line, its opening words in bold: "To override a veto:".)
        for line in re.split(r" (?=To override a veto: )", what):
            power.append("    <p>" + re.sub(r"^((?:Divided government|Split legislature|To override a veto):)", r"<b>\1</b>", html.escape(line, quote=False)) + "</p>")
    if not before:
        power.append(f"    <p>{P.STATE_NAME} didn’t elect legislators in 2026, so the balance of power stays the same. The next "
                     f"legislative election is {NEXT_ELECTION[state]}.</p>")
    if reg:
        power.append(f"    <p>{registered}</p>")
    power.append(f'    <details class="nx-seats"><summary>{"Seats before and after the election" if before else "Seats"}</summary>'
                 f'<table class="nx-t{"" if before else " nx-one"}">{head}<tbody>{"".join(rows)}</tbody></table>'
                 + (f'<p class="nx-note">{note}</p>' if note else "") + "</details>")
    power.append("  </section>\n")
    lead = f"The {label} session {'opens' if opens > today else 'opened'} {day_text(opens)}." if opens else f"The {label} session is next."
    out = [f'<main id="main" class="nx">\n  <div class="nx-grid"><div>\n  <section aria-labelledby="nxn" class="nx-next">\n'
           f'    <h2 id="nxn">{html.escape(lead)}</h2>\n'
           f'    <p>No {years} bills yet. They’ll appear here as lawmakers file them, and you can follow them from the first day.</p>\n'
           f'    <p class="nx-acts"><a class="nx-btn" href="/your-legislators/?st={state}">Find your legislators</a>'
           f'<a class="nx-btn" href="/issues/">Follow an issue</a><a href="./">See {years_of(current)} bills</a></p>\n  </section>\n']
    try:
        lists = member_lists(state, P, session, legs, not before)
    except Exception as e:  # (A list it can't make leaves the page without one, rather than the state without a build.)
        print(f"   LOOK: no list of {session}'s members: {type(e).__name__}: {e}")
        lists = {}
    members = _members_html(state, P, lists, years)
    with open(os.path.join(HERE, "states", "elected_members_2026.json"), encoding="utf-8") as f:
        src = (json.load(f).get(state) or {}).get("source")
    if members and src and not os.path.exists(os.path.join(P.DATA, f"contacts_{session}.json")):
        members = members.replace("  </section>\n", f'    <p class="nx-note nx-src">Members from <a href="{html.escape(src[1])}">{html.escape(src[0])}</a>.</p>\n  </section>\n', 1)
    out.append(f'{members}  </div>\n' + "\n".join(power) + '  </div>\n  </main>')
    return "\n".join(out)


STYLE = """a.view-tab { display: flex; align-items: center; text-decoration: none; }
.nx { gap: 26px; padding-top: 18px; }
.nx h2 { margin: 0 0 6px; font: 700 21px/1.25 var(--display); }
.nx p { margin: 0 0 10px; max-width: 62ch; }
.nx a { color: var(--navy); white-space: nowrap; }
.nx .nx-note { color: var(--ink-2); font-size: 13px; }
.nx-grid { display: grid; grid-template-columns: minmax(0, 1.55fr) minmax(0, 1fr); gap: 26px 48px; align-items: start; }
.nx-grid > div { display: grid; gap: 26px; }
.nx-next h2 { font-size: 24px; margin-bottom: 8px; }
.nx-acts { display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: center; margin-top: 14px; }
.nx a.nx-btn { display: inline-block; padding: 9px 16px; border-radius: 8px; background: var(--navy); color: var(--paper, #fff); font-weight: 600; text-decoration: none; }
.nx a.nx-btn + a.nx-btn { background: transparent; color: var(--navy); box-shadow: inset 0 0 0 1.5px var(--navy); }
.nx-side { border-left: 1px solid var(--rule); padding-left: 24px; }
.nx-side h2 { font-size: 17px; }
.nx-side p { font-size: 15px; }
.nx-seats summary { cursor: pointer; color: var(--navy); font-size: 14px; padding: 4px 0; }
@media (max-width: 860px) { .nx-grid { grid-template-columns: 1fr; } .nx-side { border-left: 0; padding-left: 0; border-top: 1px solid var(--rule); padding-top: 18px; } }
.nx-q { width: 100%; max-width: 320px; }
.nx-d { max-width: 720px; border-top: 1px solid var(--rule); }
.nx .nx-src { margin-top: 10px; }
.nx-d:last-of-type { border-bottom: 1px solid var(--rule); }
.nx-d summary { padding: 11px 0; cursor: pointer; font-size: 16px; }
.nx-d summary span { color: var(--ink-2); font-size: 14px; margin-left: 6px; }
.nx-m { border-collapse: collapse; width: 100%; margin: 0 0 14px; }
.nx-m td { padding: 6px 12px 6px 0; border-top: 1px solid var(--rule); vertical-align: top; }
.nx-m td:first-child { width: 34px; }
.nx-m td:last-child { width: 40%; color: var(--ink-2); }
.nx-m small { color: var(--ink-2); font-size: 12px; margin-left: 7px; }
.nx-t { border-collapse: collapse; width: 100%; max-width: 720px; margin: 14px 0 16px; font-variant-numeric: tabular-nums; }
.nx-t.nx-one { max-width: 360px; }
.nx-t th, .nx-t td { text-align: left; vertical-align: top; padding: 10px 14px 10px 0; border-bottom: 1px solid var(--rule); }
.nx-t thead th { font-size: 13px; font-weight: 600; color: var(--ink-2); vertical-align: bottom; }
.nx-t tbody th { font-weight: 600; }
.nx-t .nx-s { white-space: nowrap; font-size: 16px; }
.nx-t .bp-pty { font-size: 13px; }
.nx-t small { display: block; font-size: 13px; color: var(--ink-2); }
@media (max-width: 560px) {
  .nx-t th, .nx-t td { padding: 9px 8px 9px 0; }
  .nx-t th, .nx-t td, .nx-t .nx-s { font-size: 14px; }
  .nx-t small, .nx-t .nx-c, .nx-t thead th { font-size: 12px; }
  .nx-t .bp-pty { font-size: 11px; }
}"""


def header_line(state, lower_name):
    """The party line under a 2027 page's title, as the current session's page has it ("Senate D 35–5 veto-proof ·
    House D 138–21 veto-proof · Governor D"), with the new legislature's seats (2026-12-29, the owner)."""
    bal = balances(state)
    if not bal:
        return ""
    after = bal["after"]
    parts = [balance.chamber_html(name_of(c, lower_name), ch) for c, ch in sorted(after["chambers"].items(), key=lambda x: x[0] != "S")]
    exe = balance.table()[state].get("executive", "Governor")
    new = after["governor"]
    parts.append(f'<span class="bp-ch" title="{exe} {html.escape(new[0])}">{exe} {balance.badge(new[1])}</span>')
    return " · ".join(p for p in parts if p)


def power_line(state, lower_name):
    """The party line on a page of prefiled 2027 bills: "In 2027: Senate D 20–10 (was R 17–13) · ..."."""
    bal = balances(state)
    if not bal:
        return ""
    after, before = bal["after"], bal["before"]
    parts = []
    for c, ch in sorted(after["chambers"].items(), key=lambda x: x[0] != "S"):
        was = ""
        if before and not ch.get("nonpartisan") and ch["majority"] != "C" and before["chambers"][c]["parties"] != ch["parties"]:
            b = before["chambers"][c]
            lead = next(iter(b["parties"]))
            was = f' (was {balance.badge(lead) + " " if lead != next(iter(ch["parties"])) else ""}{_score(b)})'
        parts.append(f'<span class="bp-ch">{balance.chamber_html(name_of(c, lower_name), ch)}{was}</span>')
    exe = balance.table()[state].get("executive", "Governor")
    new = after["governor"]
    was = f" (was {balance.badge(before['governor'][1])})" if before and before["governor"][1] != new[1] else ""
    parts.append(f'<span class="bp-ch" title="{exe} {html.escape(new[0])}">{exe} {balance.badge(new[1])}{was}</span>')
    return f"In {YEAR}: " + " · ".join(parts)

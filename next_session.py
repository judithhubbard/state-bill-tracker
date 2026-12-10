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
            "majority": "C" if coalition else top if ahead else None,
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
        small += [f"{n} {SMALL[k][n > 1]}" for k, n in p[2:]]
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


def page_main(state, P, session, current, opens, today):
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
    out = [f'<main id="main" class="nx">\n  <section aria-labelledby="nxh">\n    <h2 id="nxh">Balance of power in {years}</h2>']
    if lead:
        out.append(f"    <p>{lead.strip()}</p>")
    out.append(f'    <table class="nx-t{"" if before else " nx-one"}">{head}<tbody>{"".join(rows)}</tbody></table>')
    what = meaning(state, after, lower)
    if what:
        out.append(f"    <p>{html.escape(what)}</p>")
    if reg:
        out.append(f"    <p>{registered}</p>")
    if note:
        out.append(f'    <p class="nx-note">{note}</p>')
    out.append(f'  </section>\n  <section aria-labelledby="nxb">\n    <h2 id="nxb">Bills</h2>\n    <p>No {years} bills yet. They appear here once '
               f'lawmakers file them. <a href="./">See {years_of(current)} bills</a></p>\n  </section>\n  </main>')
    return "\n".join(out)


STYLE = """.nx { gap: 26px; padding-top: 18px; border-top: 2px solid var(--ink); }
.nx h2 { margin: 0 0 6px; font: 700 21px/1.25 var(--display); }
.nx p { margin: 0 0 10px; max-width: 62ch; }
.nx a { color: var(--navy); white-space: nowrap; }
.nx .nx-note { color: var(--ink-2); font-size: 13px; }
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

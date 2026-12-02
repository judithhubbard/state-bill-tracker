#!/usr/bin/env python3
"""How often a vetoed bill is overridden, by how its passage votes compare with the override threshold and by whether
the governor (or President, or DC's Mayor) shares the legislature's majority party. notes/override-odds.md has the
method and the results; this is the measurement behind them (2026-12-02, the owner's question about "ask your
legislators to urge the governor to sign/veto it").

Reads every state's records through its converter (the sessions the site shows, 2023-26; the light history has no votes),
one state per process. Data comes from DATA_ROOT (default: this repo), since a worktree has no data of its own.

Usage: python3 tools/override_odds.py [state ...]           (one JSON line per vetoed bill, to stdout)
       python3 tools/override_odds.py --report rows/*.jsonl   (the tables for notes/override-odds.md)
"""
import collections, importlib, json, math, os, re, subprocess, sys
from fractions import Fraction

HERE = os.environ.get("DATA_ROOT") or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, HERE)

STATES = ["ak", "al", "ar", "az", "ca", "co", "ct", "dc", "de", "fl", "ga", "hi", "ia", "id", "il", "in", "ks", "ky",
          "la", "ma", "md", "me", "mi", "mn", "mo", "ms", "mt", "nc", "nd", "ne", "nh", "nj", "nm", "nv", "ny", "oh", "ok",
          "or", "pa", "ri", "sc", "sd", "tn", "tx", "ut", "va", "vt", "wa", "wi", "wv", "wy", "us"]

# Each legislature's override rule: (share, base). base "elected": of each house's members (seats); "present": of the
# members present and voting (here: the passage vote's yeas + nays). Read from each profile.js `override` tip and
# states/legislatures.json; checked against the constitutions named in notes/override-odds.md.
RULE = {
    "ak": ("2/3", "joint"),  # both houses together, 40 of 60 (Art. II, sec. 16); 3/4 for appropriations
    "al": ("1/2+", "elected"), "ar": ("1/2+", "elected"), "in": ("1/2+", "elected"), "ky": ("1/2+", "elected"),
    "tn": ("1/2+", "elected"), "wv": ("1/2+", "elected"),
    "az": ("2/3", "elected"), "ca": ("2/3", "elected"), "co": ("2/3", "elected"), "ct": ("2/3", "elected"),
    "ga": ("2/3", "elected"), "hi": ("2/3", "elected"), "ia": ("2/3", "elected"), "ks": ("2/3", "elected"),
    "la": ("2/3", "elected"), "mi": ("2/3", "elected"), "mn": ("2/3", "elected"), "mo": ("2/3", "elected"),
    "nd": ("2/3", "elected"), "nj": ("2/3", "elected"), "nv": ("2/3", "elected"), "ny": ("2/3", "elected"),
    "ok": ("2/3", "elected"), "pa": ("2/3", "elected"), "sd": ("2/3", "elected"), "ut": ("2/3", "elected"),
    "wy": ("2/3", "elected"), "ms": ("2/3", "present"),
    "fl": ("2/3", "present"), "id": ("2/3", "present"), "ma": ("2/3", "present"), "me": ("2/3", "present"),
    "mt": ("2/3", "present"), "nh": ("2/3", "present"), "nm": ("2/3", "present"), "or": ("2/3", "present"),
    "sc": ("2/3", "present"), "tx": ("2/3", "present"), "va": ("2/3", "present"), "vt": ("2/3", "present"),
    "wa": ("2/3", "present"), "wi": ("2/3", "present"), "dc": ("2/3", "present"), "us": ("2/3", "present"),
    "de": ("3/5", "elected"), "il": ("3/5", "elected"), "md": ("3/5", "elected"), "ne": ("3/5", "elected"),
    "oh": ("3/5", "elected"), "nc": ("3/5", "present"), "ri": ("3/5", "present"),
}
# Where a veto after the session can still be overridden at the next regular session (so a later session's floor votes
# count as a chance): Florida, Indiana, Maryland, Nevada (their profiles' tips and NOTES).
NEXT_SESSION = {"fl", "in", "md", "nv"}
# Where a veto after the session ends stands (Texas, Kentucky, West Virginia): later special-session votes are no chance.
AFTER_STANDS = {"tx", "ky", "wv"}

OVERRIDE = re.compile(r"overrid|over (?:the )?(?:governor'?s?|mayor'?s?|president'?s?)?\s*(?:objections|veto)|notwithstanding (?:the )?(?:objections|veto)"
                      r"|passed,? (?:the )?(?:governor'?s? )?(?:objections|veto) (?:to the contrary )?notwithstanding|veto (?:was )?not sustained", re.I)
FAILED_OVERRIDE = re.compile(r"fail\w* (?:to (?:override|pass|be passed)|of passage)|not (?:passed|adopted) notwithstanding|override (?:failed|lost)|not overrid|veto sustained|sustain(?:ed|s)? the (?:\w+ )?veto", re.I)
VETO_WORD = re.compile(r"veto|overrid|objection", re.I)


def need(state, house, seats, yes, no):
    share, base = RULE[state]
    if share == "1/2+":
        return seats[house] // 2 + 1
    f = Fraction(share)
    if base == "present":
        return math.ceil(f * (yes + no))
    return math.ceil(f * seats[house])


def party_on(state, day, history, now):
    """(executive party, {house: majority party}) on the day: states/party_history.json's yearly table (as of about
    March 1) for 2015-25, balance.current() after that."""
    year = day[:4]
    snap = history.get(year)
    if snap and state in snap and int(year) < 2026:
        dots = snap[state]["dots"]
        return dots[-1][0], [d[0] for d in dots[:-1]]
    if now:
        return now["governor"][1], [c["majority"] for c in now["chambers"].values()]
    return None, []


def collect(state):
    P = importlib.import_module(f"states.{state}.profile")
    C = importlib.import_module(f"states.{state}.convert")
    W = importlib.import_module("states.window")
    seats = json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"][state]["seats"]
    history = json.load(open(os.path.join(HERE, "states", "party_history.json")))
    import balance
    try:
        now = balance.current(state)
    except Exception:
        now = None
    sessions = sorted(W.shown(P.DATA, C.sessions()))
    loaded = {}
    for s in sessions:
        if int(str(s)[:4]) < 2023 and state not in ("nj",):
            continue
        try:
            loaded[s] = C.load_session(s)[0]
        except Exception as e:
            print(f"{state} {s}: {e}", file=sys.stderr)
    # Every day the legislature held a floor vote, per session (a chance to override).
    floor_days = {s: sorted({str(v[3])[:10] for r in recs for v in r.get("votes") or [] if v[1] == "F" and v[3]})
                  for s, recs in loaded.items()}
    order = sorted(loaded)
    for i, s in enumerate(order):
        later_days = floor_days[s] + ([d for t in order[i + 1:i + 2] for d in floor_days[t]] if state in NEXT_SESSION else [])
        for r in loaded[s]:
            kd = r.get("keyDates") or []
            vetoed = [x for x in (kd[6] if len(kd) > 6 and kd[6] else "").split(";") if x]
            if r["stage"] not in (5, 6) or r.get("ballot") or "const" in (r.get("topics") or []):
                continue
            lines = sorted((str(d)[:10], t) for v in r["vers"] for d, t in v["actions"])
            if not vetoed:
                # (Maryland's records carry no veto date: the history's first line naming the veto.)
                vetoed = [d for d, t in lines if re.search(r"\bveto", t, re.I) and not OVERRIDE.search(t)][:1]
            if not vetoed and r["stage"] == 6:
                vetoed = [(r.get("last") or "")[:10]]
            if not vetoed:
                continue
            vday = vetoed[-1][:10]
            if not vday:
                continue  # (Wisconsin's partial vetoes of laws: a veto marker with no day, not a whole veto)
            over_line = any(OVERRIDE.search(t) and not FAILED_OVERRIDE.search(t) for d, t in lines if d >= vday)
            if r["stage"] == 5 and not over_line:
                continue  # a law with an item veto, or a veto the record shows only as a date (not a whole veto)
            votes = [v for v in r.get("votes") or [] if v[1] == "F" and v[3]]
            passage = {}
            for v in votes:
                d = str(v[3])[:10]
                if d > vday or VETO_WORD.search(str(v[2] or "")):
                    continue
                ok = v[7].endswith("P") if len(v) > 7 and v[7] else v[4] > v[5]
                if ok and (v[0] not in passage or d >= passage[v[0]][0]):
                    passage[v[0]] = (d, v[4], v[5])
            after = [v for v in votes if str(v[3])[:10] >= vday and (VETO_WORD.search(str(v[2] or "")) or str(v[3])[:10] > vday)]
            if state in AFTER_STANDS:
                end = regular_end(floor_days[s], vday)
                chance = any(vday <= d <= end for d in floor_days[s])
            else:
                chance = any(d >= vday for d in later_days)
            chance = chance or r["stage"] == 5 or bool(after)
            exe, maj = party_on(state, vday, history, now)
            houses = sorted(seats)
            row = {"st": state, "session": s, "num": r["nums"][0], "veto": vday, "stage": r["stage"],
                   "overridden": r["stage"] == 5, "attempt": bool(after) or r["stage"] == 5, "chance": chance,
                   "exec": exe, "maj": maj, "pocket": any(re.search(r"pocket", t, re.I) for _, t in lines)}
            if state == "ak":
                if len(passage) == 2:
                    yes = sum(p[1] for p in passage.values())
                    row["houses"] = {"J": {"yes": yes, "no": sum(p[2] for p in passage.values()), "need": 40}}
            else:
                row["houses"] = {h: {"yes": passage[h][1], "no": passage[h][2],
                                     "need": need(state, h, seats, passage[h][1], passage[h][2])} for h in houses if h in passage}
            row["complete"] = len(row.get("houses", {})) == (1 if state == "ak" else len(houses))
            print(json.dumps(row))


def regular_end(days, vday):
    """The last floor-vote day of the regular session in the veto's year: the last day before a gap of 30 days or more
    (a special session later in the year is no chance to override in Texas, Kentucky or West Virginia)."""
    ys = [d for d in days if d[:4] == vday[:4]]
    from datetime import date
    end = ys[0] if ys else vday
    for a, b in zip(ys, ys[1:]):
        if (date.fromisoformat(b) - date.fromisoformat(a)).days >= 30:
            break
        end = b
    return end


def kind(r):
    """same: the executive's party holds every chamber; opposite: the other major party holds every chamber; split: one
    each (or a chamber with no majority); nonpartisan (Nebraska); coalition (Alaska's bipartisan coalitions)."""
    if r["st"] == "ne":
        return "nonpartisan"
    if r["st"] == "ak":
        return "coalition"
    if not r["exec"] or not r["maj"]:
        return "unknown"
    if all(m == r["exec"] for m in r["maj"]):
        return "same"
    if r["exec"] in "DR" and all(m in ("D", "R") and m != r["exec"] for m in r["maj"]):
        return "opposite"
    return "split"


def margin(r):
    """Votes to spare (or short, negative) in the house closest to the line."""
    return min(h["yes"] - h["need"] for h in r["houses"].values())


def unblocked(r):
    """Short of the line on yeas, but its noes were too few to block an override had every member voted (a members-based
    rule, where absences count against the bill: Kansas, Oklahoma)."""
    st = r["st"]
    share, base = RULE[st]
    if base == "present":
        return False
    seats = json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"][st]["seats"]
    tot = lambda h: 60 if h == "J" else seats[h]
    return all(h["no"] <= tot(k) - h["need"] for k, h in r["houses"].items())


def report(paths):
    rows = [json.loads(l) for p in paths for l in open(p) if l.strip()]
    pct = lambda a, b: f"{100 * a / b:.0f}%" if b else "–"
    by = collections.defaultdict(list)
    for r in rows:
        by[r["st"]].append(r)
    lines = []
    T = collections.Counter()
    head = ("| State | Rule | Vetoes | With both votes | Cleared the line | Overridden (cleared) | Cleared, legislature could still vote "
            "| Overridden of those | Same party: cleared / overridden | Opposite: cleared / overridden | Split: cleared / overridden "
            "| Short on yeas, noes too few to block / overridden | Short by 1-3 / overridden | Short by more / overridden |")
    lines.append(head)
    lines.append("|" + "---|" * (head.count("|") - 1))
    for st in STATES:
        rs = by.get(st, [])
        if not rs:
            continue
        c = collections.Counter()
        for r in rs:
            c["v"] += 1
            if not r["complete"]:
                c["inc"] += 1
                c["inc_o"] += r["overridden"]
                continue
            m = margin(r)
            k = kind(r)
            c["w"] += 1
            if m >= 0:
                c["c"] += 1; c["c_o"] += r["overridden"]
                if r["chance"]:
                    c["cc"] += 1; c["cc_o"] += r["overridden"]
                    c[k] += 1; c[k + "_o"] += r["overridden"]
            elif unblocked(r):
                c["u"] += 1; c["u_o"] += r["overridden"]
            elif m >= -3:
                c["n"] += 1; c["n_o"] += r["overridden"]
            else:
                c["b"] += 1; c["b_o"] += r["overridden"]
        T.update(c)
        share, base = RULE[st]
        rule = {"1/2+": "majority of members", "2/3": "2/3", "3/5": "3/5"}[share] + ("" if share == "1/2+" else {"elected": " of members", "present": " of those voting", "joint": " of both houses together"}[base])
        cell = lambda k: f"{c[k]} / {c[k + '_o']}" if c[k] else "–"
        lines.append(f"| {st.upper()} | {rule} | {c['v']} | {c['w']} | {c['c']} | {c['c_o']} ({pct(c['c_o'], c['c'])}) | {c['cc']} | "
                     f"{c['cc_o']} ({pct(c['cc_o'], c['cc'])}) | {cell('same')} | {cell('opposite')} | {cell('split')} | {cell('u')} | {cell('n')} | {cell('b')} |")
    c = T
    cell = lambda k: f"{c[k]} / {c[k + '_o']}" if c[k] else "–"
    lines.append(f"| **All** | | {c['v']} | {c['w']} | {c['c']} | {c['c_o']} ({pct(c['c_o'], c['c'])}) | {c['cc']} | "
                 f"{c['cc_o']} ({pct(c['cc_o'], c['cc'])}) | {cell('same')} | {cell('opposite')} | {cell('split')} | {cell('u')} | {cell('n')} | {cell('b')} |")
    lines.append("")
    lines.append(f"Overall, of vetoes the legislature could still vote on whose passage cleared the line: same party "
                 f"{pct(c['same_o'], c['same'])} overridden ({c['same_o']} of {c['same']}), opposite party {pct(c['opposite_o'], c['opposite'])} "
                 f"({c['opposite_o']} of {c['opposite']}), split legislature {pct(c['split_o'], c['split'])} ({c['split_o']} of {c['split']}). "
                 f"Short on yeas but with too few noes to block: {c['u_o']} of {c['u']} overridden. Short by 1-3 votes in a house: {c['n_o']} of {c['n']} overridden; short by more: {c['b_o']} of {c['b']}. "
                 f"Vetoes without a recorded passage vote in each house: {c['inc']} ({c['inc_o']} overridden).")
    return "\n".join(lines)


def js(paths):
    """OVR_B for tracker.html's ?asks=b mockup: {st: {rule: [share, base], seats, same, opp, all}}, each [vetoes, overridden]
    among vetoes the legislature could still vote on whose passage cleared the line."""
    rows = [json.loads(l) for p in paths for l in open(p) if l.strip()]
    leg = json.load(open(os.path.join(HERE, "states", "legislatures.json")))["states"]
    out = {}
    for st in STATES:
        share, base = RULE[st]
        seats = dict(leg[st]["seats"])
        if st == "ak":
            seats["J"] = sum(seats.values())
        o = {"rule": ["1/2" if share == "1/2+" else share, {"elected": "e", "present": "p", "joint": "j"}[base]], "seats": seats}
        for r in rows:
            if r["st"] != st or not r["complete"] or not r["chance"] or margin(r) < 0:
                continue
            k = {"same": "same", "opposite": "opp"}.get(kind(r))
            for key in filter(None, (k, "all")):
                o.setdefault(key, [0, 0])
                o[key][0] += 1
                o[key][1] += int(r["overridden"])
        out[st] = o
    return json.dumps(out, separators=(",", ":"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--js"]:
        print(js(sys.argv[2:]))
    elif sys.argv[1:2] == ["--report"]:
        print(report(sys.argv[2:]))
    else:
        for st in sys.argv[1:] or STATES:
            collect(st)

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
import collections, importlib, json, os, sys

HERE = os.environ.get("DATA_ROOT") or os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, HERE)
sys.path.append(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))  # (override_rates.py)

STATES = ["ak", "al", "ar", "az", "ca", "co", "ct", "dc", "de", "fl", "ga", "hi", "ia", "id", "il", "in", "ks", "ky",
          "la", "ma", "md", "me", "mi", "mn", "mo", "ms", "mt", "nc", "nd", "ne", "nh", "nj", "nm", "nv", "ny", "oh", "ok",
          "or", "pa", "ri", "sc", "sd", "tn", "tx", "ut", "va", "vt", "wa", "wi", "wv", "wy", "us"]

from override_rates import RULE, rows, kind, margin, rates  # noqa: E402 (after the path is set)


def collect(state):
    P = importlib.import_module(f"states.{state}.profile")
    C = importlib.import_module(f"states.{state}.convert")
    W = importlib.import_module("states.window")
    loaded = {}
    for s in sorted(W.shown(P.DATA, C.sessions())):
        if int(str(s)[:4]) < 2023 and state not in ("nj",):
            continue
        try:
            loaded[s] = C.load_session(s)[0]
        except Exception as e:
            print(f"{state} {s}: {e}", file=sys.stderr)
    for row in rows(state, loaded):
        print(json.dumps(row))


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
    """Each state's rates() as JSON, from saved rows."""
    rs = [json.loads(l) for p in paths for l in open(p) if l.strip()]
    return json.dumps({st: rates(st, [r for r in rs if r["st"] == st]) for st in STATES}, separators=(",", ":"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--js"]:
        print(js(sys.argv[2:]))
    elif sys.argv[1:2] == ["--report"]:
        print(report(sys.argv[2:]))
    else:
        for st in sys.argv[1:] or STATES:
            collect(st)

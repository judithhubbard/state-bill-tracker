"""The National Popular Vote compact's own page, /issues/popularvote/compact/ (the owner, 2026-12-17: "catchy now; the
timeline matters most"). Run by build_site.sh right after issues_site.py (python3 npv_page.py SITE), from states/npv/compact.json
(hand-entered, each joining checked against its session law) and the issue's own bills (issues/popularvote/bills.json).

Three parts: a step chart of electoral votes joined over the years with 270 marked; 538 squares, one per electoral
vote, the members' filled and a line at 270; the bills in this session's states, to join or to leave. Strictly neutral:
who joined, when, the count, what's pending, the one referendum; one plain paragraph on how it works.
"""
import html, json, os, re
from datetime import date

e = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = {"AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
         "CT": "Connecticut", "DE": "Delaware", "DC": "District of Columbia", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii",
         "ID": "Idaho", "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
         "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota", "MS": "Mississippi",
         "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada", "NH": "New Hampshire", "NJ": "New Jersey",
         "NM": "New Mexico", "NY": "New York", "NC": "North Carolina", "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma",
         "OR": "Oregon", "PA": "Pennsylvania", "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota",
         "TN": "Tennessee", "TX": "Texas", "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington",
         "WV": "West Virginia", "WI": "Wisconsin", "WY": "Wyoming"}
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def day(d):
    y, m, dd = (int(x) for x in d.split("-"))
    return f"{MON[m - 1]} {dd}, {y}"


def load():
    return json.load(open(os.path.join(HERE, "states", "npv", "compact.json"), encoding="utf-8"))


def ev_at(d, st, when):
    """A state's electoral votes on a day: the 2000 census's until 2011, the 2010 census's until 2021, then 2020's."""
    key = "ev2000" if when < "2011-01-01" else "ev2010" if when < "2021-01-01" else "ev2020"
    return d[key].get(st, d["ev2020"][st])


def steps(d):
    """[(day, total, label)]: the running total after each joining, and at each census's new count."""
    out, members = [], []
    events = [(j["date"], "join", j["st"]) for j in d["joined"]] + [("2011-01-01", "census", ""), ("2021-01-01", "census", "")]
    for when, kind, st in sorted(events):
        if kind == "join":
            members.append(st)
        total = sum(ev_at(d, s, when) for s in members)
        out.append((when, total, st if kind == "join" else "census"))
    return out


def chart(d):
    """The step chart: years across, electoral votes up, a dashed line at 270, each year's joinings labeled."""
    W, H, L, R, T, B = 760, 330, 44, 16, 18, 34
    y0, y1 = 2006, date.today().year + 1
    X = lambda when: L + (int(when[:4]) + (int(when[5:7]) - 1) / 12 + (int(when[8:10]) - 1) / 365 - y0) / (y1 - y0) * (W - L - R)
    Y = lambda v: T + (1 - v / 300) * (H - T - B)
    st = steps(d)
    pts, prev = [f"{X(f'{y0}-01-01'):.1f},{Y(0):.1f}"], 0
    for when, total, _ in st:
        pts += [f"{X(when):.1f},{Y(prev):.1f}", f"{X(when):.1f},{Y(total):.1f}"]
        prev = total
    pts.append(f"{X(date.today().isoformat()):.1f},{Y(prev):.1f}")
    # (Each year's joinings in one label, "CO, DE, NM, OR +24", at the year's last step.)
    by_year = {}
    for j in d["joined"]:
        by_year.setdefault(j["date"][:4], []).append(j)
    # (Each label where it overlaps no other and no part of the line: above its step to the left, else below it to the
    # right, else above to the right; widths estimated at 6.8 a letter.)
    labels, boxes = [], []
    def free(b):
        return all(b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3] for o in boxes)
    for yr, js in sorted(by_year.items()):
        last = max(js, key=lambda j: j["date"])
        total = next(t for w, t, s in st if w == last["date"])
        add = sum(ev_at(d, j["st"], j["date"]) for j in js)
        text = f'{", ".join(j["st"] for j in js)} +{add}'
        x, y, w = X(last["date"]), Y(total), len(text) * 6.8
        for ax, ay, anchor in ((x - 5, y - 6, "end"), (x + 5, y + 16, "start"), (x + 5, y - 6, "start"), (x - 5, y + 16, "end")):
            b = (ax - w if anchor == "end" else ax, ay - 11, ax if anchor == "end" else ax + w, ay + 2)
            if free(b) and b[2] < W - 2:
                break
        boxes.append(b)
        labels.append(f'<text x="{ax:.1f}" y="{ay:.1f}" text-anchor="{anchor}" class="lab">{e(text)}</text>')
    grid = "".join(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" class="g"/><text x="{L - 6}" y="{Y(v) + 4:.1f}" text-anchor="end" class="ax">{v}</text>'
                   for v in (0, 100, 200))
    years = "".join(f'<text x="{X(f"{yy}-01-01"):.1f}" y="{H - B + 18}" text-anchor="middle" class="ax">{yy}</text>'
                    for yy in range(y0 + (y0 % 2), y1 + 1, 4))
    return (f'<svg class="npvchart" viewBox="0 0 {W} {H}" role="img" aria-label="Electoral votes held by the states that have joined, by year, against the 270 needed">'
            f'{grid}<line x1="{L}" x2="{W - R}" y1="{Y(270):.1f}" y2="{Y(270):.1f}" class="need"/>'
            f'<text x="{L + 4}" y="{Y(270) - 6:.1f}" class="needl">270 needed to take effect</text>'
            f'<polyline points="{" ".join(pts)}" class="line"/>{"".join(labels)}{years}</svg>')


def squares(d):
    """538 squares, 27 to a row so the line under the tenth row is 270: the members' first, in the order they joined,
    each state's run shaded in turn; then the rest, by name."""
    members = [j["st"] for j in sorted(d["joined"], key=lambda j: j["date"])]
    rest = sorted((s for s in d["ev2020"] if s not in members), key=lambda s: NAMES[s])
    cells = []
    for i, s in enumerate(members + rest):
        on = s in members
        cls = f'{"on" if on else "off"}{" alt" if on and members.index(s) % 2 else ""}'
        tip = e(f"{NAMES[s]}, {d['ev2020'][s]} electoral votes{' (joined)' if on else ''}")
        cells += [f'<i class="{cls}" title="{tip}"></i>'] * d["ev2020"][s]
    return f'<div class="sq" role="img" aria-label="538 electoral votes, {sum(d["ev2020"][s] for s in members)} of them in states that have joined">{"".join(cells)}</div>'


def bills_now(site, members):
    """This session's bills from the issue's own records: in states that haven't joined (to join), and in those that
    have (to leave). [(state code, its row)] each, newest session only."""
    try:
        got = json.load(open(os.path.join(site, "issues", "popularvote", "bills.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return [], [], 0
    newest = max((b[10][1] for bs in got.values() for b in bs if b[10]), default=0)
    join, leave = [], []
    for st, bs in sorted(got.items()):
        for b in bs:
            if not b[10] or b[10][1] != newest:
                continue
            # (Leaving: a repeal or withdrawal, by its title; a member state's joining bill, Virginia's in 2026, is a joining.)
            out = bool(re.search(r"\b(?:repeal|withdraw)", (b[1] or "") + " " + (b[2] or ""), re.I))
            (leave if out else join).append((st, b))
    return join, leave, newest


def short(now):
    """"Died in the Federalism, Military Affairs & Elections Committee" as "Died in committee" (the full words in the tip)."""
    s = re.sub(r"\b(?:[Ii]n|by) (?:the )?(?:[A-Z][\w,&'. -]*?)?(?:House |Senate )?[Cc]ommittee\b.*$", "in committee", now or "")
    s = re.sub(r"^Held for further study in committee", "Held in committee", s)
    return s[:1].upper() + s[1:]


def bill_rows(rows, d, up):
    """One line a state: its name and votes, its bills' numbers (each linked), and how far the furthest got, with the
    site's progress marks (the owner, 2026-12-23: the titles, all the compact's, made a wall of text)."""
    import issues_site
    by = {}
    for st, b in rows:
        by.setdefault(st, []).append(b)
    out = []
    for st, bs in by.items():
        S = st.upper()
        best = max(bs, key=lambda b: (b[3] or 0, b[8] or ""))
        nums = ", ".join(f'<a href="{up}{e(b[4])}" title="{e(b[1])}">{e(b[0])}</a>' for b in bs)
        out.append(f'<li><span class="bst">{e(NAMES.get(S, S))} <span class="ev">{d["ev2020"].get(S, "")} votes</span></span>'
                   f'<span class="bn">{nums}</span>'
                   f'<span class="bnow" title="{e(best[12])}">{issues_site.pips(best[3], st, best[12], best[6] or "")} {e(short(best[12]))}</span></li>')
    return "".join(out), len(by)


CSS = """
.npv h2 { font-size: 19px; margin: 34px 0 6px; } .npv .sub2 { color: var(--ink-2); margin: 0 0 14px; max-width: 760px; }
.npvstat { display: flex; align-items: baseline; gap: 12px; margin: 22px 0 4px; } .npvstat b { font: 800 46px/1 var(--display); }
.npvstat span { color: var(--ink-2); font-size: 17px; }
.npvchart { width: 100%; max-width: 820px; height: auto; display: block; margin: 8px 0 0; }
.npvchart .g { stroke: var(--rule); stroke-width: 1; } .npvchart .ax { fill: var(--ink-2); font: 12px var(--body); }
.npvchart .need { stroke: var(--pg-desk); stroke-width: 2; stroke-dasharray: 6 5; } .npvchart .needl { fill: var(--ink-2); font: 600 12px var(--body); }
.npvchart .line { fill: none; stroke: var(--navy); stroke-width: 3; stroke-linejoin: round; }
.npvchart .lab { fill: var(--ink); font: 600 11.5px var(--body); }
@media (max-width: 600px) { .npvchart .lab { display: none; } .npvchart .ax, .npvchart .needl { font-size: 20px; } }
.sq { display: grid; grid-template-columns: repeat(27, 10px); gap: 2px; margin: 10px 0 6px; position: relative; width: max-content; }
.sq i { width: 10px; height: 10px; border-radius: 2px; border: 1px solid var(--rule); box-sizing: border-box; }
.sq i.on { background: var(--navy); border-color: var(--navy); } .sq i.on.alt { opacity: .62; }
.sq i:nth-child(n+244):nth-child(-n+270) { box-shadow: 0 2px 0 0 var(--pg-desk); }
.sqkey { color: var(--ink-2); font-size: 14px; max-width: 760px; }
.jl { list-style: none; padding: 0; margin: 0; max-width: 820px; } .jl li { display: grid; grid-template-columns: 7.5em 1fr auto; gap: 4px 14px; padding: 9px 0; border-top: 1px solid var(--rule); }
.jl .jd { color: var(--ink-2); } .jl .jv { font-variant-numeric: tabular-nums; color: var(--ink-2); } .jl .jb { color: var(--ink-2); font-size: 14px; grid-column: 2 / -1; }
.bbox { border: 1px solid var(--rule); border-radius: 10px; background: var(--sheet); padding: 4px 18px 6px; max-width: 860px; margin: 0 0 22px; }
.bbox h3 { font: 700 16px/1.3 var(--body); color: var(--ink); text-transform: none; letter-spacing: 0; margin: 12px 0 6px; }
.bl { list-style: none; padding: 0; margin: 0; } .bl li { display: grid; grid-template-columns: 12em 1fr 17em; gap: 4px 14px; padding: 10px 0; border-top: 1px solid var(--rule); align-items: baseline; }
.bl .bst .ev { color: var(--ink-2); font-size: 13px; } .bl .bnow { color: var(--ink-2); font-size: 14px; } .bl .bnow .pips { margin-right: 6px; vertical-align: middle; }
@media (max-width: 600px) { .jl li, .bl li { grid-template-columns: 1fr auto; } .jl .jb, .bl .bnow { grid-column: 1 / -1; } }
"""


def write(site, HEAD, css, site_meta):
    d = load()
    members = {j["st"] for j in d["joined"]}
    have = sum(d["ev2020"][s] for s in members)
    join, leave, newest = bills_now(site, members)
    (jrows, nj), (lrows, nl) = bill_rows(join, d, "../../"), bill_rows(leave, d, "../../")
    name = "National Popular Vote compact"
    title = "The National Popular Vote compact"
    desc = (f"The states that have joined the National Popular Vote compact, when each joined, and the electoral votes they "
            f"hold: {have} of the 270 it needs to take effect. With this session's bills to join or leave it.")
    span = f"{newest - 1}–{str(newest)[2:]}" if newest % 2 == 0 else str(newest)
    def jrow(j):
        how = {"signed": "signed", "enacted": "became law"}.get(j["how"], "became law " + j["how"])
        src = f' &middot; <a href="{e(j["source"])}">{e(j["law"] or "The law")} &rsaquo;</a>' if j["source"] else ""
        return (f'<li><span class="jd">{e(day(j["date"]))}</span><span>{e(NAMES[j["st"]])}</span>'
                f'<span class="jv">+{ev_at(d, j["st"], j["date"])}</span><span class="jb">{e(j["bill"])}, {e(how)}{src}</span></li>')
    # (Newest first, the owner, 2026-12-23: the chart above reads oldest to newest; the list is read for what's recent.)
    joined = "".join(jrow(j) for j in sorted(d["joined"], key=lambda j: j["date"], reverse=True))
    votes = "".join(f'<p class="sub2">{e(NAMES[v["st"]])}&rsquo;s voters {e(v["result"])} its law in {v["date"][:4]}: {e(v["what"])}, {v["yes"]}% yes. <a href="{e(v["source"])}">Results &rsaquo;</a></p>' for v in d.get("votes", []))
    import issues_site
    body = HEAD.format(title=e(f"{title} · State Bill Tracker"), desc=e(desc), css=css() + issues_site.FOLLOW_CSS + CSS,
                       meta=site_meta.tags(f"{title} · State Bill Tracker", desc, site_meta.root() + "issues/popularvote/compact/") + site_meta.analytics()) + f"""
<p class="crumbs"><a href="../../../">State Bill Tracker</a> / <a href="../../">Issues</a> / <a href="../">{e(name)}</a><span class="sitenav"><a href="/your-bills/">Your bills</a><a href="/your-legislators/">Your legislators</a><a href="/about/">About</a></span></p>
<div class="npv">
<div class="titlerow"><h1>{title}</h1><div id="ifollow" data-issue="popularvote" data-name="{e(name)}" data-all></div></div>
<p class="rback"><a href="../">&larr; {e(name)} bills</a></p>
<p class="lede">States that join agree to give their electoral votes to the presidential candidate who wins the most votes nationwide. It takes effect only once the states that have joined hold 270 of the 538 electoral votes, a majority; until then each state awards its votes as it does now.</p>
<div class="npvstat"><b>{have}</b><span>of 270 electoral votes &middot; {len(members) - ("DC" in members)} states and the District of Columbia</span></div>
<h2>Joined over the years</h2>
{chart(d)}
<p class="sqkey">Electoral votes as counted when each state joined; each census changes the count (2011, 2021).</p>
<h2>All 538 electoral votes</h2>
<p class="sub2">Filled: states that have joined, in the order they joined. The line under the tenth row is 270.</p>
{squares(d)}
<h2>Bills in {span}</h2>
{f'<div class="bbox"><h3>To join ({nj} state{"" if nj == 1 else "s"})</h3><ul class="bl">{jrows}</ul></div>' if nj else '<p class="sub2">No bills to join it this session yet.</p>'}
{f'<div class="bbox"><h3>To leave it ({nl} state{"" if nl == 1 else "s"})</h3><ul class="bl">{lrows}</ul></div>' if nl else ""}
<h2>States that have joined</h2>
<ul class="jl">{joined}</ul>
{votes}
<p class="rsrc">Each joining from the state&rsquo;s session laws; bills from each legislature&rsquo;s records. Earlier attempts that didn&rsquo;t become law are left out.</p>
</div>
</main>
<script>{issues_site.FOLLOW_JS}</script>
</body>
</html>
"""
    os.makedirs(os.path.join(site, "issues", "popularvote", "compact"), exist_ok=True)
    # (Any compact bill that became law and isn't in the table: a joining by a state not listed, a repeal by one that is.
    # check_site.py reads this from the live site and fails until compact.json is updated.)
    missing = [f"{NAMES.get(st.upper(), st)} {b[0]} ({b[7]}, a joining)" for st, b in join if (b[3] or 0) >= 5 and st.upper() not in members] + \
              [f"{NAMES.get(st.upper(), st)} {b[0]} ({b[7]}, a repeal)" for st, b in leave if (b[3] or 0) >= 5]
    for m in missing:
        print(f"the compact page: LOOK {m} became law; add it to states/npv/compact.json")
    json.dump({"missing": missing}, open(os.path.join(site, "issues", "popularvote", "compact", "check.json"), "w"))
    open(os.path.join(site, "issues", "popularvote", "compact", "index.html"), "w", encoding="utf-8").write(body)
    return have


if __name__ == "__main__":
    import sys
    import issues_site, site_meta
    print(f"the National Popular Vote compact page: {write(sys.argv[1], issues_site.HEAD, issues_site.css, site_meta)} of 270 electoral votes")

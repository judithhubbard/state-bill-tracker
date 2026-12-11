"""Who was elected to each legislature on November 3, 2026, for the light 2027 pages of states whose own lists don't hold
the members-elect yet (2026-12-11, the owner; next_session.py's member_lists()): read by hand from Wikipedia's page on
each chamber's election (its "summary by district" table), one request every 1.2 seconds, and checked against
states/elected_2026.json's party totals; a chamber whose count doesn't match is left out. A chamber only partly up for
election lists the winners; the page adds the senators who weren't up. Congress is states/us/elected.py's. South Dakota's
are its Legislature's own list of the 2027 session's members (sdlegislature.gov's API); Vermont's the Secretary of State's
official results (static.electionresults.vermont.gov, which the results site reads); DC's are written here.
Illinois's, Rhode Island's and Utah's are MultiState's result pages (multistate.us/elections/results/, whose robots.txt bars
nothing): Illinois's elections board bars programs, Rhode Island's refuses them, and Wikipedia's pages have no winners yet.

Usage: python3 tools/elected_members.py CACHE_DIR   (pages are kept in CACHE_DIR; a page there isn't read again)
"""
import gzip
import html, json, os, re, sys, time, urllib.parse, urllib.request
from collections import Counter
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "states", "elected_members_2026.json")
NAMES = dict(**{"or": "Oregon"}, ak="Alaska", ar="Arkansas", az="Arizona", tx="Texas", wa="Washington", wy="Wyoming",
             co="Colorado", ct="Connecticut", ga="Georgia", ia="Iowa", ks="Kansas", ky="Kentucky",
             ma="Massachusetts", md="Maryland", mi="Michigan", mn="Minnesota", nc="North Carolina", ne="Nebraska",
             nm="New Mexico", ny="New York", oh="Ohio", wi="Wisconsin")
# Names misspelled or left out in Wikipedia's tables, as MultiState's have them (every state compared, 2026-12-11).
FIX = {"Goose Gessaman": "Dennis Geesaman", "Angelita Meija": "Angelita Mejia", "Ukeme Awakessian Jetter": "Ukeme Awakessien Jeter"}
# Winners who died before taking office: never a "Sen.-elect" (New York's Andrea Stewart-Cousins, November 27, 2026).
GONE = {("ny", "S", "Andrea Stewart-Cousins")}
# (Massachusetts's 2nd Plymouth: Sarah Hewins (D) over Rep. John Gaskey by 57 votes after the recount, WBUR 2026-12-04;
# sworn in January 6 barring a court challenge.)
ADD = {"tx": [["H", "61", "Keresa Richardson", "R"]], "ma": [["H", "2nd Plymouth", "Sarah Hewins", "D"]]}
# (Not up in 2026, so there's no page.)
NOT_UP = {("ks", "S"), ("nm", "S")}
LOWER = {"md": ["House of Delegates"], "wi": ["State Assembly"], "ny": ["State Assembly"]}

P = {'dem': 'D', 'democratic': 'D', 'democrat': 'D', 'dfl': 'D', 'rep': 'R', 'republican': 'R', 'ind': 'I',
     'independent': 'I', 'prog': 'P', 'progressive': 'P', 'p/d': 'P', 'd/p': 'D', 'libertarian': 'L', 'npa': 'I',
     'undeclared': 'I', 'nonpartisan': 'N', 'non': 'I', 'gop': 'R'}


def clean(s):
    s = re.sub(r" data-mw='[^']*'| data-mw=\"[^\"]*\"", '', s)
    return re.sub(r'<(sup|style)\b.*?</\1>', '', s, flags=re.S)


def cl(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def party(t):
    t = t.lower().strip(' .()')
    if t not in P:
        t = re.split(r'[ /.]', t)[0]
    return P.get(t)


def grid(t):
    """Rows of raw cells, with rowspan and colspan spread."""
    out, span = [], {}
    for r in re.findall(r'<tr.*?</tr>', t, re.S):
        row, c = [], 0
        it = iter(re.findall(r'<(?:th|td)\b([^>]*)>(.*?)</(?:th|td)>', r, re.S))
        while True:
            if c in span and span[c][0] > 0:
                row.append(span[c][1])
                span[c][0] -= 1
                c += 1
                continue
            x = next(it, None)
            if x is None:
                if any(k >= c and v[0] > 0 for k, v in span.items()):
                    row.append('')
                    c += 1
                    continue
                break
            rs = int((re.search(r'rowspan="?(\d+)', x[0]) or [0, 1])[1])
            cs = int((re.search(r'colspan="?(\d+)', x[0]) or [0, 1])[1])
            for _ in range(cs):
                row.append(x[1])
                if rs > 1:
                    span[c] = [rs - 1, x[1]]
                c += 1
        out.append(row)
    return out


def winners(s):
    best, allrows = [], []
    for t in re.findall(r'<table[^>]*class="[^"]*wikitable.*?</table>', s, re.S):
        g = grid(t)
        if len(g) < 4:
            continue
        width = max(len(x) for x in g[:2])
        hd = [' / '.join(dict.fromkeys(cl(g[i][j]) for i in range(2) if j < len(g[i]))).lower() for j in range(width)]
        e = next((j for j, h in enumerate(hd) if h.startswith('elected') or '/ elected' in h or h.startswith('winner')), None)
        rows = []
        # (Minnesota's Senate: a row a candidate, with votes and the winner's party.)
        if hd[-1].startswith('winner party'):
            for r in g[2:]:
                x = [cl(c) for c in r]
                if len(x) >= 9 and re.fullmatch(r'\d+', x[0]) and x[0] not in {y[0] for y in rows} and party(x[5]) == party(x[-1]):
                    rows.append((x[0], x[4], party(x[5])))
            return rows
        for r in g[1:]:
            txt = [cl(x) for x in r]
            if len(txt) < 3 or not txt[0]:
                continue
            if txt[0].lower().startswith(('district', 'total', 'location', 'member', 'dist', 'name', 'state house', 'senate district')) and not re.search(r'\d', txt[0]):
                continue
            got = False
            for x in r:
                if 'Green_check' in x or 'Yes_check' in x:
                    for li in re.split(r'<li|<br|<p', x):
                        if 'check' in li:
                            line = cl(re.sub(r'^[^>]*>', '', li)).replace('▌', '').strip()
                            line = re.sub(r'^Y ', '', line)
                            m = re.search(r'([^()]*?)\s*\(([^)]*)\)', line)
                            if m:
                                rows.append((txt[0], m[1].strip(), party(m[2])))
                                got = True
            if not got and e is not None and e < len(txt):
                pt = next((party(x) for x in txt[e + 1:] if party(x)), None)
                nm = re.sub(r'[†‡*]|\(.*?\)', '', txt[e]).strip()
                d = txt[0]
                if re.fullmatch(r'\d+', d) and re.fullmatch(r'[A-D]', txt[1]):
                    d += txt[1]
                if nm and pt:
                    rows.append((d, nm, pt))
        rows = list(dict.fromkeys(rows))
        allrows.append(rows)
        if len(rows) > len(best):
            best = rows
    # A table in parts (New York's Assembly): parts of the same kind, with districts not yet there.
    have = {x[0] for x in best}
    for rows in allrows:
        if rows is not best and len(rows) >= 20 and not ({x[0] for x in rows} & have):
            best = best + rows
            have |= {x[0] for x in rows}
    return best


def page(titles, folder):
    for t in titles:
        f = os.path.join(folder, re.sub(r"\W+", "_", t) + ".html")
        if os.path.exists(f):
            return open(f, encoding="utf-8").read()
        time.sleep(1.2)
        try:
            req = urllib.request.Request("https://en.wikipedia.org/wiki/" + urllib.parse.quote(t.replace(" ", "_")), headers={"User-Agent": "statebilltracker.org"})
            s = urllib.request.urlopen(req, timeout=60).read().decode("utf-8")
        except OSError:
            continue
        open(f, "w", encoding="utf-8").write(s)
        return s
    return ""


def get_json(url):
    time.sleep(1.2)
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "statebilltracker.org"}), timeout=60))


def south_dakota():
    year = next(s for s in get_json("https://sdlegislature.gov/api/Sessions") if s["Year"] == "2027" and not s.get("SpecialSession"))
    ms = get_json(f"https://sdlegislature.gov/api/SessionMembers/Session/{year['SessionId']}")
    return [[m["MemberType"], m["District"], f"{m['FirstName']} {m['LastName']}", m["Politics"]] for m in ms if not m.get("InactiveDate")]


def vermont():
    """Each district's winners: the most votes over its towns, as many as it elects (`vf`). A candidate on two parties'
    lines is the first one's."""
    base = "https://static.electionresults.vermont.gov/"
    e = next(x for x in get_json(base + "elections/elections.json") if x["electionName"] == "2026 GENERAL ELECTION")
    d = get_json(f"{base}elections/{e['electionGuid']}.json")
    def cased(s):
        s = re.sub(r"[A-Za-z\u00c0-\u00ff]+", lambda m: m[0].capitalize(), s)
        s = re.sub(r"\bMc([a-z])", lambda m: "Mc" + m[1].upper(), s)
        return re.sub(r"(?<=['\u2019])S\b", "s", s)
    rows = []
    for h, k in (("S", "senate"), ("H", "house")):
        p = d[k]["path"].replace("\\", "/")
        for part in get_json(base + p + ("" if p.endswith(".json") else ".json"))["d"]:
            for o in part["o"]:
                votes, party_of, names = Counter(), {}, {}
                for town in o["cs"]:
                    for c in town["rc"]:
                        if not c["isWriteIn"]:
                            votes[c["cid"]] += c["vc"]
                            names[c["cid"]], party_of[c["cid"]] = c["cn"], c["pn"]
                for cid, _ in votes.most_common(o["vf"]):
                    rows.append([h, cased(o["dn"].strip("_ ")).replace(" ", "-") if h == "H" else cased(o["dn"].strip("_ ")).replace("-", " "), cased(names[cid]), party(party_of[cid]) or party_of[cid]])
    return rows


def multistate(slug):
    """A row a race: its district ("HD-104"), then the winner ("Mary Catherine Roberson (D)")."""
    time.sleep(1.2)
    s = urllib.request.urlopen(urllib.request.Request(f"https://www.multistate.us/elections/results/{slug}-2026", headers={"User-Agent": "statebilltracker.org", "Accept-Encoding": "gzip"}), timeout=60).read()
    # (It answers compressed whatever is asked for.)
    s = (gzip.decompress(s) if s[:2] == b"\x1f\x8b" else s).decode("utf-8")
    rows = {}
    for r in re.findall(r"<tr.*?</tr>", s, re.S):
        x = [cl(c) for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)]
        m = re.fullmatch(r"(?:\w+ )?([HS])D-(\d+)", x[0]) if x else None
        w = re.match(r"(?:(?:Rep|Sen)\. )?(.+?) \((\w+)\)", x[1]) if m else None
        if w:
            rows[(m[1], m[2])] = [m[1], m[2], w[1].strip(), "I" if w[2] == "Unaffiliated" else w[2]]
    return list(rows.values())


# Where a state's members come from when it isn't Wikipedia, as its page says.
SOURCE = {"sd": ["the South Dakota Legislature", "https://sdlegislature.gov/Legislators"],
          "vt": ["the Vermont Secretary of State", "https://electionresults.vermont.gov/"],
          "il": ["MultiState", "https://www.multistate.us/elections/results/illinois-2026"],
          "ut": ["MultiState", "https://www.multistate.us/elections/results/utah-2026"],
          "ri": ["MultiState", "https://www.multistate.us/elections/results/rhode-island-2026"]}

# The Council of 2027: the winners of November 2026 (Wikipedia's page on the election) and the members whose seats
# weren't up. Ward 4 is vacant from January 2, when Janeese Lewis George becomes Mayor (special election April 6, 2027).
DC = [["B", "Chairman", "Phil Mendelson", "D"], ["B", "At large", "Christina Henderson", "I"], ["B", "At large", "Jamal Holtz", "D"],
      ["B", "At large", "Oye Owolewa", "D"], ["B", "At large", "Elissa Silverman", "I"], ["B", "Ward 1", "Aparna Raj", "D"],
      ["B", "Ward 2", "Brooke Pinto", "D"], ["B", "Ward 3", "Matthew Frumin", "D"], ["B", "Ward 5", "Zachary Parker", "D"],
      ["B", "Ward 6", "Charles Allen", "D"], ["B", "Ward 7", "Wendell Felder", "D"], ["B", "Ward 8", "Trayon White, Sr.", "D"]]


if __name__ == "__main__":
    folder = sys.argv[1]
    os.makedirs(folder, exist_ok=True)
    e26 = json.load(open(os.path.join(HERE, "..", "states", "elected_2026.json"), encoding="utf-8"))["states"]
    out = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    for st, n in NAMES.items():
        got = []
        for c, want in e26[st]["chambers"].items():
            if (st, c) in NOT_UP:
                continue
            titles = ([f"2026 {n} Legislature election"] if st == "ne" else [f"2026 {n} Senate election", f"2026 {n} State Senate election"] if c == "S"
                      else [f"2026 {n} {h} election" for h in LOWER.get(st, ["House of Representatives"])])
            w = winners(clean(page(titles, folder)))
            # (Undecided: Texas's House District 93, whose winner was ruled ineligible; elected_2026.json.)
            w = [x for x in w if (st, c, re.sub(r"\D", "", x[0])) != ("tx", "H", "93")]
            have = Counter(x[2] for x in w)
            total = sum(want.get(p, 0) for p in "DRIPG")
            # A chamber wholly up matches its totals (a seat or two short where one isn't called); one partly up has no more.
            ok = bool(w) and all(have[p] <= want.get(p, 0) for p in have if total) and (not total or len(w) >= total - 2 or len(w) <= total * 0.8)
            print(st, c, len(w), dict(have), "ok" if ok else f"LEFT OUT: {total} wanted")
            if ok:
                got += [[c, re.sub(r" \(special\)$| sp\.?$", "", d), nm, p] for d, nm, p in w]
        if got:
            out[st] = {"as_of": date.today().isoformat(), "members": [[h, d, FIX.get(nm, nm), p] for h, d, nm, p in got if (st, h, nm) not in GONE] + ADD.get(st, [])}
    for st, rows in (("sd", south_dakota()), ("vt", vermont()), ("dc", DC), ("il", multistate("illinois")), ("ri", multistate("rhode-island")),
                     ("ut", multistate("utah"))):
        print(st, {c: dict(Counter(r[3] for r in rows if r[0] == c)) for c in e26[st]["chambers"]}, "wanted",
              {c: {p: w[p] for p in "DRIP" if p in w} for c, w in e26[st]["chambers"].items()})
        if all(any(r[0] == c for r in rows) for c in e26[st]["chambers"]):  # (an empty list would show today's members as 2027's)
            out[st] = {"as_of": date.today().isoformat(), "members": rows, **({"source": SOURCE[st]} if st in SOURCE else {})}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(json.dumps(k) + ": " + json.dumps({a: b for a, b in v.items() if a != "members"}, ensure_ascii=False)[:-1] + ', "members": [\n'
                + ",\n".join("  " + json.dumps(m, ensure_ascii=False) for m in v["members"]) + "\n]}" for k, v in sorted(out.items())) + "}\n")

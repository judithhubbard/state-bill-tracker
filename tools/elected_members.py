"""Who was elected to each legislature on November 3, 2026, for the light 2027 pages of states whose own lists don't hold
the members-elect yet (2026-12-11, the owner; next_session.py's member_lists()): read by hand from Wikipedia's page on
each chamber's election (its "summary by district" table), one request every 1.2 seconds, and checked against
states/elected_2026.json's party totals; a chamber whose count doesn't match is left out. A chamber only partly up for
election lists the winners; the page adds the senators who weren't up. Congress is states/us/elected.py's.

Usage: python3 tools/elected_members.py CACHE_DIR   (pages are kept in CACHE_DIR; a page there isn't read again)
"""
import html, json, os, re, sys, time, urllib.parse, urllib.request
from collections import Counter
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "states", "elected_members_2026.json")
NAMES = dict(ak="Alaska", co="Colorado", ct="Connecticut", ga="Georgia", ia="Iowa", ks="Kansas", ky="Kentucky",
             ma="Massachusetts", md="Maryland", mi="Michigan", mn="Minnesota", nc="North Carolina", ne="Nebraska",
             nm="New Mexico", ny="New York", oh="Ohio", wi="Wisconsin")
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
            have = Counter(x[2] for x in w)
            total = sum(want.get(p, 0) for p in "DRIPG")
            # A chamber wholly up matches its totals (a seat or two short where one isn't called); one partly up has no more.
            ok = bool(w) and all(have[p] <= want.get(p, 0) for p in have if total) and (not total or len(w) >= total - 2 or len(w) <= total * 0.8)
            print(st, c, len(w), dict(have), "ok" if ok else f"LEFT OUT: {total} wanted")
            if ok:
                got += [[c, re.sub(r" \(special\)$", "", d), nm, p] for d, nm, p in w]
        if got:
            out[st] = {"as_of": date.today().isoformat(), "members": got}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(json.dumps(k) + ": " + json.dumps({a: b for a, b in v.items() if a != "members"}, ensure_ascii=False)[:-1] + ', "members": [\n'
                + ",\n".join("  " + json.dumps(m, ensure_ascii=False) for m in v["members"]) + "\n]}" for k, v in sorted(out.items())) + "}\n")

"""Who will be in the next Congress, for its light page while it has no bills (/us/2027; 2026-12-11, the owner): read by
hand from Wikipedia's "120th United States Congress" into states/elected_members_2026.json, which next_session.py reads.
The House Clerk's and unitedstates' lists don't hold the members-elect until they're sworn in. Stops being used once the
session has bills (its ordinary page has its own members). One request a run.

Usage: python3 states/us/elected.py
"""
import html, json, os, re, sys, urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from states.us import profile as P

URL = "https://en.wikipedia.org/wiki/120th_United_States_Congress"
OUT = os.path.join(HERE, "..", "elected_members_2026.json")


def clean(s):
    s = re.sub(r"<sup.*?</sup>", "", s, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", s)).replace("\xa0", " ").strip()


def read(page):
    """[[house, state, district (0 at large; a senator's class), name, party letter, "outgoing" or ""], ...]"""
    cut = [page.find(f'id="{x}"') for x in ("Senate", "Representatives", "Changes_in_membership")]
    assert -1 not in cut and cut == sorted(cut), "the page's headings have changed"
    rows = []
    for house, seg in (("S", page[cut[0]:cut[1]]), ("H", page[cut[1]:cut[2]])):
        for part in re.split(r"<h4", seg)[1:]:
            state = re.sub(r" 2$", "", re.match(r'[^>]*id="([^"]*)"', part)[1].replace("_", " "))
            for dd in re.findall(r"<dd>(.*?)</dd>", part, re.S):
                m = re.match(r"▌*\s*(\d+|At-large)\.?\s+(.*?)\s*\((\w+)\)(.*)$", clean(dd))
                if m and state in NAMES:
                    rows.append([house, state, int(m[1]) if m[1].isdigit() else 0, m[2], "D" if m[3] == "DFL" else m[3],
                                 "outgoing" if "outgoing" in m[4] else ""])
    return rows


NAMES = {name for name, _ in P.STATES.values()}
if __name__ == "__main__":
    rows = read(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "statebilltracker.org"}), timeout=60).read().decode("utf-8"))
    from collections import Counter
    counts = Counter((r[0], r[4]) for r in rows)
    print(dict(counts))
    e = json.load(open(os.path.join(HERE, "..", "elected_2026.json"), encoding="utf-8"))["states"]["us"]["chambers"]
    for h in "SH":
        for p in "DRI":
            if counts[(h, p)] != e[h].get(p, 0):
                print(f"LOOK: {h} {p}: {counts[(h, p)]} here, {e[h].get(p, 0)} in elected_2026.json")
    if len([r for r in rows if r[0] == "S"]) != 100 or len(rows) < 530:
        sys.exit("too few members read; nothing written")
    out = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}
    out["us"] = {"as_of": date.today().isoformat(), "members": rows}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("{" + ",\n".join(json.dumps(k) + ": " + json.dumps({a: b for a, b in v.items() if a != "members"}, ensure_ascii=False)[:-1] + ', "members": [\n'
                + ",\n".join("  " + json.dumps(m, ensure_ascii=False) for m in v["members"]) + "\n]}" for k, v in sorted(out.items())) + "}\n")

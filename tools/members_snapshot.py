#!/usr/bin/env python3
"""states/members_2026.json: every legislator with a page on the site before the 2026 election's winners take office
({state: {slug: [seat id, name, party, where]}}), so a member's page keeps its address after they leave (build_data.py's
kept_pages()). Read from each state's own data/people.json. Run once, in December 2026; the next is December 2028.

Usage: tools/members_snapshot.py SITE_FOLDER   (a built site, or a folder holding <st>/data/people.json)"""
import html, json, os, re, sys
from urllib.parse import unquote

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "states", "members_2026.json")
PARTY = r"Democratic|Republican|Independent|Progressive|Nonpartisan"


def split(line):
    """"Republican · Senate District 6" -> its party and seat."""
    a, _, b = html.unescape(line).partition(" · ")
    return (a, b) if b else ("", a) if not re.fullmatch(PARTY, a) else (a, "")


# Members who died in office this fall, off the lists already: their page says so.
EXTRA = {"ny": {"stewart-cousins": ["S:35", "Andrea Stewart-Cousins", "Democratic", "Senate District 35", "Died November 27, 2026."]}}

out = {}
root = sys.argv[1]
for st in sorted(os.listdir(root)):
    path = os.path.join(root, st, "data", "people.json")
    if len(st) not in (2, 3) or not os.path.exists(path):
        continue
    d, rows = json.load(open(path, encoding="utf-8")), {}
    for slug, e in d["m"].items():
        v = e["v"] if isinstance(e, dict) else e
        id_ = next((x for x in v if re.fullmatch(r"[A-Z]:\d+\w*", x)), None)
        m = next((m for x in v if (m := re.match(r"<h1>\S+ (.*?)</h1><p>(.*?)</p>", x))), None)
        if id_ and m:
            rows[slug] = [id_, html.unescape(m[1]), *split(m[2])]
        else:
            print("not read:", st, slug)
    # (Members whose successors are already in office: "No longer in office".)
    for slug, page in d["x"].items():
        m = re.search(r"<h1>\S+ (.*?)</h1>\n<p class=\"muted\">(.*?)</p>\n<p>No longer in office", page)
        w = re.search(r"\?who=([^&\"]+)&amp;h=([A-Z])&amp;d=(\d+)", page)
        if m and w:
            rows[slug] = [f"{w[2]}:{w[3]}", unquote(w[1]), *split(m[2])]
    out[st] = {**EXTRA.get(st, {}), **rows}
with open(OUT, "w", encoding="utf-8") as f:
    f.write("{" + ",\n".join(json.dumps(st) + ": {\n" + ",\n".join(" " + json.dumps(s) + ": " + json.dumps(r, ensure_ascii=False) for s, r in sorted(rows.items())) + "}" for st, rows in out.items()) + "}\n")
print(len(out), "states,", sum(len(r) for r in out.values()), "members")

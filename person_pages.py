"""Legislators' pages as one file a state (2026-12-09, for Cloudflare Pages' 20,000 files a deployment: they were about
8,240 files, 45% of the site). build_data.py writes each state's /<st>/<slug>/ pages (a member's page, a shared last
name's "Which Smith?" page, a moved address, a former member's page) into <st>/data/people.json instead of one
index.html each, and the site's Pages Function (lists_pages/bill_worker.js's personPage()) puts each page together at its
address, byte for byte the page the file was. tools/sitemap.py reads the same file (expand()) to list them.

The file: {"t": [chunks], "i": "0123...", "m": {slug: [values] | {"v": [values], "i": "..."}}, "x": {slug: html}}.
A member's page is t[0] + values[i[0]] + t[1] + values[i[1]] + ... + t[n]: the page with four things left out, the
member's name with title ("Rep. Nicholas Bridle", as each place writes it), their id (in the page's preset) and their
slug (in its address), the words about them in the page for search engines (build_data.py's person_words()) and where they represent, in the page's description (2026-12-13). Each member keeps only their distinct values; "i" says which value goes in each gap ("i" on the
member when theirs differs from the state's usual one). "x" holds the pages kept whole (the small ones that aren't a
member's own). build_data.py checks every page put together this way equals the page it rendered, and writes a page it
can't pack as a file, as before."""
import json
import re

# Stand-ins that every escape the page uses leaves as they are (html_escape, site_meta.attr, json.dumps).
STANDIN = {"w": "QZXWHOQZX", "d": "QZXIDQZX", "s": "QZXSLUGQZX", "b": "QZXBODYQZX", "p": "QZXPLACESQZX"}
_SPLIT = re.compile("|".join(STANDIN.values()))


def pack(render, people, extra):
    """render(who, id, slug) -> the member's page. people: {slug: (who, id)}; extra: {slug: html} (pages kept whole).
    Returns (data, left): data for people.json, and {slug: html} for pages that couldn't be packed (written as files)."""
    proto = render(STANDIN["w"], STANDIN["d"], STANDIN["s"])
    chunks = _SPLIT.split(proto)
    left, members, patterns = {}, {}, {}
    for slug, (who, id_) in people.items():
        page = render(who, id_, slug)
        vals = _cut(page, chunks)
        if vals is None:
            left[slug] = page
            continue
        uniq = list(dict.fromkeys(vals))
        if len(uniq) > 10:
            left[slug] = page
            continue
        members[slug] = (uniq, "".join(str(uniq.index(v)) for v in vals))
        patterns[members[slug][1]] = patterns.get(members[slug][1], 0) + 1
    usual = max(patterns, key=patterns.get) if patterns else ""
    data = {"t": chunks, "i": usual,
            "m": {slug: (v if i == usual else {"v": v, "i": i}) for slug, (v, i) in members.items()},
            "x": dict(extra)}
    # (Each page put back together exactly as rendered, or it's written as a file.)
    for slug in list(data["m"]):
        if page_of(data, slug) != render(*people[slug], slug):
            left[slug] = render(*people[slug], slug)
            del data["m"][slug]
    return data, left


def _cut(page, chunks):
    """The values between the template's chunks in a rendered page, or None."""
    if not page.startswith(chunks[0]):
        return None
    pos, vals = len(chunks[0]), []
    for k in range(1, len(chunks)):
        nxt = chunks[k]
        if k == len(chunks) - 1:
            if not nxt or not page.endswith(nxt) or len(page) - len(nxt) < pos:
                return None
            j = len(page) - len(nxt)
        else:
            j = page.find(nxt, pos) if nxt else -1
            if j < 0:
                return None
        vals.append(page[pos:j])
        pos = j + len(nxt)
    return vals if pos == len(page) else None


def page_of(data, slug):
    """The page at /<st>/<slug>/ from people.json's data, or None (as bill_worker.js's personPage())."""
    if slug in data.get("x", {}):
        return data["x"][slug]
    e = data.get("m", {}).get(slug)
    if e is None:
        return None
    vals, pat = (e["v"], e["i"]) if isinstance(e, dict) else (e, data["i"])
    t = data["t"]
    return t[0] + "".join(vals[int(c)] + t[k + 1] for k, c in enumerate(pat))


def expand(path):
    """{slug: html} for every page in a people.json file (empty when there's none)."""
    try:
        data = json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {slug: page_of(data, slug) for slug in sorted({*data.get("m", {}), *data.get("x", {})})}

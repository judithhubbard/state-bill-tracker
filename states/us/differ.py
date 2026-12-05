"""How different the two houses' versions are, for a bill both passed in different versions (2026-12-05, the owner).

A bill with `differ` (convert.py: the second house passed it with its own changes, or the first house changed those
again) is compared as the two houses passed it: the text the waiting house last passed (the first house's engrossed bill,
"Engrossed in House", or its own engrossed amendment) against the other house's engrossed amendment ("Engrossed
Amendment Senate"), from GovInfo (www.govinfo.gov/content/pkg/BILLS-119hr2317eas/xml/...; robots.txt bars only the
site's machinery, as for the committee reports), at the addresses BILLSTATUS's textVersions give.

fetch.py's `texts()` reads each version once (a second apart), only for bills with an engrossed amendment and no
enrolled bill (17 in 2021-26), into data/us/<congress>/differ/<package>.xml.gz. convert.py's record() reads `compare()`
from them on every build, so a change to the rules here needs no download.

What it gives: {"lv": "small" | "substantial" | "rewrote", "add": [names], "drop": [names], "more": [added, dropped]
left unnamed} or None (a text not downloaded yet). An amendment that replaces the whole text ("Strike all after the
enacting clause and insert the following") is compared section by section: sections match by heading or by their words
(4-word runs shared); a title or subtitle none of whose sections match is named whole ("Truckee Meadows public lands
management and conservation"), else each section is ("Federal Land Commission"), except the headings every bill has
("Definitions", "Short title", "Maps and legal descriptions"). The level from the words: "rewrote" when under 40% of
either text's 4-word runs are in the other, "small" when 90% or more of both are and nothing is named, else
"substantial". An amendment of a few lines ("Page 3, line 5, strike ... and insert ...") is "small" when what it inserts
is under a tenth of the bill's words, else "substantial", with nothing named.
"""
import gzip, os, re, xml.etree.ElementTree as ET
from collections import Counter

from states.us import profile as P

HOUSE = {"S": "Senate", "H": "House"}
OTHER = {"S": "H", "H": "S"}
# Headings every bill has: counted in the level, never named on their own.
PLAIN = re.compile(r"^(?:short titles?(?:; table of contents)?|table of contents|definitions?|purposes?|findings|findings and purposes?|sense of "
                   r"(?:congress|the senate|the house)|maps? and legal descriptions?|minor errors|administration|"
                   r"authorization of appropriations|effective date|rule of construction|severability|general provisions|"
                   r"miscellaneous(?: provisions)?|establishment|management|conforming amendments?|technical amendments?|"
                   r"technical and conforming amendments?|report|reports|applicability|savings provision|budgetary effects|"
                   r"withdrawal|disposition of proceeds|correction|corrections|implementation|regulations|"
                   r"use of proceeds|availability of funds|exchanges?|land exchange|land conveyances?(?: and sales)?|"
                   r"land sales(?: and exchanges)?|sales and exchanges|other matters|general|"
                   r"conveyance of land|conveyances?)$", re.I)


def folder(congress):
    return os.path.join(P.DATA, str(congress), "differ")


def package(url):
    m = re.search(r"(BILLS-\d+[a-z]+\d+[a-z]+)", url or "")
    return m.group(1) if m else ""


def versions(b, differ, origin):
    """(the waiting house's text, the other house's amendment): GovInfo XML addresses, or (None, None)."""
    vs = []
    for t in b.findall("textVersions/item"):
        kind, day = t.findtext("type") or "", (t.findtext("date") or "")[:10]
        url = next((u.findtext("url") for u in t.findall("formats/item") if (u.findtext("url") or "").endswith(".xml")), "")
        if url:
            vs.append((day, kind, url))
    vs.sort()
    waiting = OTHER[differ]
    old = [v for v in vs if v[1] == f"Engrossed in {HOUSE[origin]}" and origin == waiting
           or v[1] == f"Engrossed Amendment {HOUSE[waiting]}"]
    new = [v for v in vs if v[1] == f"Engrossed Amendment {HOUSE[differ]}"]
    if not new:
        return None, None
    old = [v for v in old if v[0] <= new[-1][0]]
    if not old:
        return None, None
    return old[-1][2], new[-1][2]


def path_of(congress, url):
    return os.path.join(folder(congress), package(url) + ".xml.gz")


def wanted(b):
    """Whether fetch.py reads this bill's texts: an engrossed amendment, and no enrolled bill (the houses agreed)."""
    kinds = [t.findtext("type") or "" for t in b.findall("textVersions/item")]
    return any(k.startswith("Engrossed Amendment") for k in kinds) and not any(k.startswith("Enrolled") for k in kinds)


# ---- reading a text ---------------------------------------------------------------------------------------------

def _words(e):
    return re.findall(r"[a-z0-9]+", " ".join(e.itertext()).lower())


def _head(e):
    h = e.find("header")
    return re.sub(r"\s+", " ", " ".join(h.itertext())).strip().rstrip(".") if h is not None else ""


def _sections(e, path, out):
    """Each section outside a quoted block (the text a bill puts into a law), with the titles and subtitles above it."""
    for c in e:
        if c.tag in ("quoted-block", "toc"):
            continue
        if c.tag in ("division", "title", "subtitle", "part", "chapter", "subchapter") and c.find("header") is not None:
            _sections(c, path + [(c.tag, _head(c), id(c))], out)
        elif c.tag == "section":
            out.append({"head": _head(c), "path": path, "words": _words(c)})
        else:
            _sections(c, path, out)
    return out


def read(raw):
    """(sections, whole) for a bill or an amendment replacing its whole text; (None, inserted words) for an amendment of
    a few lines."""
    root = ET.fromstring(raw)
    if root.tag != "amendment-doc":
        body = root.find(".//legis-body")
        return (_sections(body, [], []) if body is not None else []), root
    body = root.find(".//engrossed-amendment-body")
    if body is None:
        return None, 0
    ins = [" ".join(x.itertext()) for x in body.iter("amendment-instruction")]
    blocks = list(body.iter("amendment-block"))
    if len(blocks) == 1 and re.search(r"strike (?:out )?all after the enacting clause", " ".join(ins), re.I):
        return _sections(blocks[0], [], []), blocks[0]
    inserted = sum(len(_words(x)) for x in blocks) + sum(len(re.findall(r"[a-z0-9]+", s.lower())) for s in ins)
    return None, inserted


def _runs(words, n=4):
    return {" ".join(words[i:i + n]) for i in range(max(0, len(words) - n + 1))}


def _norm(h):
    return re.sub(r"[^a-z0-9 ]", "", h.lower()).strip()


def _casing(root):
    """Each word's usual spelling in the text's running prose (not its headings), where it's mostly capitalized: the
    Senate writes "Truckee meadows" and the House "INCLINE VILLAGE" in headings, both "Truckee Meadows" in the text."""
    seen = Counter()
    for e in root.iter("text"):
        t = " ".join(e.itertext())
        for m in re.finditer(r"\b([A-Za-z][A-Za-z'-]*)", t):
            before = t[:m.start()].rstrip()
            if not before or before[-1] in ".:;(\"":
                continue
            seen[m.group(1)] += 1
    total, best = Counter(), {}
    for w, n in seen.items():
        total[w.lower()] += n
        if w != w.lower() and w.upper() != w and n > best.get(w.lower(), ("", 0))[1]:
            best[w.lower()] = (w, n)
    # {word: (its usual spelling, the share of times it's capitalized so)}; a word seen only in lower case maps to itself.
    return {k: (best[k][0], best[k][1] / n) if k in best else (k, 0.0) for k, n in total.items()}


SMALL = set("a an and or of the to for in on at by with from as".split())


def plain(h, casing):
    """A heading as a name: "INCLINE VILLAGE FIRE PROTECTION" -> "Incline Village fire protection", "Washington county,
    utah, water infrastructure" -> "Washington County, Utah, water infrastructure" (a heading's own capitals stay)."""
    caps = h.upper() == h
    words = re.split(r"([^A-Za-z'-]+)", h.strip())
    out = []
    for i, w in enumerate(words):
        if not re.match(r"[A-Za-z]", w):
            out.append(w)
            continue
        k = w.lower()
        form, share = casing.get(k, (k, 0.0))
        if caps and len(w) <= 5 and k not in casing and k not in SMALL:
            out.append(w)  # (an initialism: "FAA", "NOAA")
        elif not caps and w != k:
            out.append(w)
        elif k in SMALL:
            out.append(k)
        else:
            # (A heading's word is capitalized where the text mostly does and the word before it is capitalized: "Truckee
            # meadows", "Incline Village"; or where the text always does: "utah". Not "management", capitalized in
            # "Bureau of Land Management", nor "lands" in "public lands".)
            prev = next((x for x in reversed(out) if re.match(r"[A-Za-z]", x)), "")
            out.append(form if (share >= (0.5 if caps else 0.9) and prev[:1].isupper()) or share >= 0.98 else k)
    s = "".join(out)
    return s[:1].upper() + s[1:]


def compare(old_raw, new_raw):
    old, old_root = read(old_raw)
    new, new_root = read(new_raw)
    if old is None:
        return None
    old_n = sum(len(s["words"]) for s in old) or 1
    if new is None:
        # An amendment of a few lines.
        return {"lv": "small" if new_root < 0.1 * old_n else "substantial", "add": [], "drop": [], "more": [0, 0]}
    o_runs, n_runs = [_runs(s["words"]) for s in old], [_runs(s["words"]) for s in new]
    all_o, all_n = set().union(*o_runs) if o_runs else set(), set().union(*n_runs) if n_runs else set()
    keep_old = len(all_o & all_n) / len(all_o) if all_o else 0
    keep_new = len(all_o & all_n) / len(all_n) if all_n else 0

    # Sections matched: 40% or more of a section's own 4-word runs in one section of the other text (runs many sections
    # share, boilerplate like "all right, title, and interest of the United States in and to", count for none), or the
    # same heading in a title or subtitle of the same name (the same provision, revised: Carson City's "street connector
    # conveyance"). None: a section with too few words of its own to say.
    common = Counter(r for runs in o_runs + n_runs for r in runs)
    def alike(x, y, share=0.6):
        x, y = set(_norm(x).split()), set(_norm(y).split())
        return x == y or bool(x and y and len(x & y) / max(len(x), len(y)) >= share)
    def place(s, t):
        # (In a title of the same name; the subtitles may be new: Pershing County's "Sale or exchange of eligible land",
        # renamed "Exchange of eligible land" outside the House's "Land sales and exchanges".)
        return (not s["path"] and not t["path"]) or bool(s["path"] and t["path"] and alike(s["path"][0][1], t["path"][0][1]))
    def match(a_secs, a_runs, b_secs, b_runs):
        found = []
        for i, s in enumerate(a_secs):
            if any(alike(s["head"], t["head"], 0.65) and place(s, t) for t in b_secs):
                found.append(True)
                continue
            r = {x for x in a_runs[i] if common[x] <= 4}
            if len(r) < 10:
                found.append(None)
                continue
            found.append(max((len(r & b_runs[j]) / len(r) for j in range(len(b_secs))), default=0) >= 0.4)
        return found
    old_kept = match(old, o_runs, new, n_runs)
    new_kept = match(new, n_runs, old, o_runs)
    casing = {**_casing(old_root), **_casing(new_root)}

    def names(secs, kept):
        """Parts none of whose sections are kept, whole (the highest such title or subtitle), else each section; the
        biggest first."""
        groups = {}
        for s, k in zip(secs, kept):
            for p in s["path"]:
                groups.setdefault(p[2], []).append(k)
        out, at = [], {}
        for s, k in zip(secs, kept):
            if k is not False:
                continue
            # (Not a part with a heading every bill has: "Miscellaneous provisions", "Land sales and exchanges".)
            whole = next((p for p in s["path"] if not any(groups[p[2]]) and not PLAIN.match(p[1])), None)
            if whole:
                if whole[2] not in at:
                    at[whole[2]] = len(out)
                    out.append([plain(whole[1], casing), 0])
                out[at[whole[2]]][1] += len(s["words"])
                continue
            if PLAIN.match(s["head"]) or not s["head"]:
                continue
            out.append([plain(s["head"], casing), len(s["words"])])
        # (Short sections, a paragraph or two, aren't worth a name.)
        return [n for n, w in sorted(out, key=lambda x: -x[1]) if w >= 100]
    add, drop = names(new, new_kept), names(old, old_kept)
    if keep_old < 0.4:
        lv = "rewrote"
    elif keep_old >= 0.85 and keep_new >= 0.85 and not add and not drop:
        lv = "small"
    else:
        lv = "substantial"
    cut = 8
    return {"lv": lv, "add": add[:cut], "drop": drop[:cut], "more": [max(0, len(add) - cut), max(0, len(drop) - cut)],
            "keep": [round(keep_old, 2), round(keep_new, 2)]}


_DONE = {}


def of_bill(congress, b, differ, origin):
    """compare() for the bill's two versions, from the saved texts; None when either isn't saved."""
    old, new = versions(b, differ, origin)
    if not old:
        return None
    key = (package(old), package(new))
    if key in _DONE:
        return _DONE[key]
    po, pn = path_of(congress, old), path_of(congress, new)
    if not (os.path.exists(po) and os.path.exists(pn)):
        return None
    try:
        out = compare(gzip.open(po).read(), gzip.open(pn).read())
    except (ET.ParseError, OSError, EOFError):
        out = None
    _DONE[key] = out
    return out

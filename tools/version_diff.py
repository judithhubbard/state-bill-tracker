#!/usr/bin/env python3
"""PROTOTYPE (2026-12-02, notes/version-diffs.md; not used by the build): what changed between two prints of a New
York bill (S1234 -> S1234A), from the Senate API's text in its TEMPLATE format.

  /api/3/bills/<session>/<print>?fullTextFormat=TEMPLATE  -> every print's fullTextTemplate in one answer:
  the printed lines with their line numbers, <span class="ol-changed ol-added"> for new law (underlined in print) and
  [<span class="ol-changed ol-removed">...</span>] for old law the bill deletes.

read() keeps the title ("AN ACT ...") and the numbered body lines (the header's procedural history, page heads, line
numbers and the EXPLANATION footer left out), joins words split at line ends, and marks each word "" (text), "+" (new
law) or "-" (old law to delete). The bill-vs-existing-law marks are kept with the words, so a version that now deletes
a word of current law shows as a change, and are shown as [brackets]; they're never mistaken for the version's changes.

diff() matches the bill's sections between prints by their words (so an added or moved section doesn't make every later
one look changed), compares each matched pair word by word (difflib, case ignored), joins changes fewer than 6 equal
words apart, keeps 12 words of context, caps a run at 160 words, labels each change with the law section it falls in
("§ 239-o. Self-certification ..."), and notes a new title, a new effective date, sections added, taken out or
reordered. Its compact record is what a diff piece would carry (see diff()'s keys below).

Usage: python3 tools/version_diff.py <api answer.json> ...   (answers saved from the API with fullTextFormat=TEMPLATE)
"""
import difflib, gzip, html, json, re, sys

LINE_NO = re.compile(r"^\s{0,6}(\d{1,3})\s(.*)$")
SPAN = re.compile(r'<span class="([^"]*)">(.*?)</span>|([^<]+)|<[^>]+>', re.S)
WORD = re.compile(r"\S+")


def strip_marks(t):
    return html.unescape(re.sub(r"<[^>]+>", "", t))


def read(template):
    lines = template.replace("\r", "").split("\n")
    title, body, in_title = [], [], False
    for ln in lines:
        plain = strip_marks(ln)
        m = LINE_NO.match(ln)
        if m and not in_title:
            body.append(m.group(2))
            continue
        if re.match(r"AN\s+ACT\b", plain.strip()):
            in_title = True
        if in_title:
            if not plain.strip():
                in_title = False
            else:
                title.append(plain.strip())
                continue
    # the enacting clause comes before line 1 (unnumbered): not in body
    # join words split across lines ("relation-" + "ship"); keep the hyphen when the joined form never occurs
    text = "\n".join(body)
    toks = []
    for m in SPAN.finditer(text):
        cls, inner, raw = m.group(1), m.group(2), m.group(3)
        if raw is not None:
            mark, s = "", raw
        elif cls is not None:
            mark = "+" if "ol-added" in cls else "-" if "ol-removed" in cls else ""
            s = re.sub(r"<[^>]+>", "", inner)
        else:
            continue
        s = html.unescape(s)
        for w in re.finditer(r"\S+|\n", s):
            toks.append([w.group(0), mark])
    # brackets: "[" before a removed span and "]" after it belong to the mark, not words
    words = []
    for w, mark in toks:
        if w == "\n":
            words.append(["\n", ""])
            continue
        w2 = w.strip("[]") if mark == "" and (w.startswith("[") or w.endswith("]")) else w
        if w2 == "":
            continue
        words.append([w2, mark])
    # line-end hyphens
    out, i = [], 0
    flat = " ".join(w for w, _ in words if w != "\n").lower()
    while i < len(words):
        w, mark = words[i]
        if w == "\n":
            i += 1
            continue
        if w.endswith("-") and len(w) > 1 and i + 2 < len(words) and words[i + 1][0] == "\n" and words[i + 2][0] != "\n":
            nxt, nmark = words[i + 2]
            if nxt[:1].isalpha() and w[-2:-1].isalpha():
                joined_h = (w + nxt).lower()
                keep = joined_h in flat.replace(w.lower() + " " + nxt.lower(), "") or re.search(
                    r"(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|non|self|anti)-$", w.lower()) \
                    or w[0].isupper() and nxt[0].isupper()
                out.append([w + nxt if keep else w[:-1] + nxt, mark or nmark])
                i += 3
                continue
        out.append([w, mark])
        i += 1
    # bill sections: "Section 1." then "§ 2.", "§ 3." ... in order (law sections inside quotes are other numbers)
    secs, cur = [], 0
    for k, (w, mark) in enumerate(out):
        if w == "Section" and k + 1 < len(out) and out[k + 1][0] == "1." and cur == 0:
            secs.append((k, 1)); cur = 1
        elif w == "§" and k + 1 < len(out) and out[k + 1][0] == f"{cur + 1}." and cur > 0:
            prev = out[k - 1][0] if k else ""
            if prev.endswith(".") or prev.endswith(":") or k == 0 or prev.endswith(";"):
                secs.append((k, cur + 1)); cur += 1
    return {"title": " ".join(" ".join(title).split()), "tokens": [tuple(t) for t in out], "sections": secs}


def eff(doc):
    s = " ".join(w for w, _ in doc["tokens"])
    m = list(re.finditer(r"This act shall take effect (.+?)(?:\.|;)(?:\s|$)", s))
    return m[-1].group(1) if m else None


def sec_of(doc, i):
    n = 0
    for k, num in doc["sections"]:
        if k <= i:
            n = num
    return n


def key(doc):
    """Tokens for comparing: bill section numbers left out (a section added renumbers the rest)."""
    sec_num = {k + 1 for k, _ in doc["sections"]}
    return [("#" if k in sec_num else w.lower(), m) for k, (w, m) in enumerate(doc["tokens"])]


def show(toks):
    """Words as printed, old law to be deleted in [brackets]."""
    out, inb = [], False
    for w, m in toks:
        if m == "-" and not inb:
            w = "[" + w; inb = True
        elif m != "-" and inb:
            out[-1] += "]"; inb = False
        out.append(w)
    if inb and out:
        out[-1] += "]"
    return " ".join(out)



CTX, JOIN, CAP = 12, 6, 160
REWRITE = 0.5   # more than half the words changed: "Largely rewritten"   # words of context, equal words that still join two changes, words shown per run


def split_secs(doc):
    toks, starts = doc["tokens"], [k for k, _ in doc["sections"]]
    if not starts:
        return [(1, toks)]
    out = []
    for i, k in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(toks)
        out.append((doc["sections"][i][1], toks[k:end]))
    return out


def body_key(toks):
    """Words for comparing: the section's own number ("Section 1." / "§ 2.") dropped, case ignored."""
    return [(w.lower(), m) for w, m in toks[2:]]


def cap(toks, n=CAP):
    if len(toks) <= n:
        return show(toks)
    return show(toks[:n]) + f" … ({len(toks) - n} more words)"


def head(toks, n=45):
    """The section's opening up to "to read as follows" or the first sentence's end (numbers like 230.45 aren't ends)."""
    out = []
    for w, _ in toks[2:2 + n]:
        out.append(w)
        if w.endswith(":") or (w.endswith(".") and not re.match(r"^[\d.-]+\.$", w) and len(out) > 3):
            return " ".join(out).rstrip(":.")
    return " ".join(out) + " …"


LAW_SEC = re.compile(r"^\d+[-\w.]*\.$")


def where(B, j):
    """The law section a change falls in: the last "§ 239-n. Establishment of ... registry." before word j."""
    for k in range(min(j, len(B)) - 1, 0, -1):
        if B[k - 1][0] == "§" and LAW_SEC.match(B[k][0]):
            words = []
            for w, _ in B[k + 1:k + 16]:
                words.append(w)
                if w.endswith("."):
                    break
            return "§ " + B[k][0] + " " + " ".join(words)
    return None


def word_diff(ta, tb):
    ka, kb = body_key(ta), body_key(tb)
    A, B = ta[2:], tb[2:]
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    hunks = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if hunks and j1 - hunks[-1][3] < JOIN and i1 - hunks[-1][1] < JOIN:
            hunks[-1][1], hunks[-1][3] = i2, j2
        else:
            hunks.append([i1, i2, j1, j2])
    # parts: context, [removed, added], context ...  (context between near hunks is kept whole)
    parts, last_j, nrem, nadd, lab = [], 0, 0, 0, None
    for n, (i1, i2, j1, j2) in enumerate(hunks):
        gap = B[last_j:j1]
        w = where(B, j1)
        if w and w != lab and n:
            # a new law section: close the last context and start a new labelled run
            parts.append(show(gap[:CTX]) + (" …" if len(gap) > CTX else ""))
            parts.append({"w": w})
            gap = gap[-CTX:] if len(gap) > CTX else []
            parts.append(("… " if len(gap) >= CTX else "") + show(gap))
            lab = w
            rem, add = A[i1:i2], B[j1:j2]
            nrem += len(rem); nadd += len(add)
            parts.append([cap(rem), cap(add)])
            last_j = j2
            continue
        if n == 0 and w:
            parts.append({"w": w})
            lab = w
        if n == 0:
            parts.append(("… " if j1 > CTX else "") + show(gap[-CTX:]))
        elif len(gap) <= 2 * CTX + 4:
            parts.append(show(gap))
        else:
            parts.append(show(gap[:CTX]) + " … " + show(gap[-CTX:]))
        rem, add = A[i1:i2], B[j1:j2]
        nrem += len(rem); nadd += len(add)
        parts.append([cap(rem), cap(add)])
        last_j = j2
    tail = B[last_j:]
    parts.append(show(tail[:CTX]) + (" …" if len(tail) > CTX else ""))
    return parts, nrem, nadd


def diff(a, b):
    sa, sb = split_secs(a), split_secs(b)
    ka = [body_key(t) for _, t in sa]
    kb = [body_key(t) for _, t in sb]
    # match sections: best ratio first, one to one, 0.5 or better
    pairs = []
    for j, y in enumerate(kb):
        for i, x in enumerate(ka):
            sm = difflib.SequenceMatcher(None, x, y, autojunk=False)
            if sm.real_quick_ratio() < 0.5 or sm.quick_ratio() < 0.5:
                continue
            r = sm.ratio()
            if r >= 0.5:
                pairs.append((r, i, j))
    pairs.sort(reverse=True)
    ma, mb = {}, {}
    for r, i, j in pairs:
        if i not in ma and j not in mb:
            ma[i], mb[j] = j, i
    isEff = lambda k: " ".join(w for w, _ in k[:5]) == "this act shall take effect"
    ua = [i for i in range(len(ka)) if i not in ma and isEff(ka[i])]
    ub = [j for j in range(len(kb)) if j not in mb and isEff(kb[j])]
    if ua and ub:
        ma[ua[-1]], mb[ub[-1]] = ub[-1], ua[-1]
    x, nrem, nadd = [], 0, 0
    for j, (num, tb) in enumerate(sb):
        if j in mb:
            i = mb[j]
            if ka[i] == kb[j]:
                continue
            parts, r_, a_ = word_diff(sa[i][1], tb)
            nrem += r_; nadd += a_
            x.append(["c", num, sa[i][0], head(tb), parts])
        else:
            nadd += len(tb) - 2
            x.append(["a", num, None, head(tb), cap(tb[2:])])
    for i, (num, ta) in enumerate(sa):
        if i not in ma:
            nrem += len(ta) - 2
            x.append(["r", None, num, head(ta), cap(ta[2:])])
    order = [mb[j] for j in sorted(mb)]
    out = {"n": [nrem, nadd], "x": x}
    if order != sorted(order):
        out["m"] = 1
    if a["title"].lower().split() != b["title"].lower().split():
        out["t"] = [a["title"], b["title"]]
    ea, eb = eff(a), eff(b)
    if (ea or "").lower().split() != (eb or "").lower().split():
        out["e"] = [ea, eb]
    la, lb = len(a["tokens"]), len(b["tokens"])
    out["r"] = round((nrem + nadd) / max(1, la + lb), 2)   # share of words changed: 1.0 = nothing kept
    if out["r"] > REWRITE:
        out["w"] = 1
    out["s"] = plain(out)
    out["l"] = line(out)
    for e in x:  # each section's subject in words, for the passages' headings
        heads = law_heads(e[4]) if e[0] == "c" else []
        e.append("When it takes effect" if e[3].startswith("This act shall take effect")
                 else ("the part on " + ", ".join(heads[:2])) if heads else what_law(e[3]))
    return out


# ---- Plain words: a short list of what changed, like a person would say it --------------------------------------

ORD = {"thirtieth": 30, "sixtieth": 60, "ninetieth": 90, "one hundred twentieth": 120, "one hundred fiftieth": 150,
       "one hundred eightieth": 180, "two hundred seventieth": 270, "three hundred sixty-fifth": 365,
       "first": 1, "tenth": 10, "twentieth": 20, "forty-fifth": 45}


def eff_plain(s):
    """"on the one hundred eightieth day after it shall have become a law" -> "180 days after it becomes law"."""
    if not s:
        return "no date given"
    s = " ".join(s.split()).rstrip(".")
    s = re.split(r",? (?:and shall apply|provided,? however|and shall expire|; provided)", s)[0]
    if s.lower() == "immediately":
        return "right away"
    m = re.match(r"(?i)on the (.+?) day after it shall have become a law$", s)
    if m and m.group(1).lower() in ORD:
        n = ORD[m.group(1).lower()]
        return f"{n} day{'s' if n != 1 else ''} after it becomes law"
    s = re.sub(r"(?i)^on the first (?:day )?of (\w+) next succeeding the date (?:up)?on which it shall have become a law$",
               r"the \1 1 after it becomes law", s)
    s = re.sub(r"(?i)after it shall have become a law", "after it becomes law", s)
    s = re.sub(r"(?i)^on the (.+?) day after", r"the \1 day after", s)
    return s if len(s) < 90 else s[:85].rsplit(" ", 1)[0] + " …"


def what_law(head):
    """A section's subject from its opening: "Subdivision (w) of section 1-c of the legislative law, as added by ...,
    is amended to read as follows" -> "subdivision (w) of section 1-c of the legislative law"."""
    h = " ".join(head.split()).rstrip(" …")
    h = re.sub(r"^Resolved \(if the (?:Senate|Assembly) concurs?\),? [Tt]hat ", "", h)   # constitutional amendments
    h = re.sub(r" be (amended|repealed|added)\b", r" is \1", h)
    if " is renumbered" in h:
        return "changes " + lower1(cut_as(h.split(" is renumbered")[0]))
    m = re.match(r"(?i)(.+?) (?:is|are) (?:hereby )?amended by adding (.+?)(?: to read as follows.*)?$", h)
    if m:
        return f"adds {m.group(2)} to {lower1(cut_as(m.group(1)))}"
    m = re.match(r"(?i)(.+?) (?:is|are) (?:hereby )?(amended|repealed|added)\b", h)
    if m:
        return {"repealed": "repeals ", "added": "adds "}.get(m.group(2).lower(), "") + lower1(cut_as(m.group(1)))
    words = h.split()
    return "“" + " ".join(words[:9]) + (" …”" if len(words) > 9 else "”")


def cut_as(s):
    return re.split(r",? as (?:added|amended|renumbered|separately amended|relettered)\b", s)[0].rstrip(",")


def lower1(s):
    return s[:1].lower() + s[1:] if s[:2] != s[:2].upper() else s


def law_heads(parts):
    """The law sections a change touches, as their headings: "§ 239-o. Self-certification and turnover certification." """
    out = []
    for p in parts:
        if isinstance(p, dict):
            m = re.match(r"§ (\S+?)\.? (.+?)\.?$", p["w"])
            # a heading: "§ 239-o. Self-certification and turnover certification." (a short line starting with a
            # capital), not the opening words of a paragraph ("§ 21. a. ...", "§ 9. All elections of ...")
            if m and p["w"].endswith(".") and 2 <= len(m.group(2).split()) <= 10 and m.group(2)[:1].isupper() \
                    and not m.group(2).startswith(("Resolved", "All ", "The ", "Notwithstanding", "Any ", "No ")):
                lab = f"{lower1(m.group(2))} (§ {m.group(1)})"
                if lab not in out:
                    out.append(lab)
    return out


def swaps(parts):
    """Small word swaps (each side 5 words or fewer): [(old, new), ...], else None."""
    pairs = [p for p in parts if isinstance(p, list)]
    if not pairs or len(pairs) > 3:
        return None
    if any(len(p[0].split()) > 5 or len(p[1].split()) > 5 or not p[0] or not p[1] for p in pairs):
        return None
    clean = lambda t: t.strip(" .,;:[]\"'“”")
    out = []
    for a, b in pairs:
        if (clean(a), clean(b)) not in out and clean(a).lower() != clean(b).lower():
            out.append((clean(a), clean(b)))
    return out or None


def sec_words(kind, new, old, hd, parts):
    """One line for one section: "Section 3 added: adds a new title 7 to article 5 of the public health law." """
    if hd.startswith("This act shall take effect"):
        return None  # said by the effective-date line
    if kind == "a":
        return f"Section {new} added ({what_law(hd)})."
    if kind == "r":
        return f"Section {old} taken out ({what_law(hd)})."
    lab = f"Section {new} changed" + (f" (was section {old})" if old != new else "")
    heads = law_heads(parts)
    about = ("the part on " + ", ".join(heads[:3]) + (f" and {len(heads) - 3} more" if len(heads) > 3 else "")) \
        if heads else what_law(hd)
    sw = swaps(parts)
    if sw:
        return f"{lab} ({about}): " + "; ".join(f"“{a}” is now “{b}”" for a, b in sw) + "."
    rem = sum(len(p[0].split()) for p in parts if isinstance(p, list))
    add = sum(len(p[1].split()) for p in parts if isinstance(p, list))
    w = lambda n: f"{n} word{'s' if n != 1 else ''}"
    how = ", ".join(x for x in (f"{w(add)} added" if add else "", f"{w(rem)} taken out" if rem else "") if x)
    return f"{lab} ({about}): {how}."


def plain(d):
    out = []
    if d.get("e"):
        out.append(f"Now takes effect {eff_plain(d['e'][1])} (was: {eff_plain(d['e'][0])}).")
    if d.get("t") and d["t"][1]:
        t = re.sub(r"(?i)^AN\s+ACT\s+", "", d["t"][1])
        out.append(f"New title: “{t}”.")
    secs = [sec_words(*x) for x in d["x"]]
    secs = [s for s in secs if s]
    gone = [x for x in d["x"] if x[0] == "r"]
    new = [x for x in d["x"] if x[0] == "a"]
    if d.get("w") and new and gone:  # a rewrite: one line for the sections replaced, not one each
        secs = [s for s in secs if not re.match(r"Section \S+ (?:added|taken out) \(", s)]
        nn, ng = len(new), len(gone)
        secs.insert(0, f"{nn} new section{'s' if nn != 1 else ''} replace{'s' if nn == 1 else ''} "
                       f"{'the original one' if ng == 1 else f'{ng} original ones'}.")
        gone = []
    if len(gone) > 1:  # "2 sections taken out" on one line
        secs = [s for s in secs if not re.match(r"Section \S+ taken out \(", s)]
        secs.append(f"{len(gone)} sections taken out: " + "; ".join(what_law(x[3]) for x in gone[:3]) + ".")
    out += secs
    if d.get("m"):
        out.append("Its sections are in a different order.")
    if not out:
        out.append("Punctuation and spacing only." if d["n"][0] or d["n"][1] else "No words changed.")
    return out


def line(d):
    """One short phrase for an amendment's own fold line: "takes effect in 180 days instead of right away"."""
    if d.get("w"):
        return "largely rewritten"
    bits = []
    if d.get("e"):
        bits.append(f"takes effect {eff_plain(d['e'][1])} instead of {eff_plain(d['e'][0])}")
        bits[-1] = re.sub(r"takes effect (\d+ days?) after it becomes law", r"takes effect in \1", bits[-1])
    for x in d["x"]:
        if x[3].startswith("This act shall take effect"):
            continue
        if x[0] == "a":
            bits.append(f"adds section {x[1]}")
        elif x[0] == "r":
            bits.append(f"takes out section {x[2]}")
        else:
            sw = swaps(x[4])
            heads = law_heads(x[4])
            m = re.search(r"(?i)the [a-z ]+? law\b", x[3])
            bits.append(f"“{sw[0][0]}” is now “{sw[0][1]}”" if sw else f"changes the part on {heads[0]}" if heads
                        else f"changes section {x[1]}" + (f" ({lower1(m.group(0))})" if m else ""))
    if d.get("t") and not bits:
        bits.append("new title")
    if not bits:
        return "punctuation only" if d["n"][0] or d["n"][1] else "no words changed"
    return ", ".join(bits[:2]) + (f" and {len(bits) - 2} more" if len(bits) > 2 else "")


def record(vers):
    """What a bill's diff piece would hold: everything since it was introduced, then each amendment's own changes."""
    keys = sorted(vers)
    steps = []
    for x, y in zip(keys, keys[1:]):
        d = diff(vers[x][1], vers[y][1])
        d.update({"v": y, "d": vers[y][0], "p": x})
        steps.append(d)
    whole = diff(vers[keys[0]][1], vers[keys[-1]][1]) if len(keys) > 1 else None
    if whole:
        whole.update({"v": keys[-1], "d": vers[keys[-1]][0], "p": ""})
        # the version that rewrote it (more than half the words changed in one step)
        big = [s["v"] for s in steps if s.get("w")]
        if big:
            whole["big"] = big[-1]
    return {"all": whole, "steps": steps}


def text(d):
    L = []
    if d.get("w"):
        L.append("Rewritten: most of the text changed.")
    if d.get("t"):
        L.append(f"Title: was \"{d['t'][0]}\"\n       now \"{d['t'][1]}\"")
    if d.get("e"):
        L.append(f"Takes effect: was \"{d['e'][0]}\", now \"{d['e'][1]}\"")
    if d.get("m"):
        L.append("Sections were put in a different order.")
    L.append(f"{d['n'][1]} words added, {d['n'][0]} taken out")
    for kind, new, old, hd, parts in d["x"]:
        if kind == "a":
            L.append(f"  NEW Section {new}: {parts}")
        elif kind == "r":
            L.append(f"  REMOVED (was Section {old}): {parts}")
        else:
            lab = f"Section {new}" + (f" (was {old})" if new != old else "")
            body = "".join(f" {{-{p[0]}-}}{{+{p[1]}+}} " if isinstance(p, list) else f"\n     [in {p['w']}]\n     " if isinstance(p, dict) else p for p in parts)
            L.append(f"  {lab}, {hd}:\n     {body}")
    return "\n".join(L)


def load(path):
    r = json.load(open(path))["result"]
    items = r["amendments"]["items"]
    return r, {v: (a["publishDate"], read(a.get("fullTextTemplate") or ""), len(a.get("fullTextTemplate") or ""))
               for v, a in items.items()}


if __name__ == "__main__":
    tot = []
    for p in sys.argv[1:]:
        r, vers = load(p)
        keys = sorted(vers)
        print("=" * 100)
        print(r["printNo"], "|", r["title"][:110])
        for x, y in zip(keys, keys[1:]):
            d = diff(vers[x][1], vers[y][1])
            d.update({"v": y, "d": vers[y][0], "p": x})
            print(f"--- {r['basePrintNo']}{x or ''} ({vers[x][0]}) -> {r['basePrintNo']}{y} ({vers[y][0]})")
            print(text(d))
            js = json.dumps(d, ensure_ascii=False, separators=(",", ":"))
            full = sum(len(" ".join(w for w, _ in vers[k][1]["tokens"])) for k in (y,))
            g = len(gzip.compress(js.encode(), 9))
            gt = len(gzip.compress(" ".join(w for w, _ in vers[y][1]["tokens"]).encode(), 9))
            tot.append((r["printNo"], y, len(js), g, full, gt))
            print(f"[diff {len(js)} B, gzip {g} B | the print's own words {full} B, gzip {gt} B]")

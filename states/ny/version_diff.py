#!/usr/bin/env python3
"""What changed between two prints of a New York bill (S1234 -> S1234A), from the Senate API's text in its TEMPLATE
format (2026-12-02, notes/version-diffs.md; run by states/ny/version_diffs.py, which keeps the texts and the records).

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
reordered.

The plain list above the passages (items()) says WHAT changed only where a program can say it reliably, never a summary
of its own: the effective date; a number, sum, date or year ("“two hundred percent” is now “three hundred percent”", the
whole number phrase, widen()); a definition added, dropped or changed ("Changes the definition of “crime”"); a clean list
addition or removal ("Now also covers “X”"); a one- or two-word swap of content words ("“Fishkill” is now “Rochester”",
only when it's the section's whole change); cross-references counted, not quoted ("3 cross-references changed").
Anything else is "Section 1 changed (the headings of the law sections it touches, or the law: “the education law”)".
When the current print's sponsor's memo says what the amendment changed (its "DIFFERENCE BETWEEN ORIGINAL AND AMENDED
VERSION" section: memo_change()), those words lead instead ("From the sponsor's memo"), with the effective date line.

Usage: python3 states/ny/version_diff.py <api answer.json> ...   (answers saved from the API with fullTextFormat=TEMPLATE)
"""
import difflib, gzip, html, json, re, sys

LINE_NO = re.compile(r"^\s{0,6}(\d{1,3})\s(.*)$")
SPAN = re.compile(r'<span class="([^"]*)">(.*?)</span>|([^<]+)|<[^>]+>', re.S)
WORD = re.compile(r"\S+")


# The sponsor's memo's own account of the amendment: Senate and Assembly memos have a heading "DIFFERENCE BETWEEN
# ORIGINAL AND AMENDED VERSION (IF APPLICABLE):" (or "DIFFERENCE BETWEEN A PRINT AND B PRINT:"); a few say it inline
# ("A-print - makes technical corrections").
MEMO_HEAD = re.compile(r"(?is)\bDIFFERENCES? BETWEEN (?:THE )?(?:ORIGINAL|[A-F][- ]PRINT|PREVIOUS|PRIOR|[A-Z ]{0,30}?)"
                       r"[^:\n]{0,60}?(?:VERSIONS?|PRINTS?|BILLS?)?[^:\n]{0,30}:\s*")
NEXT_HEAD = re.compile(r"\s(?:[A-Z][A-Z ,'/&()-]{5,}:)")
NOTHING = re.compile(r"(?i)^(?:n/?a|none|not applicable|no changes?|same as (?:the )?original|n\.a|-+|\.|na|"
                     r"there (?:are|were) no|this is (?:a|the) (?:new|original) bill|original bill|new bill|"
                     r"no differences?|not amended|the bill has not been amended)\b")


def memo_change(memo, limit=2):
    """The memo's words for what the amendment changed, one or two sentences, or None."""
    if not memo:
        return None
    m = MEMO_HEAD.search(memo)
    if not m:
        return None
    rest = memo[m.end():]
    if re.match(r"[A-Z][A-Z ,'/&()-]{5,}:", rest):  # an empty section: the next heading comes at once
        return None
    nxt = NEXT_HEAD.search(rest)
    body = " ".join((rest[:nxt.start()] if nxt else rest[:800]).split())
    # line-end hyphens the memos keep ("clari- fies")
    body = re.sub(r"(\w)- (\w)", lambda x: x.group(1) + x.group(2) if x.group(2).islower() else x.group(0), body)
    if len(body) < 12 or NOTHING.match(body):
        return None
    sents = re.split(r"(?<=[.;])\s+(?=[A-Z(])", body)
    out = " ".join(sents[:limit]).strip()
    if len(out) > 420:
        out = out[:400].rsplit(" ", 1)[0] + " …"
    return out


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
    return doc(" ".join(" ".join(title).split()), out)


def doc(title, out):
    """A print as diff() reads it, from its title and its [word, mark] list (also from a saved copy: pack()/unpack())."""
    # bill sections: "Section 1." then "§ 2.", "§ 3." ... in order (law sections inside quotes are other numbers)
    secs, cur = [], 0
    for k, (w, mark) in enumerate(out):
        if w == "Section" and k + 1 < len(out) and out[k + 1][0] == "1." and cur == 0:
            secs.append((k, 1)); cur = 1
        elif w == "§" and k + 1 < len(out) and out[k + 1][0] == f"{cur + 1}." and cur > 0:
            prev = out[k - 1][0] if k else ""
            if prev.endswith(".") or prev.endswith(":") or k == 0 or prev.endswith(";"):
                secs.append((k, cur + 1)); cur += 1
    return {"title": title, "tokens": [tuple(t) for t in out], "sections": secs}


def pack(d):
    """A print, compactly, for the saved copy: [title, words joined by spaces, one mark a word (" ", "+", "-")]."""
    return [d["title"], " ".join(w for w, _ in d["tokens"]), "".join(m or " " for _, m in d["tokens"])]


def unpack(p):
    words = p[1].split(" ") if p[1] else []
    return doc(p[0], [[w, "" if m == " " else m] for w, m in zip(words, p[2])])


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



# words of context, equal words that still join two changes, words shown per run
CTX, JOIN, CAP = 12, 6, 160
REWRITE = 0.5   # more than half the words changed: "Largely rewritten"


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


def weight(toks):
    """A section's words, for how much was rewritten: one that prints a whole section of current law to change a few of
    its words counts those ("105~25": states/version_common.py's marked())."""
    n = toks[1][0].rpartition("~")[2] if len(toks) > 1 and "~" in toks[1][0] else ""
    return min(int(n), len(toks) - 2) if n.isdigit() else len(toks) - 2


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


LAW_NAME = re.compile(r"(?i)\bthe ((?:[a-z][a-z&'.-]* ){0,5}?(?:law|code|charter)|constitution)\b")
NUMCORE = set("""zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen
seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion first
second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth twentieth
thirtieth thirty-first fortieth fiftieth sixtieth seventieth eightieth ninetieth hundredth thousandth january february
march april june july august september october november december""".split())
NUMGLUE = {"and", "per", "centum", "percent", "dollars", "dollar", "cents", "day", "days", "month", "months", "year",
           "years", "week", "weeks", "hours", "hour", "minutes", "of"}
CITE = {"section", "sections", "subdivision", "subdivisions", "paragraph", "paragraphs", "subparagraph", "subparagraphs",
        "clause", "clauses", "article", "articles", "title", "titles", "chapter", "chapters", "part", "parts", "item",
        "items", "§", "§§", "g.s", "s.l", "r.c", "mcl", "of", "the", "this", "that", "such", "law", "and", "or", "to", "in", "pursuant", "under", "a",
        "new", "subsection", "subsections"}
STOP = {"a", "an", "the", "any", "such", "said", "of", "to", "in", "or", "and", "shall", "may", "is", "be", "by", "for",
        "on", "at", "this", "that", "with", "as", "does", "do", "will", "would", "must", "has", "have", "had", "are",
        "was", "were", "been", "being", "not", "no", "it", "its", "their", "his", "her"}


def bare(w):
    return w.lower().strip(".,;:()[]\"'“”")


def numish(w, glue=True):
    t = bare(w).lstrip("$")
    if not t:
        return w.strip() == "$"
    if re.fullmatch(r"[\d,.]+%?(?:st|nd|rd|th)?", t):
        return True
    if all(p in NUMCORE for p in t.split("-")):
        return True
    return glue and t in NUMGLUE


def has_num(toks):
    return any(numish(w, glue=False) for w, _ in toks)


def idlike(w):
    t = w.strip(".,;:")
    if re.fullmatch(r"\d{3,}(?:-\d{2,})+-\d{3,}", t):   # (a parcel of land's number, "7696-16-6643")
        return False
    return bool(re.fullmatch(r"\(?[0-9]+[0-9a-z.-]*\)?|[0-9]+[0-9a-z.-]*(?:\([a-z0-9]{1,4}\))+|\([a-z]{1,4}(?:-\d+)?\)|\([ivxlc]+\)|[0-9]+-[a-z]+(?:-[0-9]+)?", t, re.I))


def citeish(toks):
    """Words that only point at other laws: "subdivision 24 of section 837", "138-b of the correction law"."""
    if not toks:
        return True
    ws = [w for w, _ in toks]
    for k, w in enumerate(ws):
        if not (idlike(w) or bare(w) in CITE or (k + 1 < len(ws) and bare(ws[k + 1]) == "law")):
            return False
    return True


def same_letters(a, b):
    return re.sub(r"[^a-z0-9]", "", " ".join(w for w, _ in a).lower()) == re.sub(r"[^a-z0-9]", "", " ".join(w for w, _ in b).lower())


def widen(A, i1, i2, B, j1, j2):
    """A number's whole phrase: "December thirty-first, two thousand twenty-eight", not "twenty-eight"."""
    while i1 > 0 and j1 > 0 and bare(A[i1 - 1][0]) == bare(B[j1 - 1][0]) and numish(B[j1 - 1][0]) \
            and not re.fullmatch(r"\(\w{1,4}\)", B[j1 - 1][0]):   # (not a paragraph's label: "(2) six months")
        i1, j1 = i1 - 1, j1 - 1
    while i2 < len(A) and j2 < len(B) and bare(A[i2][0]) == bare(B[j2][0]) and numish(B[j2][0]) \
            and bare(B[j2][0]) not in ("and", "of") and not re.fullmatch(r"\(\w{1,4}\)", B[j2][0]):
        i2, j2 = i2 + 1, j2 + 1
    # (Without words of current law the bill strikes: "$100,000 [$50,000]" is "$100,000".)
    trim = lambda t: " ".join(w for w, m in t if m != "-").strip(" ,;:").rstrip(".")
    old, new = trim(A[i1:i2]), trim(B[j1:j2])
    # never start or end on a joining word
    glue = r"^(?:(?:and|of|per|or)\s+)+|(?:\s+(?:and|of|per|or))+$"
    return re.sub(glue, "", old).strip(" ,"), re.sub(glue, "", new).strip(" ,")


DEF_AT = re.compile(r'(?:^|\s)["“]([^"”]{2,80})["”],?\s+(?:shall mean|means|shall include|includes|refers to)\b')


def definition_before(B, j):
    """The term whose definition word j falls in, if any (looking back at most 300 words, within one subdivision)."""
    text = " ".join(w for w, _ in B[max(0, j - 300):j])
    hits = list(DEF_AT.finditer(text))
    if not hits:
        return None
    after = text[hits[-1].end():]
    # (past the end of that definition: a law section, a numbered or lettered subdivision: "5. The", "b. Any")
    if re.search(r"§|\bSection \d|\s(?:\d+|[a-z])\.\s+[A-Z\"“]", after):
        return None
    return hits[-1].group(1)


def hunk_fact(A, B, i1, i2, j1, j2):
    """What one change does, when a program can say it reliably: (kind, words) or None. kinds: punct (nothing worth
    saying), num, xref, defadd, defdrop, def, listadd, listdrop, swap."""
    rem, add = A[i1:i2], B[j1:j2]
    if same_letters(rem, add):
        return ("punct", "")
    # a paragraph renumbered ("5." -> "6."): said by the change that moved it, if anything
    if len(rem) <= 1 and len(add) <= 1 and all(re.fullmatch(r"\(?\d{1,2}[.)]|\([a-z]{1,3}\)", w) for w, _ in rem + add):
        return ("punct", "")
    ra, aa = " ".join(w for w, _ in rem), " ".join(w for w, _ in add)
    m = re.match(r'^(?:\(?[0-9a-z]{1,4}[.)]\)?\s+)?["“]([^"”]{2,80})["”],?\s+(?:shall mean|means)\b', aa)
    if m and not re.search(r'["“]' + re.escape(m.group(1)) + r'["”]', ra):
        return ("defadd", f"Adds a definition of “{m.group(1)}”")
    m = re.match(r'^(?:\(?[0-9a-z]{1,4}[.)]\)?\s+)?["“]([^"”]{2,80})["”],?\s+(?:shall mean|means)\b', ra)
    if m and not re.search(r'["“]' + re.escape(m.group(1)) + r'["”]', aa):
        return ("defdrop", f"Drops the definition of “{m.group(1)}”")
    small = len(rem) <= 8 and len(add) <= 8
    before = [bare(w) for w, _ in B[max(0, j1 - 4):j1]]
    cited = any(w in CITE - {"of", "the", "this", "that", "such", "and", "or", "to", "in", "a", "new", "law", "under"}
                for w in before)
    # a number, a sum, a date or a year: both sides numbers only (not "6614" in "section 6614", not "sixty-four-l")
    if small and rem and add and all(numish(w) for w, _ in rem + add) and has_num(rem) and has_num(add) and not cited:
        old, new = widen(A, i1, i2, B, j1, j2)
        lab = lambda t: re.sub(r"\s*\(\w{1,4}\)\s*", " ", t).strip(" .,;").lower()
        if old and new and lab(old) == lab(new):
            return ("punct", "")
        if old and new and old.lower() != new.lower() and all(numish(w) for w in (old + " " + new).split()):
            return ("num", f"“{old}” is now “{new}”")
    if small and (rem or add) and ((citeish(rem) and citeish(add) and any(idlike(w) for w, _ in rem + add))
                                   or (cited and all(idlike(w) or numish(w) or bare(w) in CITE or re.search(r"-[a-z]+$", w)
                                                     for w, _ in rem + add))):
        return ("xref", "")
    prev = B[j1 - 1][0] if j1 else ""
    # a clean list addition: "a, b, NEW, c" or "a, b or NEW"
    if not rem and 0 < len(add) <= 10 and not has_num(add) and not citeish(add):
        words = [w for w, _ in add]
        if (prev.endswith(",") and words[-1].endswith(",")) or (words[0].lower() in ("or", "and") and prev.endswith(",")):
            x = " ".join(words).strip(" ,;")
            x = re.sub(r"^(?:or|and)\s+", "", x)
            if x:
                return ("listadd", f"Now also covers “{x}”")
    if not add and 0 < len(rem) <= 10 and not has_num(rem) and not citeish(rem):
        words = [w for w, _ in rem]
        if (prev.endswith(",") and words[-1].endswith(",")) or (words[0].lower() in ("or", "and") and prev.endswith(",")):
            x = re.sub(r"^(?:or|and)\s+", "", " ".join(words).strip(" ,;"))
            if x:
                return ("listdrop", f"No longer covers “{x}”")
    # a word or two for another: "Fishkill" -> "Rochester", "designated" -> "dedicated" (whole content words only:
    # no "the", "shall", no fragment of a citation, no mere plural or tense)
    if rem and add and len(rem) <= 2 and len(add) <= 2 and not citeish(rem) and not citeish(add) \
            and not any(bare(w) in STOP for w, _ in rem + add) and not has_num(rem + add) and not cited:
        old, new = ra.strip(" ,;:.\"“”"), aa.strip(" ,;:.\"“”")
        o, n = old.lower(), new.lower()
        if old and new and not (o.startswith(n[:-2]) and n.startswith(o[:-2]) and abs(len(o) - len(n)) <= 2):
            return ("swap", f"“{old}” is now “{new}”")
        return ("punct", "")
    # (a change that starts a new numbered subdivision or paragraph isn't part of the definition before it)
    t = None if re.match(r"\(?\d+[.)]|\([a-z]{1,3}\)", aa or ra) else definition_before(B, j1)
    if t:
        return ("def", f"Changes the definition of “{t}”")
    return None


def one_number(A, B, raw):
    """The changes to say in words: two changes with only number words between them are one ("July 1, 2025" to "October
    1, 2026", "three percent (3%)" to "two percent (2%)": not "“July 1” is now “October 1”" and "“1, 2025” ...")."""
    out = []
    num = lambda i1, i2, j1, j2: i2 > i1 and j2 > j1 and all(numish(w) for w, _ in A[i1:i2] + B[j1:j2])
    for _, i1, i2, j1, j2 in raw:
        if out:
            p = out[-1]
            gap = B[p[3]:j1]
            if len(gap) == i1 - p[1] and 0 < len(gap) <= 3 and all(numish(w) for w, _ in gap) and num(*p) and num(i1, i2, j1, j2):
                p[1], p[3] = i2, j2
                continue
        out.append([i1, i2, j1, j2])
    return out


def word_diff(ta, tb, ops=None):
    """ops: the changes when they're already known (California's marked versions, states/ca/version_diff.py), as
    difflib's opcodes without the "equal" ones, else worked out here."""
    A, B = ta[2:], tb[2:]
    if ops is None:
        sm = difflib.SequenceMatcher(None, body_key(ta), body_key(tb), autojunk=False)
        raw = [o for o in sm.get_opcodes() if o[0] != "equal"]
    else:
        raw = ops
    facts = [hunk_fact(A, B, i1, i2, j1, j2) for i1, i2, j1, j2 in one_number(A, B, raw)]
    hunks = []
    for tag, i1, i2, j1, j2 in raw:
        if hunks and j1 - hunks[-1][3] < JOIN and i1 - hunks[-1][1] < JOIN:
            hunks[-1][1], hunks[-1][3] = i2, j2
        else:
            hunks.append([i1, i2, j1, j2])
    # parts: context, [removed, added], {"w": law section}, context ...  (context between near hunks is kept whole)
    parts, last_j, nrem, nadd, lab = [], 0, 0, 0, None
    for n, (i1, i2, j1, j2) in enumerate(hunks):
        gap = B[last_j:j1]
        w = where(B, j1)
        if w and w != lab and n:
            parts.append(show(gap[:CTX]) + (" …" if len(gap) > CTX else ""))
            parts.append({"w": w})
            gap = gap[-CTX:] if len(gap) > CTX else []
            parts.append(("… " if len(gap) >= CTX else "") + show(gap))
            lab = w
        else:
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
    return parts, nrem, nadd, facts


def law_of(hd):
    m = LAW_NAME.search(hd)
    return lower1(m.group(0)) if m else None


def heads_in(toks):
    """Headings of the law sections inside a run of words ("§ 593. Enforcement and penalties.")."""
    out = []
    for k in range(1, len(toks)):
        if toks[k - 1][0] == "§" and LAW_SEC.match(toks[k][0]):
            words = []
            for w, _ in toks[k + 1:k + 12]:
                words.append(w)
                if w.endswith("."):
                    break
            h = " ".join(words).rstrip(".")
            if words and words[-1].endswith(".") and 1 <= len(words) <= 10 and h[:1].isupper() \
                    and not h.startswith(("Resolved", "All ", "The ", "Notwithstanding", "Any ", "No ")):
                out.append(lower1(h))
    return out


def about(kind, hd, parts, toks):
    """A section in words: the headings of the law sections it touches and the law, else the law, else its opening."""
    if hd.startswith("This act shall take effect"):
        return "When it takes effect"
    if kind == "c":
        heads = [re.sub(r" \(§ [^)]*\)$", "", h) for h in law_heads(parts)]
    else:
        heads = heads_in(toks)
    law = law_of(hd)
    if heads:
        h = ", ".join(heads[:2]) + (f" and {len(heads) - 2} more" if len(heads) > 2 else "")
        return f"{h}, in {law}" if law else h
    if law:
        return law
    words = hd.split()
    return "“" + " ".join(words[:8]) + (" …”" if len(words) > 8 else "”")


def eff_short(e):
    return re.sub(r"^(\d+ days?) after it becomes law$", r"in \1", eff_plain(e))


def sec_name(n):
    """"Section 3"; Michigan's "Enacting section 1" (its effective dates and repeals) as it is."""
    return n if str(n).startswith("Enacting") else f"Section {n}"


def items(d):
    """The plain list: [(source, text, short)], source "rule" or "fallback"; short for an amendment's one line."""
    out = []
    if d.get("e"):
        out.append(("rule", f"Now takes effect {eff_plain(d['e'][1])} (was: {eff_plain(d['e'][0])}).",
                    f"takes effect {eff_short(d['e'][1])} instead of {eff_short(d['e'][0])}"))
    if d.get("t") and d["t"][1]:
        t = re.sub(r"(?i)^AN\s+ACT\s+", "", d["t"][1])
        out.append(("rule", f"New title: “{t[:1].upper() + t[1:]}”.", "new title"))
    new = [x for x in d["x"] if x[0] == "a"]
    gone = [x for x in d["x"] if x[0] == "r"]
    rewrite = d.get("w") and new and gone
    if rewrite:
        nn, ng = len(new), len(gone)
        out.append(("rule", f"{nn} new section{'s' if nn != 1 else ''} replace{'s' if nn == 1 else ''} "
                            f"{'the original one' if ng == 1 else f'{ng} original ones'}.", "largely rewritten"))
    xref = 0
    for x in d["x"]:
        kind, nw, old, hd, parts = x[:5]
        facts = x[6] if len(x) > 6 else []
        if EFF_HEAD.match(hd) and d.get("e"):   # (said by the "Now takes effect" line)
            continue
        if kind in ("a", "r"):
            if rewrite:
                continue
            ab = x[5]
            if kind == "a":
                out.append(("rule", f"{sec_name(nw)} added ({ab}).", f"adds {lower1(sec_name(nw))} ({ab})"))
            else:
                out.append(("rule", f"{sec_name(old)} taken out ({ab}).", f"takes out {lower1(sec_name(old))} ({ab})"))
            continue
        said, unsaid, defs = [], 0, []
        # (A bill's number changed for another's in Michigan's "does not take effect unless House Bill No. 5805 ...": its
        # section's name says it.)
        if str(nw).startswith("Enacting"):
            facts = [None] if any(f is None or f[0] != "punct" for f in facts) else []
        for f in facts:
            if not f:
                unsaid += 1
            elif f[0] == "xref":
                xref += 1
            elif f[0] == "def":
                t = f[1].split("“", 1)[1].rstrip("”")
                if t not in defs:
                    defs.append(t)
            elif f[0] != "punct" and f not in said:
                said.append(f)
        if unsaid:
            # (a word swap is worth saying only when it's the section's whole change)
            said = [f for f in said if f[0] != "swap"]
            if not said and not defs:
                lab = f"{sec_name(nw)} changed" + (f" (was section {old})" if old != nw else "")
                out.append(("fallback", f"{lab} ({x[5]}).", f"changes {lower1(sec_name(nw))} ({x[5]})"))
        if defs:
            q = [f"“{t}”" for t in defs]
            names = q[0] if len(q) == 1 else ", ".join(q[:-1]) + " and " + q[-1]
            out.append(("rule", f"Changes the definition{'s' if len(q) > 1 else ''} of {names}.",
                        f"changes the definition{'s' if len(q) > 1 else ''} of {names}"))
        for f in said[:3]:
            out.append(("rule", f[1] + ".", lower1(f[1])))
        # (North Carolina, Michigan and Ohio, whose sections are long: what the lines above don't say isn't left unsaid.)
        if unsaid and (said or defs) and d.get("more"):
            out.append(("rule", f"Other changes in {lower1(sec_name(nw))}.", f"other changes in {lower1(sec_name(nw))}"))
        if len(said) > 3:
            out.append(("rule", f"{len(said) - 3} more changes in {lower1(sec_name(nw))}.", f"{len(said) - 3} more changes"))
    if xref:
        out.append(("rule", "A cross-reference changed." if xref == 1 else f"{xref} cross-references changed.",
                    "a cross-reference changed" if xref == 1 else f"{xref} cross-references changed"))
    if d.get("m"):
        out.append(("rule", "Its sections are in a different order.", "sections in a different order"))
    if not out:
        out.append(("rule", "Punctuation and spacing only." if d["n"][0] or d["n"][1] else "No words changed.",
                    "punctuation only" if d["n"][0] or d["n"][1] else "no words changed"))
    seen = set()   # (the same line from two sections: once)
    out = [t for t in out if not (t[1] in seen or seen.add(t[1]))]
    if len(out) > MAX_ITEMS:  # the rest is in the passages below
        rest = len(out) - (MAX_ITEMS - 1)
        out = out[:MAX_ITEMS - 1] + [(out[MAX_ITEMS - 1][0], f"And {rest} more changes, below.", f"{rest} more")]
    return out


MAX_ITEMS = 6
# A section that only says when the act takes effect (said by the "Now takes effect" line): New York's "This act shall
# take effect", Texas's "This Act takes effect".
EFF_HEAD = re.compile(r"This (?:amendatory )?[Aa]ct (?:shall take|takes) effect|This act (?:is|becomes) effective|This act is necessary for the immediate preservation")


def pair_sections(ka, kb):
    """Sections matched between two prints by their words ({old index: new index}, {new: old}): best ratio first, one
    to one, 0.5 or better; the effective-date sections paired even when the sentence changed entirely."""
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
    is_eff = lambda k: " ".join(w for w, _ in k[:5]) == "this act shall take effect" or \
        " ".join(w for w, _ in k[:4]) in ("this act takes effect", "this act is effective", "this act becomes effective",
                                                  "this amendatory act takes")
    ua = [i for i in range(len(ka)) if i not in ma and is_eff(ka[i])]
    ub = [j for j in range(len(kb)) if j not in mb and is_eff(kb[j])]
    if ua and ub:
        ma[ua[-1]], mb[ub[-1]] = ub[-1], ua[-1]
    # (Michigan's "This amendatory act does not take effect unless Senate Bill No. 5 ... is enacted": the same.)
    is_tie = lambda k: " ".join(w for w, _ in k[:8]) == "this amendatory act does not take effect unless"
    ua = [i for i in range(len(ka)) if i not in ma and is_tie(ka[i])]
    ub = [j for j in range(len(kb)) if j not in mb and is_tie(kb[j])]
    if ua and ub:
        ma[ua[-1]], mb[ub[-1]] = ub[-1], ua[-1]
    return ma, mb


def diff(a, b, eff_of=None, about_of=None):
    """eff_of(doc), about_of(kind, head, parts, words): another state's effective date and section names (states/
    version_common.py: Texas, Washington, New Jersey); New York's eff() and about() by default."""
    eff_of, about_of = eff_of or eff, about_of or about
    skip = 0 if getattr(about_of, "whole", False) else 2   # (Michigan's reads a section's first two words too)
    sa, sb = split_secs(a), split_secs(b)
    ka = [body_key(t) for _, t in sa]
    kb = [body_key(t) for _, t in sb]
    ma, mb = pair_sections(ka, kb)
    x, nrem, nadd, cut = [], 0, 0, 0
    for j, (num, tb) in enumerate(sb):
        if j in mb:
            i = mb[j]
            if ka[i] == kb[j]:
                continue
            parts, r_, a_, facts = word_diff(sa[i][1], tb)
            nrem += r_; nadd += a_
            hd = head(tb)
            x.append(["c", num, sa[i][0], hd, parts, about_of("c", hd, parts, tb),
                      [list(f) if f else None for f in facts]])
        else:
            nadd += weight(tb)
            cut += len(tb) - 2 - weight(tb)
            hd = head(tb)
            x.append(["a", num, None, hd, cap(tb[2:]), about_of("a", hd, None, tb[skip:])])
    for i, (num, ta) in enumerate(sa):
        if i not in ma:
            nrem += weight(ta)
            cut += len(ta) - 2 - weight(ta)
            hd = head(ta)
            x.append(["r", None, num, hd, cap(ta[2:]), about_of("r", hd, None, ta[skip:])])
    order = [mb[j] for j in sorted(mb)]
    out = {"n": [nrem, nadd], "x": x}
    if order != sorted(order):
        out["m"] = 1
    if a["title"].lower().split() != b["title"].lower().split():
        out["t"] = [a["title"], b["title"]]
    ea, eb = eff_of(a), eff_of(b)
    if (ea or "").lower().split() != (eb or "").lower().split():
        out["e"] = [ea, eb]
    la, lb = len(a["tokens"]), len(b["tokens"])
    out["r"] = round((nrem + nadd) / max(1, la + lb - cut), 2)   # share of words changed: 1.0 = nothing kept
    if out["r"] > REWRITE:
        out["w"] = 1
    its = items({**out, "more": getattr(about_of, "more", False)})
    out["s"] = [t for _, t, _ in its]
    out["src"] = "fallback" if all(s == "fallback" for s, _, _ in its) else "mixed" if any(s == "fallback" for s, _, _ in its) else "rule"
    short = [s for _, _, s in its]
    out["l"] = "largely rewritten" if out.get("w") else ", ".join(short[:2]) + (f" and {len(short) - 2} more" if len(short) > 2 else "")
    for e in x:  # the facts were only for the words above
        del e[6:]
    return out


def record(prints, memo=None):
    """A bill's compact record: everything changed since it was introduced ("all") and each amendment ("steps").
    prints: {version letter: (day, read() text)}; memo: the current print's sponsor's memo, if any."""
    keys = sorted(prints)
    if len(keys) < 2:
        return None
    steps = []
    for x, y in zip(keys, keys[1:]):
        d = diff(prints[x][1], prints[y][1])
        d.update({"v": y, "d": prints[y][0], "p": x})
        steps.append(d)
    whole = diff(prints[keys[0]][1], prints[keys[-1]][1]) if len(keys) > 2 else dict(steps[0])
    whole.update({"v": keys[-1], "d": prints[keys[-1]][0], "p": "", "f": prints[keys[0]][0]})
    big = [s["v"] for s in steps if s.get("w")]
    if big:
        whole["big"] = big[-1]
    said = memo_change(memo)
    if said:
        whole["memo"] = said
        whole["src"] = "memo"
        # (the memo says what changed; the effective date line stays, it's exact)
        whole["s"] = [s for s in whole["s"] if s.startswith("Now takes effect")]
    return {"all": whole, "steps": steps}


def text(d):
    L = []
    if d.get("memo"):
        L.append(f"From the sponsor's memo: {d['memo']}")
    L += [f"• {s}" for s in d["s"]]
    return "\n".join(L)


def load(path):
    r = json.load(open(path))["result"]
    items_ = r["amendments"]["items"]
    return r, {v: (a["publishDate"], read(a.get("fullTextTemplate") or "")) for v, a in items_.items()}


if __name__ == "__main__":
    for p in sys.argv[1:]:
        r, prints = load(p)
        rec = record(prints, (r["amendments"]["items"].get(r["activeVersion"]) or {}).get("memo"))
        print("=" * 100)
        print(r["printNo"], "|", r["title"][:110], "|", rec["all"]["src"])
        print(text(rec["all"]))
        for s in rec["steps"]:
            print(f"   {r['basePrintNo']}{s['v']}, {s['d']}: {s['l']}")

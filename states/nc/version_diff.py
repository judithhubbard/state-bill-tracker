#!/usr/bin/env python3
"""A North Carolina bill's editions as words, for "What changed since it was introduced" (2026-12-10;
states/version_common.py, states/nc/version_diffs.py, notes/version-diffs.md section 9).

Each edition (Edition 1, the bill as filed; a new one for each committee substitute and for floor amendments engrossed;
the ratified bill) is Word HTML at www.ncleg.gov (.../Bills/House/HTML/H805v4.html): one <p> a paragraph, its class
saying what it is ("aBillSection" the bill's own sections, "SECTION 4.(a)"; "aSection" a law section, "§ 130A-118."),
new law underlined (<u>), current law the bill deletes struck (<s>). North Carolina doesn't mark what an edition changed
from the one before, so the editions are compared word by word (New York's diff()), each as the law would read with it, as
Illinois's: the struck words are left out and the underline isn't kept.

read() keeps the body from "The General Assembly of North Carolina enacts:" to the end (the ratified bill's signatures
left out), without the part headings ("PART III. EDUCATION", which would read as the section before's last words); the
title is the short title ("Short Title: Prevent Sexual Exploitation/Women and Minors."; the ratified bill prints none).
heading() is the edition's own account of its making, the lines under the bill's number: "Committee Substitute Favorable
5/6/25", "Senate Judiciary Committee Substitute Adopted 6/18/25", "Fourth Edition Engrossed 6/24/25", "RATIFIED BILL".

Usage: python3 states/nc/version_diff.py <H805v1.html> <H805v2.html> ...   (one bill's editions, oldest first)
"""
import html, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402

PARA = re.compile(r"<p\b([^>]*)>(.*?)</p>", re.S | re.I)
TOK = re.compile(r"<(/?)(s|strike|del)\b[^>]*>|<br\b[^>]*>|<[^>]+>|([^<]+)", re.I)
SECTION = re.compile(r"^SECTION\s+(\d+[A-Z]*(?:\.\d+[A-Z]*)*)\.?((?:\([A-Za-z0-9]+\))*)\.?\s*")
# Headings between the bill's sections: not any section's words.
HEADINGS = re.compile(r"^(?:aSPHeading|aSPTitle|aSPSubTitle|aHeading)")


def text_of(x):
    """A paragraph's words: struck words left out, spaces and hyphens plain."""
    out, struck = [], False
    for m in TOK.finditer(x):
        if m.group(2):
            struck = not m.group(1)
        elif m.group(3) is not None:
            if not struck:
                out.append(m.group(3))
        elif m.group(0).lower().startswith("<br"):
            out.append(" ")
    t = html.unescape("".join(out)).replace("\xa0", " ").replace("‑", "-").replace("­", "")
    t = " ".join(t.split())
    return re.sub(r"\s+([.,;:)])", r"\1", t)   # ("this Section" + struck "incarcerated" + ".")


def paras(page):
    """[(class, words)] of the page's body."""
    body = page[max(0, page.find("<body")):]
    out = []
    for attrs, x in PARA.findall(body):
        cls = re.search(r"class=\"?(\w+)", attrs)
        if "display:none" in attrs.replace(" ", ""):
            continue
        t = text_of(x)
        if t:
            out.append((cls.group(1) if cls else "", t))
    return out


def heading(page):
    """The lines under the bill's number that say how this edition came to be, oldest first."""
    out, on = [], False
    for cls, t in paras(page)[:40]:
        if re.fullmatch(r"(?:HOUSE|SENATE) BILL \d+\*?", t):
            on = True
        elif t == "RATIFIED BILL":
            out.append(t)
        elif on and (cls != "nonumber" or t.startswith("Short Title")):
            break
        elif on:
            out.append(t)
    return out


def tidy_title(t):
    """"Retirement Death Benefits Rewrite.-AB" (an agency bill) -> "Retirement Death Benefits Rewrite"."""
    return re.sub(r"\s*(?:\((?:New|Public|Local)\)|\.?\s*-\s?[A-Z]{2})\s*$", "", t or "").strip().rstrip(".")


def read(page):
    """An edition: {"title", "tokens", "sections"} (states/version_common.py)."""
    ps = paras(page)
    title = next((m.group(1) for _, t in ps[:30] for m in [re.match(r"Short Title:\s*(.+)", t)] if m), "")
    title = tidy_title(title)
    start = next((k for k, (_, t) in enumerate(ps) if re.search(r"General Assembly of North Carolina enacts:?$", t)), None)
    if start is None:
        return C.doc(title, [], [])
    toks, secs = [], []
    for cls, t in ps[start + 1:]:
        if re.match(r"In the General Assembly read three times and ratified", t):
            break
        if HEADINGS.match(cls):
            continue
        m = SECTION.match(t) if cls == "aBillSection" else None
        if m:
            num = m.group(1) + m.group(2)
            secs.append((len(toks), num))
            toks += [("SECTION", ""), (num, "")]
            t = re.sub(r"^[–—]\s*", "", t[m.end():])
        # ("“§ 130A-118." : the quote apart, so New York's diff() knows the law section a change falls in)
        # (and the quotation marks around the law's new wording, which open in one paragraph and close in another)
        if t.count('"') % 2:
            t = re.sub(r'^"\s*(?=[§(\w])|"$', "", t, count=1)
        toks += [(w, "") for w in t.split()]
    return C.doc(title, toks, secs)


# ---- The effective date and the sections' names ---------------------------------------------------------------------

MONTH = r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"


def eff(d):
    """When the act takes effect, as the plain list says it, from its effective-date section (nearly every act's last):
    "This act becomes effective October 1, 2025, and applies to offenses committed on or after that date.", "Except as
    otherwise provided, this act is effective when it becomes law." None when it can't be read: no line."""
    s = " ".join(w for w, _ in d["tokens"])
    hits = list(re.finditer(r"(?:((?:[Ee]xcept as|[Uu]nless) otherwise provided[^.;]{0,60}|[Tt]he remainder of),? )?"
                            r"\b[Tt]his act (?:is|becomes|shall become) effective (.+?)\.(?=\s|$|\")", s))
    if not hits:
        return None
    m = hits[-1]
    t = m.group(2)
    t = re.split(r",? and (?:applies|apply|expires|shall apply)\b|, (?:for|with respect to|contingent)\b", t)[0].strip(" ,")
    t = re.sub(r"^when it becomes (?:a )?law\b", "when it becomes law", t)
    if re.match(MONTH + r" \d", t):
        t = "on " + t
    if len(t) > 100:
        return None
    return t + (", with exceptions" if m.group(1) else "")


OPENERS = [(r"(?:Except as otherwise provided[^,]*, |Unless otherwise provided[^,]*, )?[Tt]his act (?:is|becomes|shall become) effective|"
            r"[Tt]he remainder of this act (?:is|becomes) effective", "When it takes effect"),
           (r"[^.]{0,80}\bthe remainder of this act (?:is|becomes) effective|"
            r"(?:Sections?|Subsections?|Parts?) [^.:]{1,120} (?:of this act |of this section )?(?:is|are|becomes?) effective|"
            r"This (?:section|Part) (?:is|becomes) effective", "when part of it takes effect"),
           (r"If any (?:section or |Section or )?provisions? of this|The provisions of this act are severable", "severability"),
           (r"(?:Short )?Title\b|This act (?:shall be known|may be cited)", "the act's name"),
           (r"The General Assembly (?:finds|makes the following findings)|(?:Legislative )?Findings\b|Purpose\b", "the General Assembly's findings"),
           (r"Definitions\b|The following definitions apply|As used in this", "definitions"),
           (r"(?:There is|Effective [^.]{3,30}, there is|Appropriations?\b|The funds appropriated)", "an appropriation")]
# What a section can amend: a law named first ("G.S. 14-1", "Chapter 12 of the General Statutes", "Section 2.1 of S.L.
# 2023-134"), not a sentence that happens to say "is repealed" later on.
LAW = (r"((?:Effective [A-Z]\w+ \d+, \d{4}, )?(?:G\.S\. |S\.L\. |(?:Chapter|Article|Part|Subpart|Subchapter|Sections?|Subsections?|"
       r"Subdivisions?|Title|The (?:title|Charter|catch line)|\d+[A-Z]? NCAC)\b)(?:(?! shall | if |;|:| that ).){3,200}?)")


def small(n):
    """"a new section" -> "a section"; "two new subdivisions" -> "new subdivisions"."""
    n = re.sub(r"^an? new (.+)$", r"a \1", n)
    n = re.sub(r"\b(Part|Article|Subpart|Chapter|Subchapter)\b", lambda m: m.group(1).lower(), n)
    return n.replace("a article", "an article")


def law_words(s):
    """A law's name as the sentence opens: "Chapter 12 of the General Statutes" -> "chapter 12 of the General Statutes"."""
    s = re.sub(r",? as (?:(?:re)?(?:written|codified|enacted)|amended|created|added)\b.*$", "", s).strip(" ,")
    s = re.sub(r"^(?:Effective [^,]+(?:, \d{4})?, )", "", s)
    s = re.sub(r"^((?:Chapter|Article|Section|Subchapter|Part|Subpart|Title|Subsection|Subdivision)s?|The|Rule)\b", lambda m: m.group(1).lower(), s)
    return s


def gs_list(s):
    """"G.S. 14-1, 14-2, and 14-3" -> "G.S. 14-1 and 2 more"."""
    cites = re.findall(r"\d+[A-Z]?-[\w.]*\w(?:\(\w+\))*", s) if s.startswith("G.S.") else []
    return f"G.S. {cites[0]} and {len(cites) - 1} more" if len(cites) > 2 else s


def law_heading(text, cite=""):
    """A law section's heading, in the bill's words: "§ 14-52. Punishment for burglary." -> "punishment for burglary"
    (cite: that section's, else the first); "" when it has none or a long one."""
    m = re.search(r"§ " + (re.escape(cite) if cite else r"\d+[A-Z]?-[\w.]*\w") + r"\. ([A-Z][^.;:§]{2,90})\.(?:\s|$)", text)
    h = m.group(1) if m else ""
    if not h or len(h.split()) > 10 or re.match(r"(?:Reserved|Repealed|The |All |Any |Each |No |If )", h):
        return ""
    return h if h[:2].isupper() or re.search(r"\s[A-Z]", h) else h[0].lower() + h[1:]


def about(kind, hd, parts, toks):
    """A bill section in words: "G.S. 130A-118 reads as rewritten:" -> "G.S. 130A-118"; "Chapter 12 of the General
    Statutes is amended by adding a new section to read:" -> "adds a section to chapter 12 of the General Statutes"; else
    its caption or its opening words."""
    words = [w for w, _ in (toks[2:] if kind == "c" else toks)][:130]
    h = re.sub(r"\[[^\]]*\]", "", " ".join(words)).strip()
    cap = re.match(r"([A-Z][\w ,'&/()-]{1,70}?)\. [–—] ", h)
    body = h[cap.end():] if cap else h
    for pat, say in OPENERS:
        if re.match(pat, body) or cap and re.match(pat, cap.group(1)):
            return say
    m = re.match(LAW + r" (?:is|are) (?:further )?amended by adding (.+?) to read:?", body)
    if m:
        law = gs_list(law_words(m.group(1)))
        what = re.split(r",? (?:to be codified|immediately)\b", m.group(2))[0]
        head = law_heading(h[m.end():]) if re.match(r"(?:an?|the following) new section\b", what) else ""
        return (f"{'it added' if kind == 'r' else 'adds'} {small(what) if len(what) < 60 else 'new provisions'} to {law}"
                + (f": {head}" if head else ""))
    m = re.match(LAW + r" (?:is|are) (repealed|recodified)\b", body)
    if m:
        verb = {"repealed": ("repeals", "it repealed"), "recodified": ("moves", "it moved")}[m.group(2)][kind == "r"]
        return f"{verb} {gs_list(law_words(m.group(1)))}"
    m = re.match(LAW + r" (?:reads?|is|are) (?:as )?(?:rewritten|amended|reenacted)\b", body)
    if m:
        law = gs_list(law_words(m.group(1)))
        head = law_heading(h[m.end():], law[5:]) if re.fullmatch(r"G\.S\. [\w.-]+", law) else ""
        return C.amending(kind, law + (f", {head}" if head else ""), True)
    if cap:
        return "“" + cap.group(1) + "”"
    w = body.split()
    return "“" + " ".join(w[:8]) + (" …”" if len(w) > 8 else "”")


about.more = True   # (the list says so when a section's changes aren't all in it: New York's items())


def decode(body):
    from states.nc.billtext import decode as d
    return d(body)


if __name__ == "__main__":
    vs = []
    for p in sys.argv[1:]:
        page = decode(open(p, "rb").read())
        d = read(page)
        print(os.path.basename(p), heading(page), len(d["tokens"]), "words,", len(d["sections"]), "sections;", d["title"], ";", eff(d))
        vs.append((os.path.basename(p), "", d))
    rec = C.record(vs, eff, about)
    if not rec:
        print("no changes")
        sys.exit()
    for s in rec["steps"]:
        print(f"step {s['v']}: {s['l']}  (r {s['r']})")
        for t in s["s"]:
            print("   •", t)
    print("all:")
    for t in rec["all"]["s"]:
        print("   •", t)

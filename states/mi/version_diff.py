#!/usr/bin/env python3
"""A Michigan bill's versions as words, for "What changed since it was introduced" (2026-12-10;
states/version_common.py, states/mi/version_diffs.py, notes/version-diffs.md section 9).

Each version is Word's HTML on the Legislature's file server (states/mi/version_diffs.py lists them): its paragraphs'
classes say what each is ("Statute" the act's words, "EnactingSection" the sections after them: effective dates,
tie-bars, repeals; "LineNumbering" a printed page's line numbers, left out), each section of the act starting "Sec.
105." New wording is in `FormattedNew` spans, current law the bill deletes in `FormattedStrike` ones, against current
law, not against the version before; so the versions are compared word by word (New York's diff()), each as the law would
read with it, as Illinois's and North Carolina's: the struck words are left out and the new ones' mark isn't kept.

A section's first two tokens, which New York's diff() leaves out, carry what about() needs to name it: "Sec." and
"105/Michigan_liquor_control_code_of_1998" (the act the bill's title says it amends), "Sec+" for a section the title
says the bill adds. The bill's title isn't compared: it lists the sections amended, which the list says.

Usage: python3 states/mi/version_diff.py <2025-HIB-4824.htm> <2025-HEBH-4824.htm> ...   (one bill's, oldest first)
"""
import html, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402

PARA = re.compile(r"<p\b([^>]*)>(.*?)</p>", re.S | re.I)
TOK = re.compile(r"<(/?)(span|strike|s|del)\b([^>]*)>|<br\b[^>]*>|<[^>]+>|([^<]+)", re.I)
SEC = re.compile(r"^Sec\.\s*(\d+[a-z]*)\.\s*")
ENACTING = re.compile(r"^Enacting section (\d+)\.\s*", re.I)
NUM = re.compile(r"\b\d+[a-z]*\b")


def text_of(x):
    """A paragraph's words (struck words left out, spaces, hyphens and quotes plain), and how many are struck or new."""
    out, spans, n = [], [], 0
    for m in TOK.finditer(x):
        if m.group(2):
            if m.group(1):
                if spans:
                    spans.pop()
            else:
                struck = m.group(2).lower() != "span" or "FormattedStrike" in m.group(3) or "line-through" in m.group(3)
                spans.append("-" if struck else "+" if "FormattedNew" in m.group(3) else "")
        elif m.group(4) is not None:
            if any(spans):
                n += len(m.group(4).replace("&nbsp;", " ").split())
            if "-" not in spans:
                out.append(m.group(4))
        elif m.group(0).lower().startswith("<br"):
            out.append(" ")
    t = html.unescape("".join(out)).replace("\xa0", " ").replace("‑", "-")
    t = re.sub("[­​﻿�]", "", t)
    t = t.translate({0x201c: '"', 0x201d: '"', 0x2018: "'", 0x2019: "'"})
    # (A "?" the server's copy left for a curly mark: "the applicant?s", "the ?legislatively".)
    t = re.sub(r"(?<=\w)\?(?=s\b)", "'", t)
    t = re.sub(r"(?<=\s)\?(?=\w)", "", t)
    t = " ".join(t.split())
    # ("Senate Bill No. ____ (request no. S01868'25)" and, once it has a number, "Senate Bill No. 596": the request's
    # number is the drafters' own.)
    t = re.sub(r"\s*\(request no\. [^)]*\)", "", t)
    t = re.sub(r"([a-z] \d{1,2},)(?=\d{4}\b)", r"\1 ", t)   # (typed "October 1,2026" here and there)
    return re.sub(r"\s+([.,;:)])", r"\1", t), n   # ("this section" + struck "incarcerated" + ".")


def paras(page):
    """[(class, words, how many are struck or new)] of the page's body."""
    out = []
    for attrs, x in PARA.findall(page[max(0, page.find("<body")):]):
        cls = re.search(r"class=\"?(\w+)", attrs)
        cls = cls.group(1) if cls else ""
        if cls.startswith("LineNumbering"):
            continue
        t, n = text_of(x)
        if t or n:
            out.append((cls, t, n))
    return out


def act_of(title):
    """The act a bill's title says it amends, in words: "the Michigan liquor control code of 1998", or "1949 PA 300"
    when its name is a sentence ("An act to provide for ..."); "" for a new act or several."""
    m = re.match(r"A bill to amend (\d{4}(?: \([^)]*\))? (?:PA|LA) \d+|the Initiated Law[^,]*|[^,]{3,60}), entitled \"(.+?),?\"", title)
    if not m:
        m = re.match(r"A bill to amend (\d{4} (?:PA|LA) \d+)", title)
        return m.group(1) if m else ""
    name = m.group(2).rstrip(",. ")
    if re.match(r"(?i)an act ", name) or len(name.split()) > 9:
        return m.group(1)
    return "the " + re.sub(r"^[Tt]he ", "", name)


def added(title):
    """The sections the title says the bill adds: "by amending section 105 and by adding sections 604 and 604a"."""
    out = set()
    for part in re.findall(r"\badding ((?:(?!amending|repealing).)+)", title):
        out.update(n for n in NUM.findall(re.sub(r"\(MCL[^)]*\)", "", part)))
    return out


def read(page):
    """A version: {"title", "tokens", "sections"} (states/version_common.py)."""
    ps = paras(page)
    start = next((k for k, (_, t, _n) in enumerate(ps) if re.match(r"the people of the state of michigan enact:?$", t, re.I)), None)
    if start is None:
        return C.doc("", [], [])
    title = " ".join(t for c, t, _ in ps[:start] if c.startswith("BillTitle"))
    act, new = act_of(title), added(title)
    fresh = not re.match(r"A bill to amend\b", title)   # (a new act: its sections are just sections)
    toks, secs, marks = [], [], {}
    for cls, t, n in ps[start + 1:]:
        m = ENACTING.match(t) if cls.startswith("EnactingSection") else None
        s = None if m else SEC.match(t)
        if m:
            secs.append((len(toks), "Enacting section " + m.group(1)))
            toks += [("Enacting", ""), (m.group(1), "")]
            t = t[m.end():]
        elif s:
            secs.append((len(toks), s.group(1)))
            toks += [("Sec+" if not fresh and s.group(1) in new else "Sec.", ""),
                     (s.group(1) + ("/" + act.replace(" ", "_") if act else ""), "")]
            t = t[s.end():]
            if toks[-2][0] == "Sec.":
                marks[len(secs) - 1] = 0
        if len(secs) - 1 in marks:
            marks[len(secs) - 1] += n
        toks += [(w, "") for w in t.split()]
    if not fresh:
        C.marked(toks, secs, marks)
    return C.doc("", toks, secs)


# ---- The effective date and the sections' names ---------------------------------------------------------------------

USUAL = "with no date of its own"


def eff(d):
    """When the act takes effect, as the plain list says it: its enacting section's "This amendatory act takes effect
    January 1, 2026." With none, it takes effect 91 days after the year's session ends, or right away when two-thirds
    of each house vote for that (Const. 1963, Art. IV, sec. 27)."""
    s = " ".join(w for w, _ in d["tokens"])
    hits = re.findall(r"\bThis (?:amendatory )?act takes effect (.+?)\.(?=\s|$)", s)
    if not hits:
        return USUAL
    t = re.split(r",? (?:and applies|and expires|for tax years)\b", hits[-1])[0].strip(" ,")
    if re.match(r"(?:January|February|March|April|May|June|July|August|September|October|November|December) \d", t):
        t = "on " + t
    t = re.sub(r"^(\d+ days) after the date it is enacted into law$", r"\1 after it becomes law", t)
    t = re.sub(r"^upon enactment\b", "right away (when it becomes law)", t)
    return t if len(t) < 100 else None


def about(kind, hd, parts, toks):
    """A section in words, beside its number in the list: "Section 1115 added (amends the Michigan liquor control
    code of 1998)", "Section 604 added (a new section of ...)", "Section 105 changed (the Michigan liquor
    control code of 1998)"; a new act's section by its opening words; an enacting section by what it does."""
    h = " ".join(hd.split())
    if re.match(r"This (?:amendatory )?act takes effect", h):
        return "when it takes effect"
    if re.match(r"This (?:amendatory )?act does not take effect unless", h):
        return "takes effect only if other bills also become law"
    if re.match(r"(?:The following|Sections?|Chapters?|Parts?|Articles?|\d{4} PA \d+)\b.{0,200}? (?:is|are) repealed", h):
        return "a repeal"
    word, _ = toks[0]
    act = toks[1][0].split("~")[0].partition("/")[2]
    act = act.replace("_", " ")
    if act and word in ("Sec.", "Sec+"):
        if kind == "c":
            return act
        if word == "Sec+":
            return f"a new section of {act}"
        return C.amending(kind, act, True)
    if re.match(r"This (?:act|part|chapter|article) (?:shall be known|may be cited|is known)", h):
        return "the act's name"
    if re.match(r"As used in this (?:act|section|part|chapter|article)\b", h):
        return "definitions"
    words = [w for w in h.split() if not re.fullmatch(r"\(\w{1,4}\)", w)]
    return "“" + " ".join(words[:8]).rstrip(" …,;") + (" …”" if len(words) > 8 else "”")


about.more = True    # (the list says so when a section's changes aren't all in it)
about.whole = True   # (its tokens with the section's first two: New York's diff())


if __name__ == "__main__":
    from states.mi.billtext import decode
    vs = []
    for p in sys.argv[1:]:
        d = read(decode(open(p, "rb").read()))
        print(os.path.basename(p), len(d["tokens"]), "words,", len(d["sections"]), "sections;", eff(d))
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

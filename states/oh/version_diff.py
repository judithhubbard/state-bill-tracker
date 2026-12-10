#!/usr/bin/env python3
"""An Ohio bill's versions as words, for "What changed since it was introduced" (2026-12-10; states/version_common.py,
states/oh/version_diffs.py, notes/version-diffs.md section 9).

Each version is LibreOffice HTML from the Legislative Service Commission's API (.../legislation/hb479/03_RS/html/): after
"BE IT ENACTED BY THE GENERAL ASSEMBLY OF THE STATE OF OHIO:", the bill's own sections ("Section 1. That sections ... be
amended to read as follows:") and the Revised Code sections they amend or enact ("Sec. 4773.10."), new law underlined
(<u>), current law the bill deletes struck (<strike>). Ohio doesn't mark what a version changed from the one before, so
the versions are compared word by word (New York's diff()), each as the law would read with it, as Illinois's and North
Carolina's: the struck words are left out and the underline isn't kept.

The two formal sections nearly every bill has, "Section 1. That sections ... be amended ... to read as follows:" and
"Section 2. That existing sections ... are hereby repealed.", only list the sections, so they're left out. A Revised Code
section's first two tokens, which diff() leaves out, say whether the bill amends it or enacts it (from the first of
those lists): "Sec." or "Sec+", and its number.

The title is the end of the long title, in its words: "regarding physician supervision of contrast administration".

Usage: python3 states/oh/version_diff.py <hb479_00_IN.html> <hb479_01_RH.html> ...   (one bill's, oldest first)
"""
import html, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402

PARA = re.compile(r"<p\b[^>]*>(.*?)</p>", re.S | re.I)
TOK = re.compile(r"<(/?)(strike|s|del|u)\b[^>]*>|<br\b[^>]*>|<[^>]+>|([^<]+)", re.I)
CODE = re.compile(r"^Sec\.\s+(\d[\w.-]*\w)\.?(?:\s*\((\d[\w.-]*\w)\.?\))?\.?\s+")      # "Sec. 5101.80. (5101.801)."
SECTION = re.compile(r"^Section\s+(\d+(?:\.\d+)*[A-Z]?)\.\s+")
NUM = re.compile(r"\d+\.\d\w*")


def text_of(x):
    """A paragraph's words (struck words left out, spaces, hyphens and quotes plain), and how many are struck or new."""
    out, struck, new, n = [], 0, 0, 0
    for m in TOK.finditer(x):
        if m.group(2):
            if m.group(2).lower() == "u":
                new = max(0, new + (-1 if m.group(1) else 1))
            else:
                struck = max(0, struck + (-1 if m.group(1) else 1))
        elif m.group(3) is not None:
            if struck or new:
                n += len(m.group(3).split())
            if not struck:
                out.append(m.group(3))
        elif m.group(0).lower().startswith("<br"):
            out.append(" ")
    t = html.unescape("".join(out)).replace("\xa0", " ").replace("‑", "-").replace("­", "")
    t = t.translate({0x201c: '"', 0x201d: '"', 0x2018: "'", 0x2019: "'"})
    return re.sub(r"\s+([.,;:)])", r"\1", " ".join(t.split())), n   # ("the board" + struck "or the director" + ".")


def formal(t):
    """A formal section's words (without its number): the list of sections the bill amends, or of their old versions,
    repealed."""
    return re.match(r"That (?:(?!to read as follows).){3,}? (?:be|is|are) (?:hereby )?(?:amended|enacted|recodified)"
                    r".* to read as follows:$", t) \
        or re.match(r"That existing (?:sections?|Sections?) (?:(?!and sections?).)+ (?:is|are) hereby repealed\.$", t)


def enacted(t):
    """The Revised Code sections the first formal section says the bill enacts: "sections 4773.10 and 4774.08 be amended
    and sections 4723.37, 4773.062, and 4774.101 of the Revised Code be enacted"."""
    out = set()
    for m in re.finditer(r"\b(?:section|sections) ((?:(?!\bsections? ).)+?) (?:of the Revised Code )?be enacted", t):
        out.update(NUM.findall(m.group(1)))
    return out


def read(page, title=""):
    """A version: {"title", "tokens", "sections"} (states/version_common.py)."""
    ps = [t for t in (text_of(x) for x in PARA.findall(page[max(0, page.find("<body")):])) if t[0] or t[1]]
    start = next((k for k, (t, _) in enumerate(ps) if re.search(r"BE IT (?:ENACTED|RESOLVED) BY THE GENERAL ASSEMBLY", t)), None)
    if start is None:
        return C.doc(title, [], [])
    new = set()
    toks, secs, marks = [], [], {}
    for t, n in ps[start + 1:]:
        m = SECTION.match(t)
        c = None if m else CODE.match(t)
        if m:
            body = t[m.end():]
            new |= enacted(body)
            if formal(body):
                continue
            secs.append((len(toks), m.group(1)))
            toks += [("Section", ""), (m.group(1), "")]
            t = body
        elif c:
            secs.append((len(toks), c.group(1)))
            toks += [("Sec+" if c.group(1) in new else "Sec.", ""), (c.group(1), "")]
            t = t[c.end():]
            if toks[-2][0] == "Sec.":
                marks[len(secs) - 1] = 0
        if len(secs) - 1 in marks:
            marks[len(secs) - 1] += n
        toks += [(w, "") for w in t.split()]
    C.marked(toks, secs, marks)
    # (Words before the first section: a joint resolution's "Be it resolved" matter; diff() would drop them.)
    if secs and secs[0][0] > 0:
        toks = [("Section", ""), ("1", "")] + toks
        secs = [(0, "1")] + [(k + 2, n) for k, n in secs]
    elif toks and not secs:
        toks, secs = [("Section", ""), ("1", "")] + toks, [(0, "1")]
    return C.doc(title, toks, secs)


def purpose(long_title):
    """The long title's end, what the bill is for, in its words: "To amend sections 4773.10 and ... of the Revised Code
    regarding physician supervision of contrast administration." -> "regarding physician supervision of contrast
    administration"; "" when it isn't plain where that starts."""
    t = " ".join((long_title or "").split()).rstrip(".")
    parts = re.split(r"of the Revised Code,?\s+", t)
    s = re.sub(r"^and (?=to )", "", parts[-1]) if len(parts) > 1 else ""
    if not re.match(r"(?:to |regarding |relative to |relating to |concerning |with (?:regard|respect) to )", s) \
            or re.match(r"to (?:amend|enact|repeal|codify)\b", s):
        return ""
    return s if len(s) < 300 else ""


# ---- The effective date and the sections' names ---------------------------------------------------------------------

USUAL = "on the usual date, 90 days after it's filed as a law"


def eff(d):
    """When the act takes effect, as the plain list says it: right away with an emergency clause (Ohio Constitution, Art.
    II, sec. 1d), else 90 days after it's filed with the Secretary of State, or on the day it gives."""
    s = " ".join(w for w, _ in d["tokens"])
    if re.search(r"declared to be an emergency measure", s):
        return "right away (an emergency measure)"
    m = re.search(r"\bThis act (?:takes|shall take) effect (on [A-Z]\w+ \d+, \d{4}|\w+ days after [^.]{5,60})\b", s)
    return m.group(1) if m else USUAL


OPENERS = [(r"This act is (?:hereby )?declared to be an emergency", "the emergency clause"),
           (r"The General Assembly, applying the principle stated|Section [\d.]+ of the Revised Code is presented in this act|"
            r"Sections? [\d.]+.{0,200}? (?:is|are) presented in this act", "a standard clause on other bills' changes"),
           (r"This act (?:takes|shall take) effect", "when it takes effect"),
           (r"(?:Sections?|The (?:amendment|enactment|repeal)|The provisions)\b.{0,300}? (?:takes?|shall take|applies|apply|"
            r"shall apply)\b", "when part of it takes effect"),
           (r"This act shall be known|This act may be cited", "the act's name"),
           (r"That (?:existing )?[Ss]ections?\b.{0,400}? (?:is|are) (?:hereby )?repealed", "a repeal"),
           (r"That [Ss]ections? .{3,300}? be (?:hereby )?(?:amended|enacted)", "changes an earlier act"),
           (r"(?:All items|Except as otherwise provided).{0,80} appropriat|All appropriation items", "an appropriation"),
           (r"The items? of law contained in this act|If any provision", "severability"),
           (r"The General Assembly (?:finds|hereby finds|declares)|It is the intent of the General Assembly",
            "the General Assembly's findings or intent")]


def about(kind, hd, parts, toks):
    """A section in words, beside its number in the list: "Section 4774.101 added (a new section of the Revised Code)",
    "Section 4773.10 added (amends the Revised Code)", "Section 3 added (the emergency clause)"."""
    word = toks[0][0]
    if word == "Sec+":
        return "a new section of the Revised Code" if kind != "c" else "Revised Code"
    if word == "Sec.":
        return C.amending(kind, "Revised Code" if kind == "c" else "the Revised Code", True)
    h = re.sub(r"^\(\w\) ", "", " ".join(hd.split()))
    for pat, say in OPENERS:
        if re.match(pat, h):
            return say
    words = [w for w in h.split() if not re.fullmatch(r"\(\w{1,4}\)", w)]
    return "“" + " ".join(words[:8]).rstrip(" …,;") + (" …”" if len(words) > 8 else "”")


about.more = True    # (the list says so when a section's changes aren't all in it)
about.whole = True   # (its tokens with the section's first two: New York's diff())


if __name__ == "__main__":
    vs = []
    for p in sys.argv[1:]:
        d = read(open(p, encoding="utf-8", errors="replace").read())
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

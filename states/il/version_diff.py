#!/usr/bin/env python3
"""An Illinois bill's versions as words and marks, for "What changed since it was introduced" (2026-12-05;
states/version_common.py, states/il/version_diffs.py, notes/version-diffs.md section 7).

The General Assembly's file repository keeps each bill's texts in /Legislation/<GA>/<HB|SB>/: the bill as introduced
(10400HB1697.htm), as the first house passed it ("eng", engrossed), as both houses passed it ("enr", enrolled), and
each amendment (House "ham001", Senate "sam002": the number is the amendment's, "House Committee Amendment No. 1",
"Senate Floor Amendment No. 2"). Each is a table with one row per printed line (line number, then the line): new law
underlined (<u>), current law the bill deletes struck (<strike>). Illinois doesn't mark what a version changed from the
one before, so the versions are compared word by word (New York's diff()), each as the law would read with it: the
struck current law is left out and the underline isn't kept (2026-12-05, the coordinator's review: kept, a word the bill changes, "Maintains" to
"maintains", read "Maintains maintains [Maintains]").

read() keeps the bill's body from "Be it enacted by the People of the State of Illinois, represented in the General
Assembly:" to its end (the page heads, "HB1697 Engrossed - 2 - LRB104 03541 RTM 13564 b", and the "INDEX / Statutes
amended in order of appearance" after it left out); the title is its "AN ACT concerning ..." line. An amendment that
"replaces everything after the enacting clause" is the whole bill's new text: read_amendment() keeps the quoted text
after "with the following:" (and the new title, when it replaces the title too), so a bill amended that way has a
version to compare even before it passes a house. An amendment of the other kind ("on page 3, line 7, by replacing ...")
is instructions, not a text: not read (the Legislative Reference Bureau's synopsis of it leads the list instead).

The bill's own sections start a line "Section 5." (and "Section 1-5." in a bill in Articles), in order; a compiled law
section inside one ("Sec. 2605-53. 9-1-1 system; sexual assault and sexual abuse.") becomes "§ 2605-53. ..." so New
York's diff() names the law section a change falls in.

Usage: python3 states/il/version_diff.py <10400HB1697.htm> <10400HB1697eng.htm> ...   (one bill's versions, oldest
first; an amendment file is read as one)
"""
import html, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.ny import version_diff as V  # noqa: E402

ROW = re.compile(r'<td class="number">(\d*)</td><td class="junk"></td><td class="xsl"[^>]*>(.*?)(?=</td>|<tr\b|</pre>|</table>)',
                 re.S | re.I)
TOK = re.compile(r"<(/?)(u|strike|s)\b[^>]*>|<[^>]+>|([^<]+)", re.I)
SECTION = re.compile(r"^Section (\d+[A-Z]?(?:-\d+[A-Z]?)?(?:\.\d+[A-Z]?)?)\.(?=\s|$)")
ENACT = re.compile(r"represented in the General Assembly:\s*$")
START = re.compile(r"(?:by replacing|replacing) everything after the enacting clause with the following:\s*$")
TITLE_NEW = re.compile(r"by replacing the title with the following:\s*$")


def rows(page):
    """The printed lines: [(cell, plain text, indented)], numbered rows only (the page heads have no number)."""
    out = []
    for num, cell in ROW.findall(page):
        if not num:
            continue
        indented = bool(re.match(r"\s*(?:<code>)?(?:&nbsp;){4}", cell))
        plain = " ".join(html.unescape(re.sub(r"<[^>]+>", "", cell)).replace("\xa0", " ").split())
        out.append((cell, plain, indented))
    return out


def marked(cell):
    """[(character, mark)] of a line: underlined "+", struck "-"; one space at its end."""
    chars, u, s = [], False, False
    for m in TOK.finditer(cell):
        if m.group(2):
            on = not m.group(1)
            if m.group(2).lower() == "u":
                u = on
            else:
                s = on
        elif m.group(3):
            mk = "-" if s else "+" if u else ""
            chars.extend((c, mk) for c in html.unescape(m.group(3)).replace("\xa0", " ").replace("\r", " "))
    chars.append((" ", ""))
    return chars


def section_key(n):
    return tuple(int(x) for x in re.findall(r"\d+", n))


def body_doc(title, lines):
    """{"title", "tokens", "sections"} from the body's lines [(cell, plain, indented)]."""
    toks, secs, last = [], [], ()
    for cell, plain, indented in lines:
        # (Current law the bill deletes, struck in print, is left out: each version reads as the law would read with it,
        # so a word the bill now changes shows once, struck or added, never also as a "[deleted]" copy beside it.)
        # (And new law's underline isn't kept either: "justified." that a version now underlines is the same word, not a
        # change.)
        # (The struck letters go before the words are made, so "delinquent" + struck "..." + "." stays "delinquent.")
        ws = [(w, "") for w, _ in C.words_of([(c, "") for c, m in marked(cell) if m != "-"])]
        # (A line that starts with the punctuation after struck lines, "delinquent" + struck lines + "." on the next line:
        # the punctuation goes back on its word.)
        # (And within a line: "this Section" + " " + struck "incarcerated" + "." is "this Section.")
        glued = []
        for w in ws:
            if glued and re.fullmatch(r"[.,;:)]+", w[0]):
                glued[-1] = (glued[-1][0] + w[0], "")
            else:
                glued.append(w)
        ws = glued
        if ws and toks and re.fullmatch(r"[.,;:)]+", ws[0][0]):
            toks[-1] = (toks[-1][0] + ws[0][0], "")
            ws = ws[1:]
        if not ws:
            continue
        m = SECTION.match(plain)
        if m and indented and section_key(m.group(1)) > last:
            last = section_key(m.group(1))
            secs.append((len(toks), m.group(1)))
            # (Its heading "Effective date." left out, so the section reads "This Act takes effect ...", as New York's
            # diff() knows an effective-date section.)
            if len(ws) > 4 and ws[2][0] == "Effective" and ws[3][0] == "date.":
                ws = ws[:2] + ws[4:]
        toks.extend(ws)
    toks = law_sections(toks)
    return C.doc(title, toks, secs)


def law_sections(toks):
    """"(20 ILCS 2605/2605-53)" "Sec. 2605-53." -> "§ 2605-53." (the law section's number and heading)."""
    out = list(toks)
    for k in range(len(out) - 1):
        w, m = out[k]
        if w == "Sec." and re.fullmatch(r"\d+[A-Za-z]?(?:[-.]\d+[A-Za-z]*)*\.", out[k + 1][0]):
            out[k] = ("§", m)
    return out


def title_of(lines):
    t = next((p for _, p, _ in lines if p.upper().startswith("AN ACT")), "")
    return re.sub(r"(?i)^AN ACT\s+", "", t).rstrip(".")


def read(page):
    """A bill's text (as introduced, engrossed or enrolled): {"title", "tokens", "sections"}."""
    rs = rows(page)
    start = next((k for k, (_, p, _) in enumerate(rs) if ENACT.search(p)), None)
    if start is None:
        return C.doc("", [], [])
    body = []
    for r in rs[start + 1:]:
        if r[1] in ("INDEX", "Statutes amended in order of appearance"):
            break
        body.append(r)
    return body_doc(title_of(rs[:start]), body)


def read_amendment(page, title=""):
    """An amendment that replaces everything after the enacting clause, as the bill's new text, or None (an amendment
    of instructions). title: the bill's title before it (kept unless the amendment replaces it too)."""
    rs = rows(page)
    # (The instruction runs over lines: "Amend House Bill 1611 by replacing" / "everything after the enacting clause
    # with the following:"; it comes within the first lines.)
    joined = lambda k: " ".join(p for _, p, _ in rs[max(0, k - 3):k + 1])
    start = next((k for k in range(min(len(rs), 40)) if START.search(joined(k))), None)
    if start is None:
        return None
    t = next((k for k in range(start) if TITLE_NEW.search(joined(k))), None)
    if t is not None:
        words = []
        for _, p, _ in rs[t + 1:start + 1]:
            if p.startswith("and by replacing") or p.startswith("; and by"):
                break
            words.append(p)
        new = re.split(r'";?\s*(?:and )?by replacing', " ".join(words))[0].strip(' ";')
        if new.upper().startswith("AN ACT"):
            title = re.sub(r"(?i)^AN ACT\s+", "", new).rstrip(".")
    body = list(rs[start + 1:])
    if not body:
        return None
    # The quoted text: its opening quote on the first line, its closing one ('".') at the end.
    c, p, ind = body[0]
    body[0] = (re.sub(r'^((?:\s|&nbsp;|<[^>]+>)*)(?:"|&quot;)', r"\1", c, count=1), p.lstrip('"'), ind)
    c, p, ind = body[-1]
    body[-1] = (re.sub(r'(?:"|&quot;)\.?((?:\s|<[^>]+>)*)$', r"\1", c), re.sub(r'"\.?$', "", p), ind)
    # (The first line starts at its quote, not an indent: "Section 1." there is the bill's first section.)
    body[0] = (body[0][0], body[0][1], True)
    d = body_doc(title, body)
    return d if d["tokens"] else None


# ---- The effective date and the sections' names ---------------------------------------------------------------------

USUAL = "on the usual date, most often the January 1 after it passes"


def eff(d):
    """When the act takes effect, as the plain list says it. A bill with no effective-date section takes effect on the
    date the Effective Date of Laws Act sets (5 ILCS 75/1: January 1 of the next year if passed before June 1, else
    June 1 of the next year)."""
    s = " ".join(w for w, m in d["tokens"] if m != "-")
    hits = list(re.finditer(r"(?<!of )\bThis Act takes effect (.+?)\.(?=\s|$)", s))
    if not hits:
        return USUAL
    t = " ".join(hits[-1].group(1).split())
    t = re.sub(r"^upon becoming law\b", "right away (when it becomes law)", t)
    t = re.sub(r"^immediately\b", "right away", t)
    if re.match(r"(?:on )?(?:January|February|March|April|May|June|July|August|September|October|November|December) \d", t):
        t = "on " + re.sub(r"^on ", "", t)
    t = re.sub(r",? except that .*$", ", with exceptions", t)
    return t if len(t) < 110 else t[:100].rsplit(" ", 1)[0] + " …"


OPENERS = [(r"This Act may be (?:referred to|cited) as|Short title\b", "the act's name"),
           (r"Purpose\b|Findings\b|Legislative (?:findings|intent|purpose)|The General Assembly finds", "the General Assembly's findings"),
           (r"Definitions?\b", "definitions"),
           (r"Severability\b|The provisions of this Act are severable", "severability"),
           (r"No acceleration or delay\b", "a standard clause on other bills' dates"),
           (r"No revival or extension\b", "a standard clause on repealed laws"),
           (r"Repealer\b|The following (?:Acts|laws|Sections) (?:are|is) repealed", "the laws it repeals"),
           (r"This Act takes effect", "When it takes effect"),
           (r"Appropriations?\b|The (?:sum|amount) of \$|The following named amounts", "an appropriation")]
ACT = r"((?:The )?[A-Z][^:;]{2,160}?)"   # a law's name, up to " is amended" ("The Unified Code of Corrections")


def about(kind, hd, parts, toks):
    """A bill section in words, from its opening: "The Illinois State Police Law of the Civil Administrative Code of
    Illinois is amended by changing Section 2605-53 as follows" -> "section 2605-53 of the Illinois State Police Law";
    "The Pharmacy Practice Act is amended by adding Section 43.5 as follows" -> "adds section 43.5 to the Pharmacy
    Practice Act"; a section of a new Act by its heading ("Licensing")."""
    h = " ".join(hd.split()).rstrip(" :.…")
    if V.EFF_HEAD.match(h):
        return "When it takes effect"
    for pat, say in OPENERS:
        if re.match(pat, h):
            return say
    m = re.match(ACT + r" is (?:hereby )?amended by (.+?)(?: as follows)?$", h)
    if m:
        law = m.group(1)
        law = re.sub(r"^The ", "the ", law)
        law = re.sub(r" of the Civil Administrative Code of Illinois$", "", law)
        rest = m.group(2)
        # ("by changing Sections 513b1, 513b2, and 513b3 and by adding Section 513b1.1", "by adding Article 20", "by
        # repealing Section 5")
        verbs = dict((v, cut_list(V.lower1(w).rstrip(" ,"))) for v, w in re.findall(
            r"(changing|adding|repealing) ((?:Sections?|Articles?|Parts?|Divisions?|Subdivisions?) .+?)(?=,? and by |,? by |$)", rest))
        if verbs.get("changing"):
            out = C.amending(kind, f"{verbs['changing']} of {law}", True)
            if verbs.get("adding"):
                out += f"; adds {verbs['adding']}"
            return out
        if verbs.get("adding"):
            return f"adds {verbs['adding']} to {law}"
        if verbs.get("repealing"):
            return f"repeals {verbs['repealing']} of {law}"
        return C.amending(kind, law, True)
    m = re.match(ACT + r" is (?:hereby )?repealed", h)
    if m:
        return "repeals " + re.sub(r"^The ", "the ", m.group(1))
    # A section of a new Act: its heading ("Section 10. Licensing. ...").
    m = re.match(r"([A-Z][^.]{1,60})\.(?:\s|$)", h)
    if m and len(m.group(1).split()) <= 8:
        return "“" + m.group(1) + "”"
    return "“" + " ".join(h.split()[:8]) + (" …”" if len(h.split()) > 8 else "”")


def cut_list(s):
    """"sections 5, 10, 15, 20 and 25" -> "sections 5, 10 and 3 more"."""
    m = re.match(r"(sections?|articles?) (.+)$", s)
    if not m:
        return s
    items = [x for x in re.split(r",\s*(?:and\s+)?|\s+and\s+", m.group(2)) if x]
    if len(items) <= 3:
        return s
    return f"{m.group(1)} {items[0]}, {items[1]} and {len(items) - 2} more"


if __name__ == "__main__":
    vs, prev = [], ""
    for p in sys.argv[1:]:
        page = open(p, encoding="utf-8", errors="replace").read()
        d = read_amendment(page, prev) if re.search(r"[hs]am\d+\.htm$", p) else read(page)
        if not d:
            print(f"{p}: not a whole text")
            continue
        prev = d["title"]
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

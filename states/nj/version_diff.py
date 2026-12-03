#!/usr/bin/env python3
"""A New Jersey bill's versions as words and marks, for "What changed since it was introduced" (2026-12-03;
states/version_common.py, states/nj/version_diffs.py, notes/version-diffs.md section 7).

Each version is a page on pub.njleg.gov (the bill as introduced, A3258_I1.HTM; each reprint, _R1, _R2 ...; a committee
substitute, _U1): new law underlined, current law the bill deletes in bold brackets. A reprint also marks what each
amendment changed: the amended words between superscript numbers ("¹" for the first reprint's amendments, "²" for the
second's ...), the words an amendment took out still printed there in bold brackets (¹[80]¹ 200¹: "80" taken out, "200"
put in). read() keeps the version as it now reads: words an amendment took out are dropped, the rest marked as the bill
marks them against current law ("+" new, "-" taken out of current law). The versions are then compared word by word
(New York's diff()), which also catches what the marks don't (a whole substitute).

read() keeps the title ("An Act concerning ...") and the body from "Be It Enacted" to the sponsor's "STATEMENT" (only the
bill as introduced has one). Bill sections are the numbered paragraphs ("1.", "2." ...) in order, outside the text of a
law section the bill amends (from "is amended to read as follows:" to its "(cf: P.L.2021, c.16, s.1)").

The committee's statement on a reprint ends with "COMMITTEE AMENDMENTS:", the committee's own account of its
amendments (the floor's statement, "Senate Floor Amendments", says the same of a floor's): amendments() takes it.

Usage: python3 states/nj/version_diff.py <A3258_I1.HTM> <A3258_R1.HTM> ...   (one bill's versions, oldest first)
"""
import html, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.ny import version_diff as V  # noqa: E402

TOK = re.compile(r"<(/?)(b|u|sup)\b[^>]*>|<(/?)p\b[^>]*>|<br\b[^>]*>|<[^>]+>|([^<]+)", re.I)


def paragraphs(page):
    """The page's paragraphs, each [(character, mark)]: words an amendment took out dropped; "-" for current law the
    bill deletes (bold brackets outside an amendment's marks), "+" for underlined words."""
    page = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", "", page)
    out, cur = [], []
    bold = under = 0
    sup, sup_text, regions, brackets = False, "", set(), []
    for m in TOK.finditer(page):
        if m.group(2):
            t, close = m.group(2).lower(), bool(m.group(1))
            if t == "b":
                bold = max(0, bold - 1) if close else bold + 1
            elif t == "u":
                under = max(0, under - 1) if close else under + 1
            elif not close:
                sup, sup_text = True, ""
            else:
                sup = False
                n = sup_text.strip()
                if n.isdigit():
                    regions ^= {n}
        elif m.group(3) is not None or m.group(0).lower().startswith("<br"):
            if cur:
                out.append(cur)
            cur = []
        elif m.group(4) is not None:
            t = html.unescape(m.group(4)).replace("\xa0", " ").replace("\r", " ").replace("\n", " ")
            if sup:
                sup_text += t
                continue
            for c in t:
                if bold and c == "[":
                    brackets.append("amend" if regions else "law")
                    continue
                if bold and c == "]" and brackets:
                    brackets.pop()
                    continue
                if "amend" in brackets:
                    continue
                cur.append((c, "-" if brackets else "+" if under else ""))
    if cur:
        out.append(cur)
    return [p for p in out if "".join(c for c, _ in p).strip()]


def text(p):
    return " ".join("".join(c for c, mk in p if mk != "-").split())


def read(page):
    """A version: {"title", "tokens", "sections"} (states/version_common.py)."""
    ps = paragraphs(page)
    start = next((k for k, p in enumerate(ps) if re.match(r"Be It Enacted by the Senate and General Assembly", text(p), re.I)), None)
    if start is None:
        return C.doc("", [], [])
    act = next((k for k in range(start - 1, -1, -1) if re.match(r"An Act\b", text(ps[k]))), None)
    title = re.sub(r"^An Act\s*", "", text(ps[act])).rstrip(".") if act is not None else ""
    toks, secs, nxt, quoting = [], [], 1, False
    for p in ps[start + 1:]:
        t = text(p)
        if t.upper() in ("STATEMENT", "STATEMENTS") or re.match(r"(?:EXPLANATION|Matter enclosed in)\b", t):
            break
        ws = C.words_of(p)
        if not ws:
            continue
        if quoting:
            if re.match(r"\(cf:", t):
                quoting = False
        elif ws[0][0] == f"{nxt}." and ws[0][1] != "-":
            secs.append((len(toks), str(nxt)))
            toks.append(("Section", ""))
            nxt += 1
        toks.extend(ws)
        if re.search(r"(?:is|are) (?:hereby )?amended to read as follows:?$", t) and not re.match(r"\(cf:", t):
            quoting = True
    return C.doc(title, toks, secs)


NUMS = {"30th": 30, "60th": 60, "90th": 90, "120th": 120, "180th": 180, "thirtieth": 30, "sixtieth": 60, "ninetieth": 90,
        "120th": 120, "one hundred twentieth": 120, "one hundred eightieth": 180, "180th": 180, "365th": 365}


def eff(d):
    """When the act takes effect, as the plain list says it."""
    s = " ".join(w for w, m in d["tokens"] if m != "-")
    # ("This act" or ", this act", not "Section 3 of this act shall take effect upon ...")
    hits = list(re.finditer(r"(?<!of )\b[Tt]his act shall take effect (.+?)(?:\.(?=\s|$)|;)", s))
    if not hits:
        return None
    t = " ".join(hits[-1].group(1).split())
    t = re.split(r",? (?:except that|but|and shall (?:apply|expire)|provided)\b", t)[0]
    if t == "immediately":
        return "right away"
    m = re.match(r"on the (.+?) day (?:next )?(?:following|after) (?:the date of )?enactment$", t)
    if m and m.group(1) in NUMS:
        return f"{NUMS[m.group(1)]} days after it becomes law"
    m = re.match(r"on the first day of the ([\w-]+) (?:full )?(?:calendar )?month (?:next )?following (?:the date of )?enactment$", t)
    if m:
        return f"on the first day of the {m.group(1)} month after it becomes law"
    m = re.match(r"on the ([\w-]+) month (?:next )?following (?:the date of )?enactment$", t)
    if m:
        return f"in the {m.group(1)} month after it becomes law"
    t = re.sub(r"(?:following|after) (?:the date of )?enactment", "after it becomes law", t)
    return t if len(t) < 110 else t[:100].rsplit(" ", 1)[0] + " …"


OPENERS = [(r"The Legislature (?:hereby )?finds", "the Legislature's findings"),
           (r"It is the intent of the Legislature", "the Legislature's intent"),
           (r"This act shall be known|This act may be cited", "the act's name"),
           (r"There is (?:hereby )?appropriated|There are (?:hereby )?appropriated", "an appropriation"),
           (r"The following (?:sections|section) (?:are|is) (?:hereby )?repealed|.{0,120}(?:is|are) (?:hereby )?repealed\b", "the laws it repeals"),
           (r"The provisions of this act shall be severable|If any (?:clause|provision)", "severability"),
           (r"This act shall take effect", "When it takes effect")]


def about(kind, hd, parts, toks):
    """A bill section in words: "Section 3 of P.L.2018, c.33 (C.5:12A-12) is amended to read as follows" -> "section 3
    of P.L.2018, c.33"; "N.J.S.40A:9-49 is amended" -> "N.J.S.40A:9-49"; a new section by its opening words."""
    h = re.sub(r"^\((?:New section|New Section)\)\s*", "", " ".join(hd.split())).rstrip(" :.…")
    for pat, say in OPENERS:
        if re.match(pat, h):
            return say
    m = re.match(r"(.+?) (?:is|are) (?:hereby )?(amended and supplemented|amended)\b", h)
    if m:
        what = re.sub(r"\s*\(C\.[^)]*\)", "", m.group(1))
        what = re.sub(r",? as (?:amended|added|supplemented) by .*$", "", what)
        return C.amending(kind, V.lower1(what.strip(" ,")), True)
    return "“" + " ".join(h.split()[:8]) + (" …”" if len(h.split()) > 8 else "”")


def statement_text(page):
    t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style|head)\b.*?</\1>", "", page)))
    return " ".join(t.replace("\xa0", " ").split())


def amendments(page):
    """A committee's (or a floor's) statement's account of its amendments: the words after "COMMITTEE AMENDMENTS:"
    (or "SENATE AMENDMENTS:" ...), up to about two sentences; a floor statement's whole text; or None."""
    t = statement_text(page)
    m = re.search(r"\b(?:COMMITTEE|SENATE|ASSEMBLY|FLOOR) AMENDMENTS\s*:\s*", t)
    if m:
        body = t[m.end():]
    else:
        m = re.search(r"\bDATED:\s*[A-Z]+ \d{1,2}, \d{4}\s*", t)
        if not m or not re.search(r"(?i)floor amendments", t[:m.start()]):
            return None
        body = t[m.end():]
    body = re.sub(r"\s[A-Z][A-Z ,'&/-]{6,}:\s.*$", "", body)   # (the next heading: "FISCAL IMPACT:")
    body = re.sub(r"\s[·§•]\s(?=[a-z(])", " ", body)          # (bullets: "to: · allow ...; · clarify ...")
    body = re.sub(r"\s*(?:This bill was pre-filed|As (?:reported|amended), (?:this|the) bill includes the changes required by technical review).*$", "", body)
    body = body.strip()
    if len(body) < 20 or re.match(r"(?i)none\b", body):
        return None
    return C.tidy(body)


def committee_of(page):
    """The committee that wrote a statement ("Assembly Health Committee"), or ""."""
    t = statement_text(page)[:600]
    m = re.search(r"\b((?:SENATE|ASSEMBLY|JOINT) [A-Z ,'&]+?COMMITTEE)\b", t)
    if not m:
        return ""
    return re.sub(r" (And|The|Of|On|For) ", lambda x: " " + x.group(1).lower() + " ", m.group(1).title()).replace("'S ", "'s ")


if __name__ == "__main__":
    vs = [(os.path.basename(p), "", read(open(p, encoding="cp1252", errors="replace").read())) for p in sys.argv[1:]]
    rec = C.record(vs, eff, about)
    if not rec:
        print("no changes")
        sys.exit()
    for s in rec["steps"]:
        print(f"step {s['v']}: {s['l']}")
        for t in s["s"]:
            print("   •", t)
    print("all:")
    for t in rec["all"]["s"]:
        print("   •", t)

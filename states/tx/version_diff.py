#!/usr/bin/env python3
"""A Texas bill's versions as words and marks, for "What changed since it was introduced" (2026-12-03;
states/version_common.py, states/tx/version_diffs.py, notes/version-diffs.md section 7).

Each version is on the Legislature's FTP site (billtext/HTML/.../HB00045I.HTM: I introduced, H the House committee's
report, E engrossed, S the Senate committee's report, F enrolled), a table with one row per printed line, as
states/tx/billtext.py reads it: new law underlined (<u>), current law the bill deletes struck and bracketed
("[<s>...</s>]"). Texas doesn't mark what a version changed from the one before, so the versions are compared word by
word (New York's diff()). read() keeps the title ("relating to ...") and the body from "BE IT ENACTED" to the end (an
enrolled bill's certificates and signature lines left out; the page heads, "H.B. No. 45" set right, too). The bill's
sections start "SECTION 1."; a code section inside one ("Sec. 11.145. INCOME-PRODUCING TANGIBLE PERSONAL PROPERTY.")
becomes "§ 11.145. Income-producing tangible personal property." so New York's diff() names the code section a change
falls in.

The House committee's bill analysis of a committee substitute has a "COMPARISON OF INTRODUCED AND SUBSTITUTE" (or "...
OF SENATE ENGROSSED AND SUBSTITUTE") section, the Legislative Council's own account of what the substitute changed:
comparison() takes it, without its standard opening sentence.

Usage: python3 states/tx/version_diff.py <HB00045I.HTM> <HB00045H.HTM> ...   (one bill's versions, oldest first)
"""
import html, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.ny import version_diff as V  # noqa: E402

ROW = re.compile(r'<td width="615"([^>]*)>(.*?)</td>', re.S | re.I)
SECTION = re.compile(r"^SECTION\s+(\d+[A-Z]?(?:\.\d+[A-Z]?)*)\.(?!\d)")
END = re.compile(r"^(?:I (?:hereby )?certify that|_{6,}|President of the Senate|Speaker of the House|APPROVED:|FILED IN THE OFFICE)")
TOK = re.compile(r"<(/?)(u|s)\b[^>]*>|<[^>]+>|([^<]+)", re.I)


def rows(page):
    """The printed lines: [(text with tags, plain text)], page heads (set right) left out."""
    out = []
    for attrs, cell in ROW.findall(page):
        if 'align="right"' in attrs.lower():
            continue
        plain = html.unescape(re.sub(r"<[^>]+>", "", cell)).replace("\xa0", " ").strip()
        out.append((cell, plain))
    return out


def marked(cells):
    """[(character, mark)] of the lines, one space between lines; "[" and "]" around struck words dropped."""
    chars = []
    for cell in cells:
        cell = re.sub(r"\[(\s*<s>)", r" \1", cell, flags=re.I)
        cell = re.sub(r"(</s>\s*)\]", r"\1 ", cell, flags=re.I)
        u = s = False
        for m in TOK.finditer(cell):
            if m.group(2):
                on = not m.group(1)
                if m.group(2).lower() == "u":
                    u = on
                else:
                    s = on
            elif m.group(3):
                mk = "-" if s else "+" if u else ""
                chars.extend((c, mk) for c in html.unescape(m.group(3)).replace("\xa0", " "))
        chars.append((" ", ""))
    return chars


def heading_case(toks):
    """"Sec. 11.145. INCOME-PRODUCING TANGIBLE PERSONAL PROPERTY." -> "§ 11.145. Income-producing tangible personal
    property." (the code section's number and heading, as New York's diff() names where a change falls)."""
    out = list(toks)
    for k in range(len(out) - 1):
        w, m = out[k]
        if w in ("Sec.", "Art.") and re.fullmatch(r"\d+[A-Z]?(?:\.\d+[A-Za-z]*)*\.", out[k + 1][0]):
            out[k] = ("§", m)
            first = True
            for j in range(k + 2, min(len(out), k + 30)):
                t, mj = out[j]
                letters = re.sub(r"[^A-Za-z]", "", t)
                if not letters or letters != letters.upper():
                    break
                out[j] = ((t[:1] + t[1:].lower()) if first else t.lower(), mj)
                first = False
                if t.endswith("."):
                    break
    return out


def read(page):
    """A version: {"title", "tokens", "sections"} (states/version_common.py)."""
    rs = rows(page)
    start = next((k for k, (_, p) in enumerate(rs) if p.upper().startswith("BE IT ENACTED")), None)
    if start is None:
        return C.doc("", [], [])
    act = next((k for k, (_, p) in enumerate(rs[:start]) if p.upper() == "AN ACT"), -1)
    title = " ".join(p for _, p in rs[act + 1:start] if p)
    body, starts = [], []
    for cell, plain in rs[start + 1:]:
        if END.match(plain):
            break
        if SECTION.match(plain):
            starts.append(len(body))
        body.append(cell)
    # The words, and where each bill section starts (the line it starts on: its first word).
    toks, secs = [], []
    for k, cell in enumerate(body):
        if k in starts:
            ws = C.words_of(marked([cell]))
            secs.append((len(toks), SECTION.match(" ".join(w for w, _ in ws)).group(1)))
            toks.extend(ws)
        else:
            toks.extend(C.words_of(marked([cell])))
    # (A line's words are read alone, so a word broken across lines would be two: Texas breaks lines only at spaces.)
    toks = heading_case(toks)
    # ("* * * * *" ends a committee report's text.)
    while toks and set(toks[-1][0]) <= set("*"):
        toks.pop()
    return C.doc(" ".join(title.split()).rstrip("."), toks, secs)


# ---- The effective date and the sections' names ---------------------------------------------------------------------

def eff(d):
    """The act's effective date, as the plain list says it ("on September 1, 2025"; "right away with a two-thirds vote,
    else on September 1, 2025"), or None."""
    s = " ".join(w for w, m in d["tokens"] if m != "-")
    hits = list(re.finditer(r"(?:(necessary for immediate effect, )|(?<!of )\b)[Tt]his Act takes effect (.+?)(?:\.(?=\s|$)|$)", s))
    if not hits:
        return None
    last = hits[-1]
    two = lambda t: t.startswith("immediately if") and "two-thirds" in t
    if last.group(1) and len(hits) > 1 and two(hits[-2].group(2)):
        return "right away with a two-thirds vote in each house, else " + plain_day(last.group(2))
    if two(last.group(2)):
        return "right away with a two-thirds vote in each house"
    return plain_day(last.group(2))


def plain_day(t):
    t = " ".join(t.split()).rstrip(".")
    vote = re.search(r",? but only if the constitutional amendment", t)
    t = re.split(r",? but only if\b", t)[0]
    t = re.sub(r"^on the 91st day after the last day of the legislative session$", "91 days after the session ends", t)
    t = re.sub(r"^immediately$", "right away", t)
    if re.match(r"(?:January|February|March|April|May|June|July|August|September|October|November|December) \d", t):
        t = "on " + t
    if vote:
        t += ", if the voters approve the constitutional amendment it depends on"
    return t if len(t) < 110 else t[:100].rsplit(" ", 1)[0] + " …"


CODE = (r"((?:[A-Z][A-Za-z&'.-]* (?:and )?)*?(?:Code(?: of Criminal Procedure)?|Texas Constitution|"
        r"Revised Statutes|General Appropriations Act))")
OPENERS = [(r"The changes? in law made by this Act|This Act applies|The changes made by this Act|"
            r".{0,120}?, as (?:added|amended)(?: or added)? by this Act, (?:applies|apply)", "which cases the new law applies to"),
           (r"The legislature finds", "the Legislature's findings"),
           (r"It is the intent of the legislature", "the Legislature's intent"),
           (r"As soon as practicable after the effective date of this Act|Not later than .{0,40}after the effective date",
            "what must be done once it takes effect"),
           (r"If any provision of this Act|The provisions of this Act are severable", "severability"),
           (r"This Act shall be known|This Act may be cited", "the act's name"),
           (r"The following (?:provisions|laws|sections) are repealed", "the laws it repeals")]


def about(kind, hd, parts, toks):
    """A bill section in words, from its opening: "Section 11.145, Tax Code, is amended to read as follows" -> "section
    11.145 of the Tax Code"; "Chapter 402, Government Code, is amended by adding Section 402.0281" -> "adds section
    402.0281 to the Government Code"; a section that amends nothing by its opening words."""
    h = " ".join(hd.split()).rstrip(" :.…")
    if V.EFF_HEAD.match(h):
        return "When it takes effect"
    for pat, say in OPENERS:
        if re.match(pat, h):
            return say
    m = re.match(r"(.+?),? (?:is|are) (?:hereby )?(amended|repealed|reenacted|transferred|redesignated|added)\b(.*)$", h)
    if not m:
        return "“" + " ".join(h.split()[:8]) + (" …”" if len(h.split()) > 8 else "”")
    what, verb, rest = m.group(1), m.group(2), m.group(3)
    code = re.search(r",? " + CODE + r"(?=,|$)", what)
    if code:
        what = what[:code.start()]
        code = code.group(1)
    what = re.sub(r",? as (?:added|amended|redesignated|effective)\b.*$", "", what).strip(" ,")
    what = re.sub(r"\b(Chapter|Subchapter|Section|Sections|Article|Title|Subtitle|Subsection)\b", lambda x: x.group(1).lower(), what)
    add = re.match(r" by adding (.+?)(?: and \w+ing\b.*)?(?:,)? to read as follows", rest)
    of = f" of the {code}" if code else ""
    if verb == "amended" and add:
        added = V.lower1(add.group(1))
        # ("Section 325.011, Government Code, is amended by adding Subsections (d) and (e)" -> "adds subsections (d) and
        # (e) to section 325.011 of the Government Code"; "Chapter 402 ... by adding Section 402.0281" names the chapter.)
        return f"adds {added} to {what}{of}"
    lead = {"repealed": "repeals ", "transferred": "moves ", "redesignated": "renames "}.get(verb, "")
    return C.amending(kind, f"{lead}{what}{of}", not lead)


# ---- The House committee's account of its substitute ----------------------------------------------------------------

def comparison_part(page):
    """The analysis's text from its "COMPARISON OF ..." heading on (what version_diffs.py keeps, so a change to
    comparison() needs no new reading), or ""."""
    t = html.unescape(re.sub(r"<[^>]+>", " ", page)).replace("\xa0", " ").replace("\ufffd", " ")
    t = " ".join(t.split())
    m = re.search(r"COMPARISON OF (?:THE )?[A-Z ]{3,30}? AND (?:COMMITTEE )?SUBSTITUTE", t)
    return t[m.start():m.start() + 6000] if m else ""


def comparison(page):
    """The bill analysis's "COMPARISON OF INTRODUCED AND SUBSTITUTE" (or "OF SENATE ENGROSSED AND SUBSTITUTE"), up to
    about two sentences, or None. page: the analysis, or comparison_part()'s text."""
    t = html.unescape(re.sub(r"<[^>]+>", " ", page)).replace("\xa0", " ").replace("\ufffd", " ")
    t = " ".join(t.split())
    m = re.search(r"COMPARISON OF (?:THE )?[A-Z ]{3,30}? AND (?:COMMITTEE )?SUBSTITUTE\s*", t)
    if not m:
        return None
    body = t[m.end():]
    nxt = re.search(r"\s(?:[A-Z][A-Z,'&/-]+ ){2,}(?=[A-Z][a-z])", body)
    if nxt and nxt.start() > 40:
        body = body[:nxt.start()]
    # ("While C.S.H.B. 45 may differ from the introduced in minor or nonsubstantive ways, the following summarizes the
    # substantial differences between the introduced and committee substitute versions of the bill.")
    body = re.sub(r"^While .{0,60}? may differ from the .{0,400}?versions? of the bill\.\s*", "", body)
    body = body.strip(" •")
    body = re.sub(r"\s*[•·§]\s*", "; ", body)
    body = re.sub(r":\s*;\s*", ": ", body)
    if len(body) < 30:
        return None
    return C.tidy(body[:1].upper() + body[1:])


if __name__ == "__main__":
    vs = [(os.path.basename(p)[-5], "", read(open(p, encoding="utf-8", errors="replace").read())) for p in sys.argv[1:]]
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

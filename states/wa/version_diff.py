#!/usr/bin/env python3
"""A Washington bill's versions as words and marks, for "What changed since it was introduced" (2026-12-03;
states/version_common.py, states/wa/version_diffs.py, notes/version-diffs.md section 7).

Each version (the original bill, substitutes "1015-S", "1015-S2", engrossed "1015-S.E", as passed by the Legislature
"1015-S.PL") is a page at lawfilesext.leg.wa.gov (the web services' "Bills" documents): new law underlined, current law
the bill deletes struck and in double parentheses ("((<span line-through>...</span>))"). Washington doesn't mark what
a version changed from the one before, so the versions are compared word by word (New York's diff()). read() keeps the
title's subject ("Relating to ...", without its list of RCW sections, which changes with every section added) and the
body from "BE IT ENACTED" to "--- END ---"; each "<!-- field: BeginningSection -->" starts a bill section ("Sec. 1.",
its "NEW SECTION." label left out).

The staff's bill reports say what a substitute changed: the House's "Compared to Original Bill:" (or "Compared to
Substitute Bill:" for a second substitute), the Senate's "EFFECT OF CHANGES MADE BY ... COMMITTEE (Recommended
Substitute):". report_changes() takes them.

Usage: python3 states/wa/version_diff.py <1015.htm> <1015-S.htm> ...   (one bill's versions, oldest first)
"""
import html, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.ny import version_diff as V  # noqa: E402

TOK = re.compile(r'<span style="text-decoration:(line-through|underline);?">|<(span|/span|div|/div|br)\b[^>]*>|<[^>]+>|([^<]+)', re.I)


def marked(part):
    """[(character, mark)] of a piece of the page: struck "-", underlined "+"; the "((" and "))" around struck words
    dropped."""
    chars, stack, after_strike = [], [], False
    for m in TOK.finditer(part):
        if m.group(1):
            stack.append(m.group(1).lower())
        elif m.group(2):
            t = m.group(2).lower()
            if t == "span":
                stack.append("")
            elif t == "/span":
                after_strike = bool(stack) and stack.pop() == "line-through"
                continue
            else:
                chars.append((" ", ""))
        elif m.group(3) is not None:
            t = html.unescape(m.group(3)).replace("\xa0", " ")
            if after_strike:
                t = re.sub(r"^\s*\)\)", " ", t)
            mk = "-" if "line-through" in stack else "+" if "underline" in stack else ""
            if not mk:
                t = re.sub(r"\(\(\s*$", " ", t)
            chars.extend((c, mk) for c in t)
        after_strike = False
    return chars


def read(page):
    """A version: {"title", "tokens", "sections"} (states/version_common.py)."""
    page = page.replace("\r", " ").replace("\n", " ")
    t = re.search(r"<!-- field: CaptionsTitles -->(.*?)<!-- field: -->", page, re.S)
    title = " ".join(html.unescape(re.sub(r"<[^>]+>", "", t.group(1))).split()) if t else ""
    title = re.sub(r"^AN ACT\s+", "", title).split(";")[0].rstrip(".")
    start = re.search(r"BE IT ENACTED BY THE (?:LEGISLATURE|PEOPLE) OF THE STATE OF WASHINGTON:?", page)
    if not start:
        return C.doc(title, [], [])
    body = page[start.end():]
    end = body.find("--- END ---")
    if end >= 0:
        body = body[:end]
    toks, secs = [], []
    for k, part in enumerate(body.split("<!-- field: BeginningSection -->")):
        ws = C.words_of(marked(part))
        if k:
            while ws and ws[0][0].rstrip(".").upper() in ("NEW", "SECTION"):
                ws.pop(0)
            if len(ws) >= 2 and ws[0][0] == "Sec." and re.fullmatch(r"\d+[A-Z]?\.", ws[1][0]):
                secs.append((len(toks), ws[1][0].rstrip(".")))
        toks.extend(ws)
    while toks and toks[-1][0] in ("---", "END"):
        toks.pop()
    return C.doc(title, toks, secs)


def eff(d):
    """When the act takes effect, as the plain list says it; Washington's laws take effect 90 days after the session
    that passed them ends unless the act says otherwise."""
    s = " ".join(w for w, m in d["tokens"] if m != "-")
    if re.search(r"necessary for the immediate preservation of the public peace, health, or safety", s):
        return "right away (an emergency clause)"
    # ("This act", not "Section 1 of this act takes effect ...")
    hits = list(re.finditer(r"(?<!of )\b[Tt]his act takes effect (.+?)\.(?=\s|$)", s))
    if hits:
        t = hits[-1].group(1)
        if re.match(r"(?:January|February|March|April|May|June|July|August|September|October|November|December) \d", t):
            t = "on " + t
        return t if len(t) < 110 else t[:100].rsplit(" ", 1)[0] + " …"
    return "90 days after the session ends"


OPENERS = [(r"The legislature (?:hereby )?(?:finds|recognizes|declares)", "the Legislature's findings"),
           (r"It is the intent of the legislature|The legislature intends", "the Legislature's intent"),
           (r"If any provision of this act", "severability"),
           (r"This act (?:may be known|shall be known|may be cited)", "the act's name"),
           (r"The sum of|There is (?:hereby )?appropriated|Appropriations", "an appropriation"),
           (r"This act is necessary for the immediate preservation|This act takes effect", "When it takes effect"),
           (r"This act expires|.{0,80}\bexpires? (?:on )?(?:January|February|March|April|May|June|July|August|September|"
            r"October|November|December|June 30|July 1)", "when it expires"),
           (r"The following acts or parts of acts", "the laws it repeals"),
           (r"Sections? .{0,60} of this act (?:constitute|are each added|is added)", "where its new sections go in the RCW")]


def about(kind, hd, parts, toks):
    """A bill section in words: "RCW 59.12.040 and 2021 c 115 s 14 are each amended to read as follows" -> "RCW
    59.12.040"; "A new section is added to chapter 19.27A RCW to read as follows" -> "adds a section to chapter 19.27A
    RCW"; else by its opening words."""
    h = " ".join(hd.split()).rstrip(" :.…")
    for pat, say in OPENERS:
        if re.match(pat, h):
            return say
    m = re.match(r"(?:A|Two|Three|Four|Five|\w+) new (sections?|chapters?) (?:is|are) (?:each )?added to (.+?)(?: to read as follows| as follows|$)", h)
    if m:
        return f"adds {'a ' + m.group(1) if not m.group(1).endswith('s') else 'new ' + m.group(1)} to {m.group(2)}"
    m = re.match(r"(RCW [\d.A-Za-z]+(?:,? (?:and )?(?:RCW )?[\d.A-Za-z]+)*?)(?:,? and \d{4} c \d+.*?)? (?:is|are)(?: each)? "
                 r"(?:hereby )?(amended|repealed|recodified|decodified)", h)
    if m:
        cites = re.findall(r"\d+\.\d+[A-Z]?\.\d+[A-Za-z]*", m.group(1))
        what = "RCW " + cites[0] + (f" and {len(cites) - 1} more" if len(cites) > 1 else "") if cites else m.group(1)
        lead = {"repealed": "repeals ", "recodified": "moves ", "decodified": "decodifies "}.get(m.group(2), "")
        return C.amending(kind, lead + what, not lead)
    m = re.match(r"(\d{4} c \d+ s \d+[^ ]*)(?: \(uncodified\))? (?:is|are) (?:each )?(?:hereby )?(amended|repealed)", h)
    if m:
        return C.amending(kind, ("repeals " if m.group(2) == "repealed" else "") + f"section {m.group(1)} of the session laws",
                          m.group(2) != "repealed")
    return "“" + " ".join(h.split()[:8]) + (" …”" if len(h.split()) > 8 else "”")


# ---- The staff's account of a substitute ---------------------------------------------------------------------------

ORD = {"original": 1, "substitute": 2, "second substitute": 3, "third substitute": 4, "fourth substitute": 5}
NEXT = re.compile(r"\s(?:Appropriation|Fiscal Note|Effective Date|Staff Summary of Public Testimony|Persons Testifying|"
                  r"Votes on Final Passage|EFFECT OF|Compared to|SENATE COMMITTEE|HOUSE COMMITTEE|Background|"
                  r"Summary of|Minority Report|Majority Report|Persons Signed In|Other Signers)\b")


def report_text(page):
    t = html.unescape(re.sub(r"<[^>]+>", " ", page)).replace("\xa0", " ")
    return " ".join(t.split())


def report_part(page):
    """The report's text from its first "Compared to ... Bill:" or "EFFECT OF CHANGES MADE BY" on (what
    version_diffs.py keeps, so a change to report_changes() needs no new reading), or ""."""
    t = report_text(page)
    m = re.search(r"Compared to (?:the )?(?:(?:Second |Third |Fourth )?Substitute|Original) Bill\s*:|EFFECT OF CHANGES MADE BY", t, re.I)
    return t[m.start():m.start() + 12000] if m else ""


def report_changes(page, house):
    """What a bill report says a substitute changed: [(which substitute: 1 the first, 2 the second ..., words)]. house:
    "H" reads the House's "Compared to Original Bill:" ("Compared to Substitute Bill:" is the second substitute's),
    "S" the Senate's "EFFECT OF CHANGES MADE BY ... (Recommended Substitute):"."""
    t = report_text(page)
    out = []
    if house == "H":
        for m in re.finditer(r"Compared to (?:the )?((?:Second |Third |Fourth )?Substitute|Original) Bill\s*:\s*", t, re.I):
            k = ORD.get(m.group(1).lower())
            body = t[m.end():]
            n = NEXT.search(body)
            body = body[:n.start()] if n else body[:1500]
            if k and len(body) > 25:
                out.append((k, C.tidy(re.sub(r"\s*•\s*", " ", body))))
    else:
        # ("EFFECT OF CHANGES MADE BY LAW & JUSTICE COMMITTEE (First Substitute):", older reports "(Recommended
        # Substitute)", "(Recommended Second Substitute)")
        for m in re.finditer(r"EFFECT OF CHANGES MADE BY [^:(]*?\((?:Recommended )?((?:First |Second |Third |Fourth )?Substitute)\)\s*:\s*", t, re.I):
            k = {"substitute": 2, "first substitute": 2}.get(m.group(1).lower()) or ORD.get(m.group(1).lower())
            body = t[m.end():]
            n = NEXT.search(body)
            body = body[:n.start()] if n else body[:1500]
            # (Bullets, each a sentence of its own: "• Removes ... • Requires ...")
            body = re.sub(r"\s*•\s*", " ", body).strip()
            if k and len(body) > 25:
                out.append((k - 1, C.tidy(body)))   # ("Substitute" is the first one)
    return out


if __name__ == "__main__":
    vs = [(os.path.basename(p), "", read(open(p, encoding="utf-8-sig", errors="replace").read())) for p in sys.argv[1:]]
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

#!/usr/bin/env python3
""""What it does" for Georgia bills with no Daily Report summary: a lead quoted from the bill's own text
(states/billtext_lead.py; no AI), as Arkansas's (states/ar/billtext.py). states/ga/NOTES.md, "What it does from the
bill's text" (2026-12-03).

Which bills: general bills and constitutional amendments of the sessions shown that the House Budget and Research
Office's Daily Report never summarized (convert.py's staff_summaries(): it covers only bills that reached the House floor
or a House committee's agenda), local bills left out (one city or county: the official title says it all). Until now
those showed only the official title's "so as to ..." clauses; that stays, as the bill's summary, beside the lead.

Where: the bill's latest version, the PDF the Legislation service lists (LatestVersion's Url,
https://www.legis.ga.gov/api/legislation/document/20252026/245195; www.legis.ga.gov has no robots.txt: /robots.txt
answers with the site's page), read directly or, when the server doesn't answer GitHub's runners, through the
state-ga-relay Worker (daily.py's get(), 2 seconds apart; the Worker allows /api/legislation/document/<library>/<id> as
well as /api/document/ since 2026-12-03). A bill is read again only when its latest version changes (a committee
substitute). Kept in data/ga/<session>/leads.json: {bill: {"v": version id, "first": it's the first version, "sections"
or "ballot"}}. At most 10 minutes a run, the current session first.

The text. A PDF of numbered lines (pdftotext -layout): the long title, "BE IT ENACTED BY THE GENERAL ASSEMBLY OF
GEORGIA:", then "SECTION 1." headings. A section amending the Code says how ("is amended by revising subsection (a) of
Code Section 35-2-73 ... as follows:", "is amended by adding a new Code section to read as follows:") and quotes the
Code as it would read. Wording added is underlined and wording deleted struck through, drawn as lines the text layer
doesn't carry ("subsection (d.1) subsections (d.1) and (d.2)", HB 1150 of 2026): so a revised section can't be told
apart from the law it changes and is never quoted (only its Code section is kept). What's quoted is text new as a whole:
- sections adding law ("by adding a new Code section", "a new article", "new paragraphs") and nothing else (an
  instruction that also revises is left out); each Code section an article adds ("44-3-260.") is a section of its own,
  definitions sections skipped;
- uncodified sections: legislative findings and other text the Code doesn't hold, less the boilerplate ("All laws and
  parts of laws in conflict with this Act are repealed.", effective dates, short titles);
- a constitutional amendment's ballot question ("Shall the Constitution of Georgia be amended so as to ...?").
Usage: python3 states/ga/billtext.py [session]   (counts; with a session, prints each lead)
"""
import json, os, re, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import billtext_lead as L

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ga"))

LINE = re.compile(r"^\s{0,3}(\d{1,4})(?:\s(.*))?$")
MARK = re.compile(r"^SECTION\s+(\d+[A-Za-z]?)\.$")
PART = re.compile(r"^PART\s+[IVXL]+\.?$")
# A paragraph starts at a subsection mark, a Code section's number, a heading.
STARTS = re.compile(r"^[\"“]?(?:\((?:\d+(?:\.\d+)?|[a-z]{1,4}(?:\.\d+)?|[A-Z](?:\.\d+)?)\)|\d+-\d+[A-Z]?-\d+(?:\.\d+)?[A-Z]?\.(?:\s|$)|"
                    r"SECTION\s+\d|PART\s+[IVXL]+|ARTICLE\s+\d|CHAPTER\s+\d|Part\s+\d|Article\s+\d|Paragraph\s+[IVXL]+\.)")
ADD = re.compile(r"\bamended\b.{0,400}?\bby (?:adding|inserting) (?:an? |two |three |four |five |\w+ )?(?:new |additional )?"
                 r"(?:Code sections?|sections?|articles?|chapters?|parts?|subparts?|subsections?|paragraphs?|subparagraphs?|divisions?)\b", re.I | re.S)
REVISE = re.compile(r"\bby (?:revising|striking|deleting|repealing|redesignating|replacing|substituting)\b", re.I)
AMENDED = re.compile(r"\b(?:is|are) (?:hereby )?(?:further )?amended\b", re.I)
REPEALED = re.compile(r"\b(?:is|are) (?:hereby )?repealed\b|\bby repealing\b", re.I)
FOLLOWS = re.compile(r"^(.{0,900}?\b(?:to read as follows|as follows)\s*:)\s*(.*)$", re.S)
STATUTE = re.compile(r"^[\"“]?(\d+-\d+[A-Z]?-\d+(?:\.\d+)?[A-Z]?)\.\s*(.*)$")
CODE = re.compile(r"Code Section (\d+-\d+[A-Z]?-\d+(?:\.\d+)?[A-Z]?)")
# Revising a part of the Code that's empty ("by revising Chapter 11, which is designated as reserved, as follows:", HB 16 of
# 2026) writes it new as a whole.
RESERVED = re.compile(r"\bby revising [^:;]{0,200}?,? (?:which|that) (?:is|was|has been) (?:currently |previously )?(?:designated as )?"
                      r"reserved\b", re.I)
HEADING = re.compile(r"^[\"“]?(?:ARTICLE|CHAPTER|PART|SUBPART|Part|Article|Subpart)\s+[\dA-Z]+[A-Z]?\.?$")
# Georgia's standing clauses.
BOILER = re.compile(r"^(?:All laws and parts of laws in conflict with this Act are (?:hereby )?repealed|"
                    r"This Act shall (?:become effective|be effective|apply|be applicable)|"
                    r"(?:Section|Sections) [\d, and]+ of this Act shall (?:become effective|be effective|apply|be applicable)|"
                    r"(?:This|The) (?:Act|article|chapter|part|Code section) shall be known and may be cited|"
                    r"If funds are (?:not )?(?:so )?appropriated|[^.]{0,120}\bshall be subject to (?:appropriations?|the availability of funds)[^.]{0,80}\.(?:\s|$)|"
                    r"In the event any section, subsection, sentence, clause, or phrase of this Act|"
                    r"The above proposed amendment to the Constitution shall be published|"
                    r"All persons desiring to vote|"
                    # a homestead exemption's referendum (SB 129 of 2025): its two-thirds vote, the election, the ballot
                    r"In accordance with the requirements of Article VII, Section II of the Constitution|"
                    r"The Secretary of State shall call and conduct an election|The ballot shall have printed thereon|"
                    r"[^.]{0,160}\b(?:shall|may) (?:promulgate|adopt) (?:such )?rules (?:and regulations )?(?:as (?:may be )?necessary )?"
                    r"(?:to|for the) (?:implement|administer|administration|implementation|carry out|effectuate)[^.]{0,80}\.$)", re.I)
# The ballot's question, after "The ballot ... shall have written or printed thereon the following:": "( ) YES Shall the
# Constitution of Georgia be amended so as to ...?", or another question ("Shall property tax relief be provided ...?",
# SR 56 of 2025).
BALLOT = re.compile(r"\bprinted thereon the following:\s*[\"“]?\s*(Shall [^?]{10,1200}\?)", re.S)
# What an added paragraph needs to be quoted alone: a rule ("shall", "may", "is prohibited").
ITEM_OK = re.compile(r"\b(?:shall|must|may|is (?:prohibited|authorized|required|unlawful)|are (?:prohibited|authorized|required))\b")
FRAGMENT = re.compile(r"(?:[;,]|;?\s+(?:and|or))$")
NOT_AFFECT = re.compile(r"^(?:Nothing in this (?:Code section|article|chapter|part)|This (?:Code section|article|chapter|part) "
                        r"shall not be construed)", re.I)


def pdf_lines(data):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        return subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", f.name, "-"], capture_output=True, text=True,
                              timeout=120).stdout.splitlines()


def paragraphs(lines):
    """The enacted text's paragraphs: from the enacting clause on, line numbers and page headers and footers taken off.
    Georgia's lines don't indent a paragraph's first line, so a paragraph starts at a subsection mark, a Code section's
    number or a heading, or after a line that ends a sentence well short of the margin."""
    start = next((i for i, l in enumerate(lines) if re.search(r"BE IT (?:ENACTED|RESOLVED) BY THE (?:GENERAL ASSEMBLY|PEOPLE)", l)), None)
    if start is None:
        return []
    paras, cur, prev = [], [], ""
    for l in lines[start + 1:]:
        l = l.replace("\f", "")
        m = LINE.match(l)
        if not m:
            continue  # (a line with no number is a page header or footer: "LC 47 3811", "H. B. 1004", "-1-")
        body = (m.group(2) or "").strip()
        if not body:
            continue
        if cur and (STARTS.match(body) or MARK.match(prev) or PART.match(prev) or HEADING.match(prev)
                    or (len(prev) < 62 and re.search(r"[.:;\"”]$", prev))):
            paras.append(cur)
            cur = []
        cur.append(body)
        prev = body
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        t = ""
        for piece in p:
            # (a word broken at a line's end with a hyphen stays hyphenated: these texts hyphenate only compounds)
            t = (t + piece) if t.endswith("-") and re.match(r"[a-z]", piece) and not re.search(r"\d-$", t) else (t + " " + piece)
        out.append(L.clean(t))
    return out


def cite(head):
    m = CODE.search(head)
    return f"O.C.G.A. § {m.group(1)}" if m else ""


def unquote(p):
    return re.sub(r"[\"”]$", "", re.sub(r"^[\"“]", "", p.strip())).strip()


def ballot(text):
    """A constitutional amendment's ballot question, its "( ) YES" and "( ) NO" boxes taken out."""
    t = re.sub(r"\(\s*\)\s*(?:YES|NO)\b", " ", text)
    m = BALLOT.search(L.clean(t))
    return L.clean(m.group(1)) if m else ""


def sections(lines):
    """billtext_lead Sections from the text's lines (see the docstring: only text new as a whole is quoted)."""
    raw, cur = [], None
    for p in paragraphs(lines):
        m = MARK.match(p)
        if m:
            cur = {"num": m.group(1), "paras": []}
            raw.append(cur)
        elif PART.match(p):
            continue
        elif cur is not None:
            cur["paras"].append(p)
    out = []
    for r in raw:
        if not r["paras"]:
            continue
        first, rest = r["paras"][0], r["paras"][1:]
        sec = {"num": r["num"], "new": None, "paras": [], "added": [], "cite": "", "repeal": False}
        m = FOLLOWS.match(first)
        instr = m.group(1) if m else first[:600]
        reserved = bool(RESERVED.search(instr)) and len(REVISE.findall(instr)) == 1 and not ADD.search(instr)
        if AMENDED.search(instr) and (ADD.search(instr) and not REVISE.search(instr) or reserved):
            body = ([m.group(2)] if m and m.group(2).strip() else []) + rest
            sec.update(new=True, cite=cite(instr))
            item = not reserved and not re.search(r"\b(?:Code sections?|articles?|chapters?|parts?|subparts?|subsections?)\b",
                                                  re.search(r"by (?:adding|inserting)\b.*$", ADD.search(instr).group(0)).group(0), re.I)
            # Each Code section an addition holds ("44-3-260.") is a section of its own; headings ("ARTICLE 8", its name)
            # are dropped.
            parts, piece = [], []
            for b in body:
                b2 = unquote(b)
                if HEADING.match(b2) or (not piece and not parts and re.match(r"^[A-Z][^.()]{2,80}$", b2) and not STATUTE.match(b2)):
                    if piece:
                        parts.append(piece)
                        piece = []
                    continue
                s = STATUTE.match(b2)
                if s:
                    if piece:
                        parts.append(piece)
                    piece = [s.group(2)] if s.group(2).strip() else []
                    continue
                piece.append(b2)
            if piece:
                parts.append(piece)
            for k, piece in enumerate(parts):
                piece = trimmed(piece)
                if piece and L.DEFS.match(L.unnumber(piece[0])):
                    # "As used in this article, the term:" and its terms: what the Code section does starts at its next
                    # subsection, "(b)", if any.
                    nxt = next((i for i, p in enumerate(piece) if i and re.match(r"^\([b-h]\)", p)), None)
                    piece = piece[nxt:] if nxt else []
                if not piece or FRAGMENT.search(piece[0]):
                    continue
                if item and not ITEM_OK.search(piece[0]):
                    # A paragraph added to a list says nothing alone unless it's a rule of its own ("(6) A manufacturer
                    # licensed ... that is acting pursuant to ... such provisions.", an exemption, HB 1127 of 2026).
                    continue
                out.append({**sec, "num": r["num"] if k == 0 else f"{r['num']}.{k}", "paras": piece})
            continue
        if REPEALED.search(instr) and not m:
            sec.update(new=False, repeal=True, cite=cite(instr))
        elif AMENDED.search(instr):
            sec.update(new=False, cite=cite(instr))  # (its text: the law as revised, struck wording included)
        else:
            q = ballot(" ".join(r["paras"]))
            if q:
                out.append({**sec, "ballot": q})
                continue
            if BOILER.match(L.unnumber(first)):
                continue  # (an effective date and its conditions, "(1) The date on which ...": the whole section)
            paras = [p for p in r["paras"] if not BOILER.match(L.unnumber(p))]
            if not paras:
                continue
            sec.update(paras=trimmed(paras))
        out.append(sec)
    return L.compact(out)


def trimmed(paras):
    """Paragraphs less rules boilerplate and what a section doesn't do. (Applied again when the lead is worked out, so a
    change here needs no download.)"""
    return [p for p in paras if not BOILER.match(L.unnumber(p)) and not NOT_AFFECT.match(L.unnumber(p))]


def path(session):
    return os.path.join(DATA, str(session), "leads.json")


def load(session):
    try:
        with open(path(session), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(session, cache):
    os.makedirs(os.path.dirname(path(session)), exist_ok=True)
    with open(path(session) + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path(session) + ".tmp", path(session))


def keep(cache, num, entry, data):
    """Saves a text's sections (an error kept with none, so one odd PDF isn't asked for again until it changes)."""
    try:
        lines = pdf_lines(data)
        secs = sections(lines)
        q = next((s["ballot"] for s in secs if s.get("ballot")), "")
        cache[num] = {**entry, "sections": [s for s in secs if not s.get("ballot")], **({"ballot": q} if q else {})}
    except Exception as e:  # noqa: BLE001
        cache[num] = {**entry, "sections": [], "error": f"{type(e).__name__}: {e}"[:200]}


def wanted(session):
    """{bill: (latest version's id, its url, is the first version)} for the session's general bills and constitutional
    amendments with no Daily Report summary."""
    from states.ga import convert as C
    staff = C.staff_summaries(session)
    out = {}
    folder = os.path.join(DATA, str(session), "bills")
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return out
    for f in names:
        try:
            b = json.load(open(os.path.join(folder, f)))
        except (OSError, ValueError):
            continue
        num = f"{b.get('DocumentType')}{b.get('Number')}{b.get('Suffix') or ''}"
        if b.get("DocumentType") not in ("HB", "SB", "HR", "SR") or b.get("LegislationType") == "LOC" or not C.kept(b):
            continue
        if num in staff or f"{b.get('DocumentType')} {b.get('Number')}" in staff:
            continue
        lv = b.get("LatestVersion") or {}
        if not lv.get("Url") or not lv.get("Id"):
            continue
        vers = [v.get("Id") for v in b.get("Versions") or []]
        first = min(vers, key=lambda x: int(x)) if vers else lv["Id"]
        out[num] = (lv["Id"], lv["Url"], lv["Id"] == first)
    return out


def run(sessions, minutes=10):
    """Reads the texts of bills that want a lead and are new or changed since read, newest session first, within
    minutes. Never raises."""
    from states.ga import daily
    stop = time.time() + minutes * 60
    for s in sorted(sessions, reverse=True):
        try:
            want = wanted(s)
            cache = load(s)
            todo = [n for n in want if (cache.get(n) or {}).get("v") != want[n][0]]
            # (the newest versions first: a running session's latest bills and substitutes)
            todo.sort(key=lambda n: -int(want[n][0]))
            read = 0
            for n in todo:
                if time.time() > stop:
                    break
                vid, url, first = want[n]
                body = daily.get(url)
                if not body:
                    cache[n] = {"v": vid, "first": first, "sections": [], "error": "no PDF"}
                    continue
                keep(cache, n, {"v": vid, "first": first}, body)
                read += 1
                if read % 25 == 0:
                    save(s, cache)
            save(s, cache)
            left = sum(1 for n in want if (cache.get(n) or {}).get("v") != want[n][0])
            print(f"{s} bill texts: {read} read, {left} left; {len(entries(s))} leads of {len(want)} bills wanting one", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"{s} bill texts: failed ({type(e).__name__}: {e})", flush=True)
            if type(e).__name__ == "Unreachable":
                return
        if time.time() > stop:
            print("bill texts: stopped at their time limit", flush=True)
            break


def entries(session, titles=None):
    """Bill -> {"statement", "label"} from the texts read so far. titles: {bill: what the page shows (title and
    summary)}; a lead that only says the title again is left out."""
    out = {}
    for num, v in load(session).items():
        title = (titles or {}).get(num, "")
        version = "as introduced" if v.get("first") else "as amended"
        if v.get("ballot"):
            out[num] = {"statement": v["ballot"],
                        "label": f"From the resolution's text {version}: the question it puts to the voters."}
            continue
        secs = [{**s, "paras": trimmed(s["paras"])} if s.get("new") is not False else s for s in v.get("sections") or []]
        found = L.lead(secs)
        if found and found["intent"].endswith(":"):
            found = {**found, "intent": ""}  # (a lead-in to a list it doesn't quote: "The purposes of this Act are to:")
        text, label = L.statement(found, version, title)
        if text and not (title and L.problems(text, title)):
            out[num] = {"statement": text, "label": label}
    return out


if __name__ == "__main__":
    for s in [int(a) for a in sys.argv[1:]] or [2023, 2025]:
        cache = load(s)
        got = entries(s)
        print(f"{s}: {len(cache)} texts read, {len(got)} with a lead")
        if sys.argv[1:]:
            for n, v in sorted(got.items()):
                print(f"\n{n}: {v['label']}\n{v['statement']}")

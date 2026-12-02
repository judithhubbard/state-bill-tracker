#!/usr/bin/env python3
""""What it does" for Arkansas bills with no summary: a lead quoted from the bill's own text (states/billtext_lead.py;
no AI). The owner's request, 2026-12-02; states/ar/NOTES.md, "What it does from the bill's text".

Which bills: House and Senate bills of the sessions shown that the Bureau of Legislative Research's Summary of General
Legislation doesn't cover (summaries.py: it covers the general acts of each regular session), appropriations left out
(their text is tables of positions and amounts). So: every bill that didn't become law, and the few acts the book
leaves out. Nobody writes a summary of an Arkansas bill before it's an act: the bill pages (arkleg.state.ar.us/Bills/
Detail) carry only the text, amendments, fiscal impact statements for a few tax bills (DFA's, tables) and votes.

Where: each bill's text as it stands, the PDF the bill page links (arkleg.state.ar.us/Home/FTPDocument?path=/Bills/
<2025R>/Public/<HB1500>.pdf; robots.txt allows all agents but ChatGPT's), read from the BLR's file server that fetch.py
already reads (webftp.blr.arkansas.gov, the same files; no robots.txt), one request a second through fetch.py's
request(). The server lists the folder (?folder=Bills/2025R/Public: each PDF's time and size; earlier versions are in a
folder per bill, HB1200/HB1200_012220251408.pdf), kept in <session>/bills_listing.json, so a bill is read again only
when its file changes (an amendment engrossed). The listing (about 2 MB for a regular session) is read daily for this
year's session and next year's, weekly for older ones. At most 12 minutes a run (less when the run's time is short).

The text. A PDF of numbered lines (pdftotext -layout keeps the indentation): the title, the subtitle, "BE IT ENACTED BY
THE GENERAL ASSEMBLY OF THE STATE OF ARKANSAS:", then "SECTION 1." marks. Wording an amendment to existing law adds is
underlined and wording it deletes struck through, drawn as lines the text layer doesn't carry ("(a) The the property
is delivered", HB 1500 of 2025: "the" struck, "The" added): so an amended section's text can't be told apart from the
law it changes, and it's never quoted (only its citation is kept). What's quoted is text that is new as a whole:
- a section that adds law: "Arkansas Code Title 20, Chapter 77, Subchapter 1, is amended to add an additional section
  to read as follows:" (each statute it adds, "20-77-155. Catchline.", is a section of its own), "... is amended to add
  an additional subdivision ...";
- uncodified sections: "DO NOT CODIFY. Legislative findings and intent." (the intent: "The General Assembly intends to
  repeal the throwback rule ..."), "DO NOT CODIFY. Abolition of the Elevator Safety Board.", "TEMPORARY LANGUAGE.";
  their boilerplate (effective dates, emergency clauses, titles, rules, construction) left out.
Lines are joined into paragraphs at their indentation (a paragraph's first line is indented; the line numbers, page
headers and footers are taken off).

Kept in data/ar/<biennium>/<session>/leads.json by bill ({"listed": the listing's time and size when read, "engrossed":
the text says "As Engrossed", "sections": billtext_lead's sections, compacted}); the lead is worked out when
texts_<session>.json is written (summaries.write_texts(), by the download and the converter), so a rule change needs
no download. Label "From the bill's text as introduced" or "as amended" (an engrossed text).
Usage: python3 states/ar/billtext.py [session]   (counts; with a session, prints each lead)
"""
import json, os, re, subprocess, sys, tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import billtext_lead as L

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "ar"))

FOOTER = re.compile(r"^\s*(?:\*[A-Z]{2,4}\d{2,4}\*.*|\d{1,3}\s+\d\d[-/]\d\d[-/]\d{4}.*|(?:As Engrossed:.*?)?\s*[HS]J?R?B\d+\s*|"
                    r"Stricken language would be deleted.*|As Engrossed:.*|\d{1,3}|\d\d[-/]\d\d[-/]\d{4} \d\d:\d\d:\d\d.*)$")
LINE = re.compile(r"^\s{0,4}(\d{1,2})(?:\s(.*))?$")
MARK = re.compile(r"^\s*SECTION\s+(\d+[A-Za-z]?)\.(?!\d)\s*")
ADD = re.compile(r"\bis amended to add (?:an? |two |three |four |five |\w+ )?(?:additional |new )?"
                 r"(sections?|subchapters?|chapters?|subsections?|subdivisions?|subparagraphs?|paragraphs?|articles?|parts?)\b", re.I)
AMENDED = re.compile(r"\b(?:is|are) (?:hereby )?amended\b", re.I)
REPEALED = re.compile(r"\b(?:is|are) (?:hereby )?repealed\b", re.I)
READ = re.compile(r"^(.{0,700}?\bto read as follows:)\s*(.*)$", re.S)
STATUTE = re.compile(r"^(\d+-\d+-\d+(?:\.\d+)?)\.\s+\S")
CODE = re.compile(r"Arkansas Code (?:§§?\s*)?(\d+-\d+-\d+(?:\.\d+)?)")
# Uncodified sections' headings that aren't what the bill does.
BOILER_HEAD = re.compile(r"^(?:(?:DO NOT CODIFY|TEMPORARY LANGUAGE)\.\s*)*(?:Title|Effective date|Emergency clause|Rules?|Rulemaking|"
                         r"Construction|Severability|Applicability|Retroactiv|Expiration|Repealer|Short title|Appropriation|"
                         r"Funding|Contingent effective|Codification|Transition|Transfer of funds)\b", re.I)
# An added statute whose catchline says it's boilerplate ("20-12-702. Definitions.", "20-12-701. Title.").
STAT_BOILER = re.compile(r"^(?:Definitions?|Title|Short title|Construction|Severability|Applicability|Rules?|Rulemaking|"
                         r"Penalt(?:y|ies) for violation|Effective date|Exemptions?)\.?$", re.I)
# Rules to carry it out: "The Secretary of State may promulgate rules to implement this subchapter."
RULES = re.compile(r"^[^.]{0,160}\b(?:shall|may) (?:promulgate|adopt) (?:any )?rules (?:as )?(?:necessary |needed )?"
                   r"(?:to|for the) (?:implement|administer|administration|implementation|carry out)[^.]{0,80}\.$", re.I)
# What the statute doesn't do ("This section does not restrict the power of the Arkansas Ethics Commission ...", SB 395
# of 2025).
NOT_AFFECT = re.compile(r"^(?:This|The provisions of this) (?:section|subchapter|chapter|act|subsection) (?:does|do|shall) not ", re.I)
# A catchline run into its text: "Permits - Limitation of interests (a)(1) A person ..." (HB 1722 of 2025).
CAUGHT = re.compile(r"^[A-Z][^.()]{2,90}?\s(?=\(a\)\s*(?:\(1\)\s*)?[A-Z])")
# A paragraph that's a list item, not a sentence: "(i) For retail;", "(1) Church;", ending ", and".
FRAGMENT = re.compile(r"(?:[;,]|;?\s+(?:and|or))$")
HEADED = re.compile(r"^((?:(?:DO NOT CODIFY|TEMPORARY LANGUAGE|EFFECTIVE DATE|EMERGENCY CLAUSE|RETROACTIVITY|"
                    r"SEVERABILITY|[A-Z][A-Z ,'&-]{3,60})\.\s*)+)(.*)$")


def pdf_lines(data):
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(data)
        f.flush()
        return subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", f.name, "-"], capture_output=True, text=True,
                              timeout=120).stdout.splitlines()


def paragraphs(lines):
    """The enacted text's paragraphs: from the enacting clause on, line numbers and page headers and footers taken off,
    lines joined at their indentation (a paragraph's first line is indented more than the lines that follow it)."""
    start = next((i for i, l in enumerate(lines) if re.search(r"BE IT ENACTED BY THE (?:GENERAL ASSEMBLY|PEOPLE)", l)), None)
    if start is None:
        return []
    paras, cur = [], []
    for l in lines[start + 1:]:
        l = l.replace("\f", "")
        if not l.strip() or FOOTER.match(l):
            continue
        m = LINE.match(l)
        if not m:
            continue  # (a line with no number is a header or footer)
        body = m.group(2) or ""
        if not body.strip():
            continue
        indent = len(body) - len(body.lstrip())
        if indent >= 5 and cur:
            paras.append(cur)
            cur = []
        cur.append(body.strip())
    if cur:
        paras.append(cur)
    out = []
    for p in paras:
        t = ""
        for piece in p:
            # (a word broken at a line's end with a hyphen stays hyphenated: Arkansas's texts hyphenate only compounds)
            t = (t + piece) if t.endswith("-") and re.match(r"[a-z]", piece) and not re.search(r"\d-$", t) else (t + " " + piece)
        out.append(L.clean(t))
    return out


def cite(head):
    m = CODE.search(head)
    return f"Ark. Code § {m.group(1)}" if m else ""


def sections(lines):
    """billtext_lead Sections from the text's lines (see the docstring: only text new as a whole is kept)."""
    ps = paragraphs(lines)
    raw, cur = [], None
    for p in ps:
        m = MARK.match(p)
        if m:
            cur = {"num": m.group(1), "paras": [p[m.end():]]}
            raw.append(cur)
        elif cur is not None:
            cur["paras"].append(p)
    out = []
    for r in raw:
        first, rest = r["paras"][0], r["paras"][1:]
        sec = {"num": r["num"], "new": None, "paras": [], "added": [], "cite": "", "repeal": False}
        m = HEADED.match(first)
        head = m.group(1) if m else ""
        after = m.group(2) if m else first
        if ADD.search(first[:500]):
            m2 = READ.match(first)
            body = ([m2.group(2)] if m2 and m2.group(2).strip() else []) + rest
            sec.update(new=True, cite=cite(first))
            # Each statute a section adds ("20-77-155. Catchline. (a) ...") is a section of its own.
            parts, piece = [], []
            for b in body:
                if STATUTE.match(b) and piece:
                    parts.append(piece)
                    piece = []
                piece.append(b)
            if piece:
                parts.append(piece)
            for k, piece in enumerate(parts):
                piece = trimmed(piece)
                if piece and STATUTE.match(piece[0]) and len(piece[0]) < 300 and piece[0].endswith("."):
                    # The statute's number and catchline, a paragraph of their own: "20-12-702. Definitions."
                    if STAT_BOILER.match(re.sub(r"^\S+\s+", "", piece[0])):
                        continue
                    piece = piece[1:]
                elif piece and re.match(r"^Subchapter \d+\s*[—–-]", piece[0]):
                    piece = piece[1:]
                if piece and L.DEFS.match(L.unnumber(piece[0])):
                    # "(a) As used in this section:" and its terms, nested ("(3)(A)", "(B)", "(i)"): what the section
                    # does starts at its next subsection, "(b)".
                    nxt = next((i for i, p in enumerate(piece) if i and re.match(r"^\([b-h]\)", p)), None)
                    piece = piece[nxt:] if nxt else []
                if not piece or FRAGMENT.search(piece[0]):
                    continue  # (a list item an addition starts with, "(i) For retail;": says nothing alone)
                out.append({**sec, "num": r["num"] if k == 0 else f"{r['num']}.{k}", "paras": piece})
            continue
        if REPEALED.search(first[:400]) and not READ.match(first):
            sec.update(new=False, repeal=True, cite=cite(first))
        elif AMENDED.search(first[:500]) and CODE.search(first[:300]):
            sec.update(new=False, cite=cite(first))  # (its text: the law as amended, struck wording included)
        elif re.search(r"DO NOT CODIFY|TEMPORARY LANGUAGE", head):
            # "DO NOT CODIFY. Legislative findings and intent." then its text; a heading that's boilerplate, nothing.
            heading = re.sub(r"^(?:(?:DO NOT CODIFY|TEMPORARY LANGUAGE)\.\s*)+", "", head + after).strip()
            if BOILER_HEAD.match(heading):
                continue
            sub = re.match(r"^([A-Z][^.]{1,100}\.)\s+(.*)$", after)
            body = ([sub.group(2)] if sub and sub.group(2).strip() else [] if sub else [after]) + rest
            sec.update(new=True, paras=[b for b in body if b.strip()])
        elif head:
            continue  # "EFFECTIVE DATE.", "EMERGENCY CLAUSE." and other headed clauses
        else:
            continue  # (an instruction this reader doesn't know: nothing quoted)
        out.append(sec)
    return L.compact(out)


def trimmed(paras):
    """A new section's paragraphs less rules boilerplate and what it doesn't do, catchlines run in taken off. (Applied
    again to the kept sections when the lead is worked out, so a change here needs no download.)"""
    return [CAUGHT.sub("", p) for p in paras if not RULES.match(L.unnumber(p)) and not NOT_AFFECT.match(L.unnumber(p))]


def session_dir(session):
    from states.ar import convert as C
    return os.path.join(DATA, str(C.biennium(session)), C.P.session_id(session))


def path(session):
    return os.path.join(session_dir(session), "leads.json")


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
        cache[num] = {**entry, "engrossed": any(l.strip().startswith("As Engrossed") or "As Engrossed:" in l for l in lines[:12]),
                      "sections": sections(lines)}
    except Exception as e:
        cache[num] = {**entry, "sections": [], "error": f"{type(e).__name__}: {e}"[:200]}


def wanted(session):
    """{bill: subtitle} of the session's House and Senate bills that want a lead: not appropriations, not acts the BLR's
    book summarizes."""
    from states.ar import convert as C
    book = (_json(os.path.join(DATA, str(C.biennium(session)), f"general_summary_{session}.json")) or {}).get("bills") or {}
    out = {}
    for num, x in C.all_bills(session).items():
        sub = C.text(x.get("Bill Subtitle"))
        if num[:2] in ("HB", "SB") and x.get("Bill Type", "B") == "B" and num not in book and not C.is_appropriation(sub):
            out[num] = sub
    return out


def _json(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def run(request, listing, sessions, minutes=12):
    """Reads the texts of bills that want a lead and are new or changed since read, newest session first, within
    minutes. request(url, label) and listing(folder) are fetch.py's. Never raises."""
    import time, urllib.parse
    from states.ar import convert as C
    from datetime import date
    stop = time.time() + minutes * 60
    for s in sorted(sessions, reverse=True):
        try:
            sid = C.P.session_id(s)
            want = wanted(s)
            if not want:
                continue
            os.makedirs(session_dir(s), exist_ok=True)
            lp = os.path.join(session_dir(s), "bills_listing.json")
            listed = _json(lp) or {}
            # (a finished session's folder is read again weekly, the running session's daily)
            if listed.get("date") != date.today().isoformat() and (s >= date.today().year or (date.today()
                    - date.fromisoformat(listed.get("date") or "2000-01-01")).days >= 7):
                got = listing(f"Bills/{sid}/Public")
                if got:
                    listed = {"date": date.today().isoformat(), "files": {n[:-4]: e for n, e in got[0].items() if n.endswith(".pdf")}}
                    with open(lp + ".tmp", "w") as f:
                        json.dump(listed, f, indent=0)
                    os.replace(lp + ".tmp", lp)
            files = listed.get("files") or {}
            cache = load(s)
            todo = [n for n in want if n in files and (cache.get(n) or {}).get("listed") != files[n]]
            # (the bills changed last first: a running session's newest)
            from datetime import datetime
            def at(n):
                try:
                    return datetime.strptime(files[n].rsplit(None, 1)[0], "%m/%d/%Y %I:%M:%S %p")
                except ValueError:
                    return datetime.min
            todo.sort(key=at, reverse=True)
            read = 0
            for n in todo:
                if time.time() > stop:
                    break
                body = request(f"https://webftp.blr.arkansas.gov/Home/FTPDocument?path="
                               f"{urllib.parse.quote_plus(f'Bills/{sid}/Public/{n}.pdf')}", f"{sid} {n} text")
                if not body or not body.startswith(b"%PDF"):
                    continue
                keep(cache, n, {"listed": files[n]}, body)
                read += 1
                if read % 25 == 0:
                    save(s, cache)
            if read:
                save(s, cache)
            from states.ar import summaries
            summaries.write_texts(s)
            left = sum(1 for n in want if n in files and (cache.get(n) or {}).get("listed") != files[n])
            print(f"{sid} bill texts: {read} read, {left} left; {len(entries(s, want))} leads of {len(want)} bills wanting one", flush=True)
        except Exception as e:  # noqa: BLE001
            print(f"{s} bill texts: failed ({type(e).__name__}: {e})", flush=True)
            if type(e).__name__ == "Refused":
                return
        if time.time() > stop:
            print("bill texts: stopped at their time limit", flush=True)
            break


def entries(session, titles=None):
    """Bill -> {"statement", "label"} from the texts read so far. titles: {bill: what the page shows}; a lead that only
    says the title again (HB 1973 of 2025: "A governmental body shall not use state or local funds to enter into a
    contract with a lobbyist ...") is left out."""
    out = {}
    for num, v in load(session).items():
        title = (titles or {}).get(num, "")
        secs = [{**s, "paras": trimmed(s["paras"])} if s.get("new") else s for s in v.get("sections") or []]
        text, label = L.statement(L.lead(secs), "as amended" if v.get("engrossed") else "as introduced", title)
        if text and not (title and L.problems(text, title)):
            out[num] = {"statement": text, "label": label}
    return out


if __name__ == "__main__":
    from states.ar import convert as C
    for s in [int(a) for a in sys.argv[1:]] or C.sessions():
        cache = load(s)
        got = entries(s)
        print(f"{s}: {len(cache)} texts read, {len(got)} with a lead")
        if sys.argv[1:]:
            for n, v in sorted(got.items()):
                print(f"\n{n}: {v['label']}\n{v['statement']}")

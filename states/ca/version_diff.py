#!/usr/bin/env python3
"""What changed between two versions of a California bill (2026-12-03; notes/version-diffs.md, states/ca/NOTES.md), from
the versions' XML in the pubinfo zip (BILL_VERSION_TBL_<n>.lob; states/ca/version_diffs.py keeps them and the records).

California marks each amended version's changes itself: text the amendment adds between <?xm-insertion_mark_start?> and
<?xm-insertion_mark_end?> (italic in print), text it takes out as <?xm-deletion_mark data="..."?> (struck), whole bill
sections included. read() keeps each bill section's words with those marks ("+", "-", or "" for text the version
didn't change), and the subject and the urgency, vote and appropriation flags, which are marked the same way.

The marks are against the previous version for text that was in it, but a code section an amendment first brings into the
bill is printed with its changes to existing law (AB 427 of 2025, March 24: section 4996 of the Business and Professions
Code, new to the bill, shows "article" struck and "chapter" added): so step() pairs each section with the previous
version's (by the section's id, else its opening line, else its words), uses the marks only where the section's unmarked
and struck words are exactly the previous version's text of it, and otherwise compares the words as New York does
(states/ny/version_diff.py's word_diff(), whose plain list, items(), this shares). A section new to the bill is "added"
whatever its marks say. The whole history (the bill as introduced against its latest version) is always compared word
by word: the marks are only from one version to the next.

The plain list's own lines for California: the urgency clause, the vote it needs, an appropriation added or dropped,
and the subject (the Legislative Counsel's one-line subject, "Public employees: notice: artificial intelligence ...");
each section is named by what its opening line changes ("section 4996 of the Business and Professions Code", "adds
section 3558.10 to the Government Code"). When the other house's floor analysis says what its amendments did (the
Senate's "Assembly Amendments" in its unfinished-business analysis, the Assembly's "Senate Amendments" in its
concurrence analysis), its words lead, as New York's sponsor's memo does (record()'s `anl`).

Usage: python3 states/ca/version_diff.py <version.lob> ... (one bill's versions, oldest first): prints the record.
"""
import html, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from ny import version_diff as V  # noqa: E402  (the comparing and the plain list are New York's)

TOK = re.compile(r'<\?xm-deletion_mark data="(.*?)"\?>|<\?xm-insertion_mark_start\?>|<\?xm-insertion_mark_end\?>'
                 r'|<\?[^>]*\?>|<caml:BillSection\b[^>]*?\bid="([^"]*)"[^>]*>|</caml:BillSection>'
                 r'|<caml:(Num|ActionLine)\b[^>]*>|</caml:(Num|ActionLine)>|<[^>]+>|([^<]+)', re.S)
# A tag that ends a word: a paragraph, a space element, a new law section.
BREAK = re.compile(r"</(?:xhtml:)?p>|<(?:xhtml:)?span\b|<(?:xhtml:)?p\b|<br|<caml:(?:LawSection|Num|Content|LawHeading)\b")
FLAGS = ("VoteRequired", "Appropriation", "Urgency")


def _walk(s, chg, out, state):
    ins = False
    for m in TOK.finditer(s):
        g = m.group(0)
        lawsec = state.pop("lawsec", False)  # (the tag before was a code section's opening)
        if m.group(1) is not None:  # deleted text: its own markup, escaped
            _walk(html.unescape(m.group(1)), "-", out, state)
        elif g == "<?xm-insertion_mark_start?>":
            ins = True
        elif g == "<?xm-insertion_mark_end?>":
            ins = False
        elif m.group(2) is not None:
            out.append(["sec", m.group(2), "-" if chg == "-" else ("+" if ins else "")])
            state["part"], state["tail"] = "start", False
        elif m.group(3):
            if m.group(3) == "Num" and lawsec:
                # a code section's number: "§ 4996." (the "§" isn't printed, but marks where a section starts, as
                # New York's text has it: a number change then never runs into the next section's number). It takes
                # the mark of the number's own text, which may be struck and replaced ("§ 78026.4." -> "§ 78026.3.").
                state["innum"] = True
            if m.group(3) == "Num" and state["part"] == "start":
                state["part"] = "num"
            elif m.group(3) == "ActionLine":
                state["part"] = "act"
            state["tail"] = False
        elif m.group(4):
            state["innum"] = False
            if state["part"] in ("num", "act"):
                state["part"] = "body"
            state["tail"] = False
        elif m.group(5) is not None:
            c = chg or ("+" if ins else "")
            t = html.unescape(m.group(5))
            if state.get("innum") and t.strip():
                out.append(["w", "§", c, state["part"], False])
                state["tail"] = False
            for k, w in enumerate(t.split()):
                out.append(["w", w, c, state["part"], k == 0 and state["tail"] and not t[:1].isspace()])
            if t:
                state["tail"] = not t[-1:].isspace()
        elif BREAK.match(g):
            state["tail"] = False
            if g.startswith("<caml:LawSection"):
                state["lawsec"] = True
    return out


def _glue(ws):
    """[(word, mark, joined to the word before)] -> [(word, mark)]: a word a mark splits ("rule" and an added "s") is the
    old word taken out and the new one added."""
    out, run = [], []

    def flush():
        if not run:
            return
        if len({c for _, c, _ in run}) == 1:
            out.append(("".join(w for w, _, _ in run), run[0][1]))
        else:
            old = "".join(w for w, c, _ in run if c != "+")
            new = "".join(w for w, c, _ in run if c != "-")
            if old:
                out.append((old, "-"))
            if new:
                out.append((new, "+"))
        run.clear()
    for w, c, g in ws:
        if not g:
            flush()
        run.append((w, c, g))
    flush()
    return out


def _field(x, tag):
    m = re.search(rf"<caml:{tag}>(.*?)</caml:{tag}>", x, re.S)
    return m.group(1) if m else ""


def _words(s):
    return _glue([(e[1], e[2], e[4]) for e in _walk(s, "", [], {"part": "body", "tail": False}) if e[0] == "w"])


def read(x):
    """A version: {"subject": marked words, "VoteRequired"/"Appropriation"/"Urgency": marked words, "secs": [[id, mark of
    the whole section ("-": taken out, "+": added whole, ""), number's marked words, opening line's, body's], ...]}."""
    ev = _walk(x[x.find("<caml:Bill "):], "", [], {"part": "body", "tail": False})
    secs = []
    for e in ev:
        if e[0] == "sec":
            secs.append([e[1], e[2], [], [], []])
        elif e[0] == "w" and secs:
            secs[-1][{"num": 2, "act": 3}.get(e[3], 4)].append((e[1], e[2], e[4]))
    for s in secs:
        for k in (2, 3, 4):
            s[k] = _glue(s[k])
    d = {"subject": _words(_field(x, "Subject")), "secs": secs}
    for t in FLAGS:
        d[t] = _words(_field(x, t))
    return d


def pack(d):
    """A version, compactly, for the saved copy: words joined by spaces and one mark a word (" ", "+", "-")."""
    p = lambda t: [" ".join(w for w, _ in t), "".join(c or " " for _, c in t)]
    return {"subject": p(d["subject"]), **{t: p(d[t]) for t in FLAGS},
            "secs": [[s[0], s[1]] + p(s[2]) + p(s[3]) + p(s[4]) for s in d["secs"]]}


def unpack(p):
    u = lambda w, m: [(a, "" if c == " " else c) for a, c in zip(w.split(" ") if w else [], m)]
    return {"subject": u(*p["subject"]), **{t: u(*p[t]) for t in FLAGS},
            "secs": [[s[0], s[1], u(s[2], s[3]), u(s[4], s[5]), u(s[6], s[7])] for s in p["secs"]]}


def side(toks, which):
    """The words as one side reads them: "old" (before this version's changes) or "new"."""
    drop = "+" if which == "old" else "-"
    return [w for w, c in toks if c != drop]


def text(toks, which="new"):
    return " ".join(side(toks, which))


def live(d):
    """The version's bill sections as it reads: [(id, number, opening line words, body words)]."""
    return [(s[0], num_of(side(s[2], "new")), side(s[3], "new"), side(s[4], "new")) for s in d["secs"] if s[1] != "-"]


def num_of(words):
    """"SEC. 2." -> "2", "SECTION 1." -> "1", "SEC. 2.5." -> "2.5"."""
    m = re.search(r"(\d+(?:\.\d+)?)\.?$", " ".join(words))
    return m.group(1) if m else "?"


# ---- Naming a section by what it changes --------------------------------------------------------------------------

CODE = r"(Code of Civil Procedure|(?:[A-Z][A-Za-z&'.-]*(?: and)? )+Code|California Constitution|Constitution)"
OPENERS = [(r"The Legislature (?:hereby )?finds(?: and declares)?|The Legislature finds", "the Legislature's findings"),
           (r"It is the intent of the Legislature", "the Legislature's intent"),
           (r"No reimbursement is required|If the Commission on State Mandates", "paying local agencies' costs"),
           (r"This act is an urgency statute", "the urgency clause"),
           (r"This act (?:is|provides for) a tax levy", "the tax levy clause"),
           (r"This act is a bill providing for appropriations related to the budget bill", "the budget clause"),
           (r"The sum of|There is hereby appropriated", "an appropriation"),
           (r"This act shall be known|This act may be cited", "the act's name"),
           (r"The provisions of this act are severable", "severability")]


def about(act, body):
    """A bill section in words, from its opening line: "Section 4996 of the Business and Professions Code is amended to
    read:" -> "section 4996 of the Business and Professions Code"; "Section 3558.10 is added to the Government Code, to
    read:" -> "adds section 3558.10 to the Government Code"; an uncodified section by its opening words."""
    h = " ".join(act).rstrip(" :.")
    if not h:
        b = re.sub(r"^(?:\(\w{1,3}\)\s*)+", "", " ".join(body[:40]))
        for pat, say in OPENERS:
            if re.match(pat, b):
                return say
        return "“" + " ".join(body[:8]) + (" …”" if len(body) > 8 else "”")
    h = re.sub(r",? (?:to read|as follows)$", "", h)
    h = re.sub(r"\s*\(commencing with Section [^)]*\)", "", h)
    m = re.match(r"(.+?),? (?:is|are) (?:hereby )?(amended and renumbered|amended, renumbered, and added|repealed and added|"
                 r"amended|added|repealed|renumbered)\b(.*)$", h)
    if not m:
        return V.lower1(h if len(h) < 90 else h[:85].rsplit(" ", 1)[0] + " …")
    what, verb, rest = m.group(1), m.group(2), m.group(3)
    code = re.search(r"\bthe " + CODE, h)
    code = code.group(1) if code else None
    # "Section 4996 of the Business and Professions Code" -> "section 4996"; "Article 6 ... to Chapter 14 of Division 2
    # of the X Code" -> "article 6"
    what = re.sub(r",? (?:of|to) (?:the )?" + CODE + r".*$", "", what)
    what = re.split(r",? (?:as added|as amended|as renumbered)\b", what)[0]
    what = V.lower1(what.strip(" ,"))
    if verb == "added":
        return f"adds {what}" + (f" to the {code}" if code else "")
    lead = {"repealed": "repeals ", "repealed and added": "replaces ", "renumbered": "renumbers "}.get(verb, "")
    return f"{lead}{what}" + (f" of the {code}" if code else "")


# ---- Comparing two versions ---------------------------------------------------------------------------------------

def _ops(toks):
    """difflib-style opcodes (no "equal") from a section's marked words, and its old and new words."""
    A, B, ops, i, j, k = [], [], [], 0, 0, 0
    while k < len(toks):
        if not toks[k][1]:
            A.append((toks[k][0], "")); B.append((toks[k][0], ""))
            i, j, k = i + 1, j + 1, k + 1
            continue
        i1, j1 = i, j
        while k < len(toks) and toks[k][1]:
            if toks[k][1] == "-":
                A.append((toks[k][0], "")); i += 1
            else:
                B.append((toks[k][0], "")); j += 1
            k += 1
        ops.append(("replace" if i > i1 and j > j1 else "delete" if i > i1 else "insert", i1, i, j1, j))
    return A, B, ops


LABEL = [("SEC.", ""), ("#.", "")]   # word_diff() leaves out a section's first two words (its number)


def _entry(kind, nw, old, act, body, parts, facts=None, words=0):
    """A section's entry in a record, as New York's: [kind, number now, number before, its opening, the passages, what it
    changes], and while the plain list is made, the facts of its changes and how many words changed (finish())."""
    hd = " ".join(act).rstrip(":") or " ".join(body[:30])
    return [kind, nw, old, hd, parts, about(act, body), [list(f) if f else None for f in facts or []], words]


def flag_items(a, b):
    """California's own lines: the urgency clause, the vote, an appropriation, the subject. a, b: {field: words}."""
    out = []
    g = lambda d, t: re.sub(r"^TWO_THIRDS$", "2/3", " ".join(d.get(t) or []).strip().upper())
    ua, ub = g(a, "Urgency"), g(b, "Urgency")
    if ua and ub and ua != ub:
        if ub == "YES":
            out.append(("rule", "Now an urgency bill: it would take effect as soon as it's signed, and needs a two-thirds "
                                "vote.", "now an urgency bill"))
        else:
            out.append(("rule", "No longer an urgency bill: it would take effect on January 1 after it's signed.",
                        "no longer an urgency bill"))
    va, vb = g(a, "VoteRequired"), g(b, "VoteRequired")
    if va and vb and va != vb and not (ua and ub and ua != ub):
        say = lambda v: "a two-thirds vote" if v == "2/3" else "a majority vote" if v == "MAJORITY" else v.lower()
        out.append(("rule", f"Now needs {say(vb)} (was: {say(va)}).", f"now needs {say(vb)}"))
    pa, pb = g(a, "Appropriation"), g(b, "Appropriation")
    if pa and pb and pa != pb:
        out.append(("rule", "Now appropriates money." if pb == "YES" else "No longer appropriates money.",
                    "now appropriates money" if pb == "YES" else "no longer appropriates money"))
    sa, sb = " ".join(a.get("subject") or []).strip(), " ".join(b.get("subject") or []).strip()
    if sb and sa.lower().rstrip(".") != sb.lower().rstrip("."):
        out.append(("rule", f"New subject: “{sb.rstrip('.')}” (was: “{sa.rstrip('.')}”).", "new subject"))
    return out


JOINT = re.compile(r"(?:\(\w{1,3}\)\s*)?(?:Sections?|SEC\.) [\d.]+(?:,? (?:and|or) [\d.]+)* of this (?:bill|act) "
                   r"(?:incorporates?|amends?|adds?)")


def is_joint(e):
    """A section that merges this bill's changes with another bill's (double-jointing), by its number ("1.5") or its
    words."""
    kind, nw, old, hd = e[:4]
    return "." in str(nw if kind != "r" else old) or bool(JOINT.match(hd)) or bool(JOINT.match(str(e[5]).strip("“")))


SUNSET = re.compile(r"(?:remain in effect only until|become inoperative on|is repealed (?:on|as of)) ((?:January|February|March|"
                    r"April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4})")


def sunsets(x):
    """An end date added to or taken from a changed section ("This section shall remain in effect only until December 1,
    2030, and as of that date is repealed"): California's usual way to make a law temporary."""
    out = []
    for e in x:
        if e[0] != "c" or not isinstance(e[4], list):
            continue
        for p in e[4]:
            if isinstance(p, list):
                old, new = SUNSET.findall(p[0] or ""), SUNSET.findall(p[1] or "")
                for d in new:
                    if d not in old:
                        out.append(("rule", f"Adds an end date: {d}.", f"adds an end date ({d})"))
                for d in old:
                    if d not in new and not new:
                        out.append(("rule", f"Drops its end date ({d}).", "drops its end date"))
    return out


def finish(out, x, la, lb, extra):
    """The plain list and the one line, as New York's diff() makes them, with California's own lines first."""
    out["x"] = x
    for e in x:
        # Where in a long bill section a change falls: California's code sections have no headings, so New York's label
        # ("In § 239-o. Self-certification ...") would be the section's first words; just its number, and none when
        # the section's name already says it.
        if e[0] == "c" and isinstance(e[4], list):
            parts = []
            for p in e[4]:
                if isinstance(p, dict):
                    m = re.match(r"§ (\S+?)\.?(?:\s|$)", p["w"])
                    if not m or re.search(rf"\bsection {re.escape(m.group(1))}\b", str(e[5]), re.I):
                        continue
                    p = {"w": f"§ {m.group(1)}"}
                parts.append(p)
            e[4] = parts
    for e in x:
        # (A bare count, "“10” is now “21”", says nothing without what it counts: left to the section's line.)
        for k, f in enumerate(e[6] if len(e) > 6 else []):
            if f and f[0] == "num" and re.fullmatch(r"“\d{1,3}” is now “\d{1,3}”", f[1]):
                e[6][k] = None
    # Sections that merge the bill's changes with another bill's ("SEC. 1.5.", and the section explaining them: "Section
    # 1.5 of this bill incorporates amendments to Section 5550 ... proposed by both this bill and AB 1234 ..."), used
    # only if both become law: one line for them, not one each.
    joint = [e for e in x if is_joint(e)]
    own = [e for e in x if not is_joint(e)]
    # (The share of words changed leaves them out: a bill merged with three others isn't "largely rewritten".)
    jw = sum(e[7] for e in joint)
    out["r"] = round(max(0, out["n"][0] + out["n"][1] - jw) / max(1, la + lb - jw), 2)
    if out["r"] > V.REWRITE:
        out["w"] = 1
    its = V.items({**out, "x": own}) if own or not joint else []
    if joint:
        kinds = {e[0] for e in joint}
        say = ("Adds wording that merges its changes with another bill's, used only if both become law."
               if kinds == {"a"} else "Takes out wording that merged its changes with another bill's." if kinds == {"r"}
               else "Changes the wording that merges its changes with another bill's, used only if both become law.")
        its.append(("rule", say, {"a": "adds", "r": "takes out"}.get(min(kinds), "changes") + " wording merged with another bill's"
                    if len(kinds) == 1 else "changes wording merged with another bill's"))
    if extra and not x:
        its = []
    its = extra + sunsets(own) + its
    seen = set()
    its = [t for t in its if not (t[1] in seen or seen.add(t[1]))]
    if len(its) > V.MAX_ITEMS:
        rest = len(its) - (V.MAX_ITEMS - 1)
        its = its[:V.MAX_ITEMS - 1] + [(its[V.MAX_ITEMS - 1][0], f"And {rest} more changes, below.", f"{rest} more")]
    out["s"] = [t for _, t, _ in its]
    out["src"] = ("fallback" if all(s == "fallback" for s, _, _ in its) else
                  "mixed" if any(s == "fallback" for s, _, _ in its) else "rule")
    short = [s for _, _, s in its]
    out["l"] = "largely rewritten" if out.get("w") else ", ".join(short[:2]) + (
        f" and {len(short) - 2} more" if len(short) > 2 else "")
    # (A rewrite adds or takes out many sections whole: past SHORTEN of them each shows its first 40 words. The full text
    # is a link away, and a bill's details stay small enough to fetch when the fold opens.)
    if sum(1 for e in x if e[0] in "ar") > SHORTEN:
        for e in x:
            if e[0] in "ar":
                m = re.search(r" … \((\d+) more words\)$", e[4])
                w = (e[4][:m.start()] if m else e[4]).split(" ")
                if len(w) > 45:
                    e[4] = " ".join(w[:40]) + f" … ({len(w) - 40 + (int(m.group(1)) if m else 0)} more words)"
    for e in x:  # the facts were only for the words above
        del e[6:]
    return out


SHORTEN = 6


def step(prev, cur):
    """What one amendment changed, from its marks: the same record New York's diff() makes ({"n": [words out, words
    in], "x": sections, "s": the plain list, "l": one line, "r", "w"}), and "how": "marks" when every section's marks
    could be used, "words" when some were compared word by word, "whole" when the sections couldn't be paired (then
    everything is compared word by word)."""
    plive = live(prev)
    by_id = {s[0]: k for k, s in enumerate(plive)}
    by_act = {}
    for k, s in enumerate(plive):
        if s[2]:
            by_act.setdefault(" ".join(s[2]), k)
    by_body = {" ".join(s[3]): k for k, s in enumerate(plive)}
    used, x, nrem, nadd, how = set(), [], 0, 0, "marks"
    gone, new = [], []   # (the sections taken out and added whole: [index in x, opening line, body, number])
    for s in cur["secs"]:
        sid, whole, num, act, body = s
        if whole == "-":
            k = by_id.get(sid)
            if k is None:
                k = by_body.get(text(body, "old"))
            if k is None or k in used:
                return None
            used.add(k)
            ob = side(body, "old")
            nrem += len(ob) + len(side(act, "old"))
            gone.append([len(x), side(act, "old"), ob, plive[k][1]])
            x.append(_entry("r", None, plive[k][1], side(act, "old"), ob, V.cap([(w, "") for w in ob]),
                            words=len(ob) + len(side(act, "old"))))
            continue
        nw = num_of(side(num, "new"))
        k = by_id.get(sid)
        if k is None or k in used:
            a = text(act, "old")
            k = by_act.get(a) if a and not all(c == "+" for _, c in act) else None
            if k is None and not act:
                k = by_body.get(text(body, "old"))
            if k in used:
                k = None
        na, nb = side(act, "new"), side(body, "new")
        if k is None:  # new to the bill (its marks may be against existing law)
            nadd += len(na) + len(nb)
            new.append([len(x), na, nb, nw])
            x.append(_entry("a", nw, None, na, nb, V.cap([(w, "") for w in na + nb]), words=len(na) + len(nb)))
            continue
        used.add(k)
        toks = act + body
        A, B, ops = _ops(toks)
        if not ops:
            continue
        old_words = [w for w, _ in A]
        if old_words != plive[k][2] + plive[k][3]:  # the marks aren't against the previous version's text
            how = "words"
            A = [(w, "") for w in plive[k][2] + plive[k][3]]
            B = [(w, "") for w in na + nb]
            if [w.lower() for w, _ in A] == [w.lower() for w, _ in B]:
                continue
            parts, r_, a_, facts = V.word_diff(LABEL + A, LABEL + B)
        else:
            parts, r_, a_, facts = V.word_diff(LABEL + A, LABEL + B, ops)
        nrem += r_; nadd += a_
        x.append(_entry("c", nw, plive[k][1], na, nb, parts, facts, r_ + a_))
    if len(used) != len(plive):  # a section of the previous version unaccounted for
        return None
    # A section taken out whole and put back whole with the same opening line ("Section 65400 of the Government Code is
    # amended to read:"), as the Legislature's drafters sometimes mark a rewrite of it: one changed section.
    for g in gone:
        n = next((n for n in new if g[1] and n[1] and about(n[1], n[2]) == about(g[1], g[2])), None)
        if not n:
            continue
        new.remove(n)
        parts, r_, a_, facts = V.word_diff(LABEL + [(w, "") for w in g[1] + g[2]], LABEL + [(w, "") for w in n[1] + n[2]])
        nrem += r_ - len(g[1]) - len(g[2]); nadd += a_ - len(n[1]) - len(n[2])
        x[n[0]], x[g[0]] = _entry("c", n[3], g[3], n[1], n[2], parts, facts, r_ + a_), None
        how = "words"
    x = [e for e in x if e]
    out = {"n": [nrem, nadd], "how": how}
    la = sum(len(s[2]) + len(s[3]) for s in plive)
    lb = sum(len(s[2]) + len(s[3]) for s in live(cur))
    # (The flags against the previous version's own, not this one's marks: a flag that changed isn't always marked,
    # AB 454 of 2025, May 12, became an urgency bill with its Urgency flag unmarked.)
    fa = {t: side(prev.get(t) or [], "new") for t in FLAGS + ("subject",)}
    fb = {t: side(cur.get(t) or [], "new") for t in FLAGS + ("subject",)}
    return finish(out, x, la, lb, flag_items(fa, fb))


def compare(a, b):
    """Two versions compared word by word (the whole history, or an amendment whose marks can't be paired): sections
    paired by their words as New York's are."""
    sa, sb = live(a), live(b)
    ka = [[(w.lower(), "") for w in s[2] + s[3]] for s in sa]
    kb = [[(w.lower(), "") for w in s[2] + s[3]] for s in sb]
    ma, mb = V.pair_sections(ka, kb)
    x, nrem, nadd = [], 0, 0
    for j, s in enumerate(sb):
        if j in mb:
            i = mb[j]
            if ka[i] == kb[j]:
                continue
            A = [(w, "") for w in sa[i][2] + sa[i][3]]
            B = [(w, "") for w in s[2] + s[3]]
            parts, r_, a_, facts = V.word_diff(LABEL + A, LABEL + B)
            nrem += r_; nadd += a_
            x.append(_entry("c", s[1], sa[i][1], s[2], s[3], parts, facts, r_ + a_))
        else:
            nadd += len(s[2]) + len(s[3])
            x.append(_entry("a", s[1], None, s[2], s[3], V.cap([(w, "") for w in s[2] + s[3]]), words=len(s[2]) + len(s[3])))
    for i, s in enumerate(sa):
        if i not in ma:
            nrem += len(s[2]) + len(s[3])
            x.append(_entry("r", None, s[1], s[2], s[3], V.cap([(w, "") for w in s[3]]), words=len(s[2]) + len(s[3])))
    order = [mb[j] for j in sorted(mb)]
    out = {"n": [nrem, nadd], "how": "words"}
    if order != sorted(order):
        out["m"] = 1
    flags = lambda d: {t: side(d.get(t) or [], "new") for t in FLAGS + ("subject",)}
    la = sum(len(s[2]) + len(s[3]) for s in sa)
    lb = sum(len(s[2]) + len(s[3]) for s in sb)
    return finish(out, x, la, lb, flag_items(flags(a), flags(b)))


def analysis_words(paras, house):
    """The other house's amendments in its floor analysis's words ("Assembly Amendments" in the Senate's, "Senate
    Amendments" in the Assembly's), up to about two sentences, or None. paras: the analysis's paragraphs."""
    other = "Assembly" if house == "S" else "Senate"
    for i, p in enumerate(paras):
        m = re.match(rf"(?i)^{other} amendments\b[:.]?\s*(.*)$", p)
        if not m:
            continue
        body = [m.group(1)] if m.group(1).strip() else []
        for q in paras[i + 1:i + 8]:
            if re.match(r"(?:[A-Z][A-Z ,'/&()-]{3,}:?$|ANALYSIS\b|COMMENTS\b|Existing law\b|This bill\b:?$|Background\b|"
                        r"FISCAL EFFECT|Major Provisions|As passed by|Prior Legislation|SUPPORT|ARGUMENTS|Analysis Prepared)", q):
                break
            body.append(q)
        out = ""
        for k, q in enumerate(body):
            q = " ".join(q.split())
            if not q:
                continue
            if out and len(out) + len(q) > 420:
                out = out.rstrip() + " …"
                break
            if q[-1:] not in ".;:!?…":
                q += "."
            out = (out + " " + q).strip()
            if len(out) > 420:
                out = out[:400].rsplit(" ", 1)[0] + " …"
                break
        if len(out) < 12 or re.match(r"(?i)^(?:none|n/a|technical\.?$)", out):
            return None
        # (The Senate writes it as a sentence after the heading: "Assembly Amendments rename this bill ...".)
        if out[:1].islower():
            out = f"The {other}'s amendments {out}"
        return out
    return None


def record(versions, anl=None):
    """A bill's record: everything changed since it was introduced ("all") and each amendment ("steps").
    versions: [(letter, day, read() version), ...] oldest first; anl: (house of the bill "A"/"S", the analysis's words,
    which house wrote it) when the other house's floor analysis of the latest version says what its amendments did."""
    if len(versions) < 2:
        return None
    steps = []
    for (pv, pd, p), (cv, cd, c) in zip(versions, versions[1:]):
        d = step(p, c)
        if d is None:
            d = compare(p, c)
            d["how"] = "whole"
        d.update({"v": cv, "d": cd, "p": pv})
        steps.append(d)
    whole = compare(versions[0][2], versions[-1][2]) if len(versions) > 2 else dict(steps[0])
    whole.update({"v": versions[-1][0], "d": versions[-1][1], "p": "", "f": versions[0][1]})
    big = [s["v"] for s in steps if s.get("w")]
    if big:
        whole["big"] = big[-1]
    if anl and anl[1]:
        whole["memo"] = anl[1]
        other = "Assembly" if anl[0] == "S" else "Senate"
        where = f"the {'Senate' if anl[2] == 'S' else 'Assembly'}'s floor analysis"
        says = re.match(rf"(?:The {other}'s amendments|{other} amendments)\b", anl[1])
        whole["mf"] = f"From {where}." if says else f"The {other}'s amendments, from {where}."
        whole["src"] = "analysis"
        # (Its words are about the other house's amendments: when the bill was also amended in its own house, the rules'
        # lines for the rest stay; else, as with New York's memo, only the exact lines about how it takes effect.)
        if all(s["v"][:1] != anl[0] for s in steps):
            whole["s"] = [s for s in whole["s"] if re.match(r"(?:Now|No longer) (?:an urgency|needs|appropriates)", s)]
    return {"all": whole, "steps": steps}


if __name__ == "__main__":
    vs = [(str(k), "", read(open(p, encoding="utf-8", errors="replace").read())) for k, p in enumerate(sys.argv[1:])]
    rec = record(vs)
    for s in rec["steps"]:
        print(f"step {s['v']} ({s['how']}): {s['l']}")
        for t in s["s"]:
            print("   •", t)
    print("all:")
    for t in rec["all"]["s"]:
        print("   •", t)

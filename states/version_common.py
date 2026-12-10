#!/usr/bin/env python3
"""What changed since a bill was introduced, for the states whose every version's text is published and compared word by
word (Texas, Washington and New Jersey, 2026-12-03; notes/version-diffs.md section 7). New York's comparing and plain
list (states/ny/version_diff.py's diff()) with each state's own reader (its version_diff.py: read() -> a version), its
effective-date sentence (eff()) and its section names (about()). The legislature's own account of an amendment, where it
writes one (Texas's House committee bill analyses, "Comparison of introduced and substitute"; Washington's bill reports,
"Compared to Original Bill"; New Jersey's committee statements, "Committee amendments"), leads that amendment's list, as
New York's sponsor's memo does, and the bill's whole-history list.

A version: {"title": its title, "tokens": [(word, mark)], "sections": [(index of the section's first word, number)]};
mark "" for the bill's words, "+" new law (underlined in print), "-" current law the bill deletes ([bracketed] when
shown). New York's diff() leaves out each section's first two words (its number: "SECTION 1.", "Sec. 2."), so a reader
starts each section with two such words. A section that prints a whole section of current law to change a few of its
words (Michigan, Ohio) can say how many it changes, "~25" at the end of its second word (marked()): added to a bill or
taken out of it, it counts for that many words in how much was rewritten (New York's diff()).

The files each state keeps (in its Actions cache, not git): <data>/version_texts_<session>.json.gz, each version read
once (pack()), and <data>/version_diffs_<session>.json.gz, the records (work_out()), which build_data.py turns into the
page's lines and diff pieces (for_page()).
"""
import gzip, json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from states.ny import version_diff as V  # noqa: E402


def load_gz(path, empty):
    try:
        with gzip.open(path, "rt") as f:
            return json.load(f)
    except (OSError, ValueError, EOFError):
        return empty


def save_gz(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path + ".tmp", "wt", compresslevel=6) as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path + ".tmp", path)


def doc(title, toks, secs):
    return {"title": title, "tokens": [tuple(t) for t in toks], "sections": [tuple(s) for s in secs]}


def pack(d):
    """A version, compactly: [title, words joined by spaces, one mark a word (" ", "+", "-"), [[index, number], ...]]."""
    return [d["title"], " ".join(w for w, _ in d["tokens"]), "".join(m or " " for _, m in d["tokens"]),
            [list(s) for s in d["sections"]]]


def unpack(p):
    words = p[1].split(" ") if p[1] else []
    return doc(p[0], [(w, "" if m == " " else m) for w, m in zip(words, p[2])], p[3])


def marked(toks, secs, marks):
    """The sections' second words with how many words of current law each changes ("105" -> "105~25"); marks: {index in
    secs: how many}."""
    for i, (k, _) in enumerate(secs):
        if i in marks:
            toks[k + 1] = (f"{toks[k + 1][0]}~{marks[i]}", toks[k + 1][1])


def same(a, b):
    """The same text (a committee report without amendments, an engrossed bill nobody amended on the floor), the spaces
    between its words aside ("orafter" typed for "or after" in one version of Michigan's HB 4595)."""
    letters = lambda d: ("".join((m or " ") * len(w) for w, m in d["tokens"]), "".join(w.split("~")[0] for w, _ in d["tokens"]).lower())
    return a["title"].lower().split() == b["title"].lower().split() and letters(a) == letters(b)


def tidy(text, limit=420):
    """An official account, as the page shows it: up to about two sentences (`limit` characters), whole words."""
    t = " ".join(str(text).split())
    t = re.sub(r"\s+([,.;:])", r"\1", t)
    if len(t) <= limit:
        return t
    sents = re.split(r"(?<=[.;])\s+(?=[A-Z(])", t)
    out = ""
    for s in sents:
        if out and len(out) + len(s) + 1 > limit:
            break
        out = (out + " " + s).strip()
    if not out or len(out) > limit:
        out = t[:limit - 20].rsplit(" ", 1)[0]
    return out.rstrip(" ,;:") + " …" if len(out) < len(t) else out


def record(versions, eff_of, about_of, tops=None):
    """A bill's record, as New York's (states/ny/version_diff.py's record()): {"all": everything changed since it was
    introduced, "steps": each amendment}. versions: [(code, day, version)], oldest first; a version with the same text as
    the one before isn't an amendment and is left out. tops: {code: (words, label)}: the legislature's account of what
    that version changed ("memo" and "mf" in its step; the whole history's too, as "memos" when several have one)."""
    tops = tops or {}
    vs = [versions[0]]
    for v in versions[1:]:
        if same(vs[-1][2], v[2]):
            continue
        vs.append(v)
    if len(vs) < 2:
        return None
    # (A version whose effective date can't be read: no line about it, rather than "was: no date given".)
    if any(eff_of(v[2]) is None for v in vs):
        eff_of = lambda d: None
    steps = []
    for (pv, _, p), (cv, cd, c) in zip(vs, vs[1:]):
        d = V.diff(p, c, eff_of, about_of)
        d.update({"v": cv, "d": cd, "p": pv})
        if tops.get(cv):
            d["memo"], d["mf"] = tops[cv]
            d["src"] = "official"
            # (Its words say what changed; the effective date's line stays, it's exact.)
            d["s"] = [s for s in d["s"] if s.startswith("Now takes effect")]
        steps.append(d)
    whole = V.diff(vs[0][2], vs[-1][2], eff_of, about_of) if len(vs) > 2 else dict(steps[0])
    whole.update({"v": vs[-1][0], "d": vs[-1][1], "p": "", "f": vs[0][1]})
    for d in steps + ([whole] if len(vs) > 2 else []):   # (with one amendment, "all" shares its step's passages)
        trim(d["x"])
    big = [s["v"] for s in steps if s.get("w")]
    if big:
        whole["big"] = big[-1]
    said = [[s["memo"], s["mf"]] for s in steps if s.get("memo")]
    if len(steps) > 1 and said:
        if len(said) == 1:
            whole["memo"], whole["mf"] = said[0]
        else:
            whole["memos"] = said
        whole["src"] = "official" if len(said) == len(steps) else "official+" + whole.get("src", "rule")
        if len(said) == len(steps):
            whole["s"] = [s for s in whole["s"] if s.startswith("Now takes effect")]
    return {"all": whole, "steps": steps}


def work_out(path, need, texts, tops, eff_of, about_of, rules, only=None, prune=True):
    """The records of the bills whose versions are all read, into `path` (version_diffs_<session>.json.gz).
    need: {bill: [(code, day, text key), ...] oldest first}; texts: {text key: pack()}; tops: {bill: {code: (words,
    label)}}. A bill's record is worked out again only when its versions or tops change, or all of them when `rules`
    (the state's RULES) does. Returns the records."""
    out = load_gz(path, {"rules": rules, "bills": {}, "of": {}})
    if out.get("rules") != rules:
        out = {"rules": rules, "bills": {}, "of": {}}
    changed, done = 0, 0
    for b, vs in need.items():
        if only and b not in only:
            continue
        if not all(k in texts for _, _, k in vs):
            continue
        done += 1
        mark = [[c, d, k] for c, d, k in vs] + [sorted((tops.get(b) or {}).items())]
        mark = json.loads(json.dumps(mark))
        if out["of"].get(b) == mark:
            continue
        try:
            rec = record([(c, d, unpack(texts[k])) for c, d, k in vs], eff_of, about_of, tops.get(b))
        except Exception as e:  # one bad text shouldn't stop the rest
            print(f"  {b}: not worked out ({type(e).__name__}: {e})", file=sys.stderr)
            continue
        out["of"][b] = mark
        if rec:
            out["bills"][b] = rec
        else:
            out["bills"].pop(b, None)
        changed += 1
    if prune and not only:
        for b in list(out["of"]):
            if b not in need:
                out["bills"].pop(b, None); out["of"].pop(b, None); changed += 1
    complete = not only and done == len(need)
    if out.get("complete") != complete:
        out["complete"] = complete
        changed += 1
    # (How many of the bills with a later version are read: test/data_check.py's LOOK line.)
    if not only and out.get("read") != [done, len(need)]:
        out["read"] = [done, len(need)]
        changed += 1
    if changed:
        save_gz(path, out)
    src = {}
    for rec in out["bills"].values():
        s = rec["all"].get("src", "?")
        src[s] = src.get(s, 0) + 1
    print(f"  version diffs: {len(out['bills'])} bills with records, {done} of {len(need)} amended bills read "
          f"({changed} worked out now); top list from: {', '.join(f'{k} {v}' for k, v in sorted(src.items()))}",
          file=sys.stderr)
    return out


def for_page(recs, path, key=lambda n: n):
    """build_data.py's DATA.versionDiffs (as states/ny/version_diffs.py's for_page()): {record index: {"n": number,
    "f": the day it was introduced, "p": [[version, day, line, 1 if it rewrote most of the bill], ...], "b": the version
    that rewrote it, "d": the details, which split_payload() moves into the diff pieces}}. key: a record's number as
    the saved records name it."""
    from states.ny.version_diffs import slim
    saved = load_gz(path, {"bills": {}})["bills"]
    out = {}
    for i, r in enumerate(recs):
        n = next((n for n in (key(x) for x in r.get("nums", [])) if n in saved), None)
        if not n:
            continue
        rec = saved[n]
        a, st = rec["all"], rec["steps"]
        out[str(i)] = {"n": n, "f": a.get("f") or "", "b": a.get("big") or "",
                       "p": [[s["v"], s["d"], s["l"], 1 if s.get("w") else 0] for s in st],
                       "d": {"all": slim(a), "steps": [slim(s) for s in st] if len(st) > 1 else
                             [{"v": st[0]["v"], "d": st[0]["d"]}]}}
    return out


def amending(kind, what, amends):
    """A section's name for the plain list: a section that amends existing law ("RCW 39.04.350") added to the bill is
    "amends RCW 39.04.350", one taken out "it amended RCW 39.04.350" (not "Section 1 added (RCW 39.04.350)", which reads
    as if the law section were new)."""
    if not amends or kind == "c":
        return what
    return ("amends " if kind == "a" else "it amended ") + what


CLAUSE = re.compile(r"^(?:… )?.{0,400}?\b(?:(?:is|are)(?: each| hereby)? amended(?: and supplemented)?(?: by [^:]{0,200}?)? to read(?: as follows)?|"
                    r"to read as follows|"
                    # (North Carolina: "G.S. 130A-118 reads as rewritten:", "Chapter 12 of the General Statutes is amended
                    # by adding a new section to read:")
                    r"reads? as rewritten|amended by adding [^:]{0,160}? to read|"
                    # (Illinois: "The Board of Higher Education Act is amended by changing Section 7 and by adding Section
                    # 9.45 as follows: (110 ILCS 205/7) (from Ch. 144, par. 187)")
                    r"is (?:hereby )?amended by (?:changing|adding|repealing) [^:]{0,200}? as follows):\s*"
                    r"(?:\(\d+ ILCS [^)]{1,40}\)\s*)?(?:\(from Ch\.[^)]{1,60}\)\s*)?")


def trim(x):
    """A record's passages without the amending clause the section's line already names ("RCW 49.12.390 and 2017 c 303 s
    3 are each amended to read as follows:"): an added or taken-out section's text, and a changed one's opening context."""
    for e in x:
        if e[0] in "ar" and isinstance(e[4], str):
            e[4] = CLAUSE.sub("", e[4], count=1) or e[4]
        elif e[0] == "c" and isinstance(e[4], list):
            k = next((i for i, p in enumerate(e[4]) if isinstance(p, str)), None)
            if k is not None and (k + 1 < len(e[4]) and isinstance(e[4][k + 1], list)):
                t = CLAUSE.sub("", e[4][k], count=1)
                if t != e[4][k]:
                    e[4][k] = t
            clause_changed(e[4])
            # (A law section's name cut off mid-sentence, "§ 7. The Board of Trustees of the University of Illinois, the
            # Board of Trustees of Southern": a section with no heading, whose first words were taken for one. Its number
            # alone.)
            for p in e[4]:
                if isinstance(p, dict) and p.get("w") and not p["w"].rstrip().endswith("."):
                    p["w"] = " ".join(p["w"].split()[:2])


def clause_changed(parts):
    """The amending clause when the amendment changed it (Illinois's "The Board of Higher Education Act is amended by
    changing Section 7" + added "and by adding Section 9.45" + "as follows: (110 ILCS 205/7) § 7. …"): the section's line
    already says it ("section 7 of the Board of Higher Education Act; adds section 9.45"), so it's left out of the
    passage, with what's left of its last piece when that's only the law section's number before its name."""
    acc = ""
    for k, p in enumerate(parts[:6]):
        if isinstance(p, dict):
            return
        acc += " " + (p if isinstance(p, str) else p[1])
        m = CLAUSE.match(acc.strip())
        if not m:
            continue
        if not any(isinstance(q, list) for q in parts[:k + 1]):
            return          # (unchanged: the plain case above)
        rest = acc.strip()[m.end():] if isinstance(p, str) else ""
        if re.fullmatch(r"(?:§ [\w.-]+\.?\s*)?…?\s*", rest) and k + 1 < len(parts) and isinstance(parts[k + 1], dict):
            rest = ""
        parts[:k + 1] = [rest] if rest else []
        return


# ---- Reading a version's HTML into words and marks -------------------------------------------------------------------

def words_of(chars):
    """[(character, mark)] -> [(word, mark)]: struck letters are a word of their own; a word some of whose other letters
    are underlined is marked new ("rule" + an underlined "s" is the new word "rules")."""
    out, cur = [], []

    def flush():
        if not cur:
            return
        keep = [(c, m) for c, m in cur if m != "-"]
        if keep:
            w = "".join(c for c, _ in keep)
            m = "+" if any(m == "+" for _, m in keep) else ""
        else:
            w, m = "".join(c for c, _ in cur), "-"
        out.append((w, m))
        cur.clear()
    for c, m in chars:
        if c.isspace():
            flush()
        else:
            # (Struck letters are a word of their own: "[$2,500]." is "$2,500" struck and "." )
            if cur and (cur[-1][1] == "-") != (m == "-"):
                flush()
            cur.append((c, m))
    flush()
    return out

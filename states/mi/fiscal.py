#!/usr/bin/env python3
"""Michigan: "What it costs" from the House and Senate Fiscal Agencies' bill analyses (2026-12-03,
notes/fiscal-notes-survey.md), the same documents "What it does" reads (states/mi/texts.py, saved by fetch.py's
`analyses()` in data/mi/<session>/analyses/). Michigan has no separate fiscal note: each analysis has a FISCAL IMPACT
section, which the saved texts leave out, so fetch.py keeps it apart in data/mi/<session>/analyses/fiscal.json
({document: the section's paragraphs, or ""}; texts.fiscal_part()). Documents saved before 2026-12-03 are read again
for it by `main()` (done by 2026-12-10; on GitHub only, one request a second, the Legislature's limit; the newest document of each bill
first, a few minutes a run, each once).

Each bill links its newest analysis (the furthest version, then the latest date, either agency's: the order "What it
does" uses), labelled with its writer. The headline is only "No cost to the state", when the section's first sentence
(the bill's own part, in a package that gives each bill one) says the bill "would have no fiscal impact on the state"
("... on State or local government", "... on the state or on local units of government"); what it adds about local
units doesn't change that (the line says "to the state"), but a "but", "however", "unless" or another state body does,
and so does anything else ("no significant fiscal impact", "a fiscal analysis is in progress", a department named
instead of the state: the link alone). Appropriation bills' totals aren't read: their analyses are tables (the largest,
with charts as pictures, aren't downloaded at all, and the Senate's HTML tables come out letter-spaced).
"""
import glob, json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import fiscal_common as F
from states.mi import texts as T

DATA = T.DATA
SITE = "https://www.legislature.mi.gov"
KIND = "Bill analysis"
TIP = ("From the Fiscal Impact section of the {}'s bill analysis (nonpartisan staff). A new analysis is written as the "
       "bill changes.")

# The first sentence's words: "<subject> would have no fiscal impact on (the) State<rest>".
NONE = re.compile(r"^(?P<subj>.{0,200}?)\b(?:would|will|does|has|have)\s+(?:have\s+)?no fiscal impact on (?:any units of )?(?:the )?state\b"
                  r"(?! (?:department|police|treasurer|board|agency|budget office|courts?|universit))(?P<rest>[^.]*)\.?$", re.I)
HEDGE = re.compile(r"\b(if|assuming|unless|except|but|however|although|while|provided|absent|beyond|other than)\b", re.I)
# What may follow "the state": local government or schools, and nothing else ("but could create minor costs for some PSAs").
LOCAL = re.compile(r"(?:or|and|nor|but)\b(?=.*\b(?:local|school districts?|districts|PSAs?|ISDs?|municipalit|count(?:y|ies)|townships?)\b)"
                   r"(?!.*\b(?:if|unless|assuming|provided)\b)", re.I)
# A later sentence of the bill's own part that gives the state a cost after all ("The DHHS would incur minor administrative
# and production costs": SB 463 of 2025; "additional state costs of approximately $100,000 annually": HB 4843 of 2023).
COST_AFTER = re.compile(r"\b(?:Department|DHHS|LARA|EGLE|MSP|MDOT|DTMB|MDE|DIFS|Attorney General|State|MSHDA)\b[^.]{0,80}\b(?:would|could|may|"
                        r"might|will)\b(?! not\b)[^.]{0,40}\b(?:incur|see increased cost|additional (?:administrative )?costs?)|"
                        r"fiscal cost to the State|additional state costs|additional administrative costs to", re.I)


def folder(session):
    s = int(str(session)[:4])
    return os.path.join(DATA, f"{s}-{s + 1}", "analyses")


def url(session, name):
    s = int(str(session)[:4])
    house, ext = ("house", "pdf") if "-HLA-" in name else ("senate", "htm")
    return f"{SITE}/documents/{s}-{s + 1}/billanalysis/{house}/{ext}/{name}.{ext}"


def _load(path):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return {}


def newest(session):
    """Bill -> (document name, its version's words, agency, every bill the document covers): each bill's newest
    analysis, as texts.write() orders them."""
    d = folder(session)
    seen = _load(os.path.join(d, "listing.json"))
    best = {}
    for path in glob.glob(os.path.join(d, "*.txt")):
        name = os.path.basename(path)[:-4]
        kind = name.split("-")[1]
        try:
            text = open(path, encoding="utf-8").read()
        except OSError:
            continue
        head = (T.house_parts if kind == "HLA" else T.senate_parts)(text)[0]
        rank, words = T.version(head)
        day = T.listing_day((seen.get(name) or {}).get("stamp"))
        key = (rank, T.doc_date(head) or day, day, name)
        docs = T.refs(head)
        for b in docs:
            if b not in best or key > best[b][0]:
                best[b] = (key, name, words, T.AGENCY.get(kind, kind), tuple(docs))
    return {b: v[1:] for b, v in best.items()}


def first_sentence(p):
    for m in re.finditer(r"[.!?][\"”’)]?(?=\s|$)", p):
        if not T.ABBREV.search(p[:m.start() + 1]):
            return p[:m.end()]
    return p


def heads(section, bills):
    """The FISCAL IMPACT section's paragraphs, the bills the document covers -> {bill: "No cost to the state"} for the
    bills its first sentence (or, in a package, each bill's own part's first sentence) says have no fiscal impact on the
    state. "The bill" in a document covering several (a companion bill named in its heading: SB 1052 of 2025 and HB
    6107) is nobody's for sure: the link alone."""
    paras = [p for p in section.split("\n") if p.strip()]
    if not paras:
        return {}
    # A package's section can give each bill its own part ("House Bill 4077", then its paragraphs).
    blocks, cur = [], None
    for p in paras:
        r = T.refs(p)
        if r and len(p) < 80 and not re.search(r"\bwould\b|\bimpact\b", p, re.I):
            cur = [b for b in r if b in bills]
            blocks.append([cur, []])
        elif not blocks:
            blocks.append([list(bills), [p]])
        else:
            blocks[-1][1].append(p)
    out = {}
    for who, ps in blocks:
        if not ps:
            continue
        s = first_sentence(ps[0].strip())
        m = NONE.match(s)
        if not m:
            continue
        rest = re.sub(r"^(?:government|budget|finances)\b", "", m.group("rest").strip(" ,;"), flags=re.I).strip(" ,;")
        if HEDGE.search(m.group("subj")) or HEDGE.search(rest) and not LOCAL.match(rest):
            continue
        if re.search(r"\brevenues?\b", rest) and not re.search(r"\bcosts?\b|\bexpenditures?\b", rest):
            continue  # ("no fiscal impact on State or local revenue" says nothing of costs: SB 435, SB 562 of 2025)
        # After the state, only local government may follow ("or on local units of government", "and an
        # indeterminate fiscal impact on local units": the line is about the state).
        if rest and not (LOCAL.match(rest) and not re.search(r"\b(state|department|courts?|funds?|universit(y|ies))\b", rest, re.I)):
            continue
        named = T.refs(m.group("subj"))
        if not named and len(who) > 1 and re.search(r"\b(the|this) (bill|joint resolution)\b", m.group("subj"), re.I):
            continue  # "The bill" in a package's part that isn't one bill's: whose?
        for b in ([b for b in named if b in bills] if named else who):
            # (What's said later of this bill, or of no bill by name.)
            later = [ps[0].strip()[len(s):]] + [p for p in ps[1:] if not T.refs(p) or b in T.refs(p)]
            if not any(COST_AFTER.search(x) for x in later):
                out[b] = F.line("none")
    return out


def notes(session):
    fis = _load(os.path.join(folder(session), "fiscal.json"))
    out, lines = {}, {}
    new = newest(session)
    for name, docs in {v[0]: v[3] for v in new.values()}.items():
        if fis.get(name):
            lines[name] = heads(fis[name], list(docs))
    for b, (name, words, agency, _) in new.items():
        c = (lines.get(name) or {}).get(b, "")
        out[b] = F.note(url(session, name), agency, c, words, TIP.format(agency) if c else "", KIND)
    return out


def main(start, agent, pdf_text, out_of_time, minutes=6):
    """The FISCAL IMPACT section of each bill's newest analysis that was saved without it (before 2026-12-03), read
    again: one request a second (the Legislature's limit), at most `minutes` a run, each document once (fetch.py's
    `analyses()` keeps the section of every document it reads from now on). A document that fails is tried on five
    runs, then left (the link alone); the pass stops after 5 failures in a row (the site busy: the next run goes on)."""
    d = folder(start)
    if not os.path.isdir(d):
        return
    path, fail_path = os.path.join(d, "fiscal.json"), os.path.join(d, "fiscal_fails.json")
    fis, fails = _load(path), _load(fail_path)
    t0 = time.time()
    new = newest(start)
    todo = sorted({v[0] for v in new.values()} - set(fis), reverse=True)
    stop, done, bad, row, why = time.time() + minutes * 60, 0, 0, 0, {}
    for name in todo:
        if time.time() > stop or out_of_time() or row >= 5:
            break
        time.sleep(1)
        try:
            req = urllib.request.Request(url(start, name), headers={"User-Agent": agent})
            with urllib.request.urlopen(req, timeout=45) as r:
                body = r.read()
        except Exception as e:  # noqa: BLE001
            bad, row = bad + 1, row + 1
            k = f"HTTP {e.code}" if hasattr(e, "code") else type(getattr(e, "reason", None) or e).__name__
            why[k] = why.get(k, 0) + 1
            fails[name] = fails.get(name, 0) + 1
            if fails[name] >= 5 or getattr(e, "code", None) == 404:
                fis[name] = ""
            continue
        row = 0
        text = (pdf_text(body) or "") if "-HLA-" in name else T.htm_text(body)
        fis[name] = T.fiscal_part(text)
        done += 1
        if done % 50 == 0:
            save(path, fis)
    save(path, fis)
    save(fail_path, fails)
    left = len({v[0] for v in new.values()} - set(fis))
    print(f"{start}-{start + 1} fiscal impact: {done} read again now, {bad} failed, {left} left "
          f"({round(time.time() - t0)} s{'; ' + str(why) if why else ''})", flush=True)
    if os.environ.get("BRANCH_RUN"):  # the words each headline is read from, to check by hand
        h = notes(start)
        json.dump({b: [new[b][0], new[b][1], h[b].get("c", ""), fis.get(new[b][0], "")[:700]] for b in new},
                  open(os.path.join(DATA, f"{start}-{start + 1}", "fiscal_check.json"), "w"), indent=0)


def save(path, fis):
    json.dump(fis, open(path + ".tmp", "w"))
    os.replace(path + ".tmp", path)

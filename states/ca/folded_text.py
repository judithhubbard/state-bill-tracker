#!/usr/bin/env python3
"""California bills that didn't become law on their own but whose text became law inside another bill of the same
session (a budget trailer bill, an omnibus bill, a bill amended to carry it, or an identical bill), found by comparing
the bills' texts. Measured 2026-12-01 and 2026-12-02 (states/ca/NOTES.md); wired 2026-12-02 (the owner): the profile's
part_of_cited() reads data/ca/folded_<session>.json, budget mirrors left out, as states/part_of.py's kind "text".

How it compares (precision first):
  - A dead bill (a regular-session AB or SB that stopped before the governor) is read in its latest version and its
    introduced one; each law (every chaptered AB or SB of the session, special sessions' too) in its chaptered version.
    A law counts only when it was chaptered after the dead version was written: a later version restates what an
    earlier law already enacted.
  - California's bill text prints every amended code section whole, so two bills amending one section share all of
    the section's existing words. A dead bill's own language is what's left after taking away existing law: every
    code section as the previous session's zip has it (LAW_SECTION_TBL, about 160,000 sections, the law about a month
    before the session), the previous session's chaptered bills (its last year's laws take effect on January 1, after
    that snapshot), and this session's laws chaptered before the dead version (same section). Taking away the whole
    code, not just the section, matters: new sections modeled on old ones (a pilot program, a commission, a tax credit)
    otherwise match any law modeled the same way (AB 2687 of 2024 and Malibu's camera law).
  - Only passages of MIN_RUN new shingles in a row count (about 25 words): Legislative Counsel makes the same small
    edits to every section a bill touches ("their" for "his or her"), so two bills amending one section share many
    short changes while their substance differs (AB 485 of 2023's 24-hour rule isn't in the housing omnibus).
  - Language is compared as shingles of SHINGLE words. Shingles found in many bills of the session (DF_MAX) are
    boilerplate ("No reimbursement is required by this act ...", urgency clauses) and are left out, and so are
    sections whose numbers have a decimal ("SEC. 2.5."): California's double-jointing sections hold another bill's
    changes and take effect only if both bills are enacted. A dead section's words count in a law's section with the
    same number, or one the law adds or leaves uncodified, not in a section the law amends under another number.
    "Maintenance of the codes" bills (they restate existing law) are never the law.
  - A dead bill matches a law when at least MIN_SHARE of its own shingles are in the law's text, and at least MIN_NEW
    of them. Each dead bill gets its best law; "deadKind"/"lawKind" say whose bills they are ("budget": the Budget
    Committees', so a dead budget bill matching a budget law is the other house's mirror of a trailer bill), and
    "back" how much of the law's own language is the dead bill's (high: the same bill under another number).
    An amended section's new words count only in the law's same section; a section the dead bill adds, or an
    uncodified one, also in any section the law adds or leaves uncodified.

Where it runs (states/ca/fetch.py, every download; nothing here downloads from another host or more often):
  - update(): the versions needed (each regular-session bill's latest and introduced versions until it's enrolled,
    each law's chaptered one) are read out of the same pubinfo zip as the tables, by HTTP range (states/ca/pubinfo.py),
    the latest versions sharing texts.py's read, and kept parsed in data/ca/<session>/fulltext.json.gz: a day's run
    reads only versions it hasn't, a first copy (about 60 MB zipped a session) over several runs within a time limit.
  - prior_law(): the previous session's whole code and chaptered bills (about 90 MB zipped, 13 minutes), once a
    session, in pieces within a time limit, as plain text in data/ca/<session>/prior_law/ (its zip is final).
  - match(): only when the session has a chaptered law the last match didn't (or the rules' VERSION changed), and its
    texts and existing law are in; about 4 minutes a session. Writes data/ca/folded_<session>.json.

Usage:
  python3 states/ca/folded_text.py fetch 2023        read the texts and existing law (no time limit)
  python3 states/ca/folded_text.py match 2023        match, print counts, write the results
  python3 states/ca/folded_text.py show 2023 AB123   the evidence for one dead bill: its own language found in the law
  python3 states/ca/folded_text.py sample 2023 30    a random sample of matches, with evidence, for reading
  python3 states/ca/folded_text.py sample 2023 30 others    ... leaving out the budget mirrors
"""
import gzip, html, json, os, random, re, sys, time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ca import profile as P
from states.ca.pubinfo import BASE, Zip, head

SHINGLE = 7        # words per shingle
DF_MAX = 6         # a shingle in more than this many bills of the session is boilerplate
MIN_NEW = 40       # a dead bill needs this many shingles of its own language (about 50 words)
MIN_SHARE = 0.75   # ... and this share of them in the law's text (0.6-0.75 read 2023: 10 of 13 right)
MIN_RUN = 20       # a passage of the dead bill's own counts only when this many shingles in a row are new
MUTUAL = 0.6       # a law whose own language is this much the dead bill's is its twin
KINDS = ("AB", "SB")
FIRST = 2023       # the first session matched (2023-24)
VERSION = 1        # the rules' version: a change matches every session again
CHUNK = 8000       # code sections per piece of prior_law/
MISSING = 0.01     # a session is matched once no more than this share of the versions it needs is missing


def folder(session):
    return os.path.join(P.DATA, str(session))


def cache_path(session):
    return os.path.join(folder(session), "fulltext.json.gz")


def prior_dir(session):
    return os.path.join(folder(session), "prior_law")


def result_path(session):
    return os.path.join(P.DATA, f"folded_{session}.json")


def load_result(session):
    try:
        return json.load(open(result_path(session)))
    except (OSError, ValueError):
        return None


# --- Reading a version's text -------------------------------------------------------------------------------------

def plain(h):
    h = re.sub(r"(?s)<\?.*?\?>", "", h)  # deleted text and the amendment marks are processing instructions
    h = re.sub(r"(?i)</(?:xhtml:)?p>|<br\s*/?>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return "\n".join(p for p in (re.sub(r"\s+", " ", x).strip() for x in t.split("\n")) if p)


def sections(xml):
    """A version's operative text as [key, number, action, text]: key "EDC:70022" for a code section (one entry per
    section a bill section adds or amends), "" for an uncodified section; number is the bill's own ("SEC. 2.5.")."""
    body = xml[xml.find("<caml:Bill "):]
    out = []
    for m in re.finditer(r"(?s)<caml:BillSection\b[^>]*>(.*?)</caml:BillSection>", body):
        s = m.group(1)
        num = re.search(r"<caml:Num>([^<]*)</caml:Num>", s)
        num = num.group(1).strip() if num else ""
        line = re.search(r'(?s)<caml:ActionLine\b([^>]*)>(.*?)</caml:ActionLine>', s)
        action, code = "", ""
        if line:
            a = re.search(r'action="(\w+)"', line.group(1))
            action = a.group(1) if a else ""
            c = re.search(r'urn:caml:codes:(\w+)', line.group(1))
            code = c.group(1) if c else ""
        laws = list(re.finditer(r"(?s)<caml:LawSection\b[^>]*>\s*<caml:Num>([^<]*)</caml:Num>(.*?)</caml:LawSection>", s))
        if code and laws:
            for x in laws:
                out.append([f"{code}:{x.group(1).strip().rstrip('.')}", num, action, plain(x.group(2))])
        elif code:
            out.append([f"{code}:?", num, action, ""])  # a repeal: no text
        else:
            out.append(["", num, action, plain(re.sub(r"(?s)<caml:Num>.*?</caml:Num>", "", s))])
    return out


def rows_of(data):
    for line in data.decode("utf-8", "replace").split("\n"):
        if line.count("\t"):
            yield [None if x == "NULL" else x.strip("`") for x in line.rstrip("\r").split("\t")]


# --- Downloading ------------------------------------------------------------------------------------------------

def needed(session):
    """The versions the match reads, from the session's saved tables (the zip they came from names the files): {version
    id: (bill, role, date, its .lob file)}; role "dead" (a regular-session bill's latest version, until it's
    enrolled: which bills died is decided when matching), "dead-intro" (its introduced version), "law" (a chaptered
    version, special sessions' too: "ABX1-5") or "twin-intro" (a possible twin's introduced version, for convert.py's
    twins() only)."""
    from states.ca.convert import rows
    bills = {r[0]: r for r in rows(session, "BILL") or () if r[3] in KINDS and (r[1] or "").startswith(str(session))}
    versions = defaultdict(list)
    for r in rows(session, "BILL_VERSION") or ():
        if r[1] in bills and len(r) > 14 and r[14]:
            versions[r[1]].append(r)
    want = {}
    for bid, b in bills.items():
        p = f"{b[3]}{b[4]}"
        vs = sorted(versions[bid], key=lambda r: (r[3] or "", -int(r[2] or 0)))
        if not vs:
            continue
        chap = [r for r in vs if r[4] == "Chaptered"]
        if chap:
            name = p if b[2] == "0" else f"{b[3]}X{b[2]}-{b[4]}"
            want[chap[-1][0]] = (name, "law", chap[-1][3][:10], chap[-1][14])
        elif b[2] == "0" and not any(r[4] == "Enrolled" for r in vs):
            # (Not a bill enrolled and sent to the governor: vetoed, or waiting.)
            latest = next((r for r in vs if r[0] == b[10]), vs[-1])
            want[latest[0]] = (p, "dead", latest[3][:10], latest[14])
            if vs[0][0] != latest[0]:
                want[vs[0][0]] = (p, "dead-intro", vs[0][3][:10], vs[0][14])
    # (Also the introduced version of each possible twin, for states/ca/convert.py's twins(), when it isn't read for the
    # match already: a law's or an enrolled bill's. The match leaves these out: load().)
    for bid, (p, vid, day, lob) in possible_twins(bills, versions).items():
        if vid not in want and lob:
            want[vid] = (p, "twin-intro", day, lob)
    return want


def possible_twins(bills, versions):
    """{bill id: (number, introduced version id, its date, its .lob file)} for the regular-session AB and SB bills whose
    subject as introduced (spacing, case and punctuation aside) exactly one bill of the other house shares, introduced
    within 60 days of each other; budget bills ("Budget Act of 2025") left out (states/ca/convert.py's twins())."""
    from datetime import date
    by = defaultdict(list)
    for bid, b in bills.items():
        if b[2] != "0" or b[3] not in ("AB", "SB"):
            continue
        vs = sorted(versions[bid], key=lambda r: (r[3] or "", -int(r[2] or 0)))
        intro = next((r for r in vs if r[4] == "Introduced"), None)
        if not intro or not intro[3]:
            continue
        subj = re.sub(r"[^a-z0-9]", "", (intro[6] or "").lower())
        if subj and not subj.startswith("budgetactof"):
            by[subj].append((bid, f"{b[3]}{b[4]}", intro[0], intro[3][:10], intro[14] if len(intro) > 14 else None))
    out = {}
    for xs in by.values():
        if len(xs) == 2 and {xs[0][1][0], xs[1][1][0]} == {"A", "S"} and \
                abs((date.fromisoformat(xs[0][3]) - date.fromisoformat(xs[1][3])).days) <= 60:
            for bid, p, vid, day, lob in xs:
                out[bid] = (p, vid, day, lob)
    return out


def raw_folder(z):
    """A local copy of a zip's files from the measurements (data/ca/raw/<zip>-<its date>/, written by an earlier
    version of this script), read when it's there; never written."""
    h = head(z.url)
    return os.path.join(P.DATA, "raw", f"{z.url.rsplit('/', 1)[1]}-{re.sub(r'[^A-Za-z0-9]+', '', h[1])[:24]}") if h else ""


def read(z, names, gap, raw=None):
    """{name: bytes}, from the local copy where it has them, else the zip."""
    out, todo = {}, []
    for n in names:
        f = os.path.join(raw, n + ".gz") if raw else ""
        if f and os.path.exists(f):
            out[n] = gzip.open(f).read()
        else:
            todo.append(n)
    if todo:
        out.update(z.read(todo, gap=gap))
    return out


def ids(session):
    try:
        return set(json.load(open(cache_path(session) + ".ids")))
    except (OSError, ValueError):
        return set()


def load_cache(session):
    try:
        with gzip.open(cache_path(session), "rt") as f:
            return json.load(f)
    except (OSError, ValueError, EOFError):
        return {}


def save_cache(session, cache):
    with gzip.open(cache_path(session) + ".tmp", "wt") as f:
        json.dump(cache, f, ensure_ascii=False)
    os.replace(cache_path(session) + ".tmp", cache_path(session))
    json.dump(sorted(cache), open(cache_path(session) + ".ids", "w"))


def parse(vid, x):
    """A version's file -> {"title", "secs"}, or None when the file isn't this version's (the zip was replaced while it
    was being read). The file writes the number padded: "20210AB__001698AMD" for 20210AB1698AMD."""
    x = x.decode("utf-8", "replace")
    m = re.search(r"<caml:Id>([^<]+)</caml:Id>", x)
    if not m or re.sub(r"([A-Z]+)_*0*(?=\d)", r"\1", m.group(1)) != vid:
        return None
    title = re.search(r"(?s)<caml:Title>(.*?)</caml:Title>", x)
    return {"title": plain(title.group(1)) if title else "", "secs": sections(x)}


def update(session, z, got=None, until=None, lobs=None):
    """Read the versions needed (needed()) that haven't been, from z, the zip the session's tables were saved from: first
    from got ({.lob name: bytes} texts.py has just read out of it), then the rest in batches until `until` (a time).
    lobs: {version id: its .lob file} when z is another zip (the session's own, once the daily zip the tables came from
    has been replaced). Versions no longer needed are dropped. True when no more than MISSING of them are left to read."""
    need = needed(session)
    if not need:
        return False
    have = ids(session)
    todo = [v for v in need if v not in have]
    gone = have - need.keys()
    if not todo and not gone:
        return True
    cache = load_cache(session)
    todo = [v for v in need if v not in cache]
    lob = (lambda v: need[v][3]) if lobs is None else lobs.get
    bad, new = 0, 0
    if todo:
        by_lob = {need[v][3]: v for v in todo} if lobs is None else {}
        for name, x in (got or {}).items():
            if name in by_lob:
                r = parse(by_lob[name], x)
                if r:
                    cache[by_lob[name]] = r
                    new += 1
        rest = sorted((v for v in todo if v not in cache and lob(v) in z.files), key=lambda v: z.files[lob(v)][0])
        raw = raw_folder(z) if rest and os.path.isdir(os.path.join(P.DATA, "raw")) else None
        for i in range(0, len(rest), 400):
            if until and time.time() > until:
                print(f"  {session}: time's up; {len(rest) - i} versions left for the next run")
                break
            batch = rest[i:i + 400]
            try:
                texts = read(z, [lob(v) for v in batch], 2 << 20, raw)
            except SystemExit as e:  # the server failing: the next run goes on
                print(f"  {session}: {e}")
                break
            for v in batch:
                r = parse(v, texts.get(lob(v), b""))
                if r:
                    cache[v] = r
                    new += 1
                else:
                    bad += 1
    cache = {v: cache[v] for v in need if v in cache}
    save_cache(session, cache)
    left = len(need) - len(cache)
    print(f"{session}: bill texts for matching: {new} read, {len(gone)} dropped, {len(cache)} of {len(need)} kept"
          + (f" ({bad} didn't match their version, left for next time)" if bad else ""))
    return left <= MISSING * len(need)


def prior_law(session, until=None):
    """Existing law before the session: every code section as the previous session's zip has it and the previous
    session's chaptered bills' sections, as "key<TAB>text" lines in data/ca/<session>/prior_law/ (code-<n>.txt.gz,
    bills.txt.gz), read CHUNK sections at a time until `until`, once a session (the previous session's zip is final). True
    when it's all in."""
    d = prior_dir(session)
    if os.path.exists(os.path.join(d, "done.json")):
        return True
    os.makedirs(d, exist_ok=True)
    url = f"{BASE}/pubinfo_{session - 2}.zip"
    h = head(url)
    if not h:
        print(f"  {session}: {url} isn't there")
        return False
    plan_path = os.path.join(d, "plan.json.gz")
    try:
        with gzip.open(plan_path, "rt") as f:
            plan = json.load(f)
    except (OSError, ValueError, EOFError):
        plan = None
    if plan and plan["modified"] != h[1]:  # the zip was replaced: start again
        for f in os.listdir(d):
            os.remove(os.path.join(d, f))
        plan = None
    t0 = time.time()
    zp = Zip(url)
    if not plan:
        g = zp.read(["LAW_SECTION_TBL.dat", "BILL_TBL.dat", "BILL_VERSION_TBL.dat"])
        code = [[r[14], f"{r[1]}:{(r[2] or '').rstrip('.')}"] for r in rows_of(g["LAW_SECTION_TBL.dat"]) if r[14]]
        code.sort(key=lambda x: zp.files.get(x[0], (0,))[0])
        prev = {r[10] for r in rows_of(g["BILL_TBL.dat"]) if r[3] in KINDS and r[10]}
        chap = [r[14] for r in rows_of(g["BILL_VERSION_TBL.dat"]) if r[0] in prev and r[4] == "Chaptered" and r[14]]
        plan = {"source": url, "modified": h[1], "code": code, "bills": chap}
        with gzip.open(plan_path, "wt") as f:
            json.dump(plan, f)
        print(f"  {session}: existing law to read: {len(code)} code sections and {len(chap)} chaptered bills of {session - 2}")
    raw = raw_folder(zp) if os.path.isdir(os.path.join(P.DATA, "raw")) else None
    pieces = [(f"code-{i // CHUNK:03d}.txt.gz", plan["code"][i:i + CHUNK]) for i in range(0, len(plan["code"]), CHUNK)]
    pieces.append(("bills.txt.gz", plan["bills"]))
    for name, part in pieces:
        out = os.path.join(d, name)
        if os.path.exists(out):
            continue
        if until and time.time() > until:
            print(f"  {session}: time's up; existing law {sum(os.path.exists(os.path.join(d, n)) for n, _ in pieces)} "
                  f"of {len(pieces)} pieces read")
            return False
        try:
            got = read(zp, [x[0] if isinstance(x, list) else x for x in part], 1 << 20 if name != "bills.txt.gz" else 2 << 20, raw)
        except SystemExit as e:
            print(f"  {session}: {e}")
            return False
        lines = []
        if name == "bills.txt.gz":
            for lob in part:
                for k, num, a, t in sections(got.get(lob, b"").decode("utf-8", "replace")):
                    if t:
                        lines.append(f"{k}\t{t.replace(chr(10), ' ')}")
        else:
            for lob, k in part:
                t = plain(got.get(lob, b"").decode("utf-8", "replace"))
                if t:
                    lines.append(f"{k}\t{t.replace(chr(10), ' ')}")
        with gzip.open(out + ".tmp", "wt") as f:
            f.write("\n".join(lines) + "\n")
        os.replace(out + ".tmp", out)
    size = sum(os.path.getsize(os.path.join(d, n)) for n, _ in pieces)
    json.dump({"source": url, "modified": h[1], "pieces": len(pieces), "sections": len(plan["code"]),
               "bills": len(plan["bills"])}, open(os.path.join(d, "done.json"), "w"))
    os.remove(plan_path)
    print(f"  {session}: existing law read ({len(plan['code'])} code sections, {len(plan['bills'])} chaptered bills of "
          f"{session - 2}; {size / 1e6:.0f} MB) in {time.time() - t0:.0f} s")
    return True


def outcome(session):
    """Bill number -> stage, from the session's local tables (states/ca/convert.py)."""
    from states.ca.convert import load_session
    recs, _, _, _ = load_session(session)
    return {r["nums"][0]: r["stage"] for r in recs}


def due(session, need, have):
    """Whether the session needs matching: a chaptered law (read) the last match didn't have, or new rules."""
    laws = sorted(v for v, x in need.items() if x[1] == "law" and v in have)
    res = load_result(session)
    return bool(laws) and (not res or res.get("version") != VERSION or res.get("laws") != laws)


def run(session, until=None, match_until=None):
    """fetch.py's step for each session from FIRST, after the tables: read the versions still missing (from the zip the
    tables came from, if it hasn't changed since) and existing law, until `until`; then match, when due, if it's not past
    `match_until`."""
    from email.utils import parsedate_to_datetime
    need = needed(session)
    if not need:
        return
    missing = need.keys() - ids(session)
    # (A few versions whose files never match, left once the rest are in, aren't read again every run; a law is.)
    if (len(missing) > MISSING * len(need) or any(need[v][1] == "law" for v in missing)) and not (until and time.time() > until):
        try:
            src = json.load(open(os.path.join(folder(session), "source.json")))
        except (OSError, ValueError):
            src = None
        h = src and head(src["source"])
        if h and parsedate_to_datetime(h[1]).isoformat() == src["modified"]:
            update(session, Zip(src["source"]), None, until)
        elif src and head(f"{BASE}/pubinfo_{session}.zip"):
            # (The daily zip the tables came from has been replaced, as after a session ends: the session's own zip,
            # whose files are numbered by its own version table.)
            z = Zip(f"{BASE}/pubinfo_{session}.zip")
            lobs = {r[0]: r[14] for r in rows_of(z.read(["BILL_VERSION_TBL.dat"])["BILL_VERSION_TBL.dat"]) if len(r) > 14 and r[14]}
            update(session, z, None, until, lobs)
    if not prior_law(session, until):
        return
    have = ids(session)
    left = len(need.keys() - have)
    if left > MISSING * len(need):
        print(f"  {session}: {left} of {len(need)} bill texts still to read before matching")
        return
    if due(session, need, have):
        if match_until and time.time() > match_until:
            print(f"  {session}: matching waits for the next run")
            return
        match(session)


def load(session):
    """{"versions": {version id: {"bill", "role", "date", "title", "secs"}}}: the versions needed, as far as they've been
    read."""
    need = needed(session)
    cache = load_cache(session)
    return {"versions": {v: {"bill": need[v][0], "role": need[v][1], "date": need[v][2], **cache[v]}
                         for v in need if v in cache and need[v][1] != "twin-intro"}}


def prior(session, data):
    """(every shingle of existing law that also appears in the session's texts, {a dead version's code section: the
    shingles of its existing text}): from prior_law/, read whole each match (about 100 s): a dead bill's language found
    anywhere in existing law isn't its own: a new section modeled on an old one (a pilot program, a commission, a tax
    credit written like an earlier one) would otherwise match any law modeled the same way."""
    wanted, keys = set(), set()
    for v in data["versions"].values():
        for k, num, a, t in v["secs"]:
            if t:
                wanted |= shingles(t)
            if v["role"] != "law" and k and not k.endswith("?"):
                keys.add(k)
    old, base = set(), defaultdict(set)
    d = prior_dir(session)
    for name in sorted(os.listdir(d)) if os.path.isdir(d) else ():
        if not name.endswith(".txt.gz"):
            continue
        with gzip.open(os.path.join(d, name), "rt") as f:
            for line in f:
                k, _, t = line.rstrip("\n").partition("\t")
                sh = shingles(t)
                old |= sh & wanted
                if k in keys:
                    base[k] |= sh
    if not old:
        print(f"  no existing law in {d}: run `fetch {session}` first; using only this session's laws")
    return old, base


# --- Matching ---------------------------------------------------------------------------------------------------

WORD = re.compile(r"[a-z0-9]+(?:[.,'’][a-z0-9]+)*")


def words(text):
    # Subdivision letters and numbers ("(a)", "(2)") are left out: a law renumbers them.
    return WORD.findall(re.sub(r"\(\w{1,4}\)", " ", text.lower()))


def shingles(text):
    w = words(text)
    return {hash(tuple(w[i:i + SHINGLE])) for i in range(len(w) - SHINGLE + 1)}


def contingent(num):
    """A double-jointing section ("SEC. 2.5."), operative only if another bill is enacted too."""
    return bool(re.match(r"(?:SEC\.|SECTION)\s*\d+\.\d+\.?$", num))


MAINTENANCE = re.compile(r"Maintenance of the codes", re.I)


def kinds(session, vs):
    """Each version's subject and kind, from the local tables: "budget" (a Budget Committee's bill: the Budget Act and
    its trailer bills), "committee" (another committee's, often an omnibus), or "member"."""
    from states.ca.convert import rows
    subject = {r[0]: r[6] or "" for r in rows(session, "BILL_VERSION")}
    lead = {}
    for r in rows(session, "BILL_VERSION_AUTHORS"):
        if r[4] == "LEAD_AUTHOR":
            lead.setdefault(r[0], []).append(r[3] or "")
    for vid, v in vs.items():
        v["subject"] = subject.get(vid, "")
        names = lead.get(vid, [])
        if any(re.search(r"Committee on Budget", n) for n in names) or re.match(r"Budget Acts? of", v["subject"]):
            v["kind"] = "budget"
        elif any(n.startswith("Committee on") for n in names):
            v["kind"] = "committee"
        else:
            v["kind"] = "member"


def match(session, quiet=False):
    t0 = time.time()
    data = load(session)
    vs = data["versions"]
    stage = outcome(session)
    kinds(session, vs)
    laws = {vid: v for vid, v in vs.items() if v["role"] == "law"}
    # (Only bills that stopped before the governor: the versions read include every bill not chaptered.)
    dead = {vid: v for vid, v in vs.items() if v["role"] != "law" and stage.get(v["bill"], 9) <= 3}
    # Each law's shingles, by section kind; contingent sections left out.
    law_sh = {}
    for vid, v in laws.items():
        law_sh[vid] = set().union(*[shingles(t) for k, num, a, t in v["secs"] if t and not contingent(num)])
    # Each law's text of each code section, for the base of dead versions dated after it.
    law_sec = defaultdict(list)
    for vid, v in laws.items():
        for k, num, a, t in v["secs"]:
            if k and t and not contingent(num):
                law_sec[k].append((v["date"], vid, t))
    old, base_sh = prior(session, {"versions": {**laws, **dead}})
    # Each dead version's own language, before the boilerplate filter: shingle -> the dead sections' keys it's in.
    # Only passages of at least MIN_RUN shingles in a row count (about 25 words written new): Legislative Counsel makes
    # the same small edits to every section a bill touches ("his or her" to "their", "shall not" for "may not"), so two
    # bills amending one section share many short changes while their substance differs (AB 485 of 2023's 24-hour
    # credit report rule isn't in the housing omnibus that rewrote the same section).
    own = {}
    loose = defaultdict(set)  # each dead version's sections whose words may count in any section a law adds
    for vid, v in dead.items():
        sh = defaultdict(set)
        for k, num, a, t in v["secs"]:
            if not t or contingent(num):
                continue
            if not k or "ADD" in a:
                loose[vid].add(k)
            mine = set(shingles(t)) - old
            if k:
                mine -= base_sh.get(k, set())
                for d, lv, lt in law_sec.get(k, ()):
                    if d < v["date"]:
                        mine -= shingles(lt)
            w = words(t)
            hs = [hash(tuple(w[i:i + SHINGLE])) for i in range(len(w) - SHINGLE + 1)]
            for i, j in runs([h in mine for h in hs]):
                if j - i >= MIN_RUN:
                    for h in hs[i:j]:
                        sh[h].add(k)
        own[vid] = sh
    # Boilerplate: shingles in more than DF_MAX bills (dead and laws alike, a bill counted once).
    df = Counter()
    per_bill = defaultdict(set)
    for vid, s in own.items():
        per_bill[dead[vid]["bill"]].update(s)
    for vid, s in law_sh.items():
        per_bill[laws[vid]["bill"]] |= s
    for s in per_bill.values():
        df.update(s)
    common = {h for h, n in df.items() if n > DF_MAX}
    for vid in own:
        for h in common & own[vid].keys():
            del own[vid][h]
    # Index the dead versions' language, then read each law's sections once. A dead section's words count in a law's
    # section with the same number, or one the law adds or leaves uncodified, not in a code section the law amends
    # under another number: a dead bill adding a section modeled on an existing one (a second tax credit written like
    # the first) would otherwise match any law that restates the first. And only a section the dead bill adds or leaves
    # uncodified counts in another number the law adds: an amendment's new words belong to the section it amends
    # (SB 555 of 2025's cost-of-living wording for workers' compensation earnings, Labor Code 4453, matched AB 2646's
    # new farmworker wage section, 1208).
    index = defaultdict(list)
    for vid, s in own.items():
        if len(s) >= MIN_NEW:
            for h in s:
                index[h].append(vid)
    found = defaultdict(set)  # (dead version, law) -> shared shingles
    for lvid, v in laws.items():
        if MAINTENANCE.match(v["subject"]):
            continue  # "Maintenance of the codes": restates existing law
        for k, num, a, t in v["secs"]:
            if not t or contingent(num):
                continue
            anywhere = not k or "ADD" in a
            for h in shingles(t):
                for dv in index.get(h, ()):
                    if k in own[dv][h] or (anywhere and own[dv][h] & loose[dv]):
                        found[(dv, lvid)].add(h)
    hits = defaultdict(Counter)
    for (dv, lvid), hs in found.items():
        hits[dv][lvid] = len(hs)
    # A law's own language (against existing law and the earlier laws), for telling twins.
    law_own = {}
    for lvid, v in laws.items():
        sh = set()
        for k, num, a, t in v["secs"]:
            if not t or contingent(num):
                continue
            s = shingles(t) - old
            if k:
                s -= base_sh.get(k, set())
                for d, lv, lt in law_sec.get(k, ()):
                    if d < v["date"] and lv != lvid:
                        s -= shingles(lt)
            sh |= s
        law_own[lvid] = sh - common
    results = {}
    for dv, c in hits.items():
        v = dead[dv]
        if v["bill"] in {laws[l]["bill"] for l in c} or stage.get(v["bill"], 9) > 3:
            continue
        n = len(own[dv])
        # Only a law chaptered after this version: a version written later restates what that law already enacted
        # (a 2024 bill extending a 2023 trailer bill's program), and its text can't have gone into it.
        c = Counter({lvid: k for lvid, k in c.items() if laws[lvid]["date"] > v["date"]})
        for lvid, k in c.most_common(3):
            share = k / n
            if share >= MIN_SHARE and k >= MIN_NEW:
                lo = law_own[lvid]
                back = len(lo & own[dv].keys()) / max(1, len(lo))
                kind = "twin" if back >= MUTUAL else "part"
                r = {"law": laws[lvid]["bill"], "share": round(share, 3), "shared": k, "own": n, "lawOwn": len(lo),
                     "back": round(back, 3), "kind": kind, "version": v["role"], "date": v["date"], "_v": dv, "_l": lvid,
                     "lawDate": laws[lvid]["date"], "lawKind": laws[lvid]["kind"], "deadKind": v["kind"],
                     "title": v["subject"] + " | " + v["title"][:200],
                     "lawTitle": laws[lvid]["subject"] + " | " + laws[lvid]["title"][:200]}
                best = results.get(v["bill"])
                if not best or (r["share"], r["shared"]) > (best["share"], best["shared"]):
                    results[v["bill"]] = r
                break
    # For reading: the dead bill's own language that is in the law, and what isn't (the longest passages of each).
    for r in results.values():
        dv, lvid = r.pop("_v"), r.pop("_l")
        lsh = law_sh[lvid]
        found, missing = [], []
        for k, num, a, t in dead[dv]["secs"]:
            if not t or contingent(num):
                continue
            w = words(t)
            hs = [hash(tuple(w[i:i + SHINGLE])) for i in range(len(w) - SHINGLE + 1)]
            for flags, out in (([h in own[dv] and h in lsh for h in hs], found),
                               ([h in own[dv] and h not in lsh for h in hs], missing)):
                for i, j in runs(flags):
                    out.append((j - i, f"[{num} {k or 'uncodified'}] " + " ".join(w[i:min(j + SHINGLE - 1, i + 70)])))
        r["found"] = [x for _, x in sorted(found, reverse=True)[:3]]
        r["missing"] = [x for _, x in sorted(missing, reverse=True)[:3]]
    candidates = {v["bill"] for vid, v in dead.items() if len(own[vid]) >= MIN_NEW}
    # (The laws matched against, so fetch.py matches again only when there's a new one.)
    json.dump({"session": session, "version": VERSION, "made": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "settings": {"shingle": SHINGLE, "df_max": DF_MAX, "min_new": MIN_NEW, "min_share": MIN_SHARE,
                            "mutual": MUTUAL},
               "laws": sorted(laws), "dead": len({v["bill"] for v in dead.values()}), "candidates": len(candidates),
               "matches": results}, open(result_path(session) + ".tmp", "w"), indent=1, ensure_ascii=False)
    os.replace(result_path(session) + ".tmp", result_path(session))
    if not quiet:
        report(session, results, len({v["bill"] for v in dead.values()}), len(candidates), time.time() - t0)
    return results, data, own, law_sh


def report(session, results, ndead, ncand, secs):
    print(f"{session}: {ndead} dead bills, {ncand} with {MIN_NEW}+ shingles of their own language; "
          f"{len(results)} matched ({sum(r['kind'] == 'part' for r in results.values())} part of a larger law, "
          f"{sum(r['kind'] == 'twin' for r in results.values())} twins); {secs:.0f} s")
    print(f"  budget mirrors (a Budget Committee bill matching the other house's trailer law) "
          f"{sum(mirror(r) for r in results.values())}, others {sum(not mirror(r) for r in results.values())}")
    print("  by version: " + ", ".join(f"{k} {n}" for k, n in Counter(r["version"] for r in results.values()).items()))
    top = Counter(r["law"] for r in results.values() if r["kind"] == "part")
    print("  laws taking in the most: " + ", ".join(f"{law} {n}" for law, n in top.most_common(12)))


def runs(flags):
    """[(start, end)] of the True runs in a list of flags."""
    out, i = [], 0
    while i < len(flags):
        if flags[i]:
            j = i
            while j < len(flags) and flags[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out


def evidence(session, bill, data=None, verbose=False, res=None):
    """What a reader needs to judge a match: the dead bill's digest, and for each of its sections how much of its text
    is in the law, where, the longest passage found and the longest one not found."""
    res = res or load_result(session)["matches"].get(bill)
    if not res:
        print(f"{bill}: no match")
        return
    data = data or load(session)
    vs = data["versions"]
    dv = next(v for v in vs.values() if v["bill"] == bill and v["role"] == res["version"])
    lv = next(v for v in vs.values() if v["bill"] == res["law"] and v["role"] == "law")
    try:
        digest = json.load(open(os.path.join(P.DATA, f"texts_{session}.json"))).get(bill, {}).get("statement", "")
    except OSError:
        digest = ""
    where = {}
    for k, num, a, t in lv["secs"]:
        if t and not contingent(num):
            for h in shingles(t):
                where.setdefault(h, f"{num} {k or 'uncodified'}")
    print(f"== {bill} ({res['version']}, {res['date']}): {res['title'][:250]}")
    print(f"-> {res['law']} ({res['lawDate']}, {res.get('lawKind', '')}): {res['lawTitle'][:250]}")
    print(f"   share {res['share']} of {res['own']} shingles, law's own language back {res['back']} of {res['lawOwn']}, {res['kind']}")
    if digest:
        print("   digest (latest version): " + digest.split("\n")[0][:500])
    for x in res.get("found", []):
        print("   + " + x)
    for x in res.get("missing", []):
        print("   - " + x)
    for k, num, a, t in dv["secs"]:
        if not t:
            continue
        w = words(t)
        hs = [hash(tuple(w[i:i + SHINGLE])) for i in range(len(w) - SHINGLE + 1)]
        ins = [h in where for h in hs]
        cov = sum(ins) / max(1, len(ins))
        found = Counter(where[h] for h in hs if h in where)
        print(f"   {num} {k or 'uncodified'} {a}: {len(w)} words, {cov:.0%} in the law"
              + (f" (in {', '.join(f'{s}' for s, _ in found.most_common(2))})" if found else ""))
        if verbose:
            r_in = max(runs(ins), key=lambda r: r[1] - r[0], default=None)
            r_out = max(runs([not x for x in ins]), key=lambda r: r[1] - r[0], default=None)
            if r_in and cov > 0.05:
                print("      found: " + " ".join(w[r_in[0]:min(r_in[1] + SHINGLE - 1, r_in[0] + 60)]))
            if r_out and cov < 0.98 and r_out[1] - r_out[0] > 3:
                print("      not found: " + " ".join(w[r_out[0]:min(r_out[1] + SHINGLE - 1, r_out[0] + 40)]))
    print()


def mirror(r):
    """A dead budget bill matching a budget law: the other house's copy of a trailer bill (about four in five matches)."""
    return r.get("deadKind") == "budget" and r.get("lawKind") == "budget"


def sample(session, n, seed=1, others=False):
    """A random sample of matches; `others`: leave out the budget mirrors, which are always right and crowd the rest."""
    res = load_result(session)["matches"]
    if others:
        res = {b: r for b, r in res.items() if not mirror(r)}
    data = load(session)
    random.seed(seed)
    for b in sorted(random.sample(sorted(res), min(n, len(res)))):
        evidence(session, b, data, verbose=True)



if __name__ == "__main__":
    cmd, session = sys.argv[1], int(sys.argv[2])
    if cmd == "fetch":
        # (No time limit: the texts from the zip the session's tables came from, then existing law.)
        src = json.load(open(os.path.join(folder(session), "source.json")))
        h = head(src["source"])
        from email.utils import parsedate_to_datetime
        if h and parsedate_to_datetime(h[1]).isoformat() == src["modified"]:
            update(session, Zip(src["source"]))
        else:
            print(f"{session}: the zip the tables came from has changed since; run states/ca/fetch.py first")
        prior_law(session)
    elif cmd == "match":
        match(session)
    elif cmd == "show":
        evidence(session, sys.argv[3], verbose=True)
    elif cmd == "sample":
        sample(session, int(sys.argv[3]) if len(sys.argv) > 3 else 30, others="others" in sys.argv[4:])

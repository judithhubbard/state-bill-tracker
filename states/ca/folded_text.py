#!/usr/bin/env python3
"""California bills that didn't become law on their own but whose text became law inside another bill of the same
session (a budget trailer bill, an omnibus bill, a bill amended to carry it, or an identical bill), found by comparing
the bills' texts. A measurement (2026-12-01, the owner's test): not wired into the build, and nothing sets `partOf`.

How it compares (precision first):
  - A dead bill (a regular-session AB or SB that stopped before the governor) is read in its latest version and its
    introduced one; each law (every chaptered AB or SB of the session, special sessions' too) in its chaptered version.
    A law counts only when it was chaptered after the dead version was written: a later version restates what an
    earlier law already enacted.
  - California's bill text prints every amended code section whole, so two bills amending one section share all of
    the section's existing words. A dead bill's own language is what's left after taking away existing law: every
    code section as the previous session's zip has it (LAW_SECTION_TBL, about 160,000 sections, the law about a month
    before the session: `existing`), the previous session's chaptered bills (its last year's laws take effect on
    January 1, after that snapshot), and this session's laws chaptered before the dead version (same section). Taking
    away the whole code, not just the section, matters: new sections modeled on old ones (a pilot program, a
    commission, a tax credit) otherwise match any law modeled the same way (AB 2687 of 2024 and Malibu's camera law).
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
  - Measured 2026-12-01 (notes/todo.md): 2023-24 read whole at 0.6: 64 budget mirrors right; of 29 others, 15 of 16 at
    0.75 or more right (one partly), 10 of 13 between 0.6 and 0.75.

Texts: data/ca/fulltext_<session>.json.gz (downloaded once by `fetch`: the versions named above out of the session's
pubinfo zip, and the sections they touch out of the previous session's; read by HTTP range, states/ca/pubinfo.py, and
kept in data/ca/raw/ so a run cut short resumes), data/ca/existing_<session>.bin (`existing`). Results:
data/ca/folded_text_<session>.json.

Usage:
  python3 states/ca/folded_text.py fetch 2023        download the texts (about 60 MB zipped, 20-30 minutes)
  python3 states/ca/folded_text.py existing 2023     existing law's words (about 90 MB zipped, 15 minutes)
  python3 states/ca/folded_text.py match 2023        match, print counts, write the results
  python3 states/ca/folded_text.py show 2023 AB123   the evidence for one dead bill: its own language found in the law
  python3 states/ca/folded_text.py sample 2023 30    a random sample of matches, with evidence, for reading
  python3 states/ca/folded_text.py sample 2023 30 others    ... leaving out the budget mirrors
"""
import gzip, html, json, os, random, re, sys, time
from collections import Counter, defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.ca import profile as P
from states.ca.pubinfo import BASE, Zip

SHINGLE = 7        # words per shingle
DF_MAX = 6         # a shingle in more than this many bills of the session is boilerplate
MIN_NEW = 40       # a dead bill needs this many shingles of its own language (about 50 words)
MIN_SHARE = 0.75   # ... and this share of them in the law's text (0.6-0.75 read 2023: 10 of 13 right)
MIN_RUN = 20       # a passage of the dead bill's own counts only when this many shingles in a row are new
MUTUAL = 0.6       # a law whose own language is this much the dead bill's is its twin
KINDS = ("AB", "SB")


def path(session, what="fulltext"):
    ext = {"fulltext": "json.gz", "existing": "bin"}.get(what, "json")
    return os.path.join(P.DATA, f"{what}_{session}.{ext}")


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

def cached_read(z, names, gap):
    """z.read(names), resumable: each file is kept in data/ca/raw/<zip>-<its date>/ as it arrives, in batches, and a
    batch that fails on the network is tried again after a pause (a run once lost 40 minutes to a DNS outage)."""
    from states.ca.pubinfo import head
    stamp = re.sub(r"\W+", "", (head(z.url) or (0, "x"))[1])[:24]
    folder = os.path.join(P.DATA, "raw", f"{z.url.rsplit('/', 1)[1]}-{stamp}")
    os.makedirs(folder, exist_ok=True)
    out, todo = {}, []
    for n in names:
        f = os.path.join(folder, n + ".gz")
        if os.path.exists(f):
            out[n] = gzip.open(f).read()
        else:
            todo.append(n)
    todo.sort(key=lambda n: z.files.get(n, (0,))[0])
    for i in range(0, len(todo), 400):
        batch = todo[i:i + 400]
        for attempt in range(8):
            try:
                got = z.read(batch, gap=gap)
                break
            except SystemExit as e:
                print(f"  {e}; trying again in {60 * (attempt + 1)} s", flush=True)
                time.sleep(60 * (attempt + 1))
        else:
            raise SystemExit("gave up")
        for n, b in got.items():
            with gzip.open(os.path.join(folder, n + ".gz.tmp"), "wb") as f:
                f.write(b)
            os.replace(os.path.join(folder, n + ".gz.tmp"), os.path.join(folder, n + ".gz"))
            out[n] = b
        print(f"  {min(i + 400, len(todo))} of {len(todo)} files read", flush=True)
    return out


def outcome(session):
    """Bill number -> stage, from the session's local tables (states/ca/convert.py)."""
    from states.ca.convert import load_session
    recs, _, _, _ = load_session(session)
    return {r["nums"][0]: r["stage"] for r in recs}


def fetch(session):
    t0 = time.time()
    stage = outcome(session)
    z = Zip(f"{BASE}/pubinfo_{session}.zip")
    got = z.read(["BILL_TBL.dat", "BILL_VERSION_TBL.dat"])
    bills = {r[0]: r for r in rows_of(got["BILL_TBL.dat"]) if r[3] in KINDS and (r[1] or "").startswith(str(session))}
    versions = defaultdict(list)
    for r in rows_of(got["BILL_VERSION_TBL.dat"]):
        if r[1] in bills and r[14]:
            versions[r[1]].append(r)
    want = {}  # vid -> (bill, role, date, lob)
    for bid, b in bills.items():
        p = f"{b[3]}{b[4]}"
        vs = sorted(versions[bid], key=lambda r: (r[3] or "", -int(r[2] or 0)))
        if not vs:
            continue
        if b[2] == "0" and stage.get(p, 9) <= 3:
            latest = next((r for r in vs if r[0] == b[10]), vs[-1])
            intro = vs[0]
            want[latest[0]] = (p, "dead", latest[3][:10], latest[14])
            if intro[0] != latest[0]:
                want[intro[0]] = (p, "dead-intro", intro[3][:10], intro[14])
        chap = [r for r in vs if r[4] == "Chaptered"]
        if chap:
            name = p if b[2] == "0" else f"{b[3]}X{b[2]}-{b[4]}"
            want[chap[-1][0]] = (name, "law", chap[-1][3][:10], chap[-1][14])
    print(f"{session}: {len(want)} versions to read ({sum(1 for v in want.values() if v[1] == 'law')} laws)")
    texts = cached_read(z, [v[3] for v in want.values()], 2 << 20)
    out = {"versions": {}, "base": {}}
    size = 0
    for vid, (p, role, date, lob) in want.items():
        x = texts.get(lob, b"").decode("utf-8", "replace")
        size += len(x)
        m = re.search(r"<caml:Id>([^<]+)</caml:Id>", x)
        if not m or re.sub(r"([A-Z]+)_*0*(?=\d)", r"\1", m.group(1)) != vid:
            print(f"  {vid}: file doesn't match, skipped")
            continue
        title = re.search(r"(?s)<caml:Title>(.*?)</caml:Title>", x)
        out["versions"][vid] = {"bill": p, "role": role, "date": date, "title": plain(title.group(1)) if title else "",
                                "secs": sections(x)}
    print(f"  read {size / 1e6:.0f} MB of bill text")
    # Existing law: the sections the dead bills touch, as the previous session's zip has them, and the previous
    # session's chaptered texts of those sections (its last year's laws, effective after that snapshot).
    keys = {s[0] for v in out["versions"].values() if v["role"] != "law" for s in v["secs"] if s[0] and not s[0].endswith("?")}
    zp = Zip(f"{BASE}/pubinfo_{session - 2}.zip")
    g = zp.read(["LAW_SECTION_TBL.dat", "BILL_TBL.dat", "BILL_VERSION_TBL.dat"])
    lobs = {}
    for r in rows_of(g["LAW_SECTION_TBL.dat"]):
        k = f"{r[1]}:{(r[2] or '').rstrip('.')}"
        if k in keys and r[14]:
            lobs[r[14]] = k
    law = cached_read(zp, list(lobs), 1 << 20)
    base = defaultdict(list)
    for lob, k in lobs.items():
        base[k].append(plain(law.get(lob, b"").decode("utf-8", "replace")))
    prev = {r[10] for r in rows_of(g["BILL_TBL.dat"]) if r[3] in KINDS and r[10]}
    chap = [r[14] for r in rows_of(g["BILL_VERSION_TBL.dat"]) if r[0] in prev and r[4] == "Chaptered" and r[14]]
    for x in cached_read(zp, chap, 2 << 20).values():
        for k, num, action, text in sections(x.decode("utf-8", "replace")):
            if k in keys and text:
                base[k].append(text)
    out["base"] = base
    with gzip.open(path(session), "wt") as f:
        json.dump(out, f, ensure_ascii=False)
    print(f"  existing law: {len(lobs)} code sections, {len(chap)} chaptered bills of {session - 2}; "
          f"{path(session)} {os.path.getsize(path(session)) / 1e6:.1f} MB; {time.time() - t0:.0f} s")


def existing(session):
    """Every shingle of existing law that also appears in the session's texts: the whole code as the previous session's
    zip has it (LAW_SECTION_TBL, about 160,000 sections) and the previous session's chaptered bills, kept as
    data/ca/existing_<session>.bin (64-bit hashes; the script runs with PYTHONHASHSEED=0 so they're the same each run).
    A dead bill's language found anywhere in existing law isn't its own: a new section modeled on an old one (a pilot
    program, a commission, a tax credit written like an earlier one) would otherwise match any law modeled the same way."""
    from array import array
    t0 = time.time()
    data = load(session)
    wanted = set()
    for v in data["versions"].values():
        for k, num, a, t in v["secs"]:
            if t:
                wanted |= shingles(t)
    zp = Zip(f"{BASE}/pubinfo_{session - 2}.zip")
    g = zp.read(["LAW_SECTION_TBL.dat", "BILL_TBL.dat", "BILL_VERSION_TBL.dat"])
    lobs = sorted({r[14] for r in rows_of(g["LAW_SECTION_TBL.dat"]) if r[14]}, key=lambda n: zp.files.get(n, (0,))[0])
    prev = {r[10] for r in rows_of(g["BILL_TBL.dat"]) if r[3] in KINDS and r[10]}
    chap = [r[14] for r in rows_of(g["BILL_VERSION_TBL.dat"]) if r[0] in prev and r[4] == "Chaptered" and r[14]]
    found = set()
    for i in range(0, len(lobs), 10000):
        for x in cached_read(zp, lobs[i:i + 10000], 1 << 20).values():
            found |= shingles(plain(x.decode("utf-8", "replace"))) & wanted
        print(f"  {min(i + 10000, len(lobs))} of {len(lobs)} code sections: {len(found)} shingles shared", flush=True)
    for x in cached_read(zp, chap, 2 << 20).values():
        for k, num, a, t in sections(x.decode("utf-8", "replace")):
            if t:
                found |= shingles(t) & wanted
    with open(path(session, "existing"), "wb") as f:
        array("q", sorted(found)).tofile(f)
    print(f"{session}: {len(found)} of {len(wanted)} shingles are in existing law ({len(lobs)} code sections, "
          f"{len(chap)} chaptered bills of {session - 2}); {time.time() - t0:.0f} s")


def load_existing(session):
    from array import array
    a = array("q")
    try:
        with open(path(session, "existing"), "rb") as f:
            a.frombytes(f.read())
    except OSError:
        print(f"  no {path(session, 'existing')}: run `existing {session}` first; using only the sections' own base")
    return set(a)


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


def load(session):
    with gzip.open(path(session), "rt") as f:
        return json.load(f)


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
    dead = {vid: v for vid, v in vs.items() if v["role"] != "law"}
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
    base_sh = {k: set().union(*[shingles(t) for t in ts]) for k, ts in data["base"].items()}
    old = load_existing(session)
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
    json.dump({"session": session, "settings": {"shingle": SHINGLE, "df_max": DF_MAX, "min_new": MIN_NEW,
                                                "min_share": MIN_SHARE, "mutual": MUTUAL},
               "dead": len({v["bill"] for v in dead.values()}), "candidates": len(candidates), "matches": results},
              open(path(session, "folded_text"), "w"), indent=1, ensure_ascii=False)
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
    res = res or json.load(open(path(session, "folded_text")))["matches"].get(bill)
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
    res = json.load(open(path(session, "folded_text")))["matches"]
    if others:
        res = {b: r for b, r in res.items() if not mirror(r)}
    data = load(session)
    random.seed(seed)
    for b in sorted(random.sample(sorted(res), min(n, len(res)))):
        evidence(session, b, data, verbose=True)


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # the same shingle hashes every run (existing_<session>.bin)
        os.execve(sys.executable, [sys.executable] + sys.argv, {**os.environ, "PYTHONHASHSEED": "0"})
    cmd, session = sys.argv[1], int(sys.argv[2])
    if cmd == "fetch":
        fetch(session)
    elif cmd == "existing":
        existing(session)
    elif cmd == "match":
        match(session)
    elif cmd == "show":
        evidence(session, sys.argv[3], verbose=True)
    elif cmd == "sample":
        sample(session, int(sys.argv[3]) if len(sys.argv) > 3 else 30, others="others" in sys.argv[4:])

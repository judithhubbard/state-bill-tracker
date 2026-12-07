#!/usr/bin/env python3
"""What each amendment changed in an Illinois bill (2026-12-05; notes/version-diffs.md section 7, states/il/NOTES.md):
the bill panel's "What changed since it was introduced", as Texas's, Washington's and New Jersey's.

The texts are in the General Assembly's file repository (ftp.ilga.gov/Legislation/<GA>/<HB|SB>/, read with fetch.py's
own requests: one every 10 seconds, robots.txt's Crawl-delay). Which amendments were adopted comes from each bill's
status file (fetch.py already downloads them): "House Committee Amendment No. 1 Adopted ...", "Senate Floor Amendment
No. 2 Adopted", and the Legislative Reference Bureau's synopsis of each adopted amendment in its synopsis block. A bill
with an adopted amendment gets these versions, oldest first:

- "I", the bill as introduced (10400HB1697.htm);
- the first house's amendments: "E", the bill as that house passed it (engrossed, "eng"), on the day it passed; or, before
  it passes, the last adopted amendment when it replaces everything after the enacting clause (its text is the whole
  bill), e.g. "HC1" (House Committee Amendment No. 1), on the day it was adopted;
- the other house's amendments: "F", the bill as both houses passed it (enrolled, "enr"), on the day it passed both; or,
  before that, the other house's last adopted amendment when it replaces everything (e.g. "SF2").

Amendments of instructions ("on page 3, line 7, by replacing ...") aren't a text; a bill whose only later text would be
one has no record yet (its amendments' synopses are already in "What it does"). Each version's step is led by the
Legislative Reference Bureau's synopses of the amendments it took in (from the last one that replaced everything), as
New York's sponsor's memo leads.

Kept (in the Illinois job's Actions cache, data/il, not git): data/il/<GA>/version_texts.json.gz (each file read once,
states/il/version_diff.py's read(), compactly: a version's text doesn't change; read again only if the folder listing's
date for it changes), data/il/<GA>/version_listing.json (the two folder listings: names, dates, sizes), and
data/il/version_diffs_<session>.json.gz, the records (states/version_common.py's work_out()).

A first copy (2025-26: about 1,050 amended bills, about 2,400 files) takes about 7 hours of requests at one every 10
seconds, read `minutes` a run (laws first, then the bills acted on last); after that a run reads only new versions.

Usage: python3 states/il/version_diffs.py <year> --recompute [--only HB1697,SB64]   (works the records out again from
the saved texts; never reads the repository: fetch.py does that, on GitHub)
"""
import json, os, re, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import version_common as C  # noqa: E402
from states.il import profile as P  # noqa: E402
from states.il import version_diff as T  # noqa: E402

FIRST = 2025     # the first session with records (the site shows them on the current session's page and the one before)
# Raise when version_diff.py's reading or the shared wording changes: the next run works every record out again from the
# saved texts (no reading).
RULES = 1
REWRITE = "Replaces everything after the enacting clause."
MAX_BYTES = 3_000_000   # a longer file (the budget's implementation bills, hundreds of pages) isn't compared
LISTING_EVERY = 20 * 3600
ADOPTED = re.compile(r"^(House|Senate) (Committee|Floor) Amendment No\. (\d+) Adopted\b")
PASSED = re.compile(r"^Third Reading - (?:Short Debate - |Standard Debate - |Consideration \w+ - )?Passed\b")
ACT = re.compile(r"<statusdate>([^<]*)</statusdate><chamber>([^<]*)</chamber><action>(.*?)</action>", re.S)


def ga_of(session):
    return P.assembly_of(session)


def texts_path(session):
    return os.path.join(P.DATA, str(ga_of(session)), "version_texts.json.gz")


def listing_path(session):
    return os.path.join(P.DATA, str(ga_of(session)), "version_listing.json")


def diffs_path(session):
    return os.path.join(P.DATA, f"version_diffs_{session}.json.gz")


def iso(d):
    m = re.match(r"(\d+)/(\d+)/(\d{4})", d or "")
    return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else ""


def clean(x):
    from states.il.convert import text
    return text(re.sub(r"<[^>]+>", " ", x or ""))


def plan(session, listed):
    """{bill: {"vs": [(code, day, file name)], "tops": {code: [(amendment title, synopsis)]}, "rank": (law, last day),
    "want": [file names that would be read]}} for the bills with an adopted amendment. listed: {file name: "date time
    size"} from the folder listings (a version not listed yet isn't planned)."""
    from states.il.convert import folder
    import glob
    ga = ga_of(session)
    out = {}
    for f in glob.glob(os.path.join(folder(session), "*.xml")):
        m = re.search(r"(\d{5})(HB|SB)(\d{4})\.xml$", f)
        if not m:
            continue
        t = open(f, encoding="utf-8", errors="replace").read()
        if "Amendment No." not in t:
            continue
        kind, num = m.group(2), m.group(3)
        bill = f"{kind}{int(num)}"
        stem = f"{ga}00{kind}{num}"
        block = re.search(r"<actions>(.*?)</actions>", t, re.S)   # (not <lastaction>, which comes first)
        acts = [(iso(d), clean(ch), clean(a)) for d, ch, a in ACT.findall(block.group(1) if block else "")]
        acts = [a for a in acts if a[0]]
        if not acts:
            continue
        # The adopted amendments' synopses (the block's titles: "House Committee Amendment No. 1 ").
        block = re.search(r"<synopsis>(.*?)</synopsis>", t, re.S)
        syn = {}
        for title, rest in re.findall(r"<synopsistitle>(.*?)</synopsistitle>(.*?)(?=<synopsistitle>|$)", block.group(1) if block else "", re.S):
            title = clean(title)
            body = re.search(r"<SynopsisText>(.*?)</SynopsisText>", rest, re.S)
            if body and re.fullmatch(r"(?:House|Senate) (?:Floor|Committee) Amendment No\. \d+", title):
                syn[title] = clean(body.group(1))
        adopted, seen = [], set()
        for day, ch, a in acts:
            am = ADOPTED.match(a)
            if am and am.group(0) not in seen:
                seen.add(am.group(0))
                title = f"{am.group(1)} {am.group(2)} Amendment No. {am.group(3)}"
                adopted.append({"day": day, "h": am.group(1)[0], "code": f"{am.group(1)[0]}{am.group(2)[0]}{am.group(3)}",
                                "title": title, "syn": syn.get(title, ""),
                                "file": f"{stem}{'ham' if am.group(1) == 'House' else 'sam'}{int(am.group(3)):03d}.htm"})
        if not adopted:
            continue
        origin = kind[0]
        passed = next((d for d, ch, a in acts if ch.startswith({"H": "House", "S": "Senate"}[origin]) and PASSED.match(a)), "")
        both = next((d for d, ch, a in acts if a.startswith("Passed Both Houses")), "")
        first = [a for a in adopted if a["h"] == origin]
        second = [a for a in adopted if a["h"] != origin]
        intro = f"{stem}.htm"
        if intro not in listed:
            continue
        vs, tops = [("I", acts[0][0], intro)], {}

        def later(group, code, whole, day):
            """The version that took in `group`'s amendments: the whole text (eng/enr) once it exists, else the last
            amendment when it replaces everything."""
            if whole in listed and day:
                return (code, day, whole)
            last = group[-1]
            if last["syn"].startswith(REWRITE) and last["file"] in listed:
                return (last["code"], last["day"], last["file"])
            return None
        for group, code, whole, day in ((first, "E", f"{stem}eng.htm", passed), (second, "F", f"{stem}enr.htm", both)):
            if not group:
                continue
            v = later(group, code, whole, day)
            if not v:
                break
            code = v[0]
            vs.append(v)
            # (From the last amendment that replaced everything: the earlier ones' words were replaced too.)
            k = max((i for i, a in enumerate(group) if a["syn"].startswith(REWRITE)), default=0)
            said = [(a["title"], a["syn"]) for a in group[k:] if a["syn"]]
            if said:
                tops[code] = said
        if len(vs) < 2:
            continue
        law = any(re.match(r"Public Act|Governor Approved|Effective Date", a) for _, _, a in acts)
        out[bill] = {"vs": vs, "tops": tops, "rank": (1 if law else 0, acts[-1][0])}
    return out


def drop_big(pl, listed):
    """A file too long to compare (over MAX_BYTES): its bill gets no record. Returns those bills."""
    big = {b for b, p in pl.items() if any(size_of(listed.get(n)) > MAX_BYTES for _, _, n in p["vs"])}
    for b in big:
        pl.pop(b)
    return big


def size_of(stamp):
    try:
        return int(stamp.split()[-1])
    except (AttributeError, ValueError, IndexError):
        return 0


_OF = r"(?:No\. \d+|[^.:]){0,160}?"     # "the introduced bill", "the bill, as amended by Senate Amendment No. 1"
_CHANGES = r"(?:,? and makes|,? with)? (?:these|the following|certain) changes?(?: that include the following)?[.:]"
BOILER = re.compile(r"^(?:Replaces everything after the enacting clause(?: with the (?:provisions|contents) of " + _OF + _CHANGES +
                    r"|\.)\s*)?(?:Reinserts (?:the )?(?:provisions|contents) of " + _OF + r"(?:" + _CHANGES + r"|\.)\s*)?")


def top_words(said):
    """The synopses as the step's lead: one amendment's, or each with its name ("House Committee Amendment No. 1: ...").
    Their stock opening ("Replaces everything after the enacting clause. Reinserts the provisions of the introduced
    bill with these changes.") is left out: the list says when the bill was largely rewritten, and the opening would
    take the two sentences shown."""
    said = [(t, BOILER.sub("", w).strip() or w) for t, w in said]
    if len(said) == 1:
        title, words = said[0]
        return C.tidy(words), f"From the Legislative Reference Bureau's synopsis of {title}."
    each = max(160, 600 // len(said))
    names = [t for t, _ in said]
    label = f"From the Legislative Reference Bureau's synopses of {', '.join(names[:-1])} and {names[-1]}."
    return " ".join(f"{t}: {C.tidy(w, each)}" for t, w in said), label


def run(session, minutes, get, listing, out_of_time=lambda: False):
    """fetch.py's step: read the texts still missing (at most `minutes`, and never past fetch.py's own time), then work
    out the records. get(url) -> the page or None; listing(url) -> {file name: "date time size"}. Returns the number
    of files left for the next run."""
    if session < FIRST:
        return 0
    ga = ga_of(session)
    base = "https://ftp.ilga.gov"
    lp = listing_path(session)
    try:
        saved_listing = json.load(open(lp))
    except (OSError, ValueError):
        saved_listing = {"at": 0, "files": {}}
    listed = saved_listing["files"]
    saved = C.load_gz(texts_path(session), {"v": {}, "at": {}, "skip": {}})
    for k in ("at", "skip"):
        saved.setdefault(k, {})

    def wanted(pl):
        out, seen = [], set()
        for b in sorted(pl, key=lambda b: pl[b]["rank"], reverse=True):
            for _, _, name in pl[b]["vs"]:
                stamp = listed.get(name)
                if name in saved["skip"] and saved["skip"][name] == stamp:
                    continue
                if name in saved["v"] and saved["at"].get(name) in (None, stamp):
                    continue
                if name not in seen:
                    seen.add(name)
                    out.append(name)
        return out
    pl = plan(session, listed)
    # The folder listings: on a first copy, and again when a bill has passed a house or had an amendment adopted since
    # (a version planned from its status file that the saved listing doesn't have), at most every LISTING_EVERY.
    stale = time.time() - saved_listing.get("at", 0) > LISTING_EVERY
    if not listed or (stale and new_versions(session, listed)):
        fresh = {}
        for kind in ("HB", "SB"):
            got = listing(f"{base}/Legislation/{ga}/{kind}/")
            if not got:
                fresh = None
                break
            fresh.update({n: s for n, s in got.items() if re.fullmatch(rf"{ga}00{kind}\d{{4}}(?:eng|enr|[hs]am\d{{3}})?\.htm", n)})
        if fresh:
            listed = fresh
            json.dump({"at": time.time(), "files": listed}, open(lp + ".tmp", "w"))
            os.replace(lp + ".tmp", lp)
            pl = plan(session, listed)
    big = drop_big(pl, listed)
    want = wanted(pl)
    print(f"  version diffs {session}: {len(pl)} amended bills with a later text ({len(big)} too long to compare); "
          f"{len(want)} files to read", file=sys.stderr, flush=True)
    start, done = time.time(), 0
    amend = {n for p in pl.values() for c, _, n in p["vs"] if c not in ("I", "E", "F")}
    before = {n: p["vs"][k - 1][2] for p in pl.values() for k, (_, _, n) in enumerate(p["vs"]) if k}
    for name in want:
        if time.time() - start > minutes * 60 or out_of_time():
            break
        page = get(f"{base}/Legislation/{ga}/{name[7:9]}/{name}")
        done += 1
        if not page or '<td class="number">' not in page:
            continue
        if name in amend:
            # (Its title: the version's before it, unless the amendment replaces the title; that version comes first in
            # the reading order.)
            prev = saved["v"].get(before.get(name)) or [""]
            d = T.read_amendment(page, prev[0])
        else:
            d = T.read(page)
        if d and d["tokens"]:
            saved["v"][name] = C.pack(d)
            saved["at"][name] = listed.get(name)
            saved["skip"].pop(name, None)
        else:
            saved["skip"][name] = listed.get(name)
        if done % 30 == 0:
            C.save_gz(texts_path(session), saved)
    if done:
        C.save_gz(texts_path(session), saved)
    left = len(want) - done
    if left:
        print(f"  version diffs {session}: {left} files left for the next run (one request every 10 seconds)",
              file=sys.stderr, flush=True)
    records(session, pl, saved)
    return left


def new_versions(session, listed):
    """Whether a bill's status file now calls for a version the saved listing doesn't have (it passed a house, or had an
    amendment adopted, since the listing was read)."""
    from states.il.convert import folder
    import glob
    ga = ga_of(session)
    for f in glob.glob(os.path.join(folder(session), "*.xml")):
        m = re.search(r"(\d{5})(HB|SB)(\d{4})\.xml$", f)
        if not m:
            continue
        t = open(f, encoding="utf-8", errors="replace").read()
        stem = f"{ga}00{m.group(2)}{m.group(3)}"
        if "Amendment No." in t and re.search(r"Amendment No\. \d+ Adopted", t):
            for am in re.finditer(r"<action>(House|Senate) (?:Committee|Floor) Amendment No\. (\d+) Adopted", t):
                if f"{stem}{'ham' if am.group(1) == 'House' else 'sam'}{int(am.group(2)):03d}.htm" not in listed:
                    return True
            if "Passed Both Houses" in t and f"{stem}enr.htm" not in listed:
                return True
            if "Third Reading" in t and "Passed" in t and f"{stem}eng.htm" not in listed:
                return True
    return False


def records(session, pl, saved, only=None):
    need = {b: [(c, d, n) for c, d, n in p["vs"]] for b, p in pl.items()}
    # A replaced-everything amendment's title: the version before it's (read_amendment() was given it when read).
    tops = {b: {c: top_words(s) for c, s in p["tops"].items()} for b, p in pl.items() if p["tops"]}
    return C.work_out(diffs_path(session), need, saved["v"], tops, T.eff, T.about, RULES, only)


def for_page(recs, session):
    return C.for_page(recs, diffs_path(session))


def main():
    args = sys.argv[1:]
    session = int(args[0])
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    if "--recompute" not in args:
        raise SystemExit("states/il/fetch.py reads the texts (on GitHub, one request every 10 seconds); here only "
                         "--recompute works the records out again from the saved texts")
    if os.path.exists(diffs_path(session)) and not only:
        os.remove(diffs_path(session))
    try:
        listed = json.load(open(listing_path(session)))["files"]
    except (OSError, ValueError, KeyError):
        listed = {}
    pl = plan(session, listed)
    drop_big(pl, listed)
    records(session, pl, C.load_gz(texts_path(session), {"v": {}, "at": {}, "skip": {}}), only)


if __name__ == "__main__":
    main()

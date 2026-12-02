""""What it does" for Arizona bills with no summary of any kind: a lead quoted from the bill's own text as introduced
(states/billtext_lead.py; no AI). The owner's request, 2026-12-01; states/az/NOTES.md, "What it does from the bill's text".

Which bills: those with neither a Summary of Legislation entry (books.py: every measure that passed) nor a House bill
summary or Senate fact sheet (summaries.py: written when a committee or the floor takes a bill up), so mostly bills no
committee heard, about two in five of a session's bills. Bills whose staff document is listed but not read yet wait
for it (the staffs' words come first), as do years whose documents Open States hasn't listed in full yet.

Where: www.azleg.gov/legtext/<56>leg/<1R|2R>/bills/<HB2001>P.htm, the introduced version ("P"), which robots.txt
allows (Crawl-delay: 120; /DocumentsForBill.asp, the bill's document list, is disallowed). Every bill of 2023 and 2024
in Open States' bulk files lists its "Introduced Version" at exactly that address (1,675 of 1,675 and 1,798 of 1,798,
checked 2026-12-01), and azleg.py's resolutions() has read 2025's and 2026's resolutions from it. A 404 is noted in
data/az/azleg/texts_missing.json and asked for again after a month.

The page is Word's HTML (windows-1252). Wording an amendment adds is <span class=UP> (blue, shown in capitals by the
style sheet; the text itself is in ordinary case), struck wording <span class=O>; `page_html()` turns both into the
inline styles billtext_lead.paragraphs() reads, and drops the hidden START_STATUTE/END_STATUTE markers. "Section 1." and
"Sec. 2." mark the bill's sections; an uncodified section's heading follows its mark ("Sec. 2. Requirements for
enactment; two-thirds vote"), and the boilerplate ones (BOILER_HEAD) are left out. In a new chapter or section ("is
amended by adding chapter 18, to read:") each statute ("6-1802. Student loan ombudsman", then its wording, all of it
added) counts as a section of new law of its own, as in Texas.

Kept in data/az/<year>/leads.json by bill ({"url", "sections"}: billtext_lead's sections, compacted; the introduced
text never changes, so each is read once, ever); the lead is worked out each build (`entries()`), so a rule change needs
no download. azleg.py's texts_step() reads them, after the agendas and the staff summaries (see `todo()`).
"""
import glob, json, os, re, sys, time
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states import billtext_lead as L
from states.az import books as B, summaries as SUM

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DATA = os.path.join(ROOT, "data", "az")
MISSING = os.path.join(DATA, "azleg", "texts_missing.json")

# The bill's own sections ("Section 1.", "Sec. 2."), and, as marked below, a new statute ("SECTION 6-1802.").
MARK = re.compile(r"^\s*(?:SECTION|Section|Sec\.)\s+(\d+[A-Za-z]?(?:-[\d.]*\d[A-Za-z]?)?)\.(?!\d)\s*")
STATUTE = re.compile(r"^(\d+-\d+(?:\.\d+)?[A-Z]?)\.\s+\S")
# Uncodified sections that aren't what the bill does (their heading follows the mark).
DEFS = re.compile(r"^In this (?:article|chapter|title|section|subsection|act)(?:, unless the context otherwise requires)?:", re.I)
# A statute's construction clause ("This chapter does not increase or decrease or otherwise affect any rights ...", HB 2909
# of 2026): what the bill doesn't do.
NOT_AFFECT = re.compile(r"^(?:This|The provisions of this) (?:chapter|article|section|act) (?:does|do|shall) not ", re.I)
BOILER_HEAD = re.compile(r"^(?:Requirements? for enactment|Effective date|Delayed effective date|Emergency|Retroactiv|"
                         r"Short title|Severability|Exemption from rulemaking|Conforming legislation|Applicability|"
                         r"Construction|Delayed repeal|Repeal|Purpose of amendments|Legislative council|Rulemaking)", re.I)


def address(year, num):
    leg, reg = (year - 1913) // 2 + 1, "1R" if year % 2 else "2R"
    return f"/legtext/{leg}leg/{reg}/bills/{num}P.htm"


def page_html(body):
    t = body.decode("cp1252", "replace") if isinstance(body, bytes) else body
    k = t.find("WordSection2")  # (the cover page, title and sponsors before it, is left out)
    k = t.find("<div", k - 20) if k > 0 else -1
    t = t[k:] if k > 0 else t
    t = re.sub(r"<span\s+style=['\"]?display:\s*none['\"]?>[^<]*</span>", "", t, flags=re.I)
    t = re.sub(r"<span\s+class=['\"]?UP['\"]?>", "<span style='text-decoration:underline'>", t)
    return re.sub(r"<span\s+class=['\"]?O['\"]?>", "<span style='text-decoration:line-through'>", t)


def paras(body):
    """The text's paragraphs as (text, underlined) runs, with each new statute marked as a section of its own, and the
    heading after a section's mark taken off (kept in the returned {num: heading})."""
    ps = [r for r in L.paragraphs(page_html(body)) if L.text_of(r)]
    lower = set(re.findall(r"\b[a-z]{4,}\b", " ".join(L.text_of(r) for r in ps)))
    ps = [recase(r, lower) for r in ps]
    out, heads = [], {}
    for k, runs in enumerate(ps):
        t = L.text_of(runs)
        m = STATUTE.match(t)
        if m and not any(u for x, u in runs if x.strip()) and k + 1 < len(ps):
            nxt = ps[k + 1]
            added = sum(len(x) for x, u in nxt if u and x.strip())
            if added > 0.8 * len(L.text_of(nxt)):  # (a statute the bill adds: all of its wording is new)
                out.append([(f"SECTION {m.group(1)}.", True)])
                continue
        m = MARK.match(t)
        if m:
            rest = t[m.end():].strip()
            if rest and len(rest) < 200 and not re.search(r"[.:]$", rest) and not L.AMEND.search(rest) and not L.NEW.search(rest) \
                    and not L.REPEAL.search(rest):
                heads[m.group(1)] = rest  # "Sec. 2. Requirements for enactment; two-thirds vote": the text follows
                out.append([(t[:m.end()].strip(), False)])
                continue
        if not m:
            runs = numbered(runs)
        out.append(runs)
    return out, heads


def recase(runs, lower):
    """Added wording is shown in capitals by the page's style sheet, so a draft sometimes types words in capitals inside
    it ("a government mass SURVEILLANCE network", SB 1003 of 2027), and starts a sentence in lower case ("(B) before
    submitting ..."): such a word is written as the bill writes it elsewhere (a word never written in lower case, such as
    AHCCCS, stays), and a paragraph's added wording starts with a capital."""
    out, first = [], True
    for x, u in runs:
        if u:
            def fix(m, x=x):
                w = m.group(0)
                if w.lower() not in lower or re.match(r"\.\s*\d", x[m.end():]):
                    return w  # (and a citation's abbreviation: "102 STAT. 2467", SB 1706 of 2024, stays as written)
                before = x[:m.start()]
                start = re.search(r"(?:^\s*|[.!?]\s+|^\s*\(?[A-Za-z0-9]{1,2}[.)]\s*)$", before) and (first or before.strip())
                return w.capitalize() if start else w.lower()
            x = re.sub(r"\b[A-Z]{4,}\b", fix, x)
            if first and x.strip():
                x = re.sub(r"^(\s*(?:\(?[A-Za-z0-9]{1,2}[.)]\s+)?)([a-z])", lambda m: m.group(1) + m.group(2).upper(), x)
        if x.strip():
            first = False
        out.append((x, u))
    return out


def numbered(runs):
    """Arizona's subsection and paragraph numbers in billtext_lead's form: "A. The ..." -> "(A) The ...", "1. Receive ..."
    -> "(1) Receive ...", so unnumber() takes them off and a lead-in's list ("... must:") reads as one."""
    runs = list(runs)
    for i, (x, u) in enumerate(runs):
        if not x.strip():
            continue
        runs[i] = (re.sub(r"^(\s*)([A-Za-z]|\d{1,2})\.(?:\s|\xa0)+(?=\S)", lambda m: f"{m.group(1)}({m.group(2).upper()}) ", x), u)
        break
    return runs


def cite(head):
    """"Section 15-2402, Arizona Revised Statutes, is amended" -> "A.R.S. § 15-2402"."""
    m = re.search(r"\bSections? (\d+-\d+(?:\.\d+)?)", head)
    return f"A.R.S. § {m.group(1)}" if m and "Revised Statutes" in head else ""


def sections(body):
    ps, heads = paras(body)
    secs = L.split(ps, cite, MARK)
    for s in secs:
        # (Arizona's definitions are a statute of their own: "In this article, unless the context otherwise requires:")
        if BOILER_HEAD.match(heads.get(s["num"], "")) or (s["paras"] and DEFS.match(s["paras"][0])):
            s["paras"], s["added"] = [], []
        while s["paras"] and NOT_AFFECT.match(re.sub(r"^\([A-Za-z0-9]{1,3}\)\s*", "", s["paras"][0])):
            s["paras"] = s["paras"][1:]  # (a construction clause first: what the statute does comes after it)
    return L.compact(secs)


def path(year):
    return os.path.join(DATA, str(year), "leads.json")


def load(year):
    try:
        with open(path(year), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(year, cache):
    os.makedirs(os.path.dirname(path(year)), exist_ok=True)
    with open(path(year) + ".tmp", "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(path(year) + ".tmp", path(year))


def _load(p, default):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def staff_covers(year, docs, missing):
    """{bill} a staff document covers or will: one saved whose what() says something, or one listed and still to read."""
    out = set()
    for num, ds in docs.items():
        saved = _load(SUM.saved_path(year, num), {})
        best = SUM.pick(ds, missing)
        if (saved.get("lines") and SUM.what(saved["lines"])) or (best and saved.get("url") != best[1]):
            out.add(num)
    return out


def _rank(b):
    """(went: 2 passed a house, 1 a committee acted, 0 neither; the latest action's day) of an Open States record."""
    acts = b.get("actions") or []
    cls = {c for a in acts for c in a.get("classification") or []}
    went = 2 if "passage" in cls else 1 if cls & {"committee-passage", "committee-passage-favorable",
                                                    "committee-passage-unfavorable", "committee-failure"} else 0
    return went, (b.get("latest_action_date") or "")[:10]


def todo(newest_only=False):
    """[(year, num, path)] to read, in order: the newest session first (next year's prefiled bills once there are any),
    then each year before; within a year the bills that went furthest, then the latest acted on. Only HB and SB bills
    (constitutional amendments show their official title), only years whose staff documents are listed in full, and
    only bills no Summary of Legislation entry or staff document covers."""
    summ_missing = _load(SUM.MISSING, {})
    missing = _load(MISSING, {})
    month_ago = time.strftime("%Y-%m-%d", time.gmtime(time.time() - 30 * 86400))
    years = sorted((int(os.path.basename(f)) for f in glob.glob(os.path.join(DATA, "[0-9]" * 4))
                    if glob.glob(os.path.join(f, "bills", "*.json"))), reverse=True)
    out = []
    for year in years[:1] if newest_only else years:
        idx = _load(SUM.index_path(year), {})
        if not idx.get("complete"):
            continue  # (its staff documents aren't all listed yet: a bill might have one)
        covered = set(B.summaries(os.path.join(DATA, "azleg", "books"), year)) | staff_covers(year, idx.get("bills") or {}, summ_missing)
        cache = load(year)
        rows = []
        for f in glob.glob(os.path.join(DATA, str(year), "bills", "[HS]B*.json")):
            num = os.path.basename(f)[:-5]
            u = address(year, num)
            if num in covered or num in cache or missing.get(u, "") > month_ago:
                continue
            b = _load(f, {})
            if "bill" not in (b.get("classification") or []):
                continue
            went, last = _rank(b)
            rows.append((-went, last, num))
        rows.sort(key=lambda r: (r[0], -int(r[1].replace("-", "") or 0), r[2]))
        out += [(year, num, address(year, num)) for _, _, num in rows]
    return out


def keep(year, num, url, body):
    """Saves a text's sections. A page the reader fails on is kept with no sections and the error (so one odd page
    isn't asked for again every run, ahead of the rest of the queue); delete its entry to read it again."""
    cache = load(year)
    try:
        cache[num] = {"url": url, "sections": sections(body)}
    except Exception as e:
        print(f"az bill texts: {num} of {year}: couldn't read the text ({type(e).__name__}: {e})", flush=True)
        cache[num] = {"url": url, "sections": [], "error": f"{type(e).__name__}: {e}"[:200]}
    save(year, cache)


def note_missing(url):
    m = _load(MISSING, {})
    m[url] = date.today().isoformat()
    os.makedirs(os.path.dirname(MISSING), exist_ok=True)
    with open(MISSING + ".tmp", "w") as f:
        json.dump(m, f, indent=0, sort_keys=True)
    os.replace(MISSING + ".tmp", MISSING)


def entries(year, titles=None):
    """Bill -> {"statement", "label"} for texts_<year>.json, from the texts read so far. titles: {bill: title} (what the
    page shows, so "Amends A.R.S. § ..." isn't repeated)."""
    out = {}
    for num, v in load(year).items():
        text, label = L.statement(L.lead(v["sections"]), "as introduced", (titles or {}).get(num, ""))
        if text:
            out[num] = {"statement": text, "label": label}
    return out


if __name__ == "__main__":
    # A count of what's left: python3 states/az/billtext.py
    left = todo()
    by = {}
    for y, _, _ in left:
        by[y] = by.get(y, 0) + 1
    print(f"az bill texts: {len(left)} to read ({', '.join(f'{y}: {n}' for y, n in sorted(by.items(), reverse=True))})")

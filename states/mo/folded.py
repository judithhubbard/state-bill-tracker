"""Bills whose contents became law inside a larger Missouri bill, as the Senate's own summary of that law says
(2026-12-03, notes/todo.md item 16).

Missouri passes much of its work in a few large bills: a substitute in the second house or a conference committee's adds
other bills' text, section by section. The Senate's summary of a Senate bill's truly agreed version (Senate Research,
data/mo/<year>/senate/bills/<SB4>.html, "CURRENT BILL SUMMARY") ends each provision with what it matches: "This provision
is identical to HB 141 (2025), HB 230 (2025), a provision in HB 1059 (2025), ... and similar to ...". Only a bill named
whole ("identical to HB 141 (2025)"), not "a provision in" or "provisions in" one (only part of it went in) nor "similar
to", of the law's own year, counts; and only when the summary is of the version that passed (its version line,
"CCS/HCS/SS/SCS/SB 68", is the page's Title, "CCS HCS SS SCS SB 68", and the LR number ends in T, truly agreed) and the
bill became law (signed, or law without the governor's signature). A cited bill whose own description shares no word
with the provision's paragraph is left out (a staff slip).

part_of_cited(session) (the profile's hook, read by states/part_of.py's fixed_for()): {the cited bill's number: [the
law's number, the summary's words, "cited"]}. The same for a House bill's truly agreed version (2026-12-10): the
House's own summaries don't name what they match, but the Senate writes one too ("Senate Summaries on House Bills",
senate/house_summaries/<HB>.html).

And from the other side (2026-12-10): a Senate bill that died whose own summary says all of it is in the law ("This act is
identical to provisions in the truly agreed to and finally passed SS#2/SCS/HB 199 (2025)"): only a line about the whole
act, the only such line in the summary, naming the law's truly agreed or conference version (the CCS, the last one). A
House bill that line calls identical, whole and as introduced ("identical to HB 1093 (2025)"), is in the law as well.
"""
import html as H_, json, os, re
import xml.etree.ElementTree as ET

# The cross-reference sentence about a provision: "This provision is identical to ...", "These provisions are identical
# to ...", "Certain provisions of this act are identical to ...". What follows "identical to", up to "similar" (which isn't
# the same text) or the sentence's end.
XREF = re.compile(r"(?:^|(?<=[.\n]))\s*(?:Certain |Some |Part of )?(?:This|These|The|this) (?:provisions?|act|sections?|part)\b"
                  r"(?: of (?:this|the) act)?(?: (?:has|contains) provisions| (?:is|are))? identical to (.*?)(?=\bsimilar\b|\.\s|\.$|\n|$)", re.S)
# One item of the list: "HB 141 (2025)", "SCS/SB 186 (2025)", "HCS/HBs 35, 1081, 1038 & 1016 (2025)", "a provision in HB
# 1059 (2025)", "provisions in SB 214 (2025)", "the perfected SS/SCS/SB 735 (2024)".
ITEM = re.compile(r"((?:a |certain |some )?provisions? (?:contained )?(?:in|of) |parts? of )?(?:the )?(?:perfected |truly agreed (?:to )?(?:and finally passed )?)?"
                  r"(?:[A-Z]{1,4}(?:#\d)?/)*(HJR|SJR|HB|SB)s? ((?:\d+(?:, | & |, & | and ))*\d+) \((\d{4})\)")
COMMON = {"provi", "modif", "creat", "relat", "requi", "establ", "repea", "curre", "secti", "missouri", "state", "certa", "inclu",
          "chang", "autho", "allow", "prohi", "under", "other", "depar", "gener", "count", "publi", "speci", "addit", "regar", "makes"}
stems = lambda t: {w[:5] for w in re.findall(r"[a-z]{5,}", (t or "").lower())} - COMMON


def _text(fragment):
    # (One space where staff typed two: "identical to a provision in  SCS/SB 1543 (2026)", in HB 2636's summary.)
    return re.sub(r"[ \xa0]{2,}", " ", H_.unescape(re.sub(r"<[^>]+>", " ", fragment or "")))


def summary(folder, n):
    """(the summary's version line, the page's Title field, its LR number, the summary's text, whether it became law) of a
    Senate bill's page, or None."""
    try:
        page = open(os.path.join(folder, "senate", "bills", f"{n}.html"), encoding="utf-8").read()
        acts = open(os.path.join(folder, "senate", "actions", f"{n}.html"), encoding="utf-8").read()
    except OSError:
        return None
    m = re.search(r"CURRENT BILL SUMMARY.*?text-content--preformatted[^>]*>(.*?)</div>", page, re.S)
    if not m:
        return None
    body = _text(m.group(1))

    def field(label):
        f = re.search(rf'detail-grid__label[^>]*>\s*{label}\s*</span>(.*?)</div>\s*</div>', page, re.S)
        return re.sub(r"\s+", " ", _text(f.group(1))).strip() if f else ""
    law = bool(re.search(r"Signed by Governor|Approved by Governor|Governor took no action", _text(acts)))
    return body.strip().split(" - ")[0].strip(), field("Title"), field("LR Number"), body, law


norm = lambda v: re.sub(r"[/\s]+", " ", v or "").strip().upper()
spaced = lambda n: re.sub(r"(?<=[A-Z])(?=\d)", " ", n)


def describe(folder, n):
    """A bill's own description: a House bill's long and short titles, a Senate bill's brief description."""
    if n.startswith("H"):
        try:
            root = ET.parse(os.path.join(folder, "house", "bills", f"{n}.xml")).getroot()
        except (OSError, ET.ParseError):
            return ""
        return f"{root.findtext('.//LongTitle') or ''} {root.findtext('.//ShortTitle') or ''}"
    try:
        raw = json.load(open(os.path.join(folder, "senate", "list.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    return next((r.get("briefDescription") or "" for r in raw if f"{r.get('billPrefix')}{r.get('billSuffix')}" == n
                 and r.get("session", "R") == "R"), "")


def version_now(folder, n):
    """A bill's current version as its house writes it ("SS#2 SCS HB 199", "SB 92"), or ""."""
    if n.startswith("H"):
        try:
            return ET.parse(os.path.join(folder, "house", "bills", f"{n}.xml")).getroot().findtext(".//CurrentBillString") or ""
        except (OSError, ET.ParseError):
            return ""
    s = summary(folder, n)
    return s[1] if s else ""


def cites(body, year):
    """[(a bill named whole, of the year, the words before the cross-reference, the version named: "HB 141 (2025)", how
    long the text about the provision is)] in a summary's text. A bill the summary also calls a source of only some
    provisions anywhere isn't whole (SB 1421 of 2026: "a provision contained in HS/HCS/HB 3068 (2026)", then "identical to
    HCS/HB 1990 (2026) and HS/HCS/HB 3068 & 3049 (2026)"), nor is a substitute for several bills ("HCS/HBs 35, 1081 &
    1016"): those are bigger than the part."""
    whole, part, last = [], set(), 0
    for m in XREF.finditer(body):
        partial = False
        for it in ITEM.finditer(m.group(1)):
            # (Once the list says "provisions in", the bills after it are parts too: "identical to HCS/HB 720 (2025) and
            # provisions in SS#2/HB 419 (2025), SCS/HCS/HB 943 (2025), HCS/SS/SB 7 (2025)", SB 150 of 2025.)
            partial = partial or bool(it.group(1))
            nums = [f"{it.group(2)}{n}" for n in re.findall(r"\d+", it.group(3))]
            if partial or len(nums) > 1:
                part.update(nums)
            elif it.group(4) == str(year):
                whole.append((nums[0], body[max(0, m.start() - 1500):m.start()], it.group(0), m.start() - last))
        last = m.end()
    # (In any cross-reference, "similar to a provision in HB 660" too: HB 199 of 2025 calls one provision identical to HB
    # 660, a bill of many parts, and another similar to a provision in it.)
    for sent in re.split(r"(?<=[^.]\.)\s|\n", body):
        at = re.search(r"\b(?:provisions?|parts?) (?:contained )?(?:in|of) (?!this|the act)", sent)
        for it in ITEM.finditer(sent[at.start():]) if at else []:
            part.update(f"{it.group(2)}{n}" for n in re.findall(r"\d+", it.group(3)))
    # (Nor one named whole after two different provisions: it's the two together, or more.)
    named = [w[0] for w in whole]
    return [w for w in whole if w[0] not in part and named.count(w[0]) == 1]


def same_version(named, now):
    """Whether the version a summary names ("the perfected HCS/HB 720 (2025)") is the bill's current one ("HCS HB 720"), or
    a committee's substitute for it, reported and not yet taken up ("SCS/SB 925", its page's title still "SB 925")."""
    m = re.search(r"((?:[A-Z]{1,4}(?:#\d)?[/ ])*(?:HB|SB) \d+) \(\d{4}\)$", named)
    return bool(now and m) and f" {norm(m.group(1))}".endswith(f" {norm(now)}")


def house_law(folder, n):
    """(the summary of a House bill's truly agreed version, or None; its final version, "SS#2 SCS HB 199"), when it
    became law, else (None, None)."""
    try:
        root = ET.parse(os.path.join(folder, "house", "bills", f"{n}.xml")).getroot()
    except (OSError, ET.ParseError):
        return None, None
    if not any(re.search(r"^Approved by Governor|^Signed by Governor|^Governor took no action", d.text or "") for d in root.iter("Description")):
        return None, None
    try:
        card = open(os.path.join(folder, "senate", "house_summaries", f"{n}.html"), encoding="utf-8").read()
    except OSError:
        card = ""
    m = re.search(r"text-content--preformatted[^>]*>(.*?)</div>", card, re.S)
    return (_text(m.group(1)) if m else None), root.findtext(".//CurrentBillString") or ""


# The one line of a Senate bill's summary about the whole act, up to what's only "similar".
WHOLE = re.compile(r"(?:^|\n)\s*This act is identical to (.*?)(?=,? (?:and )?(?:is |are |contains )?(?:substantially |nearly )?similar\b|\bsubstantially\b|\.\s|\.$|\n|$)", re.S)
ANY = re.compile(r"\b(?:This|These|The|this) (?:act|provisions?|sections?)\b[^.\n]{0,60}\b(?:identical|similar) to\b")
CITED = re.compile(r"(provisions? (?:contained )?(?:in|of) )?(?:the )?(truly agree(?:d)?(?: to)?(?: and finally passed)? (?:of )?)?((?:[A-Z]{1,4}(?:#\d)?/)*)(HB|SB)s? "
                   r"((?:\d+(?:, | & |, & | and ))*\d+)(?:, et al)? \((\d{4})\)")


def length(folder, n):
    """How long a bill's own summary is, the testimony aside: a guide to how much is in it."""
    if n.startswith("H"):
        try:
            t = open(os.path.join(folder, "house", "summaries", f"{n}.txt"), encoding="utf-8").read()
        except OSError:
            return 0
        t = re.split(r"\n\s*PROPONENTS", t)[0]
    else:
        t = (summary(folder, n) or [""] * 4)[3]
    return len(re.sub(r"\s+", " ", t))


def whole_act(folder, n, year, laws):
    """(the law a Senate bill's own summary says holds all of it, the bills it calls identical, whole and as introduced),
    or (None, []). laws: {a law's number: its final version}."""
    s = summary(folder, n)
    if not s:
        return None, []
    ver, body = s[0], s[3]
    lines = list(WHOLE.finditer(body))
    if len(lines) != 1 or len(ANY.findall(body)) != 1:
        return None, []
    law, same, partial = None, [], False
    final_of = lambda c: version_now(folder, c)
    for m in CITED.finditer(lines[0].group(1)):
        # ("to provisions in ..." covers every bill after it.)
        partial = partial or bool(m.group(1))
        nums = re.findall(r"\d+", m.group(5))
        c = m.group(4) + nums[0]
        if m.group(6) != str(year):
            continue
        final = laws.get(c)
        if final and c != n and (m.group(2) or ("CCS" in m.group(3) and norm(m.group(3) + m.group(4)) == norm(re.sub(r"s? [\d, &]+$", "", final)))):
            law = law or c
        elif not partial and len(nums) == 1 and c != n and same_version(m.group(0), final_of(c)):
            same.append(c)
    # (Its companions only when the summary is of the bill as introduced, the version the House's bill matches.)
    return law, (same if law and ver == f"{n[:2]} {n[2:]}" else [])


def part_of_cited(folder, year):
    """{a cited bill's number: [the law's number, where it's said, "cited"]} for a session's folder."""
    found, desc, laws = {}, {}, {}

    def take(n, ver, body):
        for c, around, named, room in cites(body, year):
            if c == n or c in found:
                continue
            # (The version named must be the bill as it is now: one that grew into a substitute isn't all in the law.
            # SB 841 of 2026, named as introduced for one provision of HB 2372, had become a bill of 50 pages.)
            if not same_version(named, version_now(folder, c)):
                continue
            # (Nor a bill of many parts called identical to one short provision: HB 202 of 2023.)
            if length(folder, c) > max(1500, 2.5 * room):
                continue
            if c not in desc:
                desc[c] = describe(folder, c)
            # (The cited bill's own description must share a word with the provision it's named after.)
            if not (stems(desc[c]) & stems(around)):
                continue
            said = f"The Senate's summary of {ver} says a provision is identical to {spaced(c)} ({year})"
            found[c] = [n, said, "cited"]

    d = os.path.join(folder, "senate", "bills")
    names = sorted(f[:-5] for f in os.listdir(d)) if os.path.isdir(d) else []
    names = [n for n in names if re.fullmatch(r"SB\d+", n)]
    for n in names:
        s = summary(folder, n)
        if not s or not s[4]:
            continue
        ver, title, lr, body, _ = s
        # (Only a summary of the version that passed: the truly agreed one.)
        if not lr.endswith("T") or norm(ver) != norm(title):
            continue
        laws[n] = title
        take(n, ver, body)
    d = os.path.join(folder, "house", "bills")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        n = f[:-4]
        if re.fullmatch(r"HB\d+", n):
            body, final = house_law(folder, n)
            if final:
                laws[n] = final
            if body:
                take(n, body.strip().split(" - ")[0].strip(), body)
    for n in names:
        if n in laws:
            continue
        law, same = whole_act(folder, n, year, laws)
        for c in ([n] + same) if law else []:
            said = f"The Senate's summary of {spaced(n)} says it is identical to " + (
                f"provisions in {laws[law]}, which became law" if c == n else f"{spaced(c)} and to provisions in {laws[law]}, which became law")
            found.setdefault(c, [law, said, "cited"])
    return found

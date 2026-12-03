"""Bills whose contents became law inside a larger bill (2026-11-26, the owner: Minnesota's HF 642, the National Popular
Vote compact, "died in committee" while the compact became law in the 2023 omnibus HF 1830, chapter 62).

A bill's own record says so where the legislature writes it ("Incorporated into SB 2508", "Language included in
HB 5001", "Amended into HB 7"); a state's profile adds what the record doesn't say, each with its source (PART_OF:
{session: {number: [the law's number, the source]}}). Only a law (stage 5) of the same session counts, and only for a
bill that didn't reach the governor itself; constitutional amendments are left out.

build_data.py's rows carry it (the last column: [the law's number, its chapter, the day it became law]); the page's
status words say "Passed as part of HF1830" (lists_pages/billfacts.js) and the bill's panel links the law. The bill
keeps its own stage, so Statistics' odds count it as it went: a separate bill that stopped (counting it as a law would
count the omnibus's one law twice).

A bill whose own history says it went into a bill that hasn't become law (or not yet: Virginia's "Incorporated by Courts
of Justice (HB148-Williams)" in January) is marked too (into(); rows' column 32: [that bill's number, the day]): "Now part
of HB148" (its status, and its news on that day), with the bill it went into to open in place and star (2026-11-29).
"""
import re

LINE = re.compile(
    # (Congress: "Senate incorporated this measure in H.R. 2670 as an amendment.")
    r"\b(?:incorporated (?:(?:this|the) (?:measure|bill|text of this measure) )?(?:in|into)|(?:language|provisions|contents|substance|text|parts?)(?: of (?:this|the) (?:bill|measure))?"
    r"(?: (?:was|were|is|are))? (?:included|incorporated|inserted|placed|amended) (?:in|into)|amended into|rolled into|folded into|"
    # (Missouri's committees: "Combined into SB 81 (SCS SBs 81 & 174)", a committee substitute for several bills.)
    r"combined into|for final disposition(?: of [a-z ]+?)?,? see|"
    # (Virginia's committees: "Incorporated by Courts of Justice (HB1912-Reaser)".)
    r"incorporated by [A-Za-z &,.'-]{3,60}? \()"
    r"\s*(?:the\s+)?(?:(?:CS|CCS|HCS|SCS|SS|HS|SA|HA)\s*/?\s*|Com\.\s*Sub\.\s*for\s+)*((?:[HSAL]\.?\s?[A-Z]{0,3}\.?|[A-Z]{1,3})\s?\d{1,5}[A-Z]?)\b", re.I)

# The same said of the bill in its own summary, about this bill ("Provisions of this bill have been incorporated into Bill
# 25-131", DC's legislative notes; "these provisions were included in SB 156, which was passed", Kansas's supplemental
# notes). "Similar provisions were included in ..." isn't this bill: left out.
SUMMARY = re.compile(
    r"(?<![Ss]imilar )(?:(?:provisions|contents|language) of this (?:bill|measure)|these provisions|its provisions|(?<=\n)provisions|this bill) "
    r"(?:have been|has been|were|was|are) (?:included|incorporated) in(?:to)? (?:enacted )?(?:\d{4} )?((?:[HS]B|[HS]F|Bill) ?[\d-]+)\b", re.I)
# A law's own summary naming the bills it took in (Nebraska's omnibus bills: "also adds LB55, LB57, ... and LB627 to LB261").
ADDS = re.compile(r"\badds ((?:LB ?\d+[A-Z]?,? (?:and )?){2,})to (LB ?\d+[A-Z]?)\b")
# A law's own history naming a bill whose provisions an adopted amendment put in it (West Virginia: HB 2026 of 2025, the
# budget, "Floor amendment to include the provisions of S.B.300 adopted (voice vote)"; HB 2347, "Com. amendment including
# provisions of SB761 adopted").
INCLUDES = re.compile(r"\bamendment (?:to include|including) (?:the )?provisions of ((?:[HS]\.?\s?[BF]\.?|LB)\s?\d+)\b[^.;]*\badopted", re.I)
# The same in Virginia's words, the law's side of "Incorporated by Courts of Justice (HB1912-Reaser)": "Incorporates HB230
# (Freitas)" (2026-12-01: LegiScan's Virginia datasets, 2015-22, cut the other side's line to "Incorporated by Finance ",
# and Open States' 2017 and 2021 files keep few of them).
INCORPORATES = re.compile(r"^\s*Incorporates ((?:HB|SB|HJ|SJ)\s?\d+)\b")
# Lines about something other than the bill: Alaska's fiscal notes ("FN1: (MVA) INCORPORATED INTO SB 154"), amendments.
NOT = re.compile(r"^\s*FN\s?\d|fiscal note|\bamendment\b[^.]{0,40}(?:incorporated|included)|^\s*(?:floor |committee )?amendment", re.I)
# Distinctive words, for checking a record line's law is about the same thing: Connecticut writes "INCORPORATED IN" when a
# proposed bill is drafted into a committee's bill in January, and some of those committee bills became something else
# (2025's "Sunday hunting" into HB 6277, which became law about adopting animals).
STOP = {"which", "would", "their", "there", "these", "those", "other", "about", "concerning", "relating", "requiring",
        "providing", "certain", "state", "states", "amendment", "amending", "establish", "establishing", "regarding",
        "including", "under", "within", "makes", "changes", "various", "revisions", "minor", "technical", "program",
        "programs", "department", "general", "statutes", "section", "sections"}
words = lambda t: {w for w in re.findall(r"[a-z]{5,}", (t or "").lower()) if w not in STOP}
# (Without zeros padding the number: Michigan's history lines write "SEE Sb 0133" for SB 133.)
key = lambda n: re.sub(r"(?<=[A-Z])0+(?=\d)", "", re.sub(r"[^A-Z0-9]", "", (n or "").upper()))
base = lambda n: re.sub(r"(?<=\d)[A-Z]$", "", key(n))


def statements(folder, session):
    """{number: the "What it does" text kept in data/<state>/texts_<session>.json} (where the District's legislative
    notes are), or {}."""
    import json, os
    path = os.path.join(folder, f"texts_{session}.json")
    try:
        raw = json.load(open(path))
    except (OSError, ValueError):
        return {}
    return {n: v.get("statement") or "" for n, v in raw.items() if isinstance(v, dict)}


def fixed_for(P, session):
    """What a state's profile adds for the session, {number: [the law's number, the source, (its kind)]}: PART_OF, each with
    its source, and what the profile's part_of_cited(session) reads from the state's own documents (Minnesota's summaries of
    omnibus laws naming the bills each part came from: states/mn/folded.py), kind "cited", or California's comparison of
    the bills' texts (states/ca/folded_text.py, 2026-12-02), kind "text"."""
    fixed = dict((getattr(P, "PART_OF", {}) or {}).get(session) or {})
    more = getattr(P, "part_of_cited", None)
    for k, v in ((more(session) or {}) if more else {}).items():
        fixed.setdefault(k, v)
    return fixed


def targets(recs, fixed=None, number=None, texts=None):
    """{record index: (the index of the bill it went into, the day its own history says so (YYYY-MM-DD) or "", the source:
    "fixed", "adds", "summary" or "line")}, whatever became of that bill. fixed: the profile's PART_OF for the session;
    number: the profile's part_of_number(text), a number as the session's records write it, or None when it's another
    session's (the District's "Bill 25-131")."""
    number = number or (lambda t: t)
    by = {}
    # (Each number as written first, then without a version letter: Nebraska's LB1034A, the appropriation for LB1034, must
    # not take LB1034's place when its record comes first, as in Open States' files, 2026-12-01.)
    for j, r in enumerate(recs):
        for n in r["nums"]:
            by.setdefault(key(n), j)
    for j, r in enumerate(recs):
        for n in r["nums"]:
            by.setdefault(base(n), j)
    fixed = {key(k): v for k, v in (fixed or {}).items()}
    # (The laws that name the bills they took in.)
    taken, incorp = {}, {}
    for j, r in enumerate(recs):
        if r["stage"] != 5:
            continue
        for t in [r.get("summary")] + [(texts or {}).get(n) for n in r["nums"]]:
            for m in ADDS.finditer(t or ""):
                if by.get(key(m.group(2))) == j:
                    for n in re.findall(r"LB ?\d+[A-Z]?", m.group(1)):
                        taken.setdefault(key(n), j)
        for v in r["vers"]:
            for a in v["actions"]:
                for m in INCLUDES.finditer(a[1] or ""):
                    taken.setdefault(key(m.group(1)), j)
                for m in INCORPORATES.finditer(a[1] or ""):
                    incorp.setdefault(key(m.group(1)), (j, a[0] or ""))
    out = {}
    for i, r in enumerate(recs):
        if r["stage"] >= 4 or "const" in (r["topics"] or []):
            continue
        hit = next((fixed[key(n)] for n in r["nums"] if key(n) in fixed), None)
        target, day, src = (by.get(key(hit[0])) if hit else None), "", (hit[2] if hit and len(hit) > 2 else "fixed")
        if target is None:
            target, src = next((taken[key(n)] for n in r["nums"] if key(n) in taken and taken[key(n)] != i), None), "adds"
        if target is None:
            src = "summary"
            m = next(filter(None, (SUMMARY.search(t or "") for t in [r.get("summary")] + [(texts or {}).get(n) for n in r["nums"]])), None)
            n = m and number(m.group(1))
            if n:
                j = by.get(key(n), by.get(base(n)))
                if j is not None and j != i:
                    target = j
        if target is None:
            # (Each history line, and the source's own status wording where a converter keeps it: West Virginia's list.)
            for v in r["vers"] + ([{"actions": [["", r["statusLine"]]]}] if r.get("statusLine") else []):
                for a in v["actions"]:
                    m = LINE.search(a[1] or "") if not NOT.search(a[1] or "") else None
                    n = m and number(m.group(1))
                    if n:
                        j = by.get(key(n), by.get(base(n)))
                        # (Only a bare "incorporated into" needs it: "its provisions were amended into", "final disposition
                        # ... see" say the contents went there.)
                        strong = re.search(r"provisions|language|contents|substance|amended into|combined into|final disposition", a[1], re.I)
                        about = j is not None and (bool(strong) or bool(words(r["title"]) & words(" ".join(
                            [recs[j]["title"], recs[j].get("summary") or ""] + [(texts or {}).get(x) or "" for x in recs[j]["nums"]]))))
                        # (The last line that names a law, else the last line; the same bill again keeps the first
                        # line's day: West Virginia's status wording, read last, has none.)
                        if j == target and day:
                            continue
                        if j is not None and j != i and about and (target is None or recs[j]["stage"] == 5 or recs[target]["stage"] != 5):
                            target, day, src = j, a[0] or "", "line"
        if target is None:
            # (Only where the bill's own lines don't say it: the law's line, on the day the law's history gives.)
            target, day = next((incorp[key(n)] for n in r["nums"] if key(n) in incorp and incorp[key(n)][0] != i), (None, ""))
            src = "adds"
        if target is not None:
            out[i] = (target, day, src)
    # A bill that went into one that went into another (Virginia's committees fold bills into a bill they then fold into a
    # third): the last one, where the contents are now.
    for i in list(out):
        j, day, src = out[i]
        seen = {i}
        # (Not through a bill a summary names as the source of one part: Minnesota's H.F. 1082 of 2025 gave H.F. 2432 its
        # victims' services money, not its correctional industries article.)
        while j in out and j not in seen and recs[j]["stage"] != 5 and out[j][2] != "cited":
            seen.add(j)
            j = out[j][0]
        if j != i:
            out[i] = (j, day, src)
        else:
            del out[i]
    return out


def find(recs, fixed=None, number=None, texts=None, found=None):
    """{record index: [the law's first number, its chapter, the day it became law (YYYYMMDD), and the day the bill's own
    history says it went in, when it says so]}: only bills that went into a law (stage 5). found: targets()'
    answer, when it's at hand."""
    out = {}
    for i, (j, day, src) in (targets(recs, fixed, number, texts) if found is None else found).items():
        t = recs[j]
        if t["stage"] != 5:
            continue
        signed = (t["keyDates"][5] if len(t["keyDates"]) > 5 else "") or ""
        law = (signed.split(";")[-1] or t["last"] or "").replace("-", "")
        out[i] = [t["nums"][0], t["chapter"] or 0, law] + ([day.replace("-", "")] if day else [])
    return out


def into(recs, fixed=None, number=None, texts=None, found=None, cited=False):
    """{record index: [the first number of the bill it went into, the day its history says so (YYYYMMDD)]}: a bill whose
    own history says its contents went into another bill of the session that hasn't become law (or not yet): Virginia's
    "Incorporated by Courts of Justice (HB1912-Reaser)" while HB 1912 is still moving, Connecticut's January "INCORPORATED
    IN" a committee's bill. Only from the record's own lines (not a profile's PART_OF, a law's list or a summary: those are
    about laws). cited: while the session runs, also a summary of the bill it went into naming it (Minnesota's House
    Research summary of an omnibus bill as a house passed it, kind "cited", 2026-11-30), with no day."""
    found = targets(recs, fixed, number, texts) if found is None else found
    return {i: [recs[j]["nums"][0], day.replace("-", "")] for i, (j, day, src) in found.items()
            if (src == "line" or (cited and src == "cited")) and recs[j]["stage"] != 5 and recs[i]["stage"] <= 2}

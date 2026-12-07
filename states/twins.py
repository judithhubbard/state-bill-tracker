"""Identical House and Senate bills as one record (Virginia's first, 2026-11-26; Texas, Maryland, Florida and Alabama
2026-11-29; Iowa, Washington and Missouri 2026-11-30, through pair_up(); Hawaii, Kansas and South Carolina 2026-11-30 by
their words, Kansas's and South Carolina's through same_words()). Members file the same bill in both houses; the owner's choice is to count each pair once and say so, as New
Jersey's identical bills and New York's same-as bills already are. Each state finds its pairs from its own record (a
companion field, a substitution line, a summary saying so: the converter's twin code), and this module makes them one
record:

- choose(): which candidate pairs to keep, one bill in at most one pair, never two bills that both reached the governor
  with different results (a signed bill and a vetoed one aren't the same bill twice), and which leads (the one that got
  further, else the one with the longer history, else the first of the two: the House bill).
- merge_twins(): one record of two. The lead's title, stage, committee and status; both bills' histories, votes and
  sponsors (the record's versions), both numbers (links, stars and search answer to either).
- merged(): the session's records and index with each pair as one record.

A pair counts as passed both houses only where one of its bills did (the owner, 2026-12-05): a pair whose copies each
passed only their own house stays at passed one house, the lead's own passage, marked "stalledPair" (stalled(); each
version's own passages kept as its "passes": test/data_check.py's check_stalled_pairs()).

A pair that both became law is one law here and two in the state's own totals (each its own chapter or act):
"twinLaws" counts the second, "chapter2" is its number ("Chapters 715 and 716"), and build_data.py's outcomes() and
write_compare() carry the counts to the Statistics tab and /compare/. A pair both vetoed is one veto here: "twinVetoes"
(only test/data_check.py's totals line reads it).

STATS[(state, session)] keeps what each converter found (pairs, links the other bill doesn't name back, bills named as
companion of several, pairs left apart because their outcomes differ): test/data_check.py prints it.
"""
import json, re
from states import roadfacts as RF

# How far a bill got, for choosing the lead: a law, then waiting on the governor, passed both houses, vetoed, passed one.
RANK = {5: 6, 4: 5, 3: 4, 6: 3, 2: 2, 1: 1, 0: 0}
STATS = {}


def _words(t):
    return set(re.findall(r"[a-z]{4,}", (t or "").lower()))


def alike(a, b):
    """How alike two bills' words are, 0-1: the better of their titles' and their summaries' shared words."""
    j = lambda x, y: len(_words(x) & _words(y)) / max(1, len(_words(x) | _words(y)))
    return max(j(a[0], b[0]), j(a[1], b[1]))


UNLIKE = 0.4


def choose(cands, info, words=None):
    """[(lead, other)] from candidate pairs in order of preference (each a tuple of two numbers) and info: number ->
    (stage, number of history lines). A bill already in a pair isn't paired again. words: number -> (title, summary),
    when two bills that both passed both houses must also read alike (alike() at least UNLIKE): Maryland's cross-filed
    SB 596 and HB 750 of 2025 both became law, one a Hagerstown property tax exemption, the other a Washington County tax
    credit, amended apart; one record would hide one law's title."""
    out, used = [], set()
    for x, y in cands:
        if x in used or y in used or x == y or x not in info or y not in info:
            continue
        sx, sy = info[x][0], info[y][0]
        if sx >= 3 and sy >= 3 and sx != sy:
            continue
        if words is not None and sx >= 3 and sy >= 3 and alike(words.get(x, ("", "")), words.get(y, ("", ""))) < UNLIKE:
            continue
        key = lambda p: (RANK.get(info[p][0], 0), info[p][1])
        lead = y if key(y) > key(x) else x
        out.append((lead, x if lead == y else y))
        used |= {x, y}
    return out


# A line that ends a bill with the session (Kansas's "Died in committee", "Died on the calendar").
DIED = re.compile(r"^Died (?:in|on)\b", re.I)


def left_behind(a, b):
    """b as merged into a: once the lead has passed both houses and b hasn't, b's end-of-session death and its steps,
    votes and passages after the lead's last day aren't the record's news (2026-12-02: Kansas's HCR 5004 of 2025,
    approved by the voters in November 2026, showed "Died in committee", SCR 1608's line of April 10, 2026, as its latest
    step; Alabama's HB 210 of 2026, Act 2026-32, approved by Fayette County's voters, "Carried over to the call of the
    chair", SB 212's line of March 19, after SB 212 had passed the Senate on February 12)."""
    # (Light records, states/LIGHT.md, have no actions: left as they are.)
    # (Nor do Florida's light records, whose actions are only counted, [None] * n, for the lead's choice: states/fl/light.py.)
    if not (a["stage"] >= 3 and b["stage"] < 3) or not all("actions" in v for v in b.get("vers") or [{}]) \
            or any(x is None for v in b.get("vers") or [] for x in v.get("actions") or []):
        return b
    end = (a["last"] or "")[:10]
    late = lambda d: bool(end) and str(d or "")[:10] > end
    vers = [{**v, "actions": [x for x in v["actions"] if not DIED.match(x[1] or "") and not late(x[0])]} for v in b["vers"]]
    keep = lambda k: ";".join(d for d in (k or "").split(";") if d and not late(d))
    return {**b, "vers": vers, "votes": [v for v in b.get("votes") or [] if not late(v[3])],
            "keyDates": [keep(k) for k in b["keyDates"]],
            "last": max((x[0] for v in vers for x in v["actions"] if x[0]), default=b["first"])}


def passes(r):
    """Each of a record's versions' own passages, as "S", "A" (the lower house), "SA" or "": the versions' "passes" where
    a merge wrote them, else the record's own (one bill, its versions its own drafts)."""
    vers = r.get("vers") or [{}]
    if all("passes" in v for v in vers):
        return [v["passes"] for v in vers]
    both = (r.get("stage") or 0) >= 3 or bool(r.get("passedS") and r.get("passedA"))
    own = "SA" if both else ("S" if r.get("passedS") else "") + ("A" if r.get("passedA") else "")
    return [own] * len(vers)


def stalled(a, b):
    """Whether a pair (a leading) passed each house only as two copies: each house passed its own, neither bill passed
    both (the owner, 2026-12-05: such a pair counts as passed one house, everywhere: Washington's HB 1804, SB 6166 and
    HB 2120 of 2025-26, each with a companion the other house passed instead). A bill that passed both houses in different
    versions ("differ") did pass both."""
    ps = passes(a) + passes(b)
    houses = set("".join(ps))
    return houses >= {"S", "A"} and "SA" not in ps


def of_bill(v, num):
    """A vote of the record's other bill, saying whose it is: vote[9] (build_data.py's enc_votes(); tracker.html's History
    line "SB 534: Continued to next year by ..."). Virginia's HB 11 of 2026 showed SB 534's committee vote as its own.
    A vote already naming a bill keeps it (a record joined twice)."""
    v = list(v)
    if len(v) > 9 and v[9]:
        return v
    return v + [""] * (9 - len(v)) + [num] if len(v) <= 9 else v[:9] + [num]


def merge_twins(a, b):
    """One record of two: a leads (its title, stage, committee and status); b's history, votes and sponsors are kept.
    Passed both houses only where one bill did (stalled()): a pair whose copies each passed only their own house keeps
    the lead's own passage ("stalledPair", the panel's line "Each house passed its own copy; ...")."""
    b = left_behind(a, b)
    halt = stalled(a, b)
    vers = [{**v, "passes": p} for v, p in zip(a["vers"], passes(a))] + [{**v, "passes": p} for v, p in zip(b["vers"], passes(b))]
    def joined(i, mode):
        ds = sorted({d for r in (a, b) for d in (r["keyDates"][i] or "").split(";") if d})
        if not ds:
            return ""
        return ds[0] if mode == "first" else ";".join(ds)
    seen, votes = set(), []
    for v in sorted((a.get("votes") or []) + [of_bill(v, b["nums"][0]) for v in b.get("votes") or []], key=lambda v: v[3] or ""):
        k = json.dumps(v[:6])
        if k not in seen:
            seen.add(k)
            votes.append(v)
    fates = ("passed", "defeated", "held", "none")
    fate = lambda r: r.get("commFate") if r.get("commFate") in fates else "none"
    return {**a,
            "nums": a["nums"] + b["nums"], **({"base": a["base"] + b["base"]} if "base" in a else {}),
            **({"prev": set(a["prev"]) | set(b.get("prev") or ())} if "prev" in a else {}),
            "comms": sorted(set(a.get("comms") or []) | set(b.get("comms") or [])),
            # (Not "const" from the other bill: a constitutional amendment is the lead's kind, never a topic it borrows.
            # Maryland's SB 2100 of 2026 is flagged an amendment; its cross-file HB 2100, the law, isn't.)
            "topics": a["topics"] + [t for t in b["topics"] if t not in a["topics"] and t != "const"],
            "commFate": min(fate(a), fate(b), key=fates.index),
            "local": bool(a.get("local") or b.get("local")), "budget": bool(a.get("budget") or b.get("budget")),
            "passedS": bool(a["passedS"] or (b["passedS"] and not halt)), "passedA": bool(a["passedA"] or (b["passedA"] and not halt)),
            # (A stalled pair: each copy's own facts, the lead's first, for the panel; test/data_check.py checks them
            # against the histories.)
            **({"stalledPair": [RF.copy_facts(a), RF.copy_facts(b)]} if halt else {}),
            "chapter": a["chapter"] or (b["chapter"] if a["stage"] == 5 else None),
            # Both copies became law: each has its own chapter ("Chapters 715 and 716" on the page).
            **({"chapter2": b["chapter"]} if a["stage"] == 5 and b["stage"] == 5 and a["chapter"] and b["chapter"] and b["chapter"] != a["chapter"] else {}),
            "first": min(filter(None, [a["first"], b["first"]]), default=a["first"]),
            "last": max(filter(None, [a["last"], b["last"]]), default=a["last"]),
            "cosp": max(a.get("cosp") or 0, b.get("cosp") or 0),
            # (The fourth, a passage undone between a two-year session's years, is the lead's own: Washington's
            # end-of-year return to the Rules Committee. Empty in the other states that pair.)
            "keyDates": [joined(0, "first"), joined(1, "all"), joined(2, "all"), a["keyDates"][3],
                         a["keyDates"][4] or b["keyDates"][4], a["keyDates"][5] or b["keyDates"][5], a["keyDates"][6]],
            "votes": votes, "firstComms": (a.get("firstComms") or []) + (b.get("firstComms") or []),
            "vers": vers,
            # Laws counted once here that are two laws in the state's own totals.
            "twinLaws": (a.get("twinLaws") or 0) + (b.get("twinLaws") or 0) + (a["stage"] == 5 and b["stage"] == 5),
            **({"twinVetoes": 1} if a["stage"] == 6 and b["stage"] == 6 else {})}


def merged(recs, pairs):
    """(records, number -> index) with each (lead, other) pair as one record, under both numbers."""
    gone = {o for _, o in pairs}
    at = {r["nums"][0]: r for r in recs}
    joined = {lead: merge_twins(at[lead], at[o]) for lead, o in pairs}
    out, new = [], {}
    for r in recs:
        if r["nums"][0] in gone:
            continue
        r = joined.get(r["nums"][0], r)
        for n in r["nums"]:
            new[n] = len(out)
        out.append(r)
    return out, new


def same_title_pairs(recs):
    """For a light history with no companion field (Open States' records, states/LIGHT.md): [(lead, other)] where one
    House and one Senate bill of the same kind are the only two with their title (spacing, case and punctuation aside).
    Measured on Maryland's 2024-26 records against its cross-file field: 96-97% of these pairs are cross-filed, and they
    find about nine in ten of the cross-filed pairs. (Not Florida's or Alabama's: their short titles are shared by bills
    their records never call companions, "Vessels", "Data Centers".)"""
    norm = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())
    kind = lambda n: re.sub(r"\d+", "", n)[1:]
    by = {}
    for r in recs:
        if len(r["nums"]) == 1 and norm(r.get("title")):
            by.setdefault((kind(r["nums"][0]), norm(r["title"])), []).append(r["nums"][0])
    cands = []
    for ps in by.values():
        hs, ss = [p for p in ps if p[0] == "H"], [p for p in ps if p[0] == "S"]
        if len(hs) == 1 and len(ss) == 1:
            cands.append((hs[0], ss[0]))
    info = {r["nums"][0]: (r["stage"], len((r.get("vers") or [{}])[0].get("actions") or [])) for r in recs}
    return choose(sorted(cands), info)


def words_of(recs, index):
    """number -> (title, summary) for choose()."""
    return {p: (recs[i]["title"] or "", recs[i].get("summary") or recs[i].get("simText") or "") for p, i in index.items()}


UNLIKE_LOOK = 0.2


def pair_up(state, session, links, recs, index, mutual=True):
    """The records and index with each pair the state's record names as one record (Iowa, Washington and Missouri,
    2026-11-30). links: number -> numbers it names as its companion in the other house (any of a record's numbers; each
    is taken to its record's first number). A pair is a House and a Senate record that each name the other (or, with
    mutual=False, one names the other: Missouri's Senate summaries) and no other record of the other house, nor named by
    another; then choose()'s rules. STATS gets the counts, and "unlike": chosen pairs whose titles and summaries share
    almost no words (alike() under UNLIKE_LOOK), a sign the link or a record is wrong (Washington's House bills holding an
    initiative of the same number, found this way)."""
    first = lambda n: recs[index[n]]["nums"][0] if n in index else None
    named = {}
    for p, qs in links.items():
        a = first(p)
        if a is None:
            continue
        for q in qs:
            b = first(q)
            if b is not None and b != a and b[0] != a[0]:
                named.setdefault(a, set()).add(b)
    st = {"pairs": 0, "oneway": 0, "several": 0, "apart": 0}
    back = {}
    for p, qs in named.items():
        for q in qs:
            back.setdefault(q, set()).add(p)
    cands = set()
    for p, qs in named.items():
        for q in qs:
            if mutual and p not in named.get(q, ()):
                st["oneway"] += 1
            elif len(qs) > 1 or len(back.get(q, ())) > 1 or len(named.get(q, ())) > 1 or len(back.get(p, set()) - {q}) > 0:
                st["several"] += 1
            else:
                cands.add(tuple(sorted((p, q))))
    info = {r["nums"][0]: (r["stage"], sum(len(v.get("actions") or []) for v in r["vers"][:1])) for r in recs}
    words = words_of(recs, index)
    pairs = choose(sorted(cands), info, words)
    st["pairs"], st["apart"] = len(pairs), len(cands) - len(pairs)
    unlike = [f"{a}/{b}" for a, b in pairs if alike(words[a], words[b]) < UNLIKE_LOOK]
    if unlike:
        st["unlike"] = f"{len(unlike)}, e.g. {', '.join(unlike[:4])}"
    STATS[(state, session)] = st
    return merged(recs, pairs) if pairs else (recs, index)


def page_hash(page, start=None):
    """A bill's whole text as filed, hashed, for same_words() (Michigan and North Carolina, 2026-12-02; Massachusetts's
    billtext.py has its own for the API's plain text): the HTML page's words from `start` (a regex: where the bill's own
    text begins, after the heading that names its number, house and sponsors) to the end, tags dropped, letters and
    digits only, lowercased. Other bills it names ("Senate Bill No. 264", "House Bill 4002": the tie-bars, which name each
    twin's own house's bills) count as one word, "bill", so two twins tied to their own houses' packages hash the same.
    None when `start` isn't found."""
    import hashlib, html
    t = re.sub(r"<(script|style)\b.*?</\1>", " ", page or "", flags=re.S | re.I)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t)).replace("\xa0", " ")
    t = re.sub(r"\s+", " ", t)
    if start:
        m = re.search(start, t, re.I)
        if not m:
            return None
        t = t[m.start():]
    # (Michigan's tie-bars: "Senate Bill No. 388" in one, "Senate Bill No.____ (request no. S01723'25) or House Bill No.
    # 4527 (request no. H01723'25)" in the other: a bill not yet introduced, named by its drafting request.)
    t = re.sub(r"\b(?:house|senate|assembly)\s+(?:joint\s+resolution|bill)s?\s+(?:nos?\.?\s*)?(?:\d+|_+)\.?"
               r"(?:\s*\(request\s+no\.?[^)]*\))?", " bill ", t, flags=re.I)
    t = re.sub(r"\bbill(?:\s*(?:,|\bor\b|\band\b)\s*bill\b)+", "bill", t)
    t = re.sub(r"[^a-z0-9]", "", t.lower())
    return hashlib.sha1(t.encode()).hexdigest()[:20] if len(t) >= 200 else None


SAME_DAYS = 60


def kind_of(r):
    """A record's kind for pairing: a constitutional amendment only with one, and the number's letters after the house's
    ("B" for HB/SB, "CR" for Kansas's HCR/SCR, "" for South Carolina's H/S)."""
    return ("const" in (r.get("topics") or ()), re.sub(r"\d+", "", r["nums"][0])[1:])


def same_words(state, session, recs, index, texts, days=SAME_DAYS, check=None, lower="H", kind=kind_of):
    """The records and index with each pair of identical bills as one record (Kansas and South Carolina, 2026-11-30;
    Hawaii's twins() is the same rule with a second branch and its own year test). texts: number -> the bill's own words
    (its official title), or None to leave it out. A pair is one House and one Senate record of one kind whose words are
    the same (spacing, case and punctuation aside) and the only two of the session that are, introduced ("first") within
    `days` of each other (the other house filing the same bill months later, South Carolina's H 4802 of December 2025 for
    S 233, is the same idea again, not a pair); check(h, s), when given, may refuse a pair; then choose()'s rules (never
    two that reached the governor with different results, nor two laws whose words differ). lower: the letter the lower
    house's numbers start with (Wisconsin's Assembly, "AB"). kind: a record's kind (kind_of(); Wyoming's House Bills pair
    with Senate Files). STATS gets the counts."""
    from datetime import date
    norm = lambda t: re.sub(r"[^a-z0-9]", "", (t or "").lower())
    by = {}
    for r in recs:
        p = r["nums"][0]
        if len(r["nums"]) == 1 and norm(texts.get(p)):
            by.setdefault((kind(r), norm(texts[p])), []).append(r)
    st = {"pairs": 0, "apart": 0, "other time": 0, "refused": 0}
    cands = []
    for rs in by.values():
        hs, ss = [r for r in rs if r["nums"][0][0] == lower], [r for r in rs if r["nums"][0][0] == "S"]
        if len(hs) != 1 or len(ss) != 1:
            continue
        h, s = hs[0], ss[0]
        if abs((date.fromisoformat(h["first"][:10]) - date.fromisoformat(s["first"][:10])).days) > days:
            st["other time"] += 1
            continue
        if check and not check(h["nums"][0], s["nums"][0]):
            st["refused"] += 1
            continue
        cands.append((h["nums"][0], s["nums"][0]))
    # (The one that got further leads: by stage, then houses passed and a conference, then the longer history.)
    info = {r["nums"][0]: (r["stage"], (bool(r["passedS"]) + bool(r["passedA"]), bool(r.get("conf")), bool(r.get("differ")),
                                        # (A light record keeps no history lines: states/light.py's --twins.)
                                        len((r.get("vers") or [{}])[0].get("actions") or []))) for r in recs}
    pairs = choose(sorted(cands), info, words_of(recs, index))
    st["pairs"], st["apart"] = len(pairs), len(cands) - len(pairs)
    STATS[(state, session)] = st
    return merged(recs, pairs) if pairs else (recs, index)

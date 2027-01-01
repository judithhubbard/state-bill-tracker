"""Filed again (2026-12-07, the owner's): a bill that died with its session, introduced again in a later session under a
new number. build_data.py's refiled_links() calls one_hop() with the cross-session links each state's converter made
(its records' "prev": the legislature's own "previous version" fields where it has them, New York's, New Jersey's,
Pennsylvania's "Former HB"; else the same title with the same lead sponsor, or text alike, each state's earlier()), and
keeps only the links that are safe to offer as a one-click swap on a watchlist or a shared list:

- the old bill didn't become law (a law isn't filed again; next year's bill on the same law is a new bill), and neither
  is a placeholder (shell);
- the new bill is in the first later session that has a version of it (the next one), and is that session's only version
  of it, or the only one whose lead sponsor is the old bill's (several new bills each taking part of it: none);
- not the same number in the very next session's key: that's a bill carried over (Virginia's continued bills, New
  Hampshire's retained ones), the same bill, not a new one;
- sure(): the same lead sponsor with titles alike, or another sponsor with the same title word for word.

found() adds the same lead sponsor's nearly identical title the converter didn't link. A bill filed again whose new
version died too and was filed again goes to the newest (chain()). Measured by hand on 2023 -> 2025 (docs/features.md,
"Filed again")."""
import re

STOP = set("a an and the of to in for on or by with as from that this is be are its any which who under certain act acts "
           "relating relates relative concerning regarding bill provide provides providing require requires establish "
           "establishes amend amends amending law laws code section sections chapter title state".split())


def base(n):
    """"S1234A" -> "S1234" (the watchlist's key leaves off the amendment letter)."""
    return re.sub(r"(?<=\d)[A-Z]$", "", n or "")


def words(t):
    return {w for w in re.findall(r"[a-z]{3,}", (t or "").lower()) if w not in STOP}


def last_names(r):
    """The record's lead sponsors' last names (each house's version's own lead sponsor), lower case; not a committee's."""
    out = set()
    for v in r.get("vers") or []:
        s = v.get("sponsor") or ""
        if re.search(r"committee|commission|council|caucus|delegation|budget|rules|^by request|\bjoint\b", s, re.I):
            continue
        s = re.sub(r"\(.*?\)|\b(?:Sen|Rep|Del|Assemblymember|Senator|Representative|Delegate)\b\.?", "", s)
        s = re.sub(r"[, ]+(?:Jr|Sr|II|III|IV)\.?$", "", s.strip(" ,"))
        # ("Smith, John" or "John Smith")
        name = s.split(",")[0] if "," in s else (s.split() or [""])[-1]
        name = name.strip().lower()
        if len(name) > 1 and name not in ("?", "\u2014"):
            out.add(name)
    return out


def by_whom(old, new, titles):
    """Who filed it again, when the new bill's lead sponsor isn't the old one's: "Rep. McClain" (the house's member title,
    the profile's TITLES, and the last name as written); "" when they share a lead sponsor or the new one's is a committee
    (2026-12-08, the owner: "Filed again by Rep. McClain as HB 395")."""
    if last_names(old) & last_names(new) or not last_names(new):
        return ""
    v = (new.get("vers") or [{}])[0]
    s = re.sub(r"\(.*?\)|\b(?:Sen|Rep|Del|Assemblymember|Senator|Representative|Delegate)\b\.?", "", v.get("sponsor") or "")
    s = re.sub(r"[, ]+(?:Jr|Sr|II|III|IV)\.?$", "", s.strip(" ,"))
    name = (s.split(",")[0] if "," in s else (s.split() or [""])[-1]).strip()
    if not name or re.search(r"committee|commission|council", s, re.I):
        return ""
    title = titles.get((v.get("p") or " ")[0], "")
    return f"{title} {name}".strip()


def alike(a, b):
    """How much two titles share: the share of the shorter one's words found in the other."""
    x, y = words(a), words(b)
    return len(x & y) / max(1, min(len(x), len(y)))


def same_words(a, b):
    """The two titles' words alike (Jaccard: shared over all)."""
    x, y = words(a), words(b)
    return len(x & y) / max(1, len(x | y))


def sure(old, new):
    """Whether a link the converter made is safe to offer: the same lead sponsor with titles that share at least half
    their words; or another sponsor (a member who left: Congress's "BENES 2.0 Act", Casey's, then Ruiz's) with the same
    title word for word, five words or more, or three for a named act ("... Act"). Measured by hand on 2023 -> 2025
    (docs/features.md, "Filed again"): what this leaves out was mostly a different bill on the same subject by the same
    member ("Fundamental Right to Reproductive Health Care Act" -> "Maternal Health Care Protection Act") or a stock
    heading by another member ("Personal Income Tax Law: Corporation Tax Law: credits: ...").
    (The same sponsor with a new title, where one bill's title is the other's summary nearly word for word: Pennsylvania's
    2025 records are titled by the sponsor's memo, "K-12 Education Reform", and give the official title, 2023's title, as
    the summary.)"""
    t, u = old.get("title"), new.get("title")
    if last_names(old) & last_names(new):
        if alike(t, u) >= 0.5:
            return True
        cut = lambda r: (r.get("summary") or "")[:400]
        return any(len(words(a)) >= 8 and len(words(b)) >= 8 and alike(a, b) >= 0.8
                   for a, b in ((t, cut(new)), (cut(old), u), (cut(old), cut(new))))
    n = len(words(t))
    return same_words(t, u) == 1 and (n >= 5 or (n >= 3 and bool(re.search(r"\bAct\b", t or ""))))


def found(recs, hops, order):
    """Bills the converter didn't link but whose lead sponsor filed the same title again in the next session (80% of
    the words the same, four words or more, three for a named act; one such bill), so Congress's "Family Stability and
    Opportunity Vouchers Act of 2023" finds "... of 2026" though another 2023 bill took the converter's link. Never budget
    bills, placeholder bills (Oklahoma's "Oklahoma Natural Resources Act of 2024", shell), laws, or the same number a year
    on (carried over). {(session, index): (next session, index)}."""
    out = {}
    for a, b in zip(order, order[1:]):
        by = {}
        for j, w in enumerate(recs[b]):
            if w.get("budget") or w.get("shell"):
                continue
            for nm in last_names(w):
                by.setdefault(nm, []).append(j)
        for i, r in enumerate(recs[a]):
            n = len(words(r["title"]))
            if (a, i) in hops or r["stage"] == 5 or r.get("budget") or r.get("shell") or n < 3 or (n == 3 and not re.search(r"\bAct\b", r["title"])):
                continue
            mine = {base(n) for n in r["nums"]}
            hits = {j for nm in last_names(r) for j in by.get(nm, ())
                    if same_words(r["title"], recs[b][j]["title"]) >= 0.8}
            if b - a == 1:
                hits = {j for j in hits if not mine & {base(n) for n in recs[b][j]["nums"]}}
            if len(hits) == 1:
                out[(a, i)] = (b, hits.pop())
    return out


def one_hop(recs, links):
    """recs: {session: records}; links: {session: {record index: {(later session, its record index), ...}}}, the later
    versions only. Returns {(session, index): (later session, index)} for the bills filed again (the rules above) and
    the counts of what was left out, for the build's log."""
    out, skipped = {}, {"law": 0, "carried": 0, "several": 0, "unsure": 0, "found": 0}
    for s, by in links.items():
        for i, later in by.items():
            r = recs[s][i]
            later = {k for k in later if k[0] > s}
            if not later:
                continue
            if r["stage"] == 5:
                skipped["law"] += 1
                continue
            if r.get("shell"):
                skipped["unsure"] += 1
                continue
            nxt = min(k[0] for k in later)
            here = sorted(k for k in later if k[0] == nxt)
            # (Carried over: the same bill under its own number in the next year's key.)
            mine = {base(n) for n in r["nums"]}
            if nxt - s == 1 and any(mine & {base(n) for n in recs[nxt][j]["nums"]} for _, j in here):
                skipped["carried"] += 1
                continue
            if len(here) > 1:
                who = last_names(r)
                same = [k for k in here if who & last_names(recs[k[0]][k[1]])]
                if len(same) != 1:
                    skipped["several"] += 1
                    continue
                here = same
            k = here[0]
            if recs[k[0]][k[1]].get("shell") or not sure(r, recs[k[0]][k[1]]):
                skipped["unsure"] += 1
                continue
            out[(s, i)] = k
    more = found(recs, out, sorted(recs))
    skipped["found"] = len(more)
    return {**out, **more}, skipped


def named_by(old, s, new, always):
    """Whether the legislature's own record of the new bill names the old one (of session s): its "prev" where the
    converter takes them all from the record (always: the profile's PREV_NAMED, New York and New Jersey), else the record's
    "named" (Pennsylvania's memos, "Formerly HB 1934"). Any other link is the site's own match."""
    mine = {(s, base(n)) for n in old["nums"]}
    return any((ps, base(n)) in mine for ps, n in (new.get("prev") if always else new.get("named")) or ())


def chain(hops, recs):
    """Each bill filed again to its newest version: a version that died and was filed again in turn is followed to the
    next (a law or a live bill stops it)."""
    out = {}
    for k, v in hops.items():
        seen = {k}
        while v in hops and v not in seen and recs[v[0]][v[1]]["stage"] != 5:
            seen.add(v)
            v = hops[v]
        out[k] = v
    return out

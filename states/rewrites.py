"""Bills whose text the second house replaced with another subject after the first house passed them ("gut and amend";
2026-12-09, the owner: North Carolina's H565 of 2025 passed the House 110-1 as "Check Yes, Save Lives", organ donation on tax
returns, and the Senate Health Care Committee made it "Limit Use of AI Medicaid/Commercial Insurance"; the page showed the
House's vote as a vote on the AI bill).

A converter that can tell marks the record's "rewrite": [the house that replaced the text, the day, the earlier version in
words ("“Check Yes, Save Lives”", "a bill that amends the Nurse Practice Act"), the committee that did it ("Health Care",
"" on the floor), the earlier version's official name ("Check Yes, Save Lives", a California subject, an Illinois Act)].
Congress's own (states/us/convert.py's rewrite_of(), its "vehicle" bills) has the first three. The stage stays what the
history says: the bill is where it is in the process; the page says the first house's vote was on an earlier text.

differs(a, b): whether two official names of a bill (titles, subjects) are about different things: no content word in
common, where a word shortened in one ("Emerg. Comm." for "Emergency Communication") or initials ("GSC" for "General
Statutes Commission", "REINS") count as the same word. A rename that shares nothing ("Authorize NIL Agency Contracts" ->
"College Sports Updates") still reads as a change: the LOOK in test/data_check.py lists them to read over.
"""
import re

# Words that say nothing about a bill's subject.
STOP = set("""a an the of to and or in on for by with from at as is are be this that its it into under than other any all
act acts amend amends amended amending amendment amendments enact enacts relating relative relates concerning regarding
provide provides provision provisions section sections code codes chapter chapters statute statutes law laws revised general
bill bills certain various change changes make makes create creates establish establishes require requires modify modifies
modification modifications revise revises revision revisions authorize authorizes technical nonsubstantive short title
purpose purposes matter matters effective date new include includes etc update updates clarify clarifies omnibus part
misc miscellaneous provision adjustments adjustment corrections correction study studies reform reforms program programs
north carolina california illinois nc ca il ii iii iv vi vii viii ix xi xii""".split())
JOIN = {"of", "the", "and", "for", "from", "to", "a", "an", "in", "on", "&"}


def _stem(w):
    for suf in ("ies", "es", "s", "ing", "ed"):
        if len(w) > 5 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def words(t):
    """A name's content words, lowercased and crudely stemmed."""
    out = set()
    for w in re.findall(r"[a-z][a-z'’]+", (t or "").lower()):
        w = w.strip("'’")
        if len(w) >= 3 and w not in STOP:
            out.add(_stem(w))
    return out


def _acronyms(t):
    """Initials written as a word: "REINS", "P.A.V.E.", "GSC" (three letters or more)."""
    return {a.replace(".", "").lower() for a in re.findall(r"\b(?:[A-Z]\.?){3,8}\b", t or "") if a.replace(".", "").isupper()}


def _initials(t):
    ws = [w for w in re.findall(r"[A-Za-z][A-Za-z'’]*", t or "")]
    return "".join(w[0].lower() for w in ws), "".join(w[0].lower() for w in ws if w.lower() not in JOIN)


def _alike(x, y):
    """One word the same as another, or a shortened form of it ("emerg" and "emergency"; "comm" and "communication")."""
    if x == y:
        return True
    s, l_ = (x, y) if len(x) <= len(y) else (y, x)
    return (len(s) >= 4 and l_.startswith(s)) or (len(s) >= 6 and l_[:6] == s[:6])


def same_subject(a, b):
    """Whether two names share a content word (or initials), so one isn't a rewrite of the other."""
    wa, wb = words(a), words(b)
    if any(_alike(x, y) for x in wa for y in wb):
        return True
    for acr, other in ((_acronyms(a), b), (_acronyms(b), a)):
        full, bare = _initials(other)
        if any(x in full or x in bare for x in acr):
            return True
    return False


def differs(a, b):
    """Two names about different things: both say something, and nothing in common."""
    return bool(words(a)) and bool(words(b)) and not same_subject(a, b)

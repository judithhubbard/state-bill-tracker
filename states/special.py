"""Special sessions' bills shown with their year's, labeled, and left out of the statistics (2026-12-10, the owner;
docs/features.md, "Special sessions"). A state's converter reads a special session with the same code as a regular one:

    from states import special as SP

    def specials(session):  # the special sessions downloaded for a session: [SP.Special(2026, 1, "2026S1"), ...]
    def load_session(session):
        return SP.together(_load_session, session, specials(session), _PARTIES)

Special is the year as a whole number (arithmetic, f"{session}" and dates work as for the regular session) that also
knows the special session's place (k) and the legislature's code for it (code). It equals no plain year, so caches and
dicts keyed by session keep the two apart; a file named by the session must not be written for one (it has the regular
session's name): check `SP.is_special(session)`.
"""
import re

PLAIN = re.compile(r"([A-Z]+)(\d+[A-Z]?)$")


class Special(int):
    def __new__(cls, year, k, code):
        me = int.__new__(cls, year)
        me.k, me.code = k, code
        return me

    def __eq__(self, other):
        return isinstance(other, Special) and (int(self), self.k) == (int(other), other.k)

    def __ne__(self, other):
        return not self == other

    def __hash__(self):
        return hash(("special", int(self), self.k))

    def __reduce__(self):
        return Special, (int(self), self.k, self.code)


def is_special(session):
    return isinstance(session, Special)


def code_of(session, default=None):
    return session.code if isinstance(session, Special) else default


def number(n, k):
    """"HB1001" of the second special session -> "HBXB1001" (billfacts.js's specialOf() shows "HB 1001 (2nd special)").
    A one-letter type (Arkansas's "HJ", Nebraska's "LB" have two) is doubled by nothing: it must start with two letters or
    more, so a lone "H" or "S" becomes "HH", "SS"."""
    m = PLAIN.match(n)
    if not m:
        raise ValueError(f"special session number {n!r}")
    kind = m.group(1) if len(m.group(1)) > 1 else m.group(1) * 2
    return f"{kind}X{chr(64 + k)}{m.group(2)}"


def mark(recs, k):
    """The records renumbered and marked, in place: their numbers, versions, and the fields that name another session's
    or the regular session's bill left empty."""
    for r in recs:
        r["nums"] = [number(n, k) for n in r["nums"]]
        r["base"] = [number(n, k) for n in r["base"]]
        for v in r["vers"]:
            v["p"] = number(v["p"], k)
        r["prev"] = set()
        for f in ("partOf", "into"):
            r.pop(f, None)
        r["xs"] = k
    return recs


def together(load, session, specials, parties=None):
    """load(session) with each special session's records added. load returns (records, number -> index, fetched, ...)."""
    out = load(session)
    recs, index = list(out[0]), dict(out[1])
    for sp in specials:
        for r in mark(load(sp)[0], sp.k):
            for n in r["nums"]:
                index[n] = len(recs)
            recs.append(r)
        if parties is not None:
            for k, v in (parties.get(sp) or {}).items():
                parties.setdefault(session, {}).setdefault(k, v)
    return (recs, index) + tuple(out[2:])

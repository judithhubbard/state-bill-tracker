"""What states/special.py's together() leaves to the converter: a special session's "What it does" texts, and the bill a
joined record's vote names. For a state whose load_session() writes data/<st>/texts_<session>.json:

    texts = {}  # in _load_session(), by the bill's plain number, as for a regular session
    ...
    if SP.is_special(session):
        ST.keep(session, texts)  # (the file has the regular session's name)
    else:
        json.dump(texts, ...)

    def load_session(session):
        return ST.together(_load_session, session, specials(session), _PARTIES, P.DATA)
"""
import json, os

from states import special as SP

_TEXTS = {}  # Special -> {plain number: texts_<session>.json's entry}


def keep(sp, texts):
    _TEXTS[sp] = dict(texts)


def together(load, session, specials, parties=None, data=None):
    """SP.together(), then the special sessions' texts added to texts_<session>.json, by the numbers on the page."""
    out = SP.together(load, session, specials, parties)
    if not specials:
        return out
    for r in out[0]:
        if not r.get("xs"):
            continue
        # (A joined pair's vote says which of its bills it's of: states/twins.py's of_bill(). Renumbered as they were.)
        for v in r.get("votes") or []:
            if len(v) > 9 and v[9] and SP.PLAIN.match(v[9]) and SP.number(v[9], r["xs"]) in r["nums"]:
                v[9] = SP.number(v[9], r["xs"])
    add = {SP.number(n, sp.k): t for sp in specials for n, t in _TEXTS.pop(sp, {}).items() if SP.number(n, sp.k) in out[1]}
    path = os.path.join(data or "", f"texts_{session}.json")
    if add and data:
        have = json.load(open(path)) if os.path.exists(path) else {}
        json.dump({**have, **add}, open(path, "w"), ensure_ascii=False)
    return out

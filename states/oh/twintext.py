#!/usr/bin/env python3
"""Ohio's possible identical House and Senate bills, read in full for convert.py's twins() (2026-12-02, as Michigan's and
North Carolina's: states/twins.py's page_hash()).

The API names no companion bills, and the long titles of a House and a Senate bill can match while their texts differ.
So a bill whose long title as introduced exactly one bill of the other house shares (and no other bill: `possible()`) has
its text as introduced read once from the same API (the version's download_html, /api/v2/general_assembly_136/
legislation/hb13/00_IN/html/), and kept as a hash of its words from its long title on (the heading with its number, house and
sponsors left out; other bills it names counted as one word) in data/oh/<session>/twins.json: {"HB13": {"revno": ...,
"full": "..."}}. The introduced text doesn't change; a bill is read again only if its introduced version's revno does.
About 200-250 bills a General Assembly; at most `minutes` a run, a second apart (fetch.py reads about 1,500 a run).

Usage: python3 states/oh/twintext.py [minutes]   (every General Assembly fetch.py keeps, the newest first)
"""
import glob, json, os, re, sys, time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from states.oh import profile as P
from states.twins import page_hash

API = "https://search-prod.lis.state.oh.us"
# Where a bill's own words begin: "A BILL To amend ...", a joint resolution's "A JOINT RESOLUTION Proposing ...".
START = r"\bA (?:BILL|JOINT RESOLUTION)\b"
GAP = 1.0


def start_of(v):
    """Where the bill's own words begin: its long title ("To enact section 109.70 of the Revised Code ..."), its first
    words as a pattern; else "A BILL". (Not every text has "A BILL": HB 131 of the 136th goes from the sponsors' names
    to its title.)"""
    ws = re.findall(r"[A-Za-z0-9]+", v.get("long_title") or "")[:8]
    return r"\b" + r"\W+".join(map(re.escape, ws)) if len(ws) >= 3 else START


def folder(session):
    return os.path.join(P.DATA, str(session))


def path(session):
    return os.path.join(folder(session), "twins.json")


def load(session):
    try:
        return json.load(open(path(session)))
    except (OSError, ValueError):
        return {}


def introduced(d):
    """A bill file's version as introduced ({} when there's none)."""
    vers = d.get("versions") or []
    return next((v for v in vers if v.get("version_id") == "IN"), None) or (vers[0] if vers else {})


def possible(session):
    """{bill: its introduced version} for bills whose long title as introduced (spacing, case and punctuation aside) one
    bill of the other house of the same kind shares, and no other bill."""
    by, ver = {}, {}
    for f in glob.glob(os.path.join(folder(session), "bills", "*.json")):
        p = os.path.basename(f)[:-5]
        try:
            v = introduced(json.load(open(f)))
        except (OSError, ValueError):
            continue
        t = re.sub(r"[^a-z0-9]", "", (v.get("long_title") or "").lower())
        if t:
            by.setdefault((re.sub(r"\d", "", p)[1:], t), []).append(p)
            ver[p] = v
    return {p: ver[p] for ps in by.values() if len(ps) == 2 and {ps[0][0], ps[1][0]} == {"H", "S"} for p in ps}


def fetch(sessions, minutes=4, get=None):
    """Read the possible twins' introduced texts not read yet, the newest General Assembly first, for at most `minutes`.
    get: fetch.py's get(url, raw=True) (bytes, None for a 404, False for a failure)."""
    until = time.time() + 60 * minutes
    read = left = 0
    for s in sessions:
        cache = load(s)
        todo = [(p, v) for p, v in sorted(possible(s).items())
                if v.get("download_html") and cache.get(p, {}).get("revno") != v.get("revno")]
        n = 0
        for p, v in todo:
            if time.time() > until:
                break
            body = get(API + v["download_html"], raw=True)
            time.sleep(GAP)
            if body is False:
                continue
            page = body.decode("utf-8", "replace") if body else ""
            cache[p] = {"revno": v.get("revno"), "full": page_hash(page, start_of(v))}
            n += 1
        if n:
            tmp = path(s) + ".tmp"
            json.dump(cache, open(tmp, "w"))
            os.replace(tmp, path(s))
        read += n
        left += len(todo) - n
        print(f"{s} possible twins' texts: {n} read, {len(todo) - n} left ({len(cache)} kept)", flush=True)
    return left


if __name__ == "__main__":
    from states.oh import fetch as F
    years = sorted((int(os.path.basename(d)) for d in glob.glob(os.path.join(P.DATA, "[0-9]" * 4))), reverse=True)
    fetch(years, float(sys.argv[1]) if len(sys.argv) > 1 else 4, F.get)

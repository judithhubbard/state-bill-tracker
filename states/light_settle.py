"""Outcomes for light-history bills left "on the governor's desk" (stage 4) in a finished session (2026-11-30, the owner:
"If something isn't easy but it is important we need to keep trying"). A state's hook (states/<st>/light.py) has a
settle(session, recs, data) that reads the state's own official record for each such bill (session laws, chapter lists,
veto lists, bill histories) and keeps what it found in the repository, states/<st>/light_outcomes_<session>.json, so a
rewrite asks nothing again; apply() then changes the records. A bill the official record doesn't settle stays at stage
4 (never a law by the constitution's default) and is listed in notes/todo.md.

The outcomes file: {"source": "...", "bills": {"HB12": {"stage": 5, "day": "2019-06-10", "chapter": 1234, "why": "the
record's words"}}}; for a bill that never reached the governor (the source's "sent to the governor" was something else),
"stage" is lower and "passedS"/"passedA" say which houses passed it.

states/light.py's run() calls the hook's settle() after records(); `python3 states/light.py --settle ST [SESSION ...]`
settles light files already written, without downloading the session again."""
import json, os, sys

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")))
from stages import STAGE_LABEL

HERE = os.path.dirname(os.path.abspath(__file__))


def path(st, session):
    return os.path.join(HERE, st, f"light_outcomes_{session}.json")


def load(st, session):
    try:
        with open(path(st, session), encoding="utf-8") as f:
            d = json.load(f)
        d.setdefault("bills", {})
        return d
    except (OSError, ValueError):
        return {"bills": {}}


def save(st, session, d):
    tmp = path(st, session) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, path(st, session))


def waiting(recs):
    """The records at the governor's desk (constitutional amendments never go there)."""
    return [r for r in recs or [] if r.get("stage") == 4 and "const" not in (r.get("topics") or [])]


def apply(st, session, recs, known=None, every=False):
    """Each waiting record found in the outcomes file takes its outcome; returns how many changed. `every`: an official
    list of every law and veto of the session (Nebraska's worksheets) also settles records at another stage that it
    names as a law or a veto."""
    known = (known or load(st, session)).get("bills") or {}
    n = 0
    pool = [r for r in recs or [] if "const" not in (r.get("topics") or [])] if every else waiting(recs)
    for r in pool:
        o = next((known[k] for k in r.get("nums") or [] if k in known), None)
        if not o or o.get("stage") in (None, 4) or (r.get("stage") != 4 and (o["stage"] not in (5, 6) or r.get("stage") == o["stage"])):
            continue
        kd = (list(r.get("keyDates") or []) + [""] * 7)[:7]
        stage = int(o["stage"])
        r["stage"] = stage
        if stage in (5, 6):
            # (A law or a veto passed each house, whatever the source's lines said.)
            r["passedS"] = r["passedA"] = True
            r["passedIn"] = None
        if stage == 5:
            kd[5] = o.get("day") or kd[5]
            if o.get("chapter"):
                r["chapter"] = int(o["chapter"])
        elif stage == 6:
            kd[6] = o.get("day") or kd[6]
            r["chapter"] = None
        else:
            kd[4] = kd[5] = kd[6] = ""
            r["chapter"] = None
            if "passedS" in o:
                r["passedS"], r["passedA"] = bool(o["passedS"]), bool(o["passedA"])
            if stage < 3 and r.get("passedS") and r.get("passedA"):
                # (Past both houses but never sent: one house's passage was of the other's version.)
                r["passedA"] = False
            r["passedIn"] = ("Senate" if r.get("passedS") else o.get("lowerName") or "House") if stage == 2 else None
        for v in r.get("vers") or []:
            v["statusDesc"] = STAGE_LABEL[stage]
        r["keyDates"] = kd
        n += 1
    return n


def kept(st):
    """A hook's settle() for outcomes read once, by hand, from an official publication and written into the outcomes
    file with its address (Colorado's 2015 Digest of Bills: two laws without the governor's signature); nothing is
    downloaded."""
    def settle(session, recs, data):
        if waiting(recs) and load(st, session)["bills"]:
            report(st, session, recs, apply(st, session, recs))
    return settle


AGENT = "statebilltracker.org (a free, nonpartisan bill tracker; contact via github.com/judithhubbard)"


def get(url, pause=1.0, tries=4, binary=False):
    """A page's text (bytes with `binary`), waiting `pause` seconds first (the site's pace); None when it fails every
    time, "" on a 404."""
    import time, urllib.error, urllib.request
    for attempt in range(tries):
        time.sleep(pause)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(req, timeout=120) as r:
                body = r.read()
            return body if binary else body.decode("utf-8-sig", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return b"" if binary else ""
            print(f"   {url}: {e}", flush=True)
        except Exception as e:
            print(f"   {url}: {e}", flush=True)
        time.sleep(10 * (attempt + 1))
    return None


def record(P, num, title, stage, day="", sponsor="", chapter=None, first=""):
    """A light record for a law or veto the source's file lacks altogether (Open States' Massachusetts and Michigan files
    stop short of a session's last bills, 2026-12-01): the official record's number, title, sponsor and outcome; topics
    from the title's words (build_data.py's light_topics() adds more at build time), no committees or passage days."""
    import re
    topics = [k for k, rx in (getattr(P, "TOPIC_WORDS", None) or {}).items() if rx.search(title or "")]
    kd = [""] * 7
    if stage == 5:
        kd[5] = day or ""
    elif stage == 6:
        kd[6] = day or ""
    return {"nums": [num], "title": title or num, "summary": "", "stage": stage, "passedS": True, "passedA": True,
            "passedIn": None, "first": first or day, "last": day or first, "keyDates": kd, "firstComms": [],
            "commFate": "none", "comms": [], "topics": topics, "mainTopic": topics[0] if topics else "",
            "narrow": P.narrow_kind(title or "") if hasattr(P, "narrow_kind") else None, "shell": False,
            "budget": bool(re.search(r"\bappropriations?\b|\bbudget\b", title or "", re.I)), "ballot": False,
            "chapter": int(chapter) if stage == 5 and str(chapter or "").isdigit() else None,
            "local": "local" in topics, "places": [], "cosp": 0,
            "vers": [{"p": num, "sponsor": sponsor or "", "district": None, "primes": 1, "cosp": 0,
                      "statusDesc": STAGE_LABEL[stage]}]}


def report(st, session, recs, n):
    left = waiting(recs)
    print(f"{st} {session}: {n} outcomes from the official record; {len(left)} still at the governor's desk"
          + (f" ({', '.join(r['nums'][0] for r in left[:20])})" if left else ""), flush=True)

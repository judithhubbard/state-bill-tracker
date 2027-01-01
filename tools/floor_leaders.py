#!/usr/bin/env python3
"""Majority and minority leaders, against Wikipedia's box on each house's article (2027-01-01, the owner). The members'
titles come from each legislature's own list (contacts_<session>.json's "position"); nothing compared them, and a new
session's list often comes before its titles. Two lists:
  CHECK  both name a leader and they differ: look at the official source, then fix the state's reader, or put it in
         states/office_known.json ("pa|H|minority|Jane Doe": why, ours or theirs once checked). Said, and
         fails the run only with --strict: visitors don't see these titles yet, so it isn't worth an email.
  BLANK  Wikipedia names one and our files don't: said, never fails, never filled in from Wikipedia.
Speakers and Senate presidents are tools/office_check.py's. It runs in the daily data checks (publish.yml), where the
member files are: every day from January 1 to February 15, Mondays otherwise (--always: any day).

Article pages (/wiki/) only, one every 1.2 seconds, as office_check.py. OFFICE_CACHE=DIR keeps the pages.
Usage: tools/floor_leaders.py [--always] [--strict] [st ...]"""
import importlib, json, os, re, sys, tempfile
from datetime import date
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]
import balance
from elected_members import clean, cl, page
from office_check import KNOWN, last, titles

KINDS = ("majority", "minority")
# Not the leader: "Assistant Majority Leader", "Majority Caucus Chair", "Majority Leader Pro Tempore" ...
LESSER = re.compile(r"assistant|asst|deputy|associate|vice|whip|caucus (?:chair|secretary)|pro tem|emerit|chief of staff", re.I)


def kind(title):
    """"Majority Floor Leader" -> "majority"; "Minority (Democratic) Leader" -> "minority"; else None."""
    for part in re.split(r"[;,]", title or ""):
        m = re.search(r"\b(majority|minority)\b.*\bleader\b", part, re.I)
        if m and not LESSER.search(part):
            return m.group(1).lower()
    return None


def box_leaders(art):
    """{"majority": name, "minority": name} from the article's box ("Majority Leader | Robert Rodriguez (D) since ...")."""
    out = {}
    box = re.findall(r'<table[^>]*class="[^"]*infobox.*?</table>', art, re.S)[:1]
    for th, td in re.findall(r"<th[^>]*>(.*?)</th>\s*<td[^>]*>(.*?)</td>", box[0] if box else "", re.S):
        k = kind(cl(th))
        name = re.sub(r"\s+", " ", re.split(r"\(|\bsince\b|\[", cl(td))[0]).strip(" ,")
        if k and k not in out and len(name.split()) > 1 and not re.search(r"vacant|tbd|to be", name, re.I):
            out[k] = name
    return out


def ours(st):
    """{house: {"majority": [names], "minority": [names]}} from the list of who's in office, and its file's name."""
    path = balance.contacts_path(st)
    if not path:
        return {}, ""
    P = importlib.import_module(f"states.{st}.profile")
    out = {}
    for sid, p in balance.in_office(P, json.load(open(path, encoding="utf-8")).get("people", {})).items():
        k = kind(p.get("position"))
        if k:
            out.setdefault(sid[0], {}).setdefault(k, []).append(p["name"])
    return out, os.path.basename(path)


def run(states, cache, strict=False):
    known = json.load(open(KNOWN, encoding="utf-8")) if os.path.exists(KNOWN) else {}
    check, blank, silent, agree, old = [], [], [], 0, 0
    for st in states:
        facts = balance.table()[st]
        if facts.get("nonpartisan") or st in ("dc", "nyc"):
            continue
        P = importlib.import_module(f"states.{st}.profile")
        name, lower = getattr(P, "STATE_NAME", "") or st, getattr(P, "LOWER_NAME", "Assembly")
        mine, _ = ours(st)
        for h in facts["seats"]:
            which = ["United States Senate" if h == "S" else "United States House of Representatives"] if st == "us" else titles(st, name, h, lower)
            theirs = box_leaders(clean(page(which, cache)))
            chamber = "Senate" if h == "S" else lower
            if not theirs:
                silent.append(f"{st} {h}")
            for k, who in theirs.items():
                have = mine.get(h, {}).get(k, [])
                if not have:
                    blank.append(f"{name} {chamber}, {k} leader: {who} on Wikipedia")
                elif last(who) in [last(x) for x in have]:
                    agree += 1
                elif f"{st}|{h}|{k}|{who}" in known:
                    old += 1
                else:
                    check.append(f"{name} {chamber}, {k} leader: {', '.join(have)} here, {who} on Wikipedia  [{st}|{h}|{k}|{who}]")
    print(f"Majority and minority leaders: {agree} agree, {len(check)} differ, {old} already checked, {len(blank)} blank here")
    print("\n".join(["CHECK  " + x for x in check] + ["BLANK  " + x for x in blank]))
    print(f"Wikipedia's box names neither: {', '.join(silent) or 'none'}")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("## Majority and minority leaders\n" + ("\n".join("- " + x for x in check) or "No differences.") +
                    f"\n\nBlank here ({len(blank)}): " + "; ".join(blank) + "\n")
    # (Wikipedia out of reach or its boxes rebuilt: said, not passed off as fine.)
    if len(states) > 10 and agree + len(check) + len(blank) + old < 40:
        print("::warning::Majority and minority leaders not compared: Wikipedia out of reach, or its boxes rebuilt")
    return 1 if check and strict else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    t = date.today()
    if "--always" not in sys.argv and not args and t.weekday() and not (t.month == 1 or (t.month == 2 and t.day <= 15)):
        print("Not today: Mondays outside January 1 to February 15")
        sys.exit(0)
    sys.exit(run(args or sorted(balance.table()), os.environ.get("OFFICE_CACHE") or tempfile.mkdtemp(), "--strict" in sys.argv))
